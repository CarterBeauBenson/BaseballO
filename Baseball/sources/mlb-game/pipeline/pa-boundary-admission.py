"""Independent C1/C2 PA admission, preserving every half-history dependency."""
from pathlib import Path
from rdflib import Graph,Namespace,RDF,URIRef
import ast
import importlib.util
import os
import tempfile

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('pa_boundary_contract',HERE/'runner-boundary-admission.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
SHAPE=HERE.parent/'shacl/pa-boundary-admission.ttl'
BASE=Namespace(B.B.BASE);OBO=Namespace('http://purl.obolibrary.org/obo/');SH=Namespace('http://www.w3.org/ns/shacl#')
OVERLAP_DECISION='archive/design-records/metric-repair-scope-2026-09-30/answers.md'
PREVIOUS_SOURCE_SELECTION='e3bfc417a834bf1df788f81eb772da9ed32615b285369d550262e4f4915941a5'


class LinkedProofChanged(ValueError):
    """The parent cannot use this dependency; its owner must check it anew."""


def fingerprint():
    return B.B.sha(Path(__file__).read_bytes()+SHAPE.read_bytes()+B.fingerprint().encode())


def previous_fingerprints():
    """The exact pre-C4 PA check, subject to the source-aware placement refusal."""
    text=Path(__file__).read_text(encoding='utf-8')
    nodes=[node for node in ast.parse(text).body if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))
        or node.name not in {'fingerprint','previous_fingerprints'}]
    if (B.B.sha('\n'.join(ast.get_source_segment(text,node) for node in nodes).encode())!='f4ab0f54cd0d74573a2e99ec58707cc47079e62241765188b56028ce7311a9ed'
            or B.B.sha(SHAPE.read_bytes())!='f85a2c021fa2c0df303aa3614ef6489f2415a4871194c19cadb159fd0b14fe9e'
            or '41d42cb12101d07ce85d835c53bfbc9dca5f8036af6eb9eead5c30173f2800eb' not in B.previous_fingerprints()):return ()
    return ('1a7685c4c6ddd6966cd48a856bf3c58aaa122eab44f4037ab8635309090385c8',)


def needs_overlap_refresh(proof):
    """Only retry older PAs whose sole source blocker is header overlap."""
    if not proof or proof.get('implementationSha256')==fingerprint():return False
    return any(p.get('status')=='withheld' and p.get('issues') and all(
        i.get('code')=='UNSUPPORTED_PA_START_BOUNDARY'
        and i.get('detail',{}).get('code')=='AMBIGUOUS_PA_TIME_ORDER'
        for i in p['issues']) for p in proof.get('plateAppearances',[]))


def retained_source(evidence,state,promotion):
    # The owning check binds this census to the exact promotion and RDF.
    # Whole-game withholding does not invalidate a reconciled half: retain
    # every current source issue and let the independent PA SHACL decide.
    current=evidence.EXISTING_GRAPH.load(evidence,state,promotion,'runner-boundary',B)
    if current is not None:
        path=evidence.refresh_path(state,promotion,'b2',current['implementationSha256'])
        census=path.with_suffix('.source.json')
        if evidence.sha(census)!=current.get('sourceCensusSha256'):
            raise ValueError('Current PA boundary census changed')
        source=evidence.read(census)
        if source.get('gamePk')!=promotion['gamePk'] or source.get('sourceSha256')!=current.get('sourceSha256'):
            raise ValueError('Current PA boundary census belongs to another source')
        return source,dict(kind='checked-boundary-census',path=str(census),sha256=evidence.sha(census),
                           boundaryProofSha256=current['proofSha256'])
    marker=evidence.checked_marker(promotion);path=Path(marker.get('runnerBoundaryAdmission',''))
    owner=(Path(state)/'pipeline/evidence/mlb-game'/promotion['gamePk']).resolve()
    if not path.is_file():return None
    if not path.resolve().is_relative_to(owner) or evidence.sha(path)!=marker.get('runnerBoundaryAdmissionSha256'):
        raise ValueError('Retained PA boundary proof changed')
    proof=evidence.read(path);census=path.with_suffix('.source.json')
    if (proof.get('sourceSha256')!=promotion['rawSha256'] or proof.get('gamePk')!=promotion['gamePk']
            or proof.get('authoritativeRdfSha256')!=promotion['authoritativeRdfSha256']):return None
    version=proof.get('implementationSha256')
    if version!=B.fingerprint() and evidence.code_equivalence('runner-boundary',version,B.fingerprint()) is None:return None
    if evidence.sha(census)!=proof.get('sourceCensusSha256'):raise ValueError('Retained PA boundary census changed')
    source=evidence.read(census)
    if source.get('gamePk')!=promotion['gamePk'] or source.get('sourceSha256')!=promotion['rawSha256']:
        raise ValueError('Retained PA boundary census belongs to another source')
    return source,dict(kind='promoted-boundary-census',path=str(census),sha256=evidence.sha(census))


