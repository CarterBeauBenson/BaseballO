"""Focused accepted H6-H10 selector and identity-preservation regressions."""
import copy
import importlib.util
import json
import unittest
from unittest.mock import patch
from pathlib import Path

from test_runner_structural_patterns import CONTEXT as C, ROOT

CASES = json.loads((Path(__file__).parent/'fixtures/history-completion-cases.json').read_text())['cases']

def doc(pk):return copy.deepcopy(CASES[str(pk)])
def play(pk):return doc(pk)['liveData']['plays']['allPlays'][-1]
def module(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'sources/mlb-game/pipeline'/name)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

class HistoryCompletion(unittest.TestCase):
    def test_walkoff_keeps_prior_tying_run_but_not_unexplained_score(self):
        d=doc(822805);p=d['liveData']['plays']['allPlays'][-1]
        self.assertTrue(C.supported_walkoff_boundary(d,p))
        earlier_index=next(r['details']['playIndex'] for r in p['runners'] if r['details'].get('isScoringEvent') and r['details']['playIndex']!=p['playEvents'][-1]['index'])
        earlier=next(e for e in p['playEvents'] if e['index']==earlier_index)
        earlier['details']['homeScore']+=1
        self.assertIsNone(C.supported_walkoff_boundary(d,p))

    def test_no_pitch_award_overlap_needs_independent_pitch_association(self):
        p=play(824213);a,b=p['playEvents'][1],p['playEvents'][-1]
        self.assertTrue(C.reconciled_action_award_overlap(p,a,b))
        a['actionPlayId']='missing';self.assertFalse(C.reconciled_action_award_overlap(p,a,b))

    def test_final_review_families_preserve_only_completed_dispositions(self):
        for pk in (823071,823331,824507):
            with self.subTest(game=pk):
                p=play(pk);before=copy.deepcopy(p)
                result=C.accounted_runner_history_reviews(p)
                self.assertEqual(result['issues'],[]);self.assertEqual(p,before)
                self.assertIn('H8',[r.get('selectionDecision') for r in
                    [*result['events'].values(),result.get('accountedFieldReview',{})]])
                review=next((e['reviewDetails'] for e in p['playEvents'] if e.get('reviewDetails')),p.get('reviewDetails'))
                review['inProgress']=True
                self.assertTrue(C.accounted_runner_history_reviews(p)['issues'])

    def test_walk_entry_uses_ball_four_association_not_pickoff_identity(self):
        for pk in (822732,823144):
            p=play(pk);e=p['playEvents'][-1]
            selected=C.catcher_walk_entry(p,e)
            self.assertIsNotNone(selected)
            self.assertEqual(selected['associationId'],e['actionPlayId'])
            e['actionPlayId']='missing';self.assertIsNone(C.catcher_walk_entry(p,e))

    def test_catcher_home_out_and_replacement_overlap_keep_exact_state(self):
        p=play(824071);e=p['playEvents'][-1]
        self.assertEqual(C.catcher_pickoff_boundary_kind(p,e),'pickoff_caught_stealing_home')
        next(r for r in p['runners'] if r['movement'].get('outBase')=='4B')['movement']['outBase']='3B'
        self.assertIsNone(C.catcher_pickoff_boundary_kind(p,e))
        p=play(823569)
        a=next(e for e in p['playEvents'] if e.get('details',{}).get('eventType')=='passed_ball')
        r=next(e for e in p['playEvents'] if e.get('position',{}).get('abbreviation')=='PR')
        active={str(r['replacedPlayer']['id']):{'base':'2B'}}
        self.assertTrue(C.reconciled_movement_replacement_overlap(p,a,r,active))
        active[str(r['replacedPlayer']['id'])]['base']='1B'
        self.assertFalse(C.reconciled_movement_replacement_overlap(p,a,r,active))

    def test_duplicate_observations_preserve_two_records_one_episode(self):
        p=play(824327);original=copy.deepcopy(p)
        self.assertEqual(C.canonical_runner_observations(p),{1:0})
        rows=C.runner_episode_evidence(p,'13')
        self.assertEqual([r['runnerIndex'] for r in rows['runnerEpisodes']],['0'])
        self.assertEqual([(r['recordIndex'],r['runnerIndex']) for r in rows['runnerEpisodeRecords']],[('0','0'),('1','0')])
        self.assertEqual(p,original)
        for field in ('person','destination','credit','review'):
            q=copy.deepcopy(p)
            if field=='person':q['runners'][1]['details']['runner']['id']+=1
            elif field=='destination':q['runners'][1]['movement']['end']='3B'
            elif field=='credit':q['runners'][1]['credits'][0]['credit']='f_assist'
            else:q['about']['hasReview']=True
            self.assertEqual(C.canonical_runner_observations(q),{},field)

    def test_identity_projection_keeps_original_provenance_and_rejects_outcome_changes(self):
        rr=module('runner-resolution-admission.py');b2=module('contact-continuation-admission.py')
        root='https://baseballontology.org/data/game/824327';pa=root+'/plate-appearance/13'
        def row(i):return dict(pa=pa,resolution=root+'/runner-resolution/reach/13/'+str(i),
            act=root+'/runner-act/movement/13/'+str(i),episode=root+'/runner-episode/13/'+str(i),player='player',outcome='SafeProcess')
        old=dict(gamePk='824327',game=root,sourceSha256='original',resolutions=[row(0),row(1)],issues=['unchanged'])
        now=dict(gamePk='824327',game=root,sourceSha256='new',resolutions=[row(0)],runnerObservationGroups=[dict(pa=pa,canonicalRunnerIndex=0,runnerIndexes=[0,1])])
        projected=rr.project_identity_correction(old,now,[13])
        self.assertEqual(projected['sourceSha256'],'original');self.assertEqual(projected['issues'],['unchanged'])
        self.assertEqual(projected['resolutions'],[row(0)])
        now['resolutions'][0]['outcome']='OutProcess'
        with self.assertRaises(ValueError):rr.project_identity_correction(old,now,[13])
        p=play(824327);links=C.batted_runner_resolution_links(p,'13',{})
        prior=dict(gamePk='824327',sourceSha256='original',plays=[])
        current=dict(gamePk='824327',plays=[dict(atBatIndex='13',playId=p['playEvents'][-1]['playId'],links=links,memberships=[],runnerObservationAliases={'1':'0'})])
        projected=b2.project_identity_correction(prior,current,[13])
        self.assertEqual(projected['sourceSha256'],'original');self.assertEqual(projected['plays'][0]['links'],links)

    def test_unmeasured_entry_keeps_identity_without_bad_measurement(self):
        entry=dict(playId='entry',startTime='2026-04-08T21:52:44Z',endTime='2026-04-08T21:52:35Z')
        end=dict(playId='end',startTime='2026-04-08T21:56:00Z',endTime='2026-04-08T21:56:01Z')
        candidate=dict(lifetimeKey='stable',entryAnchor='entry',terminationAnchor='end',terminal='stranded',
            earliestStartBound=entry['startTime'],latestEndBound=end['endTime'],episodes=[{'atBatIndex':'49','runnerIndex':'1'}])
        d={'liveData':{'plays':{'allPlays':[{'playEvents':[entry,end]}]}}}
        result=dict(histories=[],episodeMembership=[],halves=[dict(inning=7,half='top')],
            withheldHistories=[dict(inning=7,half='top',issues=[dict(code='UNSUPPORTED_EVENT_TIME_ORDER',isolatedClockConflict=True)],completedCandidates=[candidate])])
        C.isolate_unmeasured_entry_histories(result,d)
        self.assertEqual(result['histories'][0]['lifetimeKey'],'stable')
        self.assertIsNone(result['histories'][0]['earliestStartBound'])
        self.assertEqual(candidate['earliestStartBound'],entry['startTime'])
        self.assertTrue(result['withheldHistories'][0]['issues'])
        result['histories']=[];end['playId']='different'
        C.isolate_unmeasured_entry_histories(result,d);self.assertEqual(result['histories'],[])

    def test_called_final_half_isolation_does_not_drop_unrelated_source_failures(self):
        d=dict(gameData={'status':dict(abstractGameState='Final',codedGameState='F',statusCode='FR')},
            liveData=dict(plays={'allPlays':[{'about':dict(inning=8,halfInning='bottom')},{'about':dict(inning=9,halfInning='top')}]},linescore={'innings':[dict(num=9)]}))
        source=dict(blockingIssues=[dict(code='INNING_RUN_TOTAL_MISMATCH',path='/liveData/linescore/innings/0/away',reported=None,observedScoringRows=0),
            dict(code='INCOMPLETE_SOURCE_PLAY',path='/liveData/plays/allPlays/1/about/isComplete')])
        self.assertEqual(C.called_final_half_source_isolation(d,source),(9,'top'))
        admission=module('runner-history-admission.py')
        history=dict(sourceIssues=source['blockingIssues'],sourceConsistency='inconsistent',
            halves=[{'status':'withheld'}],histories=[])
        with patch.object(admission.CONTEXT,'personal_runner_histories',return_value=history):
            census=admission.census(b'{"gamePk":1}','1')
        self.assertTrue(census['graphSourceReconciled'])
        self.assertFalse(census['sourceReconciled']);self.assertFalse(census['populationComplete'])
        source['blockingIssues'][-1]['path']='/liveData/plays/allPlays/0/about/isComplete'
        self.assertIsNone(C.called_final_half_source_isolation(d,source))

    def test_bounded_repairs_do_not_expand_historical_scope(self):
        d=module('history-repair-discovery.py')
        contract={'boundedSelectionReviews':{'H6':{'games':{'1':{'sourceSha256':'same','historyKeys':['approved']}}}}}
        histories=dict(histories=[{'lifetimeKey':k} for k in ('approved','new','existing','ordinary')],
            selectionDependencies=[dict(decision='H6',historyKeys=['approved','new','existing'])])
        selected,withheld=d.bounded_repair_histories(contract,'1','same',histories,{'histories':[{'lifetimeKey':'existing'}]})
        self.assertEqual([h['lifetimeKey'] for h in selected],['approved','existing','ordinary'])
        self.assertEqual(withheld,[dict(lifetimeKey='new',decisions=['H6'])])
        selected,_=d.bounded_repair_histories(contract,'2','same',histories,{'histories':[]})
        self.assertEqual(selected,[{'lifetimeKey':'ordinary'}])

if __name__=='__main__':unittest.main()
