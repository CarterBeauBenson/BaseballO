import importlib.util
import json
import sqlite3
from contextlib import closing
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1]/'sources/mlb-game/pipeline/admission-evidence-queue.py'
spec = importlib.util.spec_from_file_location('admission_queue_test', SCRIPT)
Q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)


class DeferredEvidenceQueue(unittest.TestCase):
    def test_missing_boundary_and_count_proofs_dispatch_without_repeating_terminal_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);database=state/'serving/dashboard/builds/published.sqlite'
            database.parent.mkdir(parents=True)
            with closing(sqlite3.connect(database)) as db:
                db.executescript('''
                    CREATE TABLE game_dimension(graph_iri TEXT,game_pk TEXT,game_set TEXT,season INTEGER);
                    CREATE TABLE metric_suite_admission(graph_iri TEXT,proof_json TEXT);
                    CREATE TABLE dashboard_player_admission(graph_iri TEXT,proof_json TEXT);
                    CREATE TABLE dashboard_player_game(graph_iri TEXT,plate_appearances INTEGER);
                    CREATE TABLE metric_suite_boundary_admission(graph_iri TEXT,proof_json TEXT);
                    CREATE TABLE metric_suite_count_admission(graph_iri TEXT,proof_json TEXT);
                ''')
                cases=[('823244','regular_season',2026,'boundary','withheld','RUNNER_BOUNDARY_PROOF_MISSING_OR_STALE'),
                    ('823486','regular_season',2026,'count','withheld','PITCH_COUNT_PROOF_MISSING_OR_STALE'),
                    ('3','regular_season',2026,'boundary','admitted','RUNNER_BOUNDARY_PROOF_MISSING_OR_STALE'),
                    ('4','regular_season',2026,'boundary','withheld','INCOMPLETE_PERSONAL_HISTORIES'),
                    ('5','regular_season',2026,'count','withheld','PITCH_COUNT_MAPPING_COVERAGE'),
                    ('6','regular_season',2025,'boundary','withheld','RUNNER_BOUNDARY_PROOF_MISSING_OR_STALE'),
                    ('7','postseason',2026,'count','withheld','PITCH_COUNT_PROOF_MISSING_OR_STALE'),
                    ('8','all_star',2026,'boundary','withheld','RUNNER_BOUNDARY_PROOF_MISSING_OR_STALE'),
                    ('9','regular_season',2026,'count','withheld','OTHER_PROOF_MISSING_OR_STALE')]
                for game,scope,season,family,status,code in cases:
                    graph='g'+game
                    db.execute('INSERT INTO game_dimension VALUES (?,?,?,?)',(graph,game,scope,season))
                    db.execute('INSERT INTO metric_suite_admission VALUES (?,?)',(graph,'{"status":"admitted"}'))
                    db.execute(f'INSERT INTO metric_suite_{family}_admission VALUES (?,?)',
                        (graph,json.dumps(dict(status=status,issues=[dict(code=code)]))))
                db.commit()
            Q.E.atomic(state/'serving/dashboard-current.json',dict(databasePath=str(database)))
            self.assertEqual(Q.missing_player_games(state),{'823244','823486'})
            for game in ('823244','823486'):
                Q.E.atomic(state/f'pipeline/evidence/nifi/game-promotion/{game}/latest.json',
                    dict(gamePk=game,promotedAtUtc='2026-12-06T00:00:00Z'))
            inventory=SimpleNamespace(validated_promotion_record=lambda *a:dict(gamePk=a[2]),
                                      query_index_contract_admission=lambda:{})
            def module(path,name):
                if Path(path).name=='work_scope.py':return SimpleNamespace(excluded_games=lambda state:set())
                if Path(path).name=='game_promotion_inventory.py':return inventory
                return SimpleNamespace(fingerprint=lambda:'producer')
            with patch.object(Q.E,'module',side_effect=module),patch.object(Q.E,'fingerprint',return_value='producer'), \
                 patch.object(Q.E,'preserve_interrupted_refresh',return_value=[]), \
                 patch.object(Q.E,'refresh_game',return_value=dict(status='current',refreshed=[])) as refresh, \
                 patch.object(Q.E,'tick',return_value={'status':'sweep'}) as sweep:
                self.assertEqual(Q.tick(state,None,None)['resumedGames'],['823244','823486'])
                self.assertEqual(Q.tick(state,None,None)['status'],'sweep')
                self.assertEqual(refresh.call_count,2);sweep.assert_called_once()
            # Older publications can lack one or both dependency tables.
            with closing(sqlite3.connect(database)) as db:
                db.execute('DROP TABLE metric_suite_count_admission');db.commit()
            self.assertEqual(Q.missing_player_games(state),{'823244'})
            with closing(sqlite3.connect(database)) as db:
                db.execute('DROP TABLE metric_suite_boundary_admission');db.commit()
            self.assertEqual(Q.missing_player_games(state),set())

    def test_empty_game_exclusions_select_existing_proofs_without_rate_or_old_season_work(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);database=state/'serving/dashboard/builds/published.sqlite'
            database.parent.mkdir(parents=True)
            with closing(sqlite3.connect(database)) as db:
                db.executescript('''
                    CREATE TABLE game_dimension(graph_iri TEXT,game_pk TEXT,game_set TEXT,season INTEGER);
                    CREATE TABLE metric_suite_admission(graph_iri TEXT,proof_json TEXT);
                    CREATE TABLE dashboard_player_admission(graph_iri TEXT,proof_json TEXT);
                    CREATE TABLE dashboard_player_game(graph_iri TEXT,plate_appearances INTEGER);
                    CREATE TABLE dashboard_player_metric(graph_iri TEXT,metric_id TEXT,complete INTEGER);
                    INSERT INTO game_dimension VALUES ('g1','823082','regular_season',2026),
                        ('g2','824295','regular_season',2026),('g3','3','regular_season',2026),
                        ('g4','4','regular_season',2025),('g5','5','spring_training',2026),
                        ('g6','823511','regular_season',2026);
                    INSERT INTO metric_suite_admission VALUES ('g6','{"status":"withheld"}');
                    INSERT INTO dashboard_player_metric VALUES ('g1','empty-game-rate',0),
                        ('g1','empty-game-rate',0),('g2','empty-game-rate',0),
                        ('g3','empty-game-rate',1),('g3','tfs',0),
                        ('g4','empty-game-rate',0),('g5','empty-game-rate',0);
                ''')
                for graph in ('g1','g2','g3','g4','g5'):
                    db.execute('INSERT INTO metric_suite_admission VALUES (?,?)',(graph,'{"status":"admitted"}'))
                    db.execute('INSERT INTO dashboard_player_admission VALUES (?,?)',(graph,'{}'))
                db.commit()
            Q.E.atomic(state/'serving/dashboard-current.json',dict(databasePath=str(database)))
            priority=set()
            self.assertEqual(Q.missing_player_games(state,empty_game_priority=priority),{'823082','824295','823511'})
            self.assertEqual(priority,{'823082','824295'})
            build='20261206T120000Z-dashboard-offense-1234abcd'
            game='822874'
            waiting=dict(artifactType='baseballo-dashboard-build-progress',family='offense',
                buildId=build,status='waiting-for-source',sourceSnapshotPolicy='captured-promotions-with-game-read-locks',
                pendingParticipationGames=['https://w3id.org/baseball/graph/game/'+game])
            Q.E.atomic(state/'serving/dashboard/progress-offense.json',waiting)
            Q.E.atomic(state/'serving/evidence'/(build+'.json'),waiting)
            control=state/'pipeline/control/mlb-game/admission-evidence'
            for game,when in [('823511','2026-12-01'),('824295','2026-12-04'),('823082','2026-12-05'),
                              ('822874','2026-12-06')]:
                Q.E.atomic(state/f'pipeline/evidence/nifi/game-promotion/{game}/latest.json',
                    dict(gamePk=game,promotedAtUtc='2026-12-05T00:00:00Z'))
                Q.E.atomic(control/(game+'.json'),dict(status='waiting-for-memory',checkedAtUtc=when))
            inventory=SimpleNamespace(validated_promotion_record=lambda *a:dict(gamePk=a[2]),
                query_index_contract_admission=lambda:{})
            def module(path,name):
                if Path(path).name=='work_scope.py':return SimpleNamespace(excluded_games=lambda state:set())
                if Path(path).name=='game_promotion_inventory.py':return inventory
                return SimpleNamespace(fingerprint=lambda:'producer')
            with patch.object(Q.E,'module',side_effect=module),patch.object(Q.E,'fingerprint',return_value='producer'),\
                    patch.object(Q.E,'preserve_interrupted_refresh',return_value=[]),\
                    patch.object(Q.E,'refresh_game',return_value=dict(status='current',refreshed=[])) as refresh,\
                    patch.object(Q.E,'tick',return_value={'status':'sweep'}) as sweep:
                self.assertEqual(Q.tick(state,None,None)['resumedGames'],['822874','824295','823082','823511'])
                self.assertEqual(Q.tick(state,None,None)['status'],'sweep')
                self.assertEqual(refresh.call_count,4);sweep.assert_called_once()

    def test_waiting_candidate_participation_is_visible_before_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            def write(family,game,**changes):
                candidate=dict(artifactType='baseballo-dashboard-build-progress',family=family,
                    buildId='20261205T120000Z-dashboard-'+family+'-1234abcd',status='waiting-for-source',
                    sourceSnapshotPolicy='captured-promotions-with-game-read-locks',
                    pendingParticipationGames=['https://w3id.org/baseball/graph/game/'+game,
                        'https://other.example/game/123','https://w3id.org/baseball/graph/game/../123'],**changes)
                progress=state/'serving/dashboard'/('progress-'+family+'.json')
                Q.E.atomic(progress,candidate)
                terminal=state/'serving/evidence'/(candidate['buildId']+'.json')
                Q.E.atomic(terminal,candidate)
                return progress,terminal,candidate
            write('offense','824865')
            defense,terminal,candidate=write('defense','822703')
            other,_,running=write('other','824873')
            Q.E.atomic(other,dict(running,status='running'))
            write('combined','824998',participationScope=dict(season=2026,gameSet='regular_season'))
            self.assertEqual(Q.missing_player_games(state),{'824865','822703','824998'})
            # A changed live pointer cannot reuse a different immutable build
            # record; an unrelated explicit range is not a priority request.
            Q.E.atomic(terminal,dict(candidate,pendingParticipationGames=[]))
            write('combined','824998',participationScope=dict(season=2026,gameSet='all_star'))
            self.assertEqual(Q.missing_player_games(state),{'824865'})
            write('offense','824865')
            offense=state/'serving/dashboard/progress-offense.json'
            Q.E.atomic(offense,dict(Q.E.read(offense),status='published'))
            self.assertEqual(Q.missing_player_games(state),set())

    def test_direct_handoff_finishes_its_stages_without_servicing_older_backlog(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory);control=state/'pipeline/control/mlb-game/admission-evidence'
            for game in ['998','999']:
                Q.E.atomic(state/f'pipeline/evidence/nifi/game-promotion/{game}/latest.json',
                           dict(gamePk=game,promotedAtUtc='2026-10-06T00:00:00Z'))
            Q.E.atomic(control/'998.json',dict(status='partial-refreshed',checkedAtUtc='2026-10-01T00:00:00Z'))
            inventory=SimpleNamespace(validated_promotion_record=lambda *a:dict(gamePk=a[2]),
                                      query_index_contract_admission=lambda:{})
            def module(path,name):
                if Path(path).name=='work_scope.py':return SimpleNamespace(excluded_games=lambda state:set())
                if Path(path).name=='game_promotion_inventory.py':return inventory
                return SimpleNamespace(fingerprint=lambda:'producer')
            stages=[dict(status='refreshed',refreshed=['batting']),
                    dict(status='partial-refreshed',refreshed=['player-participation']),
                    dict(status='current',refreshed=[])]
            with patch.object(Q.E,'module',side_effect=module), \
                 patch.object(Q.E,'fingerprint',return_value='producer'), \
                 patch.object(Q.E,'preserve_interrupted_refresh',return_value=[]), \
                 patch.object(Q,'missing_player_games',side_effect=AssertionError('Direct handoff must not read SQL backlog')), \
                 patch.object(Q.E,'refresh_game',side_effect=stages) as refresh:
                result=Q.tick(state,None,None,games=['999'])
            self.assertEqual(result['resumedGames'],['999'])
            self.assertEqual(result['outcomes'],{'current':1})
            self.assertEqual([c.args[1]['gamePk'] for c in refresh.call_args_list],['999']*3)
            record=Q.E.read(control/'999.json')
            self.assertEqual(record['refreshed'],['batting','player-participation'])
            self.assertEqual(record['refreshStages'],3)
            self.assertEqual(Q.E.read(control/'998.json')['checkedAtUtc'],'2026-10-01T00:00:00Z')

    def test_staged_handoff_stops_on_memory_deferral_and_preserves_completed_work(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory)
            Q.E.atomic(state/'pipeline/evidence/nifi/game-promotion/999/latest.json',
                       dict(gamePk='999',promotedAtUtc='2026-10-06T00:00:00Z'))
            inventory=SimpleNamespace(validated_promotion_record=lambda *a:dict(gamePk=a[2]),
                                      query_index_contract_admission=lambda:{})
            def module(path,name):
                if Path(path).name=='work_scope.py':return SimpleNamespace(excluded_games=lambda state:set())
                if Path(path).name=='game_promotion_inventory.py':return inventory
                return SimpleNamespace(fingerprint=lambda:'producer')
            with patch.object(Q.E,'module',side_effect=module), \
                 patch.object(Q.E,'fingerprint',return_value='producer'), \
                 patch.object(Q.E,'preserve_interrupted_refresh',return_value=[]), \
                 patch.object(Q.E,'refresh_game',side_effect=[dict(status='refreshed',refreshed=['batting']),
                    dict(status='waiting-for-memory',refreshed=[])]) as refresh:
                result=Q.tick(state,None,None,games=['999'])
            self.assertEqual(result['outcomes'],{'waiting-for-memory':1})
            record=Q.E.read(state/'pipeline/control/mlb-game/admission-evidence/999.json')
            self.assertEqual(record['status'],'waiting-for-memory')
            self.assertEqual(record['refreshed'],['batting'])
            self.assertEqual(record['failureAttempts'],0)
            self.assertEqual(refresh.call_count,2)

    def test_repaired_game_is_checked_before_sql_publication_and_not_repeated(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory)
            marker=state/'pipeline/evidence/nifi/game-promotion/999/latest.json'
            Q.E.atomic(marker,dict(gamePk='999',promotedAtUtc='2026-10-05T00:00:00Z'))
            inventory=SimpleNamespace(validated_promotion_record=lambda *a:dict(gamePk=a[2]),
                                      query_index_contract_admission=lambda:{})
            def module(path,name):
                if Path(path).name=='work_scope.py':return SimpleNamespace(excluded_games=lambda state:set())
                if Path(path).name=='game_promotion_inventory.py':return inventory
                return SimpleNamespace(fingerprint=lambda:'producer')
            with patch.object(Q.E,'module',side_effect=module), \
                 patch.object(Q.E,'fingerprint',return_value='producer'), \
                 patch.object(Q.E,'preserve_interrupted_refresh',return_value=[]), \
                 patch.object(Q.E,'refresh_game',return_value=dict(status='current',refreshed=[])) as refresh, \
                 patch.object(Q.E,'tick',side_effect=AssertionError('No unbounded maintenance handoff')):
                self.assertEqual(Q.tick(state,None,None,games=['999'])['resumedGames'],['999'])
                self.assertEqual(Q.tick(state,None,None,games=['999'])['status'],'current')
                self.assertEqual(refresh.call_count,1)
                Q.E.atomic(marker,dict(gamePk='999',promotedAtUtc='2026-10-05T01:00:00Z'))
                self.assertEqual(Q.tick(state,None,None,games=['999'])['resumedGames'],['999'])
                self.assertEqual(refresh.call_count,2)

    def test_missing_player_proofs_precede_maintenance_without_repeating_terminal_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            database = state/'serving/dashboard/builds/published.sqlite'
            database.parent.mkdir(parents=True)
            with closing(sqlite3.connect(database)) as db:
                db.executescript('''
                    CREATE TABLE game_dimension(graph_iri TEXT, game_pk TEXT, game_set TEXT);
                    CREATE TABLE metric_suite_admission(graph_iri TEXT, proof_json TEXT);
                    CREATE TABLE dashboard_player_admission(graph_iri TEXT,proof_json TEXT);
                    CREATE TABLE dashboard_player_game(graph_iri TEXT,plate_appearances INTEGER);
                    INSERT INTO game_dimension VALUES ('g1','999','regular_season'),
                        ('g2','998','regular_season'), ('g3','997','regular_season');
                    INSERT INTO metric_suite_admission VALUES ('g1','{"status":"withheld"}'),
                        ('g2','{"status":"withheld"}'), ('g3','{"status":"admitted"}');
                    INSERT INTO dashboard_player_admission VALUES ('g2','{}');
                ''')
            Q.E.atomic(state/'serving/dashboard-current.json', {'databasePath':str(database)})
            self.assertEqual(Q.missing_player_games(state), {'999'})
            with closing(sqlite3.connect(database)) as db:
                db.execute('UPDATE dashboard_player_admission SET proof_json=?',
                    (json.dumps(dict(implementationSha256='old',players=[dict(status='withheld')])),))
                db.execute('INSERT INTO dashboard_player_game VALUES (?,NULL)',('g2',));db.commit()
            self.assertEqual(Q.missing_player_games(state), {'999','998'})
            control = state/'pipeline/control/mlb-game/admission-evidence'
            for game, status in [('999', 'retained-rdf-unavailable'), ('998', 'partial-refreshed')]:
                Q.E.atomic(state/f'pipeline/evidence/nifi/game-promotion/{game}/latest.json',
                           dict(gamePk=game, promotedAtUtc='2026-10-05T00:00:00Z'))
                Q.E.atomic(control/(game+'.json'), dict(status=status,
                    checkedAtUtc='2026-09-29T00:00:00Z' if game=='999' else '2026-09-30T00:00:00Z'))
            inventory = SimpleNamespace(validated_promotion_record=lambda *a:dict(gamePk=a[2]),
                                        query_index_contract_admission=lambda: {})
            def module(path, name):
                if Path(path).name == 'work_scope.py':
                    return SimpleNamespace(excluded_games=lambda state: set())
                if Path(path).name == 'game_promotion_inventory.py':
                    return inventory
                return SimpleNamespace(fingerprint=lambda:'producer')
            with patch.object(Q.E, 'module', side_effect=module), \
                 patch.object(Q.E, 'fingerprint', return_value='unchanged-producer'), \
                 patch.object(Q.E, 'preserve_interrupted_refresh', return_value=[]), \
                 patch.object(Q.E, 'refresh_game', return_value=dict(status='current', refreshed=[])) as refresh, \
                 patch.object(Q.E, 'tick', return_value={'status':'sweep'}) as sweep:
                self.assertEqual(Q.tick(state, None, None)['resumedGames'], ['999', '998'])
                self.assertEqual([call.args[1]['gamePk'] for call in refresh.call_args_list], ['999', '998'])
                # The published snapshot has not changed; current evidence must still be skipped.
                self.assertEqual(Q.tick(state, None, None)['status'], 'sweep')
                self.assertEqual(refresh.call_count, 2)
                sweep.assert_called_once()

    def test_resume_deferred_game_before_sweep_and_keep_failure_retries_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            control = state/'pipeline/control/mlb-game/admission-evidence'
            marker = state/'pipeline/evidence/nifi/game-promotion/999/latest.json'
            Q.E.atomic(marker, dict(gamePk='999', promotedAtUtc='2026-10-01T00:00:00Z'))
            Q.E.atomic(control/'999.json', dict(status='waiting-for-memory', checkedAtUtc='2026-10-01T00:00:00Z'))
            # This retired deferred job must not be resumed.
            Q.E.atomic(control/'998.json', dict(status='waiting-for-memory', checkedAtUtc='2026-09-01T00:00:00Z'))
            inventory = SimpleNamespace(validated_promotion_record=lambda *a:dict(gamePk=a[2]),
                                        query_index_contract_admission=lambda: {})
            def module(path, name):
                if Path(path).name == 'work_scope.py':
                    return SimpleNamespace(excluded_games=lambda state: {'998'})
                if Path(path).name == 'game_promotion_inventory.py':
                    return inventory
                return SimpleNamespace(fingerprint=lambda:'producer')
            with patch.object(Q.E, 'module', side_effect=module), \
                 patch.object(Q.E, 'fingerprint', return_value='unchanged-producer'), \
                 patch.object(Q.E, 'preserve_interrupted_refresh', return_value=[]), \
                 patch.object(Q.E, 'refresh_game', side_effect=ValueError('recorded failure')) as refresh, \
                 patch.object(Q.E, 'tick', return_value={'status':'sweep'}) as sweep:
                self.assertEqual(Q.tick(state, None, None)['resumedGame'], '999')
                self.assertEqual(Q.tick(state, None, None)['resumedGame'], '999')
                self.assertEqual(Q.tick(state, None, None)['status'], 'sweep')
                self.assertEqual(refresh.call_count, 2)
                sweep.assert_called_once()
                record = json.loads((control/'999.json').read_text())
                self.assertEqual(record['failureAttempts'], 2)
                self.assertFalse(record['rdfChanged'])
                # New promotion inputs get their own bounded retry.
                Q.E.atomic(marker, dict(gamePk='999', promotedAtUtc='2026-10-02T00:00:00Z'))
                refresh.side_effect = None
                refresh.return_value = dict(status='current', refreshed=[])
                self.assertEqual(Q.tick(state, None, None)['outcomes'], {'current':1})
                self.assertEqual(json.loads((control/'999.json').read_text())['failureAttempts'], 0)
                self.assertEqual(Q.tick(state, None, None)['status'], 'sweep')


if __name__ == '__main__':
    unittest.main()
