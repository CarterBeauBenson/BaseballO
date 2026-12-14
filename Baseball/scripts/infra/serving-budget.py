"""NiFi launch budget: one heavy worker, with bounded dashboard publication turns.

This coordinates resources only. It never changes source schedules, evidence,
RDF or serving pointers, and never terminates an existing worker.
"""
import argparse
from contextlib import contextmanager, ExitStack
import importlib.util
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[2]


def module(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'scripts/pipeline'/(name+'.py'))
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


LOCK=module('process_lock')
PROCESS=module('process_state')


def control_timestamp(value):
    # PowerShell writes seven fractional digits; Python 3.10 accepts only
    # three or six. These scheduler timestamps compare at microsecond precision.
    text = re.sub(r'\.(\d+)(?=Z|[+-]\d{2}:\d{2}$)',
                  lambda match: '.'+match[1][:6].ljust(6, '0'), value)
    result = datetime.fromisoformat(text.replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('Repair control timestamp requires a time zone')
    return result


def upstream_repair_priority(state,kind='report',*,now=None):
    """Honor the temporary repair phase using NiFi's existing status report.

    Repairs keep priority over the legacy report. The dashboard can publish
    supported results between repair batches, with ten minutes for repairs
    after each completed dashboard build, including an unsuccessful build.
    One unresolved repair must not suppress all other completed results.
    """
    now=now or datetime.now(timezone.utc)
    # A dashboard dependency wait needs the same existing ten-minute source
    # handoff even when the temporary RDF repair phase has already finished.
    # Otherwise another family can immediately occupy the shared worker slot
    # and prevent the admission checks that the previous build requested.
    progress_path=state/'serving/dashboard/progress.json'
    if progress_path.is_file():
        progress=json.loads(progress_path.read_text(encoding='utf-8-sig'))
        if (progress.get('status')=='waiting-for-source' and progress.get('pendingParticipationGames')
                and progress.get('updatedAtUtc')
                and (now-control_timestamp(progress['updatedAtUtc'])).total_seconds()<600):
            return True
    control=state/'pipeline/control/mlb-game'
    path=control/'repair-priority.json'
    if not path.is_file():return False
    request=json.loads(path.read_text(encoding='utf-8-sig'))
    if request.get('enabled') is not True:return False
    report_path=control/'repair-status.json'
    if not report_path.is_file():return True
    report=json.loads(report_path.read_text(encoding='utf-8-sig'))
    checked=control_timestamp(report['checkedAtUtc'])
    requested=control_timestamp(request['requestedAtUtc'])
    if checked<requested:return True
    if report.get('recordedWorkClear') is not True:
        if kind!='dashboard':return True
        pointer=state/'serving/dashboard-current.json'
        last_publication=requested
        if pointer.is_file():
            publication=json.loads(pointer.read_text(encoding='utf-8-sig'))
            # A composed pointer keeps offense's timestamp at the top level.
            # Every independently published family must give repairs their
            # existing window before another heavy dashboard build starts.
            members=[publication,*publication.get('families',{}).values()]
            for member in members:
                published=member.get('promotedAtUtc')
                if published:last_publication=max(last_publication,control_timestamp(published))
        # A build that stops waiting for admission evidence still consumed the
        # shared slot. Give its upstream owner the same handoff window rather
        # than immediately starting another family because nothing published.
        progress_path=state/'serving/dashboard/progress.json'
        if progress_path.is_file():
            progress=json.loads(progress_path.read_text(encoding='utf-8-sig'))
            if (progress.get('status') in {'published','unchanged','failed','waiting-for-source'}
                    and progress.get('updatedAtUtc')):
                last_publication=max(last_publication,control_timestamp(progress['updatedAtUtc']))
        return (now-last_publication).total_seconds()<600
    request.update(enabled=False,releasedAtUtc=datetime.now(timezone.utc).isoformat(),
        releaseReason='NiFi recorded upstream repair work clear',repairStatusCheckedAtUtc=report['checkedAtUtc'])
    temporary=path.with_suffix('.'+str(os.getpid())+'.pending')
    temporary.write_text(json.dumps(request),encoding='utf-8');temporary.replace(path)
    return False


@contextmanager
def reserve(state,kind,*,wait_seconds=0):
    state=Path(state).resolve()
    # Reuse the existing repair lease so there is no second resource queue.
    with ExitStack() as stack:
        # NiFi's minute timers can otherwise collide with the same short
        # admission sweep forever. Both SQL owners use the same bounded
        # handoff window, without tickets, priority or concurrent heavy work.
        deadline=time.monotonic()+wait_seconds
        while True:
            try:
                stack.enter_context(LOCK.exclusive(state/'pipeline/work/mlb-game-locks/targeted-repair-budget.lock'))
                break
            except (BlockingIOError,PermissionError):
                remaining=deadline-time.monotonic()
                if remaining<=0:
                    yield 'heavy-worker-busy';return
                time.sleep(min(0.25,remaining))
        if upstream_repair_priority(state,kind):
            yield 'upstream-repairs-first';return
        # Older workers may have started before this launch budget was deployed.
        if any(r['status']=='running' for r in PROCESS.reconcile_builds(state)):
            yield 'existing-serving-worker';return
        available=PROCESS.available_memory()
        if available is not None and available<1024**3:
            yield 'waiting-for-memory';return
        yield None


def overview_publication_time(state):
    try:
        return (state/'serving/dashboard-current.json').stat().st_mtime_ns
    except OSError:
        return None


def prepare_overview(state, *, report_result=False):
    """Prepare the current publication while the dashboard owner holds its lease."""
    try:
        if not (state/'serving/dashboard-current.json').is_file():
            if report_result:
                print(json.dumps(dict(status='waiting-for-publication')))
            return 0
        runtimes = subprocess.run(
            ['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass',
             '-File',str(ROOT/'scripts/infra/explorer-runtime-paths.ps1')],
            stdin=subprocess.DEVNULL,capture_output=True,text=True,check=True,timeout=15)
        paths = json.loads(runtimes.stdout)
        result = subprocess.run(
            [paths['node'],str(ROOT/'web/prepare-season-dashboard.mjs'),'--state-root',str(state)],
            env=dict(os.environ,BASEBALLO_PYTHON=paths['python'],BASEBALLO_PYTHON_VERSION=paths['pythonVersion']),
            stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=180)
        if result.returncode:
            raise RuntimeError(result.stderr.strip()[-2000:] or f'Node exited with status {result.returncode}')
        if report_result:
            print(result.stdout.strip())
        return 0
    except (OSError,ValueError,KeyError,RuntimeError,subprocess.SubprocessError) as error:
        print(json.dumps(dict(status='overview-preparation-failed',error=str(error))),file=sys.stderr)
        return 1


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-root',type=Path,default=Path(os.environ.get('BASEBALLO_STATE_ROOT') or Path(os.environ.get('LOCALAPPDATA','.'))/'BaseballO/state'))
    parser.add_argument('--kind',choices=('dashboard','report'),required=True)
    parser.add_argument('--overview-only',action='store_true',help='Prepare the published dashboard overview and exit')
    args,remaining=parser.parse_known_args(argv)
    if args.overview_only and (args.kind!='dashboard' or remaining):
        parser.error('--overview-only requires the dashboard owner without family build options')
    with reserve(args.state_root,args.kind,wait_seconds=45) as reason:
        if reason:
            print(json.dumps(dict(status='deferred',reason=reason)));return 0
        if args.overview_only:
            return prepare_overview(args.state_root,report_result=True)
        dashboard=args.kind=='dashboard'
        publish_overview=dashboard and not any(
            option.split('=',1)[0] in {'--no-promote','--max-games'} for option in remaining)
        if publish_overview:
            previous_publication=overview_publication_time(args.state_root)
            prepare_overview(args.state_root)
        script='materialize-dashboard.py' if dashboard else 'materialize-serving-layer.py'
        result=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/pipeline'/script),
            '--state-root',str(args.state_root),*remaining],stdin=subprocess.DEVNULL,
            env=dict(os.environ,BASEBALLO_SERVING_BUDGET_HELD='1')).returncode
        if publish_overview and result==0 and overview_publication_time(args.state_root)!=previous_publication:
            prepare_overview(args.state_root)
        return result


if __name__=='__main__':raise SystemExit(main())
