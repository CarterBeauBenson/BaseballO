import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('batting_witness_recovery',
    ROOT/'sources/mlb-game/pipeline/targeted-batting-witness-recovery.py')
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)


class BattingWitnessRecovery(unittest.TestCase):
    def fixtures(self, state, replacement=False):
        player = R.B.BASE+'data/player/2'; game = R.B.BASE+'data/game/1'; pa = game+'/plate-appearance/4'
        issue = dict(code='UNRESOLVED_COMPLETED_RESULT', atBatIndex=4, eventType='other_out')
        case = dict(gamePk='1', player=player, atBatIndex=4, eventType='other_out')
        source = dict(gamePk='1', game=game, sourceSha256='original-raw', implementationSha256='original-b1',
            sourceConsistency='consistent', status='withheld', interrupted=[], issues=[issue],
            roster=[dict(player=player, team='team', side='home', officialPA=0)],
            members=[dict(pa=pa, player=player, atBatIndex=4, eventType='other_out', resultType=None)])
        if replacement:
            issue.clear(); issue.update(code='OFFENSIVE_REPLACEMENT_WITHIN_TURN', atBatIndex=4, eventIndex=2)
            case.update(eventType='field_out', recordedFailure=dict(issue=copy.deepcopy(issue)))
            source['roster'][0]['officialPA'] = 1
            source['members'][0].update(eventType='field_out', resultType='BattedBallOutProcess')
        original = state/'original.source.json'; R.E.atomic(original, source)
        witness = dict(kind='retained-b1-census', path=str(original), sha256=R.E.sha(original))
        promotion = dict(gamePk='1', promotionManifestSha256='promotion', rawSha256='original-raw')
        proof = dict(proofSha256='old-proof', implementationSha256=R.P.fingerprint(),
                     players=[dict(player=player, status='withheld', issues=[issue])])
        return case, source, witness, promotion, proof

    def test_inventory_preserves_nine_cases_and_adds_seven_exact_replacements(self):
        cases = R.approved_cases()
        self.assertEqual(len(cases), 16)
        # Each original case participates in its persisted acquisition scope
        # key. Editing one would incorrectly reset its two-attempt budget.
        self.assertEqual(R.digest(cases[:9]), '9406baf326aabcee29fc0fd1e741b72a1c05043b4250a91be49f04d81756f935')
        self.assertEqual({(c['gamePk'], c['atBatIndex'], c['recordedFailure']['issue']['eventIndex'])
            for c in cases[9:]}, {('822738',67,2),('823006',65,2),('823632',61,2),('824051',55,3),
                                  ('824621',64,2),('824951',56,2),('825030',48,2)})
        self.assertTrue(all(c['recordedFailure']['issue']['atBatIndex'] == c['atBatIndex'] for c in cases))

    def test_replacement_matches_only_recorded_event_and_skips_resolved_proof(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); case, source, witness, promotion, old = self.fixtures(state, replacement=True)
            issue = source['issues'][0]
            self.assertEqual(R.matching_issue([issue], case), [issue])
            for changed in (dict(issue, eventIndex=3), dict(issue, atBatIndex=5),
                            dict(issue, code='UNRESOLVED_COMPLETED_RESULT')):
                self.assertFalse(R.matching_issue([changed], case))
            key = R.digest(dict(case=case, promotion=promotion['promotionManifestSha256'], implementation=R.fingerprint()))
            receipt = state/R.CONTROL/'1.json'; pointer = state/R.CONTROL/'1.request.json'
            for current in (dict(players=[dict(player=case['player'], status='admitted', issues=[])]),):
                R.E.atomic(receipt, dict(workKey=key, status='waiting-for-memory'))
                R.E.atomic(pointer, dict(path='old-pending-request'))
                with patch.object(R, 'approved_cases', return_value=[case]), \
                     patch.object(R, 'latest_promotion', return_value=promotion), \
                     patch.object(R.E, 'module', return_value=SimpleNamespace(active=lambda state, pk: True)), \
                     patch.object(R.P, 'load', return_value=current), \
                     patch.object(R.P, 'retained_source') as retained:
                    self.assertIsNone(R.next_game(state))
                    retained.assert_not_called()
            self.assertEqual(R.E.read(receipt)['status'], 'no-longer-needed')

    def test_missing_player_proof_dispatches_only_exact_named_retained_issue(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);case,source,witness,promotion,_=self.fixtures(state,replacement=True)
            with patch.object(R,'approved_cases',return_value=[case]), \
                    patch.object(R,'latest_promotion',return_value=promotion), \
                    patch.object(R.E,'module',return_value=SimpleNamespace(active=lambda state,pk:True)), \
                    patch.object(R.P,'load',return_value=None), \
                    patch.object(R.P,'retained_source',return_value=(source,witness)), \
                    patch.object(R,'acquire') as acquire:
                self.assertEqual(R.next_game(state),dict(gamePk='1',family='batting-witness-recovery'))
                pointer=R.E.read(state/R.CONTROL/'1.request.json')
                request=R.E.read(Path(pointer['path']))
                self.assertEqual(request['case'],case);self.assertEqual(request['promotion'],promotion)
                self.assertEqual(request['sourceCensus'],source)
                self.assertEqual(request['currentFailure'],dict(evidenceKind='retained-b1-source-issue',
                    sourceCensusSha256=witness['sha256'],issues=source['issues'],playerProofState='missing'))
                acquire.assert_not_called()
            for fault in ('event','turn','kind','source'):
                with self.subTest(fault=fault):
                    changed=copy.deepcopy(source)
                    if fault=='event':changed['issues'][0]['eventIndex']+=1
                    elif fault=='turn':changed['issues'][0]['atBatIndex']+=1
                    elif fault=='kind':changed['issues'][0]['code']='UNRELATED'
                    else:changed['sourceSha256']='another-source'
                    R.E.atomic(Path(witness['path']),changed);witness['sha256']=R.E.sha(Path(witness['path']))
                    with patch.object(R,'approved_cases',return_value=[case]), \
                            patch.object(R,'latest_promotion',return_value=promotion), \
                            patch.object(R.E,'module',return_value=SimpleNamespace(active=lambda state,pk:True)), \
                            patch.object(R.P,'load',return_value=None), \
                            patch.object(R.P,'retained_source',return_value=(source,witness)):
                        # A prior local refusal is terminal only for that exact
                        # work key; isolate cases as an owning-code developer check.
                        (state/R.CONTROL/'1.json').unlink(missing_ok=True)
                        self.assertIsNone(R.next_game(state))
                        self.assertEqual(R.E.read(state/R.CONTROL/'1.json')['status'],'source-unresolved')

    def test_replacement_reuses_resolved_retained_census_without_acquisition(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); case, source, witness, promotion, old = self.fixtures(state, replacement=True)
            unrelated = dict(code='OFFENSIVE_REPLACEMENT_WITHIN_TURN', atBatIndex=9, eventIndex=1)
            source['issues'].append(unrelated)
            source['roster'].append(dict(player=R.B.BASE+'data/player/3', team='team', side='home', officialPA=1))
            source['members'].append(dict(pa=source['game']+'/plate-appearance/9', player=R.B.BASE+'data/player/3',
                atBatIndex=9, eventType='field_out', resultType='BattedBallOutProcess'))
            R.E.atomic(Path(witness['path']), source); witness['sha256'] = R.E.sha(Path(witness['path']))
            current = copy.deepcopy(source); current['issues'] = []
            current['members'][0].update(officialCredit=True,
                actualBatters=[dict(playerId=2, actIri=source['members'][0]['pa']+'/batter-act')])
            current['members'][1].update(officialCredit=True,
                actualBatters=[dict(playerId=3, actIri=source['members'][1]['pa']+'/batter-act')])
            raw = state/'retained.json'; raw.write_bytes(b'retained-full-response')
            witness['additionalSourceEvidence'] = dict(path=str(raw), sha256=R.E.sha(raw))
            owner_module = lambda path, name: SimpleNamespace(active=lambda state, pk: True,
                                                              available_memory=lambda: 2*1024**3)
            def prove(api, owner_state, selected_promotion, retained, java, classpath, endpoint):
                projected, evidence = retained
                self.assertEqual(projected['roster'], source['roster'])
                self.assertEqual(projected['sourceSha256'], 'original-raw')
                self.assertEqual(projected['issues'], [])
                self.assertEqual(projected['members'], current['members'])
                self.assertEqual(evidence['additionalSourceEvidence'], witness['additionalSourceEvidence'])
                output = R.P.proof_path(R.E, state, promotion)
                result = dict(players=[dict(player=case['player'], status='admitted', issues=[])])
                R.E.atomic(output, result)
                return result
            with patch.object(R, 'approved_cases', return_value=[case]), \
                 patch.object(R, 'latest_promotion', return_value=promotion), \
                 patch.object(R.E, 'module', side_effect=owner_module), \
                 patch.object(R.P, 'load', return_value=old), \
                 patch.object(R.P, 'retained_source', return_value=(current, witness)), \
                 patch.object(R, 'acquire') as acquire, patch.object(R.B, 'census') as census, \
                 patch.object(R.P, 'prove', side_effect=prove) as check:
                self.assertEqual(R.next_game(state)['gamePk'], '1')
                result = R.tick(state, '1', None, None)
                self.assertEqual(result['status'], 'complete')
                self.assertFalse(result['rdfChanged'])
                acquire.assert_not_called(); census.assert_not_called(); check.assert_called_once()

    def test_replacement_original_event_conflict_is_local_terminal_receipt(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); case, source, witness, promotion, old = self.fixtures(state, replacement=True)
            changed = copy.deepcopy(source); changed['issues'][0]['eventIndex'] = 3
            R.E.atomic(Path(witness['path']), changed); witness['sha256'] = R.E.sha(Path(witness['path']))
            with patch.object(R, 'approved_cases', return_value=[case]), \
                 patch.object(R, 'latest_promotion', return_value=promotion), \
                 patch.object(R.E, 'module', return_value=SimpleNamespace(active=lambda state, pk: True)), \
                 patch.object(R.P, 'load', return_value=old), \
                 patch.object(R.P, 'retained_source', return_value=(source, witness)):
                self.assertIsNone(R.next_game(state))
                result = R.E.read(state/R.CONTROL/'1.json')
                self.assertEqual(result['status'], 'source-unresolved')
                self.assertIn('original event index', result['error'])

    def test_one_acquisition_survives_retry_and_changed_check_request(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); case, source, witness, promotion, proof = self.fixtures(state)
            request = dict(gamePk='1', case=case, promotion=promotion)
            request_path = state/'request.json'; R.E.atomic(request_path, request)
            raw = json.dumps(dict(gamePk=1)).encode()
            with patch.object(R.E, 'retained_raw_witness', return_value=None), \
                 patch.object(R.urllib.request, 'urlopen', return_value=io.BytesIO(raw)) as http:
                first = R.acquire(state, request, request_path)
                self.assertEqual(R.acquire(state, dict(request, implementation='new'), request_path), first)
                self.assertEqual(http.call_count, 1)
                self.assertEqual(Path(first['path']).read_bytes(), raw)
                self.assertEqual(first['sha256'], R.B.sha(raw))
                Path(first['path']).unlink()
                with self.assertRaisesRegex(ValueError, 'acquisition receipt'):
                    R.acquire(state, request, request_path)
                self.assertEqual(http.call_count, 1)

    def test_failed_fetch_retries_once_then_reuses_success(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); case, source, witness, promotion, proof = self.fixtures(state)
            request = dict(gamePk='1', case=case, promotion=promotion)
            request_path = state/'request.json'; R.E.atomic(request_path, request)
            raw = json.dumps(dict(gamePk=1)).encode()
            with patch.object(R.E, 'retained_raw_witness', return_value=None), \
                 patch.object(R.urllib.request, 'urlopen', side_effect=[OSError('connection lost'), io.BytesIO(raw)]) as http:
                with self.assertRaisesRegex(OSError, 'connection lost'): R.acquire(state, request, request_path)
                witness = R.acquire(state, request, request_path)
                self.assertEqual([a['status'] for a in witness['networkAttempts']], ['failed', 'retained'])
                self.assertEqual(R.acquire(state, dict(request, implementation='new'), request_path), witness)
                self.assertEqual(http.call_count, 2)

    def test_two_failed_fetches_keep_the_cap_across_implementation_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); case, source, witness, promotion, proof = self.fixtures(state)
            request = dict(gamePk='1', case=case, promotion=promotion)
            request_path = state/'request.json'; R.E.atomic(request_path, request)
            with patch.object(R.E, 'retained_raw_witness', return_value=None), \
                 patch.object(R.urllib.request, 'urlopen', side_effect=OSError('connection lost')) as http:
                for implementation in ('first', 'second'):
                    with self.assertRaisesRegex(OSError, 'connection lost'):
                        R.acquire(state, dict(request, implementation=implementation), request_path)
                with self.assertRaisesRegex(ValueError, 'two recorded network attempts'):
                    R.acquire(state, request, request_path)
                self.assertEqual(http.call_count, 2)

    def test_interrupted_atomic_write_leaves_no_poisoned_immutable_target(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)/'input.json'
            with patch.object(R.FILES.os, 'replace', side_effect=OSError('interrupted publication')):
                with self.assertRaisesRegex(OSError, 'interrupted publication'):
                    R.immutable_bytes(target, b'complete-source')
            self.assertFalse(target.exists())
            R.immutable_bytes(target, b'complete-source')
            self.assertEqual(target.read_bytes(), b'complete-source')
            with self.assertRaisesRegex(ValueError, 'Immutable B1 recovery bytes changed'):
                R.immutable_bytes(target, b'changed-source')

    def test_current_negative_gets_one_scoped_owner_check_and_keeps_original_roster(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); case, source, witness, promotion, old = self.fixtures(state)
            source['roster'].append(dict(player='bench', team='team', side='home', officialPA=0))
            R.E.atomic(Path(witness['path']), source); witness['sha256'] = R.E.sha(Path(witness['path']))
            owner_module = lambda path, name: SimpleNamespace(active=lambda state, pk: True,
                                                              available_memory=lambda: 2*1024**3)
            with patch.object(R, 'approved_cases', return_value=[case]), \
                 patch.object(R, 'latest_promotion', return_value=promotion), \
                 patch.object(R.E, 'module', side_effect=owner_module), \
                 patch.object(R.P, 'load', return_value=old), \
                 patch.object(R.P, 'retained_source', return_value=(source, witness)):
                self.assertEqual(R.next_game(state)['gamePk'], '1')
                current = copy.deepcopy(source); current.update(issues=[], interrupted=[source['members'][0]['pa']],
                    sourceSha256='new-source', implementationSha256='current-b1', status='reconciled')
                # Later response omits a zero-PA bench member; retain original roster.
                current['roster'] = current['roster'][:1]
                raw_path = state/'input.json'; raw_path.write_bytes(b'new-response')
                recovered = dict(path=str(raw_path), sha256=R.E.sha(raw_path), kind='targeted-reacquisition')
                calls = []
                def prove(api, owner_state, selected_promotion, retained, java, classpath, endpoint):
                    projected, evidence = retained; calls.append(retained)
                    self.assertEqual(projected['roster'], source['roster'])
                    self.assertEqual(projected['sourceSha256'], 'original-raw')
                    self.assertEqual(projected['interrupted'], current['interrupted'])
                    self.assertEqual(evidence['additionalSourceEvidence'], recovered)
                    self.assertEqual(projected['issues'], [])
                    output = R.P.proof_path(R.E, state, promotion)
                    result = dict(players=[dict(player=case['player'], status='admitted', issues=[])])
                    R.E.atomic(output, result)
                    return result
                with patch.object(R, 'acquire', return_value=recovered) as acquire, \
                     patch.object(R.B, 'census', return_value=current), patch.object(R.P, 'prove', side_effect=prove):
                    result = R.tick(state, '1', None, None)
                    self.assertEqual(result['status'], 'complete')
                    self.assertFalse(result['rdfChanged'])
                    self.assertEqual(R.tick(state, '1', None, None), result)
                    self.assertIsNone(R.next_game(state))
                    self.assertEqual(acquire.call_count, 1)
                    self.assertEqual(len(calls), 1)

    def test_unresolved_source_or_changed_counts_never_reaches_graph_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); case, source, witness, promotion, old = self.fixtures(state)
            with patch.object(R, 'approved_cases', return_value=[case]), \
                 patch.object(R, 'latest_promotion', return_value=promotion), \
                 patch.object(R.E, 'module', return_value=SimpleNamespace(active=lambda state, pk: True)), \
                 patch.object(R.P, 'load', return_value=old), \
                 patch.object(R.P, 'retained_source', return_value=(source, witness)):
                R.next_game(state)
                raw = state/'input.json'; raw.write_bytes(b'changed-source')
                recovered = dict(path=str(raw), sha256=R.E.sha(raw))
                current = copy.deepcopy(source); current.update(issues=[], interrupted=[source['members'][0]['pa']])
                current['roster'][0]['officialPA'] = 1
                with patch.object(R, 'acquire', return_value=recovered), \
                     patch.object(R.B, 'census', return_value=current), patch.object(R.P, 'prove') as prove:
                    result = R.tick(state, '1', None, None)
                    self.assertEqual(result['status'], 'source-unresolved')
                    self.assertIn('roster/counts', result['error'])
                    prove.assert_not_called()


if __name__ == '__main__': unittest.main()
