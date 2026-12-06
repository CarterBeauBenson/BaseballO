"""A defensive failure must not hold offensive publication or reads hostage."""
import sqlite3
import json
import unittest
from datetime import datetime, timezone
from contextlib import closing, contextmanager
from types import SimpleNamespace
from unittest.mock import patch

import test_dashboard_materializer as fixture
from test_contribution_sql import sample, PROOF
D=fixture.D


class DashboardFamilyReaderReuse(unittest.TestCase):
    def test_shared_release_loads_once_per_request_but_each_database_is_checked(self):
        reader=D.SOURCE._reader
        scope=dict(gameSet='regular_season',startDate='2026-08-01',endDate='2026-08-01')
        releases={key:dict(releaseId=key,manifestSha256=key,sourceCommit=key) for key in ('a','b')}
        publications={family:dict(family=family,buildId=family,corpusFingerprint=family,
            promotedAtUtc='published-'+family,runtimeRelease=releases['a' if family=='offense' else 'b'])
            for family in ('offense','defense','combined','other')}
        pointer=dict(publications['offense'],families=publications)
        checked=[]
        @contextmanager
        def database(state,publication):
            checked.append(publication['buildId'])
            if publication.get('damaged'):raise ValueError('database checksum changed')
            with sqlite3.connect(':memory:') as db:
                db.execute('CREATE TABLE game_dimension(graph_iri TEXT,game_set TEXT,official_date TEXT)')
                db.execute("INSERT INTO game_dimension VALUES ('g','regular_season','2026-08-01')")
                yield db,(publication['buildId'],publication['corpusFingerprint'])
        def query(m,products,db,request,scope,*,metric_ids,family):
            return dict(metrics=[dict(metricId=metric,**m.available(m.Fraction(1,4))) for metric in metric_ids],
                schedule=dict(complete=True),participationCoverage=dict(complete=True))
        paired=SimpleNamespace(dashboard_database=database,resolve_scope=lambda *a:dict(scope),
            _metric_suite=reader._metric_suite,_player_ranges=None,_range_query=SimpleNamespace(query=query),
            _display=SimpleNamespace(read=lambda *a:dict(labels=[])))
        request=dict(view='dashboard');args=SimpleNamespace(state_root=None)
        with patch.object(reader,'paired_dashboard_reader',return_value=paired) as load:
            first=reader.query_dashboard_families(args,request,pointer)
            self.assertEqual(load.call_count,2)
            self.assertEqual(checked,['offense','offense','defense','combined','other'])
            self.assertTrue(all(row['value']==reader._metric_suite.exact(reader._metric_suite.Fraction(1,4))
                                for row in first['metrics']))
            for row in first['metrics']:
                self.assertEqual(row['freshness']['publishedAtUtc'],'published-'+row['freshness']['family'])
            # The next request verifies releases again. Reusing a code module
            # cannot let a damaged sibling database bypass its own check.
            publications['combined']['damaged']=True
            second=reader.query_dashboard_families(args,request,pointer)
            self.assertEqual(load.call_count,4)
            self.assertEqual(checked.count('combined'),2)
            self.assertEqual(second['serving']['families']['combined']['status'],'unavailable')
            self.assertEqual(second['serving']['families']['defense']['status'],'published')
            # A matching releaseId alone is insufficient: its complete
            # manifest/commit descriptor must still be independently verified.
            publications['other']['runtimeRelease']=dict(releases['b'],manifestSha256='changed')
            reader.query_dashboard_families(args,request,pointer)
            self.assertEqual(load.call_count,7)


