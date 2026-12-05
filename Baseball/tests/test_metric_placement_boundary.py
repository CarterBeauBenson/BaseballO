"""C4 metric anchors require the existing adjudication and complete C1 order."""
import copy
import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from pyshacl import validate
from rdflib import Dataset, Graph, Literal, RDF, URIRef
from test_pa_boundary_admission import P
from test_runner_boundary_admission import fixture, BASE, BFO, CCO
from test_contribution_players import fixture as contribution, inputs, M, G1, RUNNER
from test_metric_suite_serving import bindings


def placement_fixture():
    graph,source=fixture();boundary=source['boundaries'][0];pa=boundary['pa']
    graph.add((URIRef(source['game']),BFO.BFO_0000132,URIRef(source['game']+'/phase')))
    graph.add((URIRef(source['game']+'/phase'),RDF.type,BASE.BaseballRegularSeasonPhase))
    stasis=boundary['occupants'][0]['stasis']
    for node in (stasis,stasis+'/interval'):graph.remove((URIRef(node),None,None))
    boundary['occupants']=[]
    whole=source['histories'][0];whole.update(runnerId='2',episodes=[])
    history=source['game']+'/runner-trajectory/'+whole['lifetimeKey']
    graph.set((URIRef(history),BFO.BFO_0000057,URIRef(RUNNER)))
    graph.remove((URIRef(history),BFO.BFO_0000117,None))
    root=source['game']+'/placement/10/top/2'
    whole['entryAnchor']='placement/10/top/2'
    whole['entryWitness']=dict(form='placement',anchor=whole['entryAnchor'],atBatIndex=0)
    whole['placement']=dict(judgmentIri=root+'/judgment',decisionIri=root+'/decision',
        ruleIri='https://baseballontology.org/data/rule/2026/extra-inning-placement',
        baseIri=source['venue']+'/artifact/base/2B')
    source['issues']=[dict(code='UNSUPPORTED_PA_START_BOUNDARY',detail=dict(
        code='C3_ADMINISTRATIVE_BASE_BOUNDARY',atBatIndex=0,anchor=whole['entryAnchor']))]
    j,d,r,b=(URIRef(whole['placement'][key]) for key in ('judgmentIri','decisionIri','ruleIri','baseIri'))
    for triple in ((URIRef(history),BFO.BFO_0000117,j),(j,RDF.type,BASE.BaseballAdjudicationAct),
            (j,CCO.ont00001921,r),(j,CCO.ont00001986,d),(r,RDF.type,BASE.BaseballRule),
            (d,RDF.type,BASE.BaseballDecisionICE),(d,CCO.ont00001808,URIRef(history)),
            (d,CCO.ont00001808,URIRef(RUNNER)),(d,CCO.ont00001808,b),
            (URIRef(RUNNER),RDF.type,CCO.ont00001262),(b,RDF.type,BASE.Base),
            (URIRef(root+'/base-id'),RDF.type,CCO.ont00000649),
            (URIRef(root+'/base-id'),CCO.ont00001916,b),
            (URIRef(root+'/base-id'),CCO.ont00001765,Literal('2B'))):graph.add(triple)
    return graph,source,{pa:source['game']+'/inning/1/top'}


def checked_members(graph,source,halves):
    text,members=P.shape_text(source,halves)
    _,report,_=validate(graph,shacl_graph=text,shacl_graph_format='turtle',advanced=True)
    failures={str(node) for node in report.objects(None,P.SH.sourceShape)}
    for member in members:
        if member['status']=='pending':
            member['status']='withheld' if member.pop('shape') in failures else 'admitted'
    return members


