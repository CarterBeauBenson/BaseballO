"""D4 recorded populations remain distinct from complete physical defense."""
import copy
import importlib.util
import unittest
from unittest.mock import patch

from test_defensive_serving import M, G1, P1, P2, SCOPE, PROOF, defense_fixture, rows, bindings, database
from test_player_ranges import P


def proof(source):
    contacts=[r for r in source if r['kind']=='batted_play']
    return dict(status='withheld',sourceReconciled=True,graphConforms=True,populationComplete=False,
        issues=[dict(code='INCOMPLETE_DEFENSIVE_POPULATION')],sourceCensusSha256='source',
        shapeSha256='shape',reportSha256='report',selectedActCount=len({r['defensiveAct'] for r in contacts if r.get('defensiveAct')}),
        contactPlayCount=len({r['entity'] for r in contacts}))


def summary(source, metric='recorded-defensive-acts', admission=None):
    product=M.recorded_defensive_game_inputs(source,graph=G1,admission=proof(source) if admission is None else admission)
    return M.recorded_defensive_players(metric,[product],source,graphs=[G1],date_scope=SCOPE,
        schedule=dict(complete=True),roster_admissions={},player_admissions={G1:dict(rosterComplete=True)})


class RecordedDefensiveServing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=defense_fixture();cls.source=rows(cls.data)

    def test_recorded_population_counts_distinct_performances_and_participating_plays(self):
        source=copy.deepcopy(self.source)
        contact=next(r for r in source if r['kind']=='batted_play')
        source.append(dict(graph=G1,game=contact['game'],kind='batted_play',entity='urn:unrecorded-contact'))
        source.append(copy.deepcopy(contact))  # Same act, including catch superclass rows, counts once.
        result=summary(source)
        self.assertTrue(result['playerPopulationComplete'])
        self.assertEqual(result['recordedContactCoverage'],dict(totalContacts=3,recordedContacts=2,
            unrecordedContacts=1,defectiveContacts=0))
        people={p['player']:p for p in result['playerResults']}
        self.assertEqual(people[str(P1)]['aggregate'],dict(kind='mean',sum=M.exact(5),count=2))
        self.assertEqual(people[str(P2)]['value'],M.exact(4))
        breadth={p['player']:p for p in summary(source,'recorded-defender-breadth')['playerResults']}
        self.assertEqual(breadth[str(P1)]['value'],M.exact(M.Fraction(3,2)))
        strict=M.defensive_game_inputs(source,graph=G1,admission=proof(source))
        self.assertFalse(strict['complete']);self.assertEqual(strict['resolutions'],[])
        recorded=M.recorded_defensive_game_inputs(source,graph=G1,admission=proof(source))
        self.assertTrue(all(r['recordedInventoryComplete'] for r in recorded['resolutions']))
        self.assertTrue(all('completeResolution' not in r for r in recorded['resolutions']))

    def test_missing_selected_fact_or_conformance_never_becomes_an_unrecorded_contact(self):
        admission=proof(self.source)
        first=next(r['defensiveAct'] for r in self.source if r.get('defensiveAct'))
        missing=[r for r in self.source if r.get('defensiveAct')!=first]
        for source,check in ((missing,admission),(self.source,dict(admission,graphConforms=False)),
                (self.source,dict(admission,sourceReconciled=False)),(self.source,dict(admission,reportSha256=None))):
            with self.subTest(check=check):
                result=summary(source,admission=check)
                self.assertFalse(result['playerPopulationComplete']);self.assertEqual(result['playerResults'],[])
                self.assertTrue(result['unboundedDefect'])
                self.assertEqual(result['recordedContactCoverage']['unrecordedContacts'],0)

    def test_checked_recorded_defense_is_independent_of_an_absent_inning_run_total(self):
        admission=proof(self.source)
        issue=dict(code='SOURCE_RECONCILIATION',detail=dict(code='INNING_RUN_TOTAL_MISMATCH',
            reported=None,observedScoringRows=0,path='/liveData/linescore/innings/8/away'))
        admission.update(sourceReconciled=False,graphSourceReconciled=True,
                         issues=[*admission['issues'],issue])
        before=copy.deepcopy(admission)
        self.assertEqual(summary(self.source,admission=admission)['playerResults'],
                         summary(self.source)['playerResults'])
        self.assertEqual(admission,before)
        self.assertFalse(M.defensive_game_inputs(self.source,graph=G1,admission=admission)['complete'])
        for change in (dict(reported=1),dict(code='INCOMPLETE_SOURCE_PLAY'),dict(code='OTHER_SOURCE_ERROR')):
            bad=copy.deepcopy(admission);bad['issues'][-1]['detail'].update(change)
            self.assertEqual(summary(self.source,admission=bad)['playerResults'],[])
        for field in ('graphConforms','graphSourceReconciled'):
            self.assertEqual(summary(self.source,admission=dict(admission,**{field:False}))['playerResults'],[])

    def test_defective_recorded_play_withholds_its_agents_across_the_range(self):
        source=copy.deepcopy(self.source);p3='https://baseballontology.org/data/player/3'
        contact=next(r for r in source if r.get('defensiveAct'))
        source.append(dict(contact,entity='urn:third-play',defensiveAct='urn:third-catch',defensiveAgent=p3,
            defensiveRole='urn:third-role'))
        roster=next(r for r in source if r['kind']=='player_team_game')
        source.append(dict(roster,entity=p3,player=p3,teamRole='urn:third-team-role'))
        # A role is missing from a known recorded act. Keep every known agent
        # of that play blocked, including their otherwise supported plays.
        for row in source:
            if row.get('defensiveAct')==contact['defensiveAct']:row.pop('defensiveRole',None)
        result=summary(source)
        self.assertFalse(result['playerPopulationComplete'])
        self.assertEqual([r['player'] for r in result['playerResults']],[p3])
        self.assertEqual(set(result['withheldPlayers']),{str(P1),str(P2)})
        self.assertEqual(result['recordedContactCoverage']['defectiveContacts'],1)
        for row in source:
            if row.get('defensiveAct')==contact['defensiveAct']:row.pop('defensiveAgent',None)
        self.assertEqual(summary(source)['playerResults'],[])

    def test_no_recorded_play_is_no_sample_and_never_a_zero_score(self):
        source=[r for r in self.source if r['kind']!='batted_play']
        source.append(dict(graph=G1,game='urn:test:101:game',kind='batted_play',entity='urn:unrecorded'))
        result=summary(source)
        self.assertTrue(result['playerPopulationComplete'])
        self.assertEqual(result['playerResults'],[]);self.assertEqual(result['status'],'unavailable')
        self.assertEqual(result['gaps'],['EMPTY_DENOMINATOR'])

    def test_prepared_sql_keeps_recorded_products_and_coverage_separate_from_strict(self):
        spec=importlib.util.spec_from_file_location('d4_test_families',M.ROOT/'serving/metric_families.py')
        families=importlib.util.module_from_spec(spec);spec.loader.exec_module(families)
        spec=importlib.util.spec_from_file_location('d4_test_query',M.ROOT/'serving/player_range_query.py')
        query=importlib.util.module_from_spec(spec);spec.loader.exec_module(query)
        selected=P.DEFENSE|P.RECORDED_DEFENSE
        with database() as db:
            P.initialize(db);families.initialize(db)
            db.execute('CREATE TABLE dashboard_checkpoint (graph_iri TEXT PRIMARY KEY,input_sha256 TEXT)')
            M.materialize_game(db,G1,bindings(self.data,[G1]),defensive_admission=proof(self.source),metric_ids=selected)
            db.execute('INSERT INTO dashboard_family_checkpoint VALUES (?,?,?)',('defense',G1,'d4-game'))
            P.prepare_family(M,db,'defense',selected,{G1:dict(rosterComplete=True)})
            payload=M._json(dict(completeResponse=True,games=[dict(gamePk='101',gameType='R',final=True,unplayed=False)]))
            db.execute('INSERT INTO metric_suite_schedule_coverage VALUES (?,?,?)',('2026-08-01',payload,M._hash(payload)))
            with patch.object(M,'recorded_defensive_game_inputs',side_effect=AssertionError('request recalculation')):
                result=query.query(M,P,db,dict(metricId='recorded-defensive-acts'),SCOPE,use_prepared=False,family='defense')['metric']
            self.assertEqual(result['recordedContactCoverage'],dict(totalContacts=2,recordedContacts=2,
                unrecordedContacts=0,defectiveContacts=0))
            self.assertEqual([p['aggregate'] for p in result['playerResults']],
                             [p['aggregate'] for p in summary(self.source)['playerResults']])
            self.assertEqual(db.execute("SELECT DISTINCT complete,reason FROM dashboard_player_metric WHERE metric_id IN ('resolution-depth','defender-breadth')").fetchall(),[(0,'DEFENSIVE_POPULATION')])
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])


if __name__=='__main__':unittest.main()
