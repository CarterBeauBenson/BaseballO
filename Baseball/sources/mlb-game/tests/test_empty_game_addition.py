"""EG1 scope and BK1 joins without network or graph mutation."""
import copy
from contextlib import closing
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import subprocess
import sqlite3
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from rdflib import Graph, RDF, Namespace, URIRef
from pyshacl import validate

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('eg1_test',ROOT/'sources/mlb-game/pipeline/targeted-empty-game-addition.py')
E=importlib.util.module_from_spec(spec);spec.loader.exec_module(E)


class EmptyGameAddition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'data/raw/game-566279.json').read_bytes()
        cls.document=json.loads(cls.raw)
        cls.play=next(p for p in cls.document['liveData']['plays']['allPlays'] if p['atBatIndex']==12)

    def test_balk_requires_exact_action_runner_join_and_awarded_distance(self):
        row,=E.BK.C.balk_runner_evidence(self.play,'12')
        self.assertEqual((row['runnerId'],row['runnerIndex']),('488671','0'))
        self.assertEqual(row['actionId'],'a05f90a9-c21a-4e07-a4e0-7660dd0beb46')
        mutations=[lambda p:p['runners'][0]['details'].update(playIndex=99),
            lambda p:p['runners'][0]['movement'].update(end='3B'),
            lambda p:p['runners'][0]['details'].update(eventType='wild_pitch'),
            lambda p:p['playEvents'][5].update(actionPlayId=None),
            lambda p:p['playEvents'][5]['details'].update(eventType='forced_balk'),
            lambda p:p['runners'].append(copy.deepcopy(p['runners'][0]))]
        for mutate in mutations:
            play=copy.deepcopy(self.play);mutate(play)
            self.assertEqual(E.BK.C.balk_runner_evidence(play,'12'),[])

    def test_prepared_evidence_unblocks_repairs_without_publishing_or_ignoring_wal(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);database=state/'working.sqlite';player='urn:player'
            case=dict(gamePk='1',graph='urn:graph',excludedPlayerGames=[dict(player=player)])
            proof=dict(implementationSha256=E.E.PLAYER_PARTICIPATION.fingerprint(),eligiblePlayers=[],rosterComplete=True,
                players=[dict(player=player,status='withheld',issues=[dict(code='PLAYER_GRAPH_CONFORMANCE'),
                    dict(code='OFFENSIVE_REPLACEMENT_WITHIN_TURN',atBatIndex=45)])])
            old=dict(buildId='20261010',databasePath=str(state/'published-old.sqlite'))
            pointer=state/'serving/dashboard-current.json';E.W.atomic(pointer,old);published=pointer.read_bytes()
            with closing(sqlite3.connect(database)) as writer:
                writer.execute('PRAGMA journal_mode=WAL')
                writer.executescript('CREATE TABLE game_dimension(game_pk,graph_iri,season,game_set);'
                    'CREATE TABLE dashboard_build(singleton,build_id);'
                    'CREATE TABLE dashboard_checkpoint(graph_iri,input_sha256);'
                    'CREATE TABLE dashboard_player_admission(graph_iri,proof_json,proof_sha256);'
                    'CREATE TABLE dashboard_player_game(graph_iri,player,plate_appearances);'
                    'CREATE TABLE dashboard_player_metric(graph_iri,player,metric_id,complete,reason);')
                writer.execute('INSERT INTO dashboard_build VALUES (1,?)',('20261203-prepared',))
                writer.execute('INSERT INTO dashboard_checkpoint VALUES (?,?)',(case['graph'],'one'))
                writer.execute('INSERT INTO dashboard_player_admission VALUES (?,?,?)',(case['graph'],json.dumps(proof),'proof'))
                writer.execute('INSERT INTO dashboard_player_game VALUES (?,?,NULL)',(case['graph'],player))
                writer.executemany('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?)',[
                    (case['graph'],player,'empty-game-rate',1,None),(case['graph'],player,'offensive-reach',0,'OFFICIAL_PA_POPULATION')])
                writer.commit()
                helper=SimpleNamespace(working_database=lambda state:database)
                with patch.object(E,'ATTRIBUTION',helper),patch.object(E,'fingerprint',return_value='version'),\
                        patch.object(E.W.A.SCOPE,'excluded_games',return_value={}),\
                        patch.object(E,'repair_plan',side_effect=lambda state,evidence,version,excluded:dict(publicationId=evidence['buildId'],
                            implementationSha256='version',families=[])) as plan:
                    first=E.repair_evidence(state)
                    self.assertEqual(first['evidenceMode'],'prepared')
                    self.assertEqual(E.outstanding(state,case),[player])
                    self.assertIsNone(E.next_game(state));self.assertIsNone(E.next_game(state))
                    self.assertEqual(plan.call_count,1)
                    writer.execute('UPDATE dashboard_checkpoint SET input_sha256=?',('two',));writer.commit()
                    self.assertNotEqual(E.repair_evidence(state)['preparedEvidenceSha256'],first['preparedEvidenceSha256'])
                    self.assertIsNone(E.next_game(state));self.assertEqual(plan.call_count,2)
                    self.assertEqual(pointer.read_bytes(),published)

    def test_whole_game_pa_admission_needs_no_redundant_individual_proof(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);database=state/'published.sqlite';player='urn:player'
            with closing(sqlite3.connect(database)) as db,db:
                db.executescript('CREATE TABLE dashboard_player_admission(graph_iri,proof_json);'
                    'CREATE TABLE dashboard_player_game(graph_iri,player,plate_appearances);'
                    'CREATE TABLE dashboard_player_metric(graph_iri,player,metric_id,complete);')
                db.execute('INSERT INTO dashboard_player_game VALUES (?,?,?)',('urn:graph',player,4))
                db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?)',('urn:graph',player,'empty-game-rate',0))
            E.W.atomic(state/'serving/dashboard-current.json',dict(buildId='20261006T000000Z-fixture',databasePath=str(database)))
            case=dict(graph='urn:graph',excludedPlayerGames=[dict(player=player)])
            self.assertEqual(E.outstanding(state,case),[player])
            with closing(sqlite3.connect(database)) as db,db:db.execute('UPDATE dashboard_player_game SET plate_appearances=NULL')
            self.assertIsNone(E.outstanding(state,case))

    def test_family_plan_discovers_all_matches_once_and_reuses_bounded_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);database=state/'published.sqlite';inventory=state/'inventory.json'
            cases=[dict(gamePk=str(i),graph='urn:graph:'+str(i),excludedPlayerGames=[dict(player='p'+str(i))])
                   for i in (1,2,3,4)]
            E.W.atomic(inventory,dict(publicationId='20260101',games=cases))
            with closing(sqlite3.connect(database)) as db,db:
                db.executescript('CREATE TABLE dashboard_player_admission(graph_iri,proof_json);'
                    'CREATE TABLE dashboard_player_game(graph_iri,player,plate_appearances);'
                    'CREATE TABLE dashboard_player_metric(graph_iri,player,metric_id,complete);')
                for case in cases:
                    pk=case['gamePk'];player='p'+pk
                    db.execute('INSERT INTO dashboard_player_game VALUES (?,?,?)',(case['graph'],player,4))
                    db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?)',
                        (case['graph'],player,'empty-game-rate',int(pk=='1')))
                    E.W.atomic(state/'pipeline/control/mlb-game/empty-game-addition'/(pk+'.json'),
                        dict(status='already-present',implementationSha256='old'))
                # An unapproved game in the same publication never enters work.
                db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?)',('urn:graph:999','p999','empty-game-rate',0))
            pointer=dict(buildId='20261009',databasePath=str(database))
            E.W.atomic(state/'serving/dashboard-current.json',pointer)
            def matches(state,case,previous,players):
                return ['W5-reviewed-walk' if case['gamePk']=='4' else 'D2-defensive-indifference']
            with patch.object(E,'INVENTORY',inventory),patch.object(E,'fingerprint',return_value='new'),\
                    patch.object(E.W.A.SCOPE,'excluded_games',return_value={}),\
                    patch.object(E,'selection_repair_families',side_effect=matches),\
                    patch.object(E,'automatic_walk_retry',return_value=False),\
                    patch.object(E,'repair_plan',wraps=E.repair_plan) as plan:
                self.assertEqual(E.next_game(state)['gamePk'],'2')
                stored=E.W.read(state/'pipeline/control/mlb-game/empty-game-repair-plan.json')
                self.assertEqual([len(g['games']) for g in stored['families']],[2,1])
                self.assertEqual(stored['resolvedGames'],['1'])
                E.W.atomic(state/'pipeline/control/mlb-game/empty-game-addition/2.json',
                    dict(status='complete',implementationSha256='new',attempts=1))
                self.assertEqual(E.next_game(state)['gamePk'],'3')
                E.W.atomic(state/'pipeline/control/mlb-game/empty-game-addition/3.json',
                    dict(status='failed',implementationSha256='new',attempts=2))
                self.assertEqual(E.next_game(state)['gamePk'],'4')
                self.assertEqual(plan.call_count,1)
                E.W.atomic(state/'serving/dashboard-current.json',dict(pointer,buildId='20261010'))
                self.assertEqual(E.next_game(state)['gamePk'],'4')
                self.assertEqual(plan.call_count,2)
                def damaged(state,case,previous,players):
                    if case['gamePk']=='3':raise ValueError('retained source hash mismatch')
                    return matches(state,case,previous,players)
                with patch.object(E,'selection_repair_families',side_effect=damaged):
                    E.W.atomic(state/'serving/dashboard-current.json',dict(pointer,buildId='20261011'))
                    self.assertEqual(E.next_game(state)['gamePk'],'4')
                stored=E.W.read(state/'pipeline/control/mlb-game/empty-game-repair-plan.json')
                self.assertTrue(any(r['gamePk']=='3' and r['reason']=='selection-error' for r in stored['held']))

    def test_resolved_plan_binds_evaluated_checkpoint_and_read_only_current_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);inventory=state/'inventory.json';control=state/'pipeline/control/mlb-game'
            E.W.atomic(inventory,dict(publicationId='20260101',games=[dict(gamePk='1',excludedPlayerGames=[])]))
            receipt=control/'empty-game-addition/1.json'
            E.W.atomic(receipt,dict(status='failed',error='old failure'))
            original=receipt.read_bytes();publication=dict(buildId='prepared-current',preparedEvidenceSha256='prepared')
            def resolved(*args):
                E.W.atomic(receipt,dict(status='failed',error='new failure during planning'))
                return []
            with patch.object(E,'INVENTORY',inventory),patch.object(E,'fingerprint',return_value='version'),\
                    patch.object(E,'repair_evidence',return_value=publication),\
                    patch.object(E.W.A.SCOPE,'excluded_games',return_value={}),\
                    patch.object(E,'open_repair_evidence',side_effect=lambda _:sqlite3.connect(':memory:')),\
                    patch.object(E,'legacy_requests',return_value=([],[])),patch.object(E,'outstanding',side_effect=resolved):
                plan=E.repair_plan(state,publication,'version',excluded={})
                self.assertEqual(plan['resolvedGames'],['1'])
                self.assertEqual(plan['resolvedCheckpointSha256s'],{'1':hashlib.sha256(original).hexdigest()})
                self.assertNotEqual(plan['resolvedCheckpointSha256s']['1'],E.W.sha(receipt))
                plan.update(activeScopeSha256=hashlib.sha256(b'{}').hexdigest(),preparedEvidenceSha256='prepared')
                path=control/'empty-game-repair-plan.json';E.W.atomic(path,plan)
                with patch.object(E,'repair_plan',side_effect=AssertionError('Observation must not plan work')):
                    self.assertEqual(E.current_repair_plan(state),plan)
                    for changes in ({'requiresRediscovery':True},{'publicationId':'old'},
                            {'implementationSha256':'old'},{'activeScopeSha256':'old'},{'preparedEvidenceSha256':'old'}):
                        with self.subTest(changes=changes):
                            E.W.atomic(path,dict(plan,**changes));before=path.read_bytes()
                            self.assertIsNone(E.current_repair_plan(state));self.assertEqual(path.read_bytes(),before)

    def test_shared_balk_identity_keeps_both_runners_and_final_batting_result(self):
        play=copy.deepcopy(self.play)
        extra=copy.deepcopy(play['runners'][0]);extra['details']['runner']['id']=123456
        extra['movement'].update(start='3B',end='score');extra['details']['isScoringEvent']=True
        play['runners'].append(extra)
        rows=E.BK.C.balk_runner_evidence(play,'12')
        self.assertEqual(len(rows),2);self.assertEqual(len({r['actionId'] for r in rows}),1)
        self.assertEqual(play['result'],self.play['result'])
        Graph().parse(data=E.BK.shapes('566279',rows),format='turtle')

    def test_official_credit_retry_requires_new_reconciled_credit_for_an_excluded_player(self):
        raw=(ROOT/'data/raw/samples/2026-07-18/824169.json').read_bytes()
        player='https://baseballontology.org/data/player/664774'
        case=dict(gamePk='824169')
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);source=state/'input.json';source.write_bytes(raw)
            previous=dict(status='already-present',independentRunningDecision=E.INDEPENDENT_DECISION,
                reviewedWalkDecision=E.REVIEW_WALK_DECISION,emptySelectionDecision=E.SELECTION_DECISION,
                officialPACreditDecision=E.PA_CREDIT_DECISION,secondaryErrorDecision=E.ERROR_DECISION,
                selected=dict(scoring=dict(officialPACredits=[]),sourceWitness=dict(path=str(source),sha256=E.W.sha(source))))
            self.assertEqual(E.selection_repair_families(state,case,previous,players=[player]),['EG4-official-pa-credit'])
            self.assertEqual(E.selection_repair_families(state,case,previous,players=['urn:unaffected']),[])
            selected=copy.deepcopy(previous);selected['selected']['scoring']['officialPACredits']=E.SCORING.select(raw,'824169')['officialPACredits']
            self.assertEqual(E.selection_repair_families(state,case,selected,players=[player]),[])
            changed=json.loads(raw)
            changed['liveData']['boxscore']['teams']['home']['players']['ID664774']['stats']['batting']['plateAppearances']+=1
            source.write_text(json.dumps(changed),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'retained source changed'):
                E.selection_repair_families(state,case,previous,players=[player])
            previous['selected']['sourceWitness']['sha256']=E.W.sha(source)
            self.assertEqual(E.selection_repair_families(state,case,previous,players=[player]),[])

    def test_complete_empty_games_do_not_hide_authorized_official_credit_repairs(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);database=state/'published.sqlite';inventory=state/'inventory.json'
            case=dict(gamePk='1',graph='urn:graph',excludedPlayerGames=[dict(player=p) for p in ('credit','source-only','graph-only')])
            E.W.atomic(inventory,dict(publicationId='20260101',games=[case]))
            replacement=dict(code='OFFENSIVE_REPLACEMENT_WITHIN_TURN',atBatIndex=45)
            graph=dict(code='PLAYER_GRAPH_CONFORMANCE')
            proof=dict(implementationSha256=E.E.PLAYER_PARTICIPATION.fingerprint(),eligiblePlayers=[],
                rosterComplete=True,players=[dict(player=p,status='withheld',issues=issues) for p,issues in (
                    ('credit',[replacement,graph]),('source-only',[replacement]),('graph-only',[graph]),
                    ('outside-approved-inventory',[replacement,graph]))])
            with closing(sqlite3.connect(database)) as db,db:
                db.executescript('CREATE TABLE dashboard_player_admission(graph_iri,proof_json);'
                    'CREATE TABLE dashboard_player_game(graph_iri,player,plate_appearances);'
                    'CREATE TABLE dashboard_player_metric(graph_iri,player,metric_id,complete,reason);')
                db.execute('INSERT INTO dashboard_player_admission VALUES (?,?)',(case['graph'],json.dumps(proof)))
                for person in proof['players']:
                    player=person['player']
                    db.execute('INSERT INTO dashboard_player_game VALUES (?,?,?)',(case['graph'],player,None))
                    db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?)',
                        (case['graph'],player,'empty-game-rate',1,None))
                    db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?)',
                        (case['graph'],player,'offensive-reach',0,'OFFICIAL_PA_POPULATION'))
            publication=dict(buildId='20261010',databasePath=str(database))
            E.W.atomic(state/'serving/dashboard-current.json',publication)
            previous=dict(status='resolved-by-reader',implementationSha256='earlier')
            E.W.atomic(state/'pipeline/control/mlb-game/empty-game-addition/1.json',previous)
            with patch.object(E,'INVENTORY',inventory),patch.object(E,'automatic_walk_retry',return_value=False):
                self.assertEqual(E.official_credit_turns(state,case),{'credit':['45']})
                self.assertEqual(E.outstanding(state,case),['credit'])
                self.assertEqual(E.outstanding(state,case,include_credit=False),[])
                self.assertEqual(E.selection_repair_families(state,case,previous,players=['credit']),['EG4-official-pa-credit'])
                plan=E.repair_plan(state,publication,'new',excluded={})
                self.assertEqual(plan['families'][0]['family'],'EG4-official-pa-credit')
                self.assertEqual(plan['families'][0]['games'][0]['players'],['credit'])
                # The same already selected credit does not repeatedly reopen.
                completed=dict(previous,officialPACreditDecision=E.PA_CREDIT_DECISION,
                    selected=dict(scoring=dict(officialPACredits=[dict(atBatIndex='45')])))
                self.assertEqual(E.selection_repair_families(state,case,completed,players=['credit']),[])
                with closing(sqlite3.connect(database)) as db,db:
                    db.execute("UPDATE dashboard_player_metric SET complete=1,reason=NULL WHERE metric_id='offensive-reach'")
                self.assertEqual(E.outstanding(state,case),[])

    def test_official_credit_only_selection_uses_existing_scoring_maps_without_runner_context(self):
        raw=(ROOT/'data/raw/samples/2026-07-18/824169.json').read_bytes()
        player='https://baseballontology.org/data/player/664774'
        with patch.object(E,'prepare',side_effect=AssertionError('Unrelated runner context must not run')):
            selected=E.select(raw,'824169',[player],credit_turns={player:['31']})
        self.assertTrue(selected['officialCreditOnly'])
        self.assertEqual(selected['plateAppearances'],['31'])
        self.assertEqual([r['player'] for r in selected['scoring']['officialPACredits']],[player])
        self.assertEqual(selected['scoring']['rbiCredits'],[])
        self.assertEqual(selected['scoring']['secondaryErrors'],[])
        with tempfile.TemporaryDirectory() as directory:
            context=Path(directory)/'game-context.json';mapping=Path(directory)/'selected.ttl'
            with patch.object(E.W.A,'subset_mapping') as subset:
                E.execution_inputs(raw,'824169',selected,context,mapping)
            self.assertEqual(set(subset.call_args.args[2]),
                {'OfficialPAJudgmentMap','OfficialPADecisionMap','OfficialPARecordMap','OfficialPARuleMap'})
            self.assertFalse((context.parent/'game.json').exists())
        Graph().parse(data=E.shapes('824169',selected),format='turtle')
        self.assertIsNone(E.project_census('runnerHistoryAdmission',{},selected))
        with self.assertRaisesRegex(ValueError,'not independently reconciled'):
            E.select_official_credit(raw,'824169',[player],{player:[]})
        with self.assertRaisesRegex(ValueError,'outside selected batters'):
            E.select_official_credit(raw,'824169',[player],{player:['30']})
        with self.assertRaisesRegex(ValueError,'duplicate requested turn'):
            E.select_official_credit(raw,'824169',[player],{player:['31','31']})
        with self.assertRaisesRegex(ValueError,'exceeds approved player-games'):
            E.select_official_credit(raw,'824169',['urn:unapproved'],{'urn:unapproved':['31']})
        with patch.object(E.SCORING.S,'pa_rows',return_value=selected['scoring']['officialPACredits']*2):
            with self.assertRaisesRegex(ValueError,'not independently reconciled'):
                E.select_official_credit(raw,'824169',[player],{player:['31']})

    def test_official_credit_retains_unrelated_zero_roster_member_but_rejects_participant_changes(self):
        raw=(ROOT/'data/raw/samples/2026-07-18/824169.json').read_bytes()
        player='https://baseballontology.org/data/player/664774'
        selected=E.select(raw,'824169',[player],credit_turns={player:['31']})
        selected['sourceWitness']=dict(path='retained-input',sha256='original')
        old=copy.deepcopy(selected['battingCensus'])
        bench=dict(player='https://baseballontology.org/data/player/999999',team=old['roster'][0]['team'],
            side=old['roster'][0]['side'],officialPA=0,zeroBasis='reconciled-team-total-zero-residual')
        old['roster'].append(bench);before=copy.deepcopy(old)
        updated,shape,_=E.project_census('battingAdmission',old,selected)
        self.assertEqual(old,before)
        self.assertEqual(updated['roster'],before['roster'])
        self.assertIn(bench['player'],shape)
        for field,value in [('officialPA',1),('officialPA',None)]:
            damaged=copy.deepcopy(old);damaged['roster'][-1][field]=value
            with self.assertRaisesRegex(ValueError,'roster/counts'):E.project_census('battingAdmission',damaged,selected)
        damaged=copy.deepcopy(old)
        damaged['members'][0].setdefault('actualBatters',[]).append(dict(playerId='999999'))
        with self.assertRaisesRegex(ValueError,'roster/counts'):E.project_census('battingAdmission',damaged,selected)
        damaged=copy.deepcopy(selected);damaged['battingCensus']['roster'][0]['team']='urn:another-team'
        with self.assertRaisesRegex(ValueError,'roster/counts'):E.project_census('battingAdmission',old,damaged)
        damaged=copy.deepcopy(selected)
        damaged['battingCensus']['roster']=[r for r in damaged['battingCensus']['roster'] if r['player']!=player]
        with self.assertRaisesRegex(ValueError,'roster/counts'):E.project_census('battingAdmission',old,damaged)

    def test_initial_credit_job_survives_resolved_source_warning_without_broadening_scope(self):
        player='https://baseballontology.org/data/player/641487'
        case=E.approved_case('822918')
        proof=dict(players=[dict(player=player,status='withheld',issues=[dict(code='PLAYER_GRAPH_CONFORMANCE')])])
        with closing(sqlite3.connect(':memory:')) as db,db:
            db.execute('CREATE TABLE dashboard_player_metric(graph_iri,player,metric_id,complete,reason)')
            db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?)',
                (case['graph'],player,'offensive-reach',0,'OFFICIAL_PA_POPULATION'))
            self.assertEqual(E.official_credit_turns(Path('.'),case,db,individual=proof,counts={player:None}),{player:['48']})
            self.assertEqual(E.official_credit_turns(Path('.'),case,db,individual=proof,counts={player:1}),{})
            other=dict(case,gamePk='824169')
            self.assertEqual(E.official_credit_turns(Path('.'),other,db,individual=proof,counts={player:None}),{})

    def test_later_official_credit_projection_preserves_prior_verified_batter_identity(self):
        raw=(ROOT/'data/raw/samples/2026-07-18/824169.json').read_bytes()
        player='https://baseballontology.org/data/player/664774'
        selected=E.select_official_credit(raw,'824169',[player],{player:['31']})
        selected['sourceWitness']=dict(path='independent-source',sha256='retained-source')
        prior=copy.deepcopy(selected['battingCensus'])
        row=next(r for r in prior['members'] if r['atBatIndex']==31)
        actual=next(r for r in row['actualBatters'] if r['playerId']=='664774')
        identity=dict(atBatIndex=31,plateAppearance=row['pa'],player=player,role=player+'/role/batter',
            canonicalAct=actual['actIri'],retainedAct=row['pa']+'/batter-act',pitchIds=actual['pitchIds'],
            provenance=dict(path='immutable-q4l-request',sha256='original-request'))
        actual['actIri']=identity['retainedAct']
        prior['retainedBatterActIdentities']=dict(decision=E.LEGACY_DECISION,identities=[identity])
        updated,_,_=E.project_census('battingAdmission',prior,selected)
        self.assertEqual(updated['retainedBatterActIdentities'],prior['retainedBatterActIdentities'])
        self.assertEqual(next(r for r in updated['members'] if r['atBatIndex']==31)['actualBatters'],row['actualBatters'])
        # A new response with changed participation cannot inherit the choice.
        selected['battingCensus']['members'][31]['actualBatters'][0]['pitchIds'].append('another-pitch')
        with self.assertRaisesRegex(ValueError,'actual participation changed'):
            E.project_census('battingAdmission',prior,selected)

    def test_initial_credit_uses_only_exact_retained_bytes_and_four_existing_maps(self):
        initial=E.initial_credit_case('822918');raw=b'{"gamePk":822918}'
        initial['retainedInput']['sha256']=hashlib.sha256(raw).hexdigest()
        player='https://baseballontology.org/data/player/641487';pa='https://baseballontology.org/data/game/822918/plate-appearance/48'
        source=dict(status='reconciled',members=[dict(pa=pa,atBatIndex=48,player=player,officialCredit=True,
            actualBatters=[dict(playerId='645302'),dict(playerId='641487')])])
        with tempfile.TemporaryDirectory() as directory,patch.object(E,'initial_credit_case',return_value=initial),\
                patch.object(E.urllib.request,'urlopen',side_effect=AssertionError('EG4N cannot acquire')):
            state=Path(directory);path=state/initial['retainedInput']['stateRelativePath']
            path.parent.mkdir(parents=True);path.write_bytes(raw)
            witness=E.acquire(state,'822918',initial_credit=True)
            self.assertEqual(witness['sha256'],hashlib.sha256(raw).hexdigest())
            with patch.object(E.SCORING.B,'census',return_value=source),\
                    patch.object(E,'prepare',side_effect=AssertionError('Unrelated context must not run')):
                selected=E.select(raw,'822918',[player],credit_turns={player:['48']})
                self.assertEqual(selected['initialBatterCreditDecision'],E.INITIAL_CREDIT_DECISION)
                self.assertEqual(selected['unresolvedDependencies'][0]['code'],'RETAINED_ACT_IDENTITY_AND_COUNT_AWARD')
                for content,turns in ((raw+b' ',{player:['48']}),(raw,{player:['47']}),(raw,{player:['48','48']})):
                    with self.assertRaisesRegex(ValueError,'exact retained source'):
                        E.select_official_credit(content,'822918',[player],turns)
            with patch.object(E.W.A,'subset_mapping') as mapping:
                E.execution_inputs(raw,'822918',selected,state/'game-context.json',state/'selected.ttl')
            self.assertEqual(set(mapping.call_args.args[2]),
                {'OfficialPAJudgmentMap','OfficialPADecisionMap','OfficialPARecordMap','OfficialPARuleMap'})
            path.write_bytes(raw+b' ')
            with self.assertRaisesRegex(ValueError,'retained source changed'):E.acquire(state,'822918',initial_credit=True)
            path.unlink()
            with patch.object(E.E,'retained_raw_witness',return_value=None):
                with self.assertRaisesRegex(ValueError,'acquisition is outside'):E.acquire(state,'822918',initial_credit=True)

    def test_contact_retry_requires_new_complete_links_for_a_still_excluded_player(self):
        from test_empty_game_selections import RemainingSelections
        witness,=RemainingSelections().witnesses('EG2a')
        play=witness['play'];pa=str(witness['atBatIndex'])
        player='https://baseballontology.org/data/player/'+str(play['matchup']['batter']['id'])
        history=dict(sourceConsistency='consistent',episodeMembership=[dict(atBatIndex=pa,
            runnerIndex=str(i),runnerId=str(r['details']['runner']['id']),lifetimeKey='runner-'+str(r['details']['runner']['id']))
            for i,r in enumerate(play['runners'])])
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);source=state/'input.json'
            E.W.atomic(source,dict(liveData=dict(plays=dict(allPlays=[play]))))
            prior=dict(status='complete',independentRunningDecision=E.INDEPENDENT_DECISION,
                reviewedWalkDecision=E.REVIEW_WALK_DECISION,emptySelectionDecision=E.SELECTION_DECISION,
                officialPACreditDecision=E.PA_CREDIT_DECISION,secondaryErrorDecision=E.ERROR_DECISION,
                selected=dict(contactCensus=dict(plays=[dict(atBatIndex=pa,status='withheld',links=[])]),
                    sourceWitness=dict(path=str(source),sha256=E.W.sha(source))))
            case=dict(gamePk=str(witness['gamePk']))
            with patch.object(E.C,'personal_runner_histories',return_value=history), \
                    patch.object(E.SCORING,'select',return_value=dict(secondaryErrors=[],rbiCredits=[])):
                self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),['EG2a-contact-prefix'])
                legacy=copy.deepcopy(prior);legacy.pop('emptySelectionDecision')
                self.assertEqual(E.selection_repair_families(state,case,legacy,players=[player]),['EG2a-contact-prefix'])
                self.assertEqual(E.selection_repair_families(state,case,prior,players=['urn:unaffected']),[])
                complete=copy.deepcopy(prior)
                complete['selected']['contactCensus']['plays'][0]['links']=E.C.batted_runner_resolution_links(play,pa,history)
                self.assertEqual(E.selection_repair_families(state,case,complete,players=[player]),[])
                context=state/'pipeline/evidence/mlb-game'/case['gamePk']/'repair/game-context.json'
                E.W.atomic(context,dict(liveData=dict(plays=dict(allPlays=[dict(atBatIndex=int(pa),
                    **{E.C.CONTEXT_KEY:dict(battedRunnerResolutions=[])})]))))
                compact=copy.deepcopy(prior);compact['sourceWitness']=compact.pop('selected')['sourceWitness']
                compact.update(deltaPath=str(context.parent/'addition.ttl'),executionContextSha256=E.W.sha(context))
                self.assertEqual(E.selection_repair_families(state,case,compact,players=[player]),['EG2a-contact-prefix'])
                context.write_text('{}',encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'retained context changed'):
                    E.selection_repair_families(state,case,compact,players=[player])
            with patch.object(E.C,'personal_runner_histories',return_value={}), \
                    patch.object(E.SCORING,'select',return_value=dict(secondaryErrors=[],rbiCredits=[])):
                self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),[])
            source.write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'retained source changed'):
                E.selection_repair_families(state,case,prior,players=[player])
            source.unlink()
            prior['selected']['context']=dict(liveData=dict(plays=dict(allPlays=[play])))
            self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),[])

    def test_legacy_discovery_uses_prepared_scope_and_immutable_retained_requests(self):
        with tempfile.TemporaryDirectory() as directory,closing(sqlite3.connect(':memory:')) as db:
            state=Path(directory);raw=b'{"gamePk":9001}';source=state/'input.json';source.write_bytes(raw)
            marker=state/'promotion.json';E.W.atomic(marker,{})
            rdf=state/'graph.ttl';rdf.write_text('<urn:old-act> <urn:preserved> <urn:child> .',encoding='utf-8')
            promotion=dict(path=str(marker),sha256=E.W.sha(marker),rdfPath=str(rdf),
                authoritativeRdfSha256=E.W.sha(rdf),graph='urn:g:9001')
            witness=dict(path=str(source),sha256=E.W.sha(source),provenance=dict(path=str(marker),sha256=E.W.sha(marker)))
            selection=dict(plateAppearances=['48'],players=['urn:player'],context={},mapNames=['BatterActMap'],
                battingCensus=dict(members=[dict(atBatIndex=48,player='urn:player')]),
                identityReuses=[dict(atBatIndex=48,canonicalAct='urn:new',retainedAct='urn:old',sourceSha256=witness['sha256'])])
            db.executescript('CREATE TABLE game_dimension(game_pk,graph_iri,season,game_set);'
                'CREATE TABLE dashboard_player_metric(graph_iri,player,metric_id,complete,reason);')
            for pk,season,game_set,metric in [('9001',2026,'regular_season','offensive-reach'),
                    ('9002',2026,'spring_training','offensive-reach'),('9003',2025,'regular_season','offensive-reach'),
                    ('9004',2026,'regular_season','defensive-difficulty')]:
                db.execute('INSERT INTO game_dimension VALUES (?,?,?,?)',(pk,'urn:g:'+pk,season,game_set))
                db.execute('INSERT INTO dashboard_player_metric VALUES (?,?,?,?,?)',
                    ('urn:g:'+pk,'urn:player',metric,0,'OFFICIAL_PA_POPULATION'))
            utility=SimpleNamespace(retained_witnesses=lambda state,pk:[witness])
            helper=SimpleNamespace(select=lambda raw,pk,graph,indices=None:copy.deepcopy(selection))
            with patch.object(E,'legacy_promotion',return_value=promotion) as promoted,\
                    patch.object(E,'legacy_helper',return_value=helper),patch.object(E,'ATTRIBUTION',utility),\
                    patch.object(E,'legacy_batting_admission',return_value=None),\
                    patch.object(E.urllib.request,'urlopen',side_effect=AssertionError('No Q4L acquisition')):
                requests,held=E.legacy_requests(state,dict(buildId='first'),db,'version',{})
                self.assertEqual(held,[]);self.assertEqual([r['gamePk'] for r in requests],['9001'])
                path=Path(requests[0]['requestPath']);saved=path.read_bytes()
                repeated,_=E.legacy_requests(state,dict(buildId='later'),db,'version',{})
                self.assertEqual(repeated,requests);self.assertEqual(path.read_bytes(),saved)
                self.assertEqual({call.args[1] for call in promoted.call_args_list},{'9001'})
                excluded,_=E.legacy_requests(state,dict(buildId='later'),db,'version',{'9001':{}})
                self.assertEqual(excluded,[])
                path.write_bytes(saved+b' ')
                requests,held=E.legacy_requests(state,dict(buildId='later'),db,'version',{})
                self.assertEqual(requests,[]);self.assertIn('immutable request changed',held[0]['error'])

    def test_legacy_tick_binds_source_promotion_and_limits_exact_request_retries(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);pk='9001';source=state/'input.json';source.write_bytes(b'{"gamePk":9001}')
            marker=state/'promotion.json';E.W.atomic(marker,{})
            rdf=state/'graph.ttl';rdf.write_text('<urn:old> <urn:p> <urn:child> .',encoding='utf-8')
            promotion=dict(path=str(marker),sha256=E.W.sha(marker),rdfPath=str(rdf),authoritativeRdfSha256=E.W.sha(rdf))
            witness=dict(path=str(source),sha256=E.W.sha(source),provenance=dict(path=str(marker),sha256=E.W.sha(marker)))
            selected=dict(plateAppearances=['48'],unresolved=[])
            request=dict(gamePk=pk,decision=E.LEGACY_DECISION,implementationSha256='version',
                promotion=promotion,sourceWitness=witness,selected=selected)
            path=state/'pipeline/control/mlb-game/empty-game-addition'/pk/'requests/request.json';E.W.atomic(path,request)
            item=dict(gamePk=pk,requestPath=str(path),requestSha256=E.W.sha(path))
            helper=SimpleNamespace(select=lambda raw,pk,graph,indices=None:copy.deepcopy(selected))
            with patch.object(E,'fingerprint',return_value='version'),patch.object(E.W.A.SCOPE,'active',return_value=True),\
                    patch.object(E,'legacy_promotion',return_value=promotion),patch.object(E,'legacy_helper',return_value=helper),\
                    patch.object(E,'legacy_batting_admission',return_value=None),\
                    patch.object(E.W,'add_game',side_effect=ValueError('owning SHACL failed')) as add,\
                    patch.object(E.urllib.request,'urlopen',side_effect=AssertionError('No Q4L acquisition')):
                first=E.legacy_tick(state,item,None,None,None)
                second=E.legacy_tick(state,item,None,None,None)
                third=E.legacy_tick(state,item,None,None,None)
                self.assertEqual((first['attempts'],second['attempts'],third['attempts']),(1,2,2))
                self.assertEqual(add.call_count,2)
                repair=add.call_args.kwargs['repair']
                self.assertEqual(repair['decisions'],dict(decision=E.LEGACY_DECISION))
                chosen=repair['select'](source.read_bytes(),pk)
                self.assertEqual(chosen['identityRequest']['sha256'],item['requestSha256'])
                self.assertEqual(chosen['identityRequest']['promotion'],promotion)

    def test_legacy_owner_attaches_verified_independent_batting_proof_when_marker_lacks_it(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);marker=state/'promotion.json';E.W.atomic(marker,dict(rawSha256='original'))
            current=dict(gamePk='1',rawSha256='original',promotionManifestSha256='promotion')
            path=state/'b1.json';E.W.atomic(path,dict(sourceSha256='later',sourceProducerSha256='source-producer',
                implementationSha256='independent-producer',status='withheld'))
            E.W.atomic(path.with_suffix('.receipt.json'),dict(proofSha256=E.W.sha(path)))
            proof=dict(E.W.read(path),proofSha256=E.W.sha(path))
            with patch.object(E.W.I,'validated_promotion_record',return_value=current),\
                    patch.object(E.E.EXISTING_GRAPH,'load',return_value=proof) as load,\
                    patch.object(E.E,'refresh_path',return_value=path):
                retained=E.legacy_batting_admission(state,dict(path=str(marker)),'1')
                self.assertEqual(retained['sha256'],E.W.sha(path))
                self.assertEqual(retained['sourceBinding']['sourceSha256'],'later')
                self.assertEqual(retained['sourceBinding']['sourceProducerSha256'],'source-producer')
                selected=dict(legacyBatterIdentityDecision=E.LEGACY_DECISION,retainedBattingAdmission=retained)
                with patch.object(E.W,'revalidate',return_value={}) as revalidate:
                    E.revalidate(E.W.read(marker),{},None,None,None,None,selected,'1',None)
                self.assertEqual(revalidate.call_args.args[0]['battingAdmission'],str(path))
                self.assertEqual(revalidate.call_args.kwargs['source_bindings']['battingAdmission'],retained['sourceBinding'])
                self.assertNotIn('battingAdmission',E.W.read(marker))  # No pre-validation marker edit.
                load.return_value=None
                with self.assertRaisesRegex(ValueError,'awaits its existing independent B1'):
                    E.legacy_batting_admission(state,dict(path=str(marker)),'1')

    def test_changed_legacy_promotion_invalidates_cached_request_without_spending_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);pk='9001';control=state/'pipeline/control/mlb-game'
            source=state/'input.json';source.write_bytes(b'{}')
            marker=state/'pipeline/evidence/nifi/game-promotion'/pk/'prior.json'
            E.W.atomic(marker,dict(promotedAtUtc='first'))
            promotion=dict(path=str(marker),sha256=E.W.sha(marker))
            witness=dict(path=str(source),sha256=E.W.sha(source),provenance=dict(path=str(marker),sha256=E.W.sha(marker)))
            request=dict(gamePk=pk,decision=E.LEGACY_DECISION,implementationSha256='version',
                promotion=promotion,sourceWitness=witness,selected=dict(plateAppearances=['48']))
            path=control/'empty-game-addition'/pk/'requests/request.json';E.W.atomic(path,request)
            item=dict(gamePk=pk,players=['p'],firstRoute=False,requestPath=str(path),requestSha256=E.W.sha(path))
            scope=hashlib.sha256(json.dumps({},sort_keys=True).encode()).hexdigest()
            plan=dict(publicationId='20261010',implementationSha256='version',activeScopeSha256=scope,
                families=[dict(family='Q4L-legacy-batter-identity',games=[item])])
            E.W.atomic(control/'empty-game-repair-plan.json',plan)
            E.W.atomic(state/'serving/dashboard-current.json',dict(buildId='20261010',databasePath='unused'))
            with patch.object(E,'fingerprint',return_value='version'),patch.object(E.W.A.SCOPE,'active',return_value=True),\
                    patch.object(E,'legacy_promotion',return_value=dict(promotion,sha256='new-promotion')),\
                    patch.object(E.W.A.SCOPE,'excluded_games',return_value={}),patch.object(E.W,'add_game') as add:
                result=E.legacy_tick(state,item,None,None,None)
                self.assertEqual((result['status'],result['attempts']),('stale-request',0));add.assert_not_called()
                self.assertTrue(E.W.read(control/'empty-game-repair-plan.json')['requiresRediscovery'])
                replacement=dict(plan,families=[])
                with patch.object(E,'repair_plan',return_value=replacement) as rebuild:
                    self.assertIsNone(E.next_game(state));rebuild.assert_called_once()
                # Even an older exhausted receipt must reopen discovery when a
                # different owner publishes, without waiting for SQL publication.
                E.W.atomic(control/'empty-game-repair-plan.json',plan)
                E.W.atomic(control/'empty-game-addition'/(pk+'.json'),dict(status='failed',attempts=2,
                    requestSha256=item['requestSha256'],implementationSha256='version'))
                E.W.atomic(marker.with_name('new.json'),dict(promotedAtUtc='newer'))
                with patch.object(E,'repair_plan',return_value=replacement) as rebuild:
                    self.assertIsNone(E.next_game(state));rebuild.assert_called_once()

    def test_scoring_balk_uses_existing_run_process_and_rejects_wrong_result_type(self):
        row=dict(atBatIndex='37',runnerIndex='0',runnerId='702332',resolutionKind='score',actionId='fixture-balk')
        game='https://baseballontology.org/data/game/822846'
        iri=lambda suffix:URIRef(game+suffix)
        b=Namespace('https://baseballontology.org/');o=Namespace('http://purl.obolibrary.org/obo/')
        c=Namespace('https://www.commoncoreontologies.org/')
        record,act,resolution,pa,process,judgment,decision=map(iri,('/runner-record/37/0',
            '/runner-act/movement/37/0','/runner-resolution/score/37/0','/plate-appearance/37',
            '/process/balk/fixture-balk','/judgment/balk/fixture-balk','/decision/balk/fixture-balk'))
        rule=b['data/rule/balk'];data=Graph()
        triples=[(record,RDF.type,b.BaseballEventRecord),
            *[(record,c.ont00001808,node) for node in (act,resolution,process,judgment,decision)],
            (act,RDF.type,b.BaserunningAct),(act,o.BFO_0000132,pa),(act,o.BFO_0000057,b['data/player/702332']),
            (resolution,RDF.type,b.RunProcess),(resolution,o.BFO_0000062,act),(resolution,o.BFO_0000132,pa),
            (process,RDF.type,b.BalkProcess),(process,o.BFO_0000132,pa),(process,o.BFO_0000117,judgment),
            (process,c.ont00001920,rule),(rule,RDF.type,b.BalkRule),
            (judgment,RDF.type,b.UmpireJudgmentAct),(judgment,o.BFO_0000132,process),
            (judgment,c.ont00001921,rule),(judgment,c.ont00001986,decision),
            (decision,RDF.type,b.BaseballDecisionICE),(decision,c.ont00001808,process)]
        for triple in triples:data.add(triple)
        shapes=Graph().parse(data=E.BK.shapes('822846',[row]),format='turtle')
        self.assertTrue(validate(data,shacl_graph=shapes)[0])
        data.remove((resolution,RDF.type,b.RunProcess));data.add((resolution,RDF.type,b.SafeProcess))
        self.assertFalse(validate(data,shacl_graph=shapes)[0])

    def test_award_retry_completes_a_previously_skipped_turn_once(self):
        document=copy.deepcopy(self.document)
        season=str(document['gameData']['game']['season'])
        play=next(p for p in document['liveData']['plays']['allPlays']
            if p['result']['eventType']=='walk' and E.C.runner_metric_evidence(p,str(p['atBatIndex']),season,document=document)['awardAdvances'])
        awards=E.C.runner_metric_evidence(play,str(play['atBatIndex']),season,document=document)['awardAdvances']
        player='https://baseballontology.org/data/player/'+str(play['matchup']['batter']['id'])
        document['liveData']['plays']['allPlays']=[play]
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);source=state/'input.json';E.W.atomic(source,document)
            prior=dict(status='already-present',independentRunningDecision=E.INDEPENDENT_DECISION,
                reviewedWalkDecision=E.REVIEW_WALK_DECISION,emptySelectionDecision=E.SELECTION_DECISION,
                officialPACreditDecision=E.PA_CREDIT_DECISION,secondaryErrorDecision=E.ERROR_DECISION,
                selected=dict(context=dict(liveData=dict(plays=dict(allPlays=[]))),
                    sourceWitness=dict(path=str(source),sha256=E.W.sha(source))))
            case=dict(gamePk='566279')
            self.addCleanup(patch.stopall)
            patch.object(E.SCORING,'select',return_value=dict(secondaryErrors=[],rbiCredits=[])).start()
            self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),['EG1-award-completion'])
            self.assertEqual(E.selection_repair_families(state,case,prior,players=['urn:unaffected']),[])
            prior['selected']['context']['liveData']['plays']['allPlays']=[{E.C.CONTEXT_KEY:dict(awardAdvances=awards)}]
            self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),[])
            prior['selected']['context']['liveData']['plays']['allPlays']=[]
            play['playEvents'][-1]['count']['balls']=3;E.W.atomic(source,document)
            prior['selected']['sourceWitness']['sha256']=E.W.sha(source)
            self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),[])

    def test_selected_census_addition_preserves_old_source_and_does_not_expand_scope(self):
        raw=self.raw;game='https://baseballontology.org/data/game/566279'
        full=E.R.H.census(raw,'566279');old=copy.deepcopy(full)
        selected_histories=full['history']['histories'][:2]
        selected_keys={h['lifetimeKey'] for h in selected_histories}
        old['history']['histories']=full['history']['histories'][2:3]
        old_keys={h['lifetimeKey'] for h in old['history']['histories']}
        old['history']['episodeMembership']=[r for r in old['history']['episodeMembership'] if r['lifetimeKey'] in old_keys]
        old['history']['placementAdjudications']=[];old['populationComplete']=False
        selected=dict(sourceWitness=dict(path='retained-input.json',sha256=hashlib.sha256(raw).hexdigest()),
            history=dict(histories=selected_histories,
                episodeMembership=[r for r in full['history']['episodeMembership'] if r['lifetimeKey'] in selected_keys],
                placementAdjudications=[]))
        updated,shape,provenance=E.project_census('runnerHistoryAdmission',old,selected)
        self.assertEqual({h['lifetimeKey'] for h in updated['history']['histories']},old_keys|selected_keys)
        self.assertEqual(len(old['history']['histories']),1);self.assertFalse(updated['populationComplete'])
        self.assertEqual(updated['sourceSha256'],old['sourceSha256'])
        self.assertEqual(provenance['addedHistoryKeys'],sorted(selected_keys))
        Graph().parse(data=shape,format='turtle')
        old_contact=dict(gamePk='566279',sourceSha256='original',plays=[
            dict(atBatIndex='12',playId='contact',status='withheld',links=[],memberships=[])])
        link=dict(atBatIndex='12',runnerIndex='0',resolutionKind='advance',playId='contact')
        selected.update(plateAppearances=['12'],contactCensus=dict(plays=[dict(old_contact['plays'][0],
            status='admitted',links=[link])]))
        updated,shape,provenance=E.project_census('contactContinuationAdmission',old_contact,selected)
        self.assertEqual(updated['plays'][0]['links'],[link]);self.assertEqual(updated['sourceSha256'],'original')
        Graph().parse(data=shape,format='turtle')
        selected['contactCensus']['plays'][0]['links']=[]
        with self.assertRaisesRegex(ValueError,'remove an existing source obligation'):
            E.project_census('contactContinuationAdmission',updated,selected)

    def test_scoring_retry_compares_facts_even_after_the_decision_was_applied(self):
        raw=(ROOT/'data/raw/samples/2026-07-18/824169.json').read_bytes()
        scoring=E.SCORING.select(raw,'824169');context=E.prepare(raw)
        credit=scoring['rbiCredits'][0];player=credit['player'];case=dict(gamePk='824169')
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);source=state/'input.json';source.write_bytes(raw)
            prior=dict(status='complete',independentRunningDecision=E.INDEPENDENT_DECISION,
                reviewedWalkDecision=E.REVIEW_WALK_DECISION,emptySelectionDecision=E.SELECTION_DECISION,
                officialPACreditDecision=E.PA_CREDIT_DECISION,secondaryErrorDecision=E.ERROR_DECISION,
                selected=dict(context=context,scoring=copy.deepcopy(scoring),
                    sourceWitness=dict(path=str(source),sha256=E.W.sha(source))))
            self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),[])
            prior['selected']['scoring']['rbiCredits'].remove(credit)
            self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),['EG5-scoring-completion'])
            self.assertEqual(E.selection_repair_families(state,case,prior,players=['urn:unaffected']),[])
            prior['selected']['scoring']['rbiCredits'].append(credit)
            self.assertEqual(E.selection_repair_families(state,case,prior,players=[player]),[])

    def test_contact_check_includes_selected_later_history_dependency_only(self):
        root='https://baseballontology.org/data/game/824897'
        link=dict(atBatIndex='67',runnerIndex='3',resolutionKind='score',playId='contact')
        other=dict(link,runnerIndex='4')
        member=dict(atBatIndex='67',runnerIndex='3',lifetimeKey='selected-history')
        other_member=dict(member,runnerIndex='4',lifetimeKey='unselected-history')
        old=dict(gamePk='824897',sourceSha256='original',plays=[
            dict(atBatIndex='67',playId='contact',status='withheld',links=[],memberships=[])])
        selected=dict(sourceWitness=dict(sha256='later-source'),plateAppearances=['64'],
            contactCensus=dict(plays=[dict(old['plays'][0],status='admitted',links=[link,other],
                                         memberships=[member,other_member])]),
            history=dict(episodeMembership=[member]),
            context=dict(liveData=dict(plays=dict(allPlays=[{E.C.CONTEXT_KEY:dict(battedRunnerResolutions=[link])}]))))
        updated,shape,provenance=E.project_census('contactContinuationAdmission',old,selected)
        play,=updated['plays']
        self.assertEqual(play['links'],[link]);self.assertEqual(play['memberships'],[member])
        self.assertEqual(play['status'],'withheld');self.assertEqual(old['plays'][0]['links'],[])
        self.assertEqual(provenance['updatedContactPlateAppearances'],['67'])
        o=Namespace('http://purl.obolibrary.org/obo/');b=Namespace('https://baseballontology.org/')
        data=Graph();contact=URIRef(root+'/process/batted-ball-play/contact')
        resolution=URIRef(root+'/runner-resolution/score/67/3')
        data.add((contact,o.BFO_0000117,resolution));data.add((resolution,RDF.type,b.RunnerResolutionProcess))
        data.add((URIRef(root+'/runner-trajectory/selected-history'),o.BFO_0000117,URIRef(root+'/runner-episode/67/3')))
        self.assertFalse(validate(data,shacl_graph=Graph().parse(data=E.CONTACT.shape_text(old),format='turtle'))[0])
        self.assertTrue(validate(data,shacl_graph=Graph().parse(data=shape,format='turtle'))[0])
        data.add((contact,o.BFO_0000117,URIRef(root+'/runner-resolution/score/67/4')))
        data.add((URIRef(root+'/runner-resolution/score/67/4'),RDF.type,b.RunnerResolutionProcess))
        self.assertTrue(validate(data,shacl_graph=Graph().parse(data=shape,format='turtle'))[0])
        # A preserved link is allowed only by the exact independent census.
        data.remove((contact,o.BFO_0000117,URIRef(root+'/runner-resolution/score/67/4')))
        data.add((contact,o.BFO_0000117,URIRef(root+'/runner-resolution/score/67/99')))
        data.add((URIRef(root+'/runner-resolution/score/67/99'),RDF.type,b.RunnerResolutionProcess))
        self.assertFalse(validate(data,shacl_graph=Graph().parse(data=shape,format='turtle'))[0])

    def test_balk_context_preserves_existing_censuses_and_proof_identities(self):
        prior=subprocess.check_output(['git','show','8f1835b:Baseball/scripts/pipeline/prepare-rml-context.py'])
        # Test the historical BK1 pair; later accepted selectors have their
        # own compatibility checks and must not invalidate this old record.
        current=subprocess.check_output(['git','show','6db4a46:Baseball/scripts/pipeline/prepare-rml-context.py'])
        before=ast.parse(prior);after=ast.parse(current)
        after.body=[n for n in after.body if getattr(n,'name',None)!='balk_runner_evidence']
        main=next(n for n in after.body if getattr(n,'name',None)=='main')
        removed=0
        for node in ast.walk(main):
            if not isinstance(node,ast.Dict):continue
            keep=[(k,v) for k,v in zip(node.keys,node.values) if not (isinstance(k,ast.Constant) and k.value=='balkAdvances')]
            removed+=len(node.keys)-len(keep)
            node.keys=[k for k,v in keep];node.values=[v for k,v in keep]
        self.assertEqual(removed,1);self.assertEqual(ast.dump(before),ast.dump(after))
        bridge=E.E.read(E.E.COMPATIBILITY_PATH)['balkRunnerAttribution']
        self.assertEqual(hashlib.sha256(prior).hexdigest(),bridge['previousContextSha256'])
        self.assertEqual(hashlib.sha256(current).hexdigest(),bridge['currentContextSha256'])
        for family,entry in bridge['families'].items():
            adapter=E.E.module(E.HERE/(family+'-admission.py'),'bk1_check_'+family.replace('-','_'))
            self.assertEqual(E.E.code_equivalence(family,entry['previousImplementationSha256'],entry['currentImplementationSha256'],
                _context=bridge['currentContextSha256'])['kind'],
                'unchanged-proof-dependencies')
            self.assertIsNone(E.E.code_equivalence(family,'unknown',adapter.fingerprint()))

    def test_w4_retries_only_matching_retained_player_games_once(self):
        from test_award_origin_final_decision import FinalSourceDecisionTests
        play,document=FinalSourceDecisionTests().automatic_walk()
        document['gameData']={'game':{'season':'2026'}}
        player='https://baseballontology.org/data/player/'+str(play['matchup']['batter']['id'])
        case=dict(gamePk='566279',excludedPlayerGames=[dict(player=player)])
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);source=state/'input.json';E.W.atomic(source,document)
            prior=dict(status='already-present',sourceWitness=dict(path=str(source),sha256=E.W.sha(source)))
            with patch.object(E.C,'personal_runner_histories',return_value={'sourceConsistency':'consistent'}):
                self.assertTrue(E.automatic_walk_retry(state,case,prior))
                self.assertFalse(E.automatic_walk_retry(state,case,dict(prior,automaticWalkDecision=E.WALK_DECISION)))
                self.assertFalse(E.automatic_walk_retry(state,dict(case,excludedPlayerGames=[dict(player='player/999999')]),prior))
            source.write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'retained source changed'):
                E.automatic_walk_retry(state,case,prior)

    def test_w4_context_change_keeps_unaffected_proofs_without_accepting_unknown_versions(self):
        prior=subprocess.check_output(['git','show','6db4a46:Baseball/scripts/pipeline/prepare-rml-context.py'])
        current=subprocess.check_output(['git','show','6c0f74c:Baseball/scripts/pipeline/prepare-rml-context.py'])
        before=ast.parse(prior);after=ast.parse(current)
        for tree in (before,after):
            tree.body=[n for n in tree.body if getattr(n,'name',None)!='runner_metric_evidence']
        self.assertEqual(ast.dump(before),ast.dump(after))
        bridge=E.E.read(E.E.COMPATIBILITY_PATH)['automaticBallWalkAward']
        self.assertEqual(hashlib.sha256(prior).hexdigest(),bridge['previousContextSha256'])
        self.assertEqual(hashlib.sha256(current).hexdigest(),bridge['currentContextSha256'])
        for family,entry in bridge['families'].items():
            adapter=E.E.module(E.HERE/(family+'-admission.py'),'w4_check_'+family.replace('-','_'))
            reuse=E.E.code_equivalence(family,entry['previousImplementationSha256'],entry['currentImplementationSha256'],
                _context=bridge['currentContextSha256'])
            self.assertEqual(reuse['kind'],'prior-stricter-walk-selection' if family=='runner-boundary' else 'unchanged-proof-dependencies')
            self.assertIsNone(E.E.code_equivalence(family,'unknown',adapter.fingerprint()))

    def test_scoped_existing_maps_preserve_history_dependencies_and_source_bytes(self):
        player='https://baseballontology.org/data/player/'+str(self.play['matchup']['batter']['id'])
        case=dict(gamePk='566279',excludedPlayerGames=[dict(player=player)])
        with patch.object(E,'approved_case',return_value=case):selected=E.select(self.raw,'566279',[player])
        self.assertIn('12',selected['plateAppearances']);self.assertTrue(selected['balks'])
        history=selected['history'];keys={(r['atBatIndex'],r['runnerIndex']) for r in selected['episodes']}
        self.assertTrue({(r['atBatIndex'],r['runnerIndex']) for r in history['episodeMembership']}<=keys)
        for play in selected['context']['liveData']['plays']['allPlays']:
            for row in play['runners']:
                self.assertIn((str(row['_baseballO']['atBatIndex']),str(row['_baseballO']['runnerIndex'])),keys)
        Graph().parse(data=E.shapes('566279',selected),format='turtle')
        with tempfile.TemporaryDirectory() as directory:
            context=Path(directory)/'game-context.json';mapping=Path(directory)/'addition.ttl'
            E.execution_inputs(self.raw,'566279',selected,context,mapping)
            self.assertEqual((Path(directory)/'game.json').read_bytes(),self.raw)
            graph=Graph().parse(mapping);rr=Namespace('http://www.w3.org/ns/r2rml#')
            expected={name for name in E.MAPS if not name.startswith('UncaughtThirdStrike')}
            self.assertEqual({str(s).rsplit('#',1)[-1] for s in graph.subjects(RDF.type,rr.TriplesMap)},expected)
            self.assertNotIn('{$.',mapping.read_text())
        self.assertEqual(self.raw,(ROOT/'data/raw/game-566279.json').read_bytes())
        with self.assertRaisesRegex(ValueError,'outside the approved'):E.approved_case('566279')


if __name__=='__main__':unittest.main()
