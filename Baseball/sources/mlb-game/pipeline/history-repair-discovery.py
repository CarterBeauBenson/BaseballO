"""Bounded NiFi discovery for H3's accepted additive history worker.

Start with a recorded history/boundary failure, preserve the exact source and
base identities, and let the unchanged context select the missing histories.
This is queue construction, not another semantic validator or game remapper.
"""
from pathlib import Path
import ast
import inspect
import re
import urllib.request

SCOPE='archive/design-records/metric-repair-scope-2026-09-30/answers.md'
RECEIPT_SCOPE_ERROR='Retained history acquisition belongs to a different repair scope'


def inventory_path(state):
    return state/'pipeline/control/mlb-game/history-discovery/inventory.json'


def inventory(owner,state):
    path=inventory_path(state)
    return owner.read(path) if path.is_file() else dict(games={})


def cases(owner,state):
    return [r['case'] for r in inventory(owner,state)['games'].values() if r.get('status')=='selected']


def conflict_details(owner,raw,original,current):
    """Explain the existing context's refusal; make no new admission decision."""
    old={h['lifetimeKey']:h for h in original.get('histories',[])}
    new={h['lifetimeKey']:h for h in current.get('histories',[])}
    fields=('runnerId','inning','half','entryAnchor','terminationAnchor','terminal')
    changed=[dict(lifetimeKey=key,previous={f:row.get(f) for f in fields},
        current={f:new[key].get(f) for f in fields} if key in new else None)
        for key,row in old.items() if key not in new or any(row.get(f)!=new[key].get(f) for f in fields)]
    issues=[dict(inning=half['inning'],half=half['half'],issues=half['issues'])
        for half in current.get('withheldHistories',[])]
    indexes={int(i['atBatIndex']) for half in issues for i in half['issues']
        if type(i.get('atBatIndex')) is int or
        (isinstance(i.get('atBatIndex'),str) and i['atBatIndex'].isdecimal())}
    document=owner.json.loads(raw)
    plays=[dict(atBatIndex=p['atBatIndex'],description=p.get('result',{}).get('description'),
        postBases={k:v for k,v in p.get('matchup',{}).items() if k.startswith('postOn')},
        runners=p.get('runners',[])) for p in document['liveData']['plays']['allPlays']
        if p['atBatIndex'] in sorted(indexes)[:5]]
    return dict(kind='retained-history-conflict',priorInputSha256=original.get('inputSha256'),
        currentInputSha256=current.get('inputSha256'),priorSourceRevision=original.get('sourceRevision'),
        currentSourceRevision=current.get('sourceRevision'),changedHistories=changed,
        sourceConsistency=current.get('sourceConsistency'),sourceIssues=current.get('sourceIssues',[]),
        withheldHalves=issues,boundaryIssues=current.get('boundaryIssues',[]),
        sourcePlays=plays,omittedSourcePlayCount=max(0,len(indexes)-len(plays)),
        nextAction='Reconcile the retained source with existing identities before retrying; preserve promoted RDF.')


def retained_execution_scope(owner, game_pk):
    """Read a named retained-only execution inventory, not another selector."""
    scopes=[row for review in owner.read(owner.SELECTION).get('boundedSelectionReviews',{}).values()
        if (row:=review.get('games',{}).get(str(game_pk),{})).get('retainedOnly')]
    if not scopes:return None
    if len(scopes)!=1:raise ValueError('Retained history execution scope is not unique')
    row=scopes[0]
    if (owner.read(owner.ROOT/row['executionDecision']).get('status')!='accepted'
            or row['mapNames']!=list(owner.MAPS)):
        raise ValueError('Retained history execution differs from its accepted scope')
    return dict(decision=row['executionDecision'],sourceSha256=row['sourceSha256'],
        historyKeys=sorted(row['historyKeys']),mapNames=row['mapNames'],retainedOnly=True)


