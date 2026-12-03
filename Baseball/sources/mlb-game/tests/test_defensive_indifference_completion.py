"""D3's existing type-only map, retained scope and exact RR expectation update."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rdflib import Graph, Namespace, RDF
from test_offensive_attribution_addition import A


class DefensiveIndifferenceCompletion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence=A.W.read(A.ROOT/'archive/design-records/mlb-game-defensive-indifference-completion/source-evidence.json')
        cls.witness=cls.evidence['sourceWitness'];path=Path(cls.witness['path'])
        if not path.is_file():raise unittest.SkipTest('Approved retained D3 response is not installed')
        if A.W.sha(path)!=cls.witness['sha256']:raise ValueError('Approved retained D3 response changed')
        cls.raw=path.read_bytes();cls.pk='822711'
        cls.case=dict(gamePk=cls.pk,plateAppearances=[cls.evidence['unresolved'][0]['plateAppearance']],
            movements=cls.evidence['movements'],battedPlays=[])

    def selected(self):
        return A.select(self.raw,self.pk,self.case,allow_independent=True)

    def test_exact_retained_missing_type_and_no_completed_or_conflicting_referent(self):
        selected=self.selected()
        self.assertEqual(selected['independent'],[dict(atBatIndex='75',runnerIndex='0',runnerId='695578')])
        self.assertEqual(A.decisions(selected)['independentDecision'],A.INDEPENDENT_DECISION)
        self.assertIsNone(A.select(self.raw,self.pk,self.case))
        for field,value in [('independentStealAct',selected['referents'][0]['act']),('runner','urn:other'),('episode','urn:other')]:
            case=copy.deepcopy(self.case);case['movements'][0][field]=value
            self.assertIsNone(A.select(self.raw,self.pk,case,allow_independent=True))

    def test_unaccepted_d3_and_eg6_shared_selector_rows_are_not_selected(self):
        selected=self.selected()
        with patch.object(A,'independent_accepted',return_value=False):
            self.assertIsNone(self.selected())
            with self.assertRaisesRegex(ValueError,'D3 is not accepted'):
                A.execution_inputs(self.raw,self.pk,selected,None,None)
        # A shared-selector row is not D3 authority for a different source event.
        with patch.object(A.D2,'select',return_value=[dict(atBatIndex='75',runnerIndex='1',runnerId='671277')]):
            self.assertIsNone(self.selected())

    def test_type_only_mapping_and_selected_owning_shapes(self):
        selected=self.selected()
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);mapping=root/'addition.ttl';context=root/'game-context.json'
            A.execution_inputs(self.raw,self.pk,selected,context,mapping)
            rr=Namespace('http://www.w3.org/ns/r2rml#');graph=Graph().parse(mapping)
            self.assertEqual({str(n).rsplit('#',1)[1] for n in graph.subjects(RDF.type,rr.TriplesMap)},set(A.D2.MAPS))
            rows=A.W.read(context)['liveData']['plays']['allPlays']
            self.assertEqual(rows,[dict(_baseballO=dict(defensiveIndifferenceActs=selected['independent']))])
        Graph().parse(data=A.shapes(self.pk,selected),format='turtle')

    def test_real_map_emits_only_the_reviewed_missing_type(self):
        sys.path.insert(0,str(A.ROOT/'tests'))
        from test_rmlmapper_iterator_compatibility import installed_tools
        from rdflib.compare import isomorphic
        from pyshacl import validate
        selected=self.selected();java,mapper=installed_tools()
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);mapping=root/'addition.rml.ttl';context=root/'game-context.json';output=root/'addition.ttl'
            A.execution_inputs(self.raw,self.pk,selected,context,mapping)
            result=subprocess.run([str(java),'-Xmx256m','-jar',str(mapper),'-m',str(mapping),'-o',str(output),
                '-s','turtle','-b','https://baseballontology.org/mapping/mlb-direct','--strict'],cwd=root,capture_output=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
            delta=Graph().parse(output)
        expected=Graph().parse(data=self.evidence['missingTriple'],format='nt')
        self.assertEqual(len(delta),1);self.assertTrue(isomorphic(delta,expected))
        rdf=Path(self.evidence['retainedRdf']['path'])
        self.assertEqual(A.W.sha(rdf),self.evidence['retainedRdf']['sha256'])
        base=Graph().parse(rdf,format='nt')
        shape=Graph().parse(data=A.shapes(self.pk,selected),format='turtle')
        self.assertFalse(validate(base,shacl_graph=shape,advanced=True)[0])
        self.assertTrue(validate(base+delta,shacl_graph=shape,advanced=True)[0])

    def test_recovery_request_cannot_borrow_a_retained_arrival_for_d3(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);prior=state/'prior.json';A.W.atomic(prior,dict(sourceSha256=self.witness['sha256']))
            witness=dict(self.witness,provenance=dict(path=str(prior),sha256=A.W.sha(prior)))
            request=dict(case=self.case,promotion=dict(sha256='promotion'),recoveryScopes=['A2R'],
                missingRetainedWitnesses=True,implementationSha256='v',discoverySha256='discovery')
            A.RECOVERY.save_request(A.owner(),state,request)
            with patch.object(A,'fingerprint',return_value='v'),patch.object(A,'latest_promotion',return_value=request['promotion']),\
                    patch.object(A.W.A.SCOPE,'active',return_value=True),patch.object(A,'retained_witnesses',return_value=[witness]),\
                    patch.object(A,'select',wraps=A.select) as selection,patch.object(A.W,'add_game') as addition,\
                    patch.object(A.RECOVERY,'acquire') as acquire:
                result=A.tick(state,self.pk,None,None,None)
            self.assertEqual(result['status'],'no-supported-addition')
            self.assertFalse(selection.call_args.kwargs['allow_independent'])
            addition.assert_not_called();acquire.assert_not_called()

    def test_new_retained_only_request_can_reuse_prior_recovery(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);prior=state/'acquisition.json';A.W.atomic(prior,dict(sourceSha256=self.witness['sha256']))
            witness=dict(self.witness,kind='targeted-reacquisition',recoveryScopes=['A2R'],
                provenance=dict(path=str(prior),sha256=A.W.sha(prior)))
            selected=self.selected()
            request=dict(case=self.case,promotion=dict(sha256='promotion'),sourceWitness=witness,selected=selected,
                implementationSha256='v',discoverySha256='discovery')
            A.RECOVERY.save_request(A.owner(),state,request)
            with patch.object(A,'fingerprint',return_value='v'),patch.object(A,'latest_promotion',return_value=request['promotion']),\
                    patch.object(A.W.A.SCOPE,'active',return_value=True),patch.object(A,'select',wraps=A.select) as selection,\
                    patch.object(A,'reconcile_recovered',return_value=dict(plateAppearances=[75])) as reconciliation,\
                    patch.object(A.W,'add_game',return_value=dict(status='complete',addedTripleCount=1)) as addition,\
                    patch.object(A.RECOVERY,'acquire') as acquire,patch.object(A.RECOVERY,'retire'):
                result=A.tick(state,self.pk,None,None,None)
            self.assertEqual(result['status'],'complete',result)
            self.assertTrue(selection.call_args.kwargs['allow_independent'])
            reconciliation.assert_called_once_with(state,request,self.raw,selected)
            addition.assert_called_once();acquire.assert_not_called()

    def test_prior_recovery_compares_selected_independent_pa_counts(self):
        selected=self.selected();batting=SimpleNamespace(census=Mock(return_value={'current':True}),project_census=Mock())
        witness={'path':'original'};source={'sourceSha256':'old'}
        evidence=SimpleNamespace(PLAYER_PARTICIPATION=SimpleNamespace(B=batting,
            retained_source=Mock(return_value=(source,witness))))
        request=dict(case=self.case,promotion=dict(path='promotion.json'))
        with patch.object(A.W,'module',return_value=evidence),patch.object(A.W.I,'validated_promotion_record',return_value={}):
            result=A.reconcile_recovered(Path('state'),request,self.raw,selected)
        batting.project_census.assert_called_once_with(source,{'current':True},[75])
        self.assertEqual(result['plateAppearances'],[75])

    def test_rr_projection_changes_only_selected_type_and_preserves_provenance(self):
        selected=self.selected();current=copy.deepcopy(selected['referents'][0]);old=dict(current,stealAttempt=False)
        unrelated=dict(old,act='urn:unrelated',resolution='urn:other')
        source=dict(gamePk=self.pk,game=A.W.C.B.BASE+'data/game/'+self.pk,sourceSha256='original-source',
            status='withheld',issues=[dict(code='UNRELATED')],resolutions=[old,unrelated])
        updated,shapes,provenance=A.project_census('runnerResolutionAdmission',source,selected)
        self.assertEqual(updated,dict(source,resolutions=[current,unrelated]))
        self.assertFalse(source['resolutions'][0]['stealAttempt'])
        self.assertEqual(provenance['retainedSourceSha256'],self.witness['sha256'])
        self.assertEqual(provenance['decision'],A.INDEPENDENT_DECISION)
        bad=copy.deepcopy(source);bad['resolutions'][0]['destination']='3B'
        with self.assertRaisesRegex(ValueError,'identity or outcome'):A.project_census('runnerResolutionAdmission',bad,selected)
        bad=copy.deepcopy(source);bad['resolutions'].append(copy.deepcopy(old))
        with self.assertRaisesRegex(ValueError,'exact selected'):A.project_census('runnerResolutionAdmission',bad,selected)
        self.assertIsNone(A.project_census('runnerResolutionAdmission',updated,selected))


if __name__=='__main__':unittest.main()
