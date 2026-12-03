"""Recover named retired B1 witnesses through the existing NiFi repair owner.

September 30 answer 1 authorizes named-game recovery; the inventory records
exact interrupted-turn and replacement failures within EG1's named games.
This does not reopen completed Empty Games or run RML.
The unchanged B1 projection and player SHACL own the resulting decisions.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import urllib.request
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('batting_recovery_evidence', HERE/'admission-evidence.py')
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
P, B, ROOT = E.PLAYER_PARTICIPATION, E.PLAYER_PARTICIPATION.B, E.ROOT
FILES = E.module(ROOT/'scripts/pipeline/graph-pair-transaction.py', 'batting_recovery_files')
INVENTORY = HERE/'batting-witness-recovery.json'
CONTROL = 'pipeline/control/mlb-game/batting-witness-recovery'
DECISION = 'archive/design-records/metric-repair-scope-2026-09-30/answers.md'
TERMINAL = {'complete', 'withheld', 'source-unresolved', 'no-longer-needed'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def immutable_bytes(path, raw):
    # The existing game lock excludes writers. Publish a complete sibling
    # temporary file by atomic rename; a stopped write cannot poison retries.
    if path.exists():
        if path.read_bytes() != raw: raise ValueError('Immutable B1 recovery bytes changed')
        return
    FILES.atomic_bytes(path, raw)


def approved_cases():
    inventory = E.read(INVENTORY)
    for reference in inventory['authority']:
        if E.sha(ROOT/reference['path']) != reference['sha256']:
            raise ValueError('B1 recovery authority record changed')
    for package in ('metric-repair-scope-2026-09-30', 'mlb-game-history-repair-context-alignment',
                    'mlb-game-empty-game-completion'):
        if E.read(ROOT/'archive/design-records'/package/'review.json')['status'] != 'accepted':
            raise ValueError('B1 witness recovery authority is not accepted')
    eg1 = E.read(ROOT/'archive/design-records/mlb-game-empty-game-completion/candidate-inventory.json')
    candidates = {(g['gamePk'], p['player']) for g in eg1['games'] for p in g['excludedPlayerGames']
                  if p['reason'] == 'OFFICIAL_PA_POPULATION'}
    for case in inventory['games']:
        issue = case['recordedFailure']['issue']
        if issue.get('code') == 'OFFENSIVE_REPLACEMENT_WITHIN_TURN':
            # These exact replacement failures were recorded after EG1's
            # original player list. The standing recovery authority is for
            # named games; current proof and original census must still agree.
            if (case['gamePk'] not in {game for game, player in candidates}
                    or issue.get('atBatIndex') != case['atBatIndex']
                    or not B.integer(issue.get('eventIndex'))):
                raise ValueError('B1 replacement recovery lacks its exact named-game event')
        elif (case['gamePk'], case['player']) not in candidates:
            raise ValueError('B1 recovery player is outside the recorded PA-count inventory')
    return inventory['games']


def fingerprint():
    return digest([E.sha(Path(__file__)), E.sha(INVENTORY), P.fingerprint()])


def latest_promotion(state, game_pk):
    owner = state/'pipeline/evidence/nifi/game-promotion'/game_pk
    paths = list(owner.glob('*.json'))
    if not paths: raise ValueError('No existing game promotion')
    path = max(paths, key=lambda p: (E.read(p)['promotedAtUtc'], p.name))
    inventory = E.module(ROOT/'scripts/pipeline/game_promotion_inventory.py', 'batting_recovery_promotions')
    return inventory.validated_promotion_record(state, path, game_pk, inventory.query_index_contract_admission())


def matching_issue(issues, case):
    recorded = case.get('recordedFailure', {}).get('issue', {})
    if recorded.get('code') == 'OFFENSIVE_REPLACEMENT_WITHIN_TURN':
        return [i for i in issues if i.get('code') == recorded['code']
                and i.get('atBatIndex') == case['atBatIndex']
                and B.integer(recorded.get('eventIndex'))
                and i.get('eventIndex') == recorded['eventIndex']]
    return [i for i in issues if i.get('code') == 'UNRESOLVED_COMPLETED_RESULT'
            and i.get('atBatIndex') == case['atBatIndex'] and i.get('eventType') == case['eventType']]


def finished(previous, key):
    return previous.get('workKey') == key and (previous.get('status') in TERMINAL
                                              or previous.get('failureAttempts', 0) >= 2)


def next_game(state):
    version = fingerprint()
    scope = E.module(HERE/'work_scope.py', 'batting_recovery_scope')
    for case in approved_cases():
        pk = case['gamePk']
        if not scope.active(state, pk): continue
        promotion = latest_promotion(state, pk)
        key = digest(dict(case=case, promotion=promotion['promotionManifestSha256'], implementation=version))
        receipt = state/CONTROL/(pk+'.json')
        previous = E.read(receipt) if receipt.is_file() else {}
        if finished(previous, key): continue
        pointer = state/CONTROL/(pk+'.request.json')
        try: proof = P.load(E, state, promotion)
        except ValueError as error:
            E.atomic(receipt, dict(gamePk=pk, workKey=key, status='waiting-for-player-proof',
                error=str(error), checkedAtUtc=now()))
            continue
        person = next((p for p in (proof or {}).get('players', []) if p['player'] == case['player']), None)
        if proof is not None and person is None:continue
        if person is not None and (person.get('status') != 'withheld' or not matching_issue(person.get('issues', []), case)):
            E.atomic(receipt, dict(gamePk=pk, workKey=key, status='no-longer-needed', checkedAtUtc=now()))
            continue
        if person is not None and previous.get('workKey') == key and pointer.is_file():
            return dict(gamePk=pk, family='batting-witness-recovery')
        try: retained = P.retained_source(E, state, promotion)
        except (ValueError, KeyError, TypeError, IndexError) as error:
            E.atomic(receipt, dict(gamePk=pk, workKey=key, status='source-unresolved',
                error=str(error), checkedAtUtc=now(), rdfChanged=False))
            continue
        if retained is None: continue
        source, witness = retained
        resolved = False
        failure = dict(playerProofSha256=proof['proofSha256'], issues=person['issues']) if person else None
        try:
            if witness.get('kind') != 'retained-b1-census' or source.get('sourceSha256') != promotion['rawSha256']:
                raise ValueError('B1 recovery requires its original retained census')
            rows = [r for r in source['members'] if r['atBatIndex'] == case['atBatIndex']]
            if len(rows) != 1 or rows[0]['player'] != case['player'] or rows[0]['eventType'] != case['eventType']:
                raise ValueError('B1 recovery selected turn differs from the recorded player')
            if person is None:
                # An absent derived player proof must not prevent recovery of
                # an already named, exact source issue. This is not a negative
                # player judgment; the unchanged P.prove still decides it.
                original = E.read(Path(witness['path']))
                known = matching_issue(original.get('issues', []), case)
                if (E.sha(Path(witness['path'])) != witness['sha256'] or not known
                        or original.get('gamePk') != pk
                        or original.get('sourceSha256') != promotion['rawSha256']):
                    raise ValueError('B1 recovery without a player proof lacks its exact retained source issue')
                failure = dict(evidenceKind='retained-b1-source-issue',
                    sourceCensusSha256=witness['sha256'], issues=known, playerProofState='missing')
            if case.get('recordedFailure', {}).get('issue', {}).get('code') == 'OFFENSIVE_REPLACEMENT_WITHIN_TURN':
                original = E.read(Path(witness['path']))
                if E.sha(Path(witness['path'])) != witness['sha256'] or not matching_issue(original.get('issues', []), case):
                    raise ValueError('B1 replacement recovery differs from its original event index')
                if not matching_issue(source.get('issues', []), case):
                    # A retained response may already have resolved the census
                    # while the graph proof awaits refresh. Reuse that accepted
                    # projection with original counts; do not acquire again.
                    B.project_census(original, source, [case['atBatIndex']])
                    # Validate only this selected change without undoing other
                    # authorized projections already returned by the owner.
                    resolved = True
        except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
            E.atomic(receipt, dict(gamePk=pk, workKey=key, status='source-unresolved',
                error=str(error), checkedAtUtc=now(), rdfChanged=False))
            continue
        request = dict(gamePk=pk, case=case, workKey=key, implementationSha256=version,
            scopeDecision=DECISION, authority=E.read(INVENTORY)['authority'], promotion=promotion,
            currentFailure=failure,
            sourceCensus=source, retainedSourceEvidence=witness)
        if resolved: request['retainedCensusResolved'] = True
        request_sha = digest(request)
        request_path = state/CONTROL/'requests'/pk/(request_sha+'.json')
        if request_path.exists():
            if E.read(request_path) != request: raise ValueError('B1 recovery request changed')
        else: E.atomic(request_path, request)
        E.atomic(pointer, dict(path=str(request_path), requestSha256=request_sha))
        return dict(gamePk=pk, family='batting-witness-recovery')
    return None


def acquire(state, request, request_path):
    """At most two recorded GET attempts; reuse every retained response."""
    pk = request['gamePk']
    # The acquisition budget survives implementation/check request changes.
    scope_key = digest(dict(case=request['case'], promotion=request['promotion']['promotionManifestSha256']))
    directory = state/'pipeline/quarantine/mlb-game'/pk/('targeted-b1-witness-'+scope_key[:20])
    source, receipt, intent = (directory/name for name in ('input.json', 'acquisition.json', 'acquisition-intent.json'))
    if receipt.is_file():
        witness = E.read(receipt)
        if (witness.get('scopeKey') != scope_key or witness.get('path') != str(source)
                or not source.is_file() or E.sha(source) != witness.get('sha256')):
            raise ValueError('Recovered B1 response differs from its acquisition receipt')
        return witness
    directory.mkdir(parents=True, exist_ok=True)
    url = f'https://statsapi.mlb.com/api/v1.1/game/{pk}/feed/live'
    if not intent.is_file():
        retained = E.retained_raw_witness(state, request['promotion'])
        origin = dict(scopeKey=scope_key, requestPath=str(request_path), requestSha256=digest(request),
            scopeDecision=DECISION, gamePk=pk, url=url, startedAtUtc=now(),
            kind='retained-response-copy' if retained else 'targeted-reacquisition')
        if retained: origin['copiedFrom'] = retained
        origin['networkAttempts'] = []
        E.atomic(intent, origin)
    else:
        origin = E.read(intent)
        if origin.get('scopeKey') != scope_key: raise ValueError('B1 acquisition intent belongs to another request')
    if not source.is_file():
        retained = origin.get('copiedFrom')
        if retained:
            raw = Path(retained['path']).read_bytes()
            if B.sha(raw) != retained['sha256']: raise ValueError('Retained B1 response changed')
            immutable_bytes(source, raw)
        else:
            attempts = origin.setdefault('networkAttempts', [])
            if len(attempts) >= 2: raise ValueError('B1 source recovery exhausted its two recorded network attempts')
            attempt = dict(attempt=len(attempts)+1, startedAtUtc=now(), status='started')
            attempts.append(attempt)
            E.atomic(intent, origin)  # A stopped process still consumes this attempt.
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'Accept': 'application/json'}), timeout=60) as response:
                    raw = response.read(64*1024*1024+1)
                if len(raw) > 64*1024*1024: raise ValueError('B1 response exceeds its single-game size bound')
                immutable_bytes(source, raw)
            except (OSError, ValueError) as error:
                attempt.update(status='failed', error=str(error), finishedAtUtc=now())
                E.atomic(intent, origin)
                raise
            attempt.update(status='retained', sha256=B.sha(raw), finishedAtUtc=now())
            E.atomic(intent, origin)
    raw = source.read_bytes()
    if str(json.loads(raw).get('gamePk')) != pk: raise ValueError('Recovered B1 response belongs to another game')
    witness = dict(origin, path=str(source), sha256=B.sha(raw), acquiredAtUtc=now())
    E.atomic(receipt, witness)
    return witness


def preserve_prior(state, promotion, request_path):
    """Keep exact old negative evidence before the owner replaces its proof."""
    path = P.proof_path(E, state, promotion)
    if not path.is_file(): return
    destination = request_path.parent/(request_path.stem+'-prior-players')/E.sha(path)
    destination.mkdir(parents=True, exist_ok=True)
    for suffix in ('.source.json', '.shapes.ttl', '.report.ttl', '.json', '.receipt.json'):
        original = path.with_suffix(suffix); target = destination/('players'+suffix)
        if not original.is_file(): continue
        immutable_bytes(target, original.read_bytes())


def tick(state, game_pk, java, classpath, endpoint='http://127.0.0.1:3031/baseball-dev/query'):
    approved = next((c for c in approved_cases() if c['gamePk'] == game_pk), None)
    if approved is None: raise ValueError('Game is outside B1 witness recovery scope')
    pointer = E.read(state/CONTROL/(game_pk+'.request.json')); request_path = Path(pointer['path'])
    if not request_path.resolve().is_relative_to((state/CONTROL/'requests'/game_pk).resolve()):
        raise ValueError('B1 request escaped its game owner')
    request = E.read(request_path)
    if digest(request) != pointer['requestSha256'] or request['case'] != approved or request['gamePk'] != game_pk:
        raise ValueError('B1 recovery request contents changed')
    receipt = state/CONTROL/(game_pk+'.json'); previous = E.read(receipt) if receipt.is_file() else {}
    key = request['workKey']
    if finished(previous, key): return previous
    failures = previous.get('failureAttempts', 0) if previous.get('workKey') == key else 0
    result = dict(gamePk=game_pk, workKey=key, requestPath=str(request_path), requestSha256=digest(request),
        scopeDecision=DECISION, checkedAtUtc=now(), rdfChanged=False, failureAttempts=failures)
    try:
        if fingerprint() != request['implementationSha256']: raise ValueError('B1 recovery implementation changed')
        promotion = latest_promotion(state, game_pk)
        if promotion != request['promotion']: raise ValueError('B1 recovery promotion changed')
        scope = E.module(HERE/'work_scope.py', 'batting_recovery_execution_scope')
        if not scope.active(state, game_pk): raise ValueError('B1 recovery game is outside active scope')
        original = request['retainedSourceEvidence']
        provenance = dict(original)
        if not request.get('retainedCensusResolved'):
            witness = acquire(state, request, request_path)
            result['sourceWitness'] = witness
            raw = Path(witness['path']).read_bytes()
            if B.sha(raw) != witness['sha256']: raise ValueError('B1 witness changed before its census')
        try:
            if request.get('retainedCensusResolved'):
                source = request['sourceCensus']
                witness = original.get('additionalSourceEvidence', original)
                if E.sha(Path(witness['path'])) != witness['sha256']:
                    raise ValueError('Resolved B1 census witness changed')
            else:
                current = B.census(raw, game_pk)
                source = B.project_census(request['sourceCensus'], current, [approved['atBatIndex']])
                provenance['additionalSourceEvidence'] = witness
            result['sourceWitness'] = witness
        except (ValueError, KeyError, TypeError, IndexError) as error:
            result.update(status='source-unresolved', error=str(error))
        else:
            memory = E.module(ROOT/'scripts/pipeline/process_state.py', 'batting_recovery_memory').available_memory()
            if memory is not None and memory < 1024**3:
                result.update(status='waiting-for-memory', availableMemoryBytes=memory)
            else:
                if E.sha(Path(original['path'])) != original['sha256']:
                    raise ValueError('Original B1 census witness changed')
                provenance['sourceRecoveryRequest'] = dict(path=str(request_path), sha256=E.sha(request_path))
                preserve_prior(state, promotion, request_path)
                proof = P.prove(E, state, promotion, (source, provenance), java, classpath, endpoint)
                person = next(p for p in proof['players'] if p['player'] == approved['player'])
                result.update(status='complete' if person['status'] == 'admitted' else 'withheld',
                    player=approved['player'], atBatIndex=approved['atBatIndex'], playerStatus=person['status'],
                    issues=person.get('issues', []), playerProofSha256=E.sha(P.proof_path(E, state, promotion)))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError) as error:
        result.update(status='failed', error=str(error), failureAttempts=failures+1)
    E.atomic(receipt, result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-root', type=Path, required=True); parser.add_argument('--next', action='store_true')
    parser.add_argument('--game-pk'); parser.add_argument('--java', type=Path); parser.add_argument('--jena-classpath', type=Path)
    args = parser.parse_args()
    if args.next: print(json.dumps(next_game(args.state_root))); raise SystemExit(0)
    if not all((args.game_pk, args.java, args.jena_classpath)): parser.error('Execution requires game, Java and Jena')
    result = tick(args.state_root, args.game_pk, args.java, args.jena_classpath)
    print(json.dumps(result)); raise SystemExit(result['status'] == 'failed')