def needs_source_refresh(evidence,state,promotion,proof):
    """Retry stale negative expectations, preserving successful old reports."""
    selected=retained_source(evidence,state,promotion)
    if not proof or proof.get('implementationSha256')!=fingerprint():
        # The participation owner may finish before B2 has produced its C4
        # census. A later ready anchor must still reach the ordinary PA check.
        if selected and needs_placement_refresh(selected[0],proof):return True
    if not proof or not any(p.get('status')=='withheld' for p in proof.get('plateAppearances',[])):return False
    return selected is not None and selected[1]['sha256']!=proof.get('retainedSourceEvidence',{}).get('sha256')


def needs_placement_refresh(source,proof):
    members={p['plateAppearance']:p for p in (proof or {}).get('plateAppearances',[])}
    return any(members.get(pa,{}).get('metricPlacementDecision')!=B.C4_DECISION
        or members[pa].get('metricPlacementHistories')!=sorted(p['history'] for p in placements)
        for pa,placements in B.metric_placement_boundaries(source).items())


def source_issues(source,pa,half):
    issues=[]
    placements={p['anchor'] for p in B.metric_placement_boundaries(source).get(pa,[])}
    for issue in source.get('issues',[]):
        code=issue['code'];detail=issue.get('detail',{})
        if code=='INCOMPLETE_PERSONAL_HISTORIES':
            expected=source['game']+'/inning/'+str(detail.get('inning'))+'/'+str(detail.get('half'))
            if detail.get('inning') is None or detail.get('half') is None or expected==half:issues.append(issue)
        elif code in {'UNSUPPORTED_PA_START_BOUNDARY','INCOMPLETE_AWARD_ATTRIBUTION','UNRESOLVED_NONAWARD_MOVEMENT',
                      'UNRESOLVED_AGGREGATE_CONTACT_ATTRIBUTION'}:
            # Q2: overlapping PA regions do not require disjoint endpoints.
            # All independently reconciled half histories, transitions, outs,
            # reviews, substitutions and graph constraints remain mandatory.
            # An unresolved half still contributes its own blocking issue above.
            if code=='UNSUPPORTED_PA_START_BOUNDARY' and detail.get('code')=='AMBIGUOUS_PA_TIME_ORDER':
                continue
            if (code=='UNSUPPORTED_PA_START_BOUNDARY' and detail.get('code')=='C3_ADMINISTRATIVE_BASE_BOUNDARY'
                    and detail.get('anchor') in placements):
                continue  # C4 metric anchor; the physical B2 issue stays retained.
            index=detail.get('atBatIndex') if code=='UNSUPPORTED_PA_START_BOUNDARY' else issue.get('atBatIndex')
            if index is None or source['game']+'/plate-appearance/'+str(index)==pa:issues.append(issue)
        else:issues.append(issue)  # Unknown scope is never silently localized.
    return issues


