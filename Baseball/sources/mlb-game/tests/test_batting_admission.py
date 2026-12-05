"""B1 source counterexamples and exact graph conformance, independently tested."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from pyshacl import validate
from rdflib import Graph, Namespace, RDF, URIRef

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('b1',ROOT/'sources/mlb-game/pipeline/batting-admission.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
BASE=Namespace(B.BASE); OBO=Namespace('http://purl.obolibrary.org/obo/')
CCO=Namespace('https://www.commoncoreontologies.org/')


def raw(game='824315',date='2026-08-23'):
    return json.loads((ROOT/f'data/raw/samples/{date}/{game}.json').read_bytes())


def census(doc):
    return B.census(json.dumps(doc).encode(),str(doc['gamePk']))


def fixture():
    game=B.BASE+'data/game/1'; player=B.BASE+'data/player/1'; team=B.BASE+'data/team/1'
    source=dict(game=game,members=[dict(pa=game+'/plate-appearance/0',player=player,
                                      resultType=B.BASE+'WalkProcess')],
                roster=[dict(player=player,team=team,side='home',officialPA=1),
                        dict(player=B.BASE+'data/player/2',team=team,side='home',officialPA=0)])
    graph=Graph()
    def add(s,p,o):graph.add((URIRef(s),p,URIRef(o)))
    pa=source['members'][0]['pa']; act=pa+'/batter-act'; role=player+'/role/batter'
    add(game,RDF.type,BASE.BaseballGame);add(pa,RDF.type,BASE.PlateAppearance)
    add(pa,OBO.BFO_0000132,game+'/half');add(game+'/half',OBO.BFO_0000132,game+'/inning')
    add(game+'/inning',OBO.BFO_0000132,game)
    add(act,RDF.type,BASE.BatterAct);add(act,OBO.BFO_0000132,pa);add(act,OBO.BFO_0000055,role)
    add(role,RDF.type,BASE.BatterRole);add(role,OBO.BFO_0000197,player)
    add(pa+'/result',RDF.type,BASE.BaseballInstitutionalProcess);add(pa+'/result',RDF.type,BASE.WalkProcess)
    add(pa+'/result',OBO.BFO_0000132,pa)
    add(pa+'/judgment/result',RDF.type,BASE.BaseballAdjudicationAct)
    add(pa+'/judgment/result',OBO.BFO_0000132,pa+'/result')
    add(pa+'/judgment/result',CCO.ont00001986,pa+'/decision/result')
    add(pa+'/decision/result',RDF.type,BASE.BaseballDecisionICE)
    add(pa+'/decision/result',CCO.ont00001808,pa+'/result')
    add(pa+'/event-record/result',RDF.type,BASE.BaseballEventRecord)
    for suffix in ('/result','/judgment/result','/decision/result'):
        add(pa+'/event-record/result',CCO.ont00001808,pa+suffix)
    for row in source['roster']:
        role=row['player']+'/team/1/role/player'
        add(game,OBO.BFO_0000055,role);add(role,RDF.type,BASE.PlayerRole)
        add(role,OBO.BFO_0000197,row['player']);add(role,CCO.ont00001992,team)
    add(game+'/team-role',RDF.type,BASE.HomeTeamRole)
    add(game+'/team-role',OBO.BFO_0000197,team);add(game+'/team-role',OBO.BFO_0000054,game)
    return source,graph


def retained_identity_fixture():
    source,graph=fixture();row=source['members'][0];pa=row['pa'];person=row['player']
    source.update(gamePk='1',sourceConsistency='consistent',status='reconciled',issues=[],interrupted=[],
        sourceSha256='original-source',implementationSha256=B.fingerprint())
    row.update(atBatIndex=0,eventType='walk',officialCredit=True,actualBatters=[
        dict(atBatIndex='0',playerId='2',actIri=pa+'/batter-act/2',pitchIds=[]),
        dict(atBatIndex='0',playerId='1',actIri=pa+'/batter-act',pitchIds=['pitch-1'])])
    source['retainedBatterActIdentities']=dict(
        decision='archive/design-records/mlb-game-legacy-batter-act-identity-reuse/review.json',
        identities=[dict(atBatIndex=0,plateAppearance=pa,player=person,role=person+'/role/batter',
            canonicalAct=pa+'/batter-act/1',retainedAct=pa+'/batter-act',pitchIds=['pitch-1'],
            sourceSha256='verified-witness',provenance=dict(requestSha256='verified-request'))])
    def add(s,p,o):graph.add((URIRef(s),p,URIRef(o)))
    other=B.BASE+'data/player/2';act=pa+'/batter-act/2';role=other+'/role/batter'
    add(act,RDF.type,BASE.BatterAct);add(act,OBO.BFO_0000132,pa);add(act,OBO.BFO_0000055,role)
    add(role,RDF.type,BASE.BatterRole);add(role,OBO.BFO_0000197,other)
    judgment,decision,record=(pa+'/credit/'+v for v in ('judgment','decision','record'))
    add(judgment,RDF.type,BASE.ScoringJudgmentAct);add(judgment,CCO.ont00001921,B.SCORING.PA_RULE)
    add(judgment,CCO.ont00001986,decision);add(decision,RDF.type,BASE.BaseballDecisionICE)
    add(decision,CCO.ont00001808,pa);add(decision,CCO.ont00001808,person)
    add(record,RDF.type,BASE.BaseballEventRecord)
    add(record,CCO.ont00001808,judgment);add(record,CCO.ont00001808,decision)
    return source,graph


class SourceAdmission(unittest.TestCase):
    def test_source_projection_preserves_verified_batter_identity_and_rejects_new_aliases(self):
        retained,_=retained_identity_fixture();current=copy.deepcopy(retained)
        current.pop('retainedBatterActIdentities')
        current['members'][0]['actualBatters'][1]['actIri']+='/1'
        current['sourceSha256']='later-source'
        before=copy.deepcopy(retained)
        projected=B.project_census(retained,current,[0])
        self.assertEqual(retained,before)
        self.assertEqual(projected['members'],retained['members'])
        self.assertEqual(projected['retainedBatterActIdentities'],retained['retainedBatterActIdentities'])
        self.assertEqual(projected['sourceSha256'],'original-source')
        changed=copy.deepcopy(current);changed['members'][0]['actualBatters'][1]['pitchIds'].append('different-pitch')
        with self.assertRaisesRegex(ValueError,'actual participation changed'):
            B.project_census(retained,changed,[0])
        changed=copy.deepcopy(current);changed['members'][0]['actualBatters'][1]['actIri']='urn:unverified-alias'
        with self.assertRaisesRegex(ValueError,'verified census'):
            B.project_census(retained,changed,[0])
        changed=copy.deepcopy(current);changed['members'][0]['actualBatters'][0]['actIri']='urn:unverified-other-alias'
        with self.assertRaisesRegex(ValueError,'another retained Batter Act identity'):
            B.project_census(retained,changed,[0])
        with self.assertRaisesRegex(ValueError,'cannot introduce'):
            B.project_census(current,retained,[0])

    def test_neutral_zero_count_prefix_before_pinch_hitter_is_not_mid_turn(self):
        for event_types in (['pitching_substitution'], ['mound_visit'], ['mound_visit', 'pitching_substitution'],
                            ['defensive_switch'], ['defensive_substitution'],
                            ['defensive_switch', 'defensive_substitution', 'pitching_substitution'],
                            ['pitching_substitution','runner_placed'], ['game_advisory','mound_visit'],
                            ['game_advisory','defensive_switch','defensive_substitution','pitching_substitution']):
            doc=raw();pa=doc['liveData']['plays']['allPlays'][53]
            amount=len(event_types);ph=copy.deepcopy(pa['playEvents'][0])
            prefix=[]
            for i,event_type in enumerate(event_types):
                e=copy.deepcopy(ph);e['index']=i;e['details']['eventType']=event_type
                e['details'].update(isScoringPlay=False,isOut=False)
                prefix.append(e)
            for e in pa['playEvents']:e['index']+=amount
            for r in pa['runners']:r['details']['playIndex']+=amount
            pa['pitchIndex']=[i+amount for i in pa['pitchIndex']]
            pa['actionIndex']=list(range(amount))+[i+amount for i in pa['actionIndex']]
            pa['playEvents']=prefix+pa['playEvents']
            self.assertEqual(census(doc)['issues'],[],event_types)
            # An administrative label alone is not another batter. Identity,
            # zero-count evidence and actual participation are what qualify.
            renamed=copy.deepcopy(doc)
            renamed['liveData']['plays']['allPlays'][53]['playEvents'][0]['details']['eventType']='other_administrative_record'
            self.assertEqual(census(renamed)['issues'],[])
            for fault in ('pitch','award','count','movement','out','missing-count'):
                changed=copy.deepcopy(doc);p=changed['liveData']['plays']['allPlays'][53];e=p['playEvents'][0]
                if fault=='pitch':e['isPitch']=True
                elif fault=='award':e['details']['isStrike']=True
                elif fault=='count':e['count']['strikes']=1
                elif fault=='movement':p['runners'][0]['details']['playIndex']=0
                elif fault=='out':e['count']['outs']+=1
                else:e['count'].pop('balls')
                self.assertIn('OFFENSIVE_REPLACEMENT_WITHIN_TURN',{i['code'] for i in census(changed)['issues']},fault)

    def test_missing_inning_total_preserves_verified_initial_pinch_hitter(self):
        doc=raw();original=census(doc)
        self.assertTrue(any(e.get('position',{}).get('abbreviation')=='PH'
            for p in doc['liveData']['plays']['allPlays'] for e in p['playEvents']))
        doc['liveData']['linescore']['innings'][-1]['away'].pop('runs')
        result=census(doc)
        self.assertEqual(result['status'],'withheld')
        self.assertEqual(result['sourceConsistency'],'inconsistent')
        self.assertEqual(result['members'],original['members'])
        self.assertEqual(result['roster'],original['roster'])
        self.assertEqual(len(result['issues']),1)
        self.assertEqual(result['issues'][0]['code'],'SOURCE_RECONCILIATION')
        self.assertEqual(result['issues'][0]['detail']['code'],'INNING_RUN_TOTAL_MISMATCH')
        self.assertIsNone(result['issues'][0]['detail']['reported'])
        # A real count before the replacement is still not a pristine prefix.
        ph=doc['liveData']['plays']['allPlays'][53]['playEvents'][0]
        ph['count']['strikes']=1
        self.assertIn('OFFENSIVE_REPLACEMENT_WITHIN_TURN',
            {i['code'] for i in census(doc)['issues']})

    def test_positive_real_source_and_interrupted_turn(self):
        source=census(raw());self.assertEqual(source['issues'],[])
        self.assertEqual(sum(p['officialPA'] for p in source['roster']),77)
        self.assertEqual(len(source['roster']),52)
        counter=census(raw('822693','2026-08-25'));self.assertEqual(counter['issues'],[])
        self.assertEqual(len(counter['interrupted']),1)
        ford=next(r for r in counter['roster'] if r['player'].endswith('/695670'))
        self.assertEqual(ford['officialPA'],4)

    def test_equal_team_totals_do_not_hide_wrong_player_credit(self):
        doc=raw();people=[p for p in doc['liveData']['boxscore']['teams']['away']['players'].values()
                          if p['stats']['batting'].get('plateAppearances',0)>0]
        people[0]['stats']['batting']['plateAppearances']+=1
        people[1]['stats']['batting']['plateAppearances']-=1
        self.assertIn('PLAYER_PA_MISMATCH',{i['code'] for i in census(doc)['issues']})

    def test_generic_runner_out_uses_the_existing_unfinished_turn_checks(self):
        doc=raw('822693','2026-08-25')
        original=census(doc)
        index=int(original['interrupted'][0].rsplit('/',1)[-1])
        doc['liveData']['plays']['allPlays'][index]['result']['eventType']='other_out'
        result=census(doc)
        self.assertEqual(result['issues'],[])
        self.assertEqual(result['interrupted'],original['interrupted'])
        self.assertEqual(result['roster'],original['roster'])
        for fault in ('batter-out','third-strike','fourth-ball','second-out','contact'):
            changed=copy.deepcopy(doc);play=changed['liveData']['plays']['allPlays'][index]
            if fault=='batter-out':play['runners'][0]['details']['runner']['id']=play['matchup']['batter']['id']
            elif fault=='third-strike':play['count']['strikes']=3
            elif fault=='fourth-ball':play['count']['balls']=4
            elif fault=='second-out':play['count']['outs']=2
            else:play['playEvents'][-1]['details']['isInPlay']=True
            self.assertIn('UNRESOLVED_COMPLETED_RESULT',{i['code'] for i in census(changed)['issues']},fault)

    def test_independent_advances_use_existing_unfinished_turn_and_walkoff_boundaries(self):
        for game,date,index in [('823680','2026-07-24',34),('824664','2026-08-06',84)]:
            doc=raw(game,date);result=census(doc)
            self.assertIn(B.BASE+'data/game/'+game+'/plate-appearance/'+str(index),result['interrupted'])
            self.assertFalse(any(i.get('atBatIndex')==index for i in result['issues']))
            for fault in ('batter-movement','third-strike','fourth-ball','contact'):
                changed=copy.deepcopy(doc);play=changed['liveData']['plays']['allPlays'][index]
                if fault=='batter-movement':play['runners'][0]['details']['runner']['id']=play['matchup']['batter']['id']
                elif fault=='third-strike':play['count']['strikes']=3
                elif fault=='fourth-ball':play['count']['balls']=4
                else:play['playEvents'][-1]['details']['isInPlay']=True
                self.assertTrue(any(i.get('code')=='UNRESOLVED_COMPLETED_RESULT' and i.get('atBatIndex')==index
                    for i in census(changed)['issues']),fault)
        # No new code-only shortcut leaks into the other profiles' shared set.
        self.assertFalse({'wild_pitch','stolen_base_2b','stolen_base_3b'} & B.INTERRUPTIONS)
        doc=raw('824664','2026-08-06');doc['liveData'].pop('linescore')
        with patch.object(B.SOURCE,'reconcile',return_value=dict(status='consistent',blockingIssues=[],sourceRevision='fixture')):
            self.assertTrue(any(i.get('code')=='UNRESOLVED_COMPLETED_RESULT' and i.get('atBatIndex')==84
                for i in census(doc)['issues']))

    def test_exact_census_projection_preserves_roster_other_failures_and_provenance(self):
        current=census(raw('823680','2026-07-24'));old=copy.deepcopy(current)
        index=34;pa=B.BASE+'data/game/823680/plate-appearance/34'
        old['implementationSha256']='original-producer';old['sourceSha256']='original-source'
        old['interrupted'].remove(pa)
        unresolved=dict(code='UNRESOLVED_COMPLETED_RESULT',atBatIndex=index,eventType='wild_pitch')
        unrelated=dict(code='OFFENSIVE_REPLACEMENT_WITHIN_TURN',atBatIndex=0)
        old['issues']=[unresolved,unrelated];old['status']='withheld'
        bench=dict(old['roster'][0],player=B.BASE+'data/player/999999',officialPA=0)
        old['roster'].append(bench);before=copy.deepcopy(old)
        updated=B.project_census(old,current,[index])
        self.assertEqual(old,before)
        self.assertEqual(updated['roster'],old['roster'])
        self.assertEqual(updated['sourceSha256'],'original-source')
        self.assertEqual(updated['implementationSha256'],'original-producer')
        self.assertEqual(updated['issues'],[unrelated])
        self.assertEqual(updated['retainedCensusProjection']['witnessSourceSha256'],current['sourceSha256'])
        self.assertIn(pa,updated['interrupted'])
        self.assertEqual(B.project_census(current,current,[index]),current)
        changed=copy.deepcopy(current);changed['roster'].append(dict(bench,player=B.BASE+'data/player/999998'))
        self.assertEqual(B.project_census(old,changed,[index])['roster'],old['roster'])
        changed=copy.deepcopy(current);changed['members'][index]['player']=B.BASE+'data/player/999'
        with self.assertRaisesRegex(ValueError,'batter identity'):B.project_census(old,changed,[index])
        changed=copy.deepcopy(old);changed['roster'][-1]['officialPA']=1
        with self.assertRaisesRegex(ValueError,'roster/counts'):B.project_census(changed,current,[index])
        changed=copy.deepcopy(current);changed['issues'].append(unresolved)
        with self.assertRaisesRegex(ValueError,'unresolved source'):B.project_census(old,changed,[index])

    def test_empty_stat_block_requires_zero_residual(self):
        doc=raw();doc['liveData']['boxscore']['teams']['away']['teamStats']['batting']['plateAppearances']+=1
        self.assertIn('UNRECONCILED_TEAM_PA_TOTAL',{i['code'] for i in census(doc)['issues']})

    def test_mid_turn_replacement_and_unknown_result_block(self):
        doc=raw();doc['liveData']['plays']['allPlays'][53]['playEvents'][0]['count']['strikes']=2
        self.assertIn('OFFENSIVE_REPLACEMENT_WITHIN_TURN',{i['code'] for i in census(doc)['issues']})
        doc=raw();doc['liveData']['plays']['allPlays'][0]['result']['eventType']='unknown'
        self.assertIn('UNRESOLVED_COMPLETED_RESULT',{i['code'] for i in census(doc)['issues']})

    def test_missing_unfiltered_play_blocks(self):
        doc=raw();doc['liveData']['plays']['allPlays'].pop()
        self.assertEqual(census(doc)['status'],'withheld')

    def test_explicit_other_players_pinch_run_does_not_transfer_this_batters_pa(self):
        doc=raw('824087','2026-07-20');source=census(doc)
        self.assertEqual(source['status'],'reconciled',source['issues'])
        self.assertEqual(sum(r['officialPA'] for r in source['roster']),73)
        for fault in ('batter','unknown-player','same-player','base','substitution'):
            changed=copy.deepcopy(doc);pa=changed['liveData']['plays']['allPlays'][53];event=pa['playEvents'][0]
            if fault=='batter':event['player']['id']=pa['matchup']['batter']['id']
            elif fault=='unknown-player':event['player']['id']=999999999
            elif fault=='same-player':event['player']['id']=event['replacedPlayer']['id']
            elif fault=='base':event.pop('base')
            else:event['isSubstitution']=False
            self.assertIn('OFFENSIVE_REPLACEMENT_WITHIN_TURN',{i['code'] for i in census(changed)['issues']},fault)


class GraphAdmission(unittest.TestCase):
    def conforms(self,source,graph):
        return validate(graph,shacl_graph=Graph().parse(data=B.shape_text(source),format='turtle'),
                        inference='none',advanced=True)[0]

    def test_complete_graph_and_zero_pa_roster_member(self):
        source,graph=fixture();self.assertTrue(self.conforms(source,graph))

    def test_interrupted_turn_remains_in_graph_without_extra_official_pa(self):
        source,graph=fixture()
        pa=source['game']+'/plate-appearance/1'
        player=source['members'][0]['player']
        source['members'].append(dict(pa=pa,player=player,resultType=None))
        graph.add((URIRef(pa),RDF.type,BASE.PlateAppearance))
        graph.add((URIRef(pa),OBO.BFO_0000132,URIRef(source['game']+'/half')))
        graph.add((URIRef(pa+'/batter-act'),RDF.type,BASE.BatterAct))
        graph.add((URIRef(pa+'/batter-act'),OBO.BFO_0000132,URIRef(pa)))
        graph.add((URIRef(pa+'/batter-act'),OBO.BFO_0000055,URIRef(player+'/role/batter')))
        # A broad result record cannot manufacture completed batting credit.
        graph.add((URIRef(pa+'/result'),RDF.type,BASE.BaseballInstitutionalProcess))
        graph.add((URIRef(pa+'/result'),OBO.BFO_0000132,URIRef(pa)))
        self.assertTrue(self.conforms(source,graph))

    def test_missing_decision_extra_batter_and_wrong_count_fail(self):
        source,graph=fixture()
        graph.remove((URIRef(source['members'][0]['pa']+'/decision/result'),RDF.type,BASE.BaseballDecisionICE))
        self.assertFalse(self.conforms(source,graph))
        source,graph=fixture()
        graph.add((URIRef(source['members'][0]['player']+'/role/batter'),OBO.BFO_0000197,URIRef(B.BASE+'data/player/2')))
        self.assertFalse(self.conforms(source,graph))
        source,graph=fixture();source['roster'][0]['officialPA']=2
        self.assertFalse(self.conforms(source,graph))

    def test_missing_nonbatting_roster_exposure_fails(self):
        source,graph=fixture()
        graph.remove((URIRef(source['game']),OBO.BFO_0000055,URIRef(B.BASE+'data/player/2/team/1/role/player')))
        self.assertFalse(self.conforms(source,graph))

    def test_unexpected_pa_and_conflicting_result_fail(self):
        source,graph=fixture()
        extra=URIRef(source['game']+'/plate-appearance/99')
        graph.add((extra,RDF.type,BASE.PlateAppearance));graph.add((extra,OBO.BFO_0000132,URIRef(source['game']+'/half')))
        self.assertFalse(self.conforms(source,graph))
        source,graph=fixture()
        graph.add((URIRef(source['members'][0]['pa']+'/result'),RDF.type,BASE.SingleProcess))
        self.assertFalse(self.conforms(source,graph))


if __name__=='__main__':unittest.main()
