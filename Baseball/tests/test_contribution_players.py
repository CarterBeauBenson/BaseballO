"""Accepted contribution arithmetic, complete denominators and fail-closed scope."""
import copy
import unittest
from fractions import Fraction

from test_metric_suite_serving import M,G1
from test_batting_progress_players import PROOF,SCOPE

GAME='https://baseballontology.org/data/game/101'
BATTER='https://baseballontology.org/data/player/1'
RUNNER='https://baseballontology.org/data/player/2'
BASE='https://baseballontology.org/'


def fixture(outs=2, runner_base=3, contact=False):
    pa=GAME+'/plate-appearance/0'
    rows=[dict(kind='plate_appearance',graph=G1,game=GAME,entity=pa,player=BATTER,
        paHalf=GAME+'/half',paInterval=pa+'/interval',paStartInstant=pa+'/start',paOutsBefore=str(outs),
        recognizedBattingResult='true',paResultType=BASE+('BattedBallOutProcess' if contact else 'StrikeoutProcess'))]
    if runner_base:
        rows.append(dict(kind='runner_location',graph=G1,game=GAME,entity=pa+'/stasis',stasis=pa+'/stasis',
            runner=RUNNER,plateAppearance=pa,occupiedBase=GAME+'/base/'+str(runner_base),occupiedBaseCode=str(runner_base)+'B',
            baseSite=GAME+'/site/'+str(runner_base),stasisInterval=pa+'/stasis/interval',
            stasisFirstInstant=pa+'/start',paFirstInstant=pa+'/start',paInterval=pa+'/interval'))
    row=dict(kind='runner_movement',graph=G1,game=GAME,entity=pa+'/out',resolution=pa+'/out',plateAppearance=pa,
        runner=BATTER,batter=BATTER,act=pa+'/running',episode=pa+'/episode',record=pa+'/record',metricOrigin='0',
        hasSafeType='false',hasOutType='true',hasRunType='false')
    if contact:row['contactPlay']=pa+'/contact'
    rows.append(row)
    return rows


def inputs(rows,**changes):
    args=dict(graph=G1,batting_admission=PROOF,runner_resolution_admission=PROOF,runner_boundary_admission=PROOF)
    args.update(changes)
    return M.contribution_game_inputs(rows,**args)


def qualification(result):
    return dict(officialPlateAppearanceCreditVerified=True,teamGameExposureVerified=True,
        expectedObservations=[{k:p[k] for k in ('graph','plateAppearance','player')} for p in result['plateAppearances']],
        participation=[dict(player=BATTER,plateAppearances=len(result['plateAppearances']),teamGameExposure=[dict(game=GAME,team='team')])])


