"""H11/F6H retained witnesses, dependency isolation and unchanged refusals."""
import copy
import hashlib
import importlib.util
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_runner_structural_patterns import CONTEXT as C, ROOT

EVIDENCE = json.loads((ROOT/'archive/design-records/mlb-game-completed-history-dependency-isolation/source-evidence.json').read_bytes())
F6 = json.loads((Path(__file__).parent/'fixtures/f6-history-half.json').read_bytes())


def h11_case(pk):
    row = copy.deepcopy(next(r for r in EVIDENCE['games'] if r['gamePk'] == str(pk)))
    selected = row['selectedCandidate']
    half = next(h for h in row['withheldScoringCandidates']
                if any(c['lifetimeKey'] == selected['lifetimeKey'] for c in h['scoringCandidates']))
    half['completedCandidates'] = half.pop('scoringCandidates')
    result = dict(sourceConsistency='consistent', histories=[], episodeMembership=[],
                  boundaryAnchorCensus=[selected[k] for k in ('entryWitness','terminationWitness') if k in selected],
                  withheldHistories=[half], halves=[dict(inning=half['inning'],half=half['half'],
                                                       status='withheld',issues=copy.deepcopy(half['issues']),personalHistories=0)])
    plays = [dict(atBatIndex=p['about']['atBatIndex'], **{k:p[k] for k in ('about','result','count','runners','playEvents')})
             for p in row['retainedLiteralExcerpts']]
    return result, dict(liveData=dict(plays=dict(allPlays=plays))), selected['lifetimeKey']


def f6_history(document, consistent=True):
    # This exact half excerpt tests the history interpreter. Source accounting
    # is a separate owner; the four full retained inputs also get a bounded
    # integration readback without replacing or bypassing their reconciliation.
    raw = json.dumps(document).encode()
    source = dict(inputSha256=hashlib.sha256(raw).hexdigest(),sourceRevision='fixture',
                  status='consistent' if consistent else 'inconsistent',clockConflicts=[],
                  clockDecision='retained',issues=[])
    module = SimpleNamespace(reconcile=lambda *_: source)
    spec = SimpleNamespace(loader=SimpleNamespace(exec_module=lambda _: None))
    with patch.object(C.importlib.util,'spec_from_file_location',return_value=spec), \
            patch.object(C.importlib.util,'module_from_spec',return_value=module):
        return C.personal_runner_histories(raw)


