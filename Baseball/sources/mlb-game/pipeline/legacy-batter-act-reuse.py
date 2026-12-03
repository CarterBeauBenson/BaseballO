"""Q4L source-owned identity selection for retained, additive repairs only."""
import copy
import importlib.util
import json
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, URIRef

HERE = Path(__file__).resolve().parent


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value


SCORING = module(HERE/'scoring-admission.py', 'q4l_scoring')
B, C = SCORING.B, SCORING.B.CONTEXT
CLOCK = module(HERE/'clock-admission.py', 'q4l_clock')
BASE, OBO, CCO = map(Namespace, (B.BASE, 'http://purl.obolibrary.org/obo/',
                               'https://www.commoncoreontologies.org/'))
DECISION = 'archive/design-records/mlb-game-legacy-batter-act-identity-reuse/review.json'
MAPS = ('BatterActMap', 'BatterRoleMap', 'BatterRoleStasisMap', 'BatterRoleStasisIntervalMap',
        'PlateAppearanceCoreContainmentMap') + tuple(
    'AutomaticCount'+part+'Map' for part in ('Process', 'PAContainment', 'Judgment', 'Decision',
                                           'Rule', 'Record', 'RecordIdentifier', 'PriorPitch', 'NextPitch')) + tuple(
    name for name in SCORING.MAPS if name.startswith('OfficialPA'))


def _existing_identity(graph, row, terminal, earlier):
    """Resolve an existing IRI, without deciding source participation anew."""
    pa, player = URIRef(row['pa']), URIRef(B.BASE+'data/player/'+terminal['playerId'])
    role = URIRef(str(player)+'/role/batter')
    acts = {a for a in graph.subjects(OBO.BFO_0000132, pa) if (a, RDF.type, BASE.BatterAct) in graph}
    acts.update(a for a in graph.objects(pa, OBO.BFO_0000117) if (a, RDF.type, BASE.BatterAct) in graph)
    candidates = {a for a in acts if (a, OBO.BFO_0000055, role) in graph}
    if len(candidates) != 1:
        raise ValueError('NO_UNIQUE_EXISTING_TERMINAL_BATTER_ACT')
    act = candidates.pop()
    if act != URIRef(row['pa']+'/batter-act'):
        raise ValueError('NO_LEGACY_IDENTITY_TO_PRESERVE')
    required = {(act, RDF.type, BASE.BatterAct), (act, OBO.BFO_0000132, pa),
                (pa, OBO.BFO_0000117, act), (act, OBO.BFO_0000057, player),
                (act, OBO.BFO_0000055, role), (role, RDF.type, BASE.BatterRole),
                (role, OBO.BFO_0000197, player)}
    if (not all(t in graph for t in required)
            or set(graph.objects(act, OBO.BFO_0000055)) != {role}
            or set(graph.objects(act, OBO.BFO_0000057)) != {player}
            or set(graph.objects(role, OBO.BFO_0000197)) != {player}
            or {p for p in graph.objects(act, OBO.BFO_0000132) if (p, RDF.type, BASE.PlateAppearance) in graph} != {pa}):
        raise ValueError('EXISTING_BATTER_IDENTITY_CONFLICT')
    earlier_act = URIRef(earlier['actIri'])
    if acts - {act, earlier_act} or any(graph.triples((URIRef(terminal['actIri']), None, None))):
        raise ValueError('COMPETING_BATTER_ACT_IDENTITY')
    # Only stable source-owned action identities are joined here. Q4 already
    # reconciled who received each pitch; owning SHACL checks their semantics.
    game = row['pa'].split('/plate-appearance/')[0]
    expected = {URIRef(game+'/act/'+kind+'/'+pid) for pid in terminal['pitchIds'] for kind in ('swing', 'bunt')}
    expected.update(URIRef(game+'/pitch/'+pid) for pid in terminal['pitchIds'])
    children = set(graph.subjects(OBO.BFO_0000132, act)) | set(graph.objects(act, OBO.BFO_0000117))
    if not children <= expected:
        raise ValueError('UNACCOUNTED_EXISTING_BATTER_CHILD')
    for child in children:
        if (child, RDF.type, BASE.PitchAct) in graph:
            if (child, OBO.BFO_0000132, pa) not in graph:
                raise ValueError('EXISTING_PITCH_MEMBERSHIP_CONFLICT')
        elif not any((child, RDF.type, kind) in graph for kind in (BASE.SwingAct, BASE.BuntAct)):
            raise ValueError('UNSUPPORTED_EXISTING_BATTER_CHILD')
        else:
            if (set(graph.objects(child, OBO.BFO_0000055)) != {role}
                    or (child, OBO.BFO_0000057, player) not in graph):
                raise ValueError('EXISTING_BATTER_CHILD_PERSON_CONFLICT')
        parents = {p for p in graph.objects(child, OBO.BFO_0000132) if (p, RDF.type, BASE.BatterAct) in graph}
        if parents - {act}:
            raise ValueError('EXISTING_BATTER_CHILD_REASSIGNMENT')
        required.update(t for t in graph.triples((child, None, None))
                        if t[1] in {RDF.type, OBO.BFO_0000132, OBO.BFO_0000055, OBO.BFO_0000057})
    return dict(atBatIndex=row['atBatIndex'], plateAppearance=row['pa'], player=str(player), role=str(role),
                canonicalAct=terminal['actIri'], retainedAct=str(act), pitchIds=terminal['pitchIds'],
                preservedChildren=sorted(map(str, children)),
                existingTriples=sorted([[str(v) for v in t] for t in required]))


