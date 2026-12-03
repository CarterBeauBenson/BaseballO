import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from rdflib import Graph, RDF, URIRef

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('q4l_test', ROOT/'sources/mlb-game/pipeline/legacy-batter-act-reuse.py')
Q = importlib.util.module_from_spec(spec); spec.loader.exec_module(Q)


class LegacyBatterActReuse(unittest.TestCase):
    def fixture(self):
        game = Q.B.BASE+'data/game/999001'; pa = game+'/plate-appearance/7'
        person = Q.B.BASE+'data/player/22'; role = person+'/role/batter'
        earlier = dict(playerId='11', actIri=pa+'/batter-act/11', atBatIndex='7', pitchIds=[])
        terminal = dict(playerId='22', actIri=pa+'/batter-act/22', atBatIndex='7', pitchIds=['pitch-a'])
        source = dict(gamePk='999001', game=game, sourceConsistency='consistent', status='reconciled', issues=[],
            roster=[], members=[dict(pa=pa, player=person, resultType=Q.B.BASE+'BattedBallOutProcess',
                atBatIndex=7, eventType='field_out', officialCredit=True, actualBatters=[earlier,terminal])])
        doc = dict(gamePk=999001, gameData=dict(game=dict(season='2026',type='R'),venue=dict(id=8)),
            liveData=dict(plays=dict(allPlays=[dict(about=dict(atBatIndex=7),matchup=dict(batter=dict(id=22)),
                playEvents=[dict(index=0,playId='award-a',type='no_pitch',details=dict(isStrike=True)),
                    dict(index=1,position=dict(abbreviation='PH'),replacedPlayer=dict(id=11),player=dict(id=22)),
                    dict(index=2,playId='pitch-a',isPitch=True)])])))
        raw = json.dumps(doc).encode()
        award = dict(atBatIndex='7',eventIndex=0,playId='award-a',kind='strike',clockOrderSupported=True,
            plateAppearanceIri=pa,processIri=game+'/process/strike/award-a',
            judgmentIri=game+'/judgment/strike/award-a',decisionIri=game+'/decision/strike/award-a',
            ruleIri=Q.B.BASE+'data/rule/strike',nextPitchIri=game+'/pitch/pitch-a')
        g = Graph(); act = URIRef(pa+'/batter-act'); p = URIRef(person); r = URIRef(role); node = URIRef(pa)
        for triple in [(node,RDF.type,Q.BASE.PlateAppearance),(node,Q.OBO.BFO_0000117,act),
                (act,RDF.type,Q.BASE.BatterAct),(act,Q.OBO.BFO_0000132,node),(act,Q.OBO.BFO_0000055,r),
                (act,Q.OBO.BFO_0000057,p),(r,RDF.type,Q.BASE.BatterRole),(r,Q.OBO.BFO_0000197,p),
                (p,RDF.type,Q.CCO.ont00001262),(URIRef(Q.B.BASE+'data/player/11'),RDF.type,Q.CCO.ont00001262),
                (URIRef(Q.B.BASE+'data/venue/8/baseball-field'),RDF.type,Q.BASE.BaseballField),
                (URIRef(game+'/pitch/pitch-a'),RDF.type,Q.BASE.PitchAct)]: g.add(triple)
        child = URIRef(game+'/act/swing/pitch-a')
        for triple in [(child,RDF.type,Q.BASE.SwingAct),(child,Q.OBO.BFO_0000132,act),
                (child,Q.OBO.BFO_0000132,node),(child,Q.OBO.BFO_0000055,r),(child,Q.OBO.BFO_0000057,p)]: g.add(triple)
        return raw, source, award, g

    def select(self, raw, source, award, graph):
        with patch.object(Q.B, 'census', return_value=copy.deepcopy(source)), \
             patch.object(Q.C, 'automatic_count_awards', return_value=dict(automaticAwards=award)):
            return Q.select(raw,'999001',graph,[7])

    def test_preserves_existing_identity_and_children_without_mapping_them(self):
        raw, source, award, graph = self.fixture(); before = set(graph)
        result = self.select(raw,source,[award],graph)
        self.assertEqual(result['plateAppearances'], ['7'])
        self.assertEqual(result['unresolved'], [])
        identity = result['identityReuses'][0]
        self.assertEqual(identity['retainedAct'], source['members'][0]['pa']+'/batter-act')
        self.assertEqual(identity['pitchIds'], ['pitch-a'])
        self.assertEqual(identity['preservedChildren'], [source['game']+'/act/swing/pitch-a'])
        self.assertEqual(set(graph), before)
        actual = result['battingCensus']['members'][0]['actualBatters']
        self.assertEqual(actual[1]['actIri'], identity['retainedAct'])
        self.assertEqual(source['members'][0]['actualBatters'][1]['actIri'], identity['canonicalAct'])
        rows = result['context']['liveData']['plays']['allPlays'][0][Q.C.CONTEXT_KEY]['batterParticipations']
        self.assertEqual(rows, [source['members'][0]['actualBatters'][0]])
        self.assertFalse(any('Swing' in m or 'PitchAct' in m for m in result['mapNames']))
        self.assertEqual(len(result['scoring']['officialPACredits']), 1)
        shapes = Q.shapes('999001', result)
        self.assertGreater(len(Graph().parse(data=shapes,format='turtle')), 0)
        self.assertNotIn(identity['canonicalAct'], shapes)

    def test_earlier_delivered_pitch_or_unsupported_award_is_not_this_family(self):
        raw, source, award, graph = self.fixture()
        changed = copy.deepcopy(source); changed['members'][0]['actualBatters'][0]['pitchIds'] = ['earlier-pitch']
        for census, awards, reason in [(changed,[award],'NOT_COUNT_AWARD_ONLY_EARLIER_PARTICIPATION'),
                                      (source,[],'EARLIER_COUNT_AWARD_NOT_SUPPORTED_BY_Q5')]:
            with self.subTest(reason=reason):
                result = self.select(raw,census,awards,graph)
                self.assertEqual(result['plateAppearances'], [])
                self.assertEqual(result['unresolved'][0]['reason'], reason)

    def test_unreconciled_official_totals_do_not_select_creditless_repairs(self):
        raw, source, award, graph = self.fixture(); source['status'] = 'withheld'
        source['issues'] = [dict(code='PLAYER_PA_MISMATCH',player=source['members'][0]['player'])]
        result = self.select(raw,source,[award],graph)
        self.assertFalse(result['plateAppearances'])
        self.assertEqual(result['unresolved'][0]['reason'], 'OFFICIAL_CREDIT_NOT_RECONCILED')

    def test_conflicting_existing_actor_or_child_cannot_be_renamed_or_reassigned(self):
        for mutation, reason in [('competing','COMPETING_BATTER_ACT_IDENTITY'),
                                 ('child','UNACCOUNTED_EXISTING_BATTER_CHILD'),
                                 ('role','EXISTING_BATTER_IDENTITY_CONFLICT')]:
            with self.subTest(mutation=mutation):
                raw, source, award, graph = self.fixture(); row = source['members'][0]
                act = URIRef(row['pa']+'/batter-act')
                if mutation=='competing': graph.add((URIRef(row['actualBatters'][1]['actIri']),RDF.type,Q.BASE.BatterAct))
                elif mutation=='child': graph.add((URIRef('urn:unaccounted-action'),Q.OBO.BFO_0000132,act))
                else: graph.add((act,Q.OBO.BFO_0000055,URIRef('urn:conflicting-role')))
                before = set(graph); result = self.select(raw,source,[award],graph)
                self.assertFalse(result['plateAppearances'])
                self.assertEqual(result['unresolved'][0]['reason'], reason)
                self.assertEqual(set(graph), before)

    def test_clock_projection_preserves_unrelated_obligations_and_rejects_conflicts(self):
        raw, source, award, graph = self.fixture(); selected = self.select(raw,source,[award],graph)
        old = dict(expected=[],processes=[],withheld=[],awards=[dict(award,atBatIndex='6',playId='other-award')])
        updated, shape, provenance = Q.project_clock_census(old,selected)
        self.assertEqual(updated['awards'][0],old['awards'][0]); self.assertEqual(len(old['awards']),1)
        self.assertEqual(updated['awards'][1],award)
        self.assertEqual(provenance['decision'],Q.DECISION)
        self.assertGreater(len(Graph().parse(data=shape,format='turtle')),0)
        conflict = dict(old,awards=[dict(award,clockOrderSupported=False)])
        with self.assertRaisesRegex(ValueError,'award expectation conflicts'):
            Q.project_clock_census(conflict,selected)


if __name__ == '__main__': unittest.main()
