"""K3 keeps terminal row identities and requires its reviewed corroboration."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('k3_context', ROOT/'scripts/pipeline/prepare-rml-context.py')
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)


def fixture():
    document = json.loads((ROOT/'data/raw/samples/2026-07-21/824895.json').read_bytes())
    return document, document['liveData']['plays']['allPlays'][22]


def steal_chain():
    document, play = fixture(); runner = play['runners'][1]
    safe = copy.deepcopy(runner)
    safe['movement'].update(start='1B', end='2B', outBase=None, isOut=False, outNumber=None)
    safe['details'].update(eventType='stolen_base_2b', movementReason='r_stolen_base_2b')
    safe['credits'] = []
    runner['movement'].update(start='2B', outBase='3B')
    runner['details'].update(eventType='caught_stealing_3b', movementReason='r_caught_stealing_3b')
    play['runners'].insert(1, safe)
    play['result']['description'] = (play['matchup']['batter']['fullName']+' strikes out swinging. '
        +runner['details']['runner']['fullName']+' steals (6) 2nd base.')
    return document, play


def earlier_pickoff():
    _, play = fixture(); first = play['playEvents'][0]
    for event in play['playEvents'][1:]:
        event['index'] += 1; event['count']['outs'] += 1
    for row in play['runners']:
        row['details']['playIndex'] += 1; row['movement']['outNumber'] += 1
    play['count']['outs'] += 1
    earlier = copy.deepcopy(play['runners'][1])
    earlier['details'].update(runner=dict(id=777777, fullName='Earlier Runner'), playIndex=1,
                              eventType='pickoff_2b', movementReason='r_pickoff_2b')
    earlier['movement'].update(start='2B', originBase='2B', outBase='2B', outNumber=1)
    play['runners'].insert(0, earlier)
    event = dict(index=1, type='action', isPitch=False, isBaseRunningPlay=True,
        actionPlayId=first['playId'], player=dict(id=777777), count=dict(first['count'], outs=1),
        details=dict(eventType='pickoff_2b', isOut=True, isScoringPlay=False, hasReview=False))
    play['playEvents'].insert(1, event)
    return play


class TerminalCompoundSelection(unittest.TestCase):
    def test_legacy_joined_result_keeps_other_safe_rows_and_existing_prefix_behavior(self):
        _, play = fixture(); expected = C.compound_double_play_parts(play)
        safe = copy.deepcopy(play['runners'][1]); safe['details']['runner']['id'] = 777777
        safe['movement'].update(isOut=False, start='2B', end='3B', outNumber=None, outBase=None)
        play['runners'].append(safe)
        self.assertEqual(C.compound_double_play_parts(play), expected)
        safe['details'].update(playIndex=0, eventType='other_advance')
        self.assertEqual(C.compound_double_play_parts(play), expected)

    def test_earlier_pickoff_is_separate_and_original_out_indexes_survive(self):
        play = earlier_pickoff(); before = copy.deepcopy(play)
        self.assertEqual([r['runnerIndex'] for r in C.compound_double_play_parts(play)], ['1', '2'])
        self.assertEqual(play, before)
        for fault in ('join', 'anchor', 'count', 'out-number', 'duplicate-event', 'unknown-prefix', 'later-row'):
            changed = copy.deepcopy(play)
            if fault=='join': changed['runners'][0]['details']['playIndex'] = 999
            elif fault=='anchor': changed['playEvents'][1]['actionPlayId'] = 'unknown'
            elif fault=='count': changed['playEvents'][1]['count']['outs'] = 0
            elif fault=='out-number': changed['runners'][0]['movement']['outNumber'] = 2
            elif fault=='duplicate-event': changed['playEvents'][1]['index'] = 0
            elif fault=='unknown-prefix': changed['runners'][0]['details']['eventType'] = 'unknown'
            else: changed['runners'][0]['details']['playIndex'] = changed['playEvents'][-1]['index']
            self.assertEqual(C.compound_double_play_parts(changed), [], fault)

    def test_pickoff_and_interference_wording_still_require_matching_terminal_evidence(self):
        _, play = fixture(); batter = play['matchup']['batter']['fullName']; row = play['runners'][1]
        name = row['details']['runner']['fullName']
        row['details']['eventType'] = 'pickoff_1b'; row['movement']['outBase'] = '1B'
        play['result']['description'] = batter+' strikes out swinging and '+name+' was picked off 1st, catcher to first baseman.'
        self.assertEqual(len(C.compound_double_play_parts(play)), 2)
        row['movement']['outBase'] = '3B'
        self.assertEqual(C.compound_double_play_parts(play), [])
        _, play = fixture(); row = play['runners'][1]; row['details']['eventType'] = 'strikeout_double_play'
        play['result']['description'] = batter+' strikes out swinging, catcher Drake Baldwin. '+name+' out at 2nd. '+batter+' out on batter interference.'
        self.assertEqual(len(C.compound_double_play_parts(play)), 2)
        play['result']['description'] = play['result']['description'].replace('out at 2nd', 'out at 3rd')
        self.assertEqual(C.compound_double_play_parts(play), [])

    def test_sacrifice_keeps_prior_steals_separate_from_terminal_outs_and_run(self):
        from test_empty_game_final_boundaries import play as reviewed_play
        play = reviewed_play(824622, 54)
        terminal_rows = copy.deepcopy(play['runners']); terminal = play['playEvents'][-1]
        before = terminal['count']['outs']
        # Add an earlier, independently anchored steal whose endpoint is the
        # scoring runner's actual terminal origin. The terminal run is retained.
        runner = next(r for r in terminal_rows if r['movement']['end']=='score')
        origin = runner['movement']['start']; start = {'3B':'2B', '2B':'1B'}[origin]
        earlier = copy.deepcopy(runner); earlier['credits'] = []
        earlier['movement'].update(start=start, end=origin, isOut=False, outBase=None, outNumber=None)
        earlier['details'].update(playIndex=1, eventType='stolen_base_'+origin.lower(), isScoringEvent=False, rbi=False)
        prefix = [dict(index=0, type='pitch', isPitch=True, playId='earlier-pitch',
                       count=dict(balls=0,strikes=0,outs=before), details=dict(isInPlay=False)),
            dict(index=1, type='action', isPitch=False, isBaseRunningPlay=True, actionPlayId='earlier-pitch',
                 player=dict(id=runner['details']['runner']['id']), count=dict(balls=0,strikes=0,outs=before),
                 details=dict(eventType=earlier['details']['eventType'], isOut=False, isScoringPlay=False,hasReview=False))]
        for event in play['playEvents']: event['index'] += 2
        for row in terminal_rows: row['details']['playIndex'] += 2
        play['playEvents'] = prefix+play['playEvents']; play['runners'] = [earlier]+terminal_rows
        self.assertEqual([r['runnerIndex'] for r in C.compound_double_play_parts(play)], ['1', '2'])
        earlier['movement']['end'] = start
        self.assertEqual(C.compound_double_play_parts(play), [])

    def test_k3b_requires_the_existing_complete_history_not_only_event_and_out_totals(self):
        document, play = steal_chain(); before = copy.deepcopy(document)
        self.assertEqual([r['runnerIndex'] for r in C.compound_double_play_parts(play, document=document)], ['0', '2'])
        self.assertEqual(document, before)
        self.assertEqual(C.compound_double_play_parts(play), [])
        history = C.personal_runner_histories(json.dumps(document).encode())
        document[C.CONTEXT_KEY] = dict(runnerHistoryReconciliation=history)
        self.assertEqual([r['runnerIndex'] for r in C.compound_double_play_parts(play, document=document)], ['0', '2'])
        for fault in ('withheld-half','missing-history','duplicate-chain','wrong-anchor','unknown-entry','narrative','terminal-out','safe-step'):
            changed = copy.deepcopy(document); current = changed['liveData']['plays']['allPlays'][22]
            h = changed[C.CONTEXT_KEY]['runnerHistoryReconciliation']
            item = next(v for v in h['histories'] if v['runnerId']=='630105'
                        and v['terminationAnchor']==current['playEvents'][-1]['playId'])
            if fault=='withheld-half':
                next(v for v in h['halves'] if v['inning']==3 and v['half']=='top')['status']='withheld'
            elif fault=='missing-history': h['histories'].remove(item)
            elif fault=='duplicate-chain': item['episodes'].append(copy.deepcopy(item['episodes'][-1]))
            elif fault=='wrong-anchor': item['terminationAnchor']='another-event'
            elif fault=='unknown-entry': item['episodes']=item['episodes'][-2:]
            elif fault=='narrative': current['result']['description'] += ' He remained safely at second.'
            elif fault=='terminal-out': current['runners'][2]['movement']['outNumber']=3
            else: current['runners'][1]['movement']['end']='3B'
            self.assertEqual(C.compound_double_play_parts(current, document=changed), [], fault)


if __name__ == '__main__': unittest.main()
