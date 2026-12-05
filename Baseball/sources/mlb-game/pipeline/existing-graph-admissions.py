"""Run existing admission profiles against existing RDF and retained input.

The validation response may be newer than the graph's original input. Keep both
identities explicit. Passing SHACL, not a source revision or matching score,
establishes conformance. No graph mutation or RML execution belongs here.
"""
from pathlib import Path

SHORT={'batting':'b1','scoring-run':'e1','runner-resolution':'c2',
       'pitch-count':'m3','runner-boundary':'b2','defensive':'d1'}


def fingerprint(evidence,adapter):
    return evidence.hashlib.sha256(Path(__file__).read_bytes()+adapter.fingerprint().encode()).hexdigest()


def path_for(evidence,state,promotion,family,adapter):
    return evidence.refresh_path(state,promotion,SHORT[family],fingerprint(evidence,adapter))


def prior_owner_receipt(evidence,state,promotion,family,adapter):
    """A loader edit does not invalidate the same source-owned SHACL result."""
    root=path_for(evidence,state,promotion,family,adapter).parent.parent
    producer=adapter.fingerprint();candidates=[]
    for receipt in root.glob(promotion['promotionManifestSha256']+'-*/'+SHORT[family]+'.receipt.json'):
        path=receipt.with_name(SHORT[family]+'.json')
        proof=evidence.read(path);original=proof.get('sourceProducerSha256')
        if original!=producer:
            if family not in {'pitch-count','defensive','runner-boundary'}:continue
            if family=='pitch-count' and proof.get('status')!='admitted':continue
            reuse=evidence.code_equivalence(family,original,producer)
            expected={'pitch-count':'unchanged-count-dependencies','defensive':'unchanged-defensive-dependencies',
                      'runner-boundary':'prior-stricter-placement-boundary'}[family]
            if not reuse or reuse['kind']!=expected:continue
        version=proof.get('implementationSha256','')
        if path.parent.name!=promotion['promotionManifestSha256']+'-'+version:
            raise ValueError('Existing graph admission owner identity changed')
        candidates.append((proof.get('status')!='admitted',str(path),path,version,original))
    if not candidates:return None
    _,_,path,version,producer=min(candidates)
    return path,version,producer


def load(evidence,state,promotion,family,adapter):
    path=path_for(evidence,state,promotion,family,adapter);receipt=path.with_suffix('.receipt.json')
    version=fingerprint(evidence,adapter);producer=adapter.fingerprint()
    if not receipt.is_file():
        compatibility=evidence.read(evidence.COMPATIBILITY_PATH)
        context=evidence.sha(evidence.ROOT/'scripts/pipeline/prepare-rml-context.py')
        candidates=[]
        for repair in reversed(list(compatibility.values())):
            if not isinstance(repair,dict):continue
            entry=repair.get('independentProofs',{}).get(family,{})
            if entry.get('currentImplementationSha256')==version and context==repair.get('currentContextSha256'):
                candidates.extend(entry.get('previous',[]) or [entry])
                parent=repair.get('previousRepair')
                while parent:
                    inherited=compatibility[parent]
                    older=inherited.get('independentProofs',{}).get(family,{})
                    candidates.extend(dict(item,requiresOriginalAdmission=(
                        entry.get('requiresOriginalAdmission',False) or item.get('requiresOriginalAdmission',False)))
                        for item in older.get('previous',[]))
                    parent=inherited.get('previousRepair')
        for entry in candidates:
            candidate=evidence.refresh_path(state,promotion,SHORT[family],entry['previousImplementationSha256'])
            if candidate.with_suffix('.receipt.json').is_file():
                # Expanded selection cannot reuse an older negative result as
                # the answer to the newly supported source case.
                if entry.get('requiresOriginalAdmission') and evidence.read(candidate).get('status')!='admitted':
                    continue
                version=entry['previousImplementationSha256'];producer=entry['previousSourceProducerSha256']
                path=candidate;receipt=path.with_suffix('.receipt.json');break
        else:
            retained=prior_owner_receipt(evidence,state,promotion,family,adapter)
            if retained is None:return None
            path,version,producer=retained;receipt=path.with_suffix('.receipt.json')
    record=evidence.read(receipt)
    if record.get('artifactType')!='baseballo-admission-evidence-refresh' or record.get('rdfChanged') is not False:
        raise ValueError('Existing graph admission receipt contract changed')
    if record.get('promotionManifestSha256')!=promotion['promotionManifestSha256'] or record.get('proofSha256')!=evidence.sha(path):
        raise ValueError('Existing graph admission receipt changed')
    proof=evidence.read(path)
    expected=dict(artifactType='baseballo-'+family+'-admission',contractVersion=1,
        gamePk=promotion['gamePk'],graph=promotion['authoritativeGraph'],
        authoritativeRdfSha256=promotion['authoritativeRdfSha256'],promotionSourceSha256=promotion['rawSha256'],
        implementationSha256=version,sourceProducerSha256=producer)
    if any(proof.get(k)!=v for k,v in expected.items()):raise ValueError('Existing graph admission belongs to another input')
    for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
        if key in proof and evidence.sha(path.with_suffix(suffix))!=proof[key]:
            raise ValueError('Existing graph validation artifact changed')
    source=evidence.read(path.with_suffix('.source.json'))
    if family=='pitch-count' and not adapter.ordered_pitch_endpoints(source):return None
    if (family=='runner-resolution' and producer!=adapter.fingerprint()
            and not evidence.retained_runner_identity_matches(source)):return None
    if source.get('sourceSha256')!=proof.get('sourceSha256') or source.get('gamePk')!=promotion['gamePk']:
        raise ValueError('Existing graph source witness differs from its census')
    if proof.get('status')=='admitted' and not all(proof.get(k) for k in
            ('sourceReconciled','graphConforms','sourceCensusSha256','shapeSha256','reportSha256')):
        raise ValueError('Existing graph admission lacks conformance evidence')
    if family=='defensive' and proof.get('status')=='admitted' and proof.get('populationComplete') is not True:
        raise ValueError('Existing graph defensive population is incomplete')
    if family=='defensive' and proof.get('graphConforms') is True and not all(proof.get(k) for k in
            ('sourceCensusSha256','shapeSha256','reportSha256')):
        raise ValueError('Existing graph defensive conformance lacks retained artifacts')
    evidence.checked_marker(promotion)
    return dict(proof,proofSha256=record['proofSha256'])


