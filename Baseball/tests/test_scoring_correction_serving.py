"""SR1B preserves source history while selecting one explicit operative result."""
import importlib.util
from pathlib import Path
import unittest
from rdflib import Dataset, URIRef

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('scoring_metrics', ROOT/'serving/metric_suite.py')
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
GRAPH = 'https://w3id.org/baseball/graph/game/1'
BASE = 'https://baseballontology.org/'
PREFIX = """@prefix b: <https://baseballontology.org/> .
@prefix d: <https://baseballontology.org/data/> .
@prefix c: <https://www.commoncoreontologies.org/> .
@prefix o: <http://purl.obolibrary.org/obo/> .
"""
ORIGINAL = """
d:g a b:BaseballGame . d:inning o:BFO_0000132 d:g . d:half o:BFO_0000132 d:inning .
d:pa a b:PlateAppearance ; o:BFO_0000132 d:half .
d:act a b:BatterAct ; o:BFO_0000132 d:pa ; o:BFO_0000055 d:role .
d:role a b:BatterRole ; o:BFO_0000197 d:player .
d:r a b:BaseballInstitutionalProcess, b:SingleProcess ; o:BFO_0000132 d:pa .
d:j a b:BaseballAdjudicationAct, b:HitJudgmentAct ; o:BFO_0000132 d:r ;
 c:ont00001986 d:decision ; c:ont00001921 d:rule/hit .
d:decision a b:BaseballDecisionICE, b:HitDecisionICE ; c:ont00001808 d:r .
d:record a b:BaseballEventRecord ; c:ont00001808 d:r,d:j,d:decision .
""".replace('d:rule/hit','<https://baseballontology.org/data/rule/hit>')
CORRECTION = """
d:corr a b:ErrorProcess, b:ScoringClassificationProcess, b:BaseballInstitutionalProcess ; o:BFO_0000117 d:cj .
d:cj a b:ErrorJudgmentAct, b:ScoringJudgmentAct, b:BaseballAdjudicationAct ;
 o:BFO_0000132 d:corr ; c:ont00001986 d:cd ;
 c:ont00001921 d:decision, <https://baseballontology.org/data/rule/error> .
d:cd a b:BaseballDecisionICE, b:ErrorDecisionICE ; c:ont00001808 d:corr .
d:cr a b:BaseballEventRecord ; c:ont00001808 d:corr,d:cj,d:cd .
"""


def rows(extra='', prior=False):
    ds=Dataset(); ds.graph(URIRef(GRAPH)).parse(data=PREFIX+ORIGINAL+extra,format='turtle')
    result=ds.query(M.evidence_query([GRAPH],prior_scoring_correction=prior))
    return M.normalize_bindings(__import__('json').loads(result.serialize(format='json'))['results']['bindings'],[GRAPH])


def recognized(result):
    return [r for r in result if r.get('recognizedBattingResult') in ('true','1')]


class ScoringCorrectionTest(unittest.TestCase):
    def test_original_without_correction_is_unchanged(self):
        now=recognized(rows()); old=recognized(rows(prior=True))
        self.assertEqual(len(now),1)
        self.assertEqual({k:v for k,v in now[0].items() if not k.startswith('paOriginal')},old[0])

    def test_corrected_result_preserves_original_evidence_and_excludes_progress(self):
        result=recognized(rows(CORRECTION))
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['paResultType'],BASE+'ErrorProcess')
        self.assertEqual(result[0]['paOriginalDecision'],BASE+'data/decision')
        self.assertEqual(result[0]['paResultDecision'],BASE+'data/cd')
        self.assertEqual(result[0]['batterProgressExcluded'],'true')

    def test_competing_corrections_do_not_select_a_winner(self):
        branch=CORRECTION.replace('d:corr','d:corr2').replace('d:cj','d:cj2').replace('d:cd','d:cd2').replace('d:cr','d:cr2')
        self.assertEqual(recognized(rows(CORRECTION+branch)),[])

    def test_cycle_does_not_revert_to_old_result(self):
        cycle='d:cycle a b:ScoringJudgmentAct ; c:ont00001921 d:cd ; c:ont00001986 d:decision .'
        self.assertEqual(recognized(rows(CORRECTION+cycle)),[])

    def test_mismatched_rule_is_not_an_operative_correction(self):
        self.assertEqual(recognized(rows(CORRECTION.replace('/data/rule/error','/data/rule/hit'))),[])

class ScoringCorrectionCacheTest(unittest.TestCase):
    def test_prior_extraction_is_reused_only_without_promoted_correction(self):
        import hashlib, sqlite3
        from types import SimpleNamespace
        spec=importlib.util.spec_from_file_location('scoring_family',ROOT/'serving/family_build.py')
        owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
        d=SimpleNamespace(METRICS=M,digest=lambda value:hashlib.sha256(value.encode()).hexdigest())
        old=d.digest(M.evidence_query([GRAPH],prior_scoring_correction=True))
        current=d.digest(M.evidence_query([GRAPH]))
        row=dict(graph=GRAPH,kind='plate_appearance',entity=BASE+'data/pa',player=BASE+'data/player')
        with sqlite3.connect(':memory:') as db:
            db.execute('CREATE TABLE dashboard_evidence_checkpoint (graph_iri,rdf_sha256,query_sha256,row_count)')
            db.execute('CREATE TABLE metric_suite_evidence (graph_iri,binding_sha256,binding_json)')
            text=M._json(row)
            db.execute('INSERT INTO metric_suite_evidence VALUES (?,?,?)',(GRAPH,M._hash(text),text))
            db.execute('INSERT INTO dashboard_evidence_checkpoint VALUES (?,?,?,?)',(GRAPH,'rdf',old,1))
            promotion=dict(authoritativeRdfSha256='rdf')
            self.assertEqual(owner.retained_rows(d,db,GRAPH,promotion,None,current,None,family='offense'),[row])
            promotion['scoringRevisionManifest']='retained-correction.json'
            self.assertIsNone(owner.retained_rows(d,db,GRAPH,promotion,None,current,None,family='offense'))
            self.assertEqual(db.execute('SELECT query_sha256 FROM dashboard_evidence_checkpoint').fetchone(),(old,))

if __name__=='__main__':unittest.main()