class CompletedHistoryIsolation(unittest.TestCase):
    def test_history_only_selections_do_not_expand_d2_classification(self):
        evidence=json.loads((ROOT/'archive/design-records/mlb-game-empty-game-final-boundaries/evidence.json').read_bytes())
        play=copy.deepcopy(next(p for w in evidence['witnesses'] if w['gamePk']=='823134'
            for p in w['plays'] if p.get('atBatIndex',p['about']['atBatIndex'])==48))
        play['atBatIndex']=48
        members=[dict(atBatIndex='48',runnerIndex=str(i),runnerId=str(r['details']['runner']['id']),
                      lifetimeKey='runner-'+str(r['details']['runner']['id']))
                 for i,r in enumerate(play['runners']) if r['movement'].get('start') is not None]
        history=dict(sourceConsistency='consistent',episodeMembership=members)
        self.assertEqual([r['runnerIndex'] for r in C.defensive_indifference_evidence(play,history)],['1'])
        for decision in ('H11','F6H'):
            bounded=dict(history,selectionDependencies=[dict(decision=decision,historyKeys=[m['lifetimeKey'] for m in members])])
            self.assertEqual(C.defensive_indifference_evidence(play,bounded),[])
        unrelated=dict(history,selectionDependencies=[dict(decision='H11',historyKeys=['other-runner'])])
        self.assertEqual(C.defensive_indifference_evidence(play,unrelated),C.defensive_indifference_evidence(play,history))

    def test_retrospective_inventory_limits_new_selection_to_six_exact_keys(self):
        path=ROOT/'sources/mlb-game/pipeline/history-repair-discovery.py'
        spec=importlib.util.spec_from_file_location('history_isolation_scope',path)
        discovery=importlib.util.module_from_spec(spec);spec.loader.exec_module(discovery)
        selection=path.with_name('history-selection-candidates.json')
        owner=SimpleNamespace(ROOT=ROOT,SELECTION=selection,
            MAPS=('PersonalRunnerProcessMap','PersonalRunnerIntervalMap','PersonalRunnerMembershipMap'),
            read=lambda p:json.loads(p.read_bytes()))
        contract=owner.read(selection);total=0
        for decision in ('H11','F6H'):
            for pk,row in contract['boundedSelectionReviews'][decision]['games'].items():
                scope=discovery.retained_execution_scope(owner,pk)
                self.assertEqual(scope['mapNames'],list(owner.MAPS));self.assertTrue(scope['retainedOnly'])
                keys=scope['historyKeys'];total+=len(keys)
                history=dict(histories=[dict(lifetimeKey=k) for k in keys+['unapproved']],
                    selectionDependencies=[dict(decision=decision,historyKeys=keys+['unapproved'])])
                selected,withheld=discovery.bounded_repair_histories(contract,pk,row['sourceSha256'],history,{'histories':[]})
                self.assertEqual(sorted(h['lifetimeKey'] for h in selected),keys)
                self.assertEqual(withheld,[dict(lifetimeKey='unapproved',decisions=[decision])])
                selected,_=discovery.bounded_repair_histories(contract,pk,'changed-source',history,{'histories':[]})
                self.assertEqual(selected,[])
        self.assertEqual(total,6)

    def test_h11_exact_three_candidates_preserve_withheld_half_and_membership(self):
        for pk in (823144,822842,823814):
            with self.subTest(game=pk):
                result,document,key = h11_case(pk)
                original = copy.deepcopy(result['withheldHistories'][0]['issues'])
                C.isolate_completed_histories_before_later_defects(result,document)
                self.assertEqual([h['lifetimeKey'] for h in result['histories']],[key])
                self.assertEqual(result['halves'][0]['status'],'withheld')
                self.assertEqual(result['withheldHistories'][0]['issues'],original)
                self.assertEqual(result['selectionDependencies'],[dict(decision='H11',historyKeys=[key])])
                self.assertEqual(len(result['episodeMembership']),len(result['histories'][0]['episodes']))
                memberships=copy.deepcopy(result['episodeMembership'])
                C.isolate_completed_histories_before_later_defects(result,document)
                self.assertEqual(result['episodeMembership'],memberships)
                self.assertEqual(len(result['histories']),1)

    def test_h11_does_not_hide_in_path_failure_unknown_review_or_unusable_bounds(self):
        for fault in ('in-path','out-disagreement','unknown-review','pa-review','overlap','missing-clock',
                      'duplicate-anchor','source-inconsistent','not-home-entry'):
            with self.subTest(fault=fault):
                result,document,_ = h11_case(823814)
                half=result['withheldHistories'][0];candidate=half['completedCandidates'][0]
                later=document['liveData']['plays']['allPlays'][-1]
                reviewed=next(e for e in later['playEvents'] if e['index']==3)
                if fault=='in-path':half['issues'][0]['atBatIndex']=25
                elif fault=='out-disagreement':half['issues'].append(dict(code='POST_PA_OUT_COUNT_MISMATCH',atBatIndex=29))
                elif fault=='unknown-review':reviewed['actionPlayId']='missing'
                elif fault=='pa-review':later['reviewDetails']=dict(inProgress=False,isOverturned=True)
                elif fault=='overlap':reviewed['startTime']=candidate['earliestStartBound']
                elif fault=='missing-clock':reviewed.pop('endTime')
                elif fault=='duplicate-anchor':later['playEvents'].append(copy.deepcopy(document['liveData']['plays']['allPlays'][0]['playEvents'][0]))
                elif fault=='source-inconsistent':result['sourceConsistency']='inconsistent'
                else:document['liveData']['plays']['allPlays'][0]['runners'][0]['movement']['start']='2B'
                C.isolate_completed_histories_before_later_defects(result,document)
                self.assertEqual(result['histories'],[])
        result,document,_=h11_case(823144)
        result['withheldHistories'][0]['issues']=[dict(code='UNSUPPORTED_THIRD_OUT_ANCHOR')]
        C.isolate_completed_histories_before_later_defects(result,document)
        self.assertEqual(result['histories'],[])

    def test_f6_history_reuses_exact_event_and_preserves_other_error_refusals(self):
        document=copy.deepcopy(F6['document'])
        with patch.object(C,'counted_foul_running_prefix',return_value=None):
            before=f6_history(document)
        self.assertEqual(before['histories'],[])
        self.assertIn('UNSUPPORTED_EVENT_EFFECT:error',{i['code'] for i in before['halves'][0]['issues']})
        after=f6_history(document)
        self.assertEqual(sorted(h['lifetimeKey'] for h in after['histories']),F6['expectedHistoryKeys'])
        self.assertEqual(len(after['episodeMembership']),6)
        self.assertEqual(after['halves'][0]['status'],'reconciled')
        self.assertEqual(after['selectionDependencies'],[dict(decision='F6H',historyKeys=F6['expectedHistoryKeys'])])
        self.assertEqual(document,F6['document'])
        for fault in ('association','runner','count','scoring','review'):
            changed=copy.deepcopy(document)
            play=next(p for p in changed['liveData']['plays']['allPlays'] if p['atBatIndex']==20)
            event=play['playEvents'][2]
            if fault=='association':event['actionPlayId']='missing'
            elif fault=='runner':event['player']['id']+=1
            elif fault=='count':event['count']['balls']+=1
            elif fault=='scoring':
                play['runners'][0]['movement']['end']='score'
                play['runners'][0]['details']['isScoringEvent']=True
            else:event['reviewDetails']=dict(inProgress=True,isOverturned=False)
            result=f6_history(changed)
            self.assertEqual(result['histories'],[],fault)
            self.assertFalse(any(d['decision']=='F6H' for d in result.get('selectionDependencies',[])),fault)
        self.assertEqual(f6_history(document,consistent=False)['histories'],[])


if __name__=='__main__':unittest.main()
