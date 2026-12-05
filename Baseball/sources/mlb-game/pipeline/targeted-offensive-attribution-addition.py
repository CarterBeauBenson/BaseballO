"""A2/A3/D3: complete existing offensive attribution and contact memberships.

NiFi discovers requests from its prepared SQL and executes only the accepted
secondary-error, Walk/HBP, contact and defensive-indifference slices through the existing additive
transaction. Separately accepted A2R/A3R recover only missing scoped witnesses.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import time
from types import SimpleNamespace

from rdflib import Graph, Literal, Namespace, URIRef

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('a2_runner_owner', HERE/'targeted-runner-addition.py')
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
W, ROOT, C = R.W, R.ROOT, R.CONTEXT
SCORING = W.module(HERE/'scoring-admission.py', 'a2_scoring_owner')
CONTACT = W.module(HERE/'contact-continuation-admission.py', 'a3_contact_owner')
CONTACT_SLICE = W.module(HERE/'offensive-contact-slice.py', 'a3_contact_slice')
RECOVERY = W.module(HERE/'offensive-input-recovery.py', 'a23_input_recovery')
PRIORITY = W.module(HERE/'offensive-repair-priority.py', 'a23_repair_priority')
D2 = W.module(HERE/'defensive-indifference-running.py', 'd3_existing_independent_owner')
DECISION = 'archive/design-records/mlb-game-offensive-attribution-completion/review.json'
CONTACT_DECISION = CONTACT_SLICE.DECISION
INDEPENDENT_DECISION = 'archive/design-records/mlb-game-defensive-indifference-completion/review.json'
ERROR_MAPS = tuple(name for name in SCORING.MAPS if name.startswith('SecondaryError') or name == 'ErrorRuleMap')
AWARD_MAPS = W.MAPS + W.DEPENDENCY_MAPS
GAPS = {'UNRESOLVED_PROGRESS_ATTRIBUTION', 'UNRESOLVED_ERROR_ATTRIBUTION', 'COMPLETE_CONSEQUENCE_COALESCENCE'}
# A2 starts with Reach/Help; its accepted discovery scope is offensive
# exclusions. A binary result can be complete while these same PA facts still
# withhold another offensive result. Keep the explicit PA/affected-player gap
# join below; metric incompleteness alone never selects source facts.
METRICS = ('offensive-reach', 'hidden-help-rate', 'tfs', 'rally-kill-rate',
           'rally-kill-severity', 'opportunity-erosion', 'empty-game-damage',
           'contribution-path-diversity', 'run-construction-depth', 'run-construction-breadth',
           'empty-game-rate')
CONTROL = 'pipeline/control/mlb-game/offensive-attribution-addition'
SUCCESS = R.SUCCESS | {'not-applicable', 'no-supported-addition'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def owner():
    return SimpleNamespace(W=W, C=C, CONTROL=CONTROL, digest=digest, CONTACT_DECISION=CONTACT_DECISION)


def checked_json(text, expected):
    if hashlib.sha256(text.encode()).hexdigest() != expected:
        raise ValueError('Retained SQL evidence hash differs')
    return json.loads(text)


def working_database(state):
    # Same physical schema identity as materialize-dashboard.py. Published
    # snapshots deliberately omit these retained PA evidence tables.
    schemas = [(ROOT/'serving'/name).read_text(encoding='utf-8')
               for name in ('dashboard-schema.sql', 'metric-suite-schema.sql')]
    encoded = (json.dumps(schemas, sort_keys=True, separators=(',', ':'))+'\n').encode()
    return state/'serving/dashboard'/('working-'+hashlib.sha256(encoded).hexdigest()[:16]+'.sqlite')


def candidates(connection):
    """Discover only current offensive exclusions with explicit PA gaps."""
    result = []
    marks = ','.join('?' for _ in METRICS)
    query = f'''SELECT DISTINCT g.game_pk,g.graph_iri,s.state_json,s.state_sha256,
        a.proof_json,a.proof_sha256,c.input_sha256
        FROM game_dimension g JOIN metric_suite_input_state s USING(graph_iri)
        JOIN metric_suite_admission a USING(graph_iri)
        JOIN dashboard_checkpoint c USING(graph_iri)
        WHERE g.season=2026 AND g.game_set='regular_season' AND s.family='progress'
        AND EXISTS (SELECT 1 FROM dashboard_player_metric p WHERE p.graph_iri=g.graph_iri
            AND p.complete=0 AND p.metric_id IN ({marks})) ORDER BY g.game_pk'''
    for pk, graph, text, state_sha, proof_text, proof_sha, input_sha in connection.execute(query, METRICS):
        state = checked_json(text, state_sha); proof = checked_json(proof_text, proof_sha)
        excluded = {r[0] for r in connection.execute(f'''SELECT player FROM dashboard_player_metric
            WHERE graph_iri=? AND complete=0 AND metric_id IN ({marks})''', (graph, *METRICS))}
        # A PA can already have a settled batter result while its explicit
        # runner remains unresolved. A finite prepared affected-player list
        # can locate that repair; an absent/unknown list supplies no identity.
        # This chooses source inspection, never positive metric credit.
        rows = [r for r in state.get('unresolvedPlateAppearances', [])
                if excluded.intersection({r.get('player'), *(r.get('possiblePositivePlayers') or [])})
                and GAPS.intersection(r.get('gaps', []))]
        pas = sorted({r['plateAppearance'] for r in rows})
        if not proof.get('authoritativeRdfSha256'): continue
        # A C2 graph failure can precede progress attribution entirely. Its
        # exact, retained PA inventory may dispatch D3's existing selector,
        # but does not authorize the other slices or source acquisition.
        independent_pas = []
        player_proof_sha = None
        player_row = connection.execute('''SELECT proof_json,proof_sha256
            FROM dashboard_player_admission WHERE graph_iri=?''', (graph,)).fetchone()
        if player_row:
            player_proof = checked_json(*player_row)
            resolutions = player_proof.get('paResolutions', {})
            if (player_proof.get('authoritativeRdfSha256') == proof['authoritativeRdfSha256']
                    and resolutions.get('authoritativeRdfSha256') == proof['authoritativeRdfSha256']):
                independent_pas = sorted({r['plateAppearance'] for r in resolutions.get('plateAppearances', [])
                    if r.get('status') == 'withheld' and any(i.get('code') == 'PA_RESOLUTION_GRAPH_CONFORMANCE'
                        for i in r.get('issues', []))})
                if independent_pas: player_proof_sha = player_row[1]
        if not pas and not independent_pas: continue
        result.append(dict(gamePk=pk, graph=graph, plateAppearances=pas, unresolved=rows,
            independentPlateAppearances=independent_pas,
            authoritativeRdfSha256=proof['authoritativeRdfSha256'],
            sqlEvidence=dict(stateSha256=state_sha, admissionSha256=proof_sha, inputSha256=input_sha,
                             playerAdmissionSha256=player_proof_sha)))
    return result


def with_movements(connection, case):
    movements, contacts, batting = [], [], []
    requested = set(case['plateAppearances']) | set(case.get('independentPlateAppearances', []))
    for binding, binding_sha in connection.execute('''SELECT binding_json,binding_sha256
            FROM metric_suite_evidence WHERE graph_iri=?''', (case['graph'],)):
        row = checked_json(binding, binding_sha)
        if row.get('kind') == 'runner_movement' and row.get('plateAppearance') in requested:
            movements.append(row)
        if row.get('kind') == 'batted_play' and row.get('plateAppearance') in case['plateAppearances']:
            contacts.append(row)
        if row.get('kind') == 'plate_appearance' and row.get('entity') in requested:
            value = {key: row[key] for key in ('entity', 'paResult', 'paResultType', 'recognizedBattingResult') if key in row}
            if value not in batting: batting.append(value)
    movements.sort(key=digest)
    contacts.sort(key=digest)
    batting.sort(key=digest)
    return dict(case, movements=movements, battedPlays=contacts, battingResults=batting,
                sqlEvidence=dict(case['sqlEvidence'], movementsSha256=digest(movements),
                    battedPlaysSha256=digest(contacts), battingResultsSha256=digest(batting)))


def changed_batting_results(raw, game_pk, case):
    """Keep additive attribution from silently revising a retained B1 result."""
    retained = {}
    for row in case.get('battingResults', []):
        if row.get('recognizedBattingResult') == 'true' and row.get('paResultType'):
            retained.setdefault(row['entity'], set()).add(row['paResultType'])
    if not retained: return []
    conflicts = []
    # B1 owns source classification, including its reviewed compound cases.
    # This comparison only isolates a source revision; it does not correct it.
    for row in SCORING.B.census(raw, game_pk)['members']:
        types = retained.get(row['pa'], set())
        current = {row.get('resultType'), row.get('compoundResultType')} - {None}
        if types - current:
            conflicts.append(dict(plateAppearance=row['pa'], code='SOURCE_BATTING_RESULT_CHANGED',
                retainedResultTypes=sorted(types), sourceResultTypes=sorted(current)))
    return sorted(conflicts, key=lambda row: row['plateAppearance'])


def latest_promotion(state, game_pk):
    paths = list((state/'pipeline/evidence/nifi/game-promotion'/game_pk).glob('*.json'))
    if not paths: raise ValueError('No existing game promotion')
    path = max(paths, key=lambda p: (W.read(p)['promotedAtUtc'], p.name))
    marker = W.read(path)
    manifest_path = W.I.retained_artifact(state, game_pk, marker['rmlManifestSha256'], Path(marker['rmlManifest']))
    if W.sha(manifest_path) != marker['rmlManifestSha256']:
        raise ValueError('Current promotion has no exact retained mapping manifest')
    manifest = W.read(manifest_path)
    return dict(path=str(path), sha256=W.sha(path), authoritativeRdfSha256=manifest['outputSha256'])


def retained_witnesses(state, game_pk):
    """Find original bytes by recorded owner hash, including surviving copies.

    A selection context is never a response. References to retired quarantine
    paths may be recovered only from byte-identical game-owned response files.
    """
    records = list((state/'pipeline/evidence/nifi/game-promotion'/game_pk).glob('*.json'))
    records += list((state/'pipeline/control/mlb-game').glob('*/'+game_pk+'.json'))
    expected = {}
    for path in sorted(records):
        if CONTROL in path.as_posix(): continue
        value = W.read(path)
        witnesses = [value.get('sourceWitness', {}), value.get('retainedSourceEvidence', {}),
                     value.get('targetedAddition', {}).get('sourceWitness', {})]
        if value.get('rawSha256'): witnesses.append(dict(sha256=value['rawSha256']))
        for witness in witnesses:
            sha = witness.get('sha256')
            if not isinstance(sha, str) or len(sha) != 64: continue
            expected.setdefault(sha, []).append(dict(path=str(path), sha256=W.sha(path),
                                                     sourcePath=witness.get('path')))
    roots = [state/'pipeline/quarantine/mlb-game'/game_pk, state/'pipeline/evidence/mlb-game'/game_pk,
             ROOT/'data/raw']
    paths = set()
    for refs in expected.values():
        for ref in refs:
            if ref.get('sourcePath'): paths.add(Path(ref['sourcePath']))
    for root in roots[:2]:
        for pattern in ('*/input.json', '*/game.json'): paths.update(root.glob(pattern))
    paths.update(roots[2].glob('**/*'+game_pk+'*.json'))
    found = {}
    for path in sorted(paths):
        if not path.is_file() or path.name == 'game-context.json': continue
        if not any(path.resolve().is_relative_to(root.resolve()) for root in roots): continue
        sha = W.sha(path)
        if sha not in expected or sha in found: continue
        document = W.read(path)
        if str(document.get('gamePk')) != game_pk or C.CONTEXT_KEY in document: continue
        provenance = expected[sha][0]
        found[sha] = dict(kind='retained-response', gamePk=game_pk, path=str(path), sha256=sha,
                          provenance=provenance)
    for recovered in RECOVERY.retained(owner(), state, game_pk):
        found.setdefault(recovered['sha256'], recovered)
    return list(found.values())


def matching_referent(source, rows, records=None):
    expected_type = {'SafeProcess': 'hasSafeType', 'OutProcess': 'hasOutType', 'RunProcess': 'hasRunType'}[source['outcome']]
    matches = [r for r in rows if r.get('resolution') == source['resolution']]
    if not matches: return False
    # Every stored binding for this resolution must agree with the retained
    # source's existing referents. Source SHACL then checks the live graph.
    return all(r.get('act') == source['act'] and r.get('runner') == source['player']
        and r.get('plateAppearance') == source['pa'] and r.get(expected_type) == 'true'
        and r.get('record') in (records or {source['act'].replace('/runner-act/movement/', '/runner-record/')})
        and r.get('originCode') == source['origin'] and r.get('destinationCode') == source['destination']
        for r in matches)


def independent_accepted():
    review = ROOT/INDEPENDENT_DECISION
    return review.is_file() and W.read(review).get('status') == 'accepted'


def independent_rows(raw, game_pk, document, referents, movements):
    plays = {str(p['atBatIndex']):p for p in document['liveData']['plays']['allPlays']}
    selected = []
    for row in D2.select(raw, game_pk):
        # The shared selector also implements EG6 blocked-strike/pickoff
        # cases. D3 authorizes only its original explicit D2 classification.
        play = plays[row['atBatIndex']]
        runner = play['runners'][int(row['runnerIndex'])]
        index = runner.get('details', {}).get('playIndex')
        events = [e for e in play['playEvents'] if e.get('index') == index]
        if (runner.get('details', {}).get('eventType') != 'defensive_indiff'
                or len(events) != 1 or events[0].get('details', {}).get('eventType') != 'defensive_indiff'):
            continue
        act = W.C.B.BASE+'data/game/'+game_pk+'/runner-act/movement/'+row['atBatIndex']+'/'+row['runnerIndex']
        matches = [r for r in referents.values() if r['act'] == act and r.get('stealAttempt') is True]
        if len(matches) != 1: continue
        current = [r for r in movements if r.get('resolution') == matches[0]['resolution']]
        if not current or any(r.get('episode') != matches[0]['episode'] for r in current): continue
        if any(r.get('independentStealAct') and r['independentStealAct'] != act for r in current): continue
        if any(r.get('independentStealAct') == act for r in current): continue
        selected.append(row)
    return selected


def select(raw, game_pk, case, *, allow_independent=False):
    document = json.loads(raw)
    game = document.get('gameData', {}).get('game', {})
    if str(document.get('gamePk')) != game_pk or str(game.get('season')) != '2026' or game.get('type') != 'R':
        raise ValueError('A2 requires its exact 2026 regular-season response')
    if W.C.B.SOURCE.reconcile(raw, game_pk)['blockingIssues']:
        raise ValueError('A2 retained source is not reconciled')
    census = R.P.R.census(raw, game_pk)
    conflicts = changed_batting_results(raw, game_pk, case)
    blocked = {row['plateAppearance'] for row in conflicts}
    requested = set(case['plateAppearances']) - blocked; rows = case['movements']
    independent_requested = (requested | set(case.get('independentPlateAppearances', []))) - blocked
    # H10 preserves each original record while canonicalizing only its world
    # referent. Accept aliases solely from the existing source-owned selector.
    records = {}
    for play in document['liveData']['plays']['allPlays']:
        pa = str(play['atBatIndex'])
        if census['game']+'/plate-appearance/'+pa not in independent_requested: continue
        for row in C.runner_episode_evidence(play, pa).get('runnerEpisodeRecords', []):
            resolution = census['game']+'/runner-resolution/'+row['resolutionKind']+'/'+pa+'/'+row['runnerIndex']
            records.setdefault(resolution, set()).add(census['game']+'/runner-record/'+pa+'/'+row['recordIndex'])
    referents = {r['resolution']: r for r in census['resolutions']
                 if r['pa'] in independent_requested and matching_referent(r, rows, records.get(r['resolution']))}
    attribution_referents = {key: r for key, r in referents.items() if r['pa'] in requested}
    scoring = SCORING.select(raw, game_pk)
    errors = []
    for row in scoring['secondaryErrors']:
        if row['resolution'] not in attribution_referents: continue
        current = [r for r in rows if r.get('resolution') == row['resolution']]
        keys = {'secondaryError': 'error', 'errorJudgment': 'judgment', 'errorDecision': 'decision', 'errorContactPlay': 'contactPlay'}
        if any(r.get(k) and r[k] != row.get(v) for r in current for k, v in keys.items()): continue
        if all(any(r.get(k) == row.get(v) for r in current) for k, v in keys.items() if row.get(v)): continue
        errors.append(row)
    document[C.CONTEXT_KEY] = {'runnerHistoryReconciliation': C.personal_runner_histories(raw)}
    awards = []
    for play in document['liveData']['plays']['allPlays']:
        pa = str(play['atBatIndex']); pa_iri = census['game']+'/plate-appearance/'+pa
        result = play.get('result', {}).get('eventType')
        if pa_iri not in requested or result not in {'walk', 'intent_walk', 'hit_by_pitch'}: continue
        selected = []
        for row in C.runner_metric_evidence(play, pa, '2026', document=document)['awardAdvances']:
            resolution = census['game']+'/runner-resolution/'+row['resolutionKind']+'/'+pa+'/'+row['runnerIndex']
            if resolution not in referents: continue
            current = [r for r in rows if r.get('resolution') == resolution]
            if any((r.get('award') and r['award'] != pa_iri+'/result') or
                   (r.get('awardRule') and r['awardRule'] != row['ruleIri']) for r in current): continue
            if any(r.get('award') == pa_iri+'/result' and r.get('awardRule') == row['ruleIri'] for r in current): continue
            selected.append(row)
        if selected:
            awards.append(dict(atBatIndex=pa, resultClass=W.C.B.RESULTS[result], awardAdvances=selected,
                               **W.selected_dependencies(play, pa, selected)))
    contact = CONTACT_SLICE.select(owner(), raw, document, case, attribution_referents)
    independent = independent_rows(raw, game_pk, document, referents, rows) if allow_independent and independent_accepted() else []
    if not errors and not awards and not contact and not independent:
        if conflicts: raise ValueError('Additive repair cannot revise retained batting results: '+json.dumps(conflicts, sort_keys=True))
        return None
    selected_resolutions = {r['resolution'] for r in errors}
    selected_resolutions.update(census['game']+'/runner-resolution/'+r['resolutionKind']+'/'+r['atBatIndex']+'/'+r['runnerIndex']
                               for item in awards for r in item['awardAdvances'])
    if contact:
        selected_resolutions.update(census['game']+'/runner-resolution/'+r['resolutionKind']+'/'+r['atBatIndex']+'/'+r['runnerIndex']
            for p in contact['census']['plays'] for r in p['links'])
    independent_acts = {census['game']+'/runner-act/movement/'+r['atBatIndex']+'/'+r['runnerIndex'] for r in independent}
    selected_resolutions.update(r['resolution'] for r in referents.values() if r['act'] in independent_acts)
    result = dict(secondaryErrors=errors, awards=awards,
                  referents=[referents[key] for key in sorted(selected_resolutions)])
    if contact: result['contact'] = contact
    if independent:
        result.update(independent=independent, independentSourceSha256=hashlib.sha256(raw).hexdigest())
    if conflicts: result['withheldPlateAppearances'] = conflicts
    return result


def execution_inputs(raw, game_pk, selected, context, mapping):
    if selected.get('independent') and not independent_accepted(): raise ValueError('D3 is not accepted')
    venue = str(json.loads(raw)['gameData']['venue']['id'])
    if not venue.isdecimal(): raise ValueError('A2 source venue identity is invalid')
    plays = [{C.CONTEXT_KEY: {key: item[key] for key in
        ('awardAdvances', 'runnerEpisodes', 'runnerEpisodeRecords', 'safeDecisionDestinations') if key in item}}
        for item in selected['awards']]
    plays += [{C.CONTEXT_KEY: {key: item[key] for key in ('battedRunnerResolutions','runnerEpisodes','runnerEpisodeRecords')}}
              for item in selected.get('contact', {}).get('context', [])]
    if selected.get('independent'):
        plays.append({C.CONTEXT_KEY: dict(defensiveIndifferenceActs=selected['independent'])})
    W.atomic(context, dict(gamePk=int(game_pk), gameData=dict(venue=dict(id=int(venue))),
        liveData=dict(plays=dict(allPlays=plays)),
        **{C.CONTEXT_KEY: dict(secondaryErrors=selected['secondaryErrors'])}))
    names = (ERROR_MAPS if selected['secondaryErrors'] else ()) + (AWARD_MAPS if selected['awards'] else ())
    if selected.get('contact'): names += CONTACT_SLICE.MAPS
    if selected.get('independent'): names += D2.MAPS
    W.A.subset_mapping(game_pk, mapping, names)
    sliced = Graph().parse(mapping); rml = Namespace('http://semweb.mmlab.be/ns/rml#')
    # The only selected RootSource map emits a constant ErrorRule. Its JSON
    # root is also present in the minimal context, avoiding a new raw copy.
    for subject in list(sliced.subjects(rml.source, Literal('game.json'))):
        if not str(subject).endswith('#RootSource'): raise ValueError('Unexpected A2 raw logical source')
        sliced.set((subject, rml.source, Literal('game-context.json')))
    text = sliced.serialize(format='turtle').replace('{$.gameData.venue.id}', venue)
    mapping.write_text(text, encoding='utf-8', newline='\n')


def shapes(game_pk, selected):
    parts = [SCORING.shapes(dict(secondaryErrors=selected['secondaryErrors']))]
    if selected.get('contact'): parts.append(CONTACT.shape_text(selected['contact']['census']))
    if selected.get('independent'): parts.append(D2.shapes(game_pk,selected['independent']))
    base = W.C.B.BASE+'data/game/'+game_pk
    for item in selected['awards']:
        pa = base+'/plate-appearance/'+item['atBatIndex']
        for row in item['awardAdvances']:
            suffix = item['atBatIndex']+'/'+row['runnerIndex']
            values = dict(RESULT=pa+'/result', RESULT_CLASS=item['resultClass'], PA=pa,
                ACT=base+'/runner-act/movement/'+suffix, PLAYER=W.C.B.BASE+'data/player/'+row['runnerId'],
                RULE=row['ruleIri'], EDITION=row['ruleEditionIri'], RECORD=base+'/runner-record/'+suffix,
                RULE_IDENTIFIER=row['ruleIdentifierIri'], EDITION_IDENTIFIER=row['ruleEditionIdentifierIri'],
                RULE_CODE=Literal(row['ruleCode']).n3(), EDITION_LABEL=Literal(row['ruleEditionIdentifier']).n3())
            text = W.SHAPE.read_text(encoding='utf-8')
            for key, value in values.items(): text = text.replace('__'+key+'__', value)
            parts.append(text)
    for row in selected['referents']:
        text = R.SHAPE.read_text(encoding='utf-8')
        for key in ('act', 'pa', 'player', 'resolution', 'outcome'):
            text = text.replace('__'+key.upper()+'__', row[key])
        parts.append(text)
    return '\n'.join(parts)


def decisions(selected):
    result = dict(decision=DECISION)
    if selected.get('contact'): result['contactDecision'] = CONTACT_DECISION
    if selected.get('independent'): result['independentDecision'] = INDEPENDENT_DECISION
    return result


def project_census(field, source, selected):
    if field == 'contactContinuationAdmission' and selected.get('contact'):
        return CONTACT_SLICE.project(source, selected['contact'], CONTACT)
    if field == 'runnerResolutionAdmission' and selected.get('independent'):
        acts = {source['game']+'/runner-act/movement/'+r['atBatIndex']+'/'+r['runnerIndex'] for r in selected['independent']}
        current = {r['act']:r for r in selected['referents'] if r['act'] in acts}
        updated = copy.deepcopy(source); changed = []; seen = []
        for row in updated['resolutions']:
            if row['act'] not in acts: continue
            now = current.get(row['act'], {})
            if now.get('stealAttempt') is not True or any(now.get(k) != v for k,v in row.items() if k != 'stealAttempt'):
                raise ValueError('D3 retained resolution identity or outcome differs from its source')
            seen.append(row['act'])
            if row.get('stealAttempt') is not True:
                row['stealAttempt'] = True; changed.append(row['act'])
        if len(seen) != len(acts) or set(seen) != acts:
            raise ValueError('D3 retained census lacks the exact selected resolution inventory')
        if not changed: return None
        return updated, R.P.R.shape_text(updated), dict(decision=INDEPENDENT_DECISION,
            retainedSourceSha256=selected['independentSourceSha256'], updatedActTypes=sorted(changed))
    return None


def revalidate(*args):
    return W.revalidate(*args, shape_text=shapes, decisions=decisions(args[6]), project_census=project_census)


def fingerprint():
    paths = [Path(__file__), ROOT/DECISION, ROOT/CONTACT_DECISION, Path(SCORING.__file__), SCORING.SHAPE,
             R.SHAPE, Path(CONTACT.__file__), CONTACT.SHAPE, Path(CONTACT_SLICE.__file__), Path(RECOVERY.__file__),
             HERE/'duplicate-runner-correction.py', HERE/'duplicate-runner-correction.json',
             ROOT/INDEPENDENT_DECISION, Path(D2.__file__), D2.SHAPE]
    return digest([W.sha(path) for path in paths]+[W.fingerprint()])


def finished(previous, request_sha):
    return previous.get('requestSha256') == request_sha and (
        previous.get('status') in SUCCESS or previous.get('attempts', 0) >= 2)


def selection_identity(selected):
    value = json.loads(json.dumps(selected))
    if value.get('contact'): value['contact']['census'].pop('sourceSha256', None)
    value.pop('independentSourceSha256', None)
    return value


def identity_pending(state, game_pk):
    # H10 is bound to its exact old graph. Another otherwise authorized
    # addition must not invalidate that baseline while its owner is pending.
    if W.read(HERE/'duplicate-runner-correction.json')['gamePk'] != game_pk: return False
    correction = W.module(HERE/'duplicate-runner-correction.py', 'a23_identity_dependency')
    return correction.pending(state)


def next_game(state, *, limit=25):
    if W.read(ROOT/DECISION)['status'] != 'accepted': raise ValueError('A2 is not accepted')
    if W.read(ROOT/CONTACT_DECISION)['status'] != 'accepted': raise ValueError('A3/A2R/A3R is not accepted')
    database = working_database(state)
    if not database.is_file(): return None
    with sqlite3.connect(database.as_uri()+'?mode=ro', uri=True) as connection:
        connection.execute('BEGIN')
        return discover(state, connection, limit=limit)


def discover(state, connection, *, limit):
    pending = candidates(connection)
    version = fingerprint(); control = state/CONTROL; cursor = control/'cursor.json'
    after = W.read(cursor).get('after', '') if cursor.is_file() else ''
    pending = PRIORITY.ordered(connection, pending, METRICS, after)
    started = time.monotonic()
    for case in pending[:limit]:
        pk = case['gamePk']; W.atomic(cursor, dict(after=pk))
        if not W.A.SCOPE.active(state, pk): continue
        if identity_pending(state, pk): continue
        request_path = control/(pk+'.request.json'); receipt_path = control/(pk+'.json')
        previous = W.read(receipt_path) if receipt_path.is_file() else {}
        try:
            promotion = latest_promotion(state, pk)
            if promotion['authoritativeRdfSha256'] != case['authoritativeRdfSha256']: continue
            case = with_movements(connection, case)
            if not case['movements']: continue
            witnesses = retained_witnesses(state, pk)
            discovery_sha = digest(dict(case=case, promotion=promotion, witnesses=witnesses, implementation=version))
            if previous.get('discoverySha256') == discovery_sha and (
                    previous.get('status') in SUCCESS or previous.get('attempts', 0) >= 2): continue
            request = dict(case=case, promotion=promotion, discoverySha256=discovery_sha, implementationSha256=version)
            selected = None; selection_issues = []
            for witness in witnesses:
                # All witnesses here already exist and are hash-verified. D3
                # can reuse a prior authorized recovery, but cannot acquire.
                try: candidate = select(Path(witness['path']).read_bytes(), pk, case, allow_independent=True)
                except (ValueError, KeyError) as error:
                    selection_issues.append(dict(sourceSha256=witness['sha256'], error=str(error))); continue
                if candidate:
                    if selected and selection_identity(candidate) != selection_identity(selected):
                        raise ValueError('Retained witnesses disagree on the selected offensive facts')
                    if selected is None:
                        selected = candidate; request.update(sourceWitness=witness, selected=selected)
            if selected or (not witnesses and case['plateAppearances']):
                if not witnesses:
                    # A missing response licenses only the separately accepted
                    # recovery choice, never a guessed source interpretation.
                    request['recoveryScopes'] = ['A2R'] + (['A3R'] if case.get('battedPlays') else [])
                    request['missingRetainedWitnesses'] = True
                RECOVERY.save_request(owner(), state, request)
                return dict(gamePk=pk, requestSha256=request['requestSha256'], family='offensive-attribution')
            W.atomic(receipt_path, dict(gamePk=pk, status='no-supported-addition', discoverySha256=discovery_sha,
                implementationSha256=version, checkedAtUtc=W.TX.now(), sourceWitnesses=witnesses,
                selectionIssues=selection_issues, unresolved=case['unresolved'],
                independentPlateAppearances=case.get('independentPlateAppearances', [])))
        except (ValueError, KeyError, OSError) as error:
            W.atomic(receipt_path, dict(gamePk=pk, status='discovery-deferred', error=str(error), checkedAtUtc=W.TX.now()))
        if time.monotonic()-started >= 30: break
    return None


def reconcile_recovered(state, request, raw, selected):
    """Reuse B1's original PA/roster/count comparison; emit no new proof."""
    evidence = W.module(HERE/'admission-evidence.py', 'a23_recovery_evidence')
    pk = request['case']['gamePk']
    promotion = W.I.validated_promotion_record(state, Path(request['promotion']['path']), pk,
                                              W.I.query_index_contract_admission())
    prior = evidence.PLAYER_PARTICIPATION.retained_source(evidence, state, promotion)
    if prior is None: raise ValueError('Recovered offensive source lacks its retained B1 count witness')
    source, witness = prior
    indices = {int(p['atBatIndex']) for p in selected['awards']}
    indices.update(int(p['atBatIndex']) for p in selected['secondaryErrors'])
    indices.update(int(p['atBatIndex']) for p in selected.get('contact', {}).get('census', {}).get('plays', []))
    indices.update(int(p['atBatIndex']) for p in selected.get('independent', []))
    batting = evidence.PLAYER_PARTICIPATION.B
    batting.project_census(source, batting.census(raw, pk), sorted(indices))
    return dict(retainedSourceEvidence=witness, sourceSha256=hashlib.sha256(raw).hexdigest(),
                plateAppearances=sorted(indices), mode='existing-b1-scoped-count-comparison')