def validate(evidence,state,promotion,witness,rdf,session,java,classpath):
    """One already loaded graph; unchanged source-owned census and SHACL code."""
    source_path=Path(witness['path']);raw=source_path.read_bytes()
    if evidence.hashlib.sha256(raw).hexdigest()!=witness['sha256']:
        raise ValueError('Retained source response changed')
    results=[]
    for family in SHORT:
        adapter=evidence.module(evidence.HERE/(family+'-admission.py'),'existing_graph_'+family.replace('-','_'))
        existing=evidence.load(adapter,state,promotion,family)
        if existing.get('status')=='admitted' or load(evidence,state,promotion,family,adapter) is not None:continue
        version=fingerprint(evidence,adapter);output=path_for(evidence,state,promotion,family,adapter)
        owner=getattr(adapter,'B',adapter);original=owner.module
        original_census=adapter.census
        if family=='batting':
            retained=evidence.PLAYER_PARTICIPATION.retained_source(evidence,state,promotion)
            if retained and retained[0].get('retainedBatterActIdentities'):
                adapter.census=lambda data,game:adapter.preserve_batter_identities(
                    retained[0],original_census(data,game))
        owner.module=lambda path,name,loader=original: session if Path(path).name=='validate-shacl.py' else loader(path,name)
        try:
            proof=adapter.prove(raw=raw,game_pk=promotion['gamePk'],rdf_path=rdf,
                output=output,java=java,classpath=classpath)
        finally:
            owner.module=original
            adapter.census=original_census
        if fingerprint(evidence,adapter)!=version or evidence.sha(source_path)!=witness['sha256']:
            raise ValueError('Existing graph validation inputs changed')
        # Preserve the original graph identity and this export's separate byte
        # hash. Never label the newer response as the original promotion input.
        proof.update(validationExportSha256=proof['authoritativeRdfSha256'],
            authoritativeRdfSha256=promotion['authoritativeRdfSha256'],
            promotionSourceSha256=promotion['rawSha256'],sourceProducerSha256=adapter.fingerprint(),
            implementationSha256=version,retainedSourceEvidence=witness)
        evidence.atomic(output,proof)
        results.append((output,family,proof['status']))
    # Receipts are committed only by the caller after its final current-graph check.
    return results


def commit(evidence,promotion,results):
    for output,_,_ in results:
        evidence.atomic(output.with_suffix('.receipt.json'),dict(artifactType='baseballo-admission-evidence-refresh',
            promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=evidence.sha(output),rdfChanged=False))
