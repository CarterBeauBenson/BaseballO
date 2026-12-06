import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import ast
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('retained_batting_test',ROOT/'sources/mlb-game/pipeline/admission-evidence.py')
E=importlib.util.module_from_spec(spec);spec.loader.exec_module(E)
R=E.RETAINED_BATTING


class RetainedBattingEvidence(unittest.TestCase):
    def fixture(self,state):
        source=R.B.census((ROOT/'data/raw/game-566279.json').read_bytes(),'566279')
        self.assertEqual(source['issues'],[])
        original=copy.deepcopy(source)
        source.update(status='withheld',issues=[dict(code='OFFENSIVE_REPLACEMENT_WITHIN_TURN',atBatIndex=0,eventIndex=1)])
        path=state/'pipeline/evidence/mlb-game/566279/original/batting-admission.json'
        E.atomic(path.with_suffix('.source.json'),source)
        proof=dict(artifactType='baseballo-batting-admission',contractVersion=1,status='withheld',
            gamePk='566279',sourceSha256=source['sourceSha256'],authoritativeRdfSha256='rdf',graph='graph',
            sourceReconciled=False,graphConforms=False,implementationSha256=R.B.fingerprint(),
            issues=source['issues'],sourceCensusSha256=E.sha(path.with_suffix('.source.json')))
        E.atomic(path,proof)
        manifest=dict(inputSha256=source['sourceSha256'],outputSha256='rdf',metricMappingMembershipVerified=True,
            contextBuilderSha256=E.read(E.COMPATIBILITY_PATH)['previousContextSha256'],
            batterParticipationEvidence=[dict(atBatIndex=str(p['atBatIndex']),playerId=p['player'].rsplit('/',1)[-1],
                actIri=p['pa']+'/batter-act',pitchIds=[]) for p in source['members']])
        manifest_path=state/'rml.json';E.atomic(manifest_path,manifest)
        marker=state/'promotion.json'
        E.atomic(marker,dict(battingAdmission=str(path),battingAdmissionSha256=E.sha(path),
            rmlManifest=str(manifest_path),rmlManifestSha256=E.sha(manifest_path)))
        promotion=dict(gamePk='566279',rawSha256=source['sourceSha256'],authoritativeRdfSha256='rdf',
            authoritativeGraph='graph',promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
        return promotion,original,path,manifest_path

    def update_manifest(self,promotion,path,change):
        manifest=E.read(path);change(manifest);E.atomic(path,manifest)
        marker_path=Path(promotion['promotionManifest']);marker=E.read(marker_path)
        marker['rmlManifestSha256']=E.sha(path);E.atomic(marker_path,marker)
        promotion['promotionManifestSha256']=E.sha(marker_path)

    def test_exact_retained_single_batter_evidence_keeps_existing_shapes_and_original_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);promotion,original,path,manifest=self.fixture(state)
            retained=path.read_bytes(),path.with_suffix('.source.json').read_bytes()
            source=R.source_census(E,state,promotion)
            self.assertEqual(source['issues'],[])
            self.assertEqual(R.B.shape_text(source),R.B.shape_text(original))
            self.assertEqual(source['roster'],original['roster'])
            self.assertEqual(source['members'],original['members'])
            self.assertEqual(retained,(path.read_bytes(),path.with_suffix('.source.json').read_bytes()))
            self.assertNotEqual(source['implementationSha256'],R.B.fingerprint())

    def test_multiple_batters_missing_members_unknown_context_and_identity_mismatch_stay_withheld(self):
        for fault in ('multiple','missing','duplicate','player','act','context','source','serialization'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as temp:
                state=Path(temp);promotion,original,path,manifest=self.fixture(state)
                def change(value):
                    rows=value['batterParticipationEvidence']
                    if fault=='multiple':rows.append({**rows[0],'playerId':'999','actIri':rows[0]['actIri']+'/999'})
                    elif fault=='missing':rows.pop()
                    elif fault=='duplicate':rows[-1]=dict(rows[0])
                    elif fault=='player':rows[0]['playerId']='999'
                    elif fault=='act':rows[0]['actIri']+='/unexpected'
                    elif fault=='context':value['contextBuilderSha256']='unknown'
                    elif fault=='source':value['inputSha256']='another-source'
                    else:value['metricMappingMembershipVerified']=False
                self.update_manifest(promotion,manifest,change)
                self.assertIsNone(R.source_census(E,state,promotion))

    def test_q7_context_reaches_the_same_existing_batting_shapes(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);promotion,original,path,manifest=self.fixture(state)
            self.update_manifest(promotion,manifest,lambda r:r.update(contextBuilderSha256=
                E.read(E.COMPATIBILITY_PATH)['zeroEpisodeIsolation']['currentContextSha256']))
            source=R.source_census(E,state,promotion)
            self.assertIsNotNone(source)
            self.assertEqual(R.B.shape_text(source),R.B.shape_text(original))
            self.assertEqual(E.read(path)['status'],'withheld')

    def test_post_t1_census_reaches_current_shapes_but_changed_compound_types_do_not(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);promotion,original,path,manifest=self.fixture(state)
            proof=E.read(path)
            proof['implementationSha256']=E.read(E.COMPATIBILITY_PATH)['priorClockIsolation']['families']['batting']['currentImplementationSha256']
            def save():
                E.atomic(path,proof)
                marker_path=Path(promotion['promotionManifest']);marker=E.read(marker_path)
                marker['battingAdmissionSha256']=E.sha(path);E.atomic(marker_path,marker)
                promotion['promotionManifestSha256']=E.sha(marker_path)
            save()
            source=R.source_census(E,state,promotion)
            self.assertIsNotNone(source)
            self.assertEqual(R.B.shape_text(source),R.B.shape_text(original))
            census_path=path.with_suffix('.source.json');census=E.read(census_path)
            census['members'][0].update(eventType='strikeout_double_play',resultType=R.B.BASE+'StrikeoutProcess')
            E.atomic(census_path,census);proof['sourceCensusSha256']=E.sha(census_path);save()
            self.assertIsNone(R.source_census(E,state,promotion))

    def test_pre_t1_participation_inventory_reaches_unchanged_b1_check(self):
        decision=E.read(E.COMPATIBILITY_PATH)['priorClockIsolation']['changeCommit']
        relative='Baseball/scripts/pipeline/prepare-rml-context.py'
        before=subprocess.check_output(['git','-C',str(ROOT.parent),'show',decision+'^:'+relative])
        after=subprocess.check_output(['git','-C',str(ROOT.parent),'show',decision+':'+relative])
        self.assertEqual(R.hashlib.sha256(before).hexdigest(),R.PRE_T1_CONTEXT)
        function=lambda raw:next(n for n in ast.parse(raw).body if getattr(n,'name',None)=='batter_participation_context')
        old,new=function(before),function(after)
        # T1 only changes reading the two clock pairs. Both earlier checks
        # already reject missing/reversed times; output identities are identical.
        pairs={
            "map(instant, clock_pair(change))":"instant(change.get('startTime')), instant(change.get('endTime'))",
            "map(instant, clock_pair(event))":"instant(event.get('startTime')), instant(event.get('endTime'))"}
        class PreviousClocks(ast.NodeTransformer):
            def visit_Call(self,node):
                self.generic_visit(node)
                for current,previous in pairs.items():
                    if ast.dump(node)==ast.dump(ast.parse(current,mode='eval').body):
                        return ast.parse(previous,mode='eval').body
                return node
        self.assertEqual(ast.dump(old),ast.dump(PreviousClocks().visit(new)))
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);promotion,original,path,manifest=self.fixture(state)
            self.update_manifest(promotion,manifest,lambda r:r.update(contextBuilderSha256=R.PRE_T1_CONTEXT))
            source=R.source_census(E,state,promotion)
            self.assertEqual(R.B.shape_text(source),R.B.shape_text(original))
            self.assertEqual(E.read(path)['status'],'withheld')

    def test_existing_repairs_keep_their_original_fingerprint_and_status(self):
        for status in ('admitted','withheld'):
            proof=dict(status=status,implementationSha256=R.PREVIOUS_IMPLEMENTATION)
            with patch.object(E,'refreshed',side_effect=[None,proof]) as read:
                self.assertIs(R.load(E,'state',{}),proof)
            self.assertEqual(read.call_args_list[-1].args[-1],R.PREVIOUS_IMPLEMENTATION)

    def checked_repair(self,state,promotion):
        source=R.source_census(E,state,promotion)
        version='7'*64
        source['implementationSha256']=version
        path=E.refresh_path(state,promotion,'batting',version)
        E.atomic(path.with_suffix('.source.json'),source)
        path.with_suffix('.shapes.ttl').write_bytes(R.B.shape_text(source).encode('utf-8'))
        path.with_suffix('.report.ttl').write_text(
            '@prefix sh: <http://www.w3.org/ns/shacl#> . [] a sh:ValidationReport ; sh:conforms true .',encoding='utf-8')
        proof=dict(artifactType='baseballo-batting-admission',contractVersion=1,
            gamePk=promotion['gamePk'],graph=promotion['authoritativeGraph'],sourceSha256=promotion['rawSha256'],
            authoritativeRdfSha256=promotion['authoritativeRdfSha256'],implementationSha256=version,
            status='admitted',sourceReconciled=True,graphConforms=True,engine='jena',issues=[],
            sourceCensusSha256=E.sha(path.with_suffix('.source.json')),
            shapeSha256=E.sha(path.with_suffix('.shapes.ttl')),reportSha256=E.sha(path.with_suffix('.report.ttl')))
        E.atomic(path,proof)
        E.atomic(path.with_suffix('.receipt.json'),dict(
            promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path),rdfChanged=False))
        return path,proof

    def test_same_census_and_current_shapes_reuse_admitted_producer_without_rewriting_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);promotion,_,_,_=self.fixture(state)
            path,original=self.checked_repair(state,promotion)
            before={p:p.read_bytes() for p in path.parent.iterdir()}
            proof=R.load(E,state,promotion)
            self.assertEqual(proof['implementationSha256'],original['implementationSha256'])
            self.assertEqual(proof['status'],'admitted')
            self.assertEqual(proof['retainedBattingReuse']['originalProofSha256'],E.sha(path))
            self.assertEqual(proof['retainedBattingReuse']['implementationSha256'],R.fingerprint())
            self.assertEqual(before,{p:p.read_bytes() for p in path.parent.iterdir()})

    def test_changed_census_or_shapes_and_negative_results_are_not_reused(self):
        for fault in ('census','shapes','negative','engine'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as temp:
                state=Path(temp);promotion,_,_,_=self.fixture(state)
                path,proof=self.checked_repair(state,promotion)
                if fault=='census':
                    source=E.read(path.with_suffix('.source.json'));source['members'][0]['player']+='-different'
                    E.atomic(path.with_suffix('.source.json'),source)
                    proof['sourceCensusSha256']=E.sha(path.with_suffix('.source.json'))
                elif fault=='shapes':
                    shape=path.with_suffix('.shapes.ttl');shape.write_bytes(shape.read_bytes()+b'\n# Changed constraint bytes\n')
                    proof['shapeSha256']=E.sha(shape)
                elif fault=='negative':proof.update(status='withheld',graphConforms=False)
                else:proof['engine']='unknown'
                E.atomic(path,proof)
                E.atomic(path.with_suffix('.receipt.json'),dict(
                    promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
                self.assertIsNone(R.load(E,state,promotion))

    def test_reuse_preserves_input_binding_and_artifact_tamper_failures(self):
        for fault in ('rdf','artifact'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as temp:
                state=Path(temp);promotion,_,_,_=self.fixture(state)
                path,proof=self.checked_repair(state,promotion)
                if fault=='rdf':
                    proof['authoritativeRdfSha256']='another-graph'
                    E.atomic(path,proof)
                    E.atomic(path.with_suffix('.receipt.json'),dict(
                        promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
                else:path.with_suffix('.report.ttl').write_text('changed',encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'different inputs|artifact changed'):
                    R.load(E,state,promotion)

    def test_unrelated_source_errors_and_changed_retained_artifacts_never_receive_new_admission(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);promotion,original,path,manifest=self.fixture(state)
            census_path=path.with_suffix('.source.json');census=E.read(census_path)
            census['issues'].append(dict(code='PLAYER_PA_MISMATCH'));E.atomic(census_path,census)
            with self.assertRaisesRegex(ValueError,'census changed'):R.source_census(E,state,promotion)
            proof=E.read(path);proof.update(issues=census['issues'],sourceCensusSha256=E.sha(census_path));E.atomic(path,proof)
            marker_path=Path(promotion['promotionManifest']);marker=E.read(marker_path)
            marker['battingAdmissionSha256']=E.sha(path);E.atomic(marker_path,marker)
            promotion['promotionManifestSha256']=E.sha(marker_path)
            self.assertIsNone(R.source_census(E,state,promotion))


if __name__=='__main__':unittest.main()
