import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


C = module('abs_context_test', MODULE/'mapping/prepare-context.py')
D = module('abs_dispatch_test', MODULE/'pipeline/dispatch.py')


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.source = json.loads((MODULE/'schema/one-record.synthetic.json').read_text())

    def prepare(self):
        return C.prepare(json.dumps(self.source).encode(), '822773')

    def test_selected_agent_is_separate_from_affected_batter(self):
        context, census = self.prepare()
        row = context['reviews'][0]
        self.assertNotEqual(row['batterIri'], row['challengerIri'])
        self.assertTrue(row['challengerRoleIri'].endswith('/player/678218/team/141/role/player'))
        self.assertTrue(census['populationComplete'])
        self.assertNotIn('originalCall', row)

    def test_missing_flags_and_conflicting_duplicate_do_not_become_negative(self):
        row = self.source['team_away'][0]
        self.source['team_away'].append(copy.deepcopy(row))
        self.assertEqual(len(self.prepare()[0]['reviews']), 1)
        self.source['team_away'][1]['abs_challenge']['is_overturned'] = False
        context, census = self.prepare()
        self.assertFalse(context['reviews'])
        self.assertFalse(census['populationComplete'])
        self.source['team_away'] = [dict(row, play_id='missing', is_abs_challenge=None, abs_challenge=None)]
        self.assertEqual(self.prepare()[1]['explicitNonAbsPitchCount'], 0)
        self.assertFalse(self.prepare()[1]['populationComplete'])

    def test_explicit_nonpitch_and_false_accounting(self):
        row = self.source['team_away'][0]
        self.source['team_away'] += [dict(row, play_id='no-pitch', type='no_pitch', is_abs_challenge=None, abs_challenge=None),
            dict(row, play_id='ordinary', is_abs_challenge=False, abs_challenge=None)]
        _, census = self.prepare()
        self.assertTrue(census['populationComplete'])
        self.assertEqual(census['explicitNonAbsPitchCount'], 1)
        self.assertEqual(len(census['outsidePitchScope']), 1)
        self.assertEqual(census['candidatePitchIds'], ['synthetic-pitch'])

    def test_later_revision_never_replaces_conflicting_accepted_content(self):
        _, prior = self.prepare()
        row = self.source['team_away'][0]
        row['abs_challenge']['is_overturned'] = False
        context, census = C.prepare(json.dumps(self.source).encode(), '822773', prior)
        self.assertFalse(context['reviews'])
        self.assertFalse(census['populationComplete'])
        self.assertEqual(census['revisionConflicts'][0]['pitchId'], 'synthetic-pitch')
        self.assertEqual(census['priorSourceSha256'], prior['sourceSha256'])

    def test_full_explicit_zero_review_census_does_not_require_system_availability(self):
        row = self.source['team_away'][0]
        row.update(is_abs_challenge=False, abs_challenge=None)
        for root_flag in (True, False, None):
            self.source['hasAbs'] = root_flag
            _, census = self.prepare()
            self.assertTrue(census['populationComplete'])
            self.assertEqual(census['selectedReviewCount'], 0)
            self.assertEqual(census['explicitNonAbsPitchCount'], 1)
        self.source['hasAbs'] = False
        row.update(is_abs_challenge=True)
        self.assertFalse(self.prepare()[1]['populationComplete'])

    def test_bounded_dispatch_preserves_quarantine_and_one_outstanding(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            control = state/'pipeline/control/mlb-abs-review'
            D.atomic(control/'population.json', dict(games=['822773','822774','822775']))
            evidence = state/'pipeline/evidence/mlb-abs-review'
            D.atomic(evidence/'822773/run/cleanup.json', {})
            D.atomic(evidence/'822774/run/quarantine.json', {})
            contract = MODULE/'nifi/flow-contract.json'
            with patch.object(D, 'fixture_release', return_value=(True,'released')), patch.object(D, 'available_memory', return_value=2*1024**3):
                first = D.tick(state, 'unused', contract)
                second = D.tick(state, 'unused', contract)
            self.assertEqual(first['gamePk'], '822775')
            self.assertEqual(second['status'], 'waiting')
            self.assertEqual(second['quarantined'], 1)
            self.assertEqual(len(list((state/'pipeline/requests/mlb-abs-review').glob('*.json'))), 1)
            D.atomic(evidence/'822775/run/cleanup.json', dict(retainedInputs=[dict(path='source-local-quarantine')]))
            self.assertEqual(D.terminal(state, '822775'), 'quarantined')

    def test_interrupted_delivery_recovers_once_even_after_getfile_claims_request(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            control = state/'pipeline/control/mlb-abs-review'
            inbox = state/'pipeline/requests/mlb-abs-review'
            D.atomic(control/'population.json', dict(games=['822774','822775']))
            contract = MODULE/'nifi/flow-contract.json'
            with patch.object(D, 'fixture_release', return_value=(True, 'released')), \
                    patch.object(D, 'available_memory', return_value=2*1024**3):
                with patch.object(D, 'deliver_staged_request', side_effect=OSError('interrupted')):
                    with self.assertRaises(OSError):
                        D.tick(state, 'unused', contract)
                self.assertEqual(D.read(control/'dispatch.json')['games']['822774']['status'], 'queued')
                self.assertEqual(D.tick(state, 'unused', contract)['gamePk'], '822774')
                request = inbox/'822774.json'
                self.assertEqual(D.read(request), dict(scopeKey='822774'))
                request.unlink()
                self.assertEqual(D.tick(state, 'unused', contract)['status'], 'waiting')
                self.assertEqual(list(inbox.iterdir()), [])
                D.atomic(state/'pipeline/evidence/mlb-abs-review/822774/run/cleanup.json', {})
                self.assertEqual(D.tick(state, 'unused', contract)['gamePk'], '822775')


if __name__ == '__main__':
    unittest.main()