def acquisition_scope_matches(original, current, receipt):
    """Recognize only a receipt's explicit retained-source copy as the same input."""
    old={k:v for k,v in original.items() if k!='contextBuilderSha256'}
    new={k:v for k,v in current.items() if k!='contextBuilderSha256'}
    if old==new:return True
    isolation=old.get('retainedSourceIssueIsolation',{})
    copied=receipt.get('copiedFrom',{})
    owned=dict(kind='retained-source-response',path=receipt.get('path'),sha256=receipt.get('sha256'))
    if (receipt.get('kind')!='retained-response-copy'
            or isolation.get('decision')!='archive/design-records/mlb-game-history-selection-completion/review.json'
            or not receipt.get('sha256') or copied.get('sha256')!=receipt['sha256']
            or isolation.get('sourceWitness')!=copied
            or new.get('retainedSourceIssueIsolation',{}).get('sourceWitness')!=owned):
        return False
    return dict(old,retainedSourceIssueIsolation=dict(isolation,sourceWitness=owned))==new


def source(owner,state,promotion,request_path,*,require_receipt=False):
    """The persisted request identifies the one game before any acquisition."""
    request=owner.read(request_path);pk=promotion['gamePk']
    if request.get('gamePk')!=pk or request.get('promotionManifestSha256')!=promotion['promotionManifestSha256']:
        raise ValueError('History acquisition request belongs to another game or promotion')
    scope=retained_execution_scope(owner,pk)
    recovery=request.get('recoverRetainedSourceSha256')
    if scope and recovery:raise ValueError('Named retained history scope prohibits source recovery')
    if recovery and (not isinstance(recovery,str) or len(recovery)!=64
            or any(c not in '0123456789abcdef' for c in recovery)):
        raise ValueError('History recovery requires an exact source hash')
    suffix=('-recovery-'+recovery[:12]) if recovery else ''
    directory=state/'pipeline/quarantine/mlb-game'/pk/('targeted-history-'+promotion['promotionManifestSha256'][:16]+suffix)
    path=directory/'input.json';receipt=directory/'acquisition.json';intent=directory/'acquisition-intent.json'
    if require_receipt and not receipt.is_file():
        raise FileNotFoundError('History receipt-scope retry requires its existing receipt; acquisition is prohibited')
    if receipt.is_file():
        witness=owner.read(receipt)
        # A new approved selector needs a new repair request, not new source
        # bytes. Keep the acquisition's original request and hash unchanged.
        acquired_request=Path(witness.get('acquisitionRequest',''))
        request_root=(inventory_path(state).parent/pk).resolve()
        if (witness.get('gamePk')!=pk or witness.get('path')!=str(path)
                or acquired_request.resolve().parent!=request_root
                or not acquired_request.is_file()
                or owner.sha(acquired_request)!=witness.get('acquisitionRequestSha256')
                or not path.is_file() or owner.sha(path)!=witness['sha256']):
            raise ValueError('Discovered history input differs from its acquisition receipt')
        original_request=owner.read(acquired_request)
        if not acquisition_scope_matches(original_request,request,witness):
            raise ValueError(RECEIPT_SCOPE_ERROR)
        if scope and witness['sha256']!=scope['sourceSha256']:
            raise ValueError('Retained history input differs from its approved source hash')
        return witness
    evidence=owner.module(owner.HERE/'admission-evidence.py','history_discovery_evidence')
    retained=None if recovery else evidence.retained_raw_witness(state,promotion)
    if scope:
        if not retained or retained['sha256']!=scope['sourceSha256']:
            retained=next((dict(kind='retained-source-response',path=str(p),sha256=scope['sourceSha256'])
                for p in sorted((state/'pipeline/quarantine/mlb-game'/pk).glob('*/input.json'))
                if owner.sha(p)==scope['sourceSha256']),None)
        if retained is None:
            raise FileNotFoundError('Named history scope requires its exact retained source; acquisition is prohibited')
    isolation = request.get('retainedSourceIssueIsolation')
    if isolation:
        if recovery or retained != isolation['sourceWitness']:
            raise ValueError('H6C requires the exact retained source; acquisition is outside scope')
    if request.get('legacyHistoryEvidence') and retained is None:
        raise FileNotFoundError('Legacy history evidence recovery has no retained source witness')
    url=f'https://statsapi.mlb.com/api/v1.1/game/{pk}/feed/live'
    origin=(owner.read(intent) if intent.is_file() else dict(
        kind='retained-response-copy' if retained else 'targeted-reacquisition',
        **(dict(copiedFrom=retained) if retained else {})))
    if scope and not path.is_file() and not origin.get('copiedFrom'):
        raise ValueError('Named retained history scope cannot resume an acquisition intent')
    if not intent.is_file():owner.atomic(intent,origin)
    if path.is_file():raw=path.read_bytes()  # Recover an interrupted receipt write.
    elif origin.get('copiedFrom'):
        retained=origin['copiedFrom'];raw=Path(retained['path']).read_bytes()
        if owner.hashlib.sha256(raw).hexdigest()!=retained['sha256']:
            raise ValueError('Retained history response changed before its copy')
    else:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept':'application/json'}),timeout=60) as response:
            raw=response.read()
    if str(owner.json.loads(raw).get('gamePk'))!=pk:raise ValueError('History source game identity differs')
    if scope and owner.hashlib.sha256(raw).hexdigest()!=scope['sourceSha256']:
        raise ValueError('Retained history input differs from its approved source hash')
    directory.mkdir(parents=True,exist_ok=True)
    if not path.is_file():
        pending=directory/'input.pending';pending.write_bytes(raw);pending.replace(path)
    witness=dict(gamePk=pk,path=str(path),sha256=owner.sha(path),**origin,
        acquisitionRequest=str(request_path),acquisitionRequestSha256=owner.sha(request_path),
        scopeDecision=SCOPE,url=url,acquiredAtUtc=owner.TX.now())
    owner.atomic(receipt,witness)
    return witness