def tick(state, game_pk, java, mapper, classpath):
    control = state/CONTROL; request = W.read(control/(game_pk+'.request.json'))
    receipt = control/(game_pk+'.json'); previous = W.read(receipt) if receipt.is_file() else {}
    request_sha = request['requestSha256']
    result = dict(gamePk=game_pk, decision=DECISION, requestSha256=request_sha,
        discoverySha256=request['discoverySha256'],
        implementationSha256=request['implementationSha256'], sourceWitness=request.get('sourceWitness'),
        checkedAtUtc=W.TX.now(), attempts=previous.get('attempts', 0)+1 if previous.get('requestSha256') == request_sha else 1)
    try:
        if W.read(ROOT/DECISION)['status'] != 'accepted': raise ValueError('A2 is not accepted')
        if digest({key: value for key, value in request.items() if key != 'requestSha256'}) != request_sha:
            raise ValueError('A2 request contents changed')
        if request.get('immutableRequest') and W.read(RECOVERY.request_path(owner(), state, request)) != request:
            raise ValueError('A2 immutable request changed')
        if request['case']['gamePk'] != game_pk: raise ValueError('A2 request game differs')
        if finished(previous, request_sha):
            RECOVERY.retire(owner(), state, previous)
            return previous
        if not W.A.SCOPE.active(state, game_pk): raise ValueError('Game is outside active scope')
        if identity_pending(state, game_pk):
            result.update(status='waiting-for-identity-correction', attempts=0)
            W.atomic(receipt, result); return result
        if fingerprint() != request['implementationSha256'] or latest_promotion(state, game_pk) != request['promotion']:
            result.update(status='rediscovery-required', attempts=0, error='Implementation or base promotion changed')
            W.atomic(receipt, result); return result
        witness = request.get('sourceWitness')
        if request.get('recoveryScopes'):
            if W.read(ROOT/CONTACT_DECISION)['status'] != 'accepted': raise ValueError('A2R/A3R is not accepted')
            expected = ['A2R'] + (['A3R'] if request['case'].get('battedPlays') else [])
            if (request['recoveryScopes'] != expected or request.get('missingRetainedWitnesses') is not True
                    or request.get('recoveryDecision') != CONTACT_DECISION):
                raise ValueError('Recovery is outside its exact missing-input scope')
            # Another owner may have retained the response after discovery.
            existing = retained_witnesses(state, game_pk)
            witness = existing[0] if existing else RECOVERY.acquire(owner(), state, request)
        if witness is None: raise ValueError('A2 request lacks its source witness')
        result['sourceWitness'] = witness
        provenance = witness['provenance']
        if W.sha(Path(provenance['path'])) != provenance['sha256']: raise ValueError('Retained source provenance changed')
        raw = Path(witness['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != witness['sha256']: raise ValueError('Retained response changed')
        # Only an immutable discovery selection over bytes already retained
        # at that time may use D3. A current recovery request cannot borrow
        # its acquisition authority even if another owner supplies the bytes.
        allow_independent = (request.get('immutableRequest') is True and not request.get('recoveryScopes')
            and request.get('sourceWitness') == witness and 'selected' in request)
        selected = select(raw, game_pk, request['case'], allow_independent=allow_independent)
        if not selected:
            result.update(status='no-supported-addition', rdfChanged=False)
            W.atomic(receipt, result); return result
        if 'selected' in request and selected != request['selected']: raise ValueError('A2 selected rows changed')
        if selected.get('withheldPlateAppearances'):
            result['withheldPlateAppearances'] = selected['withheldPlateAppearances']
        if witness.get('kind') == 'targeted-reacquisition':
            result['sourceReconciliation'] = reconcile_recovered(state, request, raw, selected)
        result.update(W.add_game(state, game_pk, witness, java, mapper, classpath, repair=dict(
            decisions=decisions(selected), select=lambda raw, pk: select(raw, pk, request['case'],allow_independent=allow_independent),
            execution_inputs=execution_inputs, revalidate=revalidate,
            retain_source_projection=bool(selected.get('contact') or selected.get('independent')),
            validation_scope='a2-a3-d3-selected-offensive-facts-and-retained-admissions')))
    except Exception as error: result.update(status='failed', error=str(error))
    W.atomic(receipt, result)
    RECOVERY.retire(owner(), state, result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-root', type=Path, required=True); parser.add_argument('--next', action='store_true')
    parser.add_argument('--game-pk')
    for name in ('java', 'mapper', 'jena-classpath'): parser.add_argument('--'+name, type=Path)
    args = parser.parse_args()
    if args.next: print(json.dumps(next_game(args.state_root))); raise SystemExit(0)
    if not all((args.game_pk, args.java, args.mapper, args.jena_classpath)):
        parser.error('Execution requires game, Java, mapper and Jena')
    result = tick(args.state_root, args.game_pk, args.java, args.mapper, args.jena_classpath)
    print(json.dumps(result)); raise SystemExit(result['status'] == 'failed')