def select(raw, game_pk, rdf, indices=None):
    """Select the approved family; the caller binds current RDF/promotion hashes."""
    if not isinstance(rdf, Graph): raise TypeError('Q4L requires the current authoritative RDF graph')
    document = json.loads(raw)
    game = document.get('gameData', {}).get('game', {})
    if str(document.get('gamePk')) != game_pk or str(game.get('season')) != '2026' or game.get('type') != 'R':
        raise ValueError('Q4L requires the named 2026 regular-season game')
    census = B.census(raw, game_pk)
    if census.get('sourceConsistency') != 'consistent': raise ValueError('Q4L source membership is unresolved')
    document[C.CONTEXT_KEY] = {'runnerHistoryReconciliation': {'sourceConsistency': 'consistent'}}
    automatic = C.automatic_count_awards(document)
    official = B.SCORING.pa_rows(census)
    plays = {p['about']['atBatIndex']: p for p in document['liveData']['plays']['allPlays']}
    selected, missing, identities, awards, unresolved = [], [], [], [], []
    requested = None if indices is None else {int(i) for i in indices}
    for row in census['members']:
        index = row['atBatIndex']
        if requested is not None and index not in requested: continue
        actual = row.get('actualBatters', [])
        if len(actual) != 2 or not row.get('officialCredit'): continue
        try:
            if sum(int(r['atBatIndex']) == index for r in official) != 1:
                raise ValueError('OFFICIAL_CREDIT_NOT_RECONCILED')
            if any(i.get('atBatIndex') == index for i in census.get('issues', [])):
                raise ValueError('UNRESOLVED_SELECTED_SOURCE_TURN')
            play = plays[index]; terminal_id = str(play['matchup']['batter']['id'])
            terminal = next((b for b in actual if b['playerId'] == terminal_id), None)
            earlier = next((b for b in actual if b['playerId'] != terminal_id), None)
            if terminal is None or earlier is None or earlier.get('pitchIds') or not terminal.get('pitchIds'):
                raise ValueError('NOT_COUNT_AWARD_ONLY_EARLIER_PARTICIPATION')
            # Accepted assignment has exactly two actual participants and one
            # actual PH transition. Q5 supplies the admitted non-pitch awards.
            transition = next((e['index'] for e in play['playEvents'] if e.get('position', {}).get('abbreviation') == 'PH'
                and str(e.get('replacedPlayer', {}).get('id')) == earlier['playerId']
                and str(e.get('player', {}).get('id')) == terminal_id), None)
            if transition is None: raise ValueError('NO_ACCEPTED_ACTUAL_BATTER_TRANSITION')
            before = [e for e in play['playEvents'][:transition] if e.get('type') == 'no_pitch'
                      and (e.get('details', {}).get('isBall') is True or e.get('details', {}).get('isStrike') is True)]
            supported = [a for a in automatic['automaticAwards'] if a['atBatIndex'] == str(index)
                         and a['eventIndex'] < transition]
            if not before or {e['playId'] for e in before} != {a['playId'] for a in supported}:
                raise ValueError('EARLIER_COUNT_AWARD_NOT_SUPPORTED_BY_Q5')
            identity = _existing_identity(rdf, row, terminal, earlier)
            # Existing dependencies must already be supported, not guessed.
            venue = B.BASE+'data/venue/'+str(document['gameData']['venue']['id'])+'/baseball-field'
            for node in [row['pa'], B.BASE+'data/player/'+earlier['playerId'], venue]:
                if not any(rdf.triples((URIRef(node), RDF.type, None))):
                    raise ValueError('MISSING_EXISTING_IDENTITY_DEPENDENCY')
            for award in supported:
                for key in ('previousPitchIri', 'nextPitchIri'):
                    if key in award and (URIRef(award[key]), RDF.type, BASE.PitchAct) not in rdf:
                        raise ValueError('MISSING_EXISTING_AWARD_PITCH_DEPENDENCY')
            identity['sourceSha256'] = B.sha(raw)
            terminal['actIri'] = identity['retainedAct']
            selected.append(row); missing.append(copy.deepcopy(earlier)); identities.append(identity); awards.extend(supported)
        except (ValueError, KeyError, TypeError, StopIteration) as error:
            unresolved.append(dict(atBatIndex=index, reason=str(error)))
    pas = {r['atBatIndex'] for r in selected}
    credits = [r for r in official if int(r['atBatIndex']) in pas]
    scoring = dict(officialPACredits=credits, rbiCredits=[], secondaryErrors=[])
    census['retainedBatterActIdentities'] = dict(decision=DECISION, identities=identities)
    context = dict(gamePk=int(game_pk), gameData={'venue': document['gameData']['venue']},
        liveData={'plays': {'allPlays': [{C.CONTEXT_KEY: {'batterParticipations': [row]}} for row in missing]}},
        **{C.CONTEXT_KEY: dict(scoring, metricAutomaticAwards=awards)})
    return dict(gamePk=game_pk, plateAppearances=[str(i) for i in sorted(pas)],
        players=sorted({B.BASE+'data/player/'+b['playerId'] for r in selected for b in r['actualBatters']}),
        unresolved=unresolved, context=context, mapNames=list(MAPS), battingCensus=census,
        scoring=scoring, automaticCount=awards, identityReuses=identities, sourceSha256=B.sha(raw))


