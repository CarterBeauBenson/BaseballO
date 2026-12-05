"""NiFi observations must not turn zero recorded failures into full coverage."""
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

FILE=Path(__file__).resolve().parents[1]/'pipeline/repair-status.py'
spec=importlib.util.spec_from_file_location('repair_status',FILE)
S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value),encoding='utf-8')


class RepairStatus(unittest.TestCase):
    def test_discovered_request_replaces_fixed_checkpoint_in_pending_count(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game'
            owner=self.owner();owner.cases=lambda:[dict(gamePk='1',repairRequestSha256='old')]
            write(control/'history-discovery/inventory.json',dict(games={
                '1':dict(status='selected',case=dict(repairRequestSha256='new'))}))
            checkpoint=control/'history-addition/1.json'
            write(checkpoint,dict(status='complete',repairRequestSha256='new'))
            report=S.observe(state,owner)['historyDiscovery']
            self.assertEqual(report['selectedCompleted'],1)
            self.assertEqual(report['selectedPending'],[]);self.assertEqual(report['fixedPending'],[])
            write(checkpoint,dict(status='failed',repairRequestSha256='new'))
            report=S.observe(state,owner)['historyDiscovery']
            self.assertEqual(report['selectedPending'],['1']);self.assertEqual(report['fixedPending'],[])

    def test_empty_game_candidates_remain_visible_until_handled(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);cases=[dict(gamePk='1'),dict(gamePk='2')]
            record=state/'pipeline/control/mlb-game/empty-game-addition/1.json'
            write(record,dict(status='resolved-by-reader'))
            report=S.observe(state,self.owner(),empty_game_cases=cases)
            self.assertEqual(report['emptyGameRepair']['pendingCurrentScope'],['2'])
            write(record.with_name('2.json'),dict(status='no-supported-addition',selected={'unresolved':['fixture']}))
            report=S.observe(state,self.owner(),empty_game_cases=cases)
            self.assertEqual(report['emptyGameRepair']['pendingCurrentScope'],[])
            self.assertFalse(report['recordedWorkClear'])
            self.assertEqual(report['issues'][0]['kind'],'empty-game-addition')

    def owner(self):
        return SimpleNamespace(cases=lambda:[],DISCOVERY=SimpleNamespace(fingerprint=lambda owner:'worker'),
            completed_case=lambda p,c:p.get('status')=='complete' and
                p.get('repairRequestSha256')==c.get('repairRequestSha256'),
            TX=SimpleNamespace(now=lambda:'now'),atomic=write)

    def test_resolved_empty_game_failure_requires_current_plan_and_exact_checkpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game'
            marker=state/'pipeline/evidence/nifi/game-promotion/1/marker.json'
            write(marker,dict(promotedAtUtc='2026-12-05T00:00:00Z'))
            write(control/'history-discovery/inventory.json',dict(games={
                '1':dict(status='not-applicable',identity=[S.digest(marker),'worker'])}))
            record=control/'empty-game-addition/1.json'
            write(record,dict(status='failed',error='old repair failed',attempts=2))
            original=record.read_bytes()
            plan=dict(publicationId='prepared-current',resolvedGames=['1'],resolvedCheckpointSha256s={'1':S.digest(record)})
            def observe(current):
                return S.observe(state,self.owner(),empty_game_cases=[dict(gamePk='1')],current_empty_game_plan=lambda:current)
            report=observe(plan)
            self.assertTrue(report['recordedWorkClear']);self.assertEqual(report['issues'],[])
            self.assertEqual(report['emptyGameRepair']['pendingCurrentScope'],[])
            self.assertEqual(report['queues']['empty-game-addition'],{'failed':1})
            self.assertEqual(report['emptyGameRepair']['supersededCheckpoints'],[
                dict(gamePk='1',evidence=str(record),checkpointSha256=S.digest(record),
                    previousStatus='failed',publicationId='prepared-current')])
            self.assertEqual(record.read_bytes(),original)
            for current in (None,dict(plan,resolvedCheckpointSha256s={}),dict(plan,resolvedGames=[])):
                with self.subTest(current=current):
                    report=observe(current)
                    self.assertFalse(report['recordedWorkClear']);self.assertEqual(len(report['issues']),1)
                    self.assertEqual(report['emptyGameRepair']['pendingCurrentScope'],['1'])
            write(record,dict(status='failed',error='new repair failed',attempts=1))
            report=observe(plan)
            self.assertEqual(report['issues'][0]['error'],'new repair failed')
            self.assertEqual(report['emptyGameRepair']['supersededCheckpoints'],[])
            self.assertEqual(report['emptyGameRepair']['pendingCurrentScope'],['1'])
            def corrupt():raise ValueError('current repair evidence is unreadable')
            report=S.observe(state,self.owner(),current_empty_game_plan=corrupt)
            self.assertEqual(report['observationErrors'][0]['error'],'current repair evidence is unreadable')
            self.assertEqual(len(report['issues']),1)

    def test_zero_failures_with_unseen_or_changed_promotion_is_not_clear(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);marker=state/'pipeline/evidence/nifi/game-promotion/1/marker.json'
            self.assertFalse(S.observe(state,self.owner())['recordedWorkClear'])
            write(marker,dict(promotedAtUtc='2026-10-03T00:00:00Z'))
            report=S.observe(state,self.owner())
            self.assertFalse(report['recordedWorkClear'])
            self.assertEqual(report['historyDiscovery']['uninspectedGames'],['1'])
            inventory=state/'pipeline/control/mlb-game/history-discovery/inventory.json'
            write(inventory,dict(games={'1':dict(status='not-applicable',identity=[S.digest(marker),'worker'])}))
            self.assertTrue(S.observe(state,self.owner())['recordedWorkClear'])
            write(inventory,dict(games={'1':dict(status='awaiting-source',identity=[S.digest(marker),'worker'])}))
            report=S.observe(state,self.owner())
            self.assertFalse(report['recordedWorkClear'])
            self.assertEqual(report['historyDiscovery']['awaitingSource'],['1'])
            write(marker,dict(promotedAtUtc='2026-10-03T01:00:00Z'))
            report=S.observe(state,self.owner())
            self.assertFalse(report['recordedWorkClear'])
            self.assertEqual(report['historyDiscovery']['outdatedInspections'],['1'])

    def test_partials_coverage_gaps_and_wrong_request_success_stay_visible(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game'
            write(control/'foul-addition/1.json',dict(status='partial',unresolvedFouls=[dict(reason='UNEXPLAINED_COUNTER_TRANSITION')]))
            write(control/'history-addition/2.json',dict(status='complete',repairRequestSha256='old'))
            write(control/'history-addition/6.json',dict(status='evidence-refreshed',
                historyEvidence=dict(status='withheld',issues=[dict(code='SOURCE_GRAPH_CONFORMANCE')],proofSha256='proof')))
            write(control/'admission-evidence/5.json',dict(status='current',familyFailures={
                'player-participation':dict(error='A complete unambiguous roster is required')}))
            write(control/'history-discovery/inventory.json',dict(games={
                '2':dict(status='selected',case=dict(repairRequestSha256='current')),
                '6':dict(status='selected',case=dict(legacyHistoryEvidence=True)),
                '3':dict(status='retained-history-census-unavailable')}))
            source_issue=dict(code='SOURCE_RECONCILIATION',detail='ambiguous source')
            write(control/'defensive-addition/inventory.json',dict(inputs={'input':dict(status='unresolved-source',
                gamePk='4',sha256='source',sourceIssues=[source_issue])}))
            report=S.observe(state,self.owner())
            self.assertFalse(report['recordedWorkClear']);self.assertEqual(report['status'],'attention-required')
            self.assertEqual(report['historyDiscovery']['selectedPending'],['2','6'])
            self.assertEqual(report['coverageLimits']['unavailableHistoryEvidence'],['3'])
            self.assertEqual(report['coverageLimits']['unresolvedDefensiveSources'],['4'])
            self.assertEqual(report['coverageLimits']['legacyHistoryEvidenceUnresolved'],[
                dict(gamePk='6',status='withheld',issues=[dict(code='SOURCE_GRAPH_CONFORMANCE')],proofSha256='proof')])
            self.assertEqual(report['coverageLimits']['defensiveSourceEvidence'],[
                dict(sourcePath='input',gamePk='4',sha256='source',sourceIssues=[source_issue])])
            self.assertEqual(report['issues'][0]['unresolvedFouls'][0]['reason'],'UNEXPLAINED_COUNTER_TRANSITION')
            self.assertEqual(next(i for i in report['issues'] if i['gamePk']=='5')['familyFailures']
                ['player-participation']['error'],'A complete unambiguous roster is required')

    def test_reports_corruption_and_only_supersedes_quarantine_after_later_promotion(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game'
            p=control/'history-addition/1.json';p.parent.mkdir(parents=True);p.write_text('{')
            q=state/'pipeline/quarantine/rml/game-1-20261003T010000Z';q.mkdir(parents=True)
            marker=state/'pipeline/evidence/nifi/game-promotion/1/marker.json'
            write(marker,dict(promotedAtUtc='2026-10-03T00:00:00.0000000Z'))
            report=S.observe(state,self.owner())
            self.assertEqual(len(report['observationErrors']),1)
            self.assertEqual(len(report['rmlQuarantine']['withoutLaterPromotion']),1)
            write(marker,dict(promotedAtUtc='2026-10-03T02:00:00.0000000Z'))
            summary=S.publish(state,self.owner())
            report=S.read(control/'repair-status.json')
            self.assertEqual(report['rmlQuarantine']['historicalWithLaterPromotion'],1)
            self.assertFalse(summary['recordedWorkClear'])
            self.assertEqual(p.read_text(),'{')

    def test_current_runner_scope_and_withheld_proof_survive_discovery_refresh(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game'
            marker=state/'pipeline/evidence/nifi/game-promotion/1/marker.json'
            write(marker,dict(promotedAtUtc='2026-10-04T00:00:00Z'))
            write(control/'history-discovery/inventory.json',dict(games={
                '1':dict(status='not-applicable',identity=[S.digest(marker),'worker'])}))
            runner=SimpleNamespace(repair_cases=lambda:[dict(gamePk='1',scope='new')],
                completed_case=lambda p,c:p.get('status')=='complete' and p.get('scope')==c['scope'])
            write(control/'runner-addition/1.json',dict(status='complete',scope='old'))
            report=S.observe(state,self.owner(),runner)
            self.assertEqual(report['runnerRepair']['pendingCurrentScope'],['1'])
            self.assertFalse(report['recordedWorkClear'])
            write(control/'runner-addition/1.json',dict(status='complete',scope='new'))
            proof=dict(status='withheld',proofSha256='original')
            write(control/'history-addition/1.json',dict(status='evidence-refreshed',historyEvidence=proof))
            report=S.observe(state,self.owner(),runner)
            self.assertEqual(report['runnerRepair']['pendingCurrentScope'],[])
            self.assertEqual(report['coverageLimits']['legacyHistoryEvidenceUnresolved'],[dict(gamePk='1',**proof)])
            self.assertEqual(report['status'],'attention-required')
            admitted=dict(proofSha256='current-bound-proof',implementationSha256='original-producer')
            report=S.observe(state,self.owner(),runner,current_history_proof=lambda marker:admitted)
            self.assertTrue(report['recordedWorkClear'])
            self.assertEqual(report['coverageLimits']['legacyHistoryEvidenceUnresolved'],[])
            self.assertEqual(report['coverageLimits']['supersededHistoryEvidence'][0]['previous']['proofSha256'],'original')
            self.assertEqual(report['coverageLimits']['supersededHistoryEvidence'][0]['currentAdmission'],admitted)
            # Reading current evidence never rewrites the old checkpoint.
            self.assertEqual(S.read(control/'history-addition/1.json')['historyEvidence'],proof)
            def corrupt(marker):raise ValueError('Retained proof changed')
            report=S.observe(state,self.owner(),runner,current_history_proof=corrupt)
            self.assertFalse(report['recordedWorkClear'])
            self.assertEqual(report['observationErrors'][0]['error'],'Retained proof changed')
            self.assertEqual(report['coverageLimits']['legacyHistoryEvidenceUnresolved'],[dict(gamePk='1',**proof)])
            write(control/'history-addition/1.json',dict(status='evidence-refreshed',historyEvidence=dict(status='complete')))
            self.assertTrue(S.observe(state,self.owner(),runner)['recordedWorkClear'])

    def test_foul_diagnostics_preserve_event_counts_and_require_the_exact_witness(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);source=state/'pipeline/quarantine/mlb-game/1/repair/input.json'
            write(source,dict(gamePk=1,liveData=dict(plays=dict(allPlays=[dict(atBatIndex=20,
                playEvents=[dict(index=1,type='no_pitch',count=dict(balls=1,strikes=0))])]))))
            record=dict(sourceWitness=dict(path=str(source),sha256=S.digest(source)),
                unresolvedFouls=[dict(atBatIndex='20')])
            self.assertEqual(S.foul_source_excerpt(state,'1',record)[0]['events'][0]['type'],'no_pitch')
            record['case']=dict(selected=record.pop('unresolvedFouls'))
            self.assertEqual(S.foul_source_excerpt(state,'1',record)[0]['atBatIndex'],20)
            source.write_text('{}')
            with self.assertRaisesRegex(ValueError,'differs from the repair witness'):
                S.foul_source_excerpt(state,'1',record)

    def test_history_conformance_does_not_claim_complete_boundary_or_population(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game'
            marker=state/'pipeline/evidence/nifi/game-promotion/1/marker.json'
            write(marker,dict(promotedAtUtc='2026-10-04T00:00:00Z'))
            write(control/'history-discovery/inventory.json',dict(games={
                '1':dict(status='not-applicable',identity=[S.digest(marker),'worker'])}))
            boundary=dict(status='withheld',issues=[dict(code='UNSUPPORTED_PA_START_BOUNDARY')])
            write(control/'history-addition/1.json',dict(gamePk='1',status='evidence-refreshed',historyEvidence=boundary))
            history=dict(status='withheld',populationComplete=False,graphConforms=True,promotionAllowed=True,
                issues=[dict(code='INCOMPLETE_PERSONAL_HISTORIES')])
            report=S.observe(state,self.owner(),current_history_validation=lambda *args:history)
            self.assertEqual(report['coverageLimits']['legacyHistoryEvidenceUnresolved'],[])
            row=report['coverageLimits']['validatedLegacyHistories'][0]
            self.assertEqual(row['boundaryEvidence']['issues'],boundary['issues'])
            self.assertFalse(row['historyValidation']['populationComplete'])
            history.update(graphConforms=False,promotionAllowed=False)
            report=S.observe(state,self.owner(),current_history_validation=lambda *args:history)
            self.assertEqual(report['coverageLimits']['validatedLegacyHistories'],[])
            self.assertEqual(len(report['coverageLimits']['legacyHistoryEvidenceUnresolved']),1)
            self.assertEqual(report['status'],'attention-required')


if __name__=='__main__':unittest.main()
