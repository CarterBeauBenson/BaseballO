"""RV1 changes review selection, not the retained admission owners' inputs."""
import ast
from contextlib import ExitStack, contextmanager
from functools import lru_cache
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('rv1_admission_evidence',
    ROOT / 'sources/mlb-game/pipeline/admission-evidence.py')
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)


@contextmanager
def immutable_diagnostic(context_bytes=None):
    """Cache only this immutable inspection; never cache live proof readers."""
    original_bytes = Path.read_bytes
    context = ROOT / 'scripts/pipeline/prepare-rml-context.py'
    seen = set()
    with ExitStack() as stack:
        if context_bytes is not None:
            @lru_cache(None)
            def read_bytes(path):
                return context_bytes if path == context else original_bytes(path)
            stack.enter_context(patch.object(Path, 'read_bytes', read_bytes))
        def cache_adapter(adapter):
            if id(adapter) in seen:
                return adapter
            seen.add(id(adapter))
            for name in ('fingerprint', 'previous_fingerprints', 'previous_fingerprint',
                         'unchanged_producer_fingerprints', 'unchanged_count_code'):
                if hasattr(adapter, name):
                    stack.enter_context(patch.object(adapter, name, lru_cache(None)(getattr(adapter, name))))
            for name in ('B', 'PA'):
                if hasattr(adapter, name):
                    cache_adapter(getattr(adapter, name))
            return adapter
        module = E.module
        @lru_cache(None)
        def cached_module(path, name):
            return cache_adapter(module(path, name))
        stack.enter_context(patch.object(E, 'module', cached_module))
        for name in ('read', 'sha', 'code_equivalence', 'unchanged_runner_producers',
                     'unchanged_defensive_producers'):
            stack.enter_context(patch.object(E, name, lru_cache(None)(getattr(E, name))))
        for adapter in (E.PLAYER_PARTICIPATION, E.PA_RESOLUTION, E.RETAINED_BATTING):
            cache_adapter(adapter)
        yield


