"""Incremental SQL publication, interruption recovery and independent reads."""
from contextlib import ExitStack, closing
import copy
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('dashboard_builder', ROOT/'scripts/pipeline/materialize-dashboard.py')
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)


class DashboardMaterializer(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name)
        self.args = SimpleNamespace(state_root=self.state, endpoint='unused', timeout=1,
            max_games=None, no_promote=False, force=True, workers=2, quiet_seconds=0)
        self.graphs = ['https://w3id.org/baseball/graph/game/'+str(n) for n in (101,102)]
        self.snapshot = dict(fingerprint='corpus-one', inventory=dict(games={}), live=dict(dimensions=[]))
        for graph in self.graphs:
            pk = graph.rsplit('/',1)[1]
            marker=self.state/'pipeline/evidence/nifi/game-promotion'/pk/'promotion.json'
            D.RELEASE.atomic(marker,dict(gamePk=pk,promotedAtUtc='2026-08-01T12:00:00Z'))
            self.snapshot['inventory']['games'][pk] = dict(gamePk=pk,authoritativeGraph=graph,authoritativeRdfSha256='a'*64,
                promotionManifest=str(marker),promotionManifestSha256=D.SOURCE.sha256_file(marker))
            values = dict(graph=graph,game='https://baseballontology.org/data/game/'+pk,
                          start='2026-08-01T12:00:00Z',rdfGameSet='regular_season')
            self.snapshot['live']['dimensions'].append({key:dict(value=value) for key,value in values.items()})
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        for name,value in [('corpus_snapshot',None),('official_metadata',{})]:
            mock = self.stack.enter_context(patch.object(D.SOURCE,name,return_value=value))
            if name == 'corpus_snapshot': self.source = mock; mock.side_effect = lambda *a: copy.deepcopy(self.snapshot)
        for adapter in D.ADMISSIONS.values():
            self.stack.enter_context(patch.object(adapter,'promoted_admission',return_value={'status':'withheld'}))
        self.stack.enter_context(patch.object(D.ADMISSION_EVIDENCE,'load',return_value={'status':'withheld'}))
        self.stack.enter_context(patch.object(D.ADMISSION_EVIDENCE.PLAYER_PARTICIPATION,'load',return_value=None))
        self.stack.enter_context(patch.object(D.ADMISSION_EVIDENCE.PA_RESOLUTION,'load',return_value=None))
        self.stack.enter_context(patch.object(D.SOURCE._batting_admission,'schedule_coverage',return_value={}))
        self.stack.enter_context(patch.object(D.SOURCE._schedule_qualification,'merge_snapshots',return_value={}))
        self.fetched = []
        self.bindings = {}
        fetched = self.fetched
        bindings = self.bindings
        class Cache:
            stats = {}
            def __init__(self,*a): pass
            def query(self,**kw):
                if kw['slot'].startswith('metric-display'):
                    graph = kw['promotion']['authoritativeGraph']
                    return {'results':{'bindings':[dict(graph=dict(type='uri',value=graph),
                        entity=dict(type='uri',value='https://baseballontology.org/data/player/1'),
                        label=dict(type='literal',value='Prepared player'))]}}
                fetched.append(kw['promotion']['gamePk'])
                return {'results':{'bindings':bindings.get(kw['promotion']['gamePk'],[])}}
        self.stack.enter_context(patch.object(D.SOURCE._query_cache,'ServingQueryCache',Cache))

    def pointer(self): return D.RELEASE.read(self.state/'serving/dashboard-current.json')
    def working(self): return next((self.state/'serving/dashboard').glob('working-*.sqlite'))

    def test_continuing_admission_refreshes_trigger_updates_without_starving_publication(self):
        promotion=self.state/'pipeline/evidence/nifi/game-promotion/101/promotion.json'
        promotion.parent.mkdir(parents=True,exist_ok=True);promotion.write_text('{}')
        for marker in promotion.parent.parent.glob('*/*.json'):
            os.utime(marker,ns=(1600000000000000000,1600000000000000000))
        os.utime(promotion,ns=(1700000000000000000,1700000000000000000))
        receipt=self.state/'pipeline/evidence/mlb-game/101/admission-refresh/version/batting.receipt.json'
        receipt.parent.mkdir(parents=True);receipt.write_text('{}')
        first,latest=D.notification_key(self.state)
        self.assertEqual(latest,promotion.stat().st_mtime_ns)
        receipt.write_text('{"refreshed":true}')
        second,latest=D.notification_key(self.state)
        self.assertNotEqual(first,second)
        self.assertEqual(latest,promotion.stat().st_mtime_ns)

    def test_reuses_sql_and_replaces_only_changed_game_with_real_metric_roundtrip(self):
        first = D.build(self.args)
        self.assertEqual(first['status'],'published'); self.assertEqual(first['changedGames'],2)
        self.assertCountEqual(self.fetched,['101','102'])
        old = self.pointer(); old_bytes = Path(old['databasePath']).read_bytes()
        self.fetched.clear()
        unchanged = D.build(self.args)
        self.assertEqual(unchanged['reusedGames'],2); self.assertEqual(self.fetched,[])
        self.snapshot['inventory']['games']['102']['authoritativeRdfSha256'] = 'b'*64
        self.snapshot['fingerprint'] = 'corpus-two'
        changed = D.build(self.args)
        self.assertEqual((changed['changedGames'],changed['reusedGames']),(1,1))
        self.assertEqual(self.fetched,['102'])
        self.assertEqual(Path(old['databasePath']).read_bytes(),old_bytes)
        self.assertEqual(changed['affectedSeasons'],[2026])
        # Report configuration failures do not participate in dashboard reads.
        reader = D.SOURCE._reader; original = reader.load_object
        with patch.object(reader,'load_object',side_effect=lambda p: original(p) if p==reader.CONTRACT else (_ for _ in ()).throw(AssertionError('report dependency'))):
            result = reader.query(self.args,dict(route='metric-suite',view='dashboard',gameSet='regular_season',dateScope={'preset':'one_day'}))
        self.assertEqual(len(result['metrics']),22)  # Includes strict defense and the retained legacy metric.
        self.assertEqual(result['serving']['publication'],'dashboard')
        self.assertEqual(result['display']['source'],'prepared-sql-player-labels')
        self.assertEqual(result['display']['labels'], [])  # No returned players in this withheld fixture.

    def test_remainder_reporting_failure_does_not_block_a_valid_publication(self):
        original=D.module
        def load(path,name):
            if name=='empty_game_remainder':raise OSError('diagnostic output unavailable')
            return original(path,name)
        with patch.object(D,'module',side_effect=load):result=D.build(self.args)
        self.assertEqual(result['status'],'published')
        self.assertEqual(self.pointer()['buildId'],result['buildId'])
        self.assertTrue(any('Empty Games remainder report' in w for w in result['postPublicationWarnings']))

    def test_failed_game_rolls_back_and_resume_reuses_committed_games(self):
        materialize = D.METRICS.materialize_game
        def fail_second(connection, graph, *a, **kw):
            if graph == self.graphs[1]: raise RuntimeError('simulated interruption')
            return materialize(connection,graph,*a,**kw)
        with patch.object(D.METRICS,'materialize_game',side_effect=fail_second):
            with self.assertRaisesRegex(RuntimeError,'interruption'): D.build(self.args)
        self.assertFalse((self.state/'serving/dashboard-current.json').exists())
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('SELECT graph_iri FROM dashboard_checkpoint').fetchall(),[(self.graphs[0],)])
            self.assertEqual(db.execute('SELECT graph_iri FROM game_dimension').fetchall(),[(self.graphs[0],)])
        self.fetched.clear(); result = D.build(self.args)
        self.assertEqual((result['changedGames'],result['reusedGames']),(1,1))
        self.assertEqual(self.fetched,['102'])
        old = self.pointer()
        self.snapshot['inventory']['games']['102']['authoritativeRdfSha256'] = 'c'*64
        with patch.object(D.METRICS,'materialize_game',side_effect=fail_second):
            with self.assertRaises(RuntimeError): D.build(self.args)
        self.assertEqual(self.pointer(),old)
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM dashboard_checkpoint').fetchone()[0],2)

    def test_compatibility_metadata_reuses_old_checkpoints_but_actual_admission_changes_recalculate(self):
        old=dict(status='withheld',implementationReuse={'recordSha256':'old-record'})
        new=dict(status='withheld',implementationReuse={'recordSha256':'extended-record'})
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value=old):D.build(self.args)
        with closing(sqlite3.connect(self.working())) as db,db:
            for dimension in self.snapshot['live']['dimensions']:
                graph=D.SOURCE.lexical(dimension,'graph');promotion=self.snapshot['inventory']['games'][graph.rsplit('/',1)[-1]]
                legacy=D.input_identity(promotion,D.dimension_values(dimension,promotion,{}),
                    {name:old for name in D.ADMISSIONS},D.METRICS.calculation_fingerprint(),legacy=True)
                db.execute('UPDATE dashboard_checkpoint SET input_sha256=? WHERE graph_iri=?',(legacy,graph))
        self.fetched.clear()
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value=new),patch.object(D.METRICS,'materialize_game',
                side_effect=AssertionError('Metadata is not a new calculation')):
            result=D.build(self.args)
        self.assertEqual((result['changedGames'],result['reusedGames']),(0,2))
        self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as db:
            for table in D.ADMISSION_TABLES.values():
                self.assertEqual([json.loads(r[0]) for r in db.execute(f'SELECT proof_json FROM {table}')],[new,new])
        def change_one(adapter,state,promotion,family):
            return {**new,'status':'admitted'} if promotion['gamePk']=='101' else new
        with patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=change_one):result=D.build(self.args)
        self.assertEqual((result['changedGames'],result['reusedGames']),(1,1))
        self.assertEqual(result['admissionUpdatedGames'],1)
        self.assertEqual(self.fetched,[])

    def test_admission_only_update_matches_full_calculation_without_rewriting_evidence(self):
        from test_contribution_sql import sample,PROOF
        graph,bindings=sample(101,'safe');self.bindings['101']=bindings
        D.build(self.args)
        self.fetched.clear()
        with patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=lambda adapter,state,promotion,family:
                PROOF if promotion['gamePk']=='101' else {'status':'withheld'}),patch.object(
                D.METRICS,'live_result',side_effect=AssertionError('Unchanged game kernel')):
            result=D.build(self.args)
        self.assertEqual(result['admissionUpdatedGames'],1)
        self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as actual,closing(sqlite3.connect(':memory:')) as full:
            full.executescript(D.SCHEMA.read_text());D.METRICS.initialize_sql(full)
            dimension=actual.execute('SELECT * FROM game_dimension WHERE graph_iri=?',(graph,)).fetchone()
            full.execute('INSERT INTO game_dimension VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',dimension)
            D.METRICS.materialize_game(full,graph,bindings,**{name:PROOF for name in D.ADMISSIONS})
            self.assertTrue(D.METRICS.read_results(actual,graph,'tfs')[0]['contributionInputs']['complete'])
            for table in D.graph_tables(full):
                self.assertEqual(sorted(actual.execute(f'SELECT * FROM {table} WHERE graph_iri=?',(graph,)).fetchall()),
                    sorted(full.execute(f'SELECT * FROM {table} WHERE graph_iri=?',(graph,)).fetchall()),table)
            # A metadata-only refresh of the proof still reuses every score.
            previous={name:PROOF for name in D.ADMISSIONS}
            statements=[];actual.set_trace_callback(statements.append)
            D.refresh_admission_inputs(actual,graph,previous,{name:dict(PROOF,receipt='new') for name in D.ADMISSIONS})
            self.assertFalse(any('metric_suite_evidence' in s and s.startswith(('INSERT','DELETE','UPDATE')) for s in statements))
            actual.execute('DELETE FROM metric_suite_evidence WHERE rowid IN (SELECT rowid FROM metric_suite_evidence LIMIT 1)')
            with self.assertRaisesRegex(ValueError,'incomplete'):
                D.refresh_admission_inputs(actual,graph,previous,{name:dict(PROOF,status='withheld') for name in D.ADMISSIONS})

    def test_player_proof_refresh_preserves_existing_rdf_rows_and_game_calculations(self):
        D.build(self.args);self.fetched.clear()
        proof=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,players=[],proofSha256='individual')
        with patch.object(D.ADMISSION_EVIDENCE.PLAYER_PARTICIPATION,'load',side_effect=lambda evidence,state,promotion:
                proof if promotion['gamePk']=='101' else None), \
             patch.object(D.METRICS,'materialize_game',side_effect=AssertionError('must reuse game calculations')):
            result=D.build(self.args)
        self.assertEqual(self.fetched,[])
        self.assertEqual((result['changedGames'],result['reusedGames']),(0,2))
        self.assertEqual(result['playerRanges']['preparedGames'],1)
        self.assertEqual(result['affectedSeasons'],[2026])
        scoped=dict(plateAppearances=[],proofSha256='scoped-resolutions')
        with patch.object(D.ADMISSION_EVIDENCE.PLAYER_PARTICIPATION,'load',side_effect=lambda evidence,state,promotion:
                proof if promotion['gamePk']=='101' else None), \
             patch.object(D.ADMISSION_EVIDENCE.PA_RESOLUTION,'load',side_effect=lambda evidence,state,promotion:
                scoped if promotion['gamePk']=='101' else None), \
             patch.object(D.METRICS,'materialize_game',side_effect=AssertionError('must reuse game calculations')):
            updated=D.build(self.args)
        self.assertEqual((updated['changedGames'],updated['reusedGames']),(0,2))
        self.assertEqual(updated['playerRanges']['preparedGames'],1)
        self.assertEqual(updated['affectedSeasons'],[2026])
        self.assertEqual(self.fetched,[])

    def test_roster_checks_completed_during_build_are_included_before_publication(self):
        from collections import Counter
        from test_contribution_sql import sample,PROOF
        for pk in ('101','102'):self.bindings[pk]=sample(int(pk),'safe')[1]
        reads=Counter()
        def load(adapter,state,promotion,family):
            key=(promotion['gamePk'],family);reads[key]+=1
            return PROOF if reads[key]>1 else {'status':'withheld'}
        with patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=load):result=D.build(self.args)
        self.assertEqual(result['status'],'published')
        self.assertEqual(result['lateRosterAdmissionGames'],self.graphs)
        self.assertCountEqual(self.fetched,['101','102'])
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(D.default_roster_gaps(db),[])
            for graph in self.graphs:
                self.assertTrue(D.METRICS.read_results(db,graph,'tfs')[0]['contributionInputs']['complete'])

    def test_pending_rosters_preserve_usable_publication_and_ready_checks_resume(self):
        from test_contribution_sql import sample,PROOF
        for pk in ('101','102'):self.bindings[pk]=sample(int(pk),'safe')[1]
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value=PROOF):D.build(self.args)
        previous=self.pointer();self.fetched.clear()
        pending=D.build(self.args)
        self.assertEqual(pending['status'],'waiting-for-source')
        self.assertEqual(pending['pendingRosterGames'],self.graphs)
        terminal=self.state/'serving/evidence'/(pending['buildId']+'.json')
        retained_terminal=terminal.read_bytes()
        self.assertEqual(json.loads(retained_terminal),pending)
        self.assertEqual(self.pointer(),previous)
        self.assertEqual(self.fetched,[])
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value=PROOF):ready=D.build(self.args)
        self.assertEqual(ready['status'],'published')
        self.assertEqual(terminal.read_bytes(),retained_terminal)
        replay=D.module(D.ROOT/'sources/mlb-game/nifi/prepare-quarantine-replay.py','dashboard_terminal_replay')
        self.assertTrue(replay.serving_build_ready(self.state,pending['buildId']))
        self.assertNotEqual(self.pointer()['buildId'],previous['buildId'])
        self.assertEqual(self.fetched,[])

    def test_prepared_snapshot_retains_dashboard_and_detail_results_without_build_inputs(self):
        from test_contribution_sql import sample,PROOF
        graph,bindings=sample(101,'safe');self.bindings['101']=bindings
        self.snapshot['live']['dimensions']=self.snapshot['live']['dimensions'][:1]
        self.snapshot['inventory']['games'].pop('102')
        self.stack.enter_context(patch.object(D.SOURCE._schedule_qualification,'merge_snapshots',return_value={
            '2026-08-01':dict(completeResponse=True,games=[dict(gamePk='101',gameType='R',final=True,unplayed=False)])}))
        with patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=lambda adapter,state,promotion,family:
                PROOF if promotion['gamePk']=='101' else {'status':'withheld'}):result=D.build(self.args)
        reader=D.SOURCE._reader;scope=dict(gameSet='regular_season',startDate='2026-08-01',endDate='2026-08-01')
        with closing(sqlite3.connect(self.working())) as working,closing(sqlite3.connect(self.pointer()['databasePath'])) as published:
            for table in D.READER_EXCLUDED_TABLES:
                self.assertIsNotNone(working.execute('SELECT name FROM sqlite_schema WHERE name=?',(table,)).fetchone())
                self.assertIsNone(published.execute('SELECT name FROM sqlite_schema WHERE name=?',(table,)).fetchone())
            self.assertGreater(working.execute('SELECT COUNT(*) FROM metric_suite_evidence').fetchone()[0],0)
            self.assertIsNotNone(published.execute("SELECT name FROM sqlite_schema WHERE name='dashboard_reference_players'").fetchone())
            for request in [{'view':'dashboard'},*({'metricId':m['id']} for m in D.METRICS.catalog()['metrics'])]:
                before=reader._range_query.query(D.METRICS,D.PLAYER_RANGES,working,request,scope)
                after=reader._range_query.query(D.METRICS,D.PLAYER_RANGES,published,request,scope)
                self.assertEqual(before,after)
                if request.get('metricId')=='tfs':
                    self.assertEqual(len(after['metric']['playerResults']),1)
                    self.assertEqual(after['metric']['playerResults'][0]['value'],D.METRICS.exact(D.METRICS.Fraction(1,4)))
            self.assertEqual(reader._display.read(working,scope,before),reader._display.read(published,scope,after))
        self.assertLess(result['publication']['publishedBytes'],result['publication']['workingBytes'])

    def test_snapshot_integrity_is_scoped_to_published_tables(self):
        D.build(self.args)
        # Deliberately damage an excluded intermediate table in this fixture.
        # An unqualified quick_check would scan it through prepared_source.
        with closing(sqlite3.connect(self.working())) as working, working:
            working.execute('PRAGMA ignore_check_constraints=ON')
            working.execute('INSERT INTO metric_suite_evidence VALUES (?,?,?)',
                            (self.graphs[0], 'fixture', 'not json'))
        snapshot = self.state/'prepared-only.sqlite'
        D.publish_snapshot(self.working(), snapshot)
        with closing(sqlite3.connect(snapshot)) as published:
            self.assertEqual(published.execute('PRAGMA main.quick_check').fetchall(), [('ok',)])
            self.assertIsNone(published.execute(
                "SELECT name FROM sqlite_schema WHERE name='metric_suite_evidence'").fetchone())
            # Copied reader tables still enforce their own constraints.
            with self.assertRaises(sqlite3.IntegrityError):
                published.execute("UPDATE dashboard_checkpoint SET proof_json='not json'")

    def test_optional_player_calculator_upgrade_preserves_every_game_and_unchanged_player_partition(self):
        from test_contribution_sql import sample,PROOF
        graph,bindings=sample(101,'safe');self.bindings['101']=bindings
        self.stack.enter_context(patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=lambda adapter,state,promotion,family:
            PROOF if family=='runner-resolution' else {'status':'withheld'}))
        old,new=D.PLAYER_CALCULATIONS
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.METRICS,'materialize_game',side_effect=AssertionError('no game calculation')):
            unchanged=D.build(self.args)
        self.assertEqual(unchanged['changedGames'],0)
        self.assertEqual(unchanged['playerRanges']['preparedGames'],0)
        proof=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            players=[dict(player='https://baseballontology.org/data/player/1',status='admitted')],proofSha256='individual',
            paBoundaries=dict(plateAppearances=[dict(plateAppearance='https://baseballontology.org/data/game/101/plate-appearance/0',status='admitted')]))
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.ADMISSION_EVIDENCE.PLAYER_PARTICIPATION,'load',side_effect=lambda evidence,state,promotion:
                proof if promotion['gamePk']=='101' else None),patch.object(D.METRICS,'materialize_game',
                side_effect=AssertionError('individual proof must not recalculate games')):
            changed=D.build(self.args)
        self.assertEqual(changed['changedGames'],0)
        self.assertEqual(changed['playerRanges']['preparedGames'],1)
        self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as db:
            complete,aggregate=db.execute("SELECT complete,aggregate_json FROM dashboard_player_metric WHERE graph_iri=? AND metric_id='tfs'",(graph,)).fetchone()
            self.assertEqual(complete,1)
            self.assertEqual(json.loads(aggregate),dict(kind='mean',count=1,sum=D.METRICS.exact(D.METRICS.Fraction(1,4))))

    def test_shared_out_upgrade_refreshes_only_games_with_compound_results(self):
        from test_contribution_sql import sample
        graph,bindings=sample(101,'safe');self.bindings['101']=bindings
        for row in bindings:
            if row.get('paResultType'):row['paResultType']['value']='https://baseballontology.org/DoublePlayProcess'
        old,new=D.SHARED_OUT_CALCULATIONS
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new):result=D.build(self.args)
        self.assertEqual(result['changedGames'],1)
        self.assertEqual(self.fetched,['101'])
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.METRICS,'materialize_game',side_effect=AssertionError('must reuse completed repair')):
            result=D.build(self.args)
        self.assertEqual(result['changedGames'],0)
        self.assertEqual(self.fetched,[])

    def test_act_count_upgrade_uses_retained_sql_and_preserves_unrelated_results(self):
        from test_defensive_serving import defense_fixture,bindings,G1,PROOF,EX,BFO
        data=defense_fixture();data.graph(G1).remove((EX.catch,BFO.BFO_0000063,EX.tag))
        self.bindings['101']=bindings(data,[G1]);old,new=D.ACT_COUNT_CALCULATIONS
        self.stack.enter_context(patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=lambda adapter,state,promotion,family:
            dict(PROOF,orderComplete=False) if family=='defensive' else {'status':'withheld'}))
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        with closing(sqlite3.connect(self.working())) as db:
            before={m['id']:D.METRICS.read_results(db,G1,m['id']) for m in D.METRICS.catalog()['metrics']}
        self.fetched.clear();live=D.METRICS.live_result;called=[]
        def affected(metric,*args,**kwargs):
            self.assertIn(metric,{'resolution-depth','paq-2.1'});called.append(metric)
            return live(metric,*args,**kwargs)
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.METRICS,'live_result',side_effect=affected),patch.object(
                D.METRICS,'materialize_game',side_effect=AssertionError('No graph queries or full game recalculation')):
            result=D.build(self.args)
        self.assertEqual(result['calculationUpdatedGames'],2);self.assertEqual(self.fetched,[])
        self.assertCountEqual(called,['resolution-depth','paq-2.1']*2)
        with closing(sqlite3.connect(self.working())) as db:
            for metric,rows in before.items():
                if metric not in {'resolution-depth','paq-2.1'}:self.assertEqual(D.METRICS.read_results(db,G1,metric),rows)
            result,=D.METRICS.read_results(db,G1,'resolution-depth')
            self.assertTrue(result['defensiveInputs']['complete'])
            self.assertEqual(sorted(len(r['acts']) for r in result['defensiveInputs']['resolutions']),[1,4])

    def test_scoped_player_only_upgrade_preserves_all_game_calculations(self):
        old,new=D.SCOPED_PA_CALCULATIONS
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.METRICS,'live_result',side_effect=AssertionError('no unchanged game calculations')):
            result=D.build(self.args)
        self.assertEqual(result['changedGames'],0);self.assertEqual(result['calculationUpdatedGames'],0)
        self.assertEqual(self.fetched,[])

    def test_individual_reference_upgrade_preserves_unchanged_game_calculations(self):
        old,new=D.INDIVIDUAL_REFERENCE_CALCULATIONS
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.METRICS,'materialize_game',side_effect=AssertionError('no game rebuild')):
            result=D.build(self.args)
        self.assertEqual(result['changedGames'],0)
        self.assertEqual(result['calculationUpdatedGames'],0)
        self.assertEqual(self.fetched,[])

    def test_balk_upgrade_reuses_unchanged_rdf_without_scoring_or_source_refresh(self):
        old,new=D.BALK_CALCULATIONS
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.METRICS,'live_result',side_effect=AssertionError('unchanged RDF must reuse SQL')):
            result=D.build(self.args)
        self.assertEqual(result['changedGames'],0);self.assertEqual(self.fetched,[])

    def test_empty_certainty_upgrade_uses_retained_sql_and_preserves_other_products(self):
        from test_batting_progress_players import fixture,bindings,G1,GAME,P2,BASE,URIRef,movement
        data=fixture();g=data.graph(G1);pa=URIRef(str(GAME)+'/plate-appearance/2')
        rr=URIRef(str(pa)+'/unknown');third=URIRef('https://baseballontology.org/data/player/3')
        movement(g,rr,URIRef(str(rr)+'/act'),pa,third,
            origin=URIRef(str(GAME)+'/base/2'),destination=URIRef(str(GAME)+'/base/3'))
        self.bindings['101']=bindings(data,[G1])
        old,new=D.ISOLATED_PROGRESS_CALCULATIONS[-2:]
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        with closing(sqlite3.connect(self.working())) as db,db:
            expected,=D.METRICS.read_results(db,G1,'empty-game-rate')
            legacy=copy.deepcopy(expected)
            held=next(p for p in legacy['progressInputs']['unresolvedPlateAppearances'] if p['plateAppearance']==str(pa))
            self.assertEqual(held['confirmedPositivePlayers'],[str(P2)])
            held['confirmedPositivePlayers']=[]
            D.METRICS.store_result(db,G1,'empty-game-rate','game-scope',legacy)
            for graph,key in db.execute('SELECT graph_iri,input_sha256 FROM dashboard_checkpoint').fetchall():
                db.execute('UPDATE dashboard_player_partition SET input_sha256=? WHERE graph_iri=?',
                    (D.METRICS._hash(key+D.PLAYER_RANGES.PREVIOUS_EMPTY_CACHE_VERSION),graph))
            other=db.execute("SELECT metric_id,result_json FROM metric_suite_result WHERE graph_iri=? AND metric_id!='empty-game-rate' ORDER BY metric_id",(G1,)).fetchall()
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(D.METRICS,'materialize_game',side_effect=AssertionError('no game rebuild')),patch.object(
                D.METRICS,'live_result',side_effect=AssertionError('unrelated metrics must stay prepared')):
            result=D.build(self.args)
        self.assertEqual(result['calculationUpdatedGames'],1);self.assertEqual(self.fetched,[])
        self.assertEqual(result['playerRanges']['preparedGames'],1)
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(D.METRICS.read_results(db,G1,'empty-game-rate'),[expected])
            self.assertEqual(db.execute("SELECT metric_id,result_json FROM metric_suite_result WHERE graph_iri=? AND metric_id!='empty-game-rate' ORDER BY metric_id",(G1,)).fetchall(),other)

    def test_partial_time_query_upgrade_only_fetches_affected_game(self):
        from test_metric_suite_serving import fixture,bindings,G1
        self.bindings['101']=bindings(fixture(decisions=()),[G1])
        old,new=D.PARTIAL_TIME_CALCULATIONS
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        # Retained old projection: interval survived, unmeasured instant did not.
        with closing(sqlite3.connect(self.working())) as db,db:
            original=next((sha,text) for sha,text in db.execute(
                'SELECT binding_sha256,binding_json FROM metric_suite_evidence WHERE graph_iri=?',(G1,))
                if json.loads(text)['kind']=='plate_appearance')
            row=json.loads(original[1]);row['paInterval']='urn:existing-interval'
            text=D.METRICS._json(row)
            db.execute('UPDATE metric_suite_evidence SET binding_sha256=?,binding_json=? WHERE graph_iri=? AND binding_sha256=?',
                       (D.METRICS._hash(text),text,G1,original[0]))
            self.assertTrue(D.partial_time_bindings(db,G1))
            self.assertFalse(D.partial_time_bindings(db,self.graphs[1]))
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new):
            result=D.build(self.args)
            self.assertEqual(self.fetched,['101'])
            self.assertEqual((result['changedGames'],result['reusedGames']),(1,1))
            self.fetched.clear()
            self.assertEqual(D.build(self.args)['changedGames'],0)
        self.assertEqual(self.fetched,[])

    def test_interference_only_running_gap_refreshes_retained_progress(self):
        from test_batting_progress_players import fixture,bindings,G1,GAME,P1,BASE,BFO,RDF,URIRef
        data=fixture();g=data.graph(G1);pa=str(GAME)+'/plate-appearance/0'
        g.remove((URIRef(pa+'/result'),RDF.type,BASE.SingleProcess))
        g.add((URIRef(pa+'/result'),RDF.type,BASE.InterferenceProcess))
        g.remove((URIRef(pa+'/contact'),BFO.BFO_0000117,URIRef(pa+'/resolution')))
        self.bindings['101']=bindings(data,[G1]);D.build(self.args)
        with closing(sqlite3.connect(self.working())) as db,db:
            expected,=D.METRICS.read_results(db,G1,'empty-game-rate')
            legacy=copy.deepcopy(expected)
            row=next(p for p in legacy['progressInputs']['plateAppearances'] if p['plateAppearance']==pa)
            row['unresolvedRunningPositivePlayers']=[str(P1)]
            row['independentPositiveGaps']=['UNRESOLVED_RUNNING_EPISODE_ATTRIBUTION']
            D.METRICS.store_result(db,G1,'empty-game-rate','game-scope',legacy)
            self.assertTrue(D.refresh_empty_certainty(db,G1))
            self.assertEqual(D.METRICS.read_results(db,G1,'empty-game-rate'),[expected])

    def test_paq_catalog_upgrade_removes_obsolete_order_gap_without_recalculation(self):
        old,new=D.PAQ_CATALOG_CALCULATIONS
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        with closing(sqlite3.connect(self.working())) as db,db:
            before,=D.METRICS.read_results(db,self.graphs[0],'paq-2.1')
            legacy=copy.deepcopy(before);legacy['gaps'].append('DEFENSIVE_ORDER')
            D.METRICS.store_result(db,self.graphs[0],'paq-2.1','game-scope',legacy)
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.METRICS,'live_result',side_effect=AssertionError('catalog correction needs no scoring')):
            result=D.build(self.args)
        self.assertEqual(result['changedGames'],0);self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(D.METRICS.read_results(db,self.graphs[0],'paq-2.1'),[before])

    def test_run_depth_upgrade_reuses_sql_and_preserves_other_metrics(self):
        from test_run_construction_serving import run_fixture,bindings,G1
        self.bindings['101']=bindings(run_fixture(),[G1])
        old,new=D.RUN_DEPTH_CALCULATIONS
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=old):D.build(self.args)
        with closing(sqlite3.connect(self.working())) as db,db:
            before,=D.METRICS.read_results(db,G1,'run-construction-depth')
            legacy=copy.deepcopy(before);run,=legacy['runs'];legacy['runs']=[]
            legacy['unresolvedRuns']=[dict(graph=G1,game=run['game'],run=run['run'],
                status='unavailable',value=None,gaps=['CONFLICTING_SEGMENT_STATE'],trajectories=[run['trajectory']])]
            D.METRICS.store_result(db,G1,'run-construction-depth','game-scope',legacy)
            other={metric:D.METRICS.read_results(db,G1,metric) for metric, in db.execute(
                "SELECT DISTINCT metric_id FROM metric_suite_result WHERE graph_iri=? AND metric_id!='run-construction-depth'",(G1,))}
        self.fetched.clear();calculate=D.METRICS.live_result
        def depth_only(metric,*args,**kwargs):
            self.assertEqual(metric,'run-construction-depth')
            return calculate(metric,*args,**kwargs)
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.METRICS,'live_result',side_effect=depth_only):result=D.build(self.args)
        self.assertEqual(result['changedGames'],1);self.assertEqual(result['calculationUpdatedGames'],1)
        self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(D.METRICS.read_results(db,G1,'run-construction-depth'),[before])
            for metric,values in other.items():self.assertEqual(D.METRICS.read_results(db,G1,metric),values)

    def test_timestamp_only_upgrade_reuses_unaffected_kernels_and_matches_full_calculation(self):
        from test_contribution_sql import sample,PROOF
        graph,bindings=sample(101,'safe');self.bindings['101']=bindings
        old,new=D.TIMESTAMP_CALCULATIONS
        def admission(adapter,state,promotion,family):
            return PROOF if promotion['gamePk']=='101' else {'status':'withheld'}
        with patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=admission),patch.object(
                D.METRICS,'calculation_fingerprint',return_value=old):
            D.build(self.args)
        # Stand in for the old parser's unresolved timing products, keeping
        # unrelated result fields and all RDF-derived SQL evidence untouched.
        with closing(sqlite3.connect(self.working())) as db,db:
            result,=D.METRICS.read_results(db,graph,'tfs')
            result['contributionInputs']['complete']=False
            result['runnerBoundaryStates']=[]
            result['coverage']['runnerBoundaryProjection']={}
            D.METRICS.store_result(db,graph,'tfs','game-scope',result)
        self.fetched.clear()
        with patch.object(D.METRICS,'calculation_fingerprint',return_value=new),patch.object(
                D.ADMISSION_EVIDENCE,'load',side_effect=admission),patch.object(
                D.METRICS,'live_result',side_effect=AssertionError('Unchanged kernel must be reused')):
            result=D.build(self.args)
        self.assertEqual(result['calculationUpdatedGames'],2)
        self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as actual,closing(sqlite3.connect(':memory:')) as full:
            full.executescript(D.SCHEMA.read_text());D.METRICS.initialize_sql(full)
            dimension=actual.execute('SELECT * FROM game_dimension WHERE graph_iri=?',(graph,)).fetchone()
            full.execute('INSERT INTO game_dimension VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',dimension)
            D.METRICS.materialize_game(full,graph,bindings,**{name:PROOF for name in D.ADMISSIONS})
            for table in D.graph_tables(full):
                self.assertEqual(sorted(actual.execute(f'SELECT * FROM {table} WHERE graph_iri=?',(graph,)).fetchall()),
                    sorted(full.execute(f'SELECT * FROM {table} WHERE graph_iri=?',(graph,)).fetchall()),table)
            saved=actual.execute('SELECT input_sha256 FROM dashboard_checkpoint WHERE graph_iri=?',(graph,)).fetchone()[0]
            self.assertFalse(D.reuse_game(actual,graph,saved,self.snapshot['inventory']['games']['101'],
                dimension,{name:PROOF for name in D.ADMISSIONS},'unrecognized-calculation'))

    def test_later_source_changes_do_not_starve_a_completed_snapshot(self):
        D.build(self.args); old = self.pointer()
        changed = copy.deepcopy(self.snapshot); changed['fingerprint'] = 'changed-during-build'
        self.source.side_effect = [self.snapshot,changed]
        result = D.build(self.args)
        self.assertEqual(result['status'],'published')
        self.assertEqual(self.pointer()['corpusFingerprint'],self.snapshot['fingerprint'])
        self.assertEqual(self.pointer()['sourceSnapshotPolicy'],'captured-promotions-with-game-read-locks')
        self.assertNotEqual(self.pointer()['buildId'],old['buildId'])
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM dashboard_checkpoint').fetchone()[0],2)

    def test_changed_game_is_recaptured_without_restarting_other_games(self):
        original=self.snapshot['inventory']['games']['101']
        latest=Path(original['promotionManifest']).with_name('later.json')
        D.RELEASE.atomic(latest,dict(gamePk='101',promotedAtUtc='2026-08-01T13:00:00Z'))
        changed=dict(original,promotionManifest=str(latest),promotionManifestSha256=D.SOURCE.sha256_file(latest),
                     authoritativeRdfSha256='b'*64)
        dimension=copy.deepcopy(self.snapshot['live']['dimensions'][0])
        dimension['venueLabel']=dict(type='literal',value='Refreshed venue')
        with patch.object(D.SOURCE,'validated_promotion_record',return_value=changed) as validation, \
                patch.object(D.SOURCE,'query_index_contract_admission',return_value={}), \
                patch.object(D.SOURCE,'live_graph_state',return_value=dict(dimensions=[dimension])) as live:
            result=D.build(self.args)
        self.assertEqual(result['status'],'published')
        self.assertEqual(result['recapturedGames'],['101'])
        self.assertCountEqual(self.fetched,['101','102'])
        self.assertEqual(self.source.call_count,1)
        validation.assert_called_once();live.assert_called_once()
        self.assertEqual(self.pointer()['recapturedPromotions'],{'101':changed['promotionManifestSha256']})
        self.assertNotEqual(self.pointer()['corpusFingerprint'],self.snapshot['fingerprint'])
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('select venue_label from game_dimension where game_pk=?',('101',)).fetchone(),('Refreshed venue',))
            actual=db.execute('select input_sha256 from dashboard_checkpoint where graph_iri=?',(self.graphs[0],)).fetchone()[0]
            self.assertEqual(actual,D.input_identity(changed,D.dimension_values(dimension,changed,{}),
                {name:dict(status='withheld') for name in D.ADMISSIONS},D.METRICS.calculation_fingerprint()))

    def test_display_race_refreshes_game_facts_and_labels_together(self):
        D.build(self.args);self.fetched.clear()
        original=self.snapshot['inventory']['games']['101']
        latest=Path(original['promotionManifest']).with_name('later.json')
        D.RELEASE.atomic(latest,dict(gamePk='101',promotedAtUtc='2026-08-01T13:00:00Z'))
        changed=dict(original,promotionManifest=str(latest),promotionManifestSha256=D.SOURCE.sha256_file(latest),
                     authoritativeRdfSha256='b'*64)
        with patch.object(D.DISPLAY,'fingerprint',return_value='changed-display'), \
                patch.object(D.SOURCE,'validated_promotion_record',return_value=changed), \
                patch.object(D.SOURCE,'query_index_contract_admission',return_value={}), \
                patch.object(D.SOURCE,'live_graph_state',return_value=dict(dimensions=[self.snapshot['live']['dimensions'][0]])):
            result=D.build(self.args)
        self.assertEqual(result['status'],'published')
        self.assertEqual(self.fetched,['101'])
        self.assertEqual(result['recapturedGames'],['101'])
        with closing(sqlite3.connect(self.working())) as db:
            identity=db.execute('select input_sha256 from dashboard_display_manifest where graph_iri=?',(self.graphs[0],)).fetchone()[0]
            self.assertEqual(identity,D.digest(['b'*64,'changed-display']))
    def test_game_snapshot_rejects_changed_or_uncommitted_graph_before_querying(self):
        promotion=self.snapshot['inventory']['games']['101'];fetch=unittest.mock.Mock(return_value='answer')
        self.assertEqual(D.query_game_snapshot(self.state,promotion,fetch),'answer')
        transaction=self.state/'pipeline/work/graph-pair-transactions/101/run/transaction.json'
        D.RELEASE.atomic(transaction,dict(state='prepared'))
        with self.assertRaisesRegex(D.SOURCE.SourceSnapshotChanged,'unfinished graph transaction'):
            D.query_game_snapshot(self.state,promotion,fetch)
        D.RELEASE.atomic(transaction,dict(state='committed'))
        marker=Path(promotion['promotionManifest']).with_name('later.json')
        D.RELEASE.atomic(marker,dict(promotedAtUtc='2026-08-02T00:00:00Z'))
        with self.assertRaisesRegex(D.SOURCE.SourceSnapshotChanged,'Captured game changed'):
            D.query_game_snapshot(self.state,promotion,fetch)
        self.assertEqual(fetch.call_count,1)

    @unittest.skipUnless(os.name=='nt','Windows source-owner lock')
    def test_game_snapshot_lock_excludes_the_existing_nifi_writer(self):
        import subprocess
        lock_test=D.module(ROOT/'sources/mlb-game/tests/test_game_lock.py','snapshot_lock_test')
        promotion=self.snapshot['inventory']['games']['101']
        def read():
            blocked=subprocess.run(lock_test.command(self.state,'101'),capture_output=True,text=True,timeout=15)
            self.assertNotEqual(blocked.returncode,0)
            self.assertIn('Timed out waiting',blocked.stderr)
        D.query_game_snapshot(self.state,promotion,read)
        writer=subprocess.Popen(lock_test.command(self.state,'101',hold=True),stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            self.assertEqual(writer.stdout.readline().strip(),'locked')
            with self.assertRaisesRegex(D.SOURCE.SourceSnapshotChanged,'Game writer is active'):
                D.query_game_snapshot(self.state,promotion,lambda:self.fail('must not read an active writer'))
        finally:
            writer.communicate(input='\n',timeout=10)
        self.assertEqual(D.query_game_snapshot(self.state,promotion,lambda:'resumed'),'resumed')

    def test_producer_version_change_during_batch_preserves_previous_publication(self):
        D.build(self.args);old=self.pointer();version=['original']
        adapter=D.ADMISSIONS['batting_admission']
        def input_proof(adapter,state,promotion,family):
            if promotion['gamePk']=='102':version[0]='changed'
            return {'status':'withheld'}
        with patch.object(adapter,'fingerprint',side_effect=lambda:version[0]),patch.object(
                D.ADMISSION_EVIDENCE,'load',side_effect=input_proof):
            with self.assertRaisesRegex(ValueError,'producer code changed'):D.build(self.args)
        self.assertEqual(self.pointer(),old)

    def test_shared_code_equivalence_is_checked_once_per_version_tuple_not_per_game(self):
        with patch.object(D.ADMISSION_EVIDENCE,'code_equivalence',return_value={'kind':'same-checks'}) as original:
            with D.admission_versions():
                self.assertEqual(D.ADMISSION_EVIDENCE.code_equivalence('batting','old','new'),{'kind':'same-checks'})
                D.ADMISSION_EVIDENCE.code_equivalence('batting','old','new')
                D.ADMISSION_EVIDENCE.code_equivalence('batting','different','new')
                self.assertEqual(original.call_count,2)
            self.assertIs(D.ADMISSION_EVIDENCE.code_equivalence,original)

    def test_admission_versions_preserve_parameterized_census_fingerprints(self):
        adapter=next(a for a in D.ADMISSIONS.values() if hasattr(a,'previous_fingerprints'))
        current=adapter.fingerprint()
        previous=adapter.previous_fingerprints()
        self.assertNotIn(current,previous)
        with patch.object(adapter,'fingerprint',wraps=adapter.fingerprint) as original:
            with D.admission_versions():
                self.assertEqual(adapter.fingerprint(),current)
                self.assertEqual(adapter.previous_fingerprints(),previous)
                self.assertEqual(adapter.previous_fingerprints(),previous)
                self.assertEqual(original.call_count,3)
            self.assertIs(adapter.fingerprint,original)
            self.assertEqual(original.call_count,4)

    def test_admission_report_hashes_survive_restart_but_detect_changed_evidence(self):
        path=self.state/'proof.report.ttl';path.write_bytes(b'<a> <b> <c> .')
        cache=self.state/'hashes.json';original_open=Path.open;opens=[]
        def tracked(p,*args,**kwargs):
            if p==path and args and args[0]=='rb':opens.append(p)
            return original_open(p,*args,**kwargs)
        with patch.object(Path,'open',tracked):
            with D.ADMISSION_HASHES.artifact_hash_cache(cache,D.RELEASE.atomic),D.admission_reads():
                first=D.ADMISSION_EVIDENCE.sha(path)
            D.ADMISSION_HASHES._FILE_HASHES.clear()
            with D.ADMISSION_HASHES.artifact_hash_cache(cache,D.RELEASE.atomic),D.admission_reads():
                self.assertEqual(D.ADMISSION_EVIDENCE.sha(path),first)
                self.assertEqual(len(opens),1)
                replacement=self.state/'changed.ttl';replacement.write_bytes(b'<a> <b> <d> .')
                os.replace(replacement,path)
                self.assertNotEqual(D.ADMISSION_EVIDENCE.sha(path),first)
                self.assertEqual(len(opens),2)
                path.unlink()
                with self.assertRaises(FileNotFoundError):D.ADMISSION_EVIDENCE.sha(path)

    def test_admission_reads_reuse_bytes_but_detect_replacement_and_deletion(self):
        path=self.state/'proof.json';path.write_bytes(b'{"value":1}')
        original_open=Path.open;opens=[]
        original_sha,original_read=D.ADMISSION_EVIDENCE.sha,D.ADMISSION_EVIDENCE.read
        def tracked_open(p,*args,**kwargs):
            if p==path and args and args[0]=='rb':opens.append(p)
            return original_open(p,*args,**kwargs)
        with patch.object(Path,'open',tracked_open),D.admission_reads():
            before=D.ADMISSION_EVIDENCE.sha(path)
            value=D.ADMISSION_EVIDENCE.read(path);value['value']=999
            self.assertEqual(D.ADMISSION_EVIDENCE.read(path),{'value':1})
            self.assertEqual(len(opens),1)
            # Atomic replacement with the same size must not reuse old bytes.
            replacement=self.state/'new.json';replacement.write_bytes(b'{"value":2}')
            os.replace(replacement,path)
            self.assertNotEqual(D.ADMISSION_EVIDENCE.sha(path),before)
            self.assertEqual(D.ADMISSION_EVIDENCE.read(path),{'value':2})
            self.assertEqual(len(opens),2)
            path.unlink()
            with self.assertRaises(FileNotFoundError):D.ADMISSION_EVIDENCE.sha(path)
        self.assertIs(D.ADMISSION_EVIDENCE.sha,original_sha)
        self.assertIs(D.ADMISSION_EVIDENCE.read,original_read)
        path.write_bytes(b'{"value":3}')
        with self.assertRaisesRegex(ValueError,'interrupted'),D.admission_reads():
            self.assertEqual(D.ADMISSION_EVIDENCE.read(path),{'value':3})
            raise ValueError('interrupted')
        self.assertIs(D.ADMISSION_EVIDENCE.read,original_read)

    def test_promotion_during_snapshot_waits_for_next_tick_and_preserves_publication(self):
        D.build(self.args);old=self.pointer()
        for phase in ('initial',):
            drift=D.SOURCE.SourceSnapshotChanged('Promotion inventory changed during capture')
            self.source.side_effect=drift if phase=='initial' else [self.snapshot,drift]
            result=D.build(self.args)
            self.assertEqual(result['status'],'waiting-for-source')
            self.assertNotIn('error',result)
            self.assertEqual(self.pointer(),old)
            with closing(sqlite3.connect(self.working())) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM dashboard_checkpoint').fetchone()[0],2)
        self.source.side_effect=lambda *args:copy.deepcopy(self.snapshot)
        self.fetched.clear();result=D.build(self.args)
        self.assertEqual(result['status'],'published');self.assertEqual(self.fetched,[])

    def test_unchanged_tick_exits_without_querying_and_development_cannot_prune_full_store(self):
        D.build(self.args); self.fetched.clear(); self.args.force = False
        with patch.object(D.SOURCE,'corpus_snapshot',side_effect=AssertionError('no graph read')):
            self.assertEqual(D.build(self.args)['status'],'unchanged')
        old = self.pointer(); self.args.max_games = 1
        self.snapshot['live']['dimensions'] = self.snapshot['live']['dimensions'][:1]
        self.snapshot['inventory']['games'].pop('102')
        self.assertEqual(D.build(self.args)['status'],'ready-for-promotion')
        self.assertEqual(self.pointer(),old)
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM dashboard_checkpoint').fetchone()[0],2)

    def test_new_receipt_with_identical_inputs_retains_publication_then_changed_inputs_publish(self):
        D.build(self.args); old=self.pointer(); self.args.force=False
        self.fetched.clear(); self.source.reset_mock()
        with patch.object(D,'notification_key',return_value=('new-receipt',0)), \
             patch.object(D,'publish_snapshot',side_effect=AssertionError('Identical SQL must not be copied')):
            result=D.build(self.args)
        self.assertEqual(result['status'],'unchanged')
        self.assertEqual(result['publicationBuildId'],old['buildId'])
        self.assertEqual(self.source.call_count,1)  # Captured inventory; game reads have their own source locks.
        self.assertEqual(self.fetched,[])
        self.assertEqual(self.pointer(),dict(old,notificationKey='new-receipt'))
        # A further receipt with an actual proof change must still publish.
        with patch.object(D,'notification_key',return_value=('changed-proof',0)), \
             patch.object(D.ADMISSION_EVIDENCE,'load',return_value={'status':'withheld','reason':'new evidence'}):
            result=D.build(self.args)
        self.assertEqual(result['status'],'published')
        self.assertNotEqual(self.pointer()['buildId'],old['buildId'])
        self.assertEqual(self.fetched,[])

    def test_new_receipt_cannot_reuse_damaged_publication(self):
        D.build(self.args); old=self.pointer(); self.args.force=False
        Path(old['databasePath']).write_bytes(b'damaged snapshot')
        with patch.object(D,'notification_key',return_value=('new-receipt',0)):
            result=D.build(self.args)
        self.assertEqual(result['status'],'published')
        self.assertNotEqual(self.pointer()['buildId'],old['buildId'])
        with D.SOURCE._reader.dashboard_database(self.state,self.pointer()):pass

    def test_reader_only_update_does_not_skip_new_prepared_products(self):
        D.build(self.args); old=self.pointer(); self.args.force=False
        D.RELEASE.atomic(self.state/'serving/dashboard-current.json',
                         dict(old,dataRuntimeRelease={'releaseId':'previous-producer'}))
        with patch.object(D,'notification_key',return_value=('new-reader-products',0)):
            result=D.build(self.args)
        self.assertEqual(result['status'],'published')
        self.assertNotEqual(self.pointer()['buildId'],old['buildId'])

    def test_rank_invalidation_is_limited_to_changed_season(self):
        D.build(self.args)
        with closing(sqlite3.connect(self.working())) as db, db:
            for year in (2025,2026):
                db.execute('INSERT INTO metric_suite_reference VALUES (?,?,?,?)',('test',year,'hash',0))
            db.execute('INSERT INTO metric_suite_input_row VALUES (?,?,?,?,?,?,?,?,?,?)',
                (self.graphs[0],'test','entity',None,None,0,None,None,'{}','hash'))
            self.assertEqual(db.execute('SELECT season FROM metric_suite_reference').fetchall(),[(2025,)])
            with patch.object(D.METRICS._blocks,'read_scope',side_effect=AssertionError('unaffected season')):
                self.assertEqual(D.METRICS.materialize_reference_ranks(db,seasons={2024}),[])

    def test_lost_or_corrupt_publication_is_repaired_from_committed_game_work(self):
        D.build(self.args)
        self.args.force = False
        for damage in ('missing', 'corrupt'):
            with self.subTest(damage=damage):
                old = self.pointer()
                database = Path(old['databasePath'])
                if damage == 'missing':
                    database.unlink()
                else:
                    database.write_bytes(b'corrupted derived publication')
                self.fetched.clear()
                with patch.object(D.METRICS, 'materialize_game', side_effect=AssertionError('Game work must be reused')):
                    result = D.build(self.args)
                self.assertEqual(result['status'], 'published')
                self.assertEqual((result['changedGames'], result['reusedGames']), (0, 2))
                self.assertEqual(self.fetched, [])
                self.assertNotEqual(self.pointer()['buildId'], old['buildId'])
                output = D.SOURCE._reader.query(self.args, dict(route='metric-suite', view='dashboard',
                    gameSet='regular_season', dateScope=dict(preset='one_day')))
                self.assertEqual(output['graphCount'], 2)

    def test_writer_lock_is_exclusive_and_released_after_failure(self):
        lock = self.state/'writer.lock'
        with D.writer_lock(lock):
            with self.assertRaises(BlockingIOError):
                with D.writer_lock(lock): pass
        with D.writer_lock(lock): pass
        self.assertEqual(lock.stat().st_size,1)

    def test_unusable_paired_release_is_repaired_without_recalculating_games(self):
        D.build(self.args)
        self.args.force=False
        for descriptor in ({'releaseId':'a'*64}, [], {'releaseId':123}):
            with self.subTest(descriptor=descriptor):
                previous=self.pointer()
                D.RELEASE.atomic(self.state/'serving/dashboard-current.json',dict(previous,runtimeRelease=descriptor))
                self.fetched.clear()
                with patch.object(D.METRICS,'materialize_game',side_effect=AssertionError('Retained game work')):
                    result=D.build(self.args)
                self.assertEqual(result['status'],'published')
                self.assertEqual((result['changedGames'],result['reusedGames']),(0,2))
                self.assertEqual(self.fetched,[])
                self.assertTrue(result['previousPublicationIssue'])
                self.assertNotEqual(self.pointer()['buildId'],previous['buildId'])

    def test_evidence_write_failure_preserves_previous_publication(self):
        D.build(self.args)
        previous=self.pointer()
        atomic=D.RELEASE.atomic
        def unavailable_evidence(path,value):
            if path.parent.name=='evidence':raise OSError('evidence storage unavailable')
            return atomic(path,value)
        with patch.object(D.RELEASE,'atomic',side_effect=unavailable_evidence):
            with self.assertRaisesRegex(OSError,'evidence storage'):D.build(self.args)
        self.assertEqual(self.pointer(),previous)

    def test_post_publication_io_failures_do_not_report_failed_build(self):
        D.build(self.args)
        atomic=D.RELEASE.atomic
        for failure in ('progress','evidence','retention'):
            with self.subTest(failure=failure):
                previous=self.pointer()
                def unavailable_bookkeeping(path,value):
                    if value.get('status')=='published' and (
                            failure=='progress' and path.name=='progress.json' or
                            failure=='evidence' and path.parent.name=='evidence'):
                        raise OSError(failure+' storage unavailable')
                    return atomic(path,value)
                with ExitStack() as stack:
                    stack.enter_context(patch.object(D.RELEASE,'atomic',side_effect=unavailable_bookkeeping))
                    if failure=='retention':
                        stack.enter_context(patch.object(D,'retain_snapshots',side_effect=OSError('retention unavailable')))
                    result=D.build(self.args)
                self.assertEqual(result['status'],'published')
                self.assertTrue(result['postPublicationWarnings'])
                self.assertNotEqual(self.pointer()['buildId'],previous['buildId'])
                saved=D.RELEASE.read(self.state/'serving/evidence'/(result['buildId']+'.json'))
                self.assertEqual(saved['pointer'],self.pointer())
                with D.SOURCE._reader.dashboard_database(self.state,self.pointer()):pass

    def test_malformed_or_mismatched_pointer_is_repaired_without_recalculating_games(self):
        D.build(self.args)
        self.args.force=False
        pointer_path=self.state/'serving/dashboard-current.json'
        for damage in ('truncated-json','wrong-shape','wrong-build-id'):
            with self.subTest(damage=damage):
                previous=self.pointer()
                if damage=='truncated-json':pointer_path.write_text('{"buildId":',encoding='utf-8')
                elif damage=='wrong-shape':pointer_path.write_text('[]',encoding='utf-8')
                else:D.RELEASE.atomic(pointer_path,dict(previous,buildId='incorrect-build'))
                self.fetched.clear()
                with patch.object(D.METRICS,'materialize_game',side_effect=AssertionError('Retained game work')):
                    result=D.build(self.args)
                self.assertEqual(result['status'],'published')
                self.assertEqual(self.fetched,[])
                self.assertTrue(result['previousPublicationIssue'])
                output=D.SOURCE._reader.query(self.args,dict(route='metric-suite',view='dashboard',
                    gameSet='regular_season',dateScope=dict(preset='one_day')))
                self.assertEqual(output['graphCount'],2)


if __name__ == '__main__': unittest.main()