class MetricPlacement(unittest.TestCase):
    def test_exact_old_pa_child_survives_only_outside_new_placement_expectations(self):
        from test_admission_evidence import E
        version,=P.previous_fingerprints()
        self.assertEqual(version,'1a7685c4c6ddd6966cd48a856bf3c58aaa122eab44f4037ab8635309090385c8')
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);promotion=dict(gamePk='101',promotionManifestSha256='promotion')
            path=E.refresh_path(state,promotion,'pa',version)
            _,source=fixture();source.update(gamePk='101',sourceSha256='source',issues=[])
            def original(source):
                E.atomic(path.with_suffix('.source.json'),source)
                path.with_suffix('.shapes.ttl').write_text('# retained original shape\n')
                path.with_suffix('.report.ttl').write_text('# retained original report\n')
                proof=dict(implementationSha256=version,sourceSha256='source',plateAppearances=[dict(
                    plateAppearance=source['boundaries'][0]['pa'],status='admitted')])
                for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                    proof[key]=E.sha(path.with_suffix(suffix))
                E.atomic(path,proof)
                return dict(proof,path=str(path),proofSha256=E.sha(path))
            proof=original(source);before=path.read_bytes()
            P.verify(E,state,promotion,proof)
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(proof['plateAppearances'][0]['status'],'admitted')
            _,placed,_=placement_fixture();placed.update(gamePk='101',sourceSha256='source')
            proof=original(placed);before=path.read_bytes()
            with self.assertRaisesRegex(ValueError,'producer is not compatible'):
                P.verify(E,state,promotion,proof)
            self.assertEqual(path.read_bytes(),before)
        text=Path(P.__file__).read_text(encoding='utf-8')
        with patch.object(Path,'read_text',return_value=text.replace('issues=[]','issues=[dict(code="new-check")]')):
            self.assertEqual(P.previous_fingerprints(),())

    def test_prior_physical_census_edge_stops_after_any_future_owner_change(self):
        self.assertEqual(P.B.previous_fingerprints(),(P.B.fingerprint(
            census_sha='439049c462681df3886f2124776d21331eb09f936eb237218112498c281a25eb'),))
        text=Path(P.B.__file__).read_text(encoding='utf-8')
        changed=text.replace("game_pk = B.identity(int(game_pk))", "game_pk = B.identity(int(game_pk))\n    changed_selection = True")
        with patch.object(Path,'read_text',return_value=changed):
            self.assertEqual(P.B.previous_fingerprints(),())

    def test_later_ready_census_reaches_missing_pa_child_without_retrying_current_result(self):
        _,source,_=placement_fixture();witness=dict(sha256='checked-c4-census')
        with patch.object(P,'retained_source',return_value=(source,witness)):
            self.assertTrue(P.needs_source_refresh(None,None,None,None))
            old=dict(implementationSha256='pre-c4',plateAppearances=[dict(
                plateAppearance=source['boundaries'][0]['pa'],status='admitted')],retainedSourceEvidence=witness)
            self.assertTrue(P.needs_source_refresh(None,None,None,old))
            current=dict(implementationSha256=P.fingerprint(),
                plateAppearances=[dict(status='withheld')],retainedSourceEvidence=witness)
            self.assertFalse(P.needs_source_refresh(None,None,None,current))
            source['issues']=[]
            self.assertFalse(P.needs_source_refresh(None,None,None,None))
        with patch.object(P,'retained_source',return_value=None):
            self.assertFalse(P.needs_source_refresh(None,None,None,None))

    def test_zero_episode_adjudication_supplies_metric_erosion_without_physical_location(self):
        graph,source,halves=placement_fixture();before=copy.deepcopy(source)
        member,=checked_members(graph,source,halves)
        self.assertEqual(member['status'],'admitted')
        self.assertEqual(source,before)  # Physical C3 issue is retained.
        self.assertEqual(list(graph.subjects(RDF.type,BASE.PlateAppearanceStartBaserunnerAtBaseStasis)),[])
        data=Dataset()
        for triple in graph:data.graph(G1).add(triple)
        placements=[row for row in M.normalize_bindings(bindings(data,[G1]),[G1]) if row['kind']=='runner_placement']
        self.assertEqual(len(placements),1)
        self.assertEqual(placements[0]['placementBaseCode'],'2B')
        rows=contribution(outs=2,runner_base=None);rows[0]['paHalf']=next(iter(halves.values()))
        individual=dict(paBoundaries=dict(plateAppearances=[member]))
        got=inputs(rows+placements,runner_boundary_admission={},player_admission=individual)
        self.assertTrue(got['complete'],got)
        item,=got['plateAppearances']
        self.assertEqual(M.fraction(item['score']['value']),Fraction(-3,4))
        self.assertEqual(M.fraction(item['score']['components']['erosion']),Fraction(1,2))
        self.assertEqual(M.fraction(item['score']['components']['progress']),0)
        self.assertEqual(item['independentPositive'],[])
        self.assertEqual(item.get('independentRunningScores',[]),[])
        phase=URIRef(source['game']+'/phase')
        data.graph(G1).remove((phase,RDF.type,BASE.BaseballRegularSeasonPhase))
        data.graph(G1).add((phase,RDF.type,BASE.BaseballAllStarPhase))
        all_star=[row for row in M.normalize_bindings(bindings(data,[G1]),[G1]) if row['kind']=='runner_placement']
        self.assertEqual(all_star,[])
        self.assertFalse(inputs(rows,runner_boundary_admission={},player_admission=individual)['complete'])
        member['status']='withheld'
        self.assertFalse(inputs(rows+placements,runner_boundary_admission={},player_admission=individual)['complete'])

    def test_missing_or_conflicting_adjudication_and_unknown_history_remain_withheld(self):
        graph,source,halves=placement_fixture();placement=source['histories'][0]['placement']
        for fault in ('input','person','base','extra-member','whole','history','replacement','entry-order'):
            with self.subTest(fault=fault):
                changed=Graph()
                for triple in graph:changed.add(triple)
                census=copy.deepcopy(source)
                if fault=='input':changed.remove((URIRef(placement['judgmentIri']),CCO.ont00001921,None))
                elif fault=='person':changed.remove((URIRef(placement['decisionIri']),CCO.ont00001808,URIRef(RUNNER)))
                elif fault=='base':changed.set((URIRef(placement['judgmentIri'].removesuffix('/judgment')+'/base-id'),CCO.ont00001765,Literal('3B')))
                elif fault=='extra-member':changed.add((URIRef(source['game']+'/runner-trajectory/whole'),BFO.BFO_0000117,URIRef('urn:missing-episode')))
                elif fault=='whole':changed.remove((URIRef(source['game']+'/runner-trajectory/whole'),RDF.type,None))
                elif fault=='history':census['issues'].append(dict(code='INCOMPLETE_PERSONAL_HISTORIES',detail=dict(inning=1,half='top')))
                elif fault=='replacement':census['issues'][0]['detail']['anchor']='replacement/10/top/2/3'
                else:census['histories'][0].pop('entryWitness')
                self.assertEqual(checked_members(changed,census,halves)[0]['status'],'withheld')

    def test_retained_zero_episode_order_is_used_without_changing_source_or_clocks(self):
        path=P.B.ROOT/'data/raw/samples/2026-08-25/823585.json';raw=path.read_bytes()
        source=P.B.census(raw,'823585');half=source['game']+'/inning/10/top'
        selected=[b for b in source['boundaries'] if b['pa'].rsplit('/',1)[-1] in {'74','75','76','77'}]
        self.assertEqual(len(selected),4)
        self.assertEqual(source['status'],'withheld')
        original=json.dumps(source,sort_keys=True)
        placements=P.B.metric_placement_boundaries(source)
        for boundary in selected:
            self.assertEqual(len(placements[boundary['pa']]),1)
            self.assertEqual(P.source_issues(source,boundary['pa'],half),[])
            self.assertNotIn('https://baseballontology.org/data/player/666152',
                {r['player'] for r in boundary['occupants']})
        changed=json.loads(raw)
        event=next(e for p in changed['liveData']['plays']['allPlays'] for e in p['playEvents']
            if e.get('details',{}).get('eventType')=='runner_placed' and e.get('player',{}).get('id')==666152)
        event.pop('endTime')
        unknown=P.B.census(json.dumps(changed).encode(),'823585')
        self.assertTrue(P.source_issues(unknown,selected[0]['pa'],half))
        self.assertEqual(json.dumps(source,sort_keys=True),original)
        self.assertNotIn('metricPlacements',source['boundaries'][0])
        self.assertEqual(path.read_bytes(),raw)


if __name__=='__main__':unittest.main()
