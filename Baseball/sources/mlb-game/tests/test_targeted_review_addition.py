"""RV1 binds retained reviews to unchanged counted-result identities."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, RDF, URIRef

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('rv1',ROOT/'sources/mlb-game/pipeline/targeted-review-addition.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)


class ReviewAddition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'data/raw/samples/2026-08-25/822773.json').read_bytes()
        cls.selected=R.select(cls.raw,'822773')

    def test_exact_umpire_transfer_keeps_counted_result_and_refuses_identity_merges(self):
        selected=copy.deepcopy(self.selected)
        self.assertEqual({r['atBatIndex'] for r in selected['rows']},{'40','71'})
        self.assertEqual(sum(len(p['playEvents']) for p in selected['context']['liveData']['plays']['allPlays']),2)
        umpire=URIRef(R.BASE+'data/person/547380');role=URIRef(str(umpire)+'/role/umpire')
        base=Graph();delta=Graph();expected=Graph()
        for row in selected['rows']:
            review=URIRef(row['reviewIri']);original=URIRef(row['originalJudgmentIri'])
            decision=URIRef(row['operativeDecisionIri']);process=URIRef(row['processIri'])
            call=URIRef(R.BASE+'data/game/822773/call/ball/'+row['playId'])
            for triple in ((process,RDF.type,R.BASE.BallProcess),(process,R.BFO.BFO_0000117,review),
                (review,RDF.type,R.BASE.BallJudgmentAct),(review,R.BFO.BFO_0000132,process),
                (review,R.CCO.ont00001986,decision),(decision,RDF.type,R.BASE.BallDecisionICE),
                (decision,R.CCO.ont00001808,process),(call,RDF.type,R.BASE.BallCallAct),
                (call,R.CCO.ont00001921,decision)):
                base.add(triple)
            for predicate,target in ((R.BFO.BFO_0000057,umpire),(R.BFO.BFO_0000055,role)):
                base.add((review,predicate,target));expected.add((review,predicate,target))
                delta.add((original,predicate,target))
            delta.add((review,RDF.type,R.BASE.BaseballReplayReviewAct))
        removed=R.removals(base,delta,'822773',selected)
        self.assertEqual(set(removed),set(expected));self.assertEqual(len(removed),4)
        corrected=(base-removed)+delta
        self.assertEqual(len(R.removals(corrected,delta,'822773',selected)),0)
        self.assertTrue(set(base-removed)<=set(corrected))
        row=selected['rows'][0];review=URIRef(row['reviewIri'])
        other=base+Graph();other.add((review,R.BFO.BFO_0000057,URIRef('urn:other')))
        with self.assertRaisesRegex(ValueError,'unrelated participant'):R.removals(other,delta,'822773',selected)
        other=base+Graph();other.remove((URIRef(row['processIri']),R.BFO.BFO_0000117,review))
        with self.assertRaisesRegex(ValueError,'operative identities'):R.removals(other,delta,'822773',selected)
        other=base+Graph();other.add((review,RDF.type,R.BASE.BaseballReplayReviewAct))
        with self.assertRaisesRegex(ValueError,'already identified review'):R.removals(other,delta,'822773',selected)
        extra=delta+Graph();extra.add((URIRef('urn:unrelated'),RDF.type,R.BASE.BallProcess))
        with self.assertRaisesRegex(ValueError,'exceeds'):R.removals(base,extra,'822773',selected)
        for season,kind in (('2025','R'),('2026','A'),('2026','S')):
            document=json.loads(self.raw);document['gameData']['game'].update(season=season,type=kind)
            self.assertIsNone(R.select(json.dumps(document).encode(),'822773'))

    def test_discovery_prefers_current_retained_source_and_never_acquires(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);promotion_path=state/'pipeline/evidence/nifi/game-promotion/1/current.json'
            review_path=state/'review.json';current=state/'current.json';older=state/'older.json'
            current.write_bytes(b'current');older.write_bytes(b'older')
            witnesses=[dict(path=str(p),sha256=R.W.sha(p)) for p in (older,current)]
            R.W.atomic(review_path,dict(gamePk='1',sourceSha256=R.W.sha(current),observations=[
                dict(atBatIndex=0,eventIndex=0,playId='pitch',isPitch=True,
                     reviewDetails=dict(inProgress=False,isOverturned=True),eventCall=dict(code='B'))]))
            R.W.atomic(promotion_path,dict(rawSha256=R.W.sha(current),reviewInventory=str(review_path),
                reviewInventorySha256=R.W.sha(review_path)))
            with patch.object(R.W.A.SCOPE,'active',return_value=True),patch.object(R,'fingerprint',return_value='version'),\
                    patch.object(R.INPUTS,'retained_witnesses',return_value=witnesses),\
                    patch.object(R,'select',return_value=dict(rows=[dict(atBatIndex='0',eventIndex=0,playId='pitch')],
                        context=dict(_baseballO={},liveData=dict(plays=dict(allPlays=[dict(playEvents=[
                            dict(playId='pitch',details=dict(call=dict(code='B')))])]))))) as select,\
                    patch.object(R.W.urllib.request,'urlopen',side_effect=AssertionError('RV1 cannot acquire')):
                self.assertEqual(R.next_game(state)['gamePk'],'1')
                select.assert_called_once_with(b'current','1')
                request=R.W.read(state/R.CONTROL/'1.request.json')
                self.assertEqual(request['sourceWitness']['sha256'],R.W.sha(current))
                # A failure of the current response does not fall back to a
                # more convenient older interpretation of this game.
                (state/R.CONTROL/'inventory.json').unlink()
                select.reset_mock();select.side_effect=ValueError('current evidence conflicts')
                self.assertIsNone(R.next_game(state));select.assert_called_once_with(b'current','1')
                self.assertEqual(R.W.read(state/R.CONTROL/'inventory.json')['games']['1']['status'],'selection-unresolved')
                current.unlink();older.unlink()
                with patch.object(R.INPUTS,'retained_witnesses',return_value=[]):
                    self.assertIsNone(R.next_game(state))
                self.assertEqual(R.W.read(state/R.CONTROL/'inventory.json')['games']['1']['status'],'retained-input-unavailable')
                with patch.object(R.W.A.MEMORY,'available_memory',return_value=2*1024**3),\
                        patch.object(R,'current_promotion',return_value=dict(path='changed',sha256='changed')),\
                        patch.object(R.W,'add_game',side_effect=AssertionError('stale request must rediscover')):
                    result=R.tick(state,'1',None,None,None)
                    self.assertEqual(result['status'],'rediscovery-required');self.assertEqual(result['attempts'],0)

    def test_current_affirmation_or_changed_call_excludes_an_older_overturn(self):
        source=copy.deepcopy(self.selected);rows=source['rows']
        observations=[dict(atBatIndex=int(r['atBatIndex']),eventIndex=r['eventIndex'],playId=r['playId'],
            isPitch=True,reviewDetails=dict(inProgress=False,isOverturned=r['atBatIndex']=='40'),
            eventCall=dict(code='B')) for r in rows]
        selected=R.reconcile_selection(source,R.current_candidates(dict(observations=observations)))
        self.assertEqual([r['atBatIndex'] for r in selected['rows']],['40'])
        self.assertEqual(sum(len(p['playEvents']) for p in selected['context']['liveData']['plays']['allPlays']),1)
        observations[0]['eventCall']['code']='C'
        self.assertIsNone(R.reconcile_selection(copy.deepcopy(self.selected),R.current_candidates(dict(observations=observations))))
        observations[0]['eventCall']['code']='B'
        observations.append(dict(observations[0],reviewDetails=dict(inProgress=False,isOverturned=False)))
        self.assertEqual(R.current_candidates(dict(observations=observations)),[])


if __name__=='__main__':unittest.main()