class ReviewContextCompatibility(unittest.TestCase):
    def test_rv1_preserves_unaffected_dependencies_and_original_receipts(self):
        record=E.read(E.COMPATIBILITY_PATH);bridge=record['overturnedPitchReviewCompletion']
        # Later accepted transitions must not turn this historical RV1 check
        # into an assertion that RV1 remains the repository's current head.
        successor=next((entry for entry in record.values() if isinstance(entry,dict)
            and entry.get('previousContextSha256')==bridge['currentContextSha256']
            and entry.get('baselineCommit')),None)
        snapshots={}
        if successor:
            paths=[ROOT/record['contextPath'],E.HERE/'batting-admission.py',
                   ROOT/'sources/mlb-game/shacl/batting-admission.ttl']
            snapshots={p:subprocess.check_output(['git','-C',str(ROOT.parent),'show',
                successor['baselineCommit']+':Baseball/'+p.relative_to(ROOT).as_posix()]) for p in paths}
        original_bytes,original_text=Path.read_bytes,Path.read_text
        with patch.object(Path,'read_bytes',lambda p:snapshots[p] if p in snapshots else original_bytes(p)), \
                patch.object(Path,'read_text',lambda p,*a,**k:snapshots[p].decode(k.get('encoding') or 'utf-8')
                    if p in snapshots else original_text(p,*a,**k)):
            self.check_recorded_rv1_transition()

    def check_recorded_rv1_transition(self):
        record = E.read(E.COMPATIBILITY_PATH)
        bridge = record['overturnedPitchReviewCompletion']
        context = ROOT / record['contextPath']
        before = subprocess.check_output(['git', '-C', str(ROOT.parent), 'show',
            bridge['baselineCommit'] + ':Baseball/' + record['contextPath']])
        after = context.read_bytes()
        self.assertEqual(hashlib.sha256(before).hexdigest(), bridge['previousContextSha256'])
        self.assertEqual(hashlib.sha256(after).hexdigest(), bridge['currentContextSha256'])
        old_tree, tree = ast.parse(before), ast.parse(after)
        old_nodes = {n.name: n for n in old_tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        nodes = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        changed = {name for name in nodes if ast.dump(nodes[name]) != ast.dump(old_nodes[name])}
        self.assertEqual(changed, {'metric_pitch_context'})
        for parsed in (old_tree, tree):
            parsed.body = [n for n in parsed.body if getattr(n, 'name', None) != 'metric_pitch_context']
        self.assertEqual(ast.dump(old_tree), ast.dump(tree))

        # Follow actual context references and their transitive local names,
        # including references used as function values, defaults and decorators.
        dependencies = set()
        owner_names = [f + '-admission.py' for f in E.FIELDS]
        owner_names += ['player-participation-admission.py', 'pa-boundary-admission.py',
                        'pa-resolution-admission.py', 'retained-batting-evidence.py']
        for name in owner_names:
            owner = ast.parse((E.HERE / name).read_text(encoding='utf-8'))
            for node in ast.walk(owner):
                if isinstance(node, ast.Attribute) and (
                        isinstance(node.value, ast.Name) and node.value.id == 'CONTEXT'
                        or isinstance(node.value, ast.Attribute) and node.value.attr == 'CONTEXT'):
                    dependencies.add(node.attr)
        pending = list(dependencies)
        while pending:
            name = pending.pop()
            if name not in nodes:
                continue
            for node in ast.walk(nodes[name]):
                if isinstance(node, ast.Name) and node.id in nodes and node.id not in dependencies:
                    dependencies.add(node.id)
                    pending.append(node.id)
        self.assertTrue(dependencies)
        self.assertTrue(changed.isdisjoint(dependencies))

        # Each frozen older producer keeps the exact kind it had before RV1.
        with immutable_diagnostic(before):
            for family, entry in bridge['families'].items():
                adapter = E.module(E.HERE / (family + '-admission.py'), 'baseline_' + family)
                self.assertEqual(adapter.fingerprint(), entry['previousImplementationSha256'])
                for previous, kind in entry['intermediateImplementations'].items():
                    self.assertEqual(E.code_equivalence(family, previous, adapter.fingerprint())['kind'], kind)
        with immutable_diagnostic():
            for family, entry in bridge['families'].items():
                adapter = E.module(E.HERE / (family + '-admission.py'), 'current_' + family)
                self.assertEqual(adapter.fingerprint(), entry['currentImplementationSha256'])
                for previous, kind in entry['intermediateImplementations'].items():
                    self.assertEqual(E.code_equivalence(family, previous, adapter.fingerprint())['kind'], kind)
                self.assertIsNone(E.code_equivalence(family, 'unknown-producer', adapter.fingerprint()))

        # Exercise both wrapper readers with original admitted AND withheld
        # outcomes. Use real hash-bound temporary artifacts, never runtime data.
        for family in E.FIELDS:
            adapter = E.module(E.HERE / (family + '-admission.py'), 'receipt_' + family)
            for key, owner in [('independentProofs', E.EXISTING_GRAPH),
                               ('retainedCensusProofs', E.RETAINED_CENSUS)]:
                entry = bridge[key][family]['previous'][0]
                self.assertEqual(owner.fingerprint(E, adapter), bridge[key][family]['currentImplementationSha256'])
                for status in ('admitted', 'withheld'):
                    with self.subTest(family=family, owner=key, status=status), tempfile.TemporaryDirectory() as temp:
                        state = Path(temp)
                        marker = state / 'promotion.json'
                        E.atomic(marker, {})
                        promotion = dict(gamePk='1', rawSha256='source', authoritativeRdfSha256='rdf',
                            authoritativeGraph='graph', promotionManifest=str(marker), promotionManifestSha256=E.sha(marker))
                        version = entry['previousImplementationSha256']
                        path = (E.refresh_path(state, promotion, owner.SHORT[family], version)
                            if key == 'independentProofs' else owner.path_for(E, state, promotion, family, adapter, version))
                        source = dict(gamePk='1', sourceSha256='source', plateAppearances=[], resolutions=[])
                        proof = dict(artifactType='baseballo-' + family + '-admission', contractVersion=1,
                            gamePk='1', graph='graph', sourceSha256='source', promotionSourceSha256='source',
                            authoritativeRdfSha256='rdf', implementationSha256=version,
                            sourceProducerSha256=entry['previousSourceProducerSha256'], status=status,
                            sourceReconciled=True, graphConforms=True, populationComplete=True)
                        for suffix, field, value in [('.source.json', 'sourceCensusSha256', source),
                                ('.shapes.ttl', 'shapeSha256', {}), ('.report.ttl', 'reportSha256', {})]:
                            E.atomic(path.with_suffix(suffix), value)
                            proof[field] = E.sha(path.with_suffix(suffix))
                        proof['retainedSourceEvidence'] = dict(path=str(path.with_suffix('.source.json')), sha256=proof['sourceCensusSha256'])
                        E.atomic(path, proof)
                        E.atomic(path.with_suffix('.receipt.json'), dict(artifactType='baseballo-admission-evidence-refresh',
                            rdfChanged=False, promotionManifestSha256=promotion['promotionManifestSha256'], proofSha256=E.sha(path)))
                        original = path.read_bytes()
                        result = owner.load(E, state, promotion, family, adapter)
                        self.assertEqual({k: result[k] for k in proof}, proof)
                        self.assertEqual(path.read_bytes(), original)
                        if family == 'runner-resolution':
                            source['resolutions'] = [dict(pa='pa', player='player', outcome='SafeProcess',
                                origin=None, destination='2B', resolution='r' + str(i), act='a' + str(i),
                                episode='e' + str(i)) for i in (0, 1)]
                            E.atomic(path.with_suffix('.source.json'), source)
                            proof['sourceCensusSha256'] = E.sha(path.with_suffix('.source.json'))
                            proof['retainedSourceEvidence']['sha256'] = proof['sourceCensusSha256']
                            E.atomic(path, proof)
                            receipt = E.read(path.with_suffix('.receipt.json'))
                            E.atomic(path.with_suffix('.receipt.json'), dict(receipt, proofSha256=E.sha(path)))
                            self.assertIsNone(owner.load(E, state, promotion, family, adapter))
                        path.with_suffix('.report.ttl').write_text('changed', encoding='utf-8')
                        with self.assertRaisesRegex(ValueError, 'artifact changed'):
                            owner.load(E, state, promotion, family, adapter)


if __name__ == '__main__':
    unittest.main()
