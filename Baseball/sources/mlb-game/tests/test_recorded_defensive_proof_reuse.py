"""D4 preserves checked D1 receipts, including their original withheld status."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_existing_graph_admissions import E, X


class RecordedDefensiveProofReuse(unittest.TestCase):
    def test_d4_reuses_only_the_identical_verified_recorded_inventory(self):
        adapter=E.module(E.HERE/'defensive-admission.py','d4_original_inventory')
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);game=adapter.B.BASE+'data/game/1'
            path=state/'pipeline/evidence/mlb-game/1/original/defensive-admission.json'
            marker=state/'promotion.json'
            source=dict(gamePk='1',game=game,sourceSha256='source',status='reconciled',issues=[],populationComplete=False,
                acts=[dict(actIri=game+'/catch',classIri=adapter.B.BASE+'CatchAttemptAct',catch=True,
                    agentIri=adapter.B.BASE+'data/player/1',roleIri=adapter.B.BASE+'data/player/1/role/fielder',
                    playIri=game+'/play',recordIri=game+'/record')],
                plays=[dict(resolution=game+'/play',atBatIndex='0')])
            proof=dict(artifactType='baseballo-defensive-admission',contractVersion=1,gamePk='1',
                graph='https://w3id.org/baseball/graph/game/1',sourceSha256='source',authoritativeRdfSha256='rdf',
                implementationSha256='original-selection',status='withheld',sourceReconciled=True,graphConforms=True,
                populationComplete=False,engine='jena',selectedActCount=1,contactPlayCount=1,
                issues=[dict(code='INCOMPLETE_DEFENSIVE_POPULATION')])
            def persist(**marker_fields):
                E.atomic(path.with_suffix('.source.json'),source)
                path.with_suffix('.shapes.ttl').write_bytes(adapter.shape_text(source).encode('utf-8'))
                path.with_suffix('.report.ttl').write_text('original Jena report',encoding='utf-8')
                for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                    proof[key]=E.sha(path.with_suffix(suffix))
                E.atomic(path,proof);E.atomic(marker,dict(gamePk='1',rawSha256='source',
                    defensiveAdmission=str(path),defensiveAdmissionSha256=E.sha(path),**marker_fields))
                return dict(gamePk='1',rawSha256='source',authoritativeRdfSha256='rdf',authoritativeGraph=proof['graph'],
                    promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
            promotion=persist();before=path.read_bytes()
            reused=E.recorded_defensive_proof(adapter,state,promotion)
            self.assertEqual({k:reused[k] for k in proof},proof)
            self.assertEqual(reused['recordedInventoryReuse']['originalProofSha256'],E.sha(path))
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(E.load(adapter,state,promotion,'defensive')['issues'],[dict(code='DEFENSIVE_PROOF_MISSING_OR_STALE')])
            for key in ('rawSha256','authoritativeRdfSha256','authoritativeGraph'):
                self.assertIsNone(E.recorded_defensive_proof(adapter,state,dict(promotion,**{key:'changed'})))
            with patch.object(adapter,'shape_text',return_value='changed constraints'):
                self.assertIsNone(E.recorded_defensive_proof(adapter,state,promotion))
            source['issues']=[dict(code='INCOMPLETE_SOURCE_PLAY')];promotion=persist()
            self.assertIsNone(E.recorded_defensive_proof(adapter,state,promotion))
            source['issues']=[];proof['issues'].append(dict(code='SOURCE_GRAPH_CONFORMANCE'));promotion=persist()
            self.assertIsNone(E.recorded_defensive_proof(adapter,state,promotion))
            proof['issues']=[dict(code='INCOMPLETE_DEFENSIVE_POPULATION')];promotion=persist()
            path.with_suffix('.report.ttl').write_text('changed report',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'artifact changed'):
                E.recorded_defensive_proof(adapter,state,promotion)

            # A review addition rechecks D1 against its resulting RDF and
            # carries the defensive owner's receipt for a different response.
            decision='archive/design-records/mlb-game-defensive-acts/review.json'
            binding=dict(decision=decision,mode='current-defensive-source-census',
                         promotionSourceSha256='source',originalProofSha256='prior-proof')
            proof.update(sourceSha256='defense-source',sourceRevalidation=binding,
                         graphRevalidation=dict(mode='unchanged-source-census'))
            source['sourceSha256']='defense-source'
            promotion=persist()
            reused=E.recorded_defensive_proof(adapter,state,promotion)
            self.assertEqual({k:reused[k] for k in proof},proof)
            self.assertEqual(reused['status'],'withheld')
            for key in ('decision','mode','promotionSourceSha256'):
                with self.subTest(key=key):
                    proof['sourceRevalidation']=dict(binding,**{key:'unrelated'})
                    self.assertIsNone(E.recorded_defensive_proof(adapter,state,persist()))
            proof['sourceRevalidation']=binding
            source['sourceSha256']='different-census'
            self.assertIsNone(E.recorded_defensive_proof(adapter,state,persist()))

            source['sourceSha256']='defense-source'
            del proof['sourceRevalidation']
            proof['graphRevalidation']=dict(binding,originalProofSha256=None)
            self.assertIsNone(E.recorded_defensive_proof(adapter,state,persist()))
            first=dict(decision=decision,sourceWitness=dict(gamePk='1',sha256='defense-source'))
            self.assertIsNotNone(E.recorded_defensive_proof(adapter,state,persist(targetedAddition=first)))

    def test_exact_current_selection_reuses_retained_conformance_without_claiming_actual_completeness(self):
        adapter=E.module(E.HERE/'defensive-admission.py','d4_retained_d1')
        producer='c805b1b5e84061b3f04278fbb1ffe8770b4f1065d6ae9b871153c109dbf079aa'
        # The December 6 history decision carries this same producer through
        # the pinned context bridge. Exercise the lookup the receipt owner uses.
        reuse=E.code_equivalence('defensive',producer,adapter.fingerprint())
        self.assertEqual(reuse['previousImplementationSha256'],producer)
        self.assertEqual(reuse['currentImplementationSha256'],adapter.fingerprint())
        self.assertEqual(reuse['kind'],'unchanged-defensive-dependencies')
        # This earlier selector is not equivalent merely because its selected
        # acts conformed: it can have omitted subsequently selected records.
        self.assertIsNone(E.code_equivalence('defensive',
            '625acf1b7061c91bdb45baae4d61d6bd7437c86e94ff8caf3248ff91bc26aa61',adapter.fingerprint()))
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);marker=state/'promotion.json';E.atomic(marker,dict(gamePk='823244'))
            promotion=dict(gamePk='823244',authoritativeGraph='https://w3id.org/baseball/graph/game/823244',
                rawSha256='original-source',authoritativeRdfSha256='same-rdf',
                promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
            version='retained-owner';path=E.refresh_path(state,promotion,'d1',version)
            proof=dict(artifactType='baseballo-defensive-admission',contractVersion=1,gamePk='823244',
                graph=promotion['authoritativeGraph'],authoritativeRdfSha256='same-rdf',
                promotionSourceSha256='original-source',sourceSha256='retained-source',
                implementationSha256=version,sourceProducerSha256=producer,status='withheld',
                sourceReconciled=True,graphConforms=True,populationComplete=False,
                selectedActCount=53,contactPlayCount=85,issues=[dict(code='INCOMPLETE_DEFENSIVE_POPULATION')])
            E.atomic(path.with_suffix('.source.json'),dict(gamePk='823244',sourceSha256='retained-source'))
            path.with_suffix('.shapes.ttl').write_text('retained shapes',encoding='utf-8')
            path.with_suffix('.report.ttl').write_text('retained report',encoding='utf-8')
            for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                proof[key]=E.sha(path.with_suffix(suffix))
            def persist(value):
                E.atomic(path,value);X.commit(E,promotion,[(path,'defensive',value['status'])])
            persist(proof);before=path.read_bytes()
            reused=X.load(E,state,promotion,'defensive',adapter)
            self.assertEqual({k:reused[k] for k in proof},proof);self.assertEqual(path.read_bytes(),before)
            persist(dict(proof,sourceProducerSha256='unknown'))
            self.assertIsNone(X.load(E,state,promotion,'defensive',adapter))
            persist(proof)
            with self.assertRaisesRegex(ValueError,'another input'):
                X.load(E,state,dict(promotion,authoritativeRdfSha256='changed'),'defensive',adapter)
            receipt=path.with_suffix('.receipt.json');original=E.read(receipt)
            E.atomic(receipt,dict(original,proofSha256='changed'))
            with self.assertRaisesRegex(ValueError,'receipt changed'):X.load(E,state,promotion,'defensive',adapter)
            E.atomic(receipt,original);path.with_suffix('.report.ttl').write_text('changed',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'artifact changed'):X.load(E,state,promotion,'defensive',adapter)

    def test_changed_d1_context_or_batting_helper_closes_prior_producer(self):
        adapter=E.module(E.HERE/'defensive-admission.py','d4_dependency_guard')
        producer='c805b1b5e84061b3f04278fbb1ffe8770b4f1065d6ae9b871153c109dbf079aa'
        original=E.sha
        for changed in (Path(adapter.__file__),adapter.SHAPE,E.ROOT/'scripts/pipeline/prepare-rml-context.py',
                        E.ROOT/'scripts/pipeline/validate-shacl.py'):
            with self.subTest(path=changed),patch.object(E,'sha',side_effect=lambda p:'changed' if p==changed else original(p)):
                self.assertNotIn(producer,E.unchanged_defensive_producers(adapter))
        with patch.object(adapter.B,'previous_fingerprints',return_value=()):
            self.assertNotIn(producer,E.unchanged_defensive_producers(adapter))

    def test_c4_retains_original_withheld_b2_receipt_for_the_new_pa_check(self):
        adapter=E.module(E.HERE/'runner-boundary-admission.py','c4_prior_boundary_receipt')
        producer=adapter.previous_fingerprints()[0]
        self.assertEqual(E.code_equivalence('runner-boundary',producer,adapter.fingerprint())['kind'],
                         'prior-stricter-placement-boundary')
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);marker=state/'promotion.json';E.atomic(marker,dict(gamePk='1'))
            promotion=dict(gamePk='1',authoritativeGraph='https://w3id.org/baseball/graph/game/1',
                rawSha256='source',authoritativeRdfSha256='rdf',promotionManifest=str(marker),
                promotionManifestSha256=E.sha(marker))
            path=E.refresh_path(state,promotion,'b2','prior-owner')
            proof=dict(artifactType='baseballo-runner-boundary-admission',contractVersion=1,gamePk='1',
                graph=promotion['authoritativeGraph'],authoritativeRdfSha256='rdf',promotionSourceSha256='source',
                sourceSha256='source',implementationSha256='prior-owner',sourceProducerSha256=producer,
                status='withheld',sourceReconciled=True,graphConforms=False,issues=[dict(code='UNKNOWN_START_BOUNDARY')])
            E.atomic(path.with_suffix('.source.json'),dict(gamePk='1',sourceSha256='source'))
            for suffix in ('.shapes.ttl','.report.ttl'):path.with_suffix(suffix).write_text('original',encoding='utf-8')
            for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                proof[key]=E.sha(path.with_suffix(suffix))
            E.atomic(path,proof);X.commit(E,promotion,[(path,'runner-boundary','withheld')]);before=path.read_bytes()
            reused=X.load(E,state,promotion,'runner-boundary',adapter)
            self.assertEqual({key:reused[key] for key in proof},proof);self.assertEqual(path.read_bytes(),before)
            with patch.object(adapter,'fingerprint',return_value='unknown'):
                self.assertIsNone(X.load(E,state,promotion,'runner-boundary',adapter))
            path.with_suffix('.source.json').write_text('changed',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'artifact changed'):
                X.load(E,state,promotion,'runner-boundary',adapter)


if __name__=='__main__':unittest.main()