class DashboardFamilies(unittest.TestCase):
    pointer=fixture.DashboardMaterializer.pointer
    working=fixture.DashboardMaterializer.working

    def setUp(self):
        fixture.DashboardMaterializer.setUp(self)
        self.args.family='offense'
        self.bindings['101']=sample(101,'safe')[1]
        self.snapshot['live']['dimensions']=self.snapshot['live']['dimensions'][:1]
        self.snapshot['inventory']['games'].pop('102')
        self.stack.enter_context(patch.object(D.ADMISSION_EVIDENCE,'load',return_value=PROOF))
        self.stack.enter_context(patch.object(D.SOURCE._schedule_qualification,'merge_snapshots',return_value={
            '2026-08-01':dict(completeResponse=True,games=[dict(gamePk='101',gameType='R',final=True,unplayed=False)])}))

    def query(self):
        return D.SOURCE._reader.query_dashboard(self.args,dict(view='dashboard',gameSet='regular_season',
            dateScope=dict(preset='custom',startDate='2026-08-01',endDate='2026-08-01')),self.pointer())

    def test_player_projection_does_not_repeat_current_incomplete_game_calculation(self):
        original=D.METRICS.contribution_game_inputs
        def calculate(*args,**kwargs):
            return dict(original(*args,**kwargs),complete=False)
        individual=dict(rosterComplete=True,plateAppearanceInventoryComplete=True,
            paBoundaries=dict(plateAppearances=[]))
        with patch.object(D.ADMISSION_EVIDENCE,'player_admission',return_value=individual), \
             patch.object(D.METRICS,'contribution_game_inputs',side_effect=calculate) as compute:
            result=D.build(self.args)
        self.assertEqual(result['status'],'published',result)
        self.assertEqual(compute.call_count,1)
        with closing(sqlite3.connect(self.working())) as db:
            retained,=D.METRICS.read_results(db,self.graphs[0],'tfs')
            self.assertFalse(retained['contributionInputs']['complete'])

    def test_offense_publishes_and_reads_while_defense_fails_then_retries(self):
        with (patch.object(D.METRICS,'defensive_game_inputs',side_effect=ValueError('broken defense')),
              patch.object(D.METRICS,'defensive_players',side_effect=ValueError('broken defensive projection'))):
            offense=D.build(self.args)
            self.assertEqual(offense['status'],'published',offense)
            first=self.pointer()['families']['offense']
            result=self.query();metric=next(m for m in result['metrics'] if m['metricId']=='tfs')
            self.assertEqual(metric['playerResults'][0]['value'],D.METRICS.exact(D.METRICS.Fraction(1,4)))
            self.assertEqual(len(result['metrics']),22)
            self.args.family='defense'
            failed=D.build(self.args)
            self.assertEqual(failed['status'],'family-failed',failed)
            self.assertEqual(self.pointer()['families']['offense'],first)
            after=next(m for m in self.query()['metrics'] if m['metricId']=='tfs')
            self.assertEqual(after,metric)
        self.fetched.clear()
        recovered=D.build(self.args)
        self.assertEqual(recovered['status'],'published',recovered)
        self.assertEqual(self.fetched,[])  # The RDF answer is shared, not queried again.
        self.assertEqual(self.pointer()['families']['offense'],first)
        after=next(m for m in self.query()['metrics'] if m['metricId']=='tfs')
        self.assertEqual(after,metric)

    def test_retains_prior_defense_snapshot_and_bounds_retries_without_starving(self):
        D.build(self.args);self.args.family='defense'
        built=D.build(self.args);self.assertEqual(built['status'],'published',built)
        before=self.pointer()['families']['defense']
        self.snapshot['inventory']['games']['101']['authoritativeRdfSha256']='b'*64
        with patch.object(D.METRICS,'defensive_game_inputs',side_effect=ValueError('new defense failure')):
            result=D.build(self.args)
        self.assertEqual(result['status'],'family-failed',result)
        self.assertEqual(self.pointer()['families']['defense'],before)
        defense=next(m for m in self.query()['metrics'] if m['metricId']=='resolution-depth')
        self.assertEqual(defense['freshness']['status'],'retained')
        owner=D.module(D.ROOT/'serving/family_build.py','test_family_owner')
        families=['offense','defense','combined','other']
        attempts={'offense':dict(notification='n',attempts=3,attemptedAtUtc='1')}
        self.assertEqual(owner.choose(families,{},attempts,'n','auto',False),'defense')

    def test_defense_yields_missing_participation_before_expensive_game_work(self):
        D.build(self.args);self.args.family='defense';D.build(self.args)
        before=self.pointer()['families']['defense'];self.fetched.clear()
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value={'status':'withheld'}), \
             patch.object(D.ADMISSION_EVIDENCE,'player_admission',return_value=None), \
             patch.object(D.ADMISSION_EVIDENCE,'roster_admission',return_value=None,create=True), \
             patch.object(D.METRICS,'materialize_game',side_effect=AssertionError('source wait must precede game work')):
            result=D.build(self.args)
        self.assertEqual(result['status'],'waiting-for-source')
        self.assertEqual(result['phase'],'participation-inputs')
        self.assertEqual(result['pendingParticipationGames'],[self.graphs[0]])
        self.assertEqual(result['completedGames'],0)
        self.assertEqual(self.fetched,[])
        self.assertEqual(self.pointer()['families']['defense'],before)

    def test_defense_reuses_verified_roster_without_upgrading_offensive_participation(self):
        D.build(self.args);offense=self.pointer()['families']['offense']
        self.args.family='defense';D.build(self.args);self.fetched.clear()
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value={'status':'withheld'}), \
             patch.object(D.ADMISSION_EVIDENCE,'player_admission',return_value=None), \
             patch.object(D.ADMISSION_EVIDENCE,'roster_admission',return_value={'rosterComplete':True},create=True):
            result=D.build(self.args)
        self.assertEqual(result['status'],'published',result)
        self.assertEqual(self.pointer()['families']['offense'],offense)
        self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute("SELECT DISTINCT roster_complete FROM dashboard_family_player_game WHERE family='defense'").fetchall(),[(1,)])

    def test_all_families_publish_without_recalculating_sibling_metrics(self):
        for family in ('offense','defense','combined','other'):
            self.args.family=family
            result=D.build(self.args)
            self.assertEqual(result['status'],'published',result)
        self.assertEqual(set(self.pointer()['families']),{'offense','defense','combined','other'})
        result=self.query()
        self.assertEqual(len(result['metrics']),22)
        self.assertFalse(any(m['gaps']==['FAMILY_PUBLICATION_PENDING'] for m in result['metrics']),result)
        # A new offensive publication cannot overwrite the active defense file.
        defense=self.pointer()['families']['defense']
        self.args.family='offense';D.build(self.args)
        self.assertEqual(self.pointer()['families']['defense'],defense)
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('SELECT COUNT(DISTINCT family) FROM dashboard_family_checkpoint').fetchone()[0],4)

    def test_older_family_reader_retains_known_products_while_new_products_wait(self):
        D.build(self.args);self.args.family='defense';D.build(self.args)
        baseline={row['metricId']:row for row in self.query()['metrics']}
        reader=D.SOURCE._reader;paired=reader.paired_dashboard_reader
        new_ids={'recorded-defensive-acts','recorded-defender-breadth'}
        def legacy(state,publication):
            current=paired(state,publication)
            if publication.get('family')!='defense':return current
            catalog=current._metric_suite.catalog()
            old_metrics=SimpleNamespace(**vars(current._metric_suite))
            old_metrics.catalog=lambda:dict(catalog,metrics=[row for row in catalog['metrics'] if row['id'] not in new_ids])
            return SimpleNamespace(**{**vars(current),'_metric_suite':old_metrics})
        with patch.object(reader,'paired_dashboard_reader',side_effect=legacy):
            result={row['metricId']:row for row in self.query()['metrics']}
        self.assertEqual(result['tfs'],baseline['tfs'])
        self.assertEqual(result['resolution-depth'],baseline['resolution-depth'])
        for metric in new_ids:
            self.assertEqual(result[metric]['gaps'],['FAMILY_PUBLICATION_PENDING'])
            self.assertEqual(result[metric]['freshness']['status'],'pending')
            self.assertIsNone(result[metric]['value'])
            self.assertEqual(result[metric]['playerResults'],[])

    def test_damaged_family_snapshot_is_republished_from_prepared_work(self):
        D.build(self.args);old=self.pointer()['families']['offense']
        fixture.Path(old['databasePath']).write_bytes(b'damaged snapshot')
        self.args.force=False;self.fetched.clear()
        with patch.object(D.METRICS,'materialize_game',side_effect=AssertionError('prepared games must survive')):
            result=D.build(self.args)
        self.assertEqual(result['status'],'published',result)
        self.assertNotEqual(self.pointer()['families']['offense']['buildId'],old['buildId'])
        self.assertEqual(self.fetched,[])
        with D.SOURCE._reader.dashboard_database(self.state,self.pointer()['families']['offense']):pass

    def test_damaged_prior_family_cannot_block_a_partial_roster_replacement(self):
        D.build(self.args);old=self.pointer()['families']['offense']
        fixture.Path(old['databasePath']).write_bytes(b'damaged snapshot')
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value={'status':'withheld'}):
            result=D.build(self.args)
        self.assertEqual(result['status'],'published',result)
        with D.SOURCE._reader.dashboard_database(self.state,self.pointer()['families']['offense']):pass

    def test_known_roster_with_pending_pa_credit_retains_players_until_refresh(self):
        D.build(self.args);old=self.pointer()['families']['offense']
        before=next(m for m in self.query()['metrics'] if m['metricId']=='empty-game-rate')
        self.assertTrue(before['playerPopulationComplete'])
        self.assertEqual(len(before['playerResults']),1)
        self.fetched.clear()
        with patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=lambda adapter,state,promotion,family:
                PROOF if family=='scoring-run' else {'status':'withheld'}), \
             patch.object(D.METRICS,'materialize_game',side_effect=AssertionError('missing participation must wait before scoring')), \
             patch.object(D.PLAYER_RANGES,'prepare_family',side_effect=AssertionError('missing participation must wait before player preparation')):
            pending=D.build(self.args)
        self.assertEqual(pending['status'],'waiting-for-source',pending)
        self.assertEqual(pending['phase'],'participation-inputs')
        self.assertEqual(pending['completedGames'],0)
        self.assertEqual(pending['pendingParticipationGames'],self.graphs[:1])
        terminal=self.state/'serving/evidence'/(pending['buildId']+'.json')
        retained_terminal=terminal.read_bytes()
        self.assertEqual(json.loads(retained_terminal),pending)
        self.assertEqual(self.pointer()['families']['offense'],old)
        after=next(m for m in self.query()['metrics'] if m['metricId']=='empty-game-rate')
        self.assertEqual(after['playerResults'],before['playerResults'])
        self.assertEqual(after['freshness']['status'],'retained')
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('SELECT MIN(roster_complete) FROM dashboard_player_game').fetchone()[0],1)
            self.assertEqual(db.execute("SELECT DISTINCT reason FROM dashboard_player_metric "
                "WHERE metric_id='empty-game-rate'").fetchall(),[(None,)])
        ready=D.build(self.args)
        self.assertEqual(ready['status'],'published',ready)
        self.assertEqual(terminal.read_bytes(),retained_terminal)
        replay=D.module(D.ROOT/'sources/mlb-game/nifi/prepare-quarantine-replay.py','family_terminal_replay')
        self.assertTrue(replay.serving_build_ready(self.state,pending['buildId']))
        self.assertNotEqual(self.pointer()['families']['offense']['buildId'],old['buildId'])
        self.assertEqual(self.fetched,[])  # Proof refresh reuses the prepared RDF answers.
        restored=next(m for m in self.query()['metrics'] if m['metricId']=='empty-game-rate')
        self.assertEqual(restored['playerResults'],before['playerResults'])
        self.assertEqual(restored['freshness']['status'],'published')

    def test_player_check_completion_prioritizes_only_the_current_eligibility_gap(self):
        owner=D.module(D.ROOT/'serving/family_build.py','test_player_check_priority')
        published={'offense':dict(buildId='pending-players',sourceSnapshotCapturedAtUtc='2026-10-13T00:47:35Z')}
        remainder=self.state/'serving/dashboard/empty-game-remainder.json'
        remainder.parent.mkdir(parents=True,exist_ok=True)
        remainder.write_text(json.dumps(dict(publicationId='pending-players',families=[
            dict(family='OFFENSIVE_ELIGIBILITY',records=[dict(graph=self.graphs[0])])])),encoding='utf-8')
        receipt=self.state/'pipeline/control/mlb-game/admission-evidence/101.json'
        receipt.parent.mkdir(parents=True,exist_ok=True)
        row=dict(gamePk='101',rosterComplete=True,refreshed=['player-participation'],
            checkedAtUtc='2026-10-13T01:04:18Z')
        receipt.write_text(json.dumps(row),encoding='utf-8')
        self.assertEqual(owner.completed_offense_repair(self.state,published),
            datetime(2026,10,13,1,4,18,tzinfo=timezone.utc))
        for change in (dict(refreshed=['runner-boundary']),dict(rosterComplete=False),
                       dict(checkedAtUtc='2026-10-13T00:00:00Z')):
            receipt.write_text(json.dumps(dict(row,**change)),encoding='utf-8')
            self.assertIsNone(owner.completed_offense_repair(self.state,published))
        receipt.write_text(json.dumps(row),encoding='utf-8')
        published['offense']['buildId']='newer-publication'
        self.assertIsNone(owner.completed_offense_repair(self.state,published))

    def test_completed_empty_game_repair_gets_one_turn_then_rotation_resumes(self):
        owner=D.module(D.ROOT/'serving/family_build.py','test_repair_priority')
        families=['offense','defense','combined','other']
        published={'offense':dict(buildId='offense-before-repair',
            sourceSnapshotCapturedAtUtc='2026-10-12T02:17:55+00:00',familyNotificationKey='old')}
        control=self.args.state_root/'pipeline/control/mlb-game'
        (control/'empty-game-addition').mkdir(parents=True,exist_ok=True)
        plan=dict(publicationId='offense-before-repair',families=[dict(games=[dict(gamePk='101')])])
        (control/'empty-game-repair-plan.json').write_text(json.dumps(plan))
        receipt=control/'empty-game-addition/101.json'
        receipt.write_text(json.dumps(dict(gamePk='101',status='complete',checkedAtUtc='2026-10-12T02:45:28Z')))
        repaired=owner.completed_offense_repair(self.args.state_root,published)
        self.assertEqual(repaired,datetime(2026,10,12,2,45,28,tzinfo=timezone.utc))
        attempts={f:dict(notification='old',attempts=1,attemptedAtUtc=t) for f,t in [
            ('offense','2026-10-12T02:16:01Z'),('defense','2026-10-12T01:41:00Z'),
            ('combined','2026-10-12T01:50:27Z'),('other','2026-10-12T02:07:08Z')]}
        self.assertEqual(owner.choose(families,published,attempts,'new','auto',False,repaired_offense=repaired),'offense')
        attempts['offense']=dict(notification='new',attempts=1,attemptedAtUtc='2026-10-12T03:00:00Z',status='family-failed')
        self.assertEqual(owner.choose(families,published,attempts,'new','auto',False,repaired_offense=repaired),'defense')
        attempts['offense'].update(attempts=3,attemptedAtUtc='2026-10-12T02:20:00Z')
        self.assertEqual(owner.choose(families,published,attempts,'new','auto',False,repaired_offense=repaired),'defense')
        self.assertEqual(owner.choose(families,published,attempts,'new','other',False,repaired_offense=repaired),'other')
        published['offense']['buildId']='newer-offense'
        self.assertIsNone(owner.completed_offense_repair(self.args.state_root,published))
        published['offense']['buildId']='offense-before-repair'
        for status in ('failed','already-present'):
            receipt.write_text(json.dumps(dict(gamePk='101',status=status,checkedAtUtc='2026-10-12T02:45:28Z')))
            self.assertIsNone(owner.completed_offense_repair(self.args.state_root,published))

    def test_new_offensive_reader_gets_one_attempt_without_source_churn_starvation(self):
        owner=D.module(D.ROOT/'serving/family_build.py','test_reader_priority')
        families=['offense','defense','combined','other']
        published={'offense':dict(familyNotificationKey='old',playerCalculationSha256='old-code')}
        attempts={'offense':dict(notification='old',attempts=1,attemptedAtUtc='2026-10-12T19:00:00Z')}
        choose=lambda **kw:owner.choose(families,published,attempts,'changed-source','auto',False,
            offense_implementation='new-code',**kw)
        self.assertEqual(choose(),'offense')
        attempts['offense'].update(playerCalculationSha256='new-code',notification='changed-source',status='failed')
        self.assertEqual(choose(),'defense')
        # Later source notifications do not restore consumed code priority.
        attempts['offense']['notification']='previous-source'
        self.assertEqual(choose(),'defense')
        attempts['offense'].pop('playerCalculationSha256')
        published['offense']['playerCalculationSha256']='new-code'
        self.assertEqual(choose(),'defense')
        published['offense']['playerCalculationSha256']='old-code'
        attempts['offense'].update(notification='changed-source',attempts=3)
        self.assertEqual(choose(),'defense')

    def test_compound_attribution_and_batting_repairs_prioritize_once_without_an_empty_game_plan(self):
        owner=D.module(D.ROOT/'serving/family_build.py','test_rate_repair_priority')
        families=['offense','defense','combined','other']
        published={'offense':dict(buildId='before-rate-repair',
            sourceSnapshotCapturedAtUtc='2026-12-03T15:00:00Z',familyNotificationKey='old')}
        control=self.state/'pipeline/control/mlb-game'
        cases=[('compound-addition',dict(status='complete')),
            ('compound-addition',dict(status='already-complete')),
            ('offensive-attribution-addition',dict(status='complete')),
            ('offensive-attribution-addition',dict(status='already-present')),
            ('batting-witness-recovery',dict(status='complete',playerStatus='admitted',rdfChanged=False)),
            ('admission-evidence',dict(status='refreshed',refreshed=['batting'],battingStatus='admitted')),
            ('admission-evidence',dict(status='current',refreshed=['batting','runner-boundary'],
                existingGraphOutcomes={'batting':'admitted','runner-boundary':'withheld'})),
            ('admission-evidence',dict(status='partial-refreshed',refreshed=['player-participation'],rosterComplete=True))]
        for directory,fields in cases:
            with self.subTest(directory=directory,fields=fields):
                receipt=control/directory/'101.json';receipt.parent.mkdir(parents=True,exist_ok=True)
                row=dict(gamePk='101',checkedAtUtc='2026-12-03T16:00:00Z',**fields)
                receipt.write_text(json.dumps(row),encoding='utf-8')
                repaired=owner.completed_offense_repair(self.state,published)
                self.assertEqual(repaired,datetime(2026,12,3,16,tzinfo=timezone.utc))
                attempts={'offense':dict(notification='old',attempts=1,attemptedAtUtc='2026-12-03T14:00:00Z')}
                self.assertEqual(owner.choose(families,published,attempts,'new','auto',False,repaired_offense=repaired),'offense')
                attempts['offense'].update(notification='new',status='family-failed',attemptedAtUtc='2026-12-03T16:01:00Z')
                self.assertEqual(owner.choose(families,published,attempts,'new','auto',False,repaired_offense=repaired),'defense')
                attempts['offense'].update(attempts=3,attemptedAtUtc='2026-12-03T14:00:00Z')
                self.assertEqual(owner.choose(families,published,attempts,'new','auto',False,repaired_offense=repaired),'defense')
                for change in (dict(status='failed'),dict(gamePk='102'),dict(checkedAtUtc='2026-12-03T14:00:00Z')):
                    receipt.write_text(json.dumps(dict(row,**change)),encoding='utf-8')
                    self.assertIsNone(owner.completed_offense_repair(self.state,published))
                receipt.unlink()
        receipt=control/'batting-witness-recovery/101.json'
        for status in ('withheld','source-unresolved','waiting-for-memory'):
            receipt.write_text(json.dumps(dict(gamePk='101',status=status,playerStatus='withheld',
                checkedAtUtc='2026-12-03T16:00:00Z')),encoding='utf-8')
            self.assertIsNone(owner.completed_offense_repair(self.state,published))
        receipt.unlink()
        receipt=control/'admission-evidence/101.json'
        for fields in (dict(refreshed=['batting'],battingStatus='withheld'),
                       dict(refreshed=['defensive'],existingGraphOutcomes={'defensive':'admitted'}),
                       dict(refreshed=['player-participation'],rosterComplete=False),dict(refreshed=[])):
            receipt.write_text(json.dumps(dict(gamePk='101',status='current',checkedAtUtc='2026-12-03T16:00:00Z',**fields)),encoding='utf-8')
            self.assertIsNone(owner.completed_offense_repair(self.state,published))

    def test_legacy_offensive_values_survive_migration_without_a_graph_read(self):
        del self.args.family
        legacy=D.build(self.args);self.assertEqual(legacy['status'],'published',legacy)
        before={m['metricId']:m for m in self.query()['metrics']}
        self.args.family='offense';self.fetched.clear()
        with patch.object(D.METRICS,'defensive_game_inputs',side_effect=AssertionError('defense dependency')):
            migrated=D.build(self.args)
        self.assertEqual(migrated['status'],'published',migrated)
        self.assertEqual(self.fetched,[])
        families=D.module(D.ROOT/'serving/metric_families.py','test_families')
        for metric in self.query()['metrics']:
            if metric['metricId'] in families.OFFENSE:
                metric.pop('freshness')
                self.assertEqual(metric,before[metric['metricId']])

    def test_waiting_participation_yields_until_inputs_change(self):
        owner=D.module(D.ROOT/'serving/family_build.py','test_waiting_source_priority')
        published={'offense':dict(familyNotificationKey='old')}
        attempts={'offense':dict(status='waiting-for-source',notification='captured',attempts=0)}
        self.assertIsNone(owner.choose(['offense'],published,attempts,'captured','auto',False))
        self.assertEqual(owner.choose(['offense','defense'],published,attempts,'captured','auto',False),'defense')
        self.assertEqual(owner.choose(['offense'],published,attempts,'new-proof','auto',False),'offense')
        self.assertEqual(owner.choose(['offense'],published,attempts,'captured','auto',True),'offense')
        self.assertEqual(owner.choose(['offense'],published,attempts,'captured','offense',False),'offense')
        # Transient snapshot contention leaves no waiting status on the attempt;
        # it still retries even when no new notification has arrived.
        attempts['offense'].pop('status')
        self.assertEqual(owner.choose(['offense'],published,attempts,'captured','auto',False),'offense')

    def test_builder_repair_gets_one_offensive_retry_then_resumes_rotation(self):
        owner=D.module(D.ROOT/'serving/family_build.py','test_builder_repair_priority')
        families=['offense','defense','combined','other']
        published={'offense':dict(familyNotificationKey='old',builderImplementationSha256='broken')}
        attempts={'offense':dict(notification='old',attempts=1,attemptedAtUtc='2026-10-12T20:00:00Z',
            status='failed',builderImplementationSha256='broken')}
        choose=lambda:owner.choose(families,published,attempts,'new','auto',False,builder_implementation='fixed')
        self.assertEqual(choose(),'offense')
        attempts['offense'].update(notification='new',builderImplementationSha256='fixed')
        self.assertEqual(choose(),'defense')
        attempts['offense']['notification']='later-source'
        self.assertEqual(choose(),'defense')

    def test_new_repairs_and_implementations_cannot_restart_offense_priority_mid_rotation(self):
        owner=D.module(D.ROOT/'serving/family_build.py','test_priority_rotation')
        families=['offense','defense','combined','other']
        # Use a real build to record the turn across later process invocations.
        D.build(self.args)
        attempts=D.RELEASE.read(self.state/'serving/dashboard/family-attempts.json')
        published=self.pointer()['families']
        for priority in ('repair','reader','builder'):
            with self.subTest(priority=priority):
                pending=json.loads(json.dumps(attempts))
                for turn,expected in enumerate(('defense','combined','other','offense')):
                    # A different notification and correction arrive on every
                    # tick; failures of siblings must still advance rotation.
                    change=(dict(repaired_offense=datetime.now(timezone.utc)) if priority=='repair' else
                            {('offense_implementation' if priority=='reader' else 'builder_implementation'):str(turn)})
                    chosen=owner.choose(families,published,pending,str(turn),'auto',False,**change)
                    self.assertEqual(chosen,expected)
                    pending[chosen]=dict(notification=str(turn),status='failed',attempts=1,
                        attemptedAtUtc=datetime.now(timezone.utc).isoformat())

    def test_priority_rotation_does_not_wait_for_blocked_siblings(self):
        owner=D.module(D.ROOT/'serving/family_build.py','test_ready_priority_rotation')
        pending={'offense':dict(priorityTurnAtUtc='2026-12-05T12:00:00Z',attemptedAtUtc='2026-12-05T12:00:00Z'),
            'defense':dict(notification='n',status='waiting-for-source',attempts=0),
            'combined':dict(notification='n',status='failed',attempts=3)}
        self.assertEqual(owner.choose(['offense','defense','combined'],{},pending,'n','auto',False,
            builder_implementation='new'),'offense')

    def test_recorded_defense_reuse_never_overrides_current_failure_or_enters_combined(self):
        D.build(self.args)
        recorded=dict(PROOF,status='withheld',populationComplete=False,selectedActCount=0,contactPlayCount=0,
            implementationSha256='original',issues=[dict(code='INCOMPLETE_DEFENSIVE_POPULATION')],
            recordedInventoryReuse=dict(scope='recorded-defensive-inventory'))
        absent=dict(status='withheld',issues=[dict(code='DEFENSIVE_PROOF_MISSING_OR_STALE')])
        failure=dict(status='withheld',issues=[dict(code='SOURCE_GRAPH_CONFORMANCE')])
        for family,proof,reuse in (('defense',absent,True),('defense',failure,False),('combined',absent,False)):
            self.args.family=family
            with self.subTest(family=family,proof=proof), \
                 patch.object(D.ADMISSION_EVIDENCE,'load',side_effect=lambda adapter,state,promotion,kind:
                    proof if kind=='defensive' else PROOF), \
                 patch.object(D.ADMISSION_EVIDENCE,'recorded_defensive_proof',return_value=recorded) as retained:
                result=D.build(self.args)
                self.assertEqual(result['status'],'published',result)
                self.assertEqual(retained.called,reuse)
                with closing(sqlite3.connect(self.working())) as db:
                    stored=json.loads(db.execute('SELECT proof_json FROM metric_suite_defensive_admission').fetchone()[0])
                    self.assertEqual(stored,recorded if reuse else proof)

    def test_player_projection_failure_keeps_previous_publication_and_resumes_checkpoint(self):
        D.build(self.args);self.args.family='defense';D.build(self.args)
        old=self.pointer()['families']['defense']
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value=dict(PROOF,proofSha256='updated-proof')):
            with patch.object(D.METRICS,'defensive_players',side_effect=ValueError('projection interrupted')):
                failed=D.build(self.args)
            self.assertEqual(failed['status'],'family-failed',failed)
            self.assertEqual(self.pointer()['families']['defense'],old)
            with patch.object(D.METRICS,'defensive_game_inputs',side_effect=AssertionError('repeated committed game')):
                resumed=D.build(self.args)
            self.assertEqual(resumed['status'],'published',resumed)
            self.assertEqual(resumed['changedGames'],0)
        # New defense never rewrites the existing offensive SQL participation.
        offense=next(m for m in self.query()['metrics'] if m['metricId']=='tfs')
        self.assertEqual(offense['playerResults'][0]['value'],D.METRICS.exact(D.METRICS.Fraction(1,4)))

    def test_eg6_reuses_unchanged_graph_answers_with_their_original_query_provenance(self):
        query=D.METRICS.evidence_query
        with patch.object(D.METRICS,'evidence_query',side_effect=lambda graphs:query(graphs,prior_empty_game=True)):
            self.assertEqual(D.build(self.args)['status'],'published')
        with closing(sqlite3.connect(self.working())) as db:
            before=db.execute('SELECT query_sha256 FROM dashboard_evidence_checkpoint').fetchall()
        self.fetched.clear()
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value=dict(PROOF,proofSha256='eg6-proof')):
            self.assertEqual(D.build(self.args)['status'],'published')
        self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('SELECT query_sha256 FROM dashboard_evidence_checkpoint').fetchall(),before)
        self.snapshot['inventory']['games']['101']['authoritativeRdfSha256']='c'*64
        self.assertEqual(D.build(self.args)['status'],'published')
        self.assertTrue(self.fetched)  # A targeted graph addition always requires a new answer.

    def test_eg6_refreshes_ambiguous_actors_interference_and_compound_results(self):
        owner=D.module(D.ROOT/'serving/family_build.py','eg6_retained_answers')
        graph='https://w3id.org/baseball/graph/game/1';m=D.METRICS;base='https://baseballontology.org/'
        old=D.digest(m.evidence_query([graph],prior_empty_game=True));current=D.digest(m.evidence_query([graph]))
        row=dict(kind='plate_appearance',entity='pa',player='player',paResultType=base+'SingleProcess')
        variants=[[row],[row,dict(row,player='replacement')],[dict(row,paResultType=base+'InterferenceProcess')],
            [dict(row,paResultType=base+'SacrificeFlyProcess'),dict(row,paResultType=base+'DoublePlayProcess')]]
        for index,rows in enumerate(variants):
            with closing(sqlite3.connect(':memory:')) as db:
                db.execute('CREATE TABLE dashboard_evidence_checkpoint (graph_iri,rdf_sha256,query_sha256,row_count)')
                db.execute('CREATE TABLE metric_suite_evidence (graph_iri,binding_sha256,binding_json)')
                db.execute('INSERT INTO dashboard_evidence_checkpoint VALUES (?,?,?,?)',(graph,'rdf',old,len(rows)))
                for item in rows:
                    text=m._json(item);db.execute('INSERT INTO metric_suite_evidence VALUES (?,?,?)',(graph,m._hash(text),text))
                result=owner.retained_rows(D,db,graph,dict(authoritativeRdfSha256='rdf'),None,current,None)
                self.assertEqual(result is not None,index==0)

    def test_c4_query_extension_preserves_unaffected_family_answers_and_their_provenance(self):
        owner=D.module(D.ROOT/'serving/family_build.py','c4_retained_answers')
        graph=self.graphs[0];m=D.METRICS
        old=D.digest(m.evidence_query([graph],prior_placement=True))
        current=D.digest(m.evidence_query([graph]))
        self.assertNotEqual(old,current)
        row=dict(kind='batted_play',graph=graph,entity='play',defensiveAct='catch',defensiveAgent='fielder')
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE dashboard_evidence_checkpoint (graph_iri,rdf_sha256,query_sha256,row_count)')
            db.execute('CREATE TABLE metric_suite_evidence (graph_iri,binding_sha256,binding_json)')
            db.execute('INSERT INTO dashboard_evidence_checkpoint VALUES (?,?,?,?)',(graph,'rdf',old,1))
            text=m._json(row);db.execute('INSERT INTO metric_suite_evidence VALUES (?,?,?)',(graph,m._hash(text),text))
            for family in ('defense','other','offense','combined'):
                result=owner.retained_rows(D,db,graph,dict(authoritativeRdfSha256='rdf'),None,current,None,family=family)
                self.assertEqual(result,[row] if family in {'defense','other'} else None)
            self.assertEqual(db.execute('SELECT query_sha256 FROM dashboard_evidence_checkpoint').fetchone(),(old,))
            self.assertIsNone(owner.retained_rows(D,db,graph,dict(authoritativeRdfSha256='changed'),None,current,None,family='defense'))

    def test_review_subject_extension_refreshes_only_its_family(self):
        owner=D.module(D.ROOT/'serving/family_build.py','review_subject_retained_answers')
        graph=self.graphs[0];m=D.METRICS
        current=D.digest(m.evidence_query([graph]))
        row=dict(kind='plate_appearance',entity='pa',player='batter',paResultType='https://baseballontology.org/SingleProcess')
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE dashboard_evidence_checkpoint (graph_iri,rdf_sha256,query_sha256,row_count)')
            db.execute('CREATE TABLE metric_suite_evidence (graph_iri,binding_sha256,binding_json)')
            text=m._json(row);db.execute('INSERT INTO metric_suite_evidence VALUES (?,?,?)',(graph,m._hash(text),text))
            for prior_empty in (False,True):
                for prior_placement,prior_review_subject in ((False,False),(False,True),(True,False),(True,True)):
                    old=D.digest(m.evidence_query([graph],prior_empty_game=prior_empty,
                        prior_placement=prior_placement,prior_review_subject=prior_review_subject,prior_review_overturn=True))
                    self.assertNotEqual(old,current)
                    db.execute('DELETE FROM dashboard_evidence_checkpoint')
                    db.execute('INSERT INTO dashboard_evidence_checkpoint VALUES (?,?,?,?)',(graph,'rdf',old,1))
                    for family in ('offense','defense','combined','other'):
                        with self.subTest(family=family,empty=prior_empty,placement=prior_placement,subject=prior_review_subject):
                            result=owner.retained_rows(D,db,graph,dict(authoritativeRdfSha256='rdf'),None,
                                current,None,family=family)
                            # The review fix cannot waive the older placement boundary.
                            permitted=family=='defense' or (family in {'offense','combined'} and not prior_placement)
                            self.assertEqual(result,[row] if permitted else None)
                    self.assertEqual(db.execute('SELECT query_sha256 FROM dashboard_evidence_checkpoint').fetchone(),(old,))
                    self.assertIsNone(owner.retained_rows(D,db,graph,dict(authoritativeRdfSha256='changed'),None,
                        current,None,family='defense'))

    def test_c4_no_placement_reuses_offense_answers_with_original_query_provenance(self):
        query=D.METRICS.evidence_query
        with patch.object(D.METRICS,'evidence_query',side_effect=lambda graphs:query(graphs,prior_placement=True)):
            self.assertEqual(D.build(self.args)['status'],'published')
        with closing(sqlite3.connect(self.working())) as db:
            before=db.execute('SELECT query_sha256 FROM dashboard_evidence_checkpoint').fetchall()
        promotion=self.snapshot['inventory']['games']['101']
        proof=dict(PROOF,gamePk='101',graph=self.graphs[0],authoritativeRdfSha256=promotion['authoritativeRdfSha256'],
                   sourceSha256='source',sourceCensusSha256='census',proofSha256='checked-no-placement')
        source=dict(gamePk='101',sourceSha256='source',status='reconciled',issues=[],histories=[dict(iri='history')])
        self.fetched.clear()
        with patch.object(D.ADMISSION_EVIDENCE,'load',return_value=proof), \
             patch.object(D.ADMISSION_EVIDENCE.PLAYER_PARTICIPATION.PA,'retained_source',
                          return_value=(source,dict(sha256='census'))) as retained:
            self.assertEqual(D.build(self.args)['status'],'published')
        self.assertTrue(retained.called)
        self.assertEqual(self.fetched,[])
        with closing(sqlite3.connect(self.working())) as db:
            self.assertEqual(db.execute('SELECT query_sha256 FROM dashboard_evidence_checkpoint').fetchall(),before)

    def test_c4_no_placement_requires_exact_complete_admitted_history(self):
        owner=D.module(D.ROOT/'serving/family_build.py','c4_admitted_history_answers')
        graph=self.graphs[0];m=D.METRICS
        promotion=dict(gamePk='101',authoritativeGraph=graph,authoritativeRdfSha256='rdf')
        proof=dict(status='admitted',sourceReconciled=True,graphConforms=True,gamePk='101',graph=graph,
                   authoritativeRdfSha256='rdf',sourceSha256='source',sourceCensusSha256='census')
        source=dict(gamePk='101',sourceSha256='source',status='reconciled',issues=[],histories=[dict(iri='history')])
        witness=dict(sha256='census')
        row=dict(kind='plate_appearance',entity='pa',player='batter',paResultType='https://baseballontology.org/SingleProcess')
        cases=[('complete',proof,source,witness,True),
            ('placement',proof,dict(source,histories=[dict(placement={'judgmentIri':'placement'})]),witness,False),
            ('withheld',dict(proof,status='withheld'),source,witness,False),
            ('unreconciled',dict(proof,sourceReconciled=False),source,witness,False),
            ('nonconforming',dict(proof,graphConforms=False),source,witness,False),
            ('changed graph',dict(proof,authoritativeRdfSha256='other'),source,witness,False),
            ('newer census',proof,source,dict(sha256='other'),False),
            ('other source',proof,dict(source,sourceSha256='other'),witness,False),
            ('missing histories',proof,{k:v for k,v in source.items() if k!='histories'},witness,False),
            ('partial census',proof,dict(source,status='withheld',issues=[dict(code='SOURCE_RECONCILIATION')]),witness,False),
            ('no proof',None,source,witness,False)]
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE dashboard_evidence_checkpoint (graph_iri,rdf_sha256,query_sha256,row_count)')
            db.execute('CREATE TABLE metric_suite_evidence (graph_iri,binding_sha256,binding_json)')
            text=m._json(row);db.execute('INSERT INTO metric_suite_evidence VALUES (?,?,?)',(graph,m._hash(text),text))
            for prior_empty in (False,True):
                old=D.digest(m.evidence_query([graph],prior_empty_game=prior_empty,prior_placement=True))
                db.execute('DELETE FROM dashboard_evidence_checkpoint')
                db.execute('INSERT INTO dashboard_evidence_checkpoint VALUES (?,?,?,?)',(graph,'rdf',old,1))
                for family in ('offense','combined'):
                    for label,admitted,census,receipt,expected in cases:
                        with self.subTest(family=family,case=label,prior_empty=prior_empty), \
                             patch.object(D.ADMISSION_EVIDENCE.PLAYER_PARTICIPATION.PA,'retained_source',return_value=(census,receipt)):
                            result=owner.retained_rows(D,db,graph,promotion,None,D.digest(m.evidence_query([graph])),None,
                                family=family,state=self.state,admissions=dict(runner_boundary_admission=admitted))
                            self.assertEqual(result,[row] if expected else None)
                self.assertEqual(db.execute('SELECT query_sha256 FROM dashboard_evidence_checkpoint').fetchone(),(old,))


if __name__=='__main__':unittest.main()
