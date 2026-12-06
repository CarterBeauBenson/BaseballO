"""NiFi-owned D1 additions from retained responses, using four existing maps."""
import argparse
import copy
import hashlib
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('defensive_transaction',HERE/'targeted-award-addition.py')
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
ROOT=W.ROOT
D=W.module(HERE/'defensive-admission.py','defensive_addition_contract')
DECISION='archive/design-records/mlb-game-defensive-acts/review.json'
MAPS=('DefensiveActMap','DefensiveCatchFieldingMap','DefensiveRoleMap','DefensiveRecordMap')
SUCCESS={'complete','already-complete','already-present','not-applicable'}


class UnresolvedSource(ValueError):
    def __init__(self,source):
        super().__init__('D1 source membership is unresolved')
        self.issues=source.get('issues',[])
        self.revision=source.get('sourceRevision')


def select(raw,game_pk):
    if W.read(ROOT/DECISION)['status']!='accepted':raise ValueError('D1 is not accepted')
    source=D.census(raw,game_pk)
    if not source.get('graphSourceReconciled',source['status']=='reconciled'):raise UnresolvedSource(source)
    return source if source['acts'] else None


def execution_inputs(raw,game_pk,selected,context,mapping):
    W.atomic(context,dict(gamePk=int(game_pk),**{D.CONTEXT.CONTEXT_KEY:dict(defensiveActs=selected['acts'])}))
    W.A.subset_mapping(game_pk,mapping,MAPS)


def shapes(game_pk,selected):
    if selected['gamePk']!=game_pk:raise ValueError('D1 selected game differs')
    return D.shape_text(selected)


def revalidate(marker,manifest,rdf,evidence,java,classpath,selected,game_pk,delta):
    # The old incomplete defensive census intentionally lacks these acts.
    # Replace only that census with the current, independently sourced D1
    # census; all unrelated admission reports retain their exact expectations.
    proof_path=marker.get('defensiveAdmission');proof_hash=marker.get('defensiveAdmissionSha256')
    if bool(proof_path)!=bool(proof_hash):raise ValueError('Retained D1 proof reference is incomplete')
    if proof_path:
        original_proof=Path(proof_path)
        if W.sha(original_proof)!=proof_hash:raise ValueError('Retained D1 proof changed')
        if W.read(original_proof)['status']=='admitted' and not selected['populationComplete']:
            raise ValueError('D1 addition would regress a complete admitted population')
    # Legacy promotions predate D1's census. Absence is not a failed proof:
    # the selected current census and unchanged SHACL below still have to pass.
    prior={k:v for k,v in marker.items() if k not in {'defensiveAdmission','defensiveAdmissionSha256'}}
    fields=W.revalidate(prior,manifest,rdf,evidence,java,classpath,selected,game_pk,delta,
        shape_text=shapes,decisions=dict(decision=DECISION))
    output=evidence/'defensive-admission.json';original=D.census
    D.census=lambda raw,game_pk:copy.deepcopy(selected)
    try:proof=D.prove(raw=b'',game_pk=game_pk,rdf_path=rdf,output=output,java=java,classpath=classpath)
    finally:D.census=original
    if not proof['graphConforms']:raise ValueError('D1 current census does not conform')
    # Preserve the witness's actual source hash, even if it differs from the
    # original promotion. Ordinary admission refresh owns independent-witness
    # receipts; this addition never grants a complete metric population.
    proof['graphRevalidation']=dict(decision=DECISION,mode='current-defensive-source-census',
        promotionSourceSha256=marker['rawSha256'],originalProofSha256=marker.get('defensiveAdmissionSha256'))
    W.atomic(output,proof)
    return dict(fields,defensiveAdmission=str(output),defensiveAdmissionSha256=W.sha(output))


def fingerprint():
    return hashlib.sha256(Path(__file__).read_bytes()+D.fingerprint().encode()+W.fingerprint().encode()).hexdigest()


