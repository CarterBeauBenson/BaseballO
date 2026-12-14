"""Resume interrupted admission checks before the regular maintenance sweep.

This is execution order only. The existing evidence producer owns validation,
receipts and fingerprints; moving a job must not invalidate completed history
inspections. NiFi's wrapper holds the shared evidence-writer lease.
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('queued_admission_evidence', HERE/'admission-evidence.py')
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)


def missing_player_games(state, *, empty_game_priority=None, waiting_participation=None):
    """Published exclusions select work; the source owner still decides it."""
    # A candidate can be waiting on a repaired game's new promotion while
    # the retained publication still contains its old, complete player proof.
    # Consume the SQL owner's explicit dependency list as well as exclusions
    # in published SQL. It selects work only; the existing source checks and
    # same-input retry limits below still determine the outcome.
    missing = set()
    for family in ('offense','defense','other','combined'):
        progress = Path(state)/'serving/dashboard'/('progress-'+family+'.json')
        if not progress.is_file():continue
        candidate = E.read(progress)
        build=candidate.get('buildId')
        if (candidate.get('status')!='waiting-for-source' or candidate.get('family')!=family
                or candidate.get('artifactType')!='baseballo-dashboard-build-progress'
                or candidate.get('sourceSnapshotPolicy')!='captured-promotions-with-game-read-locks'
                or not isinstance(build,str) or not re.fullmatch(r'\d{8}T\d{6}Z-dashboard-'+family+r'-[0-9a-f]{8}',build)):
            continue
        terminal=Path(state)/'serving/evidence'/(build+'.json')
        if not terminal.is_file() or E.read(terminal)!=candidate:continue
        # Both owning selectors already restrict these identities to the
        # latest regular season. New early waits name that scope explicitly;
        # older exact terminal records retain the same existing contract.
        scope=candidate.get('participationScope')
        if scope is not None and (not isinstance(scope,dict) or scope.get('gameSet')!='regular_season'):
            continue
        prefix = 'https://w3id.org/baseball/graph/game/'
        missing.update(graph[len(prefix):] for graph in candidate.get('pendingParticipationGames', [])
                       if isinstance(graph, str) and re.fullmatch(re.escape(prefix)+r'[0-9]+',graph))
    if waiting_participation is not None:
        waiting_participation.update(missing)
    pointer = Path(state)/'serving/dashboard-current.json'
    if not pointer.is_file():
        return missing
    database = Path(E.read(pointer)['databasePath']).resolve()
    if not database.is_relative_to((Path(state)/'serving/dashboard/builds').resolve()):
        raise ValueError('Dashboard priority database escaped its owner')
    with closing(sqlite3.connect(database.as_uri()+'?mode=ro', uri=True)) as db:
        missing.update(row[0] for row in db.execute('''SELECT g.game_pk FROM game_dimension g
            JOIN metric_suite_admission b USING(graph_iri)
            LEFT JOIN dashboard_player_admission a USING(graph_iri)
            WHERE g.game_set IN ('regular_season','all_star')
              AND json_extract(b.proof_json,'$.status')!='admitted' AND a.graph_iri IS NULL'''))
        implementation=E.PLAYER_PARTICIPATION.fingerprint()
        missing.update(game for game,text in db.execute('''SELECT g.game_pk,a.proof_json
            FROM dashboard_player_admission a JOIN game_dimension g USING(graph_iri)
            WHERE g.game_set IN ('regular_season','all_star')
              AND EXISTS (SELECT 1 FROM dashboard_player_game p
                WHERE p.graph_iri=a.graph_iri AND p.plate_appearances IS NULL)''')
            if E.PLAYER_PARTICIPATION.needs_compound_refresh(json.loads(text),implementation=implementation))
        # Missing metric dependencies need the same prompt handoff as missing
        # participation. Select only the owners' explicit missing/stale-proof
        # placeholders; a completed negative check is not a retry request.
        for table,code in (('metric_suite_boundary_admission','RUNNER_BOUNDARY_PROOF_MISSING_OR_STALE'),
                           ('metric_suite_count_admission','PITCH_COUNT_PROOF_MISSING_OR_STALE')):
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone():
                continue
            missing.update(row[0] for row in db.execute(f'''SELECT g.game_pk
                FROM {table} p JOIN game_dimension g USING(graph_iri)
                WHERE g.game_set='regular_season'
                  AND g.season=(SELECT max(season) FROM game_dimension WHERE game_set='regular_season')
                  AND json_extract(p.proof_json,'$.status')='withheld'
                  AND EXISTS (SELECT 1 FROM json_each(p.proof_json,'$.issues') issue
                    WHERE json_extract(issue.value,'$.code')=?)''',(code,)))
        # A player proof can exist yet still contain the few Empty Games
        # exclusions awaiting a repaired admission. Service those before the
        # general fingerprint sweep; unchanged terminal checks remain skipped
        # by tick(), so this does not keep retrying an unsupported case.
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dashboard_player_metric'").fetchone():
            empty_games={row[0] for row in db.execute('''SELECT DISTINCT g.game_pk
                FROM dashboard_player_metric p JOIN game_dimension g USING(graph_iri)
                WHERE g.game_set='regular_season' AND p.metric_id='empty-game-rate' AND p.complete=0
                  AND g.season=(SELECT max(season) FROM game_dimension WHERE game_set='regular_season')''')}
            missing.update(empty_games)
            if empty_game_priority is not None:empty_game_priority.update(empty_games)
        return missing


def tick(state, java, classpath, endpoint='http://127.0.0.1:3031/baseball-dev/query', *, games=()):
    control = Path(state)/'pipeline/control/mlb-game/admission-evidence'
    excluded = E.module(HERE/'work_scope.py', 'queued_work_scope').excluded_games(state)
    # The source repair owner can hand over its just-processed games before
    # SQL has published a snapshot containing the new promotion. All checks,
    # receipt identities and retry limits remain with the existing owner.
    submitted = {str(game) for game in games} - set(excluded)
    if any(not game.isdigit() for game in submitted):
        raise ValueError('Admission handoff requires numeric game identities')
    # A direct repair handoff belongs to its named games. An older SQL
    # exclusion must not take that slot and leave the new graph unchecked.
    empty_game_priority = set()
    waiting_participation = set()
    published_missing = set() if games else missing_player_games(
        state, empty_game_priority=empty_game_priority, waiting_participation=waiting_participation) - set(excluded)
    missing = published_missing | submitted
    pending = {}
    for path in control.glob('*.json'):
        if not path.stem.isdigit() or path.stem in excluded:
            continue
        if games and path.stem not in submitted:
            continue
        previous = E.read(path)
        if path.stem in missing or previous.get('status') in {'waiting-for-memory', 'partial-refreshed', 'failed'}:
            pending[path.stem] = (previous.get('checkedAtUtc', ''), path, previous)
    for game in missing - pending.keys():
        pending[game] = ('', control/(game+'.json'), {})
    if pending:
        versions = {family:E.module(HERE/(family+'-admission.py'), 'queued_'+family).fingerprint()
                    for family in E.FIELDS}
        version = hashlib.sha256(json.dumps(versions, sort_keys=True).encode()+E.fingerprint().encode()).hexdigest()
        inventory = E.module(E.ROOT/'scripts/pipeline/game_promotion_inventory.py', 'queued_inventory')
        outcomes = []; started = time.monotonic()
        for _, destination, previous in sorted(pending.values(), key=lambda row:(
                row[1].stem not in waiting_participation,
                row[1].stem not in empty_game_priority,
                row[1].stem not in published_missing, row[1].stem not in submitted,
                row[1].stem not in missing, row[0], row[1])):
            game = destination.stem
            owner = Path(state)/'pipeline/evidence/nifi/game-promotion'/game
            markers = [(E.read(p).get('promotedAtUtc', ''), p.name, p) for p in owner.glob('*.json')]
            if not markers:
                continue
            path = max(markers)[2]
            marker_sha = E.sha(path)
            same_input = (previous.get('promotionManifestSha256') == marker_sha
                          and previous.get('implementationSetSha256') == version)
            # SQL can still show a missing proof until the next publication.
            # Continue staged refreshes, but do not redo a terminal check.
            if same_input and previous.get('status') not in {'waiting-for-memory', 'partial-refreshed', 'refreshed', 'failed'}:
                continue
            failures = previous.get('failureAttempts', 0) if same_input else 0
            if failures >= 2:
                continue
            result = dict(gamePk=game, promotionManifestSha256=marker_sha,
                          implementationSetSha256=version, checkedAtUtc=datetime.now(timezone.utc).isoformat(),
                          rdfChanged=False, attempts=(previous.get('attempts', 0) if same_input else 0)+1,
                          failureAttempts=failures)
            try:
                promotion = inventory.validated_promotion_record(Path(state), path, game,
                                                                 inventory.query_index_contract_admission())
                preserved = E.preserve_interrupted_refresh(state, promotion, previous)
                if preserved:
                    result['preservedInterruptedEvidence'] = preserved
                # The owner returns after one productive family. Finish its
                # remaining stages while we still hold the same repair lease;
                # otherwise SQL can observe only the first half of the handoff.
                refreshed=[]
                for stage in range(6):
                    update=E.refresh_game(state, promotion, java, classpath, endpoint)
                    families=update.get('refreshed',[])
                    progress=bool(set(families)-set(refreshed))
                    refreshed=list(dict.fromkeys([*refreshed,*families]))
                    result.update(update,refreshed=refreshed,refreshStages=stage+1)
                    E.atomic(destination,result)
                    if update['status'] not in {'refreshed','partial-refreshed'}:
                        break
                    if not progress or (not games and time.monotonic()-started>=300):
                        break
                if result['status'] != 'waiting-for-memory':
                    result['failureAttempts'] = 0
            except (OSError, ValueError, RuntimeError) as error:
                result.update(status='failed', error=str(error), failureAttempts=failures+1)
            E.atomic(destination, result)
            outcomes.append(result)
            if (result['status'] in {'failed', 'waiting-for-memory'} or len(outcomes) >= 10
                    or time.monotonic()-started >= 300):
                break
        if outcomes:
            summary = dict(status='processed', processedGames=len(outcomes), resumedGame=outcomes[-1]['gamePk'],
                           resumedGames=[r['gamePk'] for r in outcomes],
                           refreshedGames=sum(bool(r.get('refreshed')) for r in outcomes),
                           outcomes={status:sum(r['status']==status for r in outcomes)
                                     for status in sorted({r['status'] for r in outcomes})})
            E.atomic(control/'latest.json', summary)
            return summary
    return {'status':'current', 'processedGames':0} if games else E.tick(state, java, classpath, endpoint=endpoint)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('state-root', 'java', 'jena-classpath'):
        parser.add_argument('--'+key, required=True, type=Path)
    parser.add_argument('--endpoint', default='http://127.0.0.1:3031/baseball-dev/query')
    parser.add_argument('--game-pk', action='append', default=[])
    args = parser.parse_args()
    print(json.dumps(tick(args.state_root, args.java, args.jena_classpath, args.endpoint, games=args.game_pk)))
