"""SR1B preserves the old judgment and independently checks its correction."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, URIRef
from test_official_scoring import mapped

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('scoring_revision_test',ROOT/'sources/mlb-game/pipeline/targeted-scoring-revision.py')
T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
S=T.S
BASE=Namespace(S.BASE);OBO=Namespace('http://purl.obolibrary.org/obo/')
CCO=Namespace('https://www.commoncoreontologies.org/')


def fixture():
    game=S.BASE+'data/game/42';pa=game+'/plate-appearance/7'
    member=dict(atBatIndex=7,pa=pa,player=S.BASE+'data/player/9',eventType='single',resultType=S.BASE+'SingleProcess')
    movement=dict(pa=pa,act=game+'/runner-act/movement/7/0',episode=game+'/runner-episode/7/0',
        resolution=game+'/runner-resolution/reach/7/0',player=member['player'],origin=None,
        destination='1B',outcome='SafeProcess',stealAttempt=False)
    batting=dict(game=game,members=[member],status='reconciled')
    scored=dict(movement,act=game+'/runner-act/movement/7/1',episode=game+'/runner-episode/7/1',
        resolution=game+'/runner-resolution/score/7/1',player=S.BASE+'data/player/11',
        origin='2B',destination=None,outcome='RunProcess')
    runner=dict(game=game,resolutions=[movement,scored],status='reconciled')
    defense=dict(game=game,plays=[dict(atBatIndex='7',resolution=game+'/process/batted-ball-play/contact')])
    previous=dict(batting=batting,runner=runner,defensive=defense)
    current=copy.deepcopy(batting);current['members'][0].update(eventType='field_error',resultType=S.BASE+'ErrorProcess')
    doc=dict(gamePk=42,liveData=dict(plays=dict(allPlays=[dict(atBatIndex=7,
        result=dict(eventType='field_error',rbi=0,description='Revised "error" account.\nTwo runs score.'))])))
    raw=json.dumps(doc).encode()
    with patch.object(S.B,'census',return_value=current),patch.object(S.R,'census',return_value=runner),\
            patch.object(S.D,'census',return_value=defense):
        selected=S.select(raw,'42',previous)
    return raw,previous,current,selected


def original(row):
    graph=Graph();iri=lambda key:URIRef(row[key])
    for subject,kind in [('plateAppearance','PlateAppearance'),('previousProcessIri','SingleProcess'),
            ('previousJudgmentIri','HitJudgmentAct'),('predecessorDecisionIri','HitDecisionICE'),
            ('previousRecordIri','BaseballEventRecord'),('contactPlay','BattedBallPlayProcess')]:
        graph.add((iri(subject),RDF.type,BASE[kind]))
    for subject,predicate,obj in [
        ('previousProcessIri',OBO.BFO_0000132,'plateAppearance'),
        ('previousProcessIri',OBO.BFO_0000117,'previousJudgmentIri'),
        ('previousJudgmentIri',OBO.BFO_0000132,'previousProcessIri'),
        ('previousJudgmentIri',CCO.ont00001986,'predecessorDecisionIri'),
        ('predecessorDecisionIri',CCO.ont00001808,'previousProcessIri')]:
        graph.add((iri(subject),predicate,iri(obj)))
    graph.add((iri('previousJudgmentIri'),CCO.ont00001921,URIRef(S.BASE+'data/rule/hit')))
    for key in ('previousProcessIri','previousJudgmentIri','predecessorDecisionIri'):
        graph.add((iri('previousRecordIri'),CCO.ont00001808,iri(key)))
    graph.add((iri('previousRecordIri'),CCO.ont00001765,Literal('Original single account.')))
    graph.add((iri('previousJudgmentIri'),CCO.ont00001833,URIRef('urn:original-scorer')))
    return graph


class RevisedScoring(unittest.TestCase):
    def test_ordinary_context_without_a_revision_emits_no_correction(self):
        self.assertEqual(len(mapped({},maps=S.MAPS)),0)

    def test_selection_is_generic_but_preserves_physical_referents_and_stable_correction_identity(self):
        raw,previous,current,selected=fixture();row=selected['rows'][0]
        Graph().parse(S.SHAPE)  # The registered parameterized profile is valid Turtle before expansion.
        self.assertEqual(row['plateAppearance'],S.BASE+'data/game/42/plate-appearance/7')
        changed=S.identities(row['plateAppearance'],row['predecessorDecisionIri'],'field_error','different-source')
        for key in ('processIri','judgmentIri','decisionIri'):
            self.assertEqual(row[key],changed[key])
        self.assertNotEqual(row['recordIri'],changed['recordIri'])
        next_chain=S.identities(row['plateAppearance'],row['decisionIri'],'field_error','different-source')
        self.assertNotEqual(row['decisionIri'],next_chain['decisionIri'])
        for kind in ('batter','runner','contact','rbi'):
            after=copy.deepcopy(current);runners=copy.deepcopy(previous['runner']);contacts=copy.deepcopy(previous['defensive'])
            document=json.loads(raw)
            if kind=='batter':after['members'][0]['player']=S.BASE+'data/player/10'
            if kind=='runner':runners['resolutions'][0]['destination']='2B'
            if kind=='contact':contacts['plays'][0]['resolution']='urn:different-contact'
            if kind=='rbi':document['liveData']['plays']['allPlays'][0]['result']['rbi']=1
            with self.subTest(kind=kind),patch.object(S.B,'census',return_value=after),\
                    patch.object(S.R,'census',return_value=runners),patch.object(S.D,'census',return_value=contacts):
                with self.assertRaises(ValueError):S.select(json.dumps(document).encode(),'42',previous)

    def test_actual_rml_and_shacl_keep_original_history_and_reject_fabricated_containment_or_chains(self):
        _,_,_,selected=fixture();row=selected['rows'][0]
        delta=mapped(dict(revisedScoring=selected['rows']),maps=S.MAPS)
        base=original(row);combined=base+delta
        self.assertEqual(len(T.removals(base,delta,'42',selected)),0)
        self.assertTrue(set(base)<=set(combined))
        shape=Graph().parse(data=S.shapes(selected),format='turtle')
        conforms,_,report=validate(combined,shacl_graph=shape,advanced=True)
        self.assertTrue(conforms,report)
        for kind in ('pa-containment','copied-agent','decision-part','missing-rule','old-retyping','branch','cycle','prior-rbi'):
            graph=combined+Graph();j=URIRef(row['judgmentIri']);p=URIRef(row['processIri']);d=URIRef(row['decisionIri'])
            if kind=='pa-containment':graph.add((p,OBO.BFO_0000132,URIRef(row['plateAppearance'])))
            if kind=='copied-agent':graph.add((j,CCO.ont00001833,URIRef('urn:original-scorer')))
            if kind=='decision-part':graph.add((p,OBO.BFO_0000117,d))
            if kind=='missing-rule':graph.remove((j,CCO.ont00001921,URIRef(row['ruleIri'])))
            if kind=='old-retyping':graph.add((URIRef(row['previousJudgmentIri']),RDF.type,BASE.ErrorJudgmentAct))
            if kind=='cycle':graph.add((URIRef(row['previousJudgmentIri']),CCO.ont00001921,d))
            if kind=='prior-rbi':
                credit=URIRef('urn:old-rbi');decision=URIRef('urn:old-rbi-decision')
                graph.add((credit,RDF.type,BASE.ScoringJudgmentAct))
                graph.add((credit,CCO.ont00001921,URIRef(S.B.SCORING.RBI_RULE)))
                graph.add((credit,CCO.ont00001986,decision))
                graph.add((decision,CCO.ont00001808,URIRef(row['resolutions'][1]['resolution'])))
            if kind=='branch':
                other=URIRef('urn:competing')
                graph.add((other,RDF.type,BASE.ErrorJudgmentAct))
                for value in ('predecessorDecisionIri','ruleIri'):graph.add((other,CCO.ont00001921,URIRef(row[value])))
                graph.add((other,CCO.ont00001986,URIRef('urn:other-decision')))
            with self.subTest(kind=kind):self.assertFalse(validate(graph,shacl_graph=shape,advanced=True)[0])
        invalid=delta+Graph();invalid.add((URIRef(row['previousProcessIri']),RDF.type,BASE.ErrorProcess))
        with self.assertRaisesRegex(ValueError,'original subject'):T.removals(base,invalid,'42',selected)

    def test_retired_input_waits_without_acquisition_and_exact_restored_copy_dispatches(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);raw=b'original retained bytes';source=state/'quarantine/input.json'
            acquisition=state/'quarantine/acquisition.json'
            T.W.atomic(acquisition,dict(gamePk='42',sha256=hashlib.sha256(raw).hexdigest()))
            original_receipt=acquisition.read_bytes()
            config=state/'case.json';case=dict(gamePk='42',atBatIndex=7,sourcePath='quarantine/input.json',
                sourceSha256=hashlib.sha256(raw).hexdigest(),acquisitionPath='quarantine/acquisition.json',
                acquisitionSha256=T.W.sha(acquisition))
            T.W.atomic(config,case)
            T.W.atomic(state/'pipeline/evidence/nifi/game-promotion/42/one.json',dict(promotedAtUtc='now'))
            with patch.object(T,'CONFIG',config),patch.object(T,'fingerprint',return_value='implementation'),\
                    patch.object(T.W.A.SCOPE,'active',return_value=True),\
                    patch.object(T.W.urllib.request,'urlopen',side_effect=AssertionError('SR1B cannot acquire')):
                self.assertIsNone(T.next_game(state))
                control=state/T.CONTROL/'42.json';before=control.read_bytes()
                self.assertEqual(T.W.read(control)['status'],'waiting-for-retained-source')
                self.assertIsNone(T.next_game(state));self.assertEqual(control.read_bytes(),before)
                source.write_bytes(raw)
                self.assertEqual(T.next_game(state)['sha256'],case['sourceSha256'])
                source.write_bytes(b'different capture');self.assertIsNone(T.next_game(state))
                acquisition.write_text('{}')
                self.assertIsNone(T.next_game(state))
                waiting=T.W.read(control)
                self.assertEqual(waiting['status'],'waiting-for-acquisition-receipt')
                self.assertIn('hash differs',waiting['reason'])
                acquisition.unlink()
                self.assertIsNone(T.next_game(state))
                waiting=T.W.read(control)
                self.assertEqual(waiting['attempts'],0)
                self.assertIn('missing',waiting['reason'])
                source.write_bytes(raw)
                acquisition.write_bytes(original_receipt)
                self.assertEqual(T.next_game(state)['sha256'],case['sourceSha256'])

    def test_promotion_inventory_retains_original_proof_and_source_provenance(self):
        _,_,_,selected=fixture();selected['predecessorEvidence']={'batting':{'proofSha256':'original-proof'}}
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary);rdf=directory/'combined.nt';rdf.write_text('')
            (directory/'addition.shapes.ttl').write_text('shape');(directory/'addition.report.ttl').write_text('report')
            with patch.object(T.W,'revalidate',return_value={'battingAdmission':'unchanged-original-proof'}):
                result=T.revalidate({},dict(outputSha256='old-rdf'),rdf,directory,None,None,selected,'42',Graph())
            manifest=Path(result['scoringRevisionManifest'])
            self.assertEqual(T.W.sha(manifest),result['scoringRevisionManifestSha256'])
            saved=T.W.read(manifest)
            self.assertEqual(saved['revisions'][0]['selection'],selected)
            self.assertEqual(result['battingAdmission'],'unchanged-original-proof')
            self.assertEqual(saved['revisions'][0]['originalRdfSha256'],'old-rdf')


if __name__=='__main__':unittest.main()