def pending_witnesses(state):
    """Put published missing D1 facts before already completed input scans.

    SQL supplies ordering and an existing retained witness, never defensive
    facts or admission. The unchanged selector and targeted transaction still
    determine the actual addition and check the resulting graph.
    """
    pointer=state/'serving/dashboard-current.json'
    if not pointer.is_file():return {}
    current=W.read(pointer);published=current.get('families',{}).get('defense',current)
    if not published.get('databasePath'):return {}
    database=Path(published['databasePath'])
    if not database.is_file():return {}
    selected={}
    with closing(sqlite3.connect(database.as_uri()+'?mode=ro',uri=True)) as db:
        for pk,text in db.execute('''SELECT g.game_pk,a.proof_json
                FROM metric_suite_defensive_admission a JOIN game_dimension g USING(graph_iri)
                WHERE g.game_set='regular_season' AND g.season=2026
                AND json_extract(a.proof_json,'$.graphConforms')=0 ORDER BY g.game_pk'''):
            witness=json.loads(text).get('retainedSourceEvidence',{})
            if not witness.get('path') or not witness.get('sha256'):continue
            source=Path(witness['path']).resolve()
            owners=(state/'pipeline/quarantine/mlb-game'/str(pk),ROOT/'data/raw')
            if source.is_file() and any(source.is_relative_to(owner.resolve()) for owner in owners):
                selected[source]=(str(pk),witness['sha256'])
    return selected


def next_witness(state,limit=25):
    excluded=W.A.SCOPE.excluded_games(state)
    control=state/'pipeline/control/mlb-game/defensive-addition';path=control/'inventory.json'
    inventory=W.read(path) if path.is_file() else dict(inputs={})
    version=fingerprint();retries=[];checkpoints={}
    # Fix recorded failures before rechecking successful inputs after a code
    # update. The ordinary exact-source two-attempt limit still applies.
    for source,cached in inventory['inputs'].items():
        pk=cached.get('gamePk','')
        if cached.get('status') not in {'selected','retry-exhausted'} or not pk.isdecimal():continue
        if pk not in checkpoints:
            checkpoint=control/(pk+'.json')
            checkpoints[pk]=W.read(checkpoint) if checkpoint.is_file() else {}
        previous=checkpoints[pk]
        if previous.get('status')!='failed' or previous.get('sourceSha256')!=cached.get('sha256'):continue
        if previous.get('implementationSha256')==version and previous.get('attempts',0)>=2:continue
        retries.append(Path(source))
    diagnostics=[Path(source) for source,cached in inventory['inputs'].items()
        if cached.get('status')=='unresolved-source' and
        ('sourceIssues' not in cached or cached.get('identity',[None,None,None])[2]!=version)]
    fixture=ROOT/'data/raw/samples/2026-08-25/822693.json'
    pending=pending_witnesses(state)
    paths=[*sorted(retries),*pending,*sorted(diagnostics),fixture,*sorted((state/'pipeline/quarantine/mlb-game').glob('*/*/input.json')),
           *sorted((ROOT/'data/raw').rglob('*.json'))]
    inspected=0;seen=set()
    for source in paths:
        if source in seen:continue
        seen.add(source)
        cached=inventory['inputs'].get(str(source),{})
        if cached.get('gamePk') in excluded or source.parent.parent.name in excluded:continue
        try:metadata=source.stat()
        except FileNotFoundError:continue
        cached=inventory['inputs'].get(str(source),{})
        promoted=state/'pipeline/evidence/nifi/game-promotion';prior_pk=cached.get('gamePk','')
        identity=[metadata.st_size,metadata.st_mtime_ns,version,bool(prior_pk.isdecimal() and (promoted/prior_pk).is_dir())]
        if cached.get('identity')==identity and cached.get('status')!='selected' and source not in diagnostics:continue
        try:raw=source.read_bytes()
        except FileNotFoundError:continue
        try:doc=json.loads(raw)
        except (ValueError,UnicodeError) as error:
            inventory['inputs'][str(source)]=dict(identity=identity,sha256=hashlib.sha256(raw).hexdigest(),
                gamePk='',status='invalid-input',error=str(error))
            inspected+=1
            if inspected>=limit:break
            continue
        pk=str(doc.get('gamePk','')) if isinstance(doc,dict) else ''
        if pk in excluded or (isinstance(doc,dict) and W.A.SCOPE.exclusion_reason(doc)):continue
        identity[-1]=bool(pk.isdecimal() and (promoted/pk).is_dir())
        record=dict(identity=identity,sha256=hashlib.sha256(raw).hexdigest(),gamePk=pk,status='not-applicable')
        if source in pending and pending[source]!=(pk,record['sha256']):
            record.update(status='retained-input-changed',error='Published defensive witness no longer matches retained input')
        elif identity[-1]:
            checkpoint=control/(pk+'.json');previous=W.read(checkpoint) if checkpoint.is_file() else {}
            if previous.get('status') in SUCCESS and previous.get('implementationSha256')==version and previous.get('sourceSha256')==record['sha256']:record['status']='complete'
            elif previous.get('implementationSha256')==version and previous.get('sourceSha256')==record['sha256'] and previous.get('attempts',0)>=2:record['status']='retry-exhausted'
            else:
                try:
                    selected=select(raw,pk)
                    if selected:record.update(status='selected',actCount=len(selected['acts']))
                except (KeyError,ValueError,TypeError) as error:
                    record.update(status='unresolved-source',error=str(error),sourceIssues=getattr(error,'issues',[]))
                    if isinstance(error,UnresolvedSource):
                        record.update(sourceRevision=error.revision)
        inventory['inputs'][str(source)]=record;inspected+=1
        if record['status']=='selected':
            W.atomic(path,inventory)
            return dict(kind='retained-response',gamePk=pk,path=str(source),sha256=record['sha256'])
        if inspected>=limit:break
    W.atomic(path,inventory);return None


