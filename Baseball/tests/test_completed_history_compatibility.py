"""H11/F6H retain unrelated proofs without blessing changed source outcomes."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_rv1_context_compatibility import E, ROOT, immutable_diagnostic


class CompletedHistoryCompatibility(unittest.TestCase):
    def test_exact_prior_producers_and_receipts_keep_their_original_outcomes(self):
        record=E.read(E.COMPATIBILITY_PATH);bridge=record['completedHistoryIsolation']
        paths=[ROOT/'scripts/pipeline/prepare-rml-context.py',E.HERE/'batting-admission.py',
               ROOT/'sources/mlb-game/shacl/batting-admission.ttl']
        old={p:subprocess.check_output(['git','-C',str(ROOT.parent),'show',
            bridge['baselineCommit']+':Baseball/'+p.relative_to(ROOT).as_posix()]) for p in paths}
        self.assertEqual(hashlib.sha256(old[paths[0]]).hexdigest(),bridge['previousContextSha256'])
        self.assertEqual(E.sha(paths[0]),bridge['currentContextSha256'])
        original_bytes,original_text=Path.read_bytes,Path.read_text
        with immutable_diagnostic(),patch.object(Path,'read_bytes',lambda p:old[p] if p in old else original_bytes(p)), \
                patch.object(Path,'read_text',lambda p,*a,**k:old[p].decode(k.get('encoding') or 'utf-8')
                    if p in old else original_text(p,*a,**k)):
            for family,entry in bridge['families'].items():
                adapter=E.module(E.HERE/(family+'-admission.py'),'history_baseline_'+family)
                self.assertEqual(adapter.fingerprint(),entry['previousImplementationSha256'])
                for version,kind in entry['intermediateImplementations'].items():
                    previous=E.code_equivalence(family,version,adapter.fingerprint())
                    self.assertIsNotNone(previous,(family,version))
                    if previous['kind'].startswith('prior-stricter-'):
                        self.assertTrue(kind.startswith('prior-stricter-'))
        with immutable_diagnostic():
            for family,entry in bridge['families'].items():
                adapter=E.module(E.HERE/(family+'-admission.py'),'history_current_'+family)
                self.assertEqual(adapter.fingerprint(),entry['currentImplementationSha256'])
                self.assertEqual(E.code_equivalence(family,entry['previousImplementationSha256'],adapter.fingerprint())['kind'],entry['reuseKind'])
                self.assertIsNone(E.code_equivalence(family,'unknown-producer',adapter.fingerprint()))
            for kind,owner in [('players',E.PLAYER_PARTICIPATION),('pa',E.PLAYER_PARTICIPATION.PA),('c2pa',E.PA_RESOLUTION)]:
                self.assertEqual(E.prior_versions(kind,owner.fingerprint()),bridge['derivedProofs'][kind]['previousImplementationSha256s'])
            for family in ('batting','pitch-count','runner-resolution'):
                adapter=E.module(E.HERE/(family+'-admission.py'),'history_receipt_'+family)
                for key,owner in [('independentProofs',E.EXISTING_GRAPH),('retainedCensusProofs',E.RETAINED_CENSUS)]:
                    entry=bridge[key][family]['previous'][0]
                    for status in ('admitted','withheld'):
                        with self.subTest(family=family,owner=key,status=status),tempfile.TemporaryDirectory() as temp:
                            state=Path(temp);marker=state/'promotion.json';E.atomic(marker,{})
                            promotion=dict(gamePk='1',rawSha256='source',authoritativeRdfSha256='rdf',authoritativeGraph='graph',
                                promotionManifest=str(marker),promotionManifestSha256=E.sha(marker))
                            version=entry['previousImplementationSha256']
                            path=(E.refresh_path(state,promotion,owner.SHORT[family],version) if key=='independentProofs'
                                  else owner.path_for(E,state,promotion,family,adapter,version))
                            source=dict(gamePk='1',sourceSha256='source',status='reconciled',issues=[],plateAppearances=[],resolutions=[])
                            proof=dict(artifactType='baseballo-'+family+'-admission',contractVersion=1,gamePk='1',graph='graph',
                                sourceSha256='source',promotionSourceSha256='source',authoritativeRdfSha256='rdf',
                                implementationSha256=version,sourceProducerSha256=entry['previousSourceProducerSha256'],
                                status=status,sourceReconciled=True,graphConforms=status=='admitted',populationComplete=True)
                            for suffix,field,value in [('.source.json','sourceCensusSha256',source),('.shapes.ttl','shapeSha256',{}),('.report.ttl','reportSha256',{})]:
                                E.atomic(path.with_suffix(suffix),value);proof[field]=E.sha(path.with_suffix(suffix))
                            proof['retainedSourceEvidence']=dict(path=str(path.with_suffix('.source.json')),sha256=proof['sourceCensusSha256'])
                            E.atomic(path,proof)
                            E.atomic(path.with_suffix('.receipt.json'),dict(artifactType='baseballo-admission-evidence-refresh',rdfChanged=False,
                                promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=E.sha(path)))
                            original=path.read_bytes();loaded=owner.load(E,state,promotion,family,adapter)
                            if status=='withheld' and entry['requiresOriginalAdmission']:
                                self.assertIsNone(loaded)
                            else:
                                self.assertEqual({k:loaded[k] for k in proof},proof)
                                path.with_suffix('.report.ttl').write_text('changed',encoding='utf-8')
                                # The immutable diagnostic caches fingerprints;
                                # changing this fixture starts a new observation.
                                E.sha.cache_clear()
                                with self.assertRaisesRegex(ValueError,'artifact changed'):
                                    owner.load(E,state,promotion,family,adapter)
                            self.assertEqual(path.read_bytes(),original)


if __name__=='__main__':unittest.main()
