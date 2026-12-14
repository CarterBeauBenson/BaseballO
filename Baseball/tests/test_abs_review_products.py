"""Focused RV2 graph-derived rows -> prepared range products, no raw scoring."""
import importlib.util
from pathlib import Path
import sqlite3
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('abs_metrics',ROOT/'serving/metric_suite.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
R=M._reviews
G='https://w3id.org/baseball/graph/game/1'
A='https://w3id.org/baseball/graph/event/mlb-abs-review/1/'+'a'*64
P='https://baseballontology.org/data/player/1'
S=dict(gameSet='regular_season',startDate='2026-04-01',endDate='2026-04-02')


def binding(**extra):
    value=dict(graph=G,absGraph=A,absReview='abs1',review='canonical1',original='old',
        operative='new',disposition='disp',decision='reversed',affectedPlayer=P)
    value.update(extra)
    return {k:dict(type='literal' if k=='decision' else 'uri',value=v) for k,v in value.items() if v is not None}


class AbsReviewProductsTest(unittest.TestCase):
    def test_review_in_a_substituted_pa_requires_unique_canonical_batter(self):
        from rdflib import Dataset, URIRef

        data = Dataset()
        game = 'https://baseballontology.org/data/game/1'
        pitch = game + '/pitch/1'
        prefixes = """
            @prefix b: <https://baseballontology.org/> .
            @prefix c: <https://www.commoncoreontologies.org/> .
            @prefix o: <http://purl.obolibrary.org/obo/> .
            @prefix x: <urn:fixture:> .
        """
        canonical = data.graph(URIRef(G))
        canonical.parse(data=prefixes + f"""
            <{game}> a b:BaseballGame; o:BFO_0000132 x:season .
            x:season a b:BaseballRegularSeasonPhase .
            x:record a b:BaseballReplayReviewEventRecord;
                c:ont00001808 x:review, <{pitch}>, x:original, x:operative, x:disposition .
            x:review a b:BaseballReplayReviewAct; c:ont00001921 x:original; c:ont00001986 x:operative .
            x:original a b:ReviewedOnFieldBaseballDecisionICE .
            x:operative a b:BaseballReplayDecisionICE, b:BallDecisionICE .
            x:disposition a b:AffirmingBaseballReplayReviewDispositionICE;
                c:ont00001816 x:review; c:ont00001808 x:original, x:operative .
            <{pitch}> a b:PitchAct; o:BFO_0000132 x:pa .
            x:pa a b:PlateAppearance; o:BFO_0000132 x:half .
            x:half o:BFO_0000132 x:inning . x:inning o:BFO_0000132 <{game}> .
            x:batting a b:BatterAct; o:BFO_0000132 x:pa; o:BFO_0000057 <{P}>; o:BFO_0000055 x:role .
            x:role a b:BatterRole; o:BFO_0000197 <{P}> .
        """, format='turtle')
        data.graph(URIRef(A)).parse(data=prefixes + f"""
            x:absRecord a b:BaseballReplayReviewEventRecord;
                c:ont00001808 x:absReview, <{pitch}>, <{game}>, <{P}>, x:challenge, x:new, x:result .
            <{P}> a c:ont00001262 .
            x:challenge a b:PlayerChallengeAct; c:ont00001833 x:catcher; o:BFO_0000063 x:absReview .
            x:absReview a b:BaseballReplayReviewAct; c:ont00001986 x:new, x:result;
                c:ont00001920 <https://baseballontology.org/data/source/mlb-abs-review/rule/2026-mlb-abs-challenge-regulation> .
            x:new a b:BallDecisionICE .
            x:result a b:AffirmingBaseballReplayReviewDispositionICE; c:ont00001816 x:absReview .
        """, format='turtle')
        query = R.query(A, G, game)
        row, = data.query(query)
        self.assertEqual(str(row.affectedPlayer), P)
        canonical.parse(data=prefixes + """
            x:replacement a b:BatterAct; o:BFO_0000132 x:pa;
                o:BFO_0000057 x:substitute; o:BFO_0000055 x:substituteRole .
            x:substituteRole a b:BatterRole; o:BFO_0000197 x:substitute .
        """, format='turtle')
        row, = data.query(query)
        self.assertEqual(str(row.absReview), 'urn:fixture:absReview')
        self.assertIsNone(row.affectedPlayer)

    def test_only_graph_disposition_scores_and_duplicates_collapse(self):
        census=dict(populationComplete=True,selectedReviewCount=1,reviews=[dict(reviewIri='abs1',reversed=False)])
        result=R.project(census,[binding(),binding()],G,A)
        self.assertTrue(result['complete']);self.assertEqual(result['players'],{P:[1,1]})

    def test_unmatched_or_competing_canonical_reviews_remain_incomplete(self):
        census=dict(populationComplete=True,selectedReviewCount=1,reviews=[dict(reviewIri='abs1')])
        for rows in ([],[binding(review=None)],[binding(),binding(review='other')]):
            self.assertFalse(R.project(census,rows,G,A)['complete'])

    def test_missing_abs_source_withholds_full_player_range(self):
        with sqlite3.connect(':memory:') as db:
            db.execute('CREATE TABLE game_dimension (graph_iri TEXT PRIMARY KEY,game_set TEXT,official_date TEXT)')
            R.initialize(db)
            db.executemany('INSERT INTO game_dimension VALUES (?,?,?)',[(G,'regular_season','2026-04-01'),(G+'2','regular_season','2026-04-02')])
            db.execute('INSERT INTO dashboard_review_game VALUES (?,?,?,?,?,?,?)',(G,'hash',1,None,1,1,'{}'))
            db.execute('INSERT INTO dashboard_review_player VALUES (?,?,?,?)',(G,P,1,1))
            people={P:dict(graphs={G,G+'2'},games={G,G+'2'},roster=True,pa=0,paKnown=True)}
            result=R.read(M,db,'adjudication-volatility',S,people,[G,G+'2'])
            self.assertEqual(result['byMechanism'][R.MECHANISM]['playerResults'],[])
            db.execute('INSERT INTO dashboard_review_game VALUES (?,?,?,?,?,?,?)',(G+'2','hash2',1,None,0,0,'{}'))
            result=R.read(M,db,'adjudication-volatility',S,people,[G,G+'2'])
            ball=result['byMechanism'][R.MECHANISM]
            self.assertTrue(ball['playerPopulationComplete'])
            self.assertEqual(ball['playerResults'][0]['value'],M.exact(1))
            self.assertEqual(ball['playerResults'][0]['plateAppearances'],0)
            self.assertFalse(result['playerPopulationComplete'])
            self.assertEqual(result['playerResults'],[])
            dependence=R.read(M,db,'review-dependence-rate',S,people,[G,G+'2'])
            self.assertEqual(dependence['byMechanism'][R.MECHANISM]['playerSummaryGaps'],['ABS_LEGAL_ELIGIBILITY_POPULATION'])

    def test_new_conflict_removes_prepared_old_scores_without_querying(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        d=SimpleNamespace(METRICS=M,digest=lambda value:M._hash(M._json(value)),query_game_snapshot=Mock())
        with sqlite3.connect(':memory:') as db:
            db.execute('CREATE TABLE game_dimension (graph_iri TEXT PRIMARY KEY)');db.execute('INSERT INTO game_dimension VALUES (?)',(G,))
            R.initialize(db);db.execute('INSERT INTO dashboard_review_player VALUES (?,?,?,?)',(G,P,1,1))
            promotion=dict(authoritativeGraph=G,gamePk='1',authoritativeRdfSha256='rdf',rawSha256='raw')
            selected=dict(conflict=dict(status='unresolved',attemptedSourceSha256='new'),pointer={},census={})
            R.prepare_game(d,db,None,promotion,selected,endpoint='unused',timeout=1)
            d.query_game_snapshot.assert_not_called()
            self.assertEqual(db.execute('SELECT complete,reason FROM dashboard_review_game').fetchone(),(0,'ABS_SOURCE_REVISION_CONFLICT'))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM dashboard_review_player').fetchone(),(0,))

    def test_zero_reviews_require_observed_pitches(self):
        census = dict(populationComplete=True, selectedReviewCount=0, reviews=[],
                      observedEventCount=0, explicitNonAbsPitchCount=0)
        result = R.project(census, [], G, A)
        self.assertFalse(result['complete'])
        self.assertEqual(result['reason'], 'ABS_SOURCE_POPULATION')
        census.update(observedEventCount=1, explicitNonAbsPitchCount=1)
        result = R.project(census, [], G, A)
        self.assertTrue(result['complete'])
        self.assertEqual(result['players'], {})

if __name__=='__main__':unittest.main()