class ContributionPlayers(unittest.TestCase):
    def test_uncaught_strike_entry_zero_uses_shared_score_and_opening_state(self):
        # 822839/60: an admitted safe entry on a wild pitch gives no batting
        # progress or out. The independent runner's numeric weight is unset.
        rows=fixture(outs=1,runner_base=None);pa=rows[0]['entity']
        entry=rows[-1]
        entry.update(hasSafeType='true',hasOutType='false',destinationCode='1B',
            destinationBase=GAME+'/base/1',safeJudgment=pa+'/safe-judgment',safeDecision=pa+'/safe-decision',
            independentRunningProcess=pa+'/wild-pitch',independentRunningJudgment=pa+'/wild-pitch-judgment',
            independentRunningDecision=pa+'/wild-pitch-decision',
            independentRunningType=BASE+'WildPitchProcess')
        for kind in ('WildPitchProcess','PassedBallProcess'):
            entry['independentRunningType']=BASE+kind
            result=inputs(rows);self.assertTrue(result['complete'],result)
            item,=result['plateAppearances']
            self.assertEqual(item['score']['value'],M.exact(0))
            self.assertTrue(all(value==M.exact(0) for value in item['score']['components'].values()))
            self.assertEqual(item['participants'],[dict(participant=BATTER,start=0,end=1,terminal='safe',
                creditProgress=False,creditedDistance=0,creditOut=False,attributed=False)])
            self.assertEqual(item['comparisonState']['boundary'],'plate-appearance-start')
            self.assertEqual(item['comparisonState']['occupiedBases'],[])
            self.assertEqual(item['comparisonState']['outs'],1)
            self.assertIsNone(item['immediateConsequenceState'])
            self.assertEqual(item['independentPositive'],[])
            self.assertEqual(item['unattributedNonbattingEpisodes'],[entry['episode']])
            self.assertIsNone(M.independent_running_act(entry))
            self.assertEqual(M.contribution_players('tfs',[result],qualification=qualification(result),
                date_scope=SCOPE)['playerResults'][0]['aggregate']['sum'],M.exact(0))
            ranked=M.paq_a_population([
                dict(key='entry',score=item['score']['value'],comparisonState=item['comparisonState'],referencePopulation='2026'),
                dict(key='peer',score=M.exact(1),comparisonState=item['comparisonState'],referencePopulation='2026')],
                complete_population=True)
            self.assertEqual(ranked['entry']['value'],M.exact(0))
        for field in ('independentRunningDecision','safeDecision','record'):
            changed=copy.deepcopy(rows);changed[-1].pop(field)
            self.assertFalse(inputs(changed)['complete'],field)
        for changes in (dict(independentRunningType='unknown'),dict(rbiPlayer=BATTER),dict(contactPlay='contact')):
            changed=copy.deepcopy(rows);changed[-1].update(changes)
            self.assertIsNone(M.uncaught_strike_batting_zero(changed[:1],changed[1:]))
            if 'contactPlay' not in changes:self.assertFalse(inputs(changed)['complete'],changes)
        for missing in ('batting_admission','runner_resolution_admission','runner_boundary_admission'):
            self.assertFalse(inputs(rows,**{missing:{}})['complete'],missing)
        ambiguous=copy.deepcopy(rows);ambiguous.append(dict(rows[0],player=RUNNER))
        self.assertFalse(inputs(ambiguous)['complete'])
        missing_state=copy.deepcopy(rows);missing_state[0].pop('paOutsBefore')
        self.assertFalse(inputs(missing_state)['complete'])
        # A real strikeout Out retains its existing nonzero destruction.
        out=copy.deepcopy(rows);out[-1].update(hasSafeType='false',hasOutType='true')
        self.assertEqual(inputs(out)['plateAppearances'][0]['score']['value'],M.exact(Fraction(-1,4)))

    def test_placement_anchor_preserves_movement_conflicts_in_this_and_later_pas(self):
        rows=fixture(outs=2,runner_base=None);first=rows[0]['entity']
        later=[{key:value.replace(first,GAME+'/plate-appearance/1') if isinstance(value,str) else value
                for key,value in row.items()} for row in fixture(outs=0,runner_base=None)]
        later[0]['paHalf']=GAME+'/next-half'
        rows.extend(later)
        history=GAME+'/runner-trajectory/placed'
        rows.append(dict(kind='runner_placement',graph=G1,game=GAME,entity=history+'/judgment',
            player=RUNNER,trajectory=history,trajectoryHalf=rows[0]['paHalf'],
            trajectoryInterval=history+'/interval',placementDecision=history+'/decision',
            placementRule=BASE+'data/rule/2026/extra-inning-placement',
            placementBase=GAME+'/base/2',placementBaseCode='2B'))
        individual=dict(paBoundaries=dict(plateAppearances=[dict(plateAppearance=first,status='admitted',
            metricPlacementDecision='archive/design-records/metric-placement-boundary-anchor/review.json',
            metricPlacementHistories=[history])]))
        baseline=inputs(rows,player_admission=individual)
        self.assertTrue(baseline['complete'],baseline)
        self.assertEqual([M.fraction(pa['score']['value']) for pa in baseline['plateAppearances']],
                         [Fraction(-3,4),Fraction(-1,4)])
        for pa in (first,later[0]['entity']):
            with self.subTest(plateAppearance=pa):
                movement=next(r for r in rows if r['kind']=='runner_movement' and r['plateAppearance']==pa)
                changed=rows+[dict(movement,metricOrigin='1')]
                result=inputs(changed,player_admission=individual)
                self.assertFalse(result['complete'])
                withheld,=result['unresolvedPlateAppearances']
                self.assertEqual(withheld['plateAppearance'],pa)
                self.assertIn('CONFLICTING_SEGMENT_STATE',withheld['gaps'])
                self.assertEqual(inputs(list(reversed(changed)),player_admission=individual),result)

    def test_pqa1_uses_opening_state_without_inventing_independent_steal_timing(self):
        rows=fixture(outs=2,runner_base=1);pa=rows[0]['entity']
        rows.append(dict(rows[-1],runner=RUNNER,act='steal-act',independentStealAct='steal-act',
            entity='steal-safe',resolution='steal-safe',episode='steal-episode',record='steal-record',
            metricOrigin='1',originDesignation='origin',originBase=GAME+'/base/1',originCode='1B',
            originRecord='origin-record',hasOutType='false',hasSafeType='true',destinationCode='2B',
            destinationBase=GAME+'/base/2',safeJudgment='safe-judgment',safeDecision='safe-decision'))
        result=inputs(rows);self.assertTrue(result['complete'],result)
        item,=result['plateAppearances']
        self.assertEqual(item['comparisonState']['boundary'],'plate-appearance-start')
        self.assertEqual(item['comparisonState']['occupiedBases'],[1])
        self.assertEqual(item['comparisonState']['outs'],2)
        self.assertIsNone(item['immediateConsequenceState'])
        self.assertEqual(item['boundaryGaps'],['IMMEDIATE_CONSEQUENCE_STATE_UNRESOLVED'])
        self.assertEqual(item['score']['value'],M.exact(Fraction(-3,4)))
        self.assertEqual(item['independentPositive'],[dict(player=RUNNER,episode='steal-episode',act='steal-act',start=1,end=2)])
        entries=[dict(key='target',score=item['score']['value'],referencePopulation='2026',comparisonState=item['comparisonState']),
            dict(key='peer',score=M.exact(0),referencePopulation='2026',comparisonState=item['comparisonState'])]
        ranks=M.paq_a_population(entries,complete_population=True)
        self.assertEqual([ranks[k]['value'] for k in ('target','peer')],[M.exact(0),M.exact(100)])
        entries[0]['comparisonState']=dict(item['comparisonState'],boundary='immediately-before-batter-consequence')
        self.assertEqual(M.paq_a_population(entries,complete_population=True)['target']['gaps'],['PAQ_A_STATE'])
        rows[0].pop('paOutsBefore')
        self.assertFalse(inputs(rows)['complete'])  # An unknown opening state is not a zero-out state.

    def test_actual_end_erosion_does_not_require_positive_progress_ownership(self):
        for outs,expected in ((1,Fraction(1,2)),(2,Fraction(1))):
            rows=fixture(outs=outs,runner_base=2);pa=rows[0]['entity']
            rows.append(dict(rows[-1],runner=RUNNER,entity=pa+'/safe',resolution=pa+'/safe',
                act=pa+'/runner-act',episode=pa+'/runner-episode',metricOrigin='2',
                originDesignation=pa+'/origin',originBase=GAME+'/base/2',originCode='2B',
                originRecord=pa+'/runner-record',hasOutType='false',hasSafeType='true',
                destinationCode='3B',destinationBase=GAME+'/base/3',
                safeJudgment=pa+'/safe-judgment',safeDecision=pa+'/safe-decision'))
            result=inputs(rows)
            self.assertFalse(result['complete'])
            self.assertEqual(result['plateAppearances'],[])
            self.assertEqual(result['erosionPlateAppearances'],[dict(graph=G1,game=GAME,
                plateAppearance=pa,player=BATTER,erosion=M.exact(expected))])
            self.assertEqual(inputs(rows,runner_boundary_admission={})['erosionPlateAppearances'],[])
            rows[-1].pop('safeDecision')
            self.assertEqual(inputs(rows)['erosionPlateAppearances'],[])

    def test_direct_runner_out_occurrence_does_not_assert_a_missing_path_weight(self):
        rows=fixture(outs=1,runner_base=1,contact=True);pa=rows[0]['entity']
        safe=dict(rows[-1],runner=RUNNER,entity=pa+'/runner-safe',resolution=pa+'/runner-safe',
            act=pa+'/runner-act',episode=pa+'/runner-episode',metricOrigin='1',originDesignation=pa+'/origin',
            originBase=GAME+'/base/1',originCode='1B',originRecord=pa+'/record',hasOutType='false',hasSafeType='true',
            destinationCode='2B',destinationBase=GAME+'/base/2',safeJudgment='safe-judgment',safeDecision='safe-decision')
        out=dict(safe,entity=pa+'/runner-out',resolution=pa+'/runner-out',act=pa+'/later-act',episode=pa+'/later-episode',
            metricOrigin='2',originBase=GAME+'/base/2',originCode='2B',hasOutType='true',hasSafeType='false')
        rows.extend([safe,out])
        result=inputs(rows)
        self.assertFalse(result['complete'])
        self.assertEqual(result['runnerOutPlateAppearances'],[dict(graph=G1,game=GAME,
            plateAppearance=pa,player=BATTER,runnerOnBase=True,runnerOutOccurred=True)])
        out.pop('contactPlay');out['independentStealAct']=out['act']
        self.assertEqual(inputs(rows)['runnerOutPlateAppearances'],[])

    def test_batter_out_with_safe_runners_has_zero_runner_loss_despite_unknown_progress(self):
        rows=fixture(outs=1,runner_base=2);pa=rows[0]['entity']
        rows.append(dict(rows[-1],runner=RUNNER,entity=pa+'/safe',resolution=pa+'/safe',
            act=pa+'/runner-act',episode=pa+'/runner-episode',metricOrigin='2',
            originDesignation=pa+'/origin',originBase=GAME+'/base/2',originCode='2B',
            originRecord=pa+'/runner-record',hasOutType='false',hasSafeType='true',
            destinationCode='3B',destinationBase=GAME+'/base/3',
            safeJudgment=pa+'/safe-judgment',safeDecision=pa+'/safe-decision'))
        result=inputs(rows)
        self.assertFalse(result['complete'])  # Positive progress ownership remains unresolved.
        self.assertEqual(result['zeroOutPlateAppearances'],[])  # The batter really was out.
        self.assertEqual(result['runnerOutPlateAppearances'],[dict(graph=G1,game=GAME,
            plateAppearance=pa,player=BATTER,runnerOnBase=True,
            runnerOutOccurred=False,existingDestruction=M.exact(0))])
        for missing in ('runner_resolution_admission','runner_boundary_admission'):
            self.assertEqual(inputs(rows,**{missing:{}})['runnerOutPlateAppearances'],[])
        for change in (dict(hasOutType='true',hasSafeType='false'),dict(hasOutType='true'),
                       dict(hasSafeType='false',hasRunType='true')):
            changed=copy.deepcopy(rows);changed[-1].update(change)
            self.assertEqual(inputs(changed)['runnerOutPlateAppearances'],[])

    def test_complete_no_out_census_does_not_need_unknown_progress_or_boundaries(self):
        rows=fixture(outs=1,runner_base=2);pa=rows[0]['entity']
        rows[0]['paResultType']=BASE+'HitByPitchProcess'
        rows[-1].update(hasOutType='false',hasSafeType='true',destinationCode='1B',
            destinationBase=GAME+'/base/1',safeJudgment=pa+'/safe-judgment',safeDecision=pa+'/safe-decision')
        result=inputs(rows,runner_boundary_admission={'status':'withheld'})
        self.assertFalse(result['complete'])
        self.assertEqual(result['zeroOutPlateAppearances'],[pa])
        self.assertEqual(result['plateAppearances'],[])
        self.assertEqual(result['runnerOutPlateAppearances'],[])
        result=inputs(rows)
        self.assertFalse(result['complete'])  # The missing HBP award stays missing.
        self.assertEqual(result['runnerOutPlateAppearances'],[dict(graph=G1,game=GAME,
            plateAppearance=pa,player=BATTER,runnerOnBase=True,runnerOutOccurred=False,existingDestruction=M.exact(0))])
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            paResolutions=dict(plateAppearances=[dict(plateAppearance=pa,status='admitted')]))
        self.assertEqual(M.complete_no_out_turns(rows,{},individual),[pa])
        individual['paResolutions']['plateAppearances'][0].update(status='withheld',emptyGameStatus='admitted')
        self.assertEqual(M.complete_no_out_turns(rows,{},individual),[])
        rows[-1].update(hasOutType='true',hasSafeType='false')
        self.assertEqual(M.complete_no_out_turns(rows,PROOF,{}),[])

    def test_excluded_safe_result_needs_no_invented_batting_attribution(self):
        rows=fixture(outs=1,runner_base=2);pa=rows[0]['entity']
        rows[0]['paResultType']=BASE+'InterferenceProcess'
        rows[-1].update(hasOutType='false',hasSafeType='true',destinationCode='1B',
            destinationBase=GAME+'/base/1',safeJudgment=pa+'/safe-judgment',safeDecision=pa+'/safe-decision')
        result=inputs(rows)
        self.assertTrue(result['complete'],result)
        item,=result['plateAppearances']
        self.assertEqual(item['score']['value'],M.exact(0))
        self.assertEqual(item['existingRunnerOuts'],0)
        self.assertIsNone(item['immediateConsequenceState'])
        self.assertTrue(item['unattributedNonbattingEpisodes'])
        self.assertTrue(result['independentDamageComplete'])
        for metric in M.CONTRIBUTION_METRICS-{'empty-game-damage'}:
            score=M.contribution_players(metric,[result],qualification=qualification(result),date_scope=SCOPE)
            self.assertEqual(score['value'],M.exact(0),metric)
        # Neither a credited HBP with a missing award nor an unattributed out
        # can use this mathematical zero. Missing census proof still blocks.
        rows[0]['paResultType']=BASE+'HitByPitchProcess'
        self.assertFalse(inputs(rows)['complete'])
        rows[0]['paResultType']=BASE+'InterferenceProcess'
        self.assertFalse(inputs(rows,runner_resolution_admission={'status':'withheld'})['complete'])
        rows[-1].update(hasOutType='true',hasSafeType='false')
        self.assertFalse(inputs(rows)['complete'])

    def test_known_zero_does_not_supply_a_mixed_consequence_comparison_state(self):
        rows=fixture(outs=0,runner_base=2);pa=rows[0]['entity']
        rows[0]['paResultType']=BASE+'ErrorProcess'
        rows[-1].update(hasOutType='false',hasSafeType='true',destinationCode='1B',
            destinationBase=GAME+'/base/1',safeJudgment=pa+'/safe-judgment',safeDecision=pa+'/safe-decision',
            contactPlay=pa+'/first-contact')
        rows.append(dict(rows[-1],runner=RUNNER,act=pa+'/runner-act',episode=pa+'/runner-episode',
            entity=pa+'/runner-safe',resolution=pa+'/runner-safe',record=pa+'/runner-record',
            metricOrigin='2',originCode='2B',originBase=GAME+'/base/2',originRecord=pa+'/origin-record',
            originDesignation=pa+'/origin',destinationBase=GAME+'/base/3',destinationCode='3B',
            contactPlay=pa+'/second-contact'))
        result=inputs(rows);self.assertTrue(result['complete'],result)
        item,=result['plateAppearances']
        self.assertEqual(item['score']['value'],M.exact(0))
        self.assertIsNone(item['immediateConsequenceState'])

    def test_every_individually_admitted_pa_completes_the_game_inputs(self):
        rows=fixture();pa=rows[0]['entity'];expected=inputs(rows)
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            paBoundaries=dict(plateAppearances=[dict(plateAppearance=pa,status='admitted')]),
            paResolutions=dict(plateAppearances=[dict(plateAppearance=pa,status='admitted')]))
        args=dict(runner_boundary_admission=dict(status='withheld'),
            runner_resolution_admission=dict(status='withheld'),player_admission=individual)
        self.assertEqual(inputs(rows,**args),expected)
        individual['paBoundaries']['plateAppearances'][0]['status']='withheld'
        self.assertFalse(inputs(rows,**args)['complete'])

    def test_compound_strategy_comes_from_rdf_record_and_preserves_separate_damage(self):
        rows=fixture(outs=1,runner_base=1);pa=rows[0]['entity'];batter_out=rows[-1]
        result=rows[0];result.update(paResultType=BASE+'DoublePlayProcess',paResultRecord=pa+'/result-record',
            compoundOut=batter_out['resolution'],compoundDescription='Batter strikes out swinging and Runner caught stealing 2nd on a hit-and-run.')
        runner=dict(batter_out,runner=RUNNER,act=pa+'/runner-act',episode=pa+'/runner-episode',
            resolution=pa+'/runner-out',entity=pa+'/runner-out',metricOrigin='1',
            originDesignation=pa+'/origin',originBase=GAME+'/base/1',originCode='1B',originRecord=pa+'/origin-record',
            independentStealAct=pa+'/runner-act')
        rows.extend([runner,dict(result,compoundOut=runner['resolution'])])
        third=BASE+'data/player/3';rows.append(dict(rows[1],runner=third,occupiedBaseCode='3B',occupiedBase=GAME+'/base/3',
            stasis=pa+'/third-stasis',entity=pa+'/third-stasis',baseSite=GAME+'/site/3',stasisInterval=pa+'/third-stasis/interval'))
        item,=inputs(rows)['plateAppearances']
        self.assertEqual(M.fraction(item['score']['value']),Fraction(-19,12))
        self.assertEqual(item['independentRunningScores'],[])
        self.assertEqual(item['existingRunnerOuts'],1)
        for row in rows:
            if row['kind']=='plate_appearance':row['compoundDescription']=row['compoundDescription'].replace('hit-and-run','straight steal')
        item,=inputs(rows)['plateAppearances']
        self.assertEqual(M.fraction(item['score']['value']),Fraction(-3,4))
        self.assertEqual(M.fraction(item['independentRunningScores'][0]['damage']['value']),Fraction(5,6))
        self.assertEqual(item['existingRunnerOuts'],0)
        connection=__import__('sqlite3').connect(':memory:');self.addCleanup(connection.close)
        M.initialize_sql(connection);M.store_result(connection,G1,'tfs',pa,item['score'])
        self.assertEqual(M.read_results(connection,G1,'tfs'),[item['score']])
        for row in rows:
            if row['kind']=='plate_appearance':row['compoundDescription']='Batter strikes out swinging and Runner caught stealing 2nd.'
        self.assertEqual(inputs(rows)['plateAppearances'],[])
        for row in rows:
            if row['kind']=='plate_appearance':row['compoundDescription']='Batter strikes out swinging and Runner caught stealing 2nd, not on a hit-and-run.'
        self.assertEqual(inputs(rows)['plateAppearances'],[])

    def test_independent_pa_admission_preserves_scores_without_admitting_the_whole_game(self):
        rows=fixture();first=rows[0]['entity'];second=first.rsplit('/',1)[0]+'/1'
        more=[{k:v.replace(first,second).replace(BATTER,BASE+'data/player/3') for k,v in row.items()} for row in rows]
        expected=inputs(rows)['plateAppearances']
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            players=[dict(player=BATTER,status='admitted'),dict(player=BASE+'data/player/3',status='withheld')],
            paBoundaries=dict(plateAppearances=[dict(plateAppearance=first,status='admitted'),
                dict(plateAppearance=second,status='withheld')]))
        args=dict(batting_admission={'status':'withheld'},runner_boundary_admission={'status':'withheld'},player_admission=individual)
        result=inputs(rows+more,**args)
        self.assertEqual(result['plateAppearances'],expected)
        self.assertFalse(result['complete']);self.assertFalse(result['independentDamageComplete'])
        self.assertEqual(result['unresolvedPlateAppearances'],[dict(plateAppearance=second,
            gaps=['OFFICIAL_PA_POPULATION','COMPLETE_RUNNER_BOUNDARIES'])])
        self.assertEqual(inputs(rows+more,**args,runner_resolution_admission={'status':'withheld'})['plateAppearances'],[])
        individual['paResolutions']=dict(plateAppearances=[dict(plateAppearance=first,status='admitted'),
            dict(plateAppearance=second,status='withheld')])
        partial=inputs(rows+more,**args,runner_resolution_admission={'status':'withheld'})
        self.assertEqual(partial['plateAppearances'],expected)
        self.assertFalse(partial['complete']);self.assertFalse(partial['independentDamageComplete'])
        self.assertEqual(partial['unresolvedPlateAppearances'],[dict(plateAppearance=second,
            gaps=['OFFICIAL_PA_POPULATION','COMPLETE_RUNNER_BOUNDARIES','COMPLETE_RUNNER_RESOLUTION_POPULATION'])])
        # Without the optional individual proof, the established full-game
        # entry point still withholds every contribution and any unknown zero.
        self.assertEqual(inputs(rows,batting_admission={'status':'withheld'}),dict(complete=False,
            plateAppearances=[],unresolvedPlateAppearances=[],zeroOutPlateAppearances=[],runnerOutPlateAppearances=[],erosionPlateAppearances=[],
            gaps=['OFFICIAL_PA_POPULATION']))

    def test_multiple_noncontact_advances_preserve_ends_without_batter_credit(self):
        for mode in ('independent','excluded','award'):
            rows=fixture(outs=0,runner_base=1,contact=mode=='excluded');pa=rows[0]['entity']
            rows[0]['paResultType']=BASE+('FieldersChoiceProcess' if mode=='excluded' else 'WalkProcess')
            batter=rows[-1];batter.update(hasOutType='false',hasSafeType='true',destinationBase=GAME+'/base/1',
                destinationCode='1B',safeJudgment='batter-safe',safeDecision='batter-decision')
            if mode!='excluded':batter.update(award=pa+'/result',awardRule='walk-rule')
            whole=GAME+'/runner-trajectory/runner';interval=whole+'/interval';segments=[]
            for index in (1,2):
                step=dict(batter,runner=RUNNER,act=f'act-{index}',episode=f'episode-{index}',
                    resolution=f'safe-{index}',entity=f'safe-{index}',originDesignation=f'origin-{index}',
                    originBase=GAME+'/base/'+str(index),originCode=str(index)+'B',
                    destinationBase=GAME+'/base/'+str(index+1),destinationCode=str(index+1)+'B',
                    trajectory=whole,trajectoryHalf=GAME+'/half',trajectoryInterval=interval)
                for key in ('contactPlay','award','awardRule'):step.pop(key,None)
                if mode=='independent':step.update(independentRunningProcess=f'process-{index}',
                    independentRunningJudgment=f'judgment-{index}',independentRunningDecision=f'decision-{index}',
                    independentRunningType=BASE+('PassedBallProcess' if index==1 else 'WildPitchProcess'))
                segments.append(step);rows.append(step)
                rows.append(dict(kind='runner_history',graph=G1,game=GAME,entity=whole,trajectory=whole,player=RUNNER,
                    trajectoryHalf=GAME+'/half',trajectoryInterval=interval,episode=step['episode']))
            args={'runner_boundary_admission':dict(PROOF,awardAttributionComplete=True)} if mode=='award' else {}
            result=inputs(rows,**args);self.assertTrue(result['complete'],result)
            item,=result['plateAppearances'];self.assertEqual(item['score']['value'],M.exact(0 if mode=='excluded' else Fraction(1,4)))
            runner,=[r for r in item['participants'] if r['participant']==RUNNER]
            self.assertEqual((runner['start'],runner['end'],runner['creditProgress']),(1,3,False))
            self.assertIsNone(item['immediateConsequenceState'])
            self.assertEqual(len(item['independentPositive']),2 if mode=='independent' else 0)
            self.assertEqual(inputs(list(reversed(rows)),**args),result)
            self.assertFalse(inputs(rows[:-1],**args)['complete'])
            segments[1]['originCode']='1B'
            self.assertFalse(inputs(rows,**args)['complete'])  # Branch/duplicate origin.
            segments[1]['originCode']='2B';segments[1].update(hasSafeType='false',hasOutType='true')
            self.assertFalse(inputs(rows,**args)['complete'])  # Unknown out ownership stays blocked.

    def test_complete_award_inventory_separates_an_unrelated_safe_advance(self):
        rows=fixture(outs=1,runner_base=1,contact=False);pa=rows[0]['entity']
        rows[0]['paResultType']=BASE+'WalkProcess'
        batter=rows[-1];batter.update(hasOutType='false',hasSafeType='true',destinationBase=GAME+'/base/1',
            destinationCode='1B',safeJudgment='batter-safe',safeDecision='batter-decision',award=pa+'/result',awardRule='walk-rule')
        runner=dict(batter,runner=RUNNER,act='runner-act',episode='runner-episode',resolution='runner-safe',entity='runner-safe',
            originDesignation='origin',originBase=GAME+'/base/1',originCode='1B',destinationBase=GAME+'/base/2',destinationCode='2B')
        for key in ('award','awardRule'):runner.pop(key)
        rows.append(runner)
        self.assertFalse(inputs(rows)['complete'])  # Mere missing causation is insufficient.
        result=inputs(rows,runner_boundary_admission=dict(PROOF,awardAttributionComplete=True))
        self.assertTrue(result['complete'],result)
        item,=result['plateAppearances']
        self.assertEqual(M.fraction(item['score']['value']),Fraction(1,4))
        self.assertTrue(item['runnerOnBase'])
        self.assertIsNone(item['immediateConsequenceState'])  # Do not invent the movement's time relative to the walk.
        self.assertTrue(result['independentDamageComplete'])  # A complete no-out census establishes zero damage.
        q=qualification(result)
        reach=M.contribution_players('offensive-reach',[result],qualification=q,date_scope=SCOPE)
        self.assertEqual(M.fraction(reach['value']),1)
        help_score=M.contribution_players('hidden-help-rate',[result],qualification=q,date_scope=SCOPE)
        self.assertTrue(help_score['playerPopulationComplete'])
        self.assertEqual(help_score['gaps'],['EMPTY_DENOMINATOR'])

    def test_error_fc_exclusion_does_not_demand_positive_credit_attribution(self):
        rows=fixture(outs=0,runner_base=3,contact=True);pa=rows[0]['entity']
        rows[0]['paResultType']=BASE+'FieldersChoiceProcess'
        batter=rows[-1];batter.update(hasOutType='false',hasSafeType='true',destinationBase=GAME+'/base/1',
            destinationCode='1B',safeJudgment='batter-safe',safeDecision='batter-decision')
        runner=dict(batter,runner=RUNNER,act='runner-act',episode='runner-episode',resolution='runner-score',entity='runner-score',
            originDesignation='origin',originBase=GAME+'/base/3',originCode='3B',hasSafeType='false',hasRunType='true')
        for key in ('contactPlay','destinationBase','destinationCode','safeJudgment','safeDecision'):runner.pop(key)
        rows.append(runner)
        result=inputs(rows);self.assertTrue(result['complete'],result)
        self.assertEqual(result['plateAppearances'][0]['score']['value'],M.exact(0))
        for metric in ('offensive-reach','hidden-help-rate'):
            score=M.contribution_players(metric,[result],qualification=qualification(result),date_scope=SCOPE)
            self.assertTrue(score['playerPopulationComplete'])
            self.assertEqual(score['value'],M.exact(0))
        rows[0]['paResultType']=BASE+'SingleProcess'
        self.assertFalse(inputs(rows)['complete'])  # Exclusion never leaks to a credited hit.

    def test_steal_prefix_stays_separate_and_contact_starts_at_second(self):
        rows=fixture(outs=1,runner_base=1,contact=True);pa=rows[0]['entity']
        rows[0]['paResultType']=BASE+'SingleProcess'
        batter=rows[-1];batter.update(hasOutType='false',hasSafeType='true',destinationBase=GAME+'/base/1',
            destinationCode='1B',safeJudgment='batter-safe',safeDecision='batter-decision')
        whole=GAME+'/runner-trajectory/runner';interval=whole+'/interval'
        first=dict(batter,runner=RUNNER,act='steal-act',episode='steal-episode',resolution='steal-safe',entity='steal-safe',
            originDesignation='origin-1',originBase=GAME+'/base/1',originCode='1B',destinationBase=GAME+'/base/2',
            destinationCode='2B',independentStealAct='steal-act',trajectory=whole,trajectoryHalf=GAME+'/half',trajectoryInterval=interval)
        first.pop('contactPlay')
        last=dict(first,act='contact-act',episode='contact-episode',resolution='score',entity='score',originDesignation='origin-2',
            originBase=GAME+'/base/2',originCode='2B',hasSafeType='false',hasRunType='true',contactPlay=batter['contactPlay'])
        for key in ('independentStealAct','destinationBase','destinationCode','safeJudgment','safeDecision'):last.pop(key)
        rows.extend([first,last])
        for episode in ('steal-episode','contact-episode'):
            rows.append(dict(kind='runner_history',graph=G1,game=GAME,entity=whole,trajectory=whole,player=RUNNER,
                trajectoryHalf=GAME+'/half',trajectoryInterval=interval,episode=episode))
        result=inputs(rows);self.assertTrue(result['complete'],result)
        item,=result['plateAppearances']
        self.assertEqual(M.fraction(item['score']['value']),Fraction(5,4))
        self.assertEqual(item['immediateConsequenceState']['occupiedBases'],[2])
        self.assertEqual(item['comparisonState']['occupiedBases'],[1])
        self.assertEqual(item['independentPositive'],[dict(player=RUNNER,episode='steal-episode',act='steal-act',start=1,end=2)])
        self.assertEqual(inputs(list(reversed(rows))),result)
        self.assertFalse(inputs(rows[:-1])['complete'])
        last['originCode']='3B'
        self.assertFalse(inputs(rows)['complete'])
        # Three segments: independent 1B->2B, contact 2B->3B->home.
        # Progress and contribution must separate the same accepted prefix.
        middle=dict(last,act='middle-act',episode='middle-episode',resolution='middle-safe',entity='middle-safe',
            originCode='2B',originBase=GAME+'/base/2',hasSafeType='true',hasRunType='false',
            destinationBase=GAME+'/base/3',destinationCode='3B',safeJudgment='middle-judgment',safeDecision='middle-decision')
        last['originBase']=GAME+'/base/3'
        history=dict(rows[-1],episode='middle-episode')
        rows.extend([middle,history])
        for mechanism in ('steal','WildPitchProcess','PassedBallProcess'):
            if mechanism!='steal':
                first.pop('independentStealAct',None)
                first.update(independentRunningType=BASE+mechanism,independentRunningProcess='independent-process',
                    independentRunningJudgment='independent-judgment',independentRunningDecision='independent-decision')
            for out in (False,True):
                last.update(hasOutType=str(out).lower(),hasRunType=str(not out).lower())
                progress=M.batting_progress_evidence(rows)
                self.assertEqual(progress['unresolvedPlateAppearances'],[],progress)
                observed,=progress['plateAppearances']
                self.assertEqual(observed['otherPositivePlayers'],[] if out else [RUNNER])
                self.assertEqual([r['episode'] for r in observed['independentPositive']],['steal-episode'])
                self.assertEqual(M.batting_progress_evidence(list(reversed(rows))),progress)
                self.assertTrue(M.batting_progress_evidence(rows[:-1])['unresolvedPlateAppearances'])

    def test_error_after_independent_advance_keeps_actual_state_and_zero_error_credit(self):
        for contact_out in (False,True):
            with self.subTest(contact_out=contact_out):
                rows=fixture(outs=1,runner_base=1,contact=contact_out);pa=rows[0]['entity']
                whole=GAME+'/runner-trajectory/runner';interval=whole+'/interval'
                steal=dict(rows[-1],runner=RUNNER,act='steal-act',episode='steal-episode',
                    resolution='steal-safe',entity='steal-safe',metricOrigin='1',originDesignation='origin-1',
                    originBase=GAME+'/base/1',originCode='1B',destinationBase=GAME+'/base/2',destinationCode='2B',
                    hasOutType='false',hasSafeType='true',safeJudgment='steal-judgment',safeDecision='steal-decision',
                    independentStealAct='steal-act',trajectory=whole,trajectoryHalf=GAME+'/half',trajectoryInterval=interval)
                steal.pop('contactPlay',None)
                error=dict(steal,act='error-act',episode='error-episode',resolution='error-safe',entity='error-safe',
                    originDesignation='origin-2',originBase=GAME+'/base/2',originCode='2B',
                    destinationBase=GAME+'/base/3',destinationCode='3B',secondaryError='error-process',
                    errorJudgment='error-judgment',errorDecision='error-decision')
                error.pop('independentStealAct')
                segments=[steal,error]
                if contact_out:
                    out=dict(steal,act='contact-act',episode='contact-episode',resolution='contact-out',entity='contact-out',
                        originDesignation='origin-3',originBase=GAME+'/base/3',originCode='3B',
                        hasSafeType='false',hasOutType='true',contactPlay=rows[-1]['contactPlay'])
                    for key in ('independentStealAct','destinationBase','destinationCode','safeJudgment','safeDecision'):
                        out.pop(key)
                    segments.append(out)
                rows.extend(segments)
                for segment in segments:
                    rows.append(dict(kind='runner_history',graph=G1,game=GAME,entity=whole,trajectory=whole,player=RUNNER,
                        trajectoryHalf=GAME+'/half',trajectoryInterval=interval,episode=segment['episode']))
                result=inputs(rows);self.assertTrue(result['complete'],result)
                item,=result['plateAppearances']
                self.assertEqual(item['score']['value'],M.exact(Fraction(-5,4) if contact_out else Fraction(-3,4)))
                self.assertEqual(item['score']['components'],dict(progress=M.exact(0),
                    destruction=M.exact(Fraction(5,4) if contact_out else Fraction(1,4)),
                    erosion=M.exact(0 if contact_out else Fraction(1,2))))
                self.assertEqual(item['independentPositive'],[dict(player=RUNNER,episode='steal-episode',
                    act='steal-act',start=1,end=2)])
                self.assertEqual(item['existingDestruction'],M.exact(1 if contact_out else 0))
                self.assertEqual(item['comparisonState']['occupiedBases'],[1])
                if contact_out:self.assertEqual(item['immediateConsequenceState']['occupiedBases'],[3])
                else:self.assertIsNone(item['immediateConsequenceState'])
                self.assertEqual(inputs(list(reversed(rows))),result)
                self.assertFalse(inputs(rows[:-1])['complete'])  # Full C1 membership remains mandatory.
                for field in M.ERROR_STEP_FIELDS:error.pop(field,None)
                self.assertFalse(inputs(rows)['complete'])  # An unclassified advance is not an error.

    def test_third_out_strands_runner_without_invented_destruction(self):
        result=inputs(fixture())
        self.assertTrue(result['complete'],result)
        pa,=result['plateAppearances']
        self.assertEqual(M.fraction(pa['score']['value']),Fraction(-5,4))
        self.assertEqual(pa['score']['components'],dict(progress=M.exact(0),destruction=M.exact(Fraction(1,4)),erosion=M.exact(1)))
        self.assertEqual(pa['existingRunnerOuts'],0)
        stranded,=[p for p in pa['participants'] if p['participant']==RUNNER]
        self.assertEqual(stranded['terminal'],'stranded')
        self.assertFalse(stranded['creditOut'])
        expected={'tfs':Fraction(-5,4),'rally-kill-rate':0,'rally-kill-severity':0,'opportunity-erosion':1}
        for metric,value in expected.items():
            score=M.contribution_players(metric,[result],qualification=qualification(result),date_scope=SCOPE)
            self.assertTrue(score['playerPopulationComplete'])
            self.assertEqual(M.fraction(score['playerResults'][0]['value']),value)

    def test_double_play_counts_one_affected_pa_and_weights_runner_origin(self):
        rows=fixture(outs=1,runner_base=1,contact=True);batter=rows[-1];pa=batter['plateAppearance']
        rows.append(dict(batter,entity=pa+'/runner-out',resolution=pa+'/runner-out',runner=RUNNER,metricOrigin='1',
            act=pa+'/runner-act',episode=pa+'/runner-episode',originDesignation=pa+'/origin',
            originBase=GAME+'/base/1',originCode='1B',originRecord=pa+'/record'))
        result=inputs(rows);self.assertTrue(result['complete'],result)
        item,=result['plateAppearances']
        self.assertEqual(item['attributedOuts'],2)
        self.assertEqual(M.fraction(item['score']['value']),Fraction(-7,12))
        self.assertEqual(M.fraction(item['existingDestruction']),Fraction(1,3))
        for metric,value in [('rally-kill-rate',1),('rally-kill-severity',Fraction(1,3))]:
            score=M.contribution_players(metric,[result],qualification=qualification(result),date_scope=SCOPE)
            self.assertEqual(M.fraction(score['value']),value)

    def test_no_runner_denominator_is_known_inapplicable_not_zero_rate(self):
        result=inputs(fixture(outs=0,runner_base=None))
        self.assertTrue(result['complete'])
        score=M.contribution_players('rally-kill-rate',[result],qualification=qualification(result),date_scope=SCOPE)
        self.assertTrue(score['playerPopulationComplete'])
        self.assertEqual(score['playerResults'],[])
        self.assertEqual(score['gaps'],['EMPTY_DENOMINATOR'])

    def test_missing_proof_mixed_out_ownership_and_boundary_conflicts_withhold(self):
        for key in ('batting_admission','runner_resolution_admission','runner_boundary_admission'):
            self.assertFalse(inputs(fixture(),**{key:{'status':'withheld'}})['complete'])
        for fault in ('out','stasis','independent','origin'):
            rows=fixture(outs=1,runner_base=1,contact=True)
            if fault=='out':rows[0]['paOutsBefore']='3'
            elif fault=='stasis':rows[1]['stasisFirstInstant']='other'
            else:
                row=dict(rows[-1],runner=RUNNER,entity='runner-out',resolution='runner-out',act='runner-act',episode='runner-episode',
                    originDesignation='origin',originBase='base',originCode='2B' if fault=='origin' else '1B')
                if fault=='independent':row.pop('contactPlay');row['independentStealAct']=row['act']
                rows.append(row)
            self.assertFalse(inputs(rows)['complete'],fault)

    def test_all_selected_members_and_schedule_required(self):
        result=inputs(fixture());q=qualification(result)
        for field in ('officialPlateAppearanceCreditVerified','teamGameExposureVerified'):
            changed=dict(q,**{field:False})
            self.assertFalse(M.contribution_players('tfs',[result],qualification=changed,date_scope=SCOPE)['playerPopulationComplete'])
        q['expectedObservations'].append(dict(graph=G1,plateAppearance='omitted',player=BATTER))
        self.assertFalse(M.contribution_players('tfs',[result],qualification=q,date_scope=SCOPE)['playerPopulationComplete'])
        self.assertFalse(M.contribution_players('tfs',[result,result],qualification=qualification(result),date_scope=SCOPE)['playerPopulationComplete'])


if __name__=='__main__':unittest.main()
