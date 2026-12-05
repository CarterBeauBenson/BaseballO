"""A later retained witness can verify existing facts, never replace them."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from rdflib import RDF,URIRef
from test_batting_admission import B,BASE,fixture,retained_identity_fixture

E=B.module(B.HERE/'admission-evidence.py','existing_graph_test_evidence')
X=E.EXISTING_GRAPH


class ExistingGraphAdmissions(unittest.TestCase):
    def test_raw_refresh_preserves_verified_identity_without_forgiving_missing_participation(self):
        for missing in (False,True):
            with self.subTest(missing=missing),tempfile.TemporaryDirectory() as temporary:
                state=Path(temporary);retained,graph=retained_identity_fixture();current=copy.deepcopy(retained)
                current.pop('retainedBatterActIdentities')
                current['members'][0]['actualBatters'][1]['actIri']+='/1'
                raw=b'{"later":"source"}'
                current.update(sourceSha256=B.sha(raw),sourceRevision='later')
                if missing:
                    graph.remove((URIRef(retained['members'][0]['pa']+'/batter-act/2'),RDF.type,BASE.BatterAct))
                rdf=state/'existing.ttl';graph.serialize(destination=rdf,format='turtle')
                response=state/'input.json';response.write_bytes(raw)
                promotion=dict(gamePk='1',rawSha256='original-response',authoritativeRdfSha256='original-graph',
                    promotionManifestSha256='promotion')
                witness=dict(kind='retained-source-response',path=str(response),sha256=B.sha(raw))
                with patch.object(X,'SHORT',{'batting':'b1'}),patch.object(E,'module',return_value=B), \
                     patch.object(E,'load',return_value=dict(status='withheld')), \
                     patch.object(E.PLAYER_PARTICIPATION,'retained_source',return_value=(retained,{})), \
                     patch.object(B,'census',return_value=current) as original:
                    results=X.validate(E,state,promotion,witness,rdf,None,None,None)
                    self.assertIs(B.census,original)
                proof=E.read(results[0][0]);saved=E.read(results[0][0].with_suffix('.source.json'))
                self.assertEqual(proof['status'],'withheld' if missing else 'admitted')
                self.assertEqual(saved['retainedBatterActIdentities'],retained['retainedBatterActIdentities'])
                self.assertEqual(saved['members'],retained['members'])
                self.assertEqual(saved['sourceSha256'],B.sha(raw))

    def test_unchanged_shacl_distinguishes_matching_and_missing_graph_facts(self):
        for missing in (False,True):
            with self.subTest(missing=missing),tempfile.TemporaryDirectory() as temporary:
                state=Path(temporary);source,graph=fixture();raw=b'{"separate":"retained response"}'
                source.update(gamePk='1',sourceSha256=B.sha(raw),sourceRevision='later',status='reconciled',
                    issues=[],implementationSha256=B.fingerprint())
                if missing:graph.remove((URIRef(source['members'][0]['pa']+'/result'),RDF.type,BASE.WalkProcess))
                rdf=state/'existing.ttl';graph.serialize(destination=rdf,format='turtle');before=rdf.read_bytes()
                response=state/'input.json';response.write_bytes(raw)
                marker=state/'promotion.json';E.atomic(marker,dict(gamePk='1'));original=marker.read_bytes()
                promotion=dict(gamePk='1',authoritativeGraph='https://w3id.org/baseball/graph/game/1',
                    rawSha256='original-response',authoritativeRdfSha256='original-graph-bytes',
                    promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
                witness=dict(kind='retained-source-response',path=str(response),sha256=B.sha(raw))
                with patch.object(X,'SHORT',{'batting':'b1'}),patch.object(E,'module',return_value=B), \
                     patch.object(E,'load',return_value=dict(status='withheld')), \
                     patch.object(B,'census',return_value=copy.deepcopy(source)):
                    results=X.validate(E,state,promotion,witness,rdf,None,None,None)
                    self.assertIsNone(X.load(E,state,promotion,'batting',B))
                    X.commit(E,promotion,results)
                    proof=X.load(E,state,promotion,'batting',B)
                self.assertEqual(proof['status'],'withheld' if missing else 'admitted')
                self.assertEqual(proof['sourceSha256'],B.sha(raw))
                self.assertEqual(proof['promotionSourceSha256'],'original-response')
                self.assertEqual(proof['authoritativeRdfSha256'],'original-graph-bytes')
                self.assertEqual(proof['validationExportSha256'],B.sha(before))
                self.assertEqual(rdf.read_bytes(),before)
                self.assertEqual(marker.read_bytes(),original)
                # Changing only this owner's loader cannot force every source
                # profile to repeat the same checked graph/SHACL operation.
                with patch.object(X,'fingerprint',return_value='f'*64):
                    retained=X.load(E,state,promotion,'batting',B)
                self.assertEqual(retained,proof)
                with self.assertRaisesRegex(ValueError,'another input'):
                    X.load(E,state,dict(promotion,rawSha256='different-original'),'batting',B)
                # A pinned W1 compatibility bridge retains the original check,
                # including a negative result, without rewriting its producer.
                compatibility=E.read(E.COMPATIBILITY_PATH)
                bridge=compatibility['intentionalWalkPrefix']
                entry=bridge['independentProofs']['batting']
                # Exercise a bridge pinned to this fixture's runtime, without
                # requiring the application to remain at W1's historical code.
                bridge['currentContextSha256']=E.sha(E.ROOT/'scripts/pipeline/prepare-rml-context.py')
                entry['currentImplementationSha256']=X.fingerprint(E,B)
                old_path=E.refresh_path(state,promotion,'b1',entry['previousImplementationSha256'])
                current_path=X.path_for(E,state,promotion,'batting',B)
                old=dict(E.read(current_path),implementationSha256=entry['previousImplementationSha256'],
                    sourceProducerSha256=entry['previousSourceProducerSha256'])
                for suffix in ('.source.json','.shapes.ttl','.report.ttl'):
                    old_path.parent.mkdir(parents=True,exist_ok=True)
                    old_path.with_suffix(suffix).write_bytes(current_path.with_suffix(suffix).read_bytes())
                E.atomic(old_path,old);X.commit(E,promotion,[(old_path,'batting',old['status'])])
                current_path.with_suffix('.receipt.json').unlink()
                original_read=E.read
                with patch.object(E,'read',side_effect=lambda p:compatibility if p==E.COMPATIBILITY_PATH else original_read(p)):
                    reused=X.load(E,state,promotion,'batting',B)
                    self.assertEqual({k:reused[k] for k in old},old)
                    self.assertIsNone(X.load(E,state,dict(promotion,promotionManifestSha256='new-promotion'),'batting',B))
                    old_path.with_suffix('.report.ttl').write_text('corrupted',encoding='utf-8')
                    with self.assertRaisesRegex(ValueError,'artifact changed'):X.load(E,state,promotion,'batting',B)

    def test_retained_count_reuses_only_exact_unchanged_dependencies_and_checked_receipt(self):
        count=E.module(E.HERE/'pitch-count-admission.py','retained_count_dependency_test')
        producer='f1a03524d6d14b9e266d83ae45a174eb1f9b2f6e249a4264e3fe29a2993a0e01'
        self.assertIn(producer,count.unchanged_producer_fingerprints())
        self.assertEqual(E.code_equivalence('pitch-count',producer,count.fingerprint())['kind'],
                         'unchanged-count-dependencies')
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);marker=state/'promotion.json';E.atomic(marker,dict(gamePk='823505'))
            promotion=dict(gamePk='823505',authoritativeGraph='https://w3id.org/baseball/graph/game/823505',
                rawSha256='original-source',authoritativeRdfSha256='same-rdf',
                promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
            version='2a0f3ee1e80477a0e39716a9704099abaa3e04a40b7fc947da3c5c3df0db2120'
            path=E.refresh_path(state,promotion,'m3',version)
            proof=dict(artifactType='baseballo-pitch-count-admission',contractVersion=1,gamePk='823505',
                graph=promotion['authoritativeGraph'],authoritativeRdfSha256='same-rdf',
                promotionSourceSha256='original-source',sourceSha256='retained-source',
                implementationSha256=version,sourceProducerSha256=producer,
                status='admitted',sourceReconciled=True,graphConforms=True,zeroPitchPlateAppearances=[])
            E.atomic(path.with_suffix('.source.json'),dict(gamePk='823505',sourceSha256='retained-source',plateAppearances=[]))
            path.with_suffix('.shapes.ttl').write_text('retained shapes',encoding='utf-8')
            path.with_suffix('.report.ttl').write_text('retained report',encoding='utf-8')
            for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                proof[key]=E.sha(path.with_suffix(suffix))
            def persist(value):
                E.atomic(path,value);X.commit(E,promotion,[(path,'pitch-count',value['status'])])
            persist(proof);before=path.read_bytes()
            reused=X.load(E,state,promotion,'pitch-count',count)
            self.assertEqual({k:reused[k] for k in proof},proof)
            self.assertEqual(path.read_bytes(),before)
            for fields in (dict(sourceProducerSha256='unknown'),dict(status='withheld')):
                persist(dict(proof,**fields));self.assertIsNone(X.load(E,state,promotion,'pitch-count',count))
            persist(proof)
            self.assertIsNone(X.load(E,state,dict(promotion,promotionManifestSha256='another-promotion'),'pitch-count',count))
            with self.assertRaisesRegex(ValueError,'another input'):
                X.load(E,state,dict(promotion,authoritativeRdfSha256='changed-rdf'),'pitch-count',count)
            receipt=path.with_suffix('.receipt.json');record=E.read(receipt)
            E.atomic(receipt,dict(record,proofSha256='corrupt'))
            with self.assertRaisesRegex(ValueError,'receipt changed'):X.load(E,state,promotion,'pitch-count',count)
            E.atomic(receipt,record);path.with_suffix('.report.ttl').write_text('corrupt',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'artifact changed'):X.load(E,state,promotion,'pitch-count',count)

    def test_unrelated_batting_reuse_closes_when_actual_count_or_batting_code_changes(self):
        count=E.module(E.HERE/'pitch-count-admission.py','count_dependency_guard_test')
        original=Path.read_text
        for path,old,new in (
                (Path(count.__file__),'increment=True','increment=False'),
                (Path(count.B.__file__),'type(value) is int','isinstance(value, int)'),
                (Path(count.B.__file__),"'single': 'SingleProcess'","'single': 'ChangedProcess'")):
            with self.subTest(path=path,change=old):
                def changed(p,*args,**kw):
                    text=original(p,*args,**kw)
                    return text.replace(old,new) if p==path else text
                with patch.object(Path,'read_text',changed):
                    self.assertNotIn('f1a03524d6d14b9e266d83ae45a174eb1f9b2f6e249a4264e3fe29a2993a0e01',
                                     count.unchanged_producer_fingerprints())


if __name__=='__main__':unittest.main()