def shape_text(source,halves):
    texts=['@prefix sh: <http://www.w3.org/ns/shacl#> .'];members=[]
    placements=B.metric_placement_boundaries(source)
    for boundary in source['boundaries']:
        pa=boundary['pa'];half=halves.get(pa)
        issues=source_issues(source,pa,half) if half else [dict(code='PA_HALF_MEMBERSHIP')]
        member=dict(plateAppearance=pa,status='withheld' if issues else 'pending',issues=issues)
        overlap=[i for i in source.get('issues',[]) if i.get('code')=='UNSUPPORTED_PA_START_BOUNDARY'
            and i.get('detail',{}).get('code')=='AMBIGUOUS_PA_TIME_ORDER'
            and source['game']+'/plate-appearance/'+str(i['detail'].get('atBatIndex'))==pa]
        if overlap:member.update(boundaryEvidenceDecision=OVERLAP_DECISION,clockOverlaps=overlap)
        members.append(member)
        if issues:continue
        if placements.get(pa):
            member.update(metricPlacementDecision=B.C4_DECISION,
                metricPlacementHistories=sorted(p['history'] for p in placements[pa]))
        selected=dict(source,boundaries=[boundary],
            histories=[h for h in source['histories'] if source['game']+'/inning/'+str(h['inning'])+'/'+h['half']==half],
            awards=[a for a in source.get('awards',[]) if a['award']==pa+'/result'])
        original=B.SHAPE
        try:
            B.SHAPE=SHAPE
            text=B.shape_text(selected)
        finally:B.SHAPE=original
        shape='urn:baseballo:validation:pa-boundary:'+pa.rsplit('/',1)[-1]
        # These remaining parameters only identify validation targets/scopes.
        for key,value in [('SHAPE',shape),('PA',pa),('HALF',half)]:text=text.replace('__'+key+'__',value)
        member['shape']=shape;texts.append(text)
    return '\n'.join(texts),members


def snapshot_path(evidence,state,promotion,version,proof_sha):
    key=B.B.sha((promotion['promotionManifestSha256']+'\n'+version+'\n'+proof_sha).encode())
    return Path(state)/'pipeline/evidence/mlb-game'/promotion['gamePk']/'admission-refresh'/('pa-'+key)/'pa.json'


def retain_snapshot(evidence,state,promotion,output,result):
    """Publish immutable child evidence before a player proof can link it."""
    proof_sha=evidence.sha(output)
    target=snapshot_path(evidence,state,promotion,result['implementationSha256'],proof_sha)
    target.parent.mkdir(parents=True,exist_ok=True)
    for suffix in ('.source.json','.shapes.ttl','.report.ttl','.json'):
        source=output.with_suffix(suffix);destination=target.with_suffix(suffix)
        if destination.exists():
            if evidence.sha(destination)!=evidence.sha(source):
                raise LinkedProofChanged('PA boundary snapshot changed')
        else:
            temporary=None
            try:
                with tempfile.NamedTemporaryFile('wb',dir=destination.parent,
                        prefix=destination.name+'.',suffix='.pending',delete=False) as stream:
                    temporary=Path(stream.name)
                    stream.write(source.read_bytes());stream.flush();os.fsync(stream.fileno())
                # The owning game lock serializes writers. Windows rename
                # also refuses to replace a destination created meanwhile.
                try:temporary.rename(destination)
                except FileExistsError:
                    if evidence.sha(destination)!=evidence.sha(source):
                        raise LinkedProofChanged('PA boundary snapshot changed')
            finally:
                if temporary is not None:temporary.unlink(missing_ok=True)
    return dict(result,path=str(target),proofSha256=proof_sha)