def tick(state,witness,java,mapper,classpath):
    if not W.A.SCOPE.active(state,witness['gamePk']):return dict(gamePk=witness['gamePk'],status='outside-active-scope')
    pk=witness['gamePk'];control=state/'pipeline/control/mlb-game/defensive-addition'/(pk+'.json')
    previous=W.read(control) if control.is_file() else {};version=fingerprint()
    if previous.get('status') in SUCCESS and previous.get('implementationSha256')==version and previous.get('sourceSha256')==witness['sha256']:return previous
    if previous.get('implementationSha256')==version and previous.get('sourceSha256')==witness['sha256'] and previous.get('attempts',0)>=2:return previous
    result=dict(gamePk=pk,implementationSha256=version,sourceSha256=witness['sha256'],sourceWitness=witness,checkedAtUtc=W.TX.now(),
        attempts=previous.get('attempts',0)+1 if previous.get('implementationSha256')==version and previous.get('sourceSha256')==witness['sha256'] else 1)
    try:result.update(W.add_game(state,pk,witness,java,mapper,classpath,repair=dict(
        decisions=dict(decision=DECISION),select=select,execution_inputs=execution_inputs,
        revalidate=revalidate,validation_scope='selected-d1-acts-current-census-and-retained-unrelated-admissions')))
    except Exception as error:result.update(status='failed',error=str(error))
    W.atomic(control,result);return result


def drain(state,java,mapper,classpath,limit=3,seconds=45):
    """Serial bounded retries under the existing shared repair lease."""
    started=time.monotonic();outcomes=[]
    for _ in range(limit):
        available=W.A.MEMORY.available_memory()
        if available is not None and available<1024*1024*1024:
            outcomes.append(dict(status='waiting-for-memory'));break
        witness=next_witness(state)
        if witness is None:break
        try:
            with W.A.LOCK.exclusive(state/'pipeline/work/mlb-game-locks'/(witness['gamePk']+'.lock')):
                result=tick(state,witness,java,mapper,classpath)
        except (BlockingIOError,PermissionError):
            result=dict(status='waiting-for-game')
        outcomes.append(result)
        if result['status'] in {'failed','waiting-for-game'} or time.monotonic()-started>=seconds:break
    summary=dict(status='processed' if outcomes else 'unchanged',processedGames=len(outcomes),
        outcomes={status:sum(r['status']==status for r in outcomes) for status in sorted({r['status'] for r in outcomes})})
    W.atomic(state/'pipeline/control/mlb-game/defensive-addition/latest.json',summary)
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-root',type=Path,required=True);parser.add_argument('--next',action='store_true')
    parser.add_argument('--drain',action='store_true')
    for key in ('java','mapper','jena-classpath'):parser.add_argument('--'+key,type=Path)
    parser.add_argument('--source',type=Path);parser.add_argument('--game-pk');parser.add_argument('--source-sha256');args=parser.parse_args()
    if args.next:print(json.dumps(next_witness(args.state_root)));raise SystemExit(0)
    if args.drain:
        if not all((args.java,args.mapper,args.jena_classpath)):parser.error('Execution tools required')
        print(json.dumps(drain(args.state_root,args.java,args.mapper,args.jena_classpath)));raise SystemExit(0)
    if not all((args.java,args.mapper,args.jena_classpath,args.source,args.game_pk,args.source_sha256)):parser.error('Execution arguments required')
    witness=dict(kind='retained-response',gamePk=args.game_pk,path=str(args.source),sha256=args.source_sha256)
    result=tick(args.state_root,witness,args.java,args.mapper,args.jena_classpath)
    print(json.dumps(result));raise SystemExit(result['status']=='failed')