def history_context_bytes(raw):
    """Pin history selection and its transitive local helper definitions.

    Keep constants and imports conservatively pinned. Unrelated award, pitch,
    defense and assembly functions do not invalidate the history work queue.
    This does not change semantic admission or any evidence producer hash.
    """
    tree=ast.parse(raw)
    definitions={node.name:node for node in tree.body
                 if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
    included={'personal_runner_histories'};pending=list(included)
    while pending:
        for node in ast.walk(definitions[pending.pop()]):
            if isinstance(node,ast.Name) and node.id in definitions and node.id not in included:
                included.add(node.id);pending.append(node.id)
    tree.body=[node for node in tree.body if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))
               or node.name in included]
    return ast.dump(tree,include_attributes=False).encode()


def bounded_repair_histories(contract, game_pk, source_sha, history, original):
    """Apply accepted retrospective key inventories; future ingestion is separate."""
    prior = {h['lifetimeKey'] for h in original.get('histories', [])}
    limits = contract.get('boundedSelectionReviews', {})
    dependencies = {}
    for row in history.get('selectionDependencies', []):
        for key in row['historyKeys']:
            dependencies.setdefault(key, set()).add(row['decision'])
    selected, withheld = [], []
    for row in history['histories']:
        key = row['lifetimeKey']; reasons = []
        for decision in dependencies.get(key, set()) if key not in prior else ():
            scope = limits.get(decision, {}).get('games', {}).get(str(game_pk), {})
            if source_sha != scope.get('sourceSha256') or key not in scope.get('historyKeys', []):
                reasons.append(decision)
        if reasons:withheld.append(dict(lifetimeKey=key, decisions=sorted(reasons)))
        else:selected.append(row)
    return selected, withheld


def priority_games(owner, contract=None):
    contract = owner.read(owner.SELECTION) if contract is None else contract
    games={pk for review in contract.get('boundedSelectionReviews',{}).values()
        for pk in review.get('games',{})}
    for relative in contract.get('priorityReviewEvidence',[]):
        evidence=owner.read(owner.ROOT/relative)
        games.update(row['gamePk'] for row in evidence.get('games',[]))
        if evidence.get('gamePk'):games.add(evidence['gamePk'])
    return games


