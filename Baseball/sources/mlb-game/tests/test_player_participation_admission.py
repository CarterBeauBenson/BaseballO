"""The same B1 constraints can pass or fail independently for each player."""
import copy
import importlib.util
import unittest
import tempfile
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
from pyshacl import validate
from rdflib import Graph, RDF, URIRef
from test_batting_admission import ROOT, fixture, retained_identity_fixture, BASE, CCO, OBO

spec=importlib.util.spec_from_file_location('player_participation',ROOT/'sources/mlb-game/pipeline/player-participation-admission.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
E=P.B.module(ROOT/'sources/mlb-game/pipeline/admission-evidence.py','participation_test_evidence')


class PlayerParticipation(unittest.TestCase):
    def test_roster_only_reuse_is_independent_of_batting_and_child_but_hash_bound(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);source,graph=fixture()
            source.update(gamePk='1',sourceSha256='original-source',issues=[])
            source['roster'][0]['officialPA']+=1  # Player count fails; roster still conforms.
            marker=state/'marker.json';E.atomic(marker,dict(gamePk='1'))
            promotion=dict(gamePk='1',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker),
                authoritativeGraph='graph',authoritativeRdfSha256='rdf',rawSha256='original-source')
            version='a'*64;path=E.refresh_path(state,promotion,'players',version)
            E.atomic(path.with_suffix('.source.json'),source)
            shapes=P.shape_text(source);path.with_suffix('.shapes.ttl').write_bytes(shapes.encode())
            _,report,_=validate(graph,shacl_graph=Graph().parse(data=shapes,format='turtle'),advanced=True)
            report.serialize(destination=path.with_suffix('.report.ttl'),format='turtle')
            proof=dict(artifactType='baseballo-player-participation-admission',contractVersion=1,
                gamePk='1',graph='graph',authoritativeRdfSha256='rdf',promotionSourceSha256='original-source',
                validationSourceSha256='original-source',implementationSha256=version,engine='jena',
                paBoundaries=dict(implementationSha256='unsupported-child'),**P.outcome(source,report))
            self.assertTrue(proof['rosterComplete']);self.assertTrue(any(p['status']=='withheld' for p in proof['players']))
            for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                proof[key]=E.sha(path.with_suffix(suffix))
            E.atomic(path,proof);E.atomic(path.with_suffix('.receipt.json'),dict(
                promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
            original=path.read_bytes()
            with patch.object(P,'shape_text',side_effect=AssertionError('No batting-shape dependency')), \
                    patch.object(P.PA,'verify',side_effect=AssertionError('No boundary dependency')), \
                    patch.object(P,'retained_source',side_effect=AssertionError('No source recovery')):
                reused=P.load_roster(E,state,promotion)
            self.assertEqual(set(reused),{'rosterComplete','rosterEvidence'})
            self.assertTrue(reused['rosterComplete']);self.assertEqual(path.read_bytes(),original)
            self.assertEqual(reused['rosterEvidence']['originalImplementationSha256'],version)
            self.assertEqual(reused['rosterEvidence']['originalProofSha256'],E.sha(path))
            self.assertEqual(reused['rosterEvidence']['reportSha256'],proof['reportSha256'])
            with patch.object(P,'roster_shape_text',return_value=P.roster_shape_text(source).replace('B1/E1 game roster differs','changed contract')):
                self.assertIsNone(P.load_roster(E,state,promotion))
            with self.assertRaisesRegex(ValueError,'another graph'):
                P.load_roster(E,state,dict(promotion,authoritativeRdfSha256='changed'))
            for suffix in ('.source.json','.shapes.ttl','.report.ttl'):
                artifact=path.with_suffix(suffix);saved=artifact.read_bytes();artifact.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError,'artifact changed'):P.load_roster(E,state,promotion)
                artifact.write_bytes(saved)

    def test_identical_participation_report_survives_boundary_change_without_source_revision(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);source,graph=fixture()
            source.update(gamePk='1',sourceSha256='original-source',issues=[])
            b1=state/'pipeline/evidence/mlb-game/1/original/batting-admission.json'
            E.atomic(b1.with_suffix('.source.json'),source)
            E.atomic(b1,dict(gamePk='1',sourceSha256='original-source',authoritativeRdfSha256='rdf',
                implementationSha256=P.B.previous_fingerprints()[-1],sourceCensusSha256=E.sha(b1.with_suffix('.source.json'))))
            marker=state/'marker.json';E.atomic(marker,dict(gamePk='1',battingAdmission=str(b1),battingAdmissionSha256=E.sha(b1)))
            promotion=dict(gamePk='1',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker),
                authoritativeGraph='graph',authoritativeRdfSha256='rdf',rawSha256='original-source')
            version='a'*64;path=E.refresh_path(state,promotion,'players',version)
            E.atomic(path.with_suffix('.source.json'),source)
            shapes=P.shape_text(source);path.with_suffix('.shapes.ttl').write_bytes(shapes.encode())
            _,report,_=validate(graph,shacl_graph=Graph().parse(data=shapes,format='turtle'),advanced=True)
            report.serialize(destination=path.with_suffix('.report.ttl'),format='turtle')
            child=dict(implementationSha256='unsupported-boundary-producer')
            proof=dict(artifactType='baseballo-player-participation-admission',contractVersion=1,
                gamePk='1',graph='graph',authoritativeRdfSha256='rdf',promotionSourceSha256='original-source',
                validationSourceSha256='original-source',implementationSha256=version,paBoundaries=child,engine='jena',
                **P.outcome(source,report))
            for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                proof[key]=E.sha(path.with_suffix(suffix))
            def save(value):
                E.atomic(path,value);E.atomic(path.with_suffix('.receipt.json'),dict(
                    promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
            save(proof);original=path.read_bytes()
            with patch.object(E,'retained_raw_witness',side_effect=AssertionError('Do not replace the original census')):
                reused=P.load(E,state,promotion)
            self.assertEqual(reused['implementationSha256'],version)
            self.assertEqual(reused['validationSourceSha256'],'original-source')
            self.assertEqual(reused['players'],proof['players']);self.assertTrue(reused['rosterComplete'])
            self.assertNotIn('paBoundaries',reused);self.assertTrue(reused['paBoundaryRefreshPending'])
            self.assertEqual(reused['participationReuse']['originalProofSha256'],E.sha(path))
            self.assertFalse(P.needs_compound_refresh(reused));self.assertEqual(path.read_bytes(),original)
            save(dict(proof,paBoundaries=None))
            self.assertTrue(P.load(E,state,promotion)['paBoundaryRefreshPending'])
            save(proof)
            for changed in (dict(source,sourceSha256='later-response'),dict(source,roster=[dict(source['roster'][0],officialPA=2),source['roster'][1]])):
                with self.subTest(changed=changed),patch.object(P,'retained_source',return_value=(changed,{})):
                    self.assertIsNone(P.load(E,state,promotion))
            self.assertIsNone(P.load(E,state,dict(promotion,authoritativeRdfSha256='changed')))
            path.with_suffix('.report.ttl').write_text('changed report',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'artifact changed'):P.load(E,state,promotion)

    def test_reused_participation_skips_roster_refresh_but_keeps_pending_boundary_work(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);marker=state/'marker.json';E.atomic(marker,dict(gamePk='1'))
            promotion=dict(gamePk='1',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
            reused=dict(implementationSha256='original',players=[],
                participationReuse=dict(implementationSha256=E.PLAYER_PARTICIPATION.fingerprint()))
            loader=E.module
            def module(path,name):
                return SimpleNamespace(available_memory=lambda:2*1024**3) if Path(path).name=='process_state.py' else loader(path,name)
            with patch.object(E,'module',side_effect=module),patch.object(E,'diagnostic',return_value={'evidenceState':'current'}),\
                    patch.object(E,'load',side_effect=lambda a,s,p,f:dict(status='withheld' if f=='runner-boundary' else 'admitted')),\
                    patch.object(E.PLAYER_PARTICIPATION,'load',return_value=reused),\
                    patch.object(E.PLAYER_PARTICIPATION,'retained_source',return_value=({},{})),\
                    patch.object(E.PLAYER_PARTICIPATION,'prove',return_value=dict(rosterComplete=True,players=[])) as prove,\
                    patch.object(E.EXISTING_GRAPH,'load',return_value={}):
                self.assertEqual(E.refresh_game(state,promotion,None,None)['status'],'current');prove.assert_not_called()
                reused['paBoundaryRefreshPending']=True
                self.assertEqual(E.refresh_game(state,promotion,None,None)['refreshed'],['player-participation'])
                prove.assert_called_once()

    def test_prior_stricter_batting_edge_rejects_a_future_census_change(self):
        adapter=E.PLAYER_PARTICIPATION.B;previous=adapter.previous_fingerprints()[-1]
        self.assertIsNotNone(E.code_equivalence('batting',previous,adapter.fingerprint()))
        original=Path.read_text
        def changed(path,*args,**kwargs):
            text=original(path,*args,**kwargs)
            return text.replace('single_actual=(len(actual)==1','single_actual=(len(actual)==2') if path==Path(adapter.__file__) else text
        with patch.object(Path,'read_text',changed):
            self.assertEqual(adapter.previous_fingerprints(),())
            self.assertIsNone(E.code_equivalence('batting',previous,adapter.fingerprint()))

    def test_current_boundary_census_rechecks_repaired_half_without_admitting_other_blockers(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);pa=P.PA;game=str(BASE)+'data/game/1'
            first=game+'/plate-appearance/0';second=game+'/plate-appearance/1'
            halves={first:game+'/inning/1/top',second:game+'/inning/1/bottom'}
            old_issue=dict(code='INCOMPLETE_PERSONAL_HISTORIES',detail=dict(inning=1,half='top',
                status='withheld',issues=[dict(code='UNRESOLVED_REVIEW_EFFECT',atBatIndex=0)]))
            remaining=dict(code='UNSUPPORTED_PA_START_BOUNDARY',detail=dict(atBatIndex=1,
                code='C3_ADMINISTRATIVE_BASE_BOUNDARY'))
            current=dict(gamePk='1',game=game,sourceSha256='repaired-source',issues=[remaining],
                venue=str(BASE)+'data/venue/1',histories=[],awards=[],
                boundaries=[dict(pa=p,outs=0,occupants=[]) for p in halves])
            original=dict(copy.deepcopy(current),sourceSha256='original-source',issues=[old_issue,remaining])
            old_path=state/'pipeline/evidence/mlb-game/1/original/runner-boundary-admission.json'
            E.atomic(old_path.with_suffix('.source.json'),original)
            E.atomic(old_path,dict(gamePk='1',sourceSha256='original-source',authoritativeRdfSha256='rdf',
                implementationSha256=pa.B.fingerprint(),sourceCensusSha256=E.sha(old_path.with_suffix('.source.json'))))
            marker=state/'marker.json';E.atomic(marker,dict(runnerBoundaryAdmission=str(old_path),
                runnerBoundaryAdmissionSha256=E.sha(old_path)))
            promotion=dict(gamePk='1',rawSha256='original-source',authoritativeGraph='graph',
                authoritativeRdfSha256='rdf',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
            path=E.EXISTING_GRAPH.path_for(E,state,promotion,'runner-boundary',pa.B)
            E.atomic(path.with_suffix('.source.json'),current)
            proof=dict(artifactType='baseballo-runner-boundary-admission',contractVersion=1,
                gamePk='1',graph='graph',authoritativeRdfSha256='rdf',promotionSourceSha256='original-source',
                implementationSha256=E.EXISTING_GRAPH.fingerprint(E,pa.B),sourceProducerSha256=pa.B.fingerprint(),
                sourceSha256=current['sourceSha256'],sourceCensusSha256=E.sha(path.with_suffix('.source.json')),
                status='withheld',sourceReconciled=False,graphConforms=False)
            def save(value):
                E.atomic(path,value);E.atomic(path.with_suffix('.receipt.json'),dict(
                    promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
            save(proof)
            selected,witness=pa.retained_source(E,state,promotion)
            self.assertEqual(selected,current)
            self.assertEqual(witness,dict(kind='checked-boundary-census',path=str(path.with_suffix('.source.json')),
                sha256=proof['sourceCensusSha256'],boundaryProofSha256=E.sha(path)))
            text,members=pa.shape_text(selected,halves)
            self.assertEqual(members[0]['status'],'pending')
            self.assertEqual(members[1]['issues'],[remaining])
            graph=Graph().parse(data=f'''
                @prefix base: <{BASE}> . @prefix obo: <{OBO}> . @prefix cco: <{CCO}> .
                <{first}> a base:PlateAppearance ; obo:BFO_0000132 <{halves[first]}> ; obo:BFO_0000199 <urn:interval> .
                <{halves[first]}> a base:HalfInning ; obo:BFO_0000132 <urn:inning> .
                <urn:inning> obo:BFO_0000132 <{game}> .
                <urn:interval> a obo:BFO_0000038 ; obo:BFO_0000222 <urn:start> .
                <urn:count> a base:PlateAppearanceStartOutCountICE ; cco:ont00001808 <{first}> ; cco:ont00001773 0 .
            ''',format='turtle')
            shapes=Graph().parse(data=text,format='turtle')
            self.assertTrue(validate(graph,shacl_graph=shapes,advanced=True)[0])
            graph.remove((URIRef('urn:count'),None,None))
            self.assertFalse(validate(graph,shacl_graph=shapes,advanced=True)[0])
            stale=dict(plateAppearances=[dict(status='withheld')],retainedSourceEvidence=dict(sha256='old-census'))
            self.assertTrue(pa.needs_source_refresh(E,state,promotion,stale))
            self.assertFalse(pa.needs_source_refresh(E,state,promotion,dict(stale,retainedSourceEvidence=witness)))
            self.assertFalse(pa.needs_source_refresh(E,state,promotion,dict(stale,plateAppearances=[dict(status='admitted')])))
            for field,value in (('authoritativeRdfSha256','other-rdf'),('sourceSha256','other-source')):
                with self.subTest(mismatch=field):
                    save(dict(proof,**{field:value}))
                    with self.assertRaises(ValueError):pa.retained_source(E,state,promotion)
            save(proof)
            path.with_suffix('.receipt.json').unlink()
            selected,witness=pa.retained_source(E,state,promotion)
            self.assertEqual(selected,original)
            self.assertEqual(witness['kind'],'promoted-boundary-census')
            self.assertEqual(pa.source_issues(selected,first,halves[first]),[old_issue])

    def test_q4l_projected_independent_census_preserves_both_source_identities(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);path=state/'pipeline/evidence/mlb-game/1/repair/b1.json'
            source,_=retained_identity_fixture();source['sourceSha256']='independent-source'
            decision='archive/design-records/mlb-game-legacy-batter-act-identity-reuse/review.json'
            projection=dict(decision=decision,identityRequest=dict(sha256='verified-request'))
            source['targetedSourceProjection']=projection
            source['implementationSha256']=P.B.fingerprint()
            proof=dict(gamePk='1',sourceSha256='independent-source',authoritativeRdfSha256='rdf',
                implementationSha256='original-independent-producer',sourceProducerSha256=P.B.fingerprint(),
                targetedSourceProjection=projection,sourceRevalidation=dict(decision=decision,
                    mode='current-batting-source-census',promotionSourceSha256='promotion-source',
                    sourceSha256='independent-source',sourceProducerSha256=P.B.fingerprint(),
                    originalProofSha256='original-proof',originalProofPath='original-b1.json',
                    originalReceiptSha256='original-receipt'))
            marker=state/'marker.json'
            def publish():
                E.atomic(path.with_suffix('.source.json'),source)
                proof['sourceCensusSha256']=E.sha(path.with_suffix('.source.json'));E.atomic(path,proof)
                E.atomic(marker,dict(battingAdmission=str(path),battingAdmissionSha256=E.sha(path)))
                return dict(gamePk='1',rawSha256='promotion-source',authoritativeRdfSha256='rdf',
                    promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
            with patch.object(E,'retained_raw_witness',return_value=None):
                selected,witness=P.retained_source(E,state,publish())
                self.assertEqual(selected,source)
                self.assertEqual(selected['sourceSha256'],'independent-source')
                self.assertEqual(witness['sourceRevalidation']['promotionSourceSha256'],'promotion-source')
                proof['sourceRevalidation']['promotionSourceSha256']='wrong-promotion-source'
                self.assertIsNone(P.retained_source(E,state,publish()))
                proof['sourceRevalidation']['promotionSourceSha256']='promotion-source'
                source['implementationSha256']='unrecognized-census-producer'
                with self.assertRaisesRegex(ValueError,'source binding changed'):
                    P.retained_source(E,state,publish())

    def test_compatible_original_proof_survives_only_unused_roster_omission_or_bad_child(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);marker=state/'marker.json';E.atomic(marker,{'gamePk':'1'})
            promotion=dict(gamePk='1',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker),
                authoritativeGraph='graph',authoritativeRdfSha256='rdf',rawSha256='original-source')
            original,_=fixture();original.update(gamePk='1',sourceSha256='original-source',teamTotals={'home':1})
            later=copy.deepcopy(original);later['roster'].pop();later['sourceSha256']='later-source'
            def save(version,source,complete,child=None):
                path=E.refresh_path(state,promotion,'players',version)
                proof=dict(artifactType='baseballo-player-participation-admission',contractVersion=1,
                    gamePk='1',graph='graph',authoritativeRdfSha256='rdf',implementationSha256=version,
                    validationSourceSha256=source['sourceSha256'],rosterComplete=complete,paBoundaries=child,
                    retainedSourceEvidence=dict(kind='retained-b1-census' if complete else 'retained-source-response'))
                for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                    E.atomic(path.with_suffix(suffix),source if suffix=='.source.json' else dict(artifact=key))
                    proof[key]=E.sha(path.with_suffix(suffix))
                E.atomic(path,proof);E.atomic(path.with_suffix('.receipt.json'),dict(
                    promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
            save('prior',original,True);save('current',later,False)
            with patch.object(P,'fingerprint',return_value='current'),patch.object(E,'prior_versions',return_value=['prior']):
                self.assertEqual(P.load(E,state,promotion)['implementationSha256'],'prior')
                # Changed credit/count evidence cannot be hidden by an older success.
                changed=copy.deepcopy(later);changed['roster'][0]['officialPA']=2
                save('current',changed,False)
                self.assertEqual(P.load(E,state,promotion)['implementationSha256'],'current')
                save('current',later,False,dict(implementationSha256='unsupported-child'))
                self.assertEqual(P.load(E,state,promotion)['implementationSha256'],'prior')

    def test_changed_child_is_refused_and_exact_game_refresh_can_resume(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);marker=state/'marker.json';E.atomic(marker,{'gamePk':'1'})
            promotion=dict(gamePk='1',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker),
                authoritativeGraph='graph',authoritativeRdfSha256='rdf',rawSha256='source')
            child=E.refresh_path(state,promotion,'pa',P.PA.fingerprint())
            E.atomic(child,dict(serialization='new'))
            parent=P.proof_path(E,state,promotion)
            proof=dict(artifactType='baseballo-player-participation-admission',contractVersion=1,
                gamePk='1',graph='graph',authoritativeRdfSha256='rdf',implementationSha256=P.fingerprint(),
                paBoundaries=dict(implementationSha256=P.PA.fingerprint(),path=str(child),proofSha256='prior-bytes'))
            for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                E.atomic(parent.with_suffix(suffix),dict(artifact=key));proof[key]=E.sha(parent.with_suffix(suffix))
            E.atomic(parent,proof);E.atomic(parent.with_suffix('.receipt.json'),dict(
                promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(parent)))
            original=parent.read_bytes()
            with self.assertRaises(P.PA.LinkedProofChanged):P.PA.verify(E,state,promotion,proof['paBoundaries'])
            self.assertIsNone(P.load(E,state,promotion))
            source,_=fixture();source.update(gamePk='1',sourceSha256='source')
            retained=(source,dict(kind='retained-b1-census',path='source',sha256='source'))
            loader=E.module
            def module(path,name):
                return SimpleNamespace(available_memory=lambda:2*1024**3) if Path(path).name=='process_state.py' else loader(path,name)
            with patch.object(E,'module',side_effect=module),patch.object(E,'diagnostic',return_value={'evidenceState':'current'}), \
                 patch.object(E,'load',side_effect=lambda a,s,p,f:dict(status='withheld' if f=='batting' else 'admitted')), \
                 patch.object(E.RETAINED_BATTING,'load',return_value={}), \
                 patch.object(E.PLAYER_PARTICIPATION,'retained_source',return_value=retained), \
                 patch.object(E.PLAYER_PARTICIPATION,'prove',return_value=dict(rosterComplete=True,players=[])) as prove:
                result=E.refresh_game(state,promotion,None,None)
            self.assertEqual(result['refreshed'],['player-participation'])
            self.assertEqual(prove.call_args.args[2],promotion)
            self.assertEqual(parent.read_bytes(),original)

    def check(self,source,graph):
        _,report,_=validate(graph,shacl_graph=Graph().parse(data=P.shape_text(source),format='turtle'),advanced=True)
        self.assertIsInstance(report,Graph)
        return P.outcome(source,report)

    def test_complete_roster_and_official_zero_pass(self):
        source,graph=fixture();result=self.check(source,graph)
        self.assertTrue(result['rosterComplete'])
        self.assertTrue(result['plateAppearanceInventoryComplete'])
        self.assertEqual([p['status'] for p in result['players']],['admitted','admitted'])

    def test_missing_result_excludes_affected_player_without_certifying_bad_record(self):
        source,graph=fixture();pa=source['members'][0]['pa']
        graph.remove((URIRef(pa+'/result'),RDF.type,BASE.WalkProcess))
        result=self.check(source,graph)
        self.assertTrue(result['rosterComplete'])
        self.assertEqual([p['status'] for p in result['players']],['withheld','admitted'])
        self.assertEqual(result['players'][0]['issues'],[dict(code='PLAYER_GRAPH_CONFORMANCE')])

    def test_k1_retained_expectation_preserves_roster_and_requires_actual_compound_graph(self):
        source,graph=fixture();row=source['members'][0];pa=row['pa']
        row.update(eventType='strikeout_double_play',resultType=str(BASE.StrikeoutProcess))
        projected=P.compound_expectations(source)
        self.assertEqual(source['members'][0]['resultType'],str(BASE.StrikeoutProcess))
        self.assertEqual(projected['roster'],source['roster'])
        self.assertEqual(projected['members'][0]['resultType'],str(BASE.DoublePlayProcess))
        self.assertEqual(projected['expectationProjection']['plateAppearances'],[pa])
        self.assertEqual(self.check(projected,graph)['players'][0]['status'],'withheld')
        graph.remove((URIRef(pa+'/result'),RDF.type,BASE.WalkProcess))
        graph.add((URIRef(pa+'/result'),RDF.type,BASE.DoublePlayProcess))
        result=self.check(projected,graph)
        self.assertTrue(result['rosterComplete'])
        self.assertTrue(all(p['status']=='admitted' for p in result['players']))

    def test_triple_play_expectation_requires_mapped_result_and_preserves_other_failures(self):
        source,graph=fixture();row=source['members'][0];pa=row['pa'];player=row['player']
        row.update(atBatIndex=0,eventType='triple_play',resultType=None)
        source.update(implementationSha256='original-producer',status='withheld',issues=[
            dict(code='UNRESOLVED_COMPLETED_RESULT',eventType='triple_play',atBatIndex=0),
            dict(code='PLAYER_PA_MISMATCH',player=player,reported=1,observed=0)])
        projected=P.compound_expectations(source)
        self.assertIsNone(source['members'][0]['resultType'])
        self.assertEqual(len(source['issues']),2)
        self.assertEqual(projected['roster'],source['roster'])
        self.assertEqual(projected['implementationSha256'],'original-producer')
        self.assertEqual(projected['retainedResultProjection']['priorIssues'],source['issues'])
        self.assertEqual(projected['members'][0]['resultType'],str(BASE.BattedBallOutProcess))
        self.assertEqual(projected['issues'],[])
        # An expectation is not evidence: a different (or missing) graph result fails.
        self.assertEqual(self.check(projected,graph)['players'][0]['status'],'withheld')
        graph.remove((URIRef(pa+'/result'),RDF.type,BASE.WalkProcess))
        graph.add((URIRef(pa+'/result'),RDF.type,BASE.BattedBallOutProcess))
        self.assertEqual(self.check(projected,graph)['players'][0]['status'],'admitted')
        graph.remove((URIRef(pa+'/decision/result'),CCO.ont00001808,URIRef(pa+'/result')))
        self.assertEqual(self.check(projected,graph)['players'][0]['status'],'withheld')
        unrelated=dict(code='OFFENSIVE_REPLACEMENT_WITHIN_TURN',atBatIndex=0)
        source['issues'].append(unrelated);source['roster'][0]['officialPA']=2
        projected=P.compound_expectations(source)
        self.assertEqual(projected['status'],'withheld')
        self.assertIn(unrelated,projected['issues'])
        self.assertIn(dict(code='PLAYER_PA_MISMATCH',player=player,reported=2,observed=1),projected['issues'])

    def test_triple_play_refresh_preserves_prior_proofs_and_other_negative_outcomes(self):
        prior=P.PREVIOUS_TRIPLE_PLAY_IMPLEMENTATION
        self.assertIn(prior,E.prior_versions('players',P.fingerprint()))
        self.assertIn(P.PREVIOUS_RUN_SCOPE_IMPLEMENTATION,E.prior_versions('players',P.fingerprint()))
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);marker=state/'marker.json';E.atomic(marker,{'gamePk':'1'})
            promotion=dict(gamePk='1',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker),
                authoritativeGraph='graph',authoritativeRdfSha256='rdf')
            path=E.refresh_path(state,promotion,'players',prior)
            proof=dict(artifactType='baseballo-player-participation-admission',contractVersion=1,
                gamePk='1',graph='graph',authoritativeRdfSha256='rdf',implementationSha256=prior,
                eligiblePlayers=[],rosterComplete=True,
                players=[dict(status='withheld',issues=[dict(code='PLAYER_GRAPH_CONFORMANCE')])])
            for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                E.atomic(path.with_suffix(suffix),dict(artifact=key));proof[key]=E.sha(path.with_suffix(suffix))
            E.atomic(path,proof);E.atomic(path.with_suffix('.receipt.json'),dict(
                promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
            retained=P.load(E,state,promotion)
            self.assertEqual(retained['implementationSha256'],prior)
            self.assertEqual(retained['players'],proof['players'])
            self.assertFalse(P.needs_compound_refresh(retained))
            retained['players'][0]['issues'].append(dict(code='UNRESOLVED_COMPLETED_RESULT',eventType='triple_play'))
            self.assertTrue(P.needs_compound_refresh(retained))
            retained['implementationSha256']=P.fingerprint()
            self.assertFalse(P.needs_compound_refresh(retained))

    def test_unexpected_turn_or_missing_roster_cannot_be_dropped(self):
        source,graph=fixture();extra=URIRef(source['game']+'/plate-appearance/extra')
        graph.add((extra,RDF.type,BASE.PlateAppearance))
        graph.add((extra,OBO.BFO_0000132,URIRef(source['game']+'/half')))
        result=self.check(source,graph)
        self.assertFalse(result['plateAppearanceInventoryComplete'])
        self.assertTrue(all(p['status']=='withheld' for p in result['players']))
        source,graph=fixture();player=source['roster'][1]['player']
        graph.remove((URIRef(source['game']),OBO.BFO_0000055,URIRef(player+'/team/1/role/player')))
        self.assertFalse(self.check(source,graph)['rosterComplete'])

    def test_source_issue_scope_preserves_uncertainty(self):
        source,graph=fixture();source['members'][0]['atBatIndex']=0
        source['issues']=[dict(code='OFFENSIVE_REPLACEMENT_WITHIN_TURN',atBatIndex=0)]
        result=self.check(source,graph)
        self.assertEqual([p['status'] for p in result['players']],['withheld','admitted'])
        source['issues']=[dict(code='SOURCE_RECONCILIATION')]
        self.assertTrue(all(p['status']=='withheld' for p in self.check(source,graph)['players']))

    def test_receipt_is_bound_to_graph_and_all_validation_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);marker=state/'marker.json';E.atomic(marker,{'gamePk':'1'})
            promotion=dict(gamePk='1',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker),
                authoritativeGraph='graph',authoritativeRdfSha256='rdf')
            path=P.proof_path(E,state,promotion)
            proof=dict(artifactType='baseballo-player-participation-admission',contractVersion=1,
                gamePk='1',graph='graph',authoritativeRdfSha256='rdf',implementationSha256=P.fingerprint())
            for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                E.atomic(path.with_suffix(suffix),dict(artifact=key));proof[key]=E.sha(path.with_suffix(suffix))
            E.atomic(path,proof);E.atomic(path.with_suffix('.receipt.json'),dict(
                promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
            self.assertEqual(P.load(E,state,promotion)['authoritativeRdfSha256'],'rdf')
            with self.assertRaisesRegex(ValueError,'another graph'):P.load(E,state,dict(promotion,authoritativeRdfSha256='changed'))
            E.atomic(path.with_suffix('.source.json'),dict(changed=True))
            with self.assertRaisesRegex(ValueError,'artifact changed'):P.load(E,state,promotion)


if __name__=='__main__':unittest.main()
