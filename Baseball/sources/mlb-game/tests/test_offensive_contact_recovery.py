"""A3 exact-existing contact slices and A2R/A3R bounded retained-first recovery."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, Namespace, RDF
import test_offensive_attribution_addition as existing
A, binding = existing.A, existing.binding


class ContactSlice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (A.ROOT/'data/raw/samples/2026-07-18/824169.json').read_bytes()
        cls.pk = '824169'; cls.root = A.W.C.B.BASE+'data/game/'+cls.pk
        cls.pa = cls.root+'/plate-appearance/3'
        cls.contact = cls.root+'/process/batted-ball-play/bd7f5b7d-c10b-34a6-a491-eb2983b13841'
        census = A.R.P.R.census(cls.raw, cls.pk)
        cls.case = dict(gamePk=cls.pk, plateAppearances=[cls.pa],
            movements=[binding(r) for r in census['resolutions'] if r['pa']==cls.pa],
            battedPlays=[dict(kind='batted_play', plateAppearance=cls.pa, entity=cls.contact)])

    def test_existing_identities_only_and_no_conflicting_or_completed_memberships(self):
        selected = A.select(self.raw, self.pk, self.case)
        self.assertEqual(selected['contact']['context'][0]['battedRunnerResolutions'], [dict(
            atBatIndex='3', runnerIndex='0', resolutionKind='reach', playId=self.contact.rsplit('/',1)[1])])
        for change in ('absent-contact', 'absent-resolution', 'conflicting-contact', 'complete'):
            case = copy.deepcopy(self.case)
            if change == 'absent-contact': case['battedPlays'] = []
            elif change == 'absent-resolution': case['movements'] = []
            else: case['movements'][0]['contactPlay'] = self.contact if change=='complete' else 'urn:other'
            self.assertIsNone(A.select(self.raw, self.pk, case), change)

    def test_only_four_existing_maps_and_original_record_dependencies(self):
        selected = A.select(self.raw, self.pk, self.case)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); mapping = root/'addition.ttl'; context = root/'game-context.json'
            A.execution_inputs(self.raw, self.pk, selected, context, mapping)
            rr = Namespace('http://www.w3.org/ns/r2rml#'); graph = Graph().parse(mapping)
            self.assertEqual({str(n).rsplit('#',1)[1] for n in graph.subjects(RDF.type,rr.TriplesMap)},set(A.CONTACT_SLICE.MAPS))
            rows = A.W.read(context)['liveData']['plays']['allPlays'][0]['_baseballO']
            self.assertEqual([(r['recordIndex'],r['runnerIndex']) for r in rows['runnerEpisodeRecords']],[('0','0')])
        Graph().parse(data=A.shapes(self.pk,selected),format='turtle')

    def test_projection_preserves_original_source_and_unrelated_obligations(self):
        selected = A.select(self.raw,self.pk,self.case)
        new = selected['contact']['census']['plays'][0]
        old = dict(new,status='withheld',links=[],memberships=[dict(atBatIndex='3',runnerIndex='0',lifetimeKey='3/0')])
        unrelated = dict(atBatIndex='1',playId='unrelated',status='withheld',links=[],memberships=[])
        source = dict(gamePk=self.pk,sourceSha256='original-source',plays=[old,unrelated])
        updated,shape,provenance = A.project_census('contactContinuationAdmission',source,selected)
        self.assertEqual(updated['sourceSha256'],'original-source')
        self.assertEqual(updated['plays'][0]['memberships'],old['memberships'])
        self.assertEqual(updated['plays'][1],unrelated)
        self.assertEqual(source['plays'][0]['links'],[])
        self.assertEqual(provenance['retainedSourceSha256'],selected['contact']['census']['sourceSha256'])
        bad = copy.deepcopy(source);bad['plays'][0]['playId']='other'
        with self.assertRaisesRegex(ValueError,'existing contact identity'):A.project_census('contactContinuationAdmission',bad,selected)

    def test_record_alias_must_be_selected_by_existing_source_helper(self):
        row=A.R.P.R.census(self.raw,self.pk)['resolutions'][0]
        rows=[binding(row)]; original=rows[0]['record']; alias=original+'-alias'
        rows.append(dict(rows[0],record=alias))
        self.assertFalse(A.matching_referent(row,rows))
        self.assertTrue(A.matching_referent(row,rows,{original,alias}))
        rows[1]['act']='urn:different-world-act'
        self.assertFalse(A.matching_referent(row,rows,{original,alias}))


class Recovery(unittest.TestCase):
    def request(self,state,version='one'):
        request=dict(case=dict(gamePk='42',plateAppearances=['urn:pa'],movements=[dict(resolution='urn:resolution')]),
            promotion=dict(sha256='promotion'),recoveryScopes=['A2R'],missingRetainedWitnesses=True,
            implementationSha256=version,discoverySha256='discovery')
        A.RECOVERY.save_request(A.owner(),state,request)
        return request

    def test_timeout_then_success_reuses_bytes_and_never_sends_third_get(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);request=self.request(state)
            with patch.object(A.RECOVERY.urllib.request,'urlopen',side_effect=[TimeoutError('timeout'),io.BytesIO(b'{"gamePk":42}')]) as get:
                with self.assertRaises(TimeoutError):A.RECOVERY.acquire(A.owner(),state,request)
                changed=self.request(state,'two')
                result=A.RECOVERY.acquire(A.owner(),state,changed)
                again=A.RECOVERY.acquire(A.owner(),state,changed)
                self.assertEqual(result,again);self.assertEqual(get.call_count,2)
            self.assertEqual(len(A.RECOVERY.retained(A.owner(),state,'42')),1)
            receipt=A.W.read(Path(result['provenance']['path']))
            self.assertEqual(len(receipt['networkAttempts']),2)
            self.assertEqual(receipt['requestSha256'],request['requestSha256'])

    def test_two_bad_responses_remain_quarantined_and_cap_survives_code_change(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);request=self.request(state)
            with patch.object(A.RECOVERY.urllib.request,'urlopen',side_effect=lambda *a,**k:io.BytesIO(b'not-json')) as get:
                for _ in range(2):
                    with self.assertRaises(ValueError):A.RECOVERY.acquire(A.owner(),state,request)
                changed=self.request(state,'two')
                with self.assertRaisesRegex(ValueError,'two recorded'):A.RECOVERY.acquire(A.owner(),state,changed)
                self.assertEqual(get.call_count,2)
            root=state/'pipeline/quarantine/mlb-game/42'
            self.assertEqual(len(list(root.glob('*/attempt-*.json'))),2)
            self.assertFalse(list(root.glob('*/input.json')))

    def test_successful_promotion_retires_only_exact_owned_bytes_and_never_refetches(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);request=self.request(state)
            with patch.object(A.RECOVERY.urllib.request,'urlopen',return_value=io.BytesIO(b'{"gamePk":42}')) as get:
                witness=A.RECOVERY.acquire(A.owner(),state,request)
                promotion=state/'promotion.json';A.W.atomic(promotion,dict(targetedAddition=dict(sourceWitness=witness)))
                result=dict(gamePk='42',sourceWitness=witness,status='complete',promotionEvidence=str(promotion))
                A.RECOVERY.retire(A.owner(),state,result)
                A.RECOVERY.retire(A.owner(),state,result)
                self.assertFalse(Path(witness['path']).exists())
                self.assertEqual(A.RECOVERY.retained(A.owner(),state,'42'),[])
                with self.assertRaisesRegex(ValueError,'no reacquisition'):A.RECOVERY.acquire(A.owner(),state,request)
                self.assertEqual(get.call_count,1)

    def test_retained_source_arriving_after_discovery_prevents_fetch(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);request=self.request(state)
            source=state/'existing.json';source.write_bytes(b'{"gamePk":42}')
            prior=state/'prior.json';A.W.atomic(prior,dict(sourceSha256=A.W.sha(source)))
            witness=dict(path=str(source),sha256=A.W.sha(source),kind='retained-response',
                provenance=dict(path=str(prior),sha256=A.W.sha(prior)))
            with patch.object(A,'fingerprint',return_value='one'),patch.object(A,'latest_promotion',return_value=request['promotion']),\
                    patch.object(A.W.A.SCOPE,'active',return_value=True),patch.object(A,'retained_witnesses',return_value=[witness]),\
                    patch.object(A,'select',return_value=None),patch.object(A.RECOVERY,'acquire') as fetch:
                result=A.tick(state,'42',None,None,None)
            self.assertEqual(result['status'],'no-supported-addition');fetch.assert_not_called()

    def test_discovery_persists_scope_without_network_and_stale_request_consumes_no_retry(self):
        sql=existing.DiscoveryAndRetry()
        with sql.sql() as connection,tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);sql.put(connection)
            promotion=dict(authoritativeRdfSha256='rdf',sha256='promotion')
            with patch.object(A,'fingerprint',return_value='one'),patch.object(A,'latest_promotion',return_value=promotion),\
                    patch.object(A.W.A.SCOPE,'active',return_value=True),patch.object(A,'retained_witnesses',return_value=[]),\
                    patch.object(A.RECOVERY.urllib.request,'urlopen') as fetch:
                self.assertEqual(A.discover(state,connection,limit=1)['gamePk'],'42')
                request=A.W.read(state/A.CONTROL/'42.request.json')
                self.assertEqual(request['recoveryScopes'],['A2R'])
                self.assertEqual(A.W.read(A.RECOVERY.request_path(A.owner(),state,request)),request)
                with patch.object(A,'fingerprint',return_value='two'):
                    result=A.tick(state,'42',None,None,None)
                self.assertEqual((result['status'],result['attempts']),('rediscovery-required',0));fetch.assert_not_called()

    def test_pending_exact_identity_correction_defers_other_additions(self):
        sql=existing.DiscoveryAndRetry()
        with sql.sql() as connection,tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);sql.put(connection,'824327')
            A.W.atomic(state/'pipeline/evidence/nifi/game-promotion/824327/baseline.json',{})
            with patch.object(A,'fingerprint',return_value='v'),patch.object(A.W.A.SCOPE,'active',return_value=True),\
                    patch.object(A,'latest_promotion') as promotion:
                self.assertIsNone(A.discover(state,connection,limit=1));promotion.assert_not_called()
                A.W.atomic(state/'pipeline/control/mlb-game/history-addition/824327-identity.json',dict(status='failed',attempts=2))
                self.assertTrue(A.identity_pending(state,'824327'))
                A.W.atomic(state/'pipeline/control/mlb-game/history-addition/824327-identity.json',dict(status='complete'))
                self.assertFalse(A.identity_pending(state,'824327'))


if __name__=='__main__':unittest.main()
