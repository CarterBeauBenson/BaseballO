"""K1 preserves existing identities and rejects mismatched out evidence."""
import copy
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from rdflib import Graph,Namespace,RDF,URIRef
from pyshacl import validate

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('k1',ROOT/'sources/mlb-game/pipeline/targeted-compound-addition.py')
K=importlib.util.module_from_spec(spec);spec.loader.exec_module(K)
BASE=Namespace('https://baseballontology.org/');OBO=Namespace('http://purl.obolibrary.org/obo/')
CCO=Namespace('https://www.commoncoreontologies.org/')


def fixture():
    return json.loads((ROOT/'data/raw/samples/2026-07-21/824895.json').read_bytes())


class CompoundAddition(unittest.TestCase):
    def test_k3_retained_scope_and_separate_recovery_inventory(self):
        expected={'822981':(47,676356),'823289':(34,694362),'823398':(5,696285),
            '823542':(29,665862),'823770':(19,668930)}
        for pk,turn in expected.items():
            self.assertIn(turn,K.cases()[pk])
            self.assertEqual(K.decisions(pk)['terminalSelectionDecision'],K.TERMINAL_DECISION)
            self.assertTrue(K.retained_hashes(pk))
            self.assertEqual(K.recovery_rows(pk),[])
        for pk,turn in {'824311':(38,691023),'824533':(15,624585),'825039':(56,814439)}.items():
            self.assertEqual(K.cases()[pk],[turn])
            self.assertEqual(K.retained_hashes(pk),set())
            self.assertEqual(K.recovery_rows(pk)[0]['sourceRecoveryDecision'],K.SOURCE_RECOVERY)
            self.assertEqual(K.decisions(pk)['sacrificeFlyDecision'],K.SACRIFICE_DECISION)
            self.assertNotIn('selectionDecision',K.decisions(pk))
            self.assertNotIn('terminalSelectionDecision',K.decisions(pk))

    def test_k3_missing_changed_or_manifest_pinned_inputs_never_acquire(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(K.urllib.request,'urlopen',
                side_effect=AssertionError('K3 must not acquire')):
            state=Path(directory)
            for pk in ('822981','823289','823398','823542','823770'):
                with patch.object(K,'ROOT',state/'repo'),patch.object(K,'approved'), \
                        self.assertRaisesRegex(ValueError,'K3 approved retained input is unavailable'):
                    K.acquire(state,pk)
                path=K.input_directory(state,pk)/'input.json';path.parent.mkdir(parents=True)
                path.write_text('{}')
                with self.assertRaisesRegex(ValueError,'K3 interrupted input differs'):
                    K.acquire(state,pk)
                K.W.atomic(path.with_name('acquisition.json'),dict(path=str(path),sha256=K.W.sha(path)))
                with self.assertRaisesRegex(ValueError,'K3 retained acquisition is outside'):
                    K.acquire(state,pk)

    def test_separate_sacrifice_recovery_reuses_bytes_and_bounds_failed_fetches(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);raw=b'{"gamePk":824311}'
            with patch.object(K.urllib.request,'urlopen',side_effect=[OSError('disconnect'),io.BytesIO(raw)]) as http:
                with self.assertRaisesRegex(OSError,'disconnect'):K.acquire(state,'824311')
                witness=K.acquire(state,'824311')
                self.assertEqual(witness['sourceRecoveryDecision'],K.SOURCE_RECOVERY)
                self.assertEqual(K.acquire(state,'824311'),witness)
                self.assertEqual(http.call_count,2)
                self.assertEqual(Path(witness['path']).read_bytes(),raw)
            with patch.object(K.urllib.request,'urlopen',side_effect=OSError('disconnect')) as http:
                for _ in range(2):
                    with self.assertRaises(OSError):K.acquire(state,'824533')
                with patch.object(K,'fingerprint',return_value='changed-worker'), \
                        self.assertRaisesRegex(ValueError,'two network attempts'):
                    K.acquire(state,'824533')
                self.assertEqual(http.call_count,2)

    def test_unpinned_sacrifice_retains_census_and_passes_complete_document(self):
        raw=(ROOT/'data/raw/samples/2026-08-10/822780.json').read_bytes()
        with patch.object(K,'retained_hashes',return_value=set()), \
                patch.object(K.C,'compound_double_play_parts',wraps=K.C.compound_double_play_parts) as selector:
            selected=K.select(raw,'822780')
        self.assertIn('battingCensus',selected)
        self.assertEqual(selector.call_args.kwargs['document'],json.loads(raw))
        self.assertEqual(selected['battingCensus']['sourceSha256'],K.W.sha(ROOT/'data/raw/samples/2026-08-10/822780.json'))

    def test_recovery_keeps_prior_eg6_boundary_without_k3_filtering(self):
        raw=(ROOT/'data/raw/samples/2026-08-10/822780.json').read_bytes()
        recovery=[dict(atBatIndex=54,sourceEventType='sac_fly_double_play')]
        with patch.object(K,'retained_hashes',return_value=set()),patch.object(K,'recovery_rows',return_value=recovery):
            self.assertTrue(K.select(raw,'822780')['plateAppearances'][0]['sacrificeFly'])
            document=json.loads(raw);play=next(p for p in document['liveData']['plays']['allPlays'] if p['atBatIndex']==54)
            play['runners'][0]['details']['playIndex']=play['playEvents'][-1]['index']-1
            with patch.object(K.W.C.B.SOURCE,'reconcile',return_value={'blockingIssues':[]}), \
                    patch.object(K.C,'compound_double_play_parts') as selector, \
                    self.assertRaisesRegex(ValueError,'outside this recovery scope'):
                K.select(json.dumps(document).encode(),'822780')
            selector.assert_not_called()

    def test_k2_completed_field_reviews_and_foul_tip_keep_terminal_requirements(self):
        play=fixture()['liveData']['plays']['allPlays'][22]
        expected=K.C.compound_double_play_parts(play)
        play['about']['hasReview']=True
        play['reviewDetails']=dict(inProgress=False,isOverturned=True,reviewType='MA',
            additionalReviews=[dict(inProgress=False,isOverturned=True,reviewType='MJ')])
        play['result']['description']=('Team challenged (tag play), call on the field was overturned: '
            'Catcher challenged (pitch result), call on the field was overturned: '+play['result']['description'])
        self.assertEqual(K.C.compound_double_play_parts(play),expected)
        play['reviewDetails']['additionalReviews'][0]['inProgress']=True
        self.assertEqual(K.C.compound_double_play_parts(play),[])
        play=fixture()['liveData']['plays']['allPlays'][22]
        play['result']['description']=play['result']['description'].replace('strikes out swinging','strikes out on a foul tip')
        self.assertEqual(K.C.compound_double_play_parts(play),[])  # Wording alone is insufficient.
        play['playEvents'][-1]['details']['call']['code']='T'
        self.assertEqual(K.C.compound_double_play_parts(play),expected)
        play['runners'][1]['movement']['outNumber']=3
        self.assertEqual(K.C.compound_double_play_parts(play),[])

    def test_k2_sacrifice_fly_uses_only_selected_existing_maps(self):
        raw=(ROOT/'data/raw/samples/2026-08-10/822780.json').read_bytes()
        selected=K.select(raw,'822780')
        self.assertEqual(len(selected['plateAppearances']),1)
        self.assertTrue(selected['plateAppearances'][0]['sacrificeFly'])
        with tempfile.TemporaryDirectory() as directory:
            context=Path(directory)/'game-context.json';mapping=Path(directory)/'addition.rml.ttl'
            K.execution_inputs(raw,'822780',selected,context,mapping)
            doc=json.loads(context.read_bytes());plays=doc['liveData']['plays']['allPlays']
            self.assertEqual([p['about']['atBatIndex'] for p in plays],[54])
            mapped=Graph().parse(mapping);rr=Namespace('http://www.w3.org/ns/r2rml#')
            self.assertEqual(set(mapped.objects(None,rr['class'])),{BASE.DoublePlayProcess,BASE.SacrificeFlyProcess})
        original=copy.deepcopy(selected['battingCensus'])
        original['sourceSha256']='original-promotion-source'
        row=next(r for r in original['members'] if r['atBatIndex']==54)
        row['resultType']=None;row.pop('compoundResultType',None)
        original['issues'].append(dict(code='UNRESOLVED_COMPLETED_RESULT',atBatIndex=54,eventType='sac_fly_double_play'))
        projected,_,provenance=K.project_census('battingAdmission',original,selected)
        self.assertEqual(projected['sourceSha256'],'original-promotion-source')
        self.assertEqual(projected['roster'],original['roster'])
        self.assertEqual(next(r for r in projected['members'] if r['atBatIndex']==54)['resultType'],str(BASE.SacrificeFlyProcess))
        self.assertEqual([r for r in projected['members'] if r['atBatIndex']!=54],
            [r for r in original['members'] if r['atBatIndex']!=54])
        self.assertEqual(provenance['sourceSha256'],selected['sourceSha256'])
        self.assertEqual(provenance['selectionDecision'],K.COMPLETION_DECISION)

    def test_compound_proof_bridge_keeps_exact_original_producers(self):
        evidence=K.W.C.B.module(K.HERE/'admission-evidence.py','k2_proof_compatibility')
        compatibility=evidence.read(evidence.COMPATIBILITY_PATH)
        bridge=evidence.selection_repairs(compatibility)[0]
        self.assertEqual(evidence.sha(ROOT/'scripts/pipeline/prepare-rml-context.py'),bridge['currentContextSha256'])
        for family,entry in bridge['families'].items():
            adapter=evidence.module(K.HERE/(family+'-admission.py'),'k2_'+family.replace('-','_'))
            self.assertEqual(adapter.fingerprint(),entry['currentImplementationSha256'])
            reused=evidence.code_equivalence(family,entry['previousImplementationSha256'],adapter.fingerprint())
            self.assertIsNotNone(reused)
            self.assertEqual(reused['previousImplementationSha256'],entry['previousImplementationSha256'])
            self.assertIsNone(evidence.code_equivalence(family,'unreviewed-producer',adapter.fingerprint()))
        for kind,entry in bridge['derivedProofs'].items():
            self.assertEqual(evidence.prior_versions(kind,entry['currentImplementationSha256']),
                entry['previousImplementationSha256s'])
            previous=compatibility[bridge['previousRepair']].get('derivedProofs',{}).get(kind)
            if previous:
                self.assertIn(previous['currentImplementationSha256'],entry['previousImplementationSha256s'])
                self.assertTrue(set(previous['previousImplementationSha256s']).issubset(
                    entry['previousImplementationSha256s']))

    def test_k2_missing_or_changed_retained_input_cannot_trigger_acquisition(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(K.urllib.request,'urlopen',
                side_effect=AssertionError('K2 must not acquire')):
            state=Path(directory)
            with patch.object(K,'ROOT',state/'repo'),patch.object(K,'approved'), \
                    self.assertRaisesRegex(ValueError,'approved retained input is unavailable'):
                K.acquire(state,'823109')
            path=K.input_directory(state,'823109')/'input.json';path.parent.mkdir(parents=True)
            path.write_text('{}')
            with self.assertRaisesRegex(ValueError,'differs from the accepted retained response'):
                K.acquire(state,'823109')

    def test_called_strike_wording_and_completed_earlier_pitch_review(self):
        play=fixture()['liveData']['plays']['allPlays'][22]
        expected=K.C.compound_double_play_parts(play)
        play['result']['description']=play['result']['description'].replace('strikes out swinging','called out on strikes')
        event=play['playEvents'][0]
        event['details']['hasReview']=True
        event['reviewDetails']=dict(inProgress=False,isOverturned=False,reviewType='MJ')
        self.assertEqual(K.C.compound_double_play_parts(play),expected)
        event['reviewDetails']['inProgress']=True
        self.assertEqual(K.C.compound_double_play_parts(play),[])

    def test_real_source_selects_exact_existing_parts_and_b1_whole(self):
        doc=fixture();play=doc['liveData']['plays']['allPlays'][22];before=copy.deepcopy(play)
        parts=K.C.compound_double_play_parts(play)
        self.assertEqual(parts,[dict(atBatIndex='22',runnerIndex='0',runnerId='592518'),
                                dict(atBatIndex='22',runnerIndex='1',runnerId='630105')])
        self.assertEqual(play,before)
        census=K.W.C.B.census(json.dumps(doc).encode(),'824895')
        self.assertEqual(next(r for r in census['members'] if r['atBatIndex']==22)['resultType'],str(BASE.DoublePlayProcess))

    def test_unknown_continuity_or_wrong_membership_is_not_selected(self):
        for fault in ('narrative','participant','event','third-out','review','extra-out','safe','pitch'):
            p=fixture()['liveData']['plays']['allPlays'][22]
            if fault=='narrative':p['result']['description']='Strikeout Double Play'
            elif fault=='participant':p['runners'][1]['details']['runner']['id']=p['matchup']['batter']['id']
            elif fault=='event':p['runners'][1]['details']['playIndex']=0
            elif fault=='third-out':p['count']['outs']=3
            elif fault=='review':p['about']['hasReview']=True
            elif fault=='extra-out':p['runners'].append(copy.deepcopy(p['runners'][1]))
            elif fault=='safe':p['runners'][1]['movement']['isOut']=False
            else:p['playEvents'][-1]['isPitch']=False
            self.assertEqual(K.C.compound_double_play_parts(p),[],fault)

    def test_addition_cannot_manufacture_missing_referents(self):
        p=fixture()['liveData']['plays']['allPlays'][22];game='https://baseballontology.org/data/game/824895'
        selected=dict(pa=game+'/plate-appearance/22',result=game+'/plate-appearance/22/result',parts=K.C.compound_double_play_parts(p))
        shape=Graph().parse(data=K.shapes('824895',selected),format='turtle')
        result,pa=URIRef(selected['result']),URIRef(selected['pa']);graph=Graph()
        def pattern(entity,judgment_type,decision_type):
            judgment=URIRef(str(entity)+'/j');decision=URIRef(str(entity)+'/d');record=URIRef(str(entity)+'/r')
            for triple in [(entity,OBO.BFO_0000117,judgment),(judgment,RDF.type,judgment_type),
                (judgment,CCO.ont00001986,decision),(decision,RDF.type,decision_type),
                (decision,CCO.ont00001808,entity),(record,RDF.type,BASE.BaseballEventRecord)]:graph.add(triple)
            for node in (entity,judgment,decision):graph.add((record,CCO.ont00001808,node))
        graph.add((pa,RDF.type,BASE.PlateAppearance))
        for kind in (BASE.DoublePlayProcess,BASE.BaseballInstitutionalProcess):graph.add((result,RDF.type,kind))
        graph.add((result,OBO.BFO_0000132,pa));pattern(result,BASE.BaseballAdjudicationAct,BASE.BaseballDecisionICE)
        for part in selected['parts']:
            out=URIRef(game+'/runner-resolution/out/22/'+part['runnerIndex']);person=URIRef(str(BASE)+'data/player/'+part['runnerId'])
            graph.add((result,CCO.ont00001777,out));graph.add((out,OBO.BFO_0000132,pa));graph.add((out,OBO.BFO_0000057,person))
            for kind in (BASE.OutProcess,BASE.RunnerResolutionProcess):graph.add((out,RDF.type,kind))
            pattern(out,BASE.OutJudgmentAct,BASE.OutDecisionICE)
        self.assertTrue(validate(graph,shacl_graph=shape)[0])
        graph.remove((out,OBO.BFO_0000057,person))
        self.assertFalse(validate(graph,shacl_graph=shape)[0])
        with tempfile.TemporaryDirectory() as directory:
            context=Path(directory)/'game-context.json';mapping=Path(directory)/'addition.rml.ttl'
            K.execution_inputs(b'', '824895',selected,context,mapping)
            mapped=Graph().parse(mapping);rr=Namespace('http://www.w3.org/ns/r2rml#')
            self.assertEqual(set(mapped.objects(None,rr['class'])),{BASE.DoublePlayProcess})
            self.assertNotIn('{$.gamePk}',mapping.read_text())

    def test_bounded_inventory_requires_first_game_and_reuses_acquisition(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(K,'fingerprint',return_value='v'):
            state=Path(directory)
            self.assertEqual(K.next_game(state),'823327')
            K.W.atomic(state/'pipeline/control/mlb-game/compound-addition/823327.json',dict(status='failed',attempts=2,implementationSha256='v'))
            self.assertIsNone(K.next_game(state))
            with self.assertRaises(ValueError):K.acquire(state,'999999')

    def test_recorded_followup_uses_standing_scope_and_skips_completed_originals(self):
        self.assertEqual(K.cases()['824385'],[(35,701678)])
        self.assertEqual(K.decisions('824385')['scopeDecision'],
            'archive/design-records/metric-repair-scope-2026-09-30/review.json')
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory)
            for pk in K.CASES:
                K.W.atomic(state/'pipeline/control/mlb-game/compound-addition'/(pk+'.json'),dict(status='complete'))
            self.assertEqual(K.next_game(state),'824385')
            K.W.atomic(state/'pipeline/control/mlb-game/compound-addition/824385.json',dict(status='complete'))
            self.assertEqual(K.next_game(state),'822702')

    def test_two_recorded_turns_remain_separate_in_selection_and_shapes(self):
        doc=fixture();first=doc['liveData']['plays']['allPlays'][22]
        second=copy.deepcopy(first);second['atBatIndex']=23;second['about']['atBatIndex']=23
        doc['liveData']['plays']['allPlays'][23]=second
        batter=first['matchup']['batter']['id']
        with patch.object(K,'cases',return_value={'824895':[(22,batter),(23,batter)]}), \
             patch.object(K.W.C.B.SOURCE,'reconcile',return_value={'blockingIssues':[]}):
            selected=K.select(json.dumps(doc).encode(),'824895')
            self.assertEqual(len(selected['plateAppearances']),2)
            self.assertEqual({r['atBatIndex'] for r in selected['parts']},{'22','23'})
            graph=Graph().parse(data=K.shapes('824895',selected),format='turtle')
            sh=Namespace('http://www.w3.org/ns/shacl#')
            nodes=list(graph.subjects(RDF.type,sh.NodeShape))
            self.assertEqual(len(nodes),2)
            self.assertTrue(all(len(list(graph.objects(n,sh.targetNode)))==1 for n in nodes))
            self.assertFalse(K.completed(dict(status='complete',selectedTurns=[[22,batter]]),'824895'))
            self.assertTrue(K.completed(dict(status='complete',selectedTurns=[[22,batter],[23,batter]]),'824895'))

    def test_retained_response_is_copied_without_acquisition_or_rewriting_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);source=state/'pipeline/quarantine/mlb-game/824895/previous/input.json'
            source.parent.mkdir(parents=True);raw=json.dumps(fixture()).encode();source.write_bytes(raw)
            with patch.object(K.urllib.request,'urlopen',side_effect=AssertionError('retained input exists')):
                witness=K.acquire(state,'824895')
                self.assertEqual(witness['kind'],'retained-response-copy')
                self.assertEqual(source.read_bytes(),raw)
                self.assertEqual(K.W.sha(Path(witness['path'])),witness['sha256'])
                self.assertEqual(K.acquire(state,'824895'),witness)
            promoted=state/'promotion.json'
            K.W.atomic(promoted,dict(gamePk='824895',targetedAddition=dict(sourceWitness=witness)))
            result=dict(gamePk='824895',status='complete',sourceWitness=witness,promotionEvidence=str(promoted),
                selectedTurns=[list(value) for value in K.cases()['824895']])
            self.assertTrue(K.needs_retirement(state,result))
            retired=K.retire_input(state,result)
            self.assertFalse(Path(witness['path']).exists())
            self.assertEqual(source.read_bytes(),raw)
            self.assertEqual(K.retire_input(state,result),retired)  # Interrupted final receipt is recoverable.
            self.assertFalse(K.needs_retirement(state,retired))


if __name__=='__main__':unittest.main()