def shapes(game_pk, selected):
    """Compose the existing owning patterns for the selected dependencies."""
    parts = [SCORING.shapes(selected['scoring']), CLOCK.shape_text(dict(expected=[], processes=[], withheld=[],
                                                                    awards=selected['automaticCount']))]
    pas = set(selected['plateAppearances'])
    for row in selected['battingCensus']['members']:
        if str(row['atBatIndex']) not in pas: continue
        pattern, expected = B.participation_pattern(row)
        query = B.PREFIXES+'''SELECT $this WHERE {
{ FILTER NOT EXISTS { '''+pattern+''' } } UNION {
?act a base:BatterAct ; obo:BFO_0000132 $this ; obo:BFO_0000055 ?role .
?role a base:BatterRole ; obo:BFO_0000197 ?player .
FILTER(CONCAT(STR($this),"|",STR(?act),"|",STR(?role),"|",STR(?player)) NOT IN ('''+B.terms(expected)+''')) } }'''
        parts.append('[] a sh:NodeShape ; sh:targetNode '+B.iri(row['pa'])+' ; sh:sparql [ sh:message '+
            Literal('Q4L selected B1 participation differs').n3()+' ; sh:select '+Literal(query).n3()+' ] .')
    return '\n'.join(parts)


def project_clock_census(source, selected):
    """Retain old clock obligations and add only selected canonical Q5 rows."""
    if not selected.get('automaticCount'): return None
    updated = copy.deepcopy(source)
    old = {(r['atBatIndex'], r['playId']): r for r in updated.get('awards', [])}
    for row in selected['automaticCount']:
        key = row['atBatIndex'], row['playId']
        if key in old and old[key] != row: raise ValueError('Q4L retained award expectation conflicts')
        if key not in old: updated.setdefault('awards', []).append(copy.deepcopy(row))
    return updated, CLOCK.shape_text(updated), dict(decision=DECISION, sourceSha256=selected['sourceSha256'],
        updatedPlateAppearances=selected['plateAppearances'])