def fingerprint(owner):
    """Inspection depends on selection, not reporting or the execution queue."""
    proof_inputs=('admission-evidence.py','runner-boundary-admission.py','batting-admission.py',
        'reconcile-metric-source.py',
        'existing-graph-admissions.py','retained-census-admissions.py')
    return owner.hashlib.sha256(inspect.getsource(inspect_record).encode()+
        inspect.getsource(missing_graph_histories).encode()+
        inspect.getsource(retained_history_admission).encode()+
        inspect.getsource(boundary_admission).encode()+
        inspect.getsource(owner.select_history).encode()+
        inspect.getsource(bounded_repair_histories).encode()+
        owner.json.dumps(owner.read(owner.SELECTION).get('boundedSelectionReviews',{}),sort_keys=True).encode()+
        owner.json.dumps(owner.read(owner.SELECTION).get('legacyEvidenceGames',[])).encode()+
        b''.join((owner.HERE/name).read_bytes() for name in proof_inputs)+
        (owner.ROOT/'scripts/pipeline/validate-shacl.py').read_bytes()+
        (owner.HERE.parent/'shacl/runner-boundary-admission.ttl').read_bytes()+
        history_context_bytes((owner.ROOT/'scripts/pipeline/prepare-rml-context.py').read_bytes())).hexdigest()


def checked_context(owner,contract):
    """Keep the reviewed history pin; admit only identical history dependencies.

    H5 aligns H3's worker with the already accepted uncaught-strike selector.
    The signature is derived from that pinned source, not a new selector.
    Ordinary source runtime admission must also bind the current full file.
    """
    path=owner.ROOT/'scripts/pipeline/prepare-rml-context.py';raw=path.read_bytes()
    actual=owner.hashlib.sha256(raw).hexdigest()
    if actual==contract['contextBuilderSha256']:return actual
    signature=contract.get('historyContextSignature',{})
    if (signature.get('method')!='personal-runner-histories-transitive-ast-v1'
            or signature.get('sourceSha256')!=contract['contextBuilderSha256']
            or signature.get('sha256')!=owner.hashlib.sha256(history_context_bytes(raw)).hexdigest()):
        raise ValueError('History discovery context differs from accepted H3')
    freeze=owner.read(owner.ROOT/'governance/semantic-freeze.json')
    admitted=next((r['artifacts']['contextBuilder'] for r in freeze['runtimeAdmissions']
                   if r['moduleId']=='mlb-game'),{})
    if (admitted.get('path')!='Baseball/scripts/pipeline/prepare-rml-context.py'
            or admitted.get('sha256')!=actual):
        raise ValueError('History context differs from source runtime admission')
    return actual


def missing_graph_histories(owner,promotion,histories):
    """Inventory absent named subjects; source selection and SHACL own meaning.

    A source census is not evidence of an executed mapping. This bounded query
    only discovers absent subjects; the existing worker maps their accepted
    patterns and checks the resulting graph through its owning SHACL.
    """
    pk=promotion['gamePk'];graph=promotion['authoritativeGraph']
    if not pk.isdecimal() or graph!='https://w3id.org/baseball/graph/game/'+pk:
        raise ValueError('History graph inventory escapes its source game')
    keys={h['lifetimeKey'] for h in histories}
    if any(not re.fullmatch('[0-9a-f]{64}',key) for key in keys):
        raise ValueError('History graph inventory has an invalid identity')
    if not keys:return []
    base='https://baseballontology.org/data/game/'+pk+'/runner-trajectory/'
    query='SELECT ?whole WHERE { VALUES ?whole { '+ ' '.join('<'+base+k+'>' for k in sorted(keys))+' } '
    query+='FILTER NOT EXISTS { GRAPH <'+graph+'> { ?whole ?predicate ?object } } }'
    request=urllib.request.Request('http://127.0.0.1:3031/baseball-dev/query',data=query.encode(),
        headers={'Content-Type':'application/sparql-query','Accept':'application/sparql-results+json'})
    with urllib.request.urlopen(request,timeout=45) as response:rows=owner.json.load(response)['results']['bindings']
    absent={row['whole']['value'] for row in rows}
    if not absent<={base+k for k in keys}:raise ValueError('History graph inventory returned another scope')
    return sorted(iri[len(base):] for iri in absent)