def prove(evidence,state,promotion,rdf,session,java,classpath,raw_witness=None):
    retained=retained_source(evidence,state,promotion)
    if retained is None:
        if not raw_witness:return None
        path=Path(raw_witness['path']);raw=path.read_bytes()
        if B.B.sha(raw)!=raw_witness['sha256']:raise ValueError('PA boundary witness changed')
        source=B.census(raw,promotion['gamePk']);witness=raw_witness
    else:source,witness=retained
    data=Graph().parse(rdf);halves={}
    for pa in data.subjects(RDF.type,BASE.PlateAppearance):
        values={str(h) for h in data.objects(pa,OBO.BFO_0000132) if (h,RDF.type,BASE.HalfInning) in data}
        if len(values)==1:halves[str(pa)]=next(iter(values))
    del data
    text,members=shape_text(source,halves)
    # A retry can use a newer retained census, and serialized SHACL reports
    # can have different blank-node labels. Neither may overwrite a child
    # still referenced by an already published player proof.
    with tempfile.TemporaryDirectory(prefix='pa-boundary-proof-') as temporary:
        return prove_snapshot(evidence,state,promotion,rdf,session,java,classpath,
            source,witness,text,members,Path(temporary)/'pa.json')


def prove_snapshot(evidence,state,promotion,rdf,session,java,classpath,source,witness,text,members,output):
    shapes=output.with_suffix('.shapes.ttl');shapes.write_text(text,encoding='utf-8',newline='\n')
    _,report,_=session.validate_with_jena(data_path=rdf,shape_path=shapes,java=java,classpath=classpath,max_heap='384m')
    failures={str(n) for n in report.objects(None,SH.sourceShape)}
    for member in members:
        if member['status']!='pending':continue
        member['status']='withheld' if member['shape'] in failures else 'admitted'
        if member['status']=='withheld':member['issues'].append(dict(code='PA_BOUNDARY_GRAPH_CONFORMANCE'))
        member.pop('shape')
    evidence.atomic(output.with_suffix('.source.json'),source)
    report_path=output.with_suffix('.report.ttl');report.serialize(destination=report_path,format='turtle')
    if evidence.sha(Path(witness['path']))!=witness['sha256']:raise ValueError('PA boundary witness changed during validation')
    result=dict(implementationSha256=fingerprint(),sourceCensusSha256=evidence.sha(output.with_suffix('.source.json')),
        shapeSha256=evidence.sha(shapes),reportSha256=evidence.sha(report_path),retainedSourceEvidence=witness,
        sourceSha256=source['sourceSha256'],plateAppearances=members)
    evidence.atomic(output,result)
    return retain_snapshot(evidence,state,promotion,output,result)


def verify(evidence,state,promotion,proof):
    if not proof:return
    version=proof.get('implementationSha256')
    known=[fingerprint(),*evidence.prior_versions('pa',fingerprint())]
    for previous in previous_fingerprints():
        known.extend([previous,*evidence.prior_versions('pa',previous)])
    if version not in known:
        raise ValueError('PA boundary producer is not compatible')
    path=Path(proof.get('path',''))
    allowed={evidence.refresh_path(state,promotion,'pa',version).resolve(),
        snapshot_path(evidence,state,promotion,version,proof.get('proofSha256','')).resolve()}
    if (path.resolve() not in allowed or not path.is_file()
            or proof.get('proofSha256')!=evidence.sha(path)
            or proof.get('implementationSha256')!=version):
        raise LinkedProofChanged('PA boundary admission changed')
    stored=evidence.read(path)
    if stored!={k:v for k,v in proof.items() if k not in {'path','proofSha256'}}:
        raise LinkedProofChanged('PA boundary admission differs from parent proof')
    for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
        artifact=path.with_suffix(suffix)
        if not artifact.is_file() or evidence.sha(artifact)!=proof.get(key):
            raise LinkedProofChanged('PA boundary artifact changed')
    source=evidence.read(path.with_suffix('.source.json'))
    if source.get('gamePk')!=promotion['gamePk'] or source.get('sourceSha256')!=proof.get('sourceSha256'):
        raise ValueError('PA boundary source identity changed')
    if version!=fingerprint() and needs_placement_refresh(source,proof):
        # The original report remains intact. Its roster parent can be reused,
        # but an older empty-boundary interpretation cannot supply C4 values.
        raise ValueError('PA boundary producer is not compatible')
