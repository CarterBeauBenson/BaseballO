"""Release isolation, exact legacy pairing and atomic reader/database selection."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('serving_release',ROOT/'scripts/pipeline/serving_release.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
spec=importlib.util.spec_from_file_location('build_guard',ROOT/'scripts/pipeline/serving_build_guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)

QUERY='''import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def load_object(path):return json.loads(Path(path).read_text())
def main():
 state=Path(sys.argv[sys.argv.index('--state-root')+1])
 pointer=load_object(state/'serving/current.json')
 print(json.dumps(dict(build=pointer['buildId'],code=(ROOT/'serving/value.txt').read_text())))
 return 0
'''


class AtomicPublication(unittest.TestCase):
    def test_denied_temporary_creation_fails_once_and_preserves_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'current.json';R.atomic(path,{'build':'old'})
            original_open=Path.open;attempts=[]
            def denied_temporary(candidate,mode='r',*args,**kwargs):
                if mode=='xb':
                    attempts.append(candidate)
                    raise PermissionError('Effective directory ACL denies creation')
                return original_open(candidate,mode,*args,**kwargs)
            with patch.object(Path,'open',denied_temporary):
                with self.assertRaises(PermissionError):R.atomic(path,{'build':'new'})
            self.assertEqual(len(attempts),1)
            self.assertEqual(R.read(path),{'build':'old'})
            self.assertEqual(list(Path(directory).iterdir()),[path])

    def test_transient_windows_reader_preserves_old_pointer_until_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'current.json';R.atomic(path,{'build':'old'})
            replace=R.os.replace;calls=[]
            def sharing_then_replace(source,target):
                calls.append(target)
                self.assertEqual(R.read(path),{'build':'old'})
                if len(calls)==1:
                    error=PermissionError('brief reader');error.winerror=5;raise error
                return replace(source,target)
            with patch.object(R.os,'replace',side_effect=sharing_then_replace),patch.object(R.time,'sleep'):
                R.atomic(path,{'build':'new'})
            self.assertEqual(R.read(path),{'build':'new'})
            self.assertEqual(len(calls),2)

    def test_persistent_sharing_failure_is_bounded_and_keeps_old_pointer(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'current.json';R.atomic(path,{'build':'old'})
            error=PermissionError('persistent reader');error.winerror=32
            with patch.object(R.os,'replace',side_effect=error) as replace,patch.object(R.time,'sleep'):
                with self.assertRaises(PermissionError):R.atomic(path,{'build':'new'})
            self.assertEqual(replace.call_count,6)
            self.assertEqual(R.read(path),{'build':'old'})
            self.assertEqual(list(Path(directory).iterdir()),[path])


class ServingRelease(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='baseballo-release-test-')
        self.addCleanup(self.tmp.cleanup)
        self.repo=Path(self.tmp.name)/'repo';self.repo.mkdir();self.state=Path(self.tmp.name)/'state'
        self.root=self.repo/'Baseball';self.pipeline=self.root/'scripts/pipeline';self.pipeline.mkdir(parents=True)
        (self.root/'serving').mkdir();(self.root/'serving/value.txt').write_text('version-one')
        (self.pipeline/'query-serving-layer.py').write_text(QUERY,newline='\n')
        (self.pipeline/'materialize-serving-layer.py').write_text('# original materializer\n',newline='\n')
        (self.pipeline/'serving_release.py').write_bytes(Path(R.__file__).read_bytes())
        self.command('init','-q');self.command('config','user.name','Release Fixture')
        self.command('config','user.email','fixture@example.invalid')
        self.commit()

    def command(self,*args):return subprocess.check_output(['git','-C',str(self.repo),*args],stderr=subprocess.PIPE)
    def commit(self):
        self.command('add','Baseball');self.command('commit','-qm','fixture')
    def capture(self):return R.capture(self.repo,self.state)
    def pointer(self,descriptor,build='one'):
        p=dict(artifactType='baseball-analytical-serving-pointer',contractVersion=5,buildId=build,runtimeRelease=descriptor)
        R.atomic(self.state/'serving/current.json',p);return p

    def test_committed_snapshot_survives_edits_and_new_commits(self):
        first=self.capture();root=R.verify_release(self.state,first)
        (self.root/'serving/value.txt').write_text('dirty-worktree')
        self.assertEqual(self.capture(),first)
        self.assertEqual((root/'serving/value.txt').read_text(),'version-one')
        self.commit();second=self.capture()
        self.assertNotEqual(first,second)
        self.assertEqual((R.verify_release(self.state,first)/'serving/value.txt').read_text(),'version-one')

    def test_runtime_caches_do_not_replace_one_another(self):
        release=self.capture();root=R.verify_release(self.state,release)
        value=root/'serving/value.txt';read_bytes=Path.read_bytes;reads=[]
        def tracked(path):
            if path==value:reads.append(sys.implementation.cache_tag)
            return read_bytes(path)
        with patch.object(Path,'read_bytes',tracked):
            for runtime in ('fixture-310','fixture-313','fixture-310','fixture-313'):
                with patch.object(sys.implementation,'cache_tag',runtime):
                    self.assertEqual(R.verify_release(self.state,release),root)
        self.assertEqual(reads,['fixture-310','fixture-313'])
        value.write_text('corrupted-after-caching')
        for runtime in ('fixture-310','fixture-313'):
            with patch.object(sys.implementation,'cache_tag',runtime):
                with self.assertRaisesRegex(ValueError,'file changed'):
                    R.verify_release(self.state,release)

    def test_warm_receipt_detects_same_size_timestamp_preserving_file_replacement(self):
        descriptor=self.capture()
        root=R.verify_release(self.state,descriptor)
        path=root/'serving/value.txt'
        original=path.stat()
        replacement=self.state/'replacement'
        replacement.write_bytes(b'x'*original.st_size)
        os.utime(replacement,ns=(original.st_atime_ns,original.st_mtime_ns))
        replacement.replace(path)
        with self.assertRaisesRegex(ValueError,'file changed'):
            R.verify_release(self.state,descriptor)

    def test_release_directory_link_cannot_redirect_a_verified_tree(self):
        descriptor=self.capture()
        root=R.verify_release(self.state,descriptor)
        external=self.state/'moved-tree'
        root.rename(external)
        if os.name=='nt':
            import _winapi
            _winapi.CreateJunction(str(external),str(root))
        else:
            root.symlink_to(external,target_is_directory=True)
        with self.assertRaisesRegex(ValueError,'escaped'):
            R.verify_release(self.state,descriptor)

    def test_reader_deploy_keeps_database_and_pending_input_signal(self):
        builder='''from contextlib import contextmanager
from types import SimpleNamespace
@contextmanager
def writer_lock(path): yield
@contextmanager
def database(state,pointer):
 if pointer.get('invalid'): raise ValueError('Invalid published database')
 yield
SOURCE=SimpleNamespace(_reader=SimpleNamespace(dashboard_database=database))
'''
        (self.pipeline/'materialize-dashboard.py').write_text(builder,newline='\n')
        self.commit();first=self.capture()
        path=self.state/'serving/dashboard-current.json'
        pointer=dict(buildId='sql-one',databaseSha256='unchanged',notificationKey='pending-old-inputs',
                     runtimeRelease=first,promotedAtUtc='original-data-publication')
        R.atomic(path,pointer)
        (self.pipeline/'query-serving-layer.py').write_text(QUERY+'\n# reader fix\n',newline='\n')
        self.commit();second=self.capture();root=R.verify_release(self.state,second)
        self.assertTrue(R.refresh_dashboard_reader(self.state,root,second))
        updated=R.read(path)
        self.assertEqual(updated['runtimeRelease'],second)
        self.assertEqual(updated['dataRuntimeRelease'],first)
        for key in ('buildId','databaseSha256','notificationKey','promotedAtUtc'):
            self.assertEqual(updated[key],pointer[key])
        self.assertFalse(R.refresh_dashboard_reader(self.state,root,second))
        R.atomic(path,dict(pointer,invalid=True))
        with self.assertRaisesRegex(ValueError,'Invalid published database'):
            R.refresh_dashboard_reader(self.state,root,second)
        self.assertEqual(R.read(path),dict(pointer,invalid=True))

    def test_reader_compatibility_rejects_any_producer_or_schema_change(self):
        previous={'files':{'serving/player_ranges.py':'old','serving/dashboard-schema.sql':'schema',
                           'scripts/pipeline/query-serving-layer.py':'reader-one'}}
        current={'files':dict(previous['files'],**{'scripts/pipeline/query-serving-layer.py':'reader-two',
                                                  'serving/player_range_query.py':'new-reader'})}
        self.assertTrue(R.dashboard_reader_compatible(previous,current))
        for name in ('serving/player_ranges.py','serving/dashboard-schema.sql'):
            changed={'files':dict(current['files'],**{name:'changed'})}
            self.assertFalse(R.dashboard_reader_compatible(previous,changed))

    def test_reader_overlay_keeps_pending_source_and_math_out_of_published_sql(self):
        builder='''from contextlib import contextmanager
from types import SimpleNamespace
@contextmanager
def writer_lock(path):
 if path.with_name('blocked').exists(): raise BlockingIOError('healthy writer')
 yield
@contextmanager
def database(state,pointer):
 if pointer.get('invalid'): raise ValueError('Invalid published database')
 yield
SOURCE=SimpleNamespace(_reader=SimpleNamespace(dashboard_database=database))
'''
        (self.pipeline/'materialize-dashboard.py').write_text(builder,newline='\n')
        source=self.root/'sources/mlb-game/pipeline/batting-admission.py'
        source.parent.mkdir(parents=True);source.write_text('# original source\n')
        math=self.root/'serving/metric_suite.py';math.write_text('# original math\n')
        ranges=self.root/'serving/player_range_query.py';ranges.write_text('# original reader\n')
        self.commit();first=self.capture();base=R.verify_release(self.state,first)
        path=self.state/'serving/dashboard-current.json'
        family=dict(buildId='offense',databaseSha256='sql-hash',runtimeRelease=first)
        pointer=dict(buildId='sql-one',databaseSha256='unchanged',notificationKey='pending-old-inputs',
            runtimeRelease=first,promotedAtUtc='original-data-publication',families={'offense':family})
        R.atomic(path,pointer)
        source.write_text('# changed source\n');math.write_text('# changed math\n')
        (self.root/'serving/value.txt').write_text('version-two')
        ranges.write_text('# updated reader\n')
        (self.pipeline/'query-serving-layer.py').write_text(
            QUERY.replace("dict(build=pointer['buildId']", "dict(reader='updated',build=pointer['buildId']"),newline='\n')
        self.commit();second=self.capture();current=R.verify_release(self.state,second)
        blocked=self.state/'serving/dashboard/blocked';blocked.parent.mkdir(parents=True);blocked.touch()
        releases=set((self.state/'serving/releases').iterdir())
        self.assertFalse(R.refresh_dashboard_reader(self.state,current,second))
        self.assertEqual(R.read(path),pointer)
        self.assertEqual(set((self.state/'serving/releases').iterdir()),releases)
        blocked.unlink()
        self.assertTrue(R.refresh_dashboard_reader(self.state,current,second))
        updated=R.read(path);overlay=R.verify_release(self.state,updated['runtimeRelease'])
        manifest=R.read(overlay.parent/'release.json');original=R.read(base.parent/'release.json')
        self.assertNotEqual(updated['runtimeRelease'],second)
        self.assertEqual(manifest['sourceCommit'],first['sourceCommit'])
        self.assertEqual(manifest['readerOverlay'],dict(baseRuntimeRelease=first,readerRuntimeRelease=second,
            files=sorted(R.DASHBOARD_READERS)))
        for name,digest in original['files'].items():
            if name not in R.DASHBOARD_READERS:self.assertEqual(manifest['files'][name],digest)
        for name in R.DASHBOARD_READERS:
            self.assertEqual((overlay/name).read_bytes(),(current/name).read_bytes())
        for key,value in pointer.items():
            if key!='runtimeRelease':self.assertEqual(updated[key],value)
        self.assertEqual(updated['dataRuntimeRelease'],first)
        self.assertFalse(R.refresh_dashboard_reader(self.state,current,second))
        self.assertEqual(R.read(path),updated)
        out=io.StringIO()
        with patch('sys.stdin',io.StringIO('{"route":"metric-suite"}')),contextlib.redirect_stdout(out):
            self.assertEqual(R.dispatch(self.root,['--state-root',str(self.state)],mode='query'),0)
        self.assertEqual(json.loads(out.getvalue()),dict(reader='updated',build='sql-one',code='version-one'))
        (overlay/'serving/metric_suite.py').write_text('# tampered producer\n')
        with self.assertRaisesRegex(ValueError,'file changed'):
            R.refresh_dashboard_reader(self.state,current,second)
        self.assertEqual(R.read(path),updated)

    def test_build_guard_uses_snapshot_and_still_rejects_snapshot_corruption(self):
        release=self.capture();root=R.verify_release(self.state,release);p=root/'serving/value.txt'
        guard=G.BuildInputGuard(paths={'runtime':p},metric_fingerprint=lambda:R.sha(p.read_bytes()),
                               progress_path=self.state/'progress.json',build_id='fixture')
        guard.check(completed=0,total=2,phase='queries')
        (self.root/'serving/value.txt').write_text('changed-during-build')
        guard.check(completed=1,total=2,phase='queries')
        p.write_text('corrupted-release')
        with self.assertRaises(G.InputsChanged):guard.check(completed=2,total=2,phase='promotion')
        with self.assertRaisesRegex(ValueError,'file changed'):R.verify_release(self.state,release)

    def test_query_uses_published_runtime_even_when_checkout_is_broken(self):
        release=self.capture();self.pointer(release)
        (self.root/'serving/value.txt').write_text('unfinished-calculation')
        (self.pipeline/'query-serving-layer.py').write_text('invalid Python !')
        output=io.StringIO()
        with patch.object(sys,'stdin',io.StringIO('{"route":"explore"}')),contextlib.redirect_stdout(output):code=R.dispatch(self.root,['--state-root',str(self.state)],mode='query')
        self.assertEqual(code,0);self.assertEqual(json.loads(output.getvalue()),dict(build='one',code='version-one'))
        R.verify_release(self.state,release)  # Queries must not add bytecode files.

    def test_build_launcher_runs_committed_entrypoint_with_its_release_identity(self):
        source='''import importlib.util,json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('release',root/'scripts/pipeline/serving_release.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
state=r.state_from_args(__import__('sys').argv[1:])
descriptor=r.own_descriptor(root)
assert r.verify_release(state,descriptor)==root
r.atomic(state/'built.json',dict(code=(root/'serving/value.txt').read_text(),release=descriptor))
'''
        (self.pipeline/'materialize-serving-layer.py').write_text(source,newline='\n');self.commit()
        (self.pipeline/'materialize-serving-layer.py').write_text('raise RuntimeError("moving checkout")')
        (self.root/'serving/value.txt').write_text('unfinished-edit')
        self.assertEqual(R.dispatch(self.root,['--state-root',str(self.state)],mode='build'),0)
        result=R.read(self.state/'built.json')
        self.assertEqual(result['code'],'version-one')
        R.verify_release(self.state,result['release'])

    def test_build_runtime_includes_committed_admission_decisions(self):
        decision=self.root/'archive/design-records/mlb-game-strikeout-double-play'
        decision.mkdir(parents=True)
        (decision/'review.json').write_text('{"status":"accepted"}')
        (decision/'README.md').write_text('Historical documentation')
        (decision/'example.py').write_text('raise RuntimeError("historical code")')
        source='''import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
decision=root/'archive/design-records/mlb-game-strikeout-double-play/review.json'
assert json.loads(decision.read_text())['status']=='accepted'
state=Path(sys.argv[sys.argv.index('--state-root')+1])
(state/'decision-read.json').write_text(decision.read_text())
'''
        (self.pipeline/'materialize-serving-layer.py').write_text(source,newline='\n')
        self.commit()
        (decision/'review.json').write_text('{"status":"uncommitted-change"}')
        self.assertEqual(R.dispatch(self.root,['--state-root',str(self.state)],mode='build'),0)
        self.assertEqual(R.read(self.state/'decision-read.json'),{'status':'accepted'})
        released=R.verify_release(self.state,self.capture())/'archive/design-records/mlb-game-strikeout-double-play'
        self.assertFalse((released/'README.md').exists())
        self.assertFalse((released/'example.py').exists())

    def test_promotion_during_request_keeps_original_code_database_pair(self):
        first=self.capture();old=self.pointer(first)
        (self.root/'serving/value.txt').write_text('version-two');self.commit();second=self.capture()
        resolve=R.resolve_pointer_release
        def promote_after_read(state,pointer):
            root=resolve(state,pointer);self.pointer(second,'two');return root
        output=io.StringIO()
        with patch.object(sys,'stdin',io.StringIO('{"route":"explore"}')),patch.object(R,'resolve_pointer_release',side_effect=promote_after_read),contextlib.redirect_stdout(output):
            self.assertEqual(R.dispatch(self.root,['--state-root',str(self.state)],mode='query'),0)
        self.assertEqual(json.loads(output.getvalue()),dict(build='one',code='version-one'))
        self.assertEqual(R.read(self.state/'serving/current.json')['buildId'],'two')

    def test_corrupt_extra_file_manifest_and_path_escape_fail_closed(self):
        descriptor=self.capture();root=R.verify_release(self.state,descriptor)
        for bad in ('../escape','a'*63,'/absolute'):
            with self.assertRaises(ValueError):R.verify_release(self.state,{**descriptor,'releaseId':bad})
        with self.assertRaisesRegex(ValueError,'manifest changed'):
            R.verify_release(self.state,{**descriptor,'manifestSha256':'0'*64})
        (root/'serving/injected.py').write_text('pass')
        with self.assertRaisesRegex(ValueError,'inventory changed'):R.verify_release(self.state,descriptor)

    def test_legacy_pairing_requires_every_recorded_runtime_hash_and_keeps_pointer(self):
        pointer=dict(artifactType='baseball-analytical-serving-pointer',contractVersion=5,buildId='legacy',
            materializerSha256=R.sha((self.pipeline/'materialize-serving-layer.py').read_bytes()),
            validationSha256=R.sha((self.pipeline/'query-serving-layer.py').read_bytes()),metricSuiteSha256='a'*64)
        R.atomic(self.state/'serving/current.json',pointer);before=(self.state/'serving/current.json').read_bytes()
        with patch.object(R,'runtime_hashes',return_value={'metricSuiteSha256':'b'*64}):
            self.assertEqual(R.prepare_legacy(self.repo,self.state)['status'],'no-exact-legacy-code-match')
        self.assertIsNone(R.resolve_pointer_release(self.state,pointer))
        with patch.object(R,'runtime_hashes',side_effect=AssertionError('must use cached non-match')):
            self.assertEqual(R.prepare_legacy(self.repo,self.state)['status'],'no-exact-legacy-code-match')
        (self.root/'serving/value.txt').write_text('new-committed-candidate');self.commit()
        with patch.object(R,'runtime_hashes',return_value={'metricSuiteSha256':'a'*64}):
            self.assertEqual(R.prepare_legacy(self.repo,self.state)['status'],'paired-legacy')
        self.assertEqual((self.state/'serving/current.json').read_bytes(),before)
        self.assertIsNotNone(R.resolve_pointer_release(self.state,pointer))
        self.assertEqual(R.prepare_legacy(self.repo,self.state)['status'],'already-paired-legacy')
        self.assertIsNone(R.resolve_pointer_release(self.state,{**pointer,'buildId':'unverified'}))

    def test_configured_state_root_is_not_appended_to(self):
        with patch.dict(os.environ,{'BASEBALLO_STATE_ROOT':str(self.state)}):
            self.assertEqual(R.state_from_args([]),self.state.resolve())

    def test_dashboard_and_reports_select_independent_published_releases(self):
        first=self.capture();self.pointer(first,'reports')
        (self.root/'serving/value.txt').write_text('dashboard-code');self.commit();second=self.capture()
        R.atomic(self.state/'serving/dashboard-current.json',dict(buildId='dashboard',runtimeRelease=second))
        for route,expected in [('metric-suite',dict(build='dashboard',code='dashboard-code')),
                               ('explore',dict(build='reports',code='version-one'))]:
            output=io.StringIO()
            with patch.object(sys,'stdin',io.StringIO(json.dumps(dict(route=route)))),contextlib.redirect_stdout(output):
                self.assertEqual(R.dispatch(self.root,['--state-root',str(self.state)],mode='query'),0)
            self.assertEqual(json.loads(output.getvalue()),expected)

    def test_missing_dashboard_never_selects_the_legacy_report_release(self):
        self.pointer(self.capture(), 'reports')
        request = dict(route='metric-suite', view='dashboard')
        with patch.object(sys, 'stdin', io.StringIO(json.dumps(request))):
            with self.assertRaises(FileNotFoundError):
                R.dispatch(self.root, ['--state-root', str(self.state)], mode='query')


if __name__=='__main__':unittest.main()