def retained_history_admission(owner,state,marker_path,marker):
    """A complete retained history proof does not need another source repair.

    This is queue bookkeeping over the exact promoted RDF, not admission under
    a new implementation. Preserve the original producer and leave boundary
    admission to its own owner. Named targeted repairs remain separate jobs.
    """
    field='runnerHistoryAdmission'
    if not marker.get(field):return None
    path=Path(marker[field])
    if not path.is_file() or owner.sha(path)!=marker.get(field+'Sha256'):
        raise ValueError('Retained history admission changed')
    proof=owner.read(path)
    if not (proof.get('status')=='admitted' and all(proof.get(k) is True
            for k in ('sourceReconciled','graphConforms','populationComplete'))):return None
    promotion=owner.I.validated_promotion_record(state,marker_path,marker_path.parent.name,
        owner.I.query_index_contract_admission())
    if (proof.get('artifactType')!='baseballo-runner-history-admission'
            or proof.get('contractVersion')!=1 or proof.get('gamePk')!=promotion['gamePk']
            or proof.get('graph')!=promotion['authoritativeGraph']
            or proof.get('authoritativeRdfSha256')!=promotion['authoritativeRdfSha256']):
        raise ValueError('Retained history admission belongs to another graph')
    owner.retain_source_binding(proof,marker,field)
    for suffix,key in (('.source.json','sourceCensusSha256'),
            ('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
        artifact=path.with_suffix(suffix)
        if not artifact.is_file() or owner.sha(artifact)!=proof.get(key):
            raise ValueError('Retained history admission artifact changed: '+key)
    return dict(proofSha256=marker[field+'Sha256'],
        implementationSha256=proof['implementationSha256'],
        authoritativeRdfSha256=proof['authoritativeRdfSha256'])


def boundary_admission(owner,state,marker_path):
    """Reuse the owning full-history/boundary proof, never infer coverage."""
    evidence=owner.module(owner.HERE/'admission-evidence.py','history_discovery_admission')
    adapter=evidence.module(owner.HERE/'runner-boundary-admission.py','history_discovery_boundary')
    promotion=owner.I.validated_promotion_record(state,marker_path,marker_path.parent.name,
        owner.I.query_index_contract_admission())
    proof=evidence.load(adapter,state,promotion,'runner-boundary')
    if proof.get('status')!='admitted':return None
    return dict(proofSha256=proof['proofSha256'],implementationSha256=proof['implementationSha256'],
        **({'implementationReuse':proof['implementationReuse']} if proof.get('implementationReuse') else {}))


def inspect_record(owner,state,marker_path,contract,previous):
    """Read retained metadata and name the repair; never prepare source/RDF."""
    marker=owner.read(marker_path);pk=marker_path.parent.name
    record=dict(identity=[owner.sha(marker_path),fingerprint(owner)],
        checkedAtUtc=owner.TX.now(),status='not-applicable')
    history_proof=retained_history_admission(owner,state,marker_path,marker)
    if history_proof is not None:
        if previous.get('status')=='selected' and previous.get('case'):
            return {**previous,**record,'status':'selected','retainedHistoryAdmission':history_proof}
        return dict(record,reason='existing-complete-history',retainedHistoryAdmission=history_proof)
    proof=boundary_admission(owner,state,marker_path)
    if proof is not None:
        if previous.get('status')=='selected' and previous.get('case'):
            # Preserve the exact selected job so interrupted finalization or
            # transient-input cleanup can finish through its original owner.
            return {**previous,**record,'status':'selected','boundaryAdmission':proof}
        return dict(record,reason='existing-boundary-admission',boundaryAdmission=proof)
    manifest_path=owner.I.retained_artifact(state,pk,marker['rmlManifestSha256'],Path(marker['rmlManifest']))
    if not manifest_path.is_file() or owner.sha(manifest_path)!=marker['rmlManifestSha256']:
        return dict(record,status='retained-manifest-unavailable')
    original=owner.read(manifest_path).get('runnerHistoryReconciliation')
    legacy=not original and pk in contract.get('legacyEvidenceGames',[])
    if not original and not legacy:return dict(record,status='retained-history-census-unavailable')
    source_isolation = None
    if not legacy and original.get('sourceConsistency') != 'consistent':
        evidence = owner.module(owner.HERE/'admission-evidence.py', 'history_isolation_evidence')
        promotion = owner.I.validated_promotion_record(state,marker_path,pk,owner.I.query_index_contract_admission())
        witness = evidence.retained_raw_witness(state,promotion)
        if witness is None:
            return dict(record,reason='incomplete-source-without-retained-witness')
        raw = Path(witness['path']).read_bytes()
        if owner.hashlib.sha256(raw).hexdigest() != witness['sha256']:
            raise ValueError('Retained history-isolation source changed')
        current = owner.H.CONTEXT.personal_runner_histories(raw, previous=original)
        if not current.get('sourceIssueIsolationDecision') or not current['histories']:
            return dict(record,reason='source-inconsistency-still-blocks-histories')
        source_isolation = dict(decision=current['sourceIssueIsolationDecision'],
            sourceWitness=witness,excludedSourceHalves=current['excludedSourceHalves'])
    # The request names the accepted history-selector baseline, not the actual
    # executor. checked_context verifies its transitive history dependencies
    # before inspection; execution/proof artifacts retain the actual code hash.
    # Unrelated context edits must not replace this already completed request.
    request=dict(gamePk=pk,promotionManifestSha256=record['identity'][0],
        rmlManifestSha256=marker['rmlManifestSha256'],contextBuilderSha256=contract['contextBuilderSha256'],
        scopeDecision=SCOPE,historyFailures=[dict(inning=r['inning'],half=r['half'],issues=r['issues'])
            for r in (original or {}).get('withheldHistories',[])],boundaryIssues=(original or {}).get('boundaryIssues',[]))
    if legacy:request['legacyHistoryEvidence']=True
    if source_isolation:request['retainedSourceIssueIsolation']=source_isolation
    request_key=owner.hashlib.sha256(owner.json.dumps(request,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    request_path=inventory_path(state).parent/pk/(request_key+'.json')
    if not request_path.is_file():owner.atomic(request_path,request)
    elif owner.read(request_path)!=request:raise ValueError('Recorded history repair request changed')
    request_sha=owner.sha(request_path)
    # A source-recovery attempt keeps the same semantic scope and original
    # request. Do not replace it with the conflicted retained witness again.
    if previous.get('sourceRecovery') and previous.get('repairRequest'):
        retry=Path(previous['repairRequest'])
        if (retry.is_file() and owner.sha(retry)==previous.get('repairRequestSha256')
                and {k:v for k,v in owner.read(retry).items() if k!='recoverRetainedSourceSha256'}==request):
            return {**previous,'identity':record['identity'],'checkedAtUtc':record['checkedAtUtc']}
    # Reinspection of metadata must not recreate an already selected request,
    # whose transient source may have been retired after successful promotion.
    if (previous.get('status')=='selected'
            and previous.get('case',{}).get('repairRequestSha256')==request_sha
            and (previous['case'].get('legacyHistoryEvidence') or previous['case'].get('graphHistoryInspection'))):
        return {**previous,**record,'status':'selected'}
    if (previous.get('status')=='failed' and previous.get('repairRequestSha256')==request_sha
            and previous.get('diagnostics',{}).get('kind')=='retained-history-conflict'):
        return {**previous,**record,'status':'failed'}
    return dict(record,status='awaiting-source',promotionManifest=str(marker_path),
        repairRequest=str(request_path),repairRequestSha256=request_sha,
        queuedAtUtc=previous.get('queuedAtUtc',owner.TX.now()))


def inspect_promotions(owner,state,excluded,limit=100):
    """Bounded metadata progress even while selected jobs wait for execution."""
    excluded = set(excluded) | set(owner.SCOPE.excluded_games(state))
    data=inventory(owner,state);version=fingerprint(owner);inspected=0
    contract=owner.read(owner.SELECTION)
    checked_context(owner,contract)
    priority=priority_games(owner,contract)
    directories=sorted((state/'pipeline/evidence/nifi/game-promotion').glob('*'),
        key=lambda p:(p.name not in priority,p.name not in contract.get('legacyEvidenceGames',[]),p.name in data['games'],p.name))
    for directory in directories:
        pk=directory.name
        if not directory.is_dir() or not pk.isdecimal() or pk in excluded:continue
        markers=list(directory.glob('*.json'))
        if not markers:continue
        marker_path=max(markers,key=lambda p:(owner.read(p)['promotedAtUtc'],p.name))
        identity=[owner.sha(marker_path),version]
        previous=data['games'].get(pk,{})
        receipt_retry=(previous.get('status')=='failed' and previous.get('error')==RECEIPT_SCOPE_ERROR
            and not previous.get('receiptScopeRetry'))
        if previous.get('identity')==identity and not receipt_retry:continue
        inspected+=1
        try:
            data['games'][pk]=inspect_record(owner,state,marker_path,contract,data['games'].get(pk,{}))
            if receipt_retry:data['games'][pk]['receiptScopeRetry']='retained-source-copy-v1'
        except Exception as error:
            data['games'][pk]=dict(identity=identity,checkedAtUtc=owner.TX.now(),status='failed',error=str(error))
        if inspected>=limit:break
    if inspected:owner.atomic(inventory_path(state),data)
    return dict(inspectedGames=inspected,awaitingSource=sum(r.get('status')=='awaiting-source' for r in data['games'].values()))


def discover(owner,state,excluded,limit=25,priority_only=False):
    """Prepare one queued source; inspection is also called independently."""
    excluded = set(excluded) | set(owner.SCOPE.excluded_games(state))
    inspect_promotions(owner,state,excluded,limit)
    data=inventory(owner,state)
    def recoverable(record):
        return (record.get('status')=='failed' and not record.get('sourceRecovery')
            and record.get('diagnostics',{}).get('kind')=='retained-history-conflict'
            and record.get('sourceWitness',{}).get('kind')=='retained-response-copy')
    legacy_games=set(owner.read(owner.SELECTION).get('legacyEvidenceGames',[]))
    priority=priority_games(owner)
    pending=sorted(((pk,r) for pk,r in data['games'].items()
        if pk not in excluded and (not priority_only or pk in priority)
        and (r.get('status')=='awaiting-source' or recoverable(r))),
        key=lambda item:(item[0] not in priority,not recoverable(item[1]),item[0] not in legacy_games,
            item[1].get('queuedAtUtc',item[1]['checkedAtUtc']),item[0]))
    version=fingerprint(owner)
    for pk,record in pending:
        if record['identity'][1]!=version and not recoverable(record):continue
        history=None;original=None;raw=None
        try:
            marker_path=Path(record.get('promotionManifest',''))
            if not marker_path.is_file():
                markers=list((state/'pipeline/evidence/nifi/game-promotion'/pk).glob('*.json'))
                marker_path=next(p for p in markers if owner.sha(p)==record['identity'][0])
            latest=max(marker_path.parent.glob('*.json'),key=lambda p:(owner.read(p)['promotedAtUtc'],p.name))
            if latest!=marker_path or owner.sha(marker_path)!=record['identity'][0]:
                continue  # The next metadata pass selects the new promotion.
            marker=owner.read(marker_path)
            promotion=owner.I.validated_promotion_record(state,marker_path,pk,owner.I.query_index_contract_admission())
            manifest_path=owner.I.retained_artifact(state,pk,marker['rmlManifestSha256'],Path(marker['rmlManifest']))
            if owner.sha(manifest_path)!=marker['rmlManifestSha256']:raise ValueError('Retained history manifest changed')
            manifest=owner.read(manifest_path);original=manifest.get('runnerHistoryReconciliation')
            request_path=Path(record['repairRequest'])
            if owner.sha(request_path)!=record['repairRequestSha256']:raise ValueError('Recorded history repair request changed')
            legacy=owner.read(request_path).get('legacyHistoryEvidence') is True
            if legacy and (original or pk not in legacy_games):
                raise ValueError('Legacy evidence request differs from its named missing-census scope')
            if recoverable(record):
                prior_request=request_path
                request=dict(owner.read(prior_request),recoverRetainedSourceSha256=record['sourceWitness']['sha256'])
                key=owner.hashlib.sha256(owner.json.dumps(request,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                request_path=prior_request.parent/(key+'.json')
                if not request_path.is_file():owner.atomic(request_path,request)
                elif owner.read(request_path)!=request:raise ValueError('History recovery request changed')
                record.update(sourceRecovery=dict(originalRequest=str(prior_request),
                    originalRequestSha256=record['repairRequestSha256'],conflictedWitness=record['sourceWitness'],
                    reason=record['error'],diagnostics=record['diagnostics']),
                    repairRequest=str(request_path),repairRequestSha256=owner.sha(request_path),
                    identity=[record['identity'][0],version],status='awaiting-source',
                    queuedAtUtc=owner.TX.now(),promotionManifest=str(marker_path))
                recovery_path=request_path.with_suffix('.recovery.json')
                if not recovery_path.is_file():owner.atomic(recovery_path,record['sourceRecovery'])
                elif owner.read(recovery_path)!=record['sourceRecovery']:raise ValueError('History recovery evidence changed')
                owner.atomic(inventory_path(state),data)  # Named scope precedes the one new acquisition.
            witness=source(owner,state,promotion,request_path,
                **({'require_receipt':True} if record.get('receiptScopeRetry') else {}))
            record.update(sourceWitness=witness,identity=[record['identity'][0],version])
            raw=Path(witness['path']).read_bytes()
            execution=retained_execution_scope(owner,pk)
            if legacy:
                selected=[]  # Evidence-only: no old census, no RML selection.
            else:
                history=owner.H.CONTEXT.personal_runner_histories(raw)
                owner.H.CONTEXT.verify_runner_history_correction(history,original)
                previous={h['lifetimeKey'] for h in original['histories']}
                eligible, outside = bounded_repair_histories(owner.read(owner.SELECTION),pk,witness['sha256'],history,original)
                if execution:
                    if not set(execution['historyKeys'])<={h['lifetimeKey'] for h in eligible}:
                        raise ValueError('Named retained history selection no longer supplies its exact keys')
                    eligible=[h for h in eligible if h['lifetimeKey'] in execution['historyKeys']]
                if outside:record['outsideRetrospectiveScope']=outside
                else:record.pop('outsideRetrospectiveScope',None)
                absent=missing_graph_histories(owner,promotion,eligible)
                selected=[h for h in eligible if h['lifetimeKey'] in absent
                    or (not execution and h['lifetimeKey'] not in previous)]
                if outside and not selected:
                    record.update(status='not-applicable',reason='outside-named-history-repair-scope')
                    owner.atomic(inventory_path(state),data)
                    return None
            case=dict(gamePk=pk,selectionRepair='H3',discovered=True,inputSha256=promotion['rawSha256'] if legacy else original['inputSha256'],
                sourceSha256=witness['sha256'],sourceWitness=witness,promotionManifestSha256=record['identity'][0],
                selectedHistoryKeys=sorted(h['lifetimeKey'] for h in selected),
                halves=[dict(inning=i,half=h) for i,h in sorted({(int(h['inning']),h['half']) for h in selected})],
                repairRequest=str(request_path),repairRequestSha256=owner.sha(request_path))
            if legacy:case['legacyHistoryEvidence']=True
            else:case['graphHistoryInspection']=dict(promotionManifestSha256=record['identity'][0],
                absentHistoryKeys=absent,inspectedHistoryKeys=sorted(h['lifetimeKey'] for h in history['histories']))
            if execution:case['retrospectiveExecution']=execution
            if selected:owner.select_history(manifest,case,raw)
            record.update(status='selected',case=case,checkedAtUtc=owner.TX.now())
            for key in ('error','diagnostics','diagnosticError'):record.pop(key,None)
            owner.atomic(inventory_path(state),data)
            return pk
        except Exception as error:
            record.update(status='failed',error=str(error))
            if history is not None:
                try:record['diagnostics']=conflict_details(owner,raw,original,history)
                except Exception as diagnostic_error:record['diagnosticError']=str(diagnostic_error)
            # Preserve source and terminal evidence. An unrelated game still
            # gets its next bounded tick; never reacquire this failed input.
        owner.atomic(inventory_path(state),data)
        return None
    return None


if __name__=='__main__':
    import argparse
    import importlib.util
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-root',type=Path,required=True);args=parser.parse_args()
    spec=importlib.util.spec_from_file_location('history_inspection_owner',Path(__file__).with_name('targeted-history-addition.py'))
    owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
    print(owner.json.dumps(inspect_promotions(owner,args.state_root,owner.discovery_exclusions(args.state_root))))
