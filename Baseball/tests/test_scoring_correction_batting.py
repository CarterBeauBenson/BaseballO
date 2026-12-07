"""B1 keeps the historical census and admits only an unambiguous SR1B chain."""
import copy
import importlib.util
import unittest

from rdflib import Graph, URIRef
from pyshacl import validate
from test_scoring_correction_serving import ROOT, BASE, PREFIX, ORIGINAL, CORRECTION

spec=importlib.util.spec_from_file_location('revision_batting_admission',ROOT/'sources/mlb-game/pipeline/batting-admission.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)


class ScoringCorrectionBatting(unittest.TestCase):
    def test_original_and_revised_censuses_share_preserved_graph_but_refuse_bad_chain(self):
        game=BASE+'data/game/1';pa=game+'/plate-appearance/0';player=BASE+'data/player/1';team=BASE+'data/team/1'
        names={'g':game,'inning':game+'/inning/1','half':game+'/inning/1/top','pa':pa,
               'act':pa+'/batter-act','role':player+'/role/batter','player':player,
               'r':pa+'/result','j':pa+'/judgment/result','decision':pa+'/decision/result',
               'record':pa+'/event-record/result'}
        mapping={URIRef(BASE+'data/'+k):URIRef(v) for k,v in names.items()}
        def graph(extra):
            original=Graph().parse(data=PREFIX+ORIGINAL+extra,format='turtle');result=Graph()
            for triple in original:result.add(tuple(mapping.get(v,v) for v in triple))
            result.parse(data=PREFIX+f'''
<{game}> o:BFO_0000055 <{player}/team/1/role/player> .
<{player}/team/1/role/player> a b:PlayerRole ; o:BFO_0000197 <{player}> ; c:ont00001992 <{team}> .
d:teamRole a b:HomeTeamRole ; o:BFO_0000197 <{team}> ; o:BFO_0000054 <{game}> .
''',format='turtle')
            return result
        source=dict(game=game,members=[dict(pa=pa,player=player,resultType=BASE+'SingleProcess')],
                    roster=[dict(player=player,team=team,side='home',officialPA=1)])
        revised=copy.deepcopy(source);revised['members'][0]['resultType']=BASE+'ErrorProcess'
        def conforms(census,extra):
            ok,_,report=validate(graph(extra),shacl_graph=Graph().parse(data=B.shape_text(census),format='turtle'),
                                 inference='none',advanced=True)
            return bool(ok),report
        self.assertTrue(conforms(source,'')[0])
        self.assertTrue(conforms(source,CORRECTION)[0])
        ok,report=conforms(revised,CORRECTION);self.assertTrue(ok,report)
        branch=CORRECTION.replace('d:corr','d:corr2').replace('d:cj','d:cj2').replace('d:cd','d:cd2').replace('d:cr','d:cr2')
        self.assertFalse(conforms(revised,CORRECTION+branch)[0])
        cycle='d:cycle a b:ScoringJudgmentAct ; c:ont00001921 d:cd ; c:ont00001986 d:decision .'
        self.assertFalse(conforms(revised,CORRECTION+cycle)[0])


if __name__=='__main__':unittest.main()
