#!/usr/bin/env python3
"""NiFi-owned RV2 fixture release and bounded existing-season requests.

This stage never acquires external input, runs RML, or changes any game graph.
It delivers requests to this module's ordinary acquisition/stage chain.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
MODULE = 'mlb-abs-review'


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def available_memory():
    return load_module('abs_dispatch_memory', ROOT/'scripts/pipeline/process_state.py').available_memory()


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.'+path.name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, sort_keys=True, indent=2)
            stream.write('\n')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def query(dataset, text):
    request = Request(dataset.rstrip('/')+'/query', data=urlencode({'query': text}).encode(),
        headers={'Accept': 'application/sparql-results+json'})
    with urlopen(request, timeout=120) as response:
        return json.load(response)['results']['bindings']


def current_game(state, pk, inventory):
    directory = state/'pipeline/evidence/nifi/game-promotion'/pk
    marker = max(directory.glob('*.json'), key=lambda p: (read(p).get('promotedAtUtc', ''), p.name))
    return inventory.validated_promotion_record(state, marker, pk, inventory.query_index_contract_admission())


def fixture_release(state, dataset, contract_path):
    contract = read(contract_path)
    release = load_module('abs_source_release', ROOT/'scripts/pipeline/check-source-proof-release.py')
    module, scope, required = release.proof_identity(contract)
    products = load_module('abs_review_products', ROOT/'serving/review_products.py')
    selected = products.source(state, scope)
    if selected is None:
        return False, 'waiting-for-fixture-promotion'
    if selected.get('conflict'):
        return False, 'fixture-source-revision-conflict'
    run = state/'pipeline/evidence'/module/scope/selected['pointer']['pipelineRunId']
    ready, reason, _ = release.evidence_matches(run, module, scope, required, contract, contract_path)
    if not ready:
        return False, reason
    if selected['census'].get('contextBuilderSha256') != sha(contract_path.parent.parent/'mapping/prepare-context.py'):
        return False, 'fixture-context-changed'
    inventory = load_module('abs_game_inventory', ROOT/'scripts/pipeline/game_promotion_inventory.py')
    promotion = current_game(state, scope, inventory)
    identity = dict(absPromotionSha256=selected['pointerSha256'], querySha256=sha(products.QUERY),
        projectionSha256=products.fingerprint(),
        gamePromotionSha256=promotion['promotionManifestSha256'], gameSourceSha256=promotion['rawSha256'],
        gameRdfSha256=promotion['authoritativeRdfSha256'])
    report = state/'pipeline/control'/MODULE/'fixture-correspondence.json'
    if report.is_file():
        prior = read(report)
        if prior.get('identity') == identity and prior.get('complete') is True:
            return True, 'fixture-released'
    # Reuse the serving owner's accepted join and snapshot handling exactly.
    serving = load_module('abs_fixture_materializer', ROOT/'scripts/pipeline/materialize-dashboard.py')
    text = products.query(selected['pointer']['authoritativeGraph'], promotion['authoritativeGraph'],
        'https://baseballontology.org/data/game/'+scope)
    rows = serving.query_game_snapshot(state, promotion, lambda: {'results': {'bindings': query(dataset, text)}})['results']['bindings']
    result = products.project(selected['census'], rows, promotion['authoritativeGraph'], selected['pointer']['authoritativeGraph'])
    atomic(report, dict(artifactType='baseballo-abs-fixture-correspondence', contractVersion=1,
        gamePk=scope, identity=identity, complete=result['complete'], expected=result['expected'],
        matched=result['matched'], reason=result['reason'], correspondence=rows,
        checkedAtUtc=datetime.now(timezone.utc).isoformat()))
    return result['complete'], result['reason'] or 'fixture-released'


POPULATION_QUERY = '''
PREFIX base: <https://baseballontology.org/>
PREFIX obo: <http://purl.obolibrary.org/obo/>
SELECT DISTINCT ?game ?graph WHERE {
  GRAPH ?graph { ?game a base:BaseballGame; obo:BFO_0000132 ?phase .
    ?phase a base:BaseballRegularSeasonPhase;
      obo:BFO_0000132 <https://baseballontology.org/data/season/2026> . }
  FILTER(STR(?graph)=CONCAT("https://w3id.org/baseball/graph/game/",
    STRAFTER(STR(?game),"https://baseballontology.org/data/game/")))
} ORDER BY ?game
'''


def terminal(state, pk):
    root = state/'pipeline/evidence'/MODULE/pk
    for run in sorted(root.glob('*'), key=lambda p: p.stat().st_mtime_ns, reverse=True):
        if (run/'cleanup.json').is_file():
            return 'quarantined' if read(run/'cleanup.json').get('retainedInputs') else 'complete'
        if (run/'quarantine.json').is_file():
            return 'quarantined'
    return None


def deliver_staged_request(staged, inbox):
    # The rename removes the staging file and presents the request to GetFile
    # in one operation. A consumed request therefore cannot be replayed.
    inbox.parent.mkdir(parents=True, exist_ok=True)
    staged.rename(inbox)


def tick(state, dataset, contract_path):
    memory = available_memory()
    if memory is None or memory < 1024**3:
        return dict(status='waiting-for-memory', availableMemoryBytes=memory)
    ready, reason = fixture_release(state, dataset, contract_path)
    if not ready:
        return dict(status='waiting-for-fixture', reason=reason)
    control = state/'pipeline/control'/MODULE
    population_path = control/'population.json'
    if not population_path.is_file():
        rows = query(dataset, POPULATION_QUERY)
        games = sorted({row['game']['value'].rsplit('/', 1)[-1] for row in rows}, key=int)
        if not games or any(not pk.isdecimal() for pk in games):
            raise ValueError('Existing regular-season game population is empty or invalid')
        atomic(population_path, dict(artifactType='baseballo-abs-existing-game-population', contractVersion=1,
            season=2026, gameSet='regular_season', querySha256=hashlib.sha256(POPULATION_QUERY.encode()).hexdigest(),
            capturedAtUtc=datetime.now(timezone.utc).isoformat(), games=games))
    population = read(population_path)
    dispatch_path = control/'dispatch.json'
    dispatch = read(dispatch_path) if dispatch_path.is_file() else dict(games={})
    inbox = state/'pipeline/requests'/MODULE
    staged_requests = control/'staged-requests'
    queued = None
    for pk, item in dispatch['games'].items():
        if item['status'] == 'queued':
            outcome = terminal(state, pk)
            if outcome:
                item['status'] = outcome
            elif (staged_requests/f'{pk}.json').is_file():
                deliver_staged_request(staged_requests/f'{pk}.json', inbox/f'{pk}.json')
                queued = pk
    pending = sum(item['status'] == 'queued' for item in dispatch['games'].values())
    limit = int(read(contract_path)['requestDispatcher']['maximumOutstanding'])
    if pending < limit:
        for pk in population['games']:
            if pk in dispatch['games']:
                continue
            outcome = terminal(state, pk)
            if outcome:
                dispatch['games'][pk] = dict(status=outcome)
                continue
            request = dict(scopeKey=pk)
            atomic(control/'requests'/f'{pk}.json', request)
            staged = staged_requests/f'{pk}.json'
            atomic(staged, request)
            dispatch['games'][pk] = dict(status='queued', queuedAtUtc=datetime.now(timezone.utc).isoformat())
            atomic(dispatch_path, dispatch)
            deliver_staged_request(staged, inbox/f'{pk}.json')
            queued = pk
            break
    atomic(dispatch_path, dispatch)
    return dict(status='queued' if queued else 'waiting' if pending else 'complete', gamePk=queued,
        completed=sum(v['status']=='complete' for v in dispatch['games'].values()),
        quarantined=sum(v['status']=='quarantined' for v in dispatch['games'].values()), total=len(population['games']))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--state-root', type=Path, required=True)
    parser.add_argument('--dataset', required=True)
    parser.add_argument('--contract', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = tick(args.state_root.resolve(), args.dataset, args.contract.resolve())
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        result = dict(status='failed', error=str(error))
    atomic(args.state_root/'pipeline/control'/MODULE/'latest.json', result)
    print(json.dumps(result))
    if result['status'] == 'failed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
