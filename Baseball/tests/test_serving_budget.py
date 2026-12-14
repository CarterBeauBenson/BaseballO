"""Resource contention defers work without killing workers or losing requests."""
import importlib.util
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('serving_budget',ROOT/'scripts/infra/serving-budget.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)


class ServingBudget(unittest.TestCase):
    def test_overview_uses_pinned_reader_and_isolated_family_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            state=Path(directory)
            pointer=state/'serving/dashboard-current.json'
            pointer.parent.mkdir()
            pointer.write_text('{}')
            baseline=pointer.stat().st_mtime_ns
            calls=[]
            def run(command,**options):
                if command[0]=='powershell.exe':
                    return subprocess.CompletedProcess(command,0,json.dumps(dict(
                        node='pinned-node',python='pinned-python',pythonVersion='pinned-version')))
                if command[0]=='pinned-node':
                    calls.append('overview')
                    self.assertEqual(command[-2:],['--state-root',str(state)])
                    self.assertEqual(options['env']['BASEBALLO_PYTHON'],'pinned-python')
                    self.assertGreater(options['timeout'],0)
                    code=1 if calls==['overview'] else 0
                    return subprocess.CompletedProcess(command,code,'{}','failed first preparation' if code else '')
                self.assertIn('materialize-dashboard.py',command[2])
                calls.append('family')
                os.utime(pointer,ns=(baseline,baseline+1000000000))
                return subprocess.CompletedProcess(command,0)
            with patch.object(B.PROCESS,'available_memory',return_value=2*1024**3), \
                    patch.object(B.subprocess,'run',side_effect=run),patch('builtins.print') as output:
                args=['--kind','dashboard','--state-root',str(state)]
                self.assertEqual(B.main(args),0)
                self.assertEqual(calls,['overview','family','overview'])
                self.assertIn('overview-preparation-failed',output.call_args_list[0].args[0])
                self.assertEqual(B.main(args+['--overview-only']),0)
                self.assertEqual(calls,['overview','family','overview','overview'])
                self.assertEqual(output.call_args.args,('{}',))
                calls.clear()
                for option in ('--no-promote','--max-games=1'):
                    self.assertEqual(B.main(args+[option]),0)
                self.assertEqual(calls,['family','family'])

    def test_participation_wait_hands_off_without_an_active_rdf_repair_request(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);progress=state/'serving/dashboard/progress.json'
            progress.parent.mkdir(parents=True)
            original=json.dumps(dict(status='waiting-for-source',updatedAtUtc='2026-12-05T16:39:15Z',
                pendingParticipationGames=['https://w3id.org/baseball/graph/game/822703']))
            progress.write_text(original)
            for kind in ('dashboard','report'):
                self.assertTrue(B.upstream_repair_priority(state,kind,now=datetime(2026,12,5,16,40,tzinfo=timezone.utc)))
                self.assertFalse(B.upstream_repair_priority(state,kind,now=datetime(2026,12,5,16,50,tzinfo=timezone.utc)))
            self.assertEqual(progress.read_text(),original)
            progress.write_text(json.dumps(dict(status='running',updatedAtUtc='2026-12-05T16:39:15Z')))
            self.assertFalse(B.upstream_repair_priority(state,'dashboard',now=datetime(2026,12,5,16,40,tzinfo=timezone.utc)))

    def test_dashboard_publishes_between_repairs_without_releasing_report_priority(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game';control.mkdir(parents=True)
            request=control/'repair-priority.json';report=control/'repair-status.json'
            original=json.dumps(dict(enabled=True,requestedAtUtc='2026-10-08T10:00:00Z'))
            request.write_text(original)
            report.write_text(json.dumps(dict(recordedWorkClear=False,checkedAtUtc='2026-10-08T10:01:00Z')))
            early=datetime(2026,10,8,10,9,tzinfo=timezone.utc)
            later=datetime(2026,10,8,10,10,tzinfo=timezone.utc)
            self.assertTrue(B.upstream_repair_priority(state,'dashboard',now=early))
            self.assertFalse(B.upstream_repair_priority(state,'dashboard',now=later))
            self.assertTrue(B.upstream_repair_priority(state,'report',now=later))
            self.assertEqual(request.read_text(),original)
            pointer=state/'serving/dashboard-current.json';pointer.parent.mkdir()
            pointer.write_text(json.dumps(dict(promotedAtUtc='2026-10-08T10:09:00Z')))
            self.assertTrue(B.upstream_repair_priority(state,'dashboard',now=later))
            pointer.write_text(json.dumps(dict(promotedAtUtc='2026-10-08T10:00:00Z',families={
                'offense':dict(promotedAtUtc='2026-10-08T10:00:00Z'),
                'other':dict(promotedAtUtc='2026-10-08T10:09:00Z')})))
            self.assertTrue(B.upstream_repair_priority(state,'dashboard',now=later))
            self.assertFalse(B.upstream_repair_priority(state,'dashboard',
                now=datetime(2026,10,8,10,19,tzinfo=timezone.utc)))
            self.assertEqual(request.read_text(),original)

    def test_unpublished_build_gives_repairs_a_bounded_handoff_window(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game';control.mkdir(parents=True)
            (control/'repair-priority.json').write_text(json.dumps(dict(enabled=True,requestedAtUtc='2026-12-03T10:00:00Z')))
            (control/'repair-status.json').write_text(json.dumps(dict(recordedWorkClear=False,checkedAtUtc='2026-12-03T18:40:00Z')))
            progress=state/'serving/dashboard/progress.json';progress.parent.mkdir(parents=True)
            for status in ('waiting-for-source','failed','unchanged'):
                with self.subTest(status=status):
                    original=json.dumps(dict(status=status,updatedAtUtc='2026-12-03T18:40:00Z'))
                    progress.write_text(original)
                    self.assertTrue(B.upstream_repair_priority(state,'dashboard',now=datetime(2026,12,3,18,41,tzinfo=timezone.utc)))
                    self.assertFalse(B.upstream_repair_priority(state,'dashboard',now=datetime(2026,12,3,18,50,tzinfo=timezone.utc)))
                    self.assertEqual(progress.read_text(),original)

    def test_short_contention_hands_off_and_persistent_contention_stays_bounded(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(B.PROCESS,'available_memory',return_value=2*1024**3):
            attempts=[];clock=[0.0]
            @contextmanager
            def briefly_busy(path):
                attempts.append(path)
                if len(attempts)<3:raise BlockingIOError('admission sweep still owns slot')
                yield
            with patch.object(B.LOCK,'exclusive',briefly_busy),patch.object(B.time,'monotonic',side_effect=lambda:clock[0]),\
                    patch.object(B.time,'sleep',side_effect=lambda seconds:clock.__setitem__(0,clock[0]+seconds)):
                with B.reserve(Path(temp),'dashboard',wait_seconds=15) as reason:self.assertIsNone(reason)
            self.assertEqual(len(attempts),3);self.assertEqual(clock[0],0.5)
            with patch.object(B.LOCK,'exclusive',side_effect=PermissionError('shared Windows handle')),\
                    patch.object(B.time,'monotonic',side_effect=lambda:clock[0]),\
                    patch.object(B.time,'sleep',side_effect=lambda seconds:clock.__setitem__(0,clock[0]+seconds)):
                with B.reserve(Path(temp),'report',wait_seconds=1) as reason:self.assertEqual(reason,'heavy-worker-busy')
            self.assertEqual(clock[0],1.5)

    def test_existing_nifi_dashboard_entrypoint_defers_before_loading_a_build(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);progress=state/'serving/builds/prior.progress.json'
            progress.parent.mkdir(parents=True)
            progress.write_text(json.dumps(dict(status='running',processId=os.getpid())))
            env=dict(os.environ);env.pop('BASEBALLO_SERVING_BUDGET_HELD',None)
            result=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/pipeline/materialize-dashboard.py'),
                '--state-root',str(state)],env=env,capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout),dict(status='deferred',reason='existing-serving-worker'))
            self.assertFalse((state/'serving/dashboard/progress.json').exists())

    def test_shared_lease_without_dashboard_priority_and_exception_release(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(B.PROCESS,'available_memory',return_value=2*1024**3):
            state=Path(temp);lock=state/'pipeline/work/mlb-game-locks/targeted-repair-budget.lock'
            with B.LOCK.exclusive(lock), B.reserve(state,'dashboard') as reason:
                self.assertEqual(reason,'heavy-worker-busy')
            with B.reserve(state,'report') as reason:self.assertIsNone(reason)
            with self.assertRaisesRegex(RuntimeError,'worker failed'):
                with B.reserve(state,'dashboard') as reason:
                    self.assertIsNone(reason);raise RuntimeError('worker failed')
            with B.reserve(state,'report') as reason:self.assertIsNone(reason)

    def test_requested_upstream_phase_defers_both_builds_then_releases_once(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(B.PROCESS,'available_memory',return_value=2*1024**3):
            state=Path(temp);control=state/'pipeline/control/mlb-game';control.mkdir(parents=True)
            request=control/'repair-priority.json';report=control/'repair-status.json'
            request.write_text(json.dumps(dict(enabled=True,requestedAtUtc='2026-10-04T23:00:00.3055604Z')))
            for kind in ('dashboard','report'):
                with B.reserve(state,kind) as reason:self.assertEqual(reason,'upstream-repairs-first')
            # A clear report predating this request cannot release the phase.
            report.write_text(json.dumps(dict(recordedWorkClear=True,checkedAtUtc='2026-10-04T22:00:00Z')))
            with B.reserve(state,'dashboard') as reason:self.assertEqual(reason,'upstream-repairs-first')
            report.write_text(json.dumps(dict(recordedWorkClear=False,checkedAtUtc='2026-10-04T23:01:00Z')))
            with B.reserve(state,'report') as reason:self.assertEqual(reason,'upstream-repairs-first')
            report.write_text(json.dumps(dict(recordedWorkClear=True,checkedAtUtc='2026-10-04T23:02:00Z')))
            with B.reserve(state,'report') as reason:self.assertIsNone(reason)
            self.assertFalse(json.loads(request.read_text())['enabled'])
            report.write_text(json.dumps(dict(recordedWorkClear=False,checkedAtUtc='2026-10-05T00:00:00Z')))
            with B.reserve(state,'dashboard') as reason:self.assertIsNone(reason)

    def test_canonical_build_entrypoints_honor_upstream_phase_before_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);control=state/'pipeline/control/mlb-game';control.mkdir(parents=True)
            (control/'repair-priority.json').write_text(json.dumps(dict(enabled=True,requestedAtUtc='2026-10-04T23:00:00Z')))
            env=dict(os.environ);env.pop('BASEBALLO_SERVING_BUDGET_HELD',None)
            for script in ('materialize-dashboard.py','materialize-serving-layer.py'):
                result=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/pipeline'/script),
                    '--state-root',str(state)],env=env,capture_output=True,text=True,timeout=15)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(json.loads(result.stdout),dict(status='deferred',reason='upstream-repairs-first'))
            self.assertFalse((state/'serving/releases').exists())

    def test_existing_worker_and_memory_limit_preserve_progress(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);progress=state/'serving/builds/prior.progress.json'
            progress.parent.mkdir(parents=True)
            original=json.dumps(dict(status='running',processId=os.getpid()))
            progress.write_text(original)
            with B.reserve(state,'dashboard') as reason:self.assertEqual(reason,'existing-serving-worker')
            self.assertEqual(progress.read_text(),original)
            progress.write_text(json.dumps(dict(status='published')))
            with patch.object(B.PROCESS,'available_memory',return_value=500*1024**2):
                with B.reserve(state,'dashboard') as reason:self.assertEqual(reason,'waiting-for-memory')
            # Even an unexpired ticket from old code cannot favor SQL.
            ticket=state/'serving/dashboard-budget-request.json'
            ticket.write_text(json.dumps(dict(expiresAt=time.time()+120)))
            with patch.object(B.PROCESS,'available_memory',return_value=2*1024**3):
                with B.reserve(state,'report') as reason:self.assertIsNone(reason)


if __name__=='__main__':unittest.main()
