"""H10's real three-map delta and exact, idempotent correction boundary."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, URIRef, Literal
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('h10_correction', ROOT/'sources/mlb-game/pipeline/duplicate-runner-correction.py')
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
sys.path.insert(0, str(ROOT/'tests'))
from test_rmlmapper_iterator_compatibility import installed_tools


class DuplicateRunnerCorrection(unittest.TestCase):
    def test_pending_preserves_dependency_after_exhausted_retry(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(H.W.A.SCOPE,'active',return_value=True):
            state=Path(temporary);pk=H.specification()['gamePk']
            path=state/'pipeline/control/mlb-game/history-addition'/(pk+'-identity.json')
            self.assertFalse(H.pending(state))
            self.assertIsNone(H.tick(state,None,None,None))
            H.W.atomic(state/'pipeline/evidence/nifi/game-promotion'/pk/'baseline.json',{})
            self.assertTrue(H.pending(state))
            H.W.atomic(path,dict(status='failed',attempts=2));self.assertTrue(H.pending(state))
            for status in ('complete','already-complete','already-present'):
                H.W.atomic(path,dict(status=status));self.assertFalse(H.pending(state))
            with patch.object(H.W.A.SCOPE,'active',return_value=False):self.assertFalse(H.pending(state))

    def test_exact_real_mapping_preserves_both_records_and_rejects_wider_delta(self):
        scope = H.specification()
        state = Path(os.environ.get('BASEBALLO_STATE_ROOT') or Path(os.environ['LOCALAPPDATA'])/'BaseballO/state')
        source = state/scope['sourcePath']
        if not source.is_file(): self.skipTest('Approved retained H10 witness is not installed')
        review = H.W.read(ROOT/'archive/design-records/mlb-game-duplicate-runner-observation/source-evidence.json')
        baseline = Path(review['rdfPath'])
        if not baseline.is_file(): self.skipTest('Approved retained H10 graph is not installed')
        self.assertEqual(H.W.sha(baseline), scope['baseRdfSha256'])
        base = Graph().parse(baseline, format='nt'); raw = source.read_bytes()
        selected = H.select(raw, scope['gamePk'])
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary); context = path/'game-context.json'; mapping = path/'addition.rml.ttl'
            H.execution_inputs(raw, scope['gamePk'], selected, context, mapping)
            java, mapper = installed_tools(); output = path/'delta.ttl'
            result = subprocess.run([str(java), '-Xmx256m', '-jar', str(mapper), '-m', str(mapping),
                '-o', str(output), '-s', 'turtle', '-b', 'https://baseballontology.org/mapping/mlb-direct', '--strict'],
                cwd=path, capture_output=True, timeout=120)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
            delta = Graph().parse(output)
        removed = H.removals(base, delta, scope['gamePk'], selected)
        self.assertEqual(len(removed), 30)
        self.assertTrue(isomorphic(delta-base, H.graph(scope['addedTriples'])))
        combined = (base-removed)+delta
        self.assertEqual(len(combined), scope['resultingTripleCount'])
        self.assertEqual(len(H.removals(combined, delta, scope['gamePk'], selected)), 0)
        for index in ('0', '1'):
            record = URIRef('https://baseballontology.org/data/game/824327/runner-record/13/'+index)
            self.assertEqual(len(list(combined.objects(record, URIRef('https://www.commoncoreontologies.org/ont00001808')))), 5)
        expanded = delta + Graph()
        expanded.add((URIRef('urn:unexpected'), URIRef('urn:unrelated'), Literal('change')))
        with self.assertRaisesRegex(ValueError, 'exactly the five'):
            H.removals(base, expanded, scope['gamePk'], selected)
        changed = base + Graph()
        changed.add((URIRef('urn:unexpected'), URIRef('urn:unrelated'), Literal('change')))
        with self.assertRaisesRegex(ValueError, 'exact approved'):
            H.removals(changed, delta, scope['gamePk'], selected)

    def test_unauthorized_source_and_graph_hash_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'approved retained input'):
            H.select(b'{}', '824327')
        with self.assertRaisesRegex(ValueError, 'exact approved baseline'):
            H.revalidate({}, {'outputSha256':'changed'}, None, None, None, None, {}, '824327', Graph())


if __name__ == '__main__': unittest.main()
