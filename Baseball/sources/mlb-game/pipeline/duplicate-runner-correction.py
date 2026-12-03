"""H10A's exact retained-input identity correction in the existing history lane.

The ordinary RML selector owns physical identity. This adapter binds the one
approved retrospective correction to its exact graph and preserves both source
records. The shared graph-pair transaction owns mutation, recovery and promotion.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rdflib import Graph
from rdflib.compare import isomorphic

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('runner_identity_transaction', HERE/'targeted-award-addition.py')
W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
CONFIG = HERE/'duplicate-runner-correction.json'
MAPS = ('RunnerReachRecordMap', 'RunnerReachRecordAdjudicationMap', 'RunnerEpisodeRecordMap')


def specification():
    return W.read(CONFIG)


def graph(lines):
    return Graph().parse(data='\n'.join(lines)+'\n', format='nt')


def select(raw, game_pk):
    scope = specification()
    if game_pk != scope['gamePk'] or hashlib.sha256(raw).hexdigest() != scope['sourceSha256']:
        raise ValueError('H10 correction differs from its approved retained input')
    return dict(gamePk=game_pk, atBatIndex=scope['atBatIndex'], sourceSha256=scope['sourceSha256'])


def execution_inputs(raw, game_pk, selected, context, mapping):
    with tempfile.TemporaryDirectory(prefix='runner-identity-context-') as temporary:
        source = Path(temporary)/'input.json'; output = Path(temporary)/'context.json'
        source.write_bytes(raw)
        subprocess.run([sys.executable, str(W.ROOT/'scripts/pipeline/prepare-rml-context.py'),
                        str(source), str(output)], check=True, capture_output=True, timeout=120)
        document = W.read(output)
    plays = [p for p in document['liveData']['plays']['allPlays']
             if p['atBatIndex'] == selected['atBatIndex']]
    if len(plays) != 1:
        raise ValueError('H10 selected plate appearance is not unique')
    document['liveData']['plays']['allPlays'] = plays
    W.atomic(context, document)
    W.A.subset_mapping(game_pk, mapping, MAPS)


def removals(base, delta, game_pk, selected):
    scope = specification(); removed = graph(scope['removedTriples']); added = graph(scope['addedTriples'])
    missing = delta - base
    if not len(removed & base) and not len(missing) and len(added - base) == 0:
        return Graph()
    if game_pk != scope['gamePk'] or len(removed-base) or len(base) != scope['baseTripleCount']:
        raise ValueError('H10 graph no longer matches the exact approved correction')
    if not isomorphic(missing, added) or len(delta & removed):
        raise ValueError('H10 RML does not emit exactly the five approved replacement links')
    if len((base-removed)+delta) != scope['resultingTripleCount']:
        raise ValueError('H10 correction changed its approved graph inventory')
    return removed


def revalidate(marker, manifest, rdf, evidence, java, classpath, selected, game_pk, delta):
    scope = specification()
    if manifest['outputSha256'] != scope['baseRdfSha256']:
        raise ValueError('H10 current graph hash differs from its exact approved baseline')
    adapter = W.module(HERE/'runner-resolution-admission.py', 'h10_resolution_contract')
    source = Path(selected['sourcePath']).read_bytes()
    current = adapter.census(source, game_pk)
    pa = current['game']+'/plate-appearance/'+str(selected['atBatIndex'])
    prior_path = Path(marker['runnerResolutionAdmission'])
    if W.sha(prior_path) != marker['runnerResolutionAdmissionSha256']:
        raise ValueError('H10 retained resolution proof changed')
    prior_proof = W.read(prior_path); prior_source = prior_path.with_suffix('.source.json')
    if W.sha(prior_source) != prior_proof['sourceCensusSha256']:
        raise ValueError('H10 retained resolution census changed')
    selected_source = adapter.project_identity_correction(W.read(prior_source), current, [selected['atBatIndex']])
    contact = W.module(HERE/'contact-continuation-admission.py', 'h10_contact_contract')
    contact_current = contact.census(source, game_pk)
    def shape_text(_game, _selected):
        return adapter.shape_text(selected_source)
    def project(field, prior, _selected):
        if field == 'runnerResolutionAdmission':
            projected = adapter.project_identity_correction(prior, current, [selected['atBatIndex']])
            shapes = adapter.shape_text(projected)
        elif field == 'contactContinuationAdmission':
            projected = contact.project_identity_correction(prior, contact_current, [selected['atBatIndex']])
            shapes = contact.shape_text(projected)
        else:
            return None
        provenance = dict(decision=scope['decision'], selectedPlateAppearances=[pa],
                          sourceSha256=current['sourceSha256'], mode='selected-physical-identity-correction')
        return projected, shapes, provenance
    return W.revalidate(marker, manifest, rdf, evidence, java, classpath, selected, game_pk, delta,
                        shape_text=shape_text, project_census=project, decisions=dict(decision=scope['decision']))


def fingerprint():
    return hashlib.sha256(Path(__file__).read_bytes()+CONFIG.read_bytes()+W.fingerprint().encode()
                          +(W.ROOT/'scripts/pipeline/prepare-rml-context.py').read_bytes()
                          +W.A.MAPPING.read_bytes()+(HERE/'runner-resolution-admission.py').read_bytes()
                          +(HERE/'contact-continuation-admission.py').read_bytes()).hexdigest()


def pending(state):
    """An exhausted retry remains a prerequisite, not a successful correction."""
    pk = specification()['gamePk']
    if not W.A.SCOPE.active(state, pk): return False
    if not any((state/'pipeline/evidence/nifi/game-promotion'/pk).glob('*.json')): return False
    path = state/'pipeline/control/mlb-game/history-addition'/(pk+'-identity.json')
    return not path.is_file() or W.read(path).get('status') not in {'complete','already-complete','already-present'}


def tick(state, java, mapper, classpath):
    scope = specification(); pk = scope['gamePk']
    if not W.A.SCOPE.active(state, pk): return None
    if not any((state/'pipeline/evidence/nifi/game-promotion'/pk).glob('*.json')): return None
    control = state/'pipeline/control/mlb-game/history-addition'/(pk+'-identity.json')
    previous = W.read(control) if control.is_file() else {}
    if previous.get('status') in {'complete', 'already-complete', 'already-present'}: return None
    version = fingerprint(); same = previous.get('implementationSha256') == version
    if same and previous.get('attempts', 0) >= 2: return None
    available = W.A.MEMORY.available_memory()
    if available is not None and available < 1024**3:
        return dict(gamePk=pk, status='waiting-for-memory', availableMemoryBytes=available)
    result = dict(gamePk=pk, checkedAtUtc=W.TX.now(), implementationSha256=version,
                  attempts=previous.get('attempts', 0)+1 if same else 1)
    try:
        with W.A.LOCK.exclusive(state/'pipeline/work/mlb-game-locks'/(pk+'.lock')):
            W.A.DISCOVERY.checked_context(W.A.SimpleNamespace(**vars(W.A)), W.read(W.A.SELECTION))
            witness = dict(gamePk=pk, kind='retained-input', path=str(state/scope['sourcePath']), sha256=scope['sourceSha256'])
            def selected(raw, game):
                return dict(select(raw, game), sourcePath=witness['path'])
            repair = dict(decisions=dict(decision=scope['decision']), select=selected,
                          execution_inputs=execution_inputs, removals=removals, revalidate=revalidate,
                          validation_scope='h10-exact-physical-episode-correction')
            result.update(W.add_game(state, pk, witness, java, mapper, classpath, repair=repair))
    except (BlockingIOError, PermissionError):
        return dict(gamePk=pk, status='waiting-for-game')
    except Exception as error:
        result.update(status='failed', error=str(error))
    W.atomic(control, result)
    return result
