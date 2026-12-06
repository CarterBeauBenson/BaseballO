"""Full-range completeness, isolated exclusions and exact pooled aggregates."""
import importlib.util
import copy
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from test_metric_suite_serving import M

spec=importlib.util.spec_from_file_location('player_ranges',M.ROOT/'serving/player_ranges.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
spec=importlib.util.spec_from_file_location('player_range_query',M.ROOT/'serving/player_range_query.py')
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
G='https://w3id.org/baseball/graph/game/'
U='https://baseballontology.org/data/player/'
SCOPE=dict(gameSet='regular_season',startDate='2026-09-01',endDate='2026-09-02')


class PlayerRanges(unittest.TestCase):
    def h10_rows(self):
        """824327/13's reviewed shape, after physical identity correction.

        Two source records observe one aggregate HOME-to-second episode;
        only one records the secondary error. No first-base step or clock is
        invented. The same runner is out in a separate later consequence.
        """
        from rdflib import RDF, URIRef
        from test_batting_progress_players import fixture, bindings, G1, GAME, P1
        from runner_pattern_fixture import BASE, BFO, CCO
        data=fixture();g=data.graph(G1);pa=str(GAME)+'/plate-appearance/0'
        rr=URIRef(pa+'/resolution');act=URIRef(pa+'/run-act');contact=URIRef(pa+'/contact')
        decision=URIRef(str(rr)+'/decision')
        g.remove((decision,CCO.ont00001808,URIRef(str(GAME)+'/base/1')))
        g.add((decision,CCO.ont00001808,URIRef(str(GAME)+'/base/2')))
        swing=URIRef(pa+'/swing');impact=URIRef(pa+'/impact')
        for triple in [(swing,RDF.type,BASE.SwingAct),(swing,BFO.BFO_0000132,URIRef(pa)),
                (swing,BFO.BFO_0000055,URIRef(str(P1)+'/role/batter')),
                (swing,BFO.BFO_0000063,impact),(impact,RDF.type,BASE.BatBallContactProcess),
                (contact,BFO.BFO_0000117,impact)]:g.add(triple)
        error=URIRef(pa+'/error');judgment=URIRef(pa+'/error-judgment');error_decision=URIRef(pa+'/error-decision')
        for i in (0,1):
            record=URIRef(pa+'/runner-record/'+str(i));g.add((record,RDF.type,BASE.BaseballEventRecord))
            for entity in (rr,act):g.add((record,CCO.ont00001808,entity))
            if i==0:
                for entity in (error,judgment,error_decision):g.add((record,CCO.ont00001808,entity))
        for triple in [(error,RDF.type,BASE.ErrorProcess),(error,BFO.BFO_0000117,judgment),
                (judgment,RDF.type,BASE.ErrorJudgmentAct),(judgment,CCO.ont00001921,URIRef('https://baseballontology.org/data/rule/error')),
                (judgment,CCO.ont00001986,error_decision),(error_decision,RDF.type,BASE.ErrorDecisionICE),
                (error_decision,CCO.ont00001808,error)]:g.add(triple)
        half=URIRef(str(GAME)+'/half');whole=URIRef(str(GAME)+'/runner-trajectory/1');interval=URIRef(str(whole)+'/interval')
        for triple in [(half,RDF.type,BASE.HalfInning),(whole,RDF.type,BFO.BFO_0000015),
                (whole,BFO.BFO_0000057,P1),(whole,BFO.BFO_0000132,half),(whole,BFO.BFO_0000199,interval),
                (interval,RDF.type,BFO.BFO_0000038)]:g.add(triple)
        for episode in (URIRef(str(rr)+'/episode'),URIRef(str(GAME)+'/plate-appearance/1/resolution/episode')):
            g.add((whole,BFO.BFO_0000117,episode))
        for resolution,_,runner_act in list(g.triples((None,BFO.BFO_0000062,None))):
            if resolution==rr:continue
            record=URIRef(str(resolution)+'/source-record');g.add((record,RDF.type,BASE.BaseballEventRecord))
            for entity in (resolution,runner_act):g.add((record,CCO.ont00001808,entity))
        return M.normalize_bindings(bindings(data,[G1]),[G1])

    def test_adjudicated_single_counts_one_safe_history_without_crediting_distance(self):
        from test_batting_progress_players import G1, GAME, P1, PROOF
        rows=self.h10_rows();pa=str(GAME)+'/plate-appearance/0'
        progress=M.batting_progress_evidence(rows)
        self.assertIn(pa,{p['plateAppearance'] for p in progress['unresolvedPlateAppearances']})
        witness=P.adjudicated_single_reach(M,rows)[pa]
        self.assertEqual(witness['otherRunners'],[])
        self.assertEqual(len([v for v in witness['evidence'] if '/runner-record/' in v]),2)
        for resolution in (PROOF,{}):
            for prepared in (False,True):
                inputs=dict(contribution={},progress=progress)
                if prepared:inputs['adjudicatedSingleReach']={pa:witness}
                # The prepared player reader normally receives only scope
                # rows; the owning NiFi preparation supplies its derived
                # positive-existence witness from retained full bindings.
                scope_rows=[r for r in rows if r['kind'] in M._blocks.SCOPE_FIELDS] if prepared else rows
                _,records=P.project(M,graph=G1,scope=SCOPE,rows=scope_rows,
                    proofs=dict(batting=PROOF,run={},resolution=resolution),inputs=inputs,
                    runs={},run_people={},metric_ids={'offensive-reach','tfs','hidden-help-rate'})
                own={r[2]:r for r in records if r[1]==str(P1)}
                self.assertEqual(own['offensive-reach'][3],int(bool(resolution)))
                self.assertEqual(own['tfs'][3],0)
                self.assertEqual(own['hidden-help-rate'][3],0)
                if resolution:self.assertEqual(json.loads(own['offensive-reach'][4]),P.mean(M,[M.Fraction(1),M.Fraction(1),M.Fraction(0)]))

    def test_single_positive_requires_adjudication_identity_and_complete_safe_contact_history(self):
        from test_batting_progress_players import G1, GAME, P1, PROOF
        original=self.h10_rows();pa=str(GAME)+'/plate-appearance/0'
        for change in ('judgment','error-only','fc','no-history','missing-member','duplicate-episode','terminal-out',
                       'contact-batter','independent','incomplete-error','conflicting-end','conflicting-result'):
            rows=copy.deepcopy(original)
            own=[r for r in rows if r['kind']=='runner_movement' and r['plateAppearance']==pa]
            turns=[r for r in rows if r['kind']=='plate_appearance' and r['entity']==pa]
            if change=='judgment':
                for r in turns:r.pop('paResultJudgment',None)
            elif change in ('error-only','fc'):
                for r in turns:
                    if r.get('recognizedBattingResult')=='true':r['paResultType']='https://baseballontology.org/'+('ErrorProcess' if change=='error-only' else 'FieldersChoiceProcess')
            elif change=='no-history':rows=[r for r in rows if r['kind']!='runner_history']
            elif change=='missing-member':rows.append(dict(next(r for r in rows if r['kind']=='runner_history'),episode='missing'))
            elif change=='duplicate-episode':
                duplicate=dict(own[0],entity='duplicate',resolution='duplicate',episode='duplicate-episode',act='duplicate-act')
                rows.append(duplicate);rows.append(dict(next(r for r in rows if r['kind']=='runner_history'),episode='duplicate-episode'))
            elif change=='terminal-out':
                for r in own:r.update(hasOutType='true',hasSafeType='false')
            elif change=='contact-batter':
                for r in own:r['contactBatter']=U+'other'
            elif change=='independent':
                for r in own:r['independentRunningProcess']='unsupported-independent-process'
            elif change=='incomplete-error':next(r for r in own if r.get('secondaryError')).pop('errorDecision')
            elif change=='conflicting-end':own[0]['destinationCode']='3B'
            elif change=='conflicting-result':rows.append(dict(next(r for r in turns if r.get('recognizedBattingResult')=='true'),paResultType='https://baseballontology.org/DoubleProcess'))
            self.assertNotIn(pa,P.adjudicated_single_reach(M,rows),change)
        # A proven batter component cannot settle another runner's unknown
        # contribution; the full PA must remain excluded from Reach.
        rows=copy.deepcopy(original);own=next(r for r in rows if r['kind']=='runner_movement' and r['plateAppearance']==pa)
        other=dict(own,runner=U+'other',resolution='other',entity='other',episode='other-episode',act='other-act')
        for field in ('contactPlay','trajectory','trajectoryHalf','trajectoryInterval'):other.pop(field,None)
        rows.append(other)
        witness=P.adjudicated_single_reach(M,rows)[pa]
        self.assertEqual(witness['otherRunners'],[U+'other'])
        _,records=P.project(M,graph=G1,scope=SCOPE,rows=rows,
            proofs=dict(batting=PROOF,run={},resolution=PROOF),
            inputs=dict(contribution={},progress=M.batting_progress_evidence(rows)),
            runs={},run_people={},metric_ids={'offensive-reach'})
        self.assertEqual(next(r for r in records if r[1]==str(P1))[3],0)

    def test_single_reach_is_prepared_once_from_retained_sql_evidence(self):
        from test_metric_suite_serving import database
        from test_batting_progress_players import G1, P1, PROOF
        rows=self.h10_rows();db=database();self.addCleanup(db.close);P.initialize(db)
        db.execute('CREATE TABLE dashboard_checkpoint(graph_iri TEXT PRIMARY KEY,input_sha256 TEXT,proof_json TEXT)')
        db.execute('INSERT INTO dashboard_checkpoint VALUES (?,?,?)',(G1,'h10-input',M._json(dict(evidenceRows=len(rows)))))
        for row in rows:
            text=M._json(row);db.execute('INSERT INTO metric_suite_evidence VALUES (?,?,?)',(G1,M._hash(text),text))
        for table in ('metric_suite_admission','metric_suite_runner_resolution_admission'):
            text=M._json(PROOF);db.execute(f'INSERT INTO {table} VALUES (?,?,?)',(G1,text,M._hash(text)))
        M._blocks.store_game(M._block_api(),db,G1,rows)
        M._blocks.store_metric(M._block_api(),db,G1,'tfs',dict(contributionInputs={}))
        M._blocks.store_metric(M._block_api(),db,G1,'empty-game-rate',dict(progressInputs=M.batting_progress_evidence(rows)))
        with patch.object(M,'read_results',return_value=[{}]):
            self.assertEqual(P.prepare(M,db,metric_ids={'offensive-reach'})['preparedGames'],1)
        record=db.execute('SELECT complete,aggregate_json FROM dashboard_player_metric WHERE graph_iri=? AND player=?',
            (G1,str(P1))).fetchone()
        self.assertEqual(record[0],1)
        self.assertEqual(json.loads(record[1]),P.mean(M,[M.Fraction(1),M.Fraction(1),M.Fraction(0)]))
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('unchanged product must be reused')):
            self.assertEqual(P.prepare(M,db,metric_ids={'offensive-reach'})['preparedGames'],0)

    def test_aggregate_single_cannot_use_ordinary_safe_credit_before_history_admission(self):
        from test_batting_progress_players import G1, GAME, P1, PROOF
        rows=self.h10_rows();pa=str(GAME)+'/plate-appearance/0'
        for r in rows:
            for field in (*M.ERROR_STEP_FIELDS,'trajectory','trajectoryHalf','trajectoryInterval'):r.pop(field,None)
        # Before secondary-error mapping, ordinary progress sees a safe
        # contact. H10B must still require the complete personal history.
        rows=[r for r in rows if r['kind']!='runner_history']
        progress=M.batting_progress_evidence(rows)
        self.assertEqual(next(p for p in progress['plateAppearances'] if p['plateAppearance']==pa)['reach'],1)
        for prepared in (False,True):
            inputs=dict(contribution={},progress=progress)
            if prepared:inputs.update(adjudicatedSingleReach={},aggregateSingleRecords=sorted(P.aggregate_single_records(rows)))
            scope_rows=[r for r in rows if r['kind'] in M._blocks.SCOPE_FIELDS] if prepared else rows
            _,records=P.project(M,graph=G1,scope=SCOPE,rows=scope_rows,
                proofs=dict(batting=PROOF,run={},resolution=PROOF),inputs=inputs,
                runs={},run_people={},metric_ids={'offensive-reach'})
            self.assertEqual(next(r for r in records if r[1]==str(P1))[3],0)

    def test_batting_exclusions_leave_unrelated_runner_progress_and_conflicts_unresolved(self):
        from test_batting_progress_players import fixture, bindings, G1, GAME, P1, PROOF
        rows=M.normalize_bindings(bindings(fixture(),[G1]),[G1])
        pa=str(GAME)+'/plate-appearance/2'
        template=next(r for r in rows if r['kind']=='runner_movement' and r['plateAppearance']==pa and r['runner']!=str(P1))
        unknown=dict(template,act=pa+'/unknown-act',episode=pa+'/unknown-episode',
            entity=pa+'/unknown-safe',resolution=pa+'/unknown-safe',metricOrigin='2',originCode='2B',destinationCode='3B')
        unknown.pop('independentStealAct');rows.append(unknown)
        progress=M.batting_progress_evidence(rows)
        held=next(p for p in progress['unresolvedPlateAppearances'] if p['plateAppearance']==pa)
        self.assertIn(str(P1),held['possiblePositivePlayers'])
        self.assertEqual(P.batting_credit_exclusions(M,rows)[pa]['reach'],0)
        for resolution in (PROOF,{}):
            _,records=P.project(M,graph=G1,scope=SCOPE,rows=rows,
                proofs=dict(batting=PROOF,run={},resolution=resolution),
                inputs=dict(contribution={},progress=progress),runs={},run_people={},
                metric_ids={'offensive-reach','hidden-help-rate','contribution-path-diversity'})
            own={r[2]:r for r in records if r[1]==str(P1)}
            self.assertEqual(own['offensive-reach'][3],int(bool(resolution)))
            self.assertEqual(own['hidden-help-rate'][3],int(bool(resolution)))
            self.assertEqual(own['contribution-path-diversity'][3],0)
            if resolution:
                self.assertEqual(json.loads(own['offensive-reach'][4]),P.mean(M,[M.Fraction(1),M.Fraction(1),M.Fraction(0)]))
        for field in ('contactPlay','contactBatter','award','awardRule','rbiPlayer','rbiJudgment','rbiDecision','rbiRecord'):
            changed=copy.deepcopy(rows);changed[-1][field]='conflicting-positive-evidence'
            self.assertNotIn(pa,P.batting_credit_exclusions(M,changed),field)
        for field in ('hasOutType','hasSafeType','hasRunType'):
            changed=copy.deepcopy(rows)
            for row in changed:
                if row['kind']=='runner_movement' and row['plateAppearance']==pa and row['runner']==str(P1):
                    row[field]='false' if row[field]=='true' else 'true'
            self.assertNotIn(pa,P.batting_credit_exclusions(M,changed),field)
        missing=[r for r in rows if not (r['kind']=='runner_movement' and r['plateAppearance']==pa and r['runner']==str(P1))]
        self.assertNotIn(pa,P.batting_credit_exclusions(M,missing))
        # An actual out is required for this strikeout projection. A dropped
        # third-strike safe entry is not converted to an out by its result type.
        for kind in ('ErrorProcess','FieldersChoiceProcess','InterferenceProcess','SingleProcess'):
            changed=copy.deepcopy(rows)
            for row in changed:
                if row['kind']=='plate_appearance' and row['entity']==pa and row.get('recognizedBattingResult') in ('true','1'):
                    row['paResultType']='https://baseballontology.org/'+kind
            self.assertEqual(pa in P.batting_credit_exclusions(M,changed),kind!='SingleProcess')

    def test_uncaught_strike_entry_keeps_zero_batting_credit_separate_from_running_weight(self):
        # Retained 822839/60: EG3 proves a wild-pitch safe entry, but the
        # weighted runner reader intentionally has no HOME-to-first weight.
        from test_batting_progress_players import fixture, bindings, G1, GAME, P1, PROOF
        rows=M.normalize_bindings(bindings(fixture(),[G1]),[G1])
        pa=str(GAME)+'/plate-appearance/2'
        entry=next(r for r in rows if r['kind']=='runner_movement'
            and r['plateAppearance']==pa and r['runner']==str(P1))
        entry.update(batter=str(P1),metricOrigin='0',destinationCode='1B',
            destinationBase=str(GAME)+'/base/1',hasSafeType='true',hasOutType='false',hasRunType='false',
            record=pa+'/runner-record',safeJudgment=pa+'/safe-judgment',safeDecision=pa+'/safe-decision',
            independentRunningProcess=pa+'/wild-pitch',independentRunningJudgment=pa+'/wild-pitch-judgment',
            independentRunningDecision=pa+'/wild-pitch-decision',
            independentRunningType='https://baseballontology.org/WildPitchProcess')
        for field in ('originCode','originBase','originDesignation'):entry.pop(field,None)
        for kind in ('WildPitchProcess','PassedBallProcess'):
            entry['independentRunningType']='https://baseballontology.org/'+kind
            progress=M.batting_progress_evidence(rows)
            self.assertIn(pa,{p['plateAppearance'] for p in progress['unresolvedPlateAppearances']})
            self.assertEqual(P.batting_credit_exclusions(M,rows)[pa]['reach'],0)
            for resolution in (PROOF,{}):
                _,records=P.project(M,graph=G1,scope=SCOPE,rows=rows,
                    proofs=dict(batting=PROOF,run={},resolution=resolution),
                    inputs=dict(contribution={},progress=progress),runs={},run_people={},
                    metric_ids={'offensive-reach','hidden-help-rate','contribution-path-diversity'})
                own={r[2]:r for r in records if r[1]==str(P1)}
                for metric in ('offensive-reach','hidden-help-rate'):
                    self.assertEqual(own[metric][3],int(bool(resolution)),(kind,metric))
                self.assertEqual(own['contribution-path-diversity'][3],0)
                if resolution:
                    self.assertEqual(json.loads(own['offensive-reach'][4]),P.mean(M,[M.Fraction(1),M.Fraction(1),M.Fraction(0)]))
                    self.assertEqual(json.loads(own['hidden-help-rate'][4]),P.mean(M,[M.Fraction(1),M.Fraction(0)]))
        for changes in (dict(independentRunningDecision=None),dict(independentRunningType='unknown'),
                        dict(batter=U+'different'),dict(contactPlay='contact'),dict(rbiPlayer=str(P1))):
            changed=copy.deepcopy(rows)
            next(r for r in changed if r['kind']=='runner_movement'
                and r['plateAppearance']==pa and r['runner']==str(P1)).update(changes)
            self.assertNotIn(pa,P.batting_credit_exclusions(M,changed),changes)
        ambiguous=copy.deepcopy(rows)
        actor=next(r for r in ambiguous if r['kind']=='plate_appearance' and r['entity']==pa)
        ambiguous.append(dict(actor,player=U+'replacement',act=pa+'/replacement-act',
            creditedPlayer=str(P1),creditJudgment=pa+'/credit',creditDecision=pa+'/credit-decision',
            creditRecord=pa+'/credit-record'))
        self.assertNotIn(pa,P.batting_credit_exclusions(M,ambiguous))
        unknown=copy.deepcopy(rows)
        next(r for r in unknown if r['kind']=='runner_movement'
            and r['plateAppearance']==pa and r['runner']!=str(P1)).pop('independentStealAct')
        self.assertNotIn(pa,P.batting_credit_exclusions(M,unknown))

    def test_substituted_strikeout_keeps_official_credit_separate_from_actual_out(self):
        # Retained 824674/38 has two actual batters, a terminal participant's
        # Out, and official strikeout credit for the earlier batter. 824915/72
        # additionally has an independently credited steal in that same turn.
        from test_batting_progress_players import fixture, bindings, G1, GAME, P1, PROOF
        rows=M.normalize_bindings(bindings(fixture(),[G1]),[G1])
        pa=str(GAME)+'/plate-appearance/2';replacement=U+'replacement'
        prior=[r for r in rows if r['kind']=='plate_appearance' and r['entity']==pa]
        for row in prior:
            row.update(creditedPlayer=str(P1),creditJudgment=pa+'/credit/judgment',
                creditDecision=pa+'/credit/decision',creditRecord=pa+'/credit/record')
        rows.extend(dict(r,player=replacement,act=pa+'/replacement-act') for r in prior)
        for row in rows:
            if row['kind']=='runner_movement' and row['plateAppearance']==pa and row['runner']==str(P1):
                row['runner']=replacement
        progress=M.batting_progress_evidence(rows)
        held=next(p for p in progress['unresolvedPlateAppearances'] if p['plateAppearance']==pa)
        self.assertEqual(held['gaps'],['AMBIGUOUS_BATTING_CONTRIBUTOR'])
        zero=P.batting_credit_exclusions(M,rows)[pa]
        self.assertEqual((zero['player'],zero['reach']),(str(P1),0))
        for resolution in (PROOF,{}):
            _,records=P.project(M,graph=G1,scope=SCOPE,rows=rows,
                proofs=dict(batting=PROOF,run={},resolution=resolution),
                inputs=dict(contribution={},progress=progress),runs={},run_people={},
                metric_ids={'offensive-reach','hidden-help-rate','contribution-path-diversity'})
            own={r[2]:r for r in records if r[1]==str(P1)}
            self.assertEqual(own['offensive-reach'][3],int(bool(resolution)))
            self.assertEqual(own['hidden-help-rate'][3],int(bool(resolution)))
            self.assertEqual(own['contribution-path-diversity'][3],0)
            if resolution:
                self.assertEqual(json.loads(own['offensive-reach'][4]),P.mean(M,[M.Fraction(1),M.Fraction(1),M.Fraction(0)]))
        for field,value in [('creditedPlayer',replacement),('creditDecision',None)]:
            changed=copy.deepcopy(rows)
            next(r for r in changed if r['kind']=='plate_appearance' and r['entity']==pa
                and r.get('recognizedBattingResult')=='true')[field]=value
            if field=='creditDecision':
                with self.assertRaisesRegex(M.EvidenceError,'Incomplete official PA credit'):
                    P.batting_credit_exclusions(M,changed)
            else:self.assertNotIn(pa,P.batting_credit_exclusions(M,changed),field)
        for changes in [dict(hasOutType='false',hasSafeType='true',destinationCode='1B'),
                        dict(contactPlay='contact'),dict(rbiPlayer=str(P1))]:
            changed=copy.deepcopy(rows)
            for row in changed:
                if row['kind']=='runner_movement' and row['plateAppearance']==pa and row['runner']==replacement:
                    row.update(changes)
            self.assertNotIn(pa,P.batting_credit_exclusions(M,changed),changes)

    def test_reach_zero_uses_explicit_running_only_bound_not_a_strikeout_label(self):
        from rdflib import RDF, URIRef
        from test_batting_progress_players import fixture, bindings, G1, GAME, P1, P2, PROOF
        from runner_pattern_fixture import movement, BASE
        data=fixture();graph=data.graph(G1);pa=URIRef(str(GAME)+'/plate-appearance/2')
        result=URIRef(str(pa)+'/result')
        graph.remove((result,RDF.type,BASE.StrikeoutProcess))
        graph.add((result,RDF.type,BASE.BattedBallOutProcess))
        out=URIRef(str(pa)+'/later-out')
        movement(graph,out,URIRef(str(out)+'/act'),pa,P2,origin=URIRef(str(GAME)+'/base/2'))
        graph.add((out,RDF.type,BASE.OutProcess))
        for unknown_advance in (False,True):
            if unknown_advance:
                safe=URIRef(str(pa)+'/unknown-safe')
                movement(graph,safe,URIRef(str(safe)+'/act'),pa,P2,
                    origin=URIRef(str(GAME)+'/base/2'),destination=URIRef(str(GAME)+'/base/3'))
            rows=M.normalize_bindings(bindings(data,[G1]),[G1])
            progress=M.batting_progress_evidence(rows)
            held=next(p for p in progress['unresolvedPlateAppearances'] if p['plateAppearance']==str(pa))
            self.assertEqual(str(P1) in held['possiblePositivePlayers'],unknown_advance)
            for resolution in (PROOF,{}):
                _,records=P.project(M,graph=G1,scope=SCOPE,rows=rows,
                    proofs=dict(batting=PROOF,run={},resolution=resolution),
                    inputs=dict(contribution={},progress=progress),runs={},run_people={},
                    metric_ids={'offensive-reach','hidden-help-rate','contribution-path-diversity'})
                own={r[2]:r for r in records if r[1]==str(P1)}
                expected=bool(resolution) and not unknown_advance
                self.assertEqual(own['offensive-reach'][3],int(expected))
                self.assertEqual(own['hidden-help-rate'][3],int(expected))
                self.assertEqual(own['contribution-path-diversity'][3],0)
                if expected:
                    self.assertEqual(json.loads(own['offensive-reach'][4]),P.mean(M,[M.Fraction(1),M.Fraction(1),M.Fraction(0)]))
                    self.assertEqual(json.loads(own['hidden-help-rate'][4]),P.mean(M,[M.Fraction(1),M.Fraction(0)]))
            if not unknown_advance:
                _,records=P.project(M,graph=G1,scope=SCOPE,rows=rows,
                    proofs=dict(batting=PROOF,run={},resolution=PROOF),
                    inputs=dict(contribution={},progress=progress,emptyScoring={str(pa):dict(
                        positivePlayers=[str(P1)],possiblePositivePlayers=[str(P2)])}),
                    runs={},run_people={},metric_ids={'offensive-reach'})
                self.assertEqual(next(r for r in records if r[1]==str(P1))[3],0)

    def test_reach_reuses_complete_contribution_without_claiming_running_completeness(self):
        from test_contribution_players import fixture, inputs, BATTER, RUNNER, PROOF, G1, GAME, BASE
        rows=fixture(outs=1,runner_base=1);pa=rows[0]['entity']
        rows[0].update(act=pa+'/batter-act',paResult=pa+'/result',paResultJudgment=pa+'/judgment',
            paResultDecision=pa+'/decision',paResultRecord=pa+'/record',paResultType=BASE+'WalkProcess')
        batter=rows[-1]
        batter.update(hasOutType='false',hasSafeType='true',destinationBase=GAME+'/base/1',
            destinationCode='1B',safeJudgment='batter-safe',safeDecision='batter-decision',
            award=pa+'/result',awardRule='walk-rule')
        runner=dict(batter,runner=RUNNER,act='runner-act',episode='runner-episode',
            resolution='runner-safe',entity='runner-safe',originDesignation='origin',
            originBase=GAME+'/base/1',originCode='1B',destinationBase=GAME+'/base/2',destinationCode='2B')
        for key in ('award','awardRule'):runner.pop(key)
        rows.append(runner)
        rows.extend(dict(kind='player_team_game',graph=G1,game=GAME,player=player,team='team',teamRole='role')
            for player in (BATTER,RUNNER))
        progress=M.batting_progress_evidence(rows)
        before=copy.deepcopy(progress)
        self.assertEqual(progress['unresolvedPlateAppearances'][0]['gaps'],['UNRESOLVED_PROGRESS_ATTRIBUTION'])
        contribution=inputs(rows,runner_boundary_admission=dict(PROOF,awardAttributionComplete=True))
        self.assertTrue(contribution['complete'])
        self.assertIsNone(contribution['plateAppearances'][0]['comparisonState'])
        for batting,resolution,score,expected in (
                (PROOF,PROOF,contribution,1),
                (PROOF,{},contribution,0),
                ({},PROOF,contribution,0),
                (PROOF,PROOF,inputs(rows),0)):
            _,records=P.project(M,graph=G1,scope=SCOPE,rows=rows,
                proofs=dict(batting=batting,run={},resolution=resolution),
                inputs=dict(contribution=score,progress=progress),runs={},run_people={},
                metric_ids={'offensive-reach','hidden-help-rate','contribution-path-diversity'})
            own={r[2]:r for r in records if r[1]==BATTER}
            self.assertEqual(own['offensive-reach'][3],expected)
            self.assertEqual(own['hidden-help-rate'][3],expected)
            self.assertEqual(own['contribution-path-diversity'][3],0)
            if expected:
                self.assertEqual(json.loads(own['offensive-reach'][4]),P.mean(M,[M.Fraction(1)]))
                self.assertEqual(json.loads(own['hidden-help-rate'][4]),P.zero())
        self.assertEqual(progress,before)

    def test_batter_out_and_safe_advance_reach_the_rate_projection_as_zero_runner_loss(self):
        from test_contribution_players import fixture, inputs, BATTER, RUNNER, PROOF, G1, GAME
        evidence=fixture(outs=1,runner_base=2);pa=evidence[0]['entity']
        evidence[0].update(act=pa+'/batter-act',paResult=pa+'/result',paResultJudgment=pa+'/judgment',
            paResultDecision=pa+'/decision',paResultRecord=pa+'/record')
        evidence.append(dict(evidence[-1],runner=RUNNER,entity=pa+'/safe',resolution=pa+'/safe',
            act=pa+'/runner-act',episode=pa+'/runner-episode',metricOrigin='2',
            originDesignation=pa+'/origin',originBase=GAME+'/base/2',originCode='2B',
            originRecord=pa+'/runner-record',hasOutType='false',hasSafeType='true',
            destinationCode='3B',destinationBase=GAME+'/base/3',
            safeJudgment=pa+'/safe-judgment',safeDecision=pa+'/safe-decision'))
        evidence.extend(dict(kind='player_team_game',graph=G1,game=GAME,player=player,team='team',teamRole='role')
            for player in (BATTER,RUNNER))
        score=inputs(evidence)
        _,records=P.project(M,graph=G1,scope=SCOPE,rows=evidence,
            proofs=dict(batting=PROOF,run={},resolution=PROOF),
            inputs=dict(contribution=score,progress={}),runs={},run_people={},
            metric_ids={'rally-kill-rate','rally-kill-severity','tfs'})
        own={r[2]:r for r in records if r[1]==BATTER}
        self.assertEqual(own['tfs'][3],0)
        for metric in ('rally-kill-rate','rally-kill-severity'):
            self.assertEqual(own[metric][3],1)
            self.assertEqual(json.loads(own[metric][4]),dict(kind='mean',sum=M.exact(0),count=1))

    def test_zero_out_turns_complete_only_the_erosion_projection(self):
        from test_contribution_players import fixture, inputs, qualification, BATTER, PROOF, G1
        evidence=fixture();score=inputs(evidence);first=evidence[0]['entity'];second=first+'/second'
        q=qualification(score);q['participation'][0]['plateAppearances']=2
        q['expectedObservations'].append(dict(q['expectedObservations'][0],plateAppearance=second))
        evidence.append(dict(kind='player_team_game',graph=G1,game='game',player=BATTER,team='team',teamRole='role'))
        for available in (True,False):
            score['zeroOutPlateAppearances']=[second] if available else []
            with patch.object(P,'qualification',return_value=q):
                _,records=P.project(M,graph=G1,scope=SCOPE,rows=evidence,
                    proofs=dict(batting=PROOF,run={},resolution={}),
                    inputs=dict(contribution=score,progress={}),runs={},run_people={},
                    metric_ids={'opportunity-erosion','tfs'})
            result={r[2]:r for r in records}
            self.assertEqual(result['tfs'][3],0)
            self.assertEqual(result['opportunity-erosion'][3],int(available))
            if available:
                self.assertEqual(json.loads(result['opportunity-erosion'][4]),
                    dict(kind='mean',sum=M.exact(1),count=2))

    def test_runner_out_metrics_do_not_require_an_unknown_progress_weight(self):
        from test_contribution_players import fixture, inputs, qualification, BATTER, PROOF, G1
        evidence=fixture();score=inputs(evidence);q=qualification(score)
        pa=evidence[0]['entity']
        evidence.append(dict(kind='player_team_game',graph=G1,game='game',player=BATTER,team='team',teamRole='role'))
        score.update(complete=False,plateAppearances=[],runnerOutPlateAppearances=[dict(
            plateAppearance=pa,player=BATTER,runnerOnBase=True,existingRunnerOuts=0,existingDestruction=M.exact(0))])
        for on_base,complete,count in [(True,1,1),(False,1,0),(None,0,0)]:
            score['runnerOutPlateAppearances'][0]['runnerOnBase']=on_base
            with patch.object(P,'qualification',return_value=q):
                _,records=P.project(M,graph=G1,scope=SCOPE,rows=evidence,
                    proofs=dict(batting=PROOF,run={},resolution={}),inputs=dict(contribution=score,progress={}),
                    runs={},run_people={},metric_ids={'rally-kill-rate','rally-kill-severity','tfs'})
            result={r[2]:r for r in records}
            self.assertEqual(result['tfs'][3],0)
            for metric in ('rally-kill-rate','rally-kill-severity'):
                self.assertEqual(result[metric][3],complete)
                self.assertEqual(json.loads(result[metric][4]),dict(kind='mean',sum=M.exact(0),count=count))
        score['runnerOutPlateAppearances']=[dict(plateAppearance=pa,player=BATTER,runnerOnBase=True,runnerOutOccurred=True)]
        with patch.object(P,'qualification',return_value=q):
            _,records=P.project(M,graph=G1,scope=SCOPE,rows=evidence,
                proofs=dict(batting=PROOF,run={},resolution={}),inputs=dict(contribution=score,progress={}),
                runs={},run_people={},metric_ids={'rally-kill-rate','rally-kill-severity'})
        result={r[2]:r for r in records}
        self.assertEqual(result['rally-kill-severity'][3],0)
        self.assertEqual(result['rally-kill-rate'][3],1)
        self.assertEqual(json.loads(result['rally-kill-rate'][4]),dict(kind='mean',sum=M.exact(1),count=1))

    def test_independent_erosion_component_keeps_the_same_pa_denominator(self):
        from test_contribution_players import fixture, inputs, qualification, BATTER, PROOF, G1
        evidence=fixture();score=inputs(evidence);q=qualification(score);pa=evidence[0]['entity']
        evidence.append(dict(kind='player_team_game',graph=G1,game='game',player=BATTER,team='team',teamRole='role'))
        score.update(complete=False,plateAppearances=[],erosionPlateAppearances=[dict(
            plateAppearance=pa,player=BATTER,erosion=M.exact(M.Fraction(1,2)))])
        for owner,expected in ((BATTER,1),(U+'another',0)):
            score['erosionPlateAppearances'][0]['player']=owner
            with patch.object(P,'qualification',return_value=q):
                _,records=P.project(M,graph=G1,scope=SCOPE,rows=evidence,
                    proofs=dict(batting=PROOF,run={},resolution={}),inputs=dict(contribution=score,progress={}),
                    runs={},run_people={},metric_ids={'opportunity-erosion','tfs'})
            result={r[2]:r for r in records}
            self.assertEqual(result['tfs'][3],0)
            self.assertEqual(result['opportunity-erosion'][3],expected)
            if expected:self.assertEqual(json.loads(result['opportunity-erosion'][4]),
                dict(kind='mean',sum=M.exact(M.Fraction(1,2)),count=1))

    def test_empty_negative_needs_every_team_turn_but_not_opponents(self):
        graph=G+'1';game='game'
        proof=dict(status='admitted',sourceReconciled=True,graphConforms=True)
        rows=[];pas=[]
        for i in (1,2,3):
            player=U+str(i);pa='pa'+str(i)
            rows.extend([dict(kind='player_team_game',player=player,graph=graph,game=game,
                              team='home' if i<3 else 'away',teamRole='role'),
                dict(kind='plate_appearance',entity=pa,graph=graph,game=game,player=player,act='act'+str(i),
                     recognizedBattingResult='true',paResult='result'+str(i),paResultType='type',
                     paResultJudgment='judgment',paResultDecision='decision',paResultRecord='record')])
            pas.append(dict(graph=graph,game=game,plateAppearance=pa,player=player,officialResult=True,
                reach=0,batterPositive=False,otherPositivePlayers=[],independentPositive=[],independentEpisodes=[],
                independentEpisodeGaps=[],positiveChannels=[]))
        original=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            paResolutions=dict(plateAppearances=[dict(plateAppearance='pa'+str(i),
                status='admitted' if i<3 else 'withheld') for i in (1,2,3)]))
        for case,expected in [('opponent',1),('teammate',0),('called-game-binary-only',1),('interrupted',0),('unknown-owner',0),
                              ('conflicting-team',0),('incomplete-inventory',0),('running-uncertainty',0)]:
            with self.subTest(case=case):
                individual=copy.deepcopy(original);evidence=copy.deepcopy(rows);progress=copy.deepcopy(pas)
                if case=='teammate':individual['paResolutions']['plateAppearances'][1]['status']='withheld'
                if case=='called-game-binary-only':
                    individual['paResolutions']['plateAppearances'][1].update(status='withheld',emptyGameStatus='admitted')
                if case=='interrupted':
                    evidence.append(dict(kind='plate_appearance',entity='interrupted',graph=graph,game=game,player=U+'2'))
                    progress.append(dict(progress[1],plateAppearance='interrupted',officialResult=False))
                if case=='unknown-owner':evidence[-1].pop('player')
                if case=='conflicting-team':evidence.append(dict(evidence[-1],entity='pa1'))
                if case=='incomplete-inventory':individual['plateAppearanceInventoryComplete']=False
                if case=='running-uncertainty':
                    progress[1]['unresolvedRunningPositivePlayers']=[U+'1']
                    progress[1]['independentEpisodeGaps']=['RUNNING_ATTRIBUTION']
                # B1 is independently admitted. Do not make a deliberately
                # ambiguous ownership mutation fail before testing C2 scoping.
                with patch.object(P,'qualification',return_value=dict(
                        participation=[dict(player=U+str(i),plateAppearances=1) for i in (1,2,3)],
                        expectedObservations=[dict(player=U+str(i),plateAppearance='pa'+str(i)) for i in (1,2,3)])):
                    _,records=P.project(M,graph=graph,scope=SCOPE,rows=evidence,
                        proofs=dict(batting=proof,run={},resolution={},players=individual),
                        inputs=dict(contribution={},progress=dict(plateAppearances=progress,unresolvedPlateAppearances=[]),defense={}),
                        runs={metric:{} for metric in P.RUNS},run_people={})
                empty={r[1]:r for r in records if r[2]=='empty-game-rate'}
                self.assertEqual(empty[U+'1'][3],expected)
                self.assertEqual(empty[U+'3'][3],0)
                if expected:self.assertEqual(json.loads(empty[U+'1'][4]),dict(kind='count',count=1,eligibleGames=1))
                mix={r[1]:r for r in records if r[2]=='contribution-path-diversity'}
                self.assertEqual(mix[U+'1'][3],0 if case=='called-game-binary-only' else expected)
                self.assertEqual(mix[U+'3'][3],0)

    def test_empty_scope_upgrade_reuses_unaffected_products(self):
        db=self.db()
        for i in (1,2):
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                (M._hash('source-'+str(i)+P.PREVIOUS_EMPTY_SCOPE_VERSION),G+str(i)))
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('unchanged complete census')):
            self.assertEqual(P.prepare(M,db)['preparedGames'],0)

    def test_empty_scope_upgrade_reprojects_existing_partial_census_once(self):
        db=self.db();graph=G+'1'
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            paResolutions=dict(plateAppearances=[dict(plateAppearance='pa1',status='admitted')]))
        db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
            (M._hash('source-1'+P.PREVIOUS_EMPTY_SCOPE_VERSION+M._hash(M._json(individual))),graph))
        for table in ('metric_suite_admission','metric_suite_run_admission','metric_suite_runner_resolution_admission','metric_suite_boundary_admission'):
            db.execute(f'CREATE TABLE {table}(graph_iri TEXT,proof_json TEXT,proof_sha256 TEXT)')
        text=M._json(dict(status='withheld'))
        db.execute('INSERT INTO metric_suite_runner_resolution_admission VALUES (?,?,?)',(graph,text,M._hash(text)))
        with patch.object(M._blocks,'read_scope',return_value=[]) as read, \
             patch.object(M._blocks,'read_inputs',return_value={graph:dict(independentDamageComplete=True)}), \
             patch.object(M,'read_results',return_value=[{}]), \
             patch.object(P,'project',return_value=([],[])):
            self.assertEqual(P.prepare(M,db,player_admissions={graph:individual})['preparedGames'],1)
            self.assertEqual(P.prepare(M,db,player_admissions={graph:individual})['preparedGames'],0)
        self.assertEqual(read.call_count,1)

    def test_empty_game_eligibility_does_not_require_a_rate_denominator(self):
        from test_batting_progress_players import fixture, bindings, G1, P1, PROOF
        rows=M.normalize_bindings(bindings(fixture(),[G1]),[G1])
        progress=M.batting_progress_evidence(rows);person=str(P1)
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            players=[dict(player=person,status='withheld')],eligiblePlayers=[person])
        def project(evidence,proof=individual):
            people,records=P.project(M,graph=str(G1),scope=SCOPE,rows=rows,
                proofs=dict(batting={},run=PROOF,resolution=PROOF,players=proof),
                inputs=dict(contribution={},progress=evidence,defense={}),
                runs={metric:{} for metric in P.RUNS},run_people={})
            self.assertIsNone(next(r[3] for r in people if r[1]==person))
            return {r[2]:r for r in records if r[1]==person}
        records=project(progress)
        self.assertEqual(records['empty-game-rate'][3],1)
        self.assertEqual(json.loads(records['empty-game-rate'][4]),dict(kind='count',count=0,eligibleGames=1))
        self.assertEqual(records['empty-game-damage'][3],1)
        self.assertEqual(json.loads(records['empty-game-damage'][4]),P.zero())
        self.assertEqual(records['offensive-reach'][3],0)
        self.assertEqual(records['tfs'][3],0)
        self.assertEqual(project(progress,dict(individual,eligiblePlayers=[]))['empty-game-rate'][3],0)
        self.assertEqual(project(progress,dict(individual,eligiblePlayers=[]))['empty-game-damage'][3],0)
        # A negative needs the entire turn inventory, not just one known PA.
        negative=copy.deepcopy(progress)
        for pa in negative['plateAppearances']:
            pa.update(reach=0,batterPositive=False,otherPositivePlayers=[],independentPositive=[],positiveChannels=[])
        records=project(negative)
        self.assertEqual(records['empty-game-rate'][3],1)
        self.assertEqual(json.loads(records['empty-game-rate'][4]),dict(kind='count',count=1,eligibleGames=1))
        self.assertEqual(records['empty-game-damage'][3],0)
        self.assertEqual(project(negative,dict(individual,plateAppearanceInventoryComplete=False))['empty-game-rate'][3],0)
        negative['plateAppearances'].pop()
        self.assertEqual(project(negative)['empty-game-rate'][3],0)
        self.assertEqual(project(negative)['empty-game-damage'][3],0)

    def test_eligibility_upgrade_reuses_unchanged_player_proofs(self):
        db=self.db()
        for i in (1,2):
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                (M._hash('source-'+str(i)+P.PREVIOUS_EMPTY_ELIGIBILITY_VERSION),G+str(i)))
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('no changed eligibility proof')):
            self.assertEqual(P.prepare(M,db)['preparedGames'],0)

    def test_current_partition_key_cannot_preserve_retired_empty_game_refusal(self):
        db=self.db()
        db.execute("INSERT OR REPLACE INTO dashboard_player_metric VALUES (?,?,?,?,?,?)",
            (G+'1',U+'1','empty-game-rate',0,M._json(P.zero()),'OFFICIAL_PA_POPULATION'))
        for table in ('metric_suite_admission','metric_suite_run_admission','metric_suite_runner_resolution_admission','metric_suite_boundary_admission'):
            db.execute(f'CREATE TABLE {table}(graph_iri TEXT,proof_json TEXT,proof_sha256 TEXT)')
        with patch.object(M._blocks,'read_scope',return_value=[]) as read, \
             patch.object(M._blocks,'read_inputs',return_value={G+'1':dict(independentDamageComplete=True)}), \
             patch.object(M,'read_results',return_value=[{}]), \
             patch.object(P,'project',return_value=([],[])) as project:
            self.assertEqual(P.prepare(M,db)['preparedGames'],1)
        self.assertEqual(read.call_args.args[-1],[G+'1']);self.assertEqual(project.call_count,1)

    def test_running_channel_gap_does_not_exclude_unrelated_players(self):
        graph=G+'1';game='https://baseballontology.org/data/game/1'
        proof=dict(status='admitted',sourceReconciled=True,graphConforms=True)
        rows=[];pas=[]
        for i in (1,2,3):
            player=U+str(i);pa='pa'+str(i)
            rows.extend([dict(kind='player_team_game',player=player,graph=graph,game=game,team='team',teamRole='role'),
                dict(kind='plate_appearance',entity=pa,graph=graph,game=game,player=player,act='act'+str(i),
                    recognizedBattingResult='true',paResult='result'+str(i),paResultType='type',paResultJudgment='judgment',
                    paResultDecision='decision',paResultRecord='record')])
            pas.append(dict(graph=graph,game=game,plateAppearance=pa,player=player,officialResult=True,
                reach=1,batterPositive=True,otherPositivePlayers=[],independentPositive=[],independentEpisodes=[],
                independentEpisodeGaps=['UNRESOLVED_RUNNING_EPISODE_ATTRIBUTION'] if i==1 else [],
                positiveChannels=[dict(player=player,play=pa,channel='batter_self')]))
        rows.append(dict(kind='runner_movement',graph=graph,game=game,plateAppearance='pa1',runner=U+'2'))
        progress=dict(plateAppearances=pas,unresolvedPlateAppearances=[])
        bounded=P.channel_gap_players(rows,progress)
        self.assertEqual(bounded,{'pa1':[U+'1',U+'2']})
        for bounds,admission,expected in (({},proof,0),(bounded,proof,1),(bounded,{},0)):
            _,records=P.project(M,graph=graph,scope=SCOPE,rows=rows,
                proofs=dict(batting=proof,run={},resolution=admission),
                inputs=dict(contribution={},progress=progress,defense={},channelGapPlayers=bounds),
                runs={metric:{} for metric in P.RUNS},run_people={})
            mixed={r[1]:r for r in records if r[2]=='contribution-path-diversity'}
            self.assertEqual(mixed[U+'3'][3],expected)
            self.assertEqual(mixed[U+'1'][3],0)
            self.assertEqual(mixed[U+'2'][3],0)
            self.assertEqual(json.loads(mixed[U+'3'][4]),dict(kind='channel_entropy',channelCounts=[1,0,0],independentRunningEpisodes=0))
        rows[-1].pop('runner')
        self.assertEqual(P.channel_gap_players(rows,progress),{})

    def test_channel_upgrade_reuses_unaffected_player_products(self):
        db=self.db()
        for i in (1,2):
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                (M._hash('source-'+str(i)+P.PREVIOUS_CHANNEL_VERSION),G+str(i)))
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('no unchanged projection')):
            self.assertEqual(P.prepare(M,db)['preparedGames'],0)
        self.assertEqual(dict(db.execute('SELECT * FROM dashboard_player_partition')),
                         {G+str(i):M._hash('source-'+str(i)+P.fingerprint()) for i in (1,2)})

    def test_binary_help_keeps_exact_denominator_despite_unrelated_unknown_progress(self):
        from test_batting_progress_players import fixture, bindings, G1, GAME, P1, PROOF
        rows=M.normalize_bindings(bindings(fixture(),[G1]),[G1])
        pa0=str(GAME)+'/plate-appearance/0';pa1=str(GAME)+'/plate-appearance/1'
        for pa in (pa0,pa1):
            known=next(r for r in rows if r['kind']=='runner_movement' and r['plateAppearance']==pa)
            unknown=dict(known,runner=U+'3',act=pa+'/unknown-act',episode=pa+'/unknown-episode',
                entity=pa+'/unknown-result',resolution=pa+'/unknown-result',metricOrigin='1',originCode='1B',
                hasOutType='false',hasSafeType='true',hasRunType='false',destinationCode='2B')
            unknown.pop('contactPlay',None);rows.append(unknown)
        progress=M.batting_progress_evidence(rows)
        self.assertEqual({r['plateAppearance'] for r in progress['unresolvedPlateAppearances']},{pa0,pa1})
        binary=P.binary_help_inputs(M,rows,progress)
        self.assertEqual(binary[pa0],dict(player=str(P1),eligible=False,positive=True))
        self.assertEqual(binary[pa1],dict(player=str(P1),eligible=True,value=1,positive=True))
        for resolution,expected in ((PROOF,1),({},0)):
            _,records=P.project(M,graph=str(G1),scope=SCOPE,rows=rows,
                proofs=dict(batting=PROOF,run={},resolution=resolution),
                inputs=dict(contribution={},progress=progress,defense={},binaryHelp=binary),
                runs={metric:{} for metric in P.RUNS},run_people={})
            by_key={(r[1],r[2]):r for r in records}
            help_row=by_key[(str(P1),'hidden-help-rate')]
            self.assertEqual(help_row[3],expected)
            self.assertEqual(json.loads(help_row[4]),P.mean(M,[M.Fraction(1),M.Fraction(0)]))
            self.assertEqual(by_key[(str(P1),'offensive-reach')][3],0)
            self.assertEqual(by_key[(str(P1),'tfs')][3],0)
            self.assertEqual(by_key[(str(P1),'empty-game-rate')][3],expected)
        # If every other advance lacks attribution, Help is still unknown.
        unknown=copy.deepcopy(rows)
        for row in unknown:
            if row['kind']=='runner_movement' and row['plateAppearance']==pa1 and row.get('runner')!=str(P1):
                row.pop('contactPlay',None)
        self.assertNotIn(pa1,P.binary_help_inputs(M,unknown,M.batting_progress_evidence(unknown)))
        # An unknown batter's own progress cannot establish Help eligibility.
        unknown=copy.deepcopy(rows)
        for row in unknown:
            if row['kind']=='runner_movement' and row['plateAppearance']==pa1 and row.get('runner')==str(P1):
                row.update(hasOutType='false',hasSafeType='true',destinationCode='1B')
                row.pop('contactPlay',None)
        self.assertNotIn(pa1,P.binary_help_inputs(M,unknown,M.batting_progress_evidence(unknown)))

    def db(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        db.executescript('''CREATE TABLE game_dimension(graph_iri TEXT PRIMARY KEY,official_date TEXT,game_set TEXT);
            CREATE TABLE dashboard_checkpoint(graph_iri TEXT PRIMARY KEY,input_sha256 TEXT);
            CREATE TABLE metric_suite_schedule_coverage(official_date TEXT,proof_json TEXT,proof_sha256 TEXT);''')
        P.initialize(db)
        for day,pk in [('2026-09-01','1'),('2026-09-02','2')]:
            graph=G+pk;db.execute('INSERT INTO game_dimension VALUES (?,?,?)',(graph,day,'regular_season'))
            db.execute('INSERT INTO dashboard_checkpoint VALUES (?,?)',(graph,'source-'+pk))
            db.execute('INSERT INTO dashboard_player_partition VALUES (?,?)',(graph,M._hash('source-'+pk+P.fingerprint())))
            proof=M._json(dict(completeResponse=True,games=[dict(gamePk=pk,gameType='R',final=True,unplayed=False)]))
            db.execute('INSERT INTO metric_suite_schedule_coverage VALUES (?,?,?)',(day,proof,M._hash(proof)))
            for player in (U+'1',U+'2'):
                db.execute('INSERT INTO dashboard_player_game VALUES (?,?,?,?,?)',(graph,player,'team',4,1))
        return db

    def test_binary_help_upgrade_reuses_unaffected_sql_partitions(self):
        db=self.db()
        db.execute('CREATE TABLE metric_suite_input_state(graph_iri TEXT,family TEXT,state_json TEXT,state_sha256 TEXT)')
        db.execute('CREATE TABLE metric_suite_runner_resolution_admission(graph_iri TEXT,proof_json TEXT,proof_sha256 TEXT)')
        for i in (1,2):
            graph=G+str(i)
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                       (M._hash('source-'+str(i)+P.PREVIOUS_HELP_VERSION),graph))
            state=M._json(dict(unresolvedPlateAppearances=[] if i==1 else [
                dict(plateAppearance='pa',player=U+'1',officialResult=True)]))
            db.execute('INSERT INTO metric_suite_input_state VALUES (?,?,?,?)',(graph,'progress',state,M._hash(state)))
            proof=M._json(dict(status='withheld'))
            db.execute('INSERT INTO metric_suite_runner_resolution_admission VALUES (?,?,?)',(graph,proof,M._hash(proof)))
            db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                       (graph,U+'1','hidden-help-rate',int(i==1),M._json(P.zero()),None if i==1 else 'COMPLETE_PA_PROGRESS'))
        before=db.execute('SELECT * FROM dashboard_player_metric').fetchall()
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('must reuse unaffected products')):
            result=P.prepare(M,db)
        self.assertEqual((result['preparedGames'],result['reusedGames']),(0,2))
        self.assertEqual(before,db.execute('SELECT * FROM dashboard_player_metric').fetchall())
        self.assertEqual(dict(db.execute('SELECT * FROM dashboard_player_partition')),
                         {G+str(i):M._hash('source-'+str(i)+P.fingerprint()) for i in (1,2)})

    def test_ambiguous_batter_does_not_withhold_an_uninvolved_players_empty_game(self):
        graph=G+'1';game='game';proof=dict(status='admitted',sourceReconciled=True,graphConforms=True)
        rows=[dict(kind='player_team_game',player=U+str(i),graph=graph,game=game,team='team',teamRole='role')
              for i in (1,2,3)]
        for i in (1,2,3):
            rows.append(dict(kind='plate_appearance',entity='pa1' if i==1 else 'pa2',graph=graph,game=game,
                player=U+str(i),act='act'+str(i),recognizedBattingResult='true',paResult='result',
                paResultType='type',paResultJudgment='judgment',paResultDecision='decision',paResultRecord='record'))
        movement=dict(kind='runner_movement',plateAppearance='pa2',runner=U+'2')
        progress=dict(plateAppearances=[dict(graph=graph,game=game,plateAppearance='pa1',player=U+'1',
            officialResult=True,reach=0,batterPositive=False,otherPositivePlayers=[],independentPositive=[],
            positiveChannels=[],independentEpisodes=[],independentEpisodeGaps=[])],unresolvedPlateAppearances=[
                dict(graph=graph,plateAppearance='pa2',gaps=['AMBIGUOUS_BATTING_CONTRIBUTOR'])])
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            players=[dict(player=U+str(i),status='admitted' if i==1 else 'withheld') for i in (1,2,3)])
        for case,expected in [('bounded',1),('uninformed',0),('involved',0),('missing-runner',0),
                              ('missing-batter',0),('missing-movement',0),('unverified-census',0),
                              ('out-only',1),('out-conflict',0),('out-only-unverified',0),
                              ('excluded-batting',1),('excluded-batting-conflict',0),
                              ('excluded-batting-runner',0),('excluded-batting-unverified',0)]:
            evidence=copy.deepcopy(rows)+[dict(movement)]
            if case=='involved':evidence[-1]['runner']=U+'1'
            if case.startswith('out-'):
                evidence[-1].update(runner=U+'1',hasOutType='true',hasSafeType='false',hasRunType='false')
                if case=='out-conflict':evidence[-1]['hasSafeType']='true'
            if case.startswith('excluded-batting'):
                evidence.append(dict(rows[-1],player=U+'1'))
                for row in evidence:
                    if row.get('entity')=='pa2':row['paResultType']='https://baseballontology.org/ErrorProcess'
                if case=='excluded-batting-conflict':evidence[-1]['paResultType']='https://baseballontology.org/SingleProcess'
                if case=='excluded-batting-runner':evidence[-2]['runner']=U+'1'
            if case=='missing-runner':evidence[-1].pop('runner')
            if case=='missing-batter':evidence[-2].pop('player')
            if case=='missing-movement':evidence.pop()
            bounded=P.ambiguous_progress_players(evidence,progress)
            if case=='bounded':self.assertEqual(bounded,{'pa2':[U+'2',U+'3']})
            inputs=dict(contribution={},progress=progress,defense={})
            if case!='uninformed':
                inputs['ambiguousProgressPlayers']=bounded
                inputs['ambiguousEmptyPositivePlayers']=P.ambiguous_progress_players(evidence,progress,positive_only=True,
                    excluded_result_types=M.policies()['batterProgressExcludedResultTypes'])
            _,records=P.project(M,graph=graph,scope=SCOPE,rows=rows,
                proofs=dict(batting={},run=proof,resolution={} if case in {'unverified-census','out-only-unverified','excluded-batting-unverified'} else proof,players=individual),
                inputs=inputs,runs={m:{} for m in P.RUNS},run_people={})
            records={(r[1],r[2]):r for r in records}
            row=records[(U+'1','empty-game-rate')]
            self.assertEqual(row[3],expected,case)
            if expected:self.assertEqual(json.loads(row[4]),dict(kind='count',count=1,eligibleGames=1))
            if case in {'out-only','excluded-batting'}:self.assertEqual(records[(U+'1','contribution-path-diversity')][3],0)
            for player in (U+'2',U+'3'):
                self.assertEqual(records[(player,'empty-game-rate')][3],0,case)
                self.assertEqual(records[(player,'offensive-reach')][3],0,case)
        self.assertNotIn('possiblePositivePlayers',progress['unresolvedPlateAppearances'][0])

    def test_mix_census_isolates_ambiguous_turn_without_dropping_player_observations(self):
        # 824051/43 has official PA credit but multiple actual batters. Its
        # absent progress classification must not invalidate every other PA.
        graph=G+'1';game='game';proof=dict(status='admitted',sourceReconciled=True,graphConforms=True)
        rows=[dict(kind='player_team_game',entity=U+str(i),player=U+str(i),graph=graph,
                   game=game,team='team',teamRole='role') for i in range(1,6)]
        for pa,player in [('pa1',1),('pa2',2),('pa2',3),('pa3',2),('pa4',4),('pa5',5)]:
            row=dict(kind='plate_appearance',entity=pa,graph=graph,game=game,player=U+str(player),
                act=pa+'-act-'+str(player),recognizedBattingResult='true',paResult=pa+'-result',
                paResultType='type',paResultJudgment='judgment',paResultDecision='decision',paResultRecord='record')
            if pa=='pa2':row.update(creditedPlayer=U+'2',creditJudgment='credit-judgment',
                creditDecision='credit-decision',creditRecord='credit-record')
            rows.append(row)
        progress=dict(plateAppearances=[dict(graph=graph,game=game,plateAppearance=pa,player=U+str(player),
            officialResult=True,reach=1,batterPositive=True,otherPositivePlayers=[],independentPositive=[],
            positiveChannels=[dict(player=U+str(player),play=pa,channel='batter_self')],
            independentEpisodes=[],independentEpisodeGaps=[]) for pa,player in [('pa1',1),('pa3',2),('pa4',4),('pa5',5)]],
            unresolvedPlateAppearances=[dict(graph=graph,plateAppearance='pa2',gaps=['AMBIGUOUS_BATTING_CONTRIBUTOR'])])
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            players=[dict(player=U+str(i),status='admitted') for i in range(1,6)])
        for case in ('bounded','unknown-runner','omitted-turn'):
            selected=copy.deepcopy(progress)
            if case=='omitted-turn':selected['unresolvedPlateAppearances']=[]
            evidence=copy.deepcopy(rows)+[dict(kind='runner_movement',plateAppearance='pa2',runner=U+'4')]
            if case=='unknown-runner':evidence[-1].pop('runner')
            _,records=P.project(M,graph=graph,scope=SCOPE,rows=rows,
                proofs=dict(batting={},run=proof,resolution=proof,players=individual),
                inputs=dict(contribution={},progress=selected,
                    ambiguousProgressPlayers=P.ambiguous_progress_players(evidence,selected)),
                runs={},run_people={},metric_ids={'contribution-path-diversity'})
            actual={r[1]:r for r in records}
            self.assertEqual({p for p,r in actual.items() if r[3]},
                             {U+'1',U+'5'} if case=='bounded' else set(),case)
            if case=='bounded':
                self.assertEqual(json.loads(actual[U+'1'][4])['channelCounts'],[1,0,0])
                self.assertEqual(json.loads(actual[U+'2'][4])['channelCounts'],[1,0,0])
                self.assertEqual(actual[U+'2'][3],0)  # Its known PA is not a substitute for both PAs.

    def test_ambiguity_upgrade_reuses_unaffected_games_and_reprojects_affected_game(self):
        db=self.db()
        db.execute('CREATE TABLE metric_suite_input_state(graph_iri TEXT,family TEXT,state_json TEXT,state_sha256 TEXT)')
        for i in (1,2):
            graph=G+str(i)
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                       (M._hash('source-'+str(i)+P.PREVIOUS_AMBIGUOUS_OUT_VERSION),graph))
            state=M._json(dict(unresolvedPlateAppearances=[] if i==1 else [
                dict(plateAppearance='pa2',gaps=['AMBIGUOUS_BATTING_CONTRIBUTOR'])]))
            db.execute('INSERT INTO metric_suite_input_state VALUES (?,?,?,?)',(graph,'progress',state,M._hash(state)))
        with patch.object(M._blocks,'read_scope',side_effect=RuntimeError('affected game needs retained evidence')) as read:
            with self.assertRaisesRegex(RuntimeError,'affected game needs retained evidence'):P.prepare(M,db)
        self.assertEqual(read.call_count,1)
        self.assertEqual(read.call_args.args[2],[G+'2'])
        partitions=dict(db.execute('SELECT * FROM dashboard_player_partition'))
        self.assertEqual(partitions[G+'1'],M._hash('source-1'+P.fingerprint()))
        self.assertEqual(partitions[G+'2'],M._hash('source-2'+P.PREVIOUS_AMBIGUOUS_OUT_VERSION))

    def test_one_incomplete_game_excludes_whole_player_not_the_other_player(self):
        db=self.db()
        for graph,player,complete,total,count in [(G+'1',U+'1',1,100,4),(G+'2',U+'1',0,0,0),
                                                (G+'1',U+'2',1,3,1),(G+'2',U+'2',1,6,3)]:
            db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                (graph,player,'tfs',complete,M._json(dict(kind='mean',sum=M.exact(total),count=count)),None if complete else 'MISSING_PA'))
        result=P.query(M,db,{'metricId':'tfs'},SCOPE)['metric']
        self.assertFalse(result['playerPopulationComplete'])
        self.assertTrue(result['playerRecordsComplete'])
        self.assertEqual(result['rankingCoverage']['excludedPlayers'],1)
        player,=result['playerResults']
        self.assertEqual(player['player'],U+'2')
        self.assertEqual(player['value'],M.exact(M.Fraction(9,4)))
        self.assertEqual(player['dateScope'],SCOPE)
        self.assertEqual(player['plateAppearances'],8)
        self.assertEqual(player['teamGames'],2)

    def test_missing_schedule_game_cannot_be_silently_dropped(self):
        db=self.db();proof=M._json(dict(completeResponse=True,games=[dict(gamePk='3',gameType='R',final=True,unplayed=False)]))
        db.execute('UPDATE metric_suite_schedule_coverage SET proof_json=?,proof_sha256=? WHERE official_date=?',
                   (proof,M._hash(proof),'2026-09-02'))
        result=P.query(M,db,{'metricId':'tfs'},SCOPE)['metric']
        self.assertEqual(result['playerResults'],[])
        self.assertEqual(result['playerSummaryGaps'],['COMPLETE_SELECTED_SCHEDULE'])

    def test_changed_game_partition_requires_preparation(self):
        db=self.db();db.execute("UPDATE dashboard_checkpoint SET input_sha256='changed' WHERE graph_iri=?",(G+'1',))
        with self.assertRaisesRegex(M.EvidenceError,'NiFi preparation'):
            P.query(M,db,{'metricId':'tfs'},SCOPE)

    def test_missing_game_roster_cannot_claim_complete_player_records(self):
        db=self.db();db.execute('DELETE FROM dashboard_player_game WHERE graph_iri=?',(G+'2',))
        result=P.query(M,db,{'metricId':'tfs'},SCOPE)['metric']
        self.assertFalse(result['playerRecordsComplete'])
        self.assertEqual(result['playerSummaryGaps'],['COMPLETE_PARTICIPATION'])

    def test_unrelated_early_reference_does_not_reconstruct_selected_season(self):
        db=self.db()
        db.execute('CREATE TABLE dashboard_reference(metric_id TEXT,season INTEGER,graph_set_sha256 TEXT)')
        db.execute('INSERT INTO dashboard_reference VALUES (?,?,?)',
                   ('recovery-quality',2026,M._hash(M._json([G+'1']))))
        with patch.object(M,'query_sql',side_effect=AssertionError('must not decode game inputs')):
            result=Q.query(M,P,db,{'metricId':'recovery-quality'},SCOPE)['metric']
        self.assertEqual(result['playerSummaryGaps'],['SEASON_REFERENCE_UNAVAILABLE'])
        self.assertEqual(result['playerResults'],[])
        db.execute('INSERT INTO dashboard_reference VALUES (?,?,?)',
                   ('recovery-quality',2026,M._hash(M._json([G+'1',G+'2']))))
        # Ranks alone cannot authorize request-time player reconstruction.
        self.assertFalse(Q.reference_available(M,db,'recovery-quality',SCOPE))
        self.assertFalse(Q.reference_available(M,db,'paq-2',SCOPE))

    def test_reader_keeps_exact_producer_partition_and_pooling_contract(self):
        db=self.db()
        for graph in (G+'1',G+'2'):
            for player in (U+'1',U+'2'):
                db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                    (graph,player,'tfs',1,M._json(dict(kind='mean',sum=M.exact(3),count=4)),None))
        request={'metricId':'tfs'}
        result=Q.query(M,P,db,request,SCOPE)
        coverage=result.pop('participationCoverage')
        self.assertEqual(coverage,dict(games=2,verifiedGames=2,unverifiedGames=[]))
        self.assertEqual(result,P.query(M,db,request,SCOPE))

    def test_incomplete_roster_is_reported_without_shortening_selected_range(self):
        db=self.db();db.execute('DELETE FROM dashboard_player_game WHERE graph_iri=?',(G+'2',))
        result=Q.query(M,P,db,{'metricId':'tfs'},SCOPE)
        self.assertEqual(result['dateScope'],SCOPE)
        self.assertEqual(result['participationCoverage'],dict(games=2,verifiedGames=1,
            unverifiedGames=[dict(graph=G+'2',gamePk='2',date='2026-09-02')]))
        self.assertEqual(result['metric']['playerSummaryGaps'],['COMPLETE_PARTICIPATION'])

    def test_reader_decodes_only_whole_range_complete_players(self):
        self.check_complete_player_reads(covered=False)

    def test_covering_index_reads_only_complete_player_aggregates(self):
        self.check_complete_player_reads(covered=True)

    def test_player_index_reads_only_complete_player_aggregates(self):
        self.check_complete_player_reads(covered=True,player_index=True)

    def check_complete_player_reads(self, *, covered, player_index=False):
        db=self.db()
        if covered:db.execute('CREATE INDEX dashboard_player_metric_coverage '
            'ON dashboard_player_metric(graph_iri,metric_id,player,complete,reason)')
        if player_index:db.execute('CREATE INDEX dashboard_player_metric_by_player '
            'ON dashboard_player_metric(metric_id,player,graph_iri)')
        # Player 1 fails after an otherwise usable game. Player 2 is complete,
        # player 3 lacks a metric row, and player 4 has known zero observations.
        for graph in (G+'1',G+'2'):
            for player in (U+'3',U+'4'):
                db.execute('INSERT INTO dashboard_player_game VALUES (?,?,?,?,?)',(graph,player,'team',0,1))
        expected_metrics=[]
        for metric in sorted(P.PREPARED):
            def aggregate(count):
                if metric=='empty-game-rate':return dict(kind='count',count=count,eligibleGames=count)
                if metric=='contribution-path-diversity':return dict(kind='channel_entropy',channelCounts=[count,2*count,0],
                                                                   independentRunningEpisodes=count)
                if not count:return P.zero()
                return dict(kind='mean',sum=M.exact(M.Fraction(count,3)),count=count,independentRunningEpisodes=count)
            for graph in (G+'1',G+'2'):
                for player in (U+'1',U+'2',U+'3',U+'4'):
                    if player==U+'3' and graph==G+'2':continue
                    complete=not(player==U+'1' and graph==G+'2')
                    db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                        (graph,player,metric,int(complete),M._json(aggregate(0 if player==U+'4' else int(graph[-1]))),
                         None if complete else 'MISSING_PA'))
            request={'metricId':metric}
            expected=P.query(M,db,request,SCOPE)
            aggregate_decodes=[];loads=json.loads
            def tracked_loads(text,*args,**kwargs):
                value=loads(text,*args,**kwargs)
                if isinstance(value,dict) and value.get('kind') in ('mean','count','channel_entropy'):
                    aggregate_decodes.append(value)
                return value
            with patch.object(Q.json,'loads',side_effect=tracked_loads):
                actual=Q.query(M,P,db,request,SCOPE)
            actual.pop('participationCoverage')
            self.assertEqual(actual,expected,metric)
            self.assertEqual(len(aggregate_decodes),2 if covered else 4,metric)
            self.assertEqual(actual['metric']['rankingCoverage']['completePlayers'],2,metric)
            self.assertEqual(actual['metric']['rankingCoverage']['excludedPlayers'],2,metric)
            expected_metrics.append(expected['metric'])
        statements=[];db.set_trace_callback(statements.append)
        with patch.object(M,'requested_metric_ids',return_value=sorted(P.PREPARED)):
            dashboard=Q.query(M,P,db,{'view':'dashboard'},SCOPE)
        db.set_trace_callback(None)
        self.assertEqual(dashboard['metrics'],expected_metrics)
        self.assertEqual(sum('JOIN dashboard_player_metric ' in sql for sql in statements),2 if covered else 1)
        if covered:
            aggregate_reads=[s for s in statements if 'SELECT p.metric_id,p.player,p.aggregate_json' in s]
            self.assertEqual(len(aggregate_reads),1)
            self.assertNotIn("'"+U+'1'+"'",aggregate_reads[0])
            self.assertNotIn("'"+U+'3'+"'",aggregate_reads[0])
            plan=[row[3] for row in db.execute('EXPLAIN QUERY PLAN '+aggregate_reads[0])]
            self.assertIn('SEARCH p USING INTEGER PRIMARY KEY (rowid=?)',plan)
            self.assertTrue(any('COVERING INDEX dashboard_player_metric_coverage' in step for step in plan),plan)

    def test_empty_payload_filter_preserves_zero_scores_and_independent_running_exposure(self):
        db=self.db()
        db.execute('CREATE INDEX dashboard_player_metric_coverage '
            'ON dashboard_player_metric(graph_iri,metric_id,player,complete,reason)')
        for metric,parts in {
            'tfs':[dict(kind='mean',sum=M.exact(0),count=4),dict(kind='mean',sum=M.exact(2),count=2)],
            'empty-game-rate':[dict(kind='count',count=0,eligibleGames=1),dict(kind='count',count=1,eligibleGames=1)],
            'contribution-path-diversity':[
                dict(kind='channel_entropy',channelCounts=[0,0,0],independentRunningEpisodes=3),
                dict(kind='channel_entropy',channelCounts=[1,1,0],independentRunningEpisodes=1)],
        }.items():
            for graph,part in zip((G+'1',G+'2'),parts):
                db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                           (graph,U+'1',metric,1,M._json(part),None))
            request={'metricId':metric};actual=Q.query(M,P,db,request,SCOPE)
            actual.pop('participationCoverage')
            self.assertEqual(actual,P.query(M,db,request,SCOPE),metric)

    def test_reader_rejects_equal_counts_with_different_game_membership(self):
        db=self.db()
        db.execute('CREATE INDEX dashboard_player_metric_coverage '
            'ON dashboard_player_metric(graph_iri,metric_id,player,complete,reason)')
        db.execute('DELETE FROM dashboard_player_game WHERE graph_iri=? AND player=?',(G+'2',U+'1'))
        db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                   (G+'2',U+'1','tfs',1,M._json(P.mean(M,[M.Fraction(10)])),None))
        actual=Q.query(M,P,db,{'metricId':'tfs'},SCOPE)
        actual.pop('participationCoverage')
        self.assertEqual(actual,P.query(M,db,{'metricId':'tfs'},SCOPE))
        self.assertEqual(actual['metric']['playerResults'],[])
        self.assertEqual(actual['metric']['rankingCoverage']['completePlayers'],0)

    def test_nifi_prepared_season_serves_dashboard_and_detail_without_range_scan(self):
        db=self.db();db.execute('ALTER TABLE game_dimension ADD COLUMN season INTEGER DEFAULT 2026')
        db.execute("UPDATE game_dimension SET official_date=date(replace(official_date,'2026-09','2026-01'),'+1 day')")
        db.execute("UPDATE metric_suite_schedule_coverage SET official_date=date(replace(official_date,'2026-09','2026-01'),'+1 day')")
        empty_day=M._json(dict(completeResponse=True,games=[]))
        db.execute('INSERT INTO metric_suite_schedule_coverage VALUES (?,?,?)',('2026-01-01',empty_day,M._hash(empty_day)))
        db.execute('CREATE TABLE dashboard_build(input_set_sha256 TEXT)')
        db.execute("INSERT INTO dashboard_build VALUES ('inputs-one')")
        for graph in (G+'1',G+'2'):
            db.execute('INSERT INTO dashboard_defensive_contact_coverage VALUES (?,?,?,?,?)',(graph,0,0,0,0))
            for player in (U+'1',U+'2'):
                db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                    (graph,player,'tfs',1,M._json(dict(kind='mean',sum=M.exact(3),count=4)),None))
        scope=dict(SCOPE,startDate='2026-01-01',endDate='2026-01-03')
        equivalent=dict(scope,startDate='2026-01-02')
        expected=Q.query(M,P,db,dict(view='dashboard'),scope)
        expected_equivalent=Q.query(M,P,db,dict(view='dashboard'),equivalent)
        self.assertEqual(Q.prepare_seasons(M,P,db,'inputs-one'),1)
        with patch.object(Q,'player_records',side_effect=AssertionError('request-time range scan')):
            self.assertEqual(Q.query(M,P,db,dict(view='dashboard'),scope),expected)
            self.assertEqual(Q.query(M,P,db,dict(view='dashboard'),equivalent),expected_equivalent)
            loads=json.loads;decoded=[]
            def selected_only(text,*args,**kwargs):
                value=loads(text,*args,**kwargs)
                if isinstance(value,dict) and value.get('execution')=='materialized-sql' and 'metrics' in value:
                    decoded.append([metric['metricId'] for metric in value['metrics']])
                return value
            with patch.object(Q.json,'loads',side_effect=selected_only):
                detail=Q.query(M,P,db,dict(metricId='tfs'),scope)
                family=Q.query(M,P,db,dict(view='dashboard'),equivalent,metric_ids=['tfs'])
            self.assertEqual(decoded,[['tfs'],['tfs']])
            self.assertEqual(detail['metric'],next(r for r in expected['metrics'] if r['metricId']=='tfs'))
            self.assertEqual(family,dict(expected_equivalent,metrics=[next(
                r for r in expected_equivalent['metrics'] if r['metricId']=='tfs')]))
            detail=Q.query(M,P,db,dict(metricId='tfs'),equivalent)
            self.assertEqual(detail['dateScope'],equivalent)
            self.assertTrue(all(p['dateScope']==equivalent for p in detail['metric']['playerResults']))
            self.assertEqual(Q.prepare_seasons(M,P,db,'inputs-one'),0)
        for other in (dict(scope,startDate='2026-01-03'),dict(scope,startDate='2025-12-31'),
                      dict(scope,endDate='2026-01-04')):
            with self.subTest(scope=other),patch.object(M,'selected_schedule_coverage',wraps=M.selected_schedule_coverage) as schedule:
                result=Q.query(M,P,db,dict(view='dashboard'),other)
                self.assertTrue(schedule.called)
                if other['startDate']=='2026-01-03':self.assertEqual(result['graphCount'],1)
        payload=json.loads(db.execute('SELECT payload FROM dashboard_prepared_range').fetchone()[0])
        payload['schedule']['complete']=False
        db.execute('UPDATE dashboard_prepared_range SET payload=?',(M._json(payload),))
        with patch.object(Q,'player_records',wraps=Q.player_records) as scan:
            self.assertEqual(Q.query(M,P,db,dict(view='dashboard'),equivalent),expected_equivalent)
            self.assertTrue(scan.called)
        db.execute("UPDATE dashboard_build SET input_set_sha256='different-publication'")
        with patch.object(Q,'player_records',wraps=Q.player_records) as scan:
            self.assertEqual(Q.query(M,P,db,dict(view='dashboard'),scope),expected)
            self.assertTrue(scan.called)
        with patch.object(Q,'player_records',wraps=Q.player_records) as scan:
            self.assertEqual(Q.query(M,P,db,dict(metricId='tfs'),scope)['metric'],next(
                r for r in expected['metrics'] if r['metricId']=='tfs'))
            self.assertTrue(scan.called)

    def test_unselected_exhibition_products_do_not_block_dashboard_preparation(self):
        db=self.db()
        db.execute('INSERT INTO game_dimension VALUES (?,?,?)',(G+'3','2026-09-02','exhibition'))
        db.execute('INSERT INTO dashboard_checkpoint VALUES (?,?)',(G+'3','unrelated-exhibition'))
        # No source tables for that unrelated game: attempting to project it
        # would fail. The two dashboard game partitions are already prepared.
        result=P.prepare(M,db)
        self.assertEqual((result['preparedGames'],result['reusedGames']),(0,2))

    def test_run_and_empty_game_gaps_are_scoped_to_the_affected_player(self):
        graph=G+'1';game='https://baseballontology.org/data/game/1'
        proof=dict(status='admitted',sourceReconciled=True,graphConforms=True)
        rows=[]
        for i in (1,2):
            rows.extend([dict(kind='player_team_game',entity=U+str(i),player=U+str(i),graph=graph,game=game,team='team',teamRole='role'),
                dict(kind='plate_appearance',entity='pa'+str(i),graph=graph,game=game,player=U+str(i),act='act'+str(i),
                    recognizedBattingResult='true',paResult='result'+str(i),paResultType='type',paResultJudgment='judgment',
                    paResultDecision='decision',paResultRecord='record'),dict(kind='run',entity='run'+str(i),graph=graph,game=game)])
        progress=dict(plateAppearances=[dict(graph=graph,game=game,plateAppearance='pa1',player=U+'1',officialResult=True,
            reach=1,batterPositive=True,otherPositivePlayers=[],independentPositive=[],independentEpisodes=[],independentEpisodeGaps=[],
            positiveChannels=[dict(player=U+'1',play='pa1',channel='batter_self')])],
            unresolvedPlateAppearances=[dict(graph=graph,game=game,plateAppearance='pa2',player=U+'2',officialResult=True,
                possiblePositivePlayers=[U+'2'],confirmedPositivePlayers=[],gaps=['UNRESOLVED_PROGRESS_ATTRIBUTION'])])
        runs={metric:dict(runs=[dict(run='run1',runner=U+'1',status='available',completeTrajectory=True,value=M.exact(2))],
                         unresolvedRuns=[dict(run='run2')]) for metric in P.RUNS}
        _,records=P.project(M,graph=graph,scope=SCOPE,rows=rows,
            proofs={'batting':proof,'run':proof,'resolution':proof},
            inputs=dict(contribution={'complete':False,'plateAppearances':[]},progress=progress,defense={'complete':False}),
            runs=runs,run_people={'run2':{U+'2'}})
        by_key={(r[1],r[2]):r for r in records}
        for metric in [*P.RUNS,'empty-game-rate','offensive-reach']:
            self.assertEqual(by_key[(U+'1',metric)][3],1,metric)
            self.assertEqual(by_key[(U+'2',metric)][3],0,metric)
        self.assertEqual(json.loads(by_key[(U+'1','empty-game-rate')][4]),dict(kind='count',count=0,eligibleGames=1))
        # A complete resolution census for one PA supports its exact batting
        # indicator and certain non-emptiness, not the unrelated PA or TFS.
        scoped=dict(paResolutions=dict(plateAppearances=[
            dict(plateAppearance='pa1',status='admitted'),dict(plateAppearance='pa2',status='withheld')]))
        for admitted_pa in (True,False):
            scoped['paResolutions']['plateAppearances'][0]['status']='admitted' if admitted_pa else 'withheld'
            _,isolated=P.project(M,graph=graph,scope=SCOPE,rows=rows,
                proofs=dict(batting=proof,run=proof,resolution={},players=scoped),
                inputs=dict(contribution={},progress=progress,defense={}),runs=runs,run_people={'run2':{U+'2'}})
            isolated={(r[1],r[2]):r for r in isolated}
            for metric in ('offensive-reach','hidden-help-rate','empty-game-rate','empty-game-damage'):
                self.assertEqual(isolated[(U+'1',metric)][3],int(admitted_pa),metric)
                self.assertEqual(isolated[(U+'2',metric)][3],0,metric)
            self.assertEqual(isolated[(U+'1','tfs')][3],0)
            if admitted_pa:
                self.assertEqual(json.loads(isolated[(U+'1','offensive-reach')][4]),P.mean(M,[M.Fraction(1)]))
                self.assertEqual(json.loads(isolated[(U+'1','empty-game-rate')][4]),dict(kind='count',count=0,eligibleGames=1))
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            players=[dict(player=U+'1',status='admitted'),dict(player=U+'2',status='withheld')])
        partial=dict(plateAppearances=[],unresolvedPlateAppearances=[
            dict(graph=graph,game=game,plateAppearance='pa1',player=U+'1',officialResult=True,
                 confirmedPositivePlayers=[U+'1'],possiblePositivePlayers=[U+'2'],gaps=['UNRESOLVED_PROGRESS_ATTRIBUTION']),
            *progress['unresolvedPlateAppearances']])
        scoped['paResolutions']['plateAppearances'][0]['status']='admitted'
        _,isolated=P.project(M,graph=graph,scope=SCOPE,rows=rows,
            proofs=dict(batting=proof,run=proof,resolution={},players=scoped),
            inputs=dict(contribution={},progress=partial,defense={}),runs=runs,run_people={'run2':{U+'2'}})
        isolated={(r[1],r[2]):r for r in isolated}
        self.assertEqual(isolated[(U+'1','empty-game-rate')][3],1)
        self.assertEqual(isolated[(U+'1','offensive-reach')][3],0)
        progress['plateAppearances'][0].update(reach=0,batterPositive=False,positiveChannels=[])
        for affected,expected_complete in [([U+'2'],1),([U+'1',U+'2'],0)]:
            progress['unresolvedPlateAppearances'][0]['possiblePositivePlayers']=affected
            _,records=P.project(M,graph=graph,scope=SCOPE,rows=rows,
                proofs={'batting':{'status':'withheld'},'run':proof,'resolution':proof,'players':individual},
                inputs=dict(contribution={'complete':False,'plateAppearances':[]},progress=progress,defense={'complete':False}),
                runs=runs,run_people={'run2':{U+'2'}})
            by_key={(r[1],r[2]):r for r in records}
            self.assertEqual(by_key[(U+'1','empty-game-rate')][3],expected_complete)
            self.assertEqual(by_key[(U+'2','empty-game-rate')][3],0)

        # Another runner's unresolved turn cannot make the first player's
        # known negative PA contribution disappear from Empty Game Damage.
        progress['unresolvedPlateAppearances'][0]['possiblePositivePlayers']=[U+'2']
        contribution=dict(complete=False,independentDamageComplete=False,plateAppearances=[
            dict(graph=graph,game=game,plateAppearance='pa1',player=U+'1',runnerOnBase=False,
                independentPositive=[],unattributedNonbattingEpisodes=[],participants=[],
                existingRunnerOuts=0,existingDestruction=M.exact(0),
                score=M.available(M.Fraction(-1,4),components=dict(progress=M.exact(0),erosion=M.exact(0))))])
        movements=[dict(kind='runner_movement',runner=U+'1',plateAppearance='pa1'),
                   dict(kind='runner_movement',runner=U+'2',plateAppearance='pa2')]
        for change,expected_complete in [('other-runner',1),('own-interruption',0),('own-safe-turn',1),('unknown-runner',0),('no-census',0)]:
            evidence=rows+movements
            contribution['zeroOutPlateAppearances']=['interrupted'] if change=='own-safe-turn' else []
            if change in {'own-interruption','own-safe-turn'}:evidence+=[dict(kind='runner_movement',runner=U+'1',plateAppearance='interrupted')]
            if change=='unknown-runner':evidence+=[dict(kind='runner_movement',plateAppearance='interrupted')]
            contribution['zeroIndependentDamagePlayers']=sorted(P.zero_independent_damage_players(
                evidence,contribution,{} if change=='no-census' else proof))
            _,records=P.project(M,graph=graph,scope=SCOPE,rows=rows,
                proofs={'batting':{'status':'withheld'},'run':proof,'resolution':proof,'players':individual},
                inputs=dict(contribution=contribution,progress=progress,defense={'complete':False}),
                runs=runs,run_people={'run2':{U+'2'}})
            by_key={(r[1],r[2]):r for r in records}
            damage=by_key[(U+'1','empty-game-damage')]
            self.assertEqual(damage[3],expected_complete,change)
            if expected_complete:
                self.assertEqual(json.loads(damage[4]),dict(kind='mean',sum=M.exact(M.Fraction(1,4)),count=1))
            self.assertEqual(by_key[(U+'2','empty-game-damage')][3],0)

    def test_individual_admission_uses_rdf_counts_and_keeps_failed_player_unknown(self):
        rows=[dict(kind='player_team_game',player=U+str(i),graph=G+'1',game='game',team='team',teamRole='role') for i in (1,2,3)]
        rows.append(dict(kind='plate_appearance',entity='pa1',graph=G+'1',game='game',player=U+'1',
            recognizedBattingResult='true',act='act',paResult='result',paResultType='type',
            paResultJudgment='judgment',paResultDecision='decision',paResultRecord='record'))
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            players=[dict(player=U+str(i),status='withheld' if i==2 else 'admitted',officialPA=999) for i in (1,2,3)])
        result=P.qualification(M,rows,G+'1',SCOPE,dict(status='withheld'),individual)
        self.assertEqual({p['player']:p['plateAppearances'] for p in result['participation']},{U+'1':1,U+'3':0})
        self.assertEqual(result['expectedObservations'],[dict(graph=G+'1',plateAppearance='pa1',player=U+'1')])
        individual['plateAppearanceInventoryComplete']=False
        self.assertEqual(P.qualification(M,rows,G+'1',SCOPE,{},individual)['participation'],[])

    def test_zero_pa_batting_averages_do_not_depend_on_other_runners(self):
        graph=G+'1';game='https://baseballontology.org/data/game/1'
        rows=[dict(kind='player_team_game',player=U+str(i),graph=graph,game=game,team='team',teamRole='role') for i in (1,2,3)]
        rows.append(dict(kind='plate_appearance',entity='pa1',graph=graph,game=game,player=U+'1',
            recognizedBattingResult='true',act='act',paResult='result',paResultType='type',
            paResultJudgment='judgment',paResultDecision='decision',paResultRecord='record'))
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            players=[dict(player=U+str(i),status='withheld' if i==3 else 'admitted') for i in (1,2,3)])
        participation,records=P.project(M,graph=graph,scope=SCOPE,rows=rows,
            proofs=dict(batting={},run={},resolution={},players=individual),
            inputs=dict(contribution={},progress={},defense={}),runs={m:{} for m in P.RUNS},run_people={})
        self.assertEqual({p[1]:p[3] for p in participation},{U+'1':1,U+'2':0,U+'3':None})
        by_key={(r[1],r[2]):r for r in records}
        for metric in ('offensive-reach','hidden-help-rate'):
            self.assertEqual(by_key[(U+'1',metric)][3],0)
            self.assertEqual(by_key[(U+'3',metric)][3],0)
            no_pa=by_key[(U+'2',metric)]
            self.assertEqual(no_pa[3],1)
            self.assertEqual(json.loads(no_pa[4]),P.zero())
        self.assertEqual(by_key[(U+'2','contribution-path-diversity')][3],0)

    def test_resolution_extension_reuses_unchanged_player_partitions(self):
        db=self.db()
        for i,v in ((1,P.PREVIOUS_RESOLUTION_VERSION),(2,P.PREVIOUS_SCOPED_RESOLUTION_VERSION)):
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                (M._hash('source-'+str(i)+v),G+str(i)))
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('no unchanged projection')):
            result=P.prepare(M,db)
        self.assertEqual((result['preparedGames'],result['reusedGames']),(0,2))
        self.assertEqual(dict(db.execute('SELECT * FROM dashboard_player_partition')),
            {G+str(i):M._hash('source-'+str(i)+P.fingerprint()) for i in (1,2)})

    def test_scoped_contribution_upgrade_reuses_players_without_changed_pa_admissions(self):
        db=self.db()
        for i in (1,2):
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                (M._hash('source-'+str(i)+P.PREVIOUS_PA_CONTRIBUTION_VERSION),G+str(i)))
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('no unchanged projection')):
            self.assertEqual(P.prepare(M,db)['preparedGames'],0)

    def test_zero_pa_migration_preserves_scores_and_repairs_only_known_absences(self):
        db=self.db()
        for index in (1,2):
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                (M._hash('source-'+str(index)+P.PREVIOUS_ZERO_PA_VERSION),G+str(index)))
        db.execute('UPDATE dashboard_player_game SET plate_appearances=0 WHERE graph_iri=? AND player=?',(G+'1',U+'2'))
        db.execute('UPDATE dashboard_player_game SET plate_appearances=NULL WHERE player=?',(U+'1',))
        for metric in ('offensive-reach','hidden-help-rate','tfs'):
            for player in (U+'1',U+'2'):
                db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                    (G+'1',player,metric,0,M._json(P.zero()),'COMPLETE_PA_PROGRESS'))
                db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?,?)',
                    (G+'2',player,metric,1,M._json(dict(kind='mean',sum=M.exact(3),count=4)),None))
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('must not reconstruct inputs')), \
             patch.object(M,'run_kernel',side_effect=AssertionError('must not recalculate games')):
            migration=P.prepare(M,db)
        self.assertEqual(migration['preparedGames'],0)
        self.assertEqual(migration['repairedZeroPARows'],2)
        for metric in ('offensive-reach','hidden-help-rate'):
            result=Q.query(M,P,db,dict(metricId=metric),SCOPE)['metric']
            row,=result['playerResults']
            self.assertEqual(row['player'],U+'2');self.assertEqual(row['teamGames'],2)
            self.assertEqual(row['plateAppearances'],4)
            self.assertEqual(row['aggregate'],dict(kind='mean',sum=M.exact(3),count=4))
            self.assertEqual(row['value'],M.exact(M.Fraction(3,4)))
            self.assertEqual(result['rankingCoverage']['excludedPlayers'],1)
        self.assertEqual(Q.query(M,P,db,dict(metricId='tfs'),SCOPE)['metric']['playerResults'],[])
        self.assertEqual(P.prepare(M,db)['repairedZeroPARows'],0)

    def test_deployment_preserves_unchanged_player_products(self):
        db=self.db()
        for i,version in [(1,P.PREVIOUS_VERSION),(2,P.PREVIOUS_DAMAGE_VERSION)]:
            db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                (M._hash('source-'+str(i)+version),G+str(i)))
        with patch.object(M._blocks,'read_scope',side_effect=AssertionError('must reuse existing products')):
            self.assertEqual(P.prepare(M,db)['preparedGames'],0)
        self.assertEqual(Q.query(M,P,db,{'metricId':'tfs'},SCOPE)['graphCount'],2)

    def test_individual_proof_updates_only_affected_projection_and_retains_provenance(self):
        db=self.db();proof=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,players=[])
        for table in ('metric_suite_admission','metric_suite_run_admission','metric_suite_runner_resolution_admission','metric_suite_boundary_admission'):
            db.execute(f'CREATE TABLE {table}(graph_iri TEXT,proof_json TEXT,proof_sha256 TEXT)')
        db.execute('CREATE TABLE metric_suite_evidence(graph_iri TEXT,binding_json TEXT,binding_sha256 TEXT)')
        movement=M._json(dict(kind='runner_movement',resolution='run',runner=U+'1'))
        db.execute('INSERT INTO metric_suite_evidence VALUES (?,?,?)',(G+'1',movement,M._hash(movement)))
        with patch.object(M._blocks,'read_scope',return_value=[]), \
             patch.object(M._blocks,'read_inputs',return_value={G+'1':dict(independentDamageComplete=True)}), \
             patch.object(M,'read_results',return_value=[dict(unresolvedRuns=[dict(run='run')])]), \
             patch.object(P,'project',return_value=([],[])) as project:
            result=P.prepare(M,db,player_admissions={G+'1':proof})
        self.assertEqual(result['preparedGames'],1)
        self.assertEqual(project.call_count,1)
        text,digest=db.execute('SELECT proof_json,proof_sha256 FROM dashboard_player_admission').fetchone()
        self.assertEqual(json.loads(text),proof)
        self.assertEqual(digest,M._hash(text))
        # The reader accepts this exact prepared partition without rebuilding it.
        Q.query(M,P,db,{'metricId':'tfs'},SCOPE)


if __name__=='__main__':unittest.main()
