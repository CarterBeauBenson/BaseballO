"""NiFi's E1 complete runner-resolution census, separate from attribution.

Source numbers and identities bind SHACL only. Serving receives validation
provenance and calculates from promoted RDF, never from this source census.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

from rdflib import Graph

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('resolution_admission_support', HERE/'batting-admission.py')
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
SHAPE = HERE.parent/'shacl/runner-resolution-admission.ttl'
STEAL_TYPES={'stolen_base_2b','stolen_base_3b','stolen_base_home',
             'caught_stealing_2b','caught_stealing_3b','caught_stealing_home'}


def fingerprint():
    paths = [Path(__file__), SHAPE, CONTEXT_PATH, HERE/'batting-admission.py',
             HERE/'reconcile-metric-source.py', ROOT/'scripts/pipeline/validate-shacl.py']
    return B.sha('\n'.join(p.relative_to(ROOT).as_posix()+':'+B.sha(p.read_bytes()) for p in paths).encode())


# Share the exact source-selection rule with C1; no independently drifting
# interpretation of the same empty source record. The context builder is
# pinned by runtime semantic admission and included in this proof fingerprint.
CONTEXT_PATH = ROOT/'scripts/pipeline/prepare-rml-context.py'
CONTEXT = B.module(CONTEXT_PATH, 'runner_record_context')
nonmovement_strikeout_records = CONTEXT.nonmovement_strikeout_records

def census(raw, game_pk):
    game_pk = B.identity(int(game_pk))
    source = B.SOURCE.reconcile(raw, game_pk)
    doc = json.loads(raw)
    game = B.BASE+'data/game/'+game_pk
    issues = [dict(code='SOURCE_RECONCILIATION', detail=i) for i in source['blockingIssues']]
    resolutions, nonmovements, observations = [], [], []
    histories=CONTEXT.personal_runner_histories(raw)
    for play in doc['liveData']['plays']['allPlays']:
        pa = str(play['atBatIndex'])
        empty_records = nonmovement_strikeout_records(play)
        aliases = CONTEXT.canonical_runner_observations(play)
        for canonical in sorted(set(aliases.values())):
            indices = [canonical, *(i for i,c in aliases.items() if c == canonical)]
            suffix = pa+'/'+str(canonical)
            observations.append(dict(pa=game+'/plate-appearance/'+pa,
                canonicalRunnerIndex=canonical, runnerIndexes=sorted(indices),
                records=[dict(record=game+'/runner-record/'+pa+'/'+str(i),runnerIndex=i,
                    sourceRecordSha256=B.sha(json.dumps(play['runners'][i],sort_keys=True,separators=(',',':')).encode()))
                    for i in sorted(indices)],
                about=[game+'/runner-act/movement/'+suffix,game+'/runner-episode/'+suffix,
                    game+'/runner-resolution/reach/'+suffix,game+'/judgment/safe/'+suffix,game+'/decision/safe/'+suffix]))
        independent={r['runnerIndex'] for r in CONTEXT.defensive_indifference_evidence(play,histories)}
        for index, row in enumerate(play['runners']):
            if index in aliases:
                continue
            if index in empty_records:
                nonmovements.append(dict(pa=game+'/plate-appearance/'+pa,runnerIndex=index,
                    companionRunnerIndex=empty_records[index],sourceRecordSha256=B.sha(json.dumps(row,sort_keys=True,separators=(',',':')).encode()),
                    absentAct=game+'/runner-act/movement/'+pa+'/'+str(index)))
                continue
            movement = row['movement']
            start, end, out = movement.get('start'), movement.get('end'), movement.get('isOut')
            if type(out) is not bool or start not in (None,'1B','2B','3B') or (not out and end not in ('1B','2B','3B','score')):
                issues.append(dict(code='UNRESOLVED_RUNNER_BOUNDARY',atBatIndex=pa,runnerIndex=index))
                continue
            # Exact existing RML subject selection; these are SHACL expectations,
            # not additional authoritative nodes or source-derived scores.
            kind = 'out' if out else 'score' if end=='score' else 'advance' if start else 'reach'
            suffix=pa+'/'+str(index)
            resolutions.append(dict(resolution=game+'/runner-resolution/'+kind+'/'+suffix,
                act=game+'/runner-act/movement/'+suffix,
                episode=game+'/runner-episode/'+suffix,pa=game+'/plate-appearance/'+pa,
                player=B.BASE+'data/player/'+B.identity(row['details']['runner']['id']),
                outcome='OutProcess' if out else 'RunProcess' if end=='score' else 'SafeProcess',
                stealAttempt=row['details'].get('eventType') in STEAL_TYPES or str(index) in independent,
                origin=start,
                destination=end if not out and end!='score' else None))
    return dict(gamePk=game_pk,game=game,sourceSha256=B.sha(raw),sourceRevision=source['sourceRevision'],
                status='withheld' if issues else 'reconciled',issues=issues,resolutions=resolutions,
                nonMovementRecords=nonmovements,runnerObservationGroups=observations)


def project_identity_correction(source, current, indices):
    """H10A selected-PA expectations; original source provenance stays original."""
    if any(source.get(k) != current.get(k) for k in ('gamePk','game')):
        raise ValueError('Runner identity projection belongs to another game')
    pas = {source['game']+'/plate-appearance/'+str(int(i)) for i in indices}
    groups = [g for g in current.get('runnerObservationGroups', []) if g['pa'] in pas]
    if {g['pa'] for g in groups} != pas:
        raise ValueError('Runner identity projection needs current accepted observation groups')
    aliases = {}
    for group in groups:
        pa = group['pa'].rsplit('/',1)[1]
        for index in group['runnerIndexes']:
            aliases[pa+'/'+str(index)] = pa+'/'+str(group['canonicalRunnerIndex'])
    def normalized(row):
        result = dict(row)
        for field in ('resolution','act','episode'):
            value = row[field];suffix = '/'.join(value.split('/')[-2:])
            if suffix in aliases:
                result[field] = value[:-len(suffix)]+aliases[suffix]
        return result
    before = [normalized(r) for r in source['resolutions'] if r['pa'] in pas]
    before = [r for i,r in enumerate(before) if r not in before[:i]]
    after = [r for r in current['resolutions'] if r['pa'] in pas]
    encode = lambda rows: sorted(json.dumps(r,sort_keys=True) for r in rows)
    if encode(before) != encode(after):
        raise ValueError('Runner identity correction changes a supported outcome or participant')
    if [r for r in source.get('nonMovementRecords',[]) if r['pa'] in pas] != [
            r for r in current.get('nonMovementRecords',[]) if r['pa'] in pas]:
        raise ValueError('Runner identity correction changes nonmovement records')
    return dict(source,
        resolutions=[r for r in source['resolutions'] if r['pa'] not in pas]+after,
        runnerObservationGroups=[g for g in source.get('runnerObservationGroups',[]) if g['pa'] not in pas]+groups)


def shape_text(source):
    missing, identities = [], []
    for group in source.get('runnerObservationGroups', []):
        for record in group['records']:
            pattern = B.iri(record['record'])+' a base:BaseballEventRecord ; cco:ont00001808 '+', '.join(
                B.iri(value) for value in group['about'])+' .'
            missing.append('{ FILTER NOT EXISTS { '+pattern+' } }')
    for row in source.get('nonMovementRecords', []):
        pa=B.iri(row['pa']); process=B.iri(row['pa']+'/uncaught-third-strike')
        missing.append('''{ FILTER NOT EXISTS {
          %s a base:UncaughtThirdStrikeProcess ; obo:BFO_0000132 %s ; obo:BFO_0000117 ?judgment .
          ?judgment a base:UmpireJudgmentAct ; cco:ont00001986 ?decision .
          ?decision a base:BaseballDecisionICE ; cco:ont00001808 %s .
        } }''' % (process,pa,process))
        missing.append('{ %s a base:BaserunningAct . }' % B.iri(row['absentAct']))
    for row in source['resolutions']:
        fields={key:B.iri(row[key]) for key in ('resolution','act','episode','pa','player')}
        pattern="""%(resolution)s a base:RunnerResolutionProcess, base:%(outcome)s ;
          obo:BFO_0000132 %(pa)s ; obo:BFO_0000062 %(act)s .
        %(pa)s a base:PlateAppearance ; obo:BFO_0000132/obo:BFO_0000132/obo:BFO_0000132 $this .
        %(act)s a base:BaserunningAct ; obo:BFO_0000132 %(pa)s ; cco:ont00001833 %(player)s .
        %(episode)s a base:RunnerResolutionEpisode ; obo:BFO_0000132 %(pa)s ;
          obo:BFO_0000117 %(resolution)s, %(act)s .""" % dict(fields,outcome=row['outcome'])
        if row.get('stealAttempt'):
            pattern+='\n%s a base:StealAttemptAct .' % fields['act']
        else:
            pattern+='\nFILTER NOT EXISTS { %s a base:StealAttemptAct }' % fields['act']
        if row['destination']:
            pattern+='\n%s obo:BFO_0000117 ?judgment . ?judgment a base:SafeJudgmentAct ; cco:ont00001986 ?decision .\n?decision a base:SafeDecisionICE ; cco:ont00001808 %s, ?base . ?base a base:Base .\n?identifier a cco:ont00000649 ; cco:ont00001916 ?base ; cco:ont00001765 %s .' % (fields['resolution'],fields['resolution'],B.terms([row['destination']]))
        if row.get('origin'):
            pattern+='''
?origin a base:BaserunningSegmentOriginDesignation ; cco:ont00001808 %s ; cco:ont00001916 ?startBase .
?startBase a base:Base . ?startIdentifier a cco:ont00000649 ; cco:ont00001916 ?startBase ; cco:ont00001765 %s .''' % (fields['act'],B.terms([row['origin']]))
        missing.append('{ FILTER NOT EXISTS { '+pattern+' } }')
        identities.append('|'.join(row[k] for k in ('resolution','act','player','pa')))
    values=dict(GAME=source['game'],PREFIXES=B.PREFIXES,
        MISSING=' UNION '.join(missing) or 'FILTER(1 = 0)',
        RESOLUTIONS=', '.join(B.iri(r['resolution']) for r in source['resolutions']) or '<urn:baseballo:no-runner-resolutions>',
        IDENTITIES=B.terms(identities))
    text=SHAPE.read_text(encoding='utf-8')
    for key,value in values.items():text=text.replace('__'+key+'__',value)
    Graph().parse(data=text,format='turtle')
    return text


def prove(*, raw, game_pk, rdf_path, output, java=None, classpath=None):
    source = census(raw, game_pk)
    implementation, rdf_sha = fingerprint(), B.sha(rdf_path.read_bytes())
    proof = dict(artifactType='baseballo-runner-resolution-admission', contractVersion=1,
        gamePk=source['gamePk'], graph='https://w3id.org/baseball/graph/game/'+source['gamePk'],
        sourceSha256=source['sourceSha256'], sourceRevision=source['sourceRevision'],
        authoritativeRdfSha256=rdf_sha, implementationSha256=implementation,
        status='withheld', sourceReconciled=source['status']=='reconciled', graphConforms=False,
        issues=source['issues'])
    output.parent.mkdir(parents=True, exist_ok=True)
    source_path = output.with_suffix('.source.json')
    B.SOURCE.write_atomic(source_path, source)
    proof['sourceCensusSha256'] = B.sha(source_path.read_bytes())
    if proof['sourceReconciled']:
        shapes = output.with_suffix('.shapes.ttl')
        shapes.write_text(shape_text(source), encoding='utf-8', newline='\n')
        if java:
            validator = B.module(ROOT/'scripts/pipeline/validate-shacl.py', 'resolution_admission_shacl')
            conforms, report, _ = validator.validate_with_jena(data_path=rdf_path.resolve(),
                shape_path=shapes.resolve(), java=java, classpath=classpath, max_heap='384m')
        else:
            from pyshacl import validate
            conforms, report, _ = validate(Graph().parse(rdf_path), shacl_graph=Graph().parse(shapes),
                                           inference='none', advanced=True)
        report_path = output.with_suffix('.report.ttl')
        report.serialize(destination=report_path, format='turtle')
        proof.update(graphConforms=bool(conforms), shapeSha256=B.sha(shapes.read_bytes()),
                     reportSha256=B.sha(report_path.read_bytes()), engine='jena' if java else 'pyshacl')
        if not conforms:
            proof['issues'].append(dict(code='SOURCE_GRAPH_CONFORMANCE'))
    if rdf_sha != B.sha(rdf_path.read_bytes()) or implementation != fingerprint():
        raise ValueError('Runner-resolution admission inputs changed during validation')
    if proof['sourceReconciled'] and proof['graphConforms']:
        proof['status'] = 'admitted'
    B.SOURCE.write_atomic(output, proof)
    return proof


def promoted_admission(state_root, promotion):
    withheld = dict(status='withheld', issues=[dict(code='RUNNER_RESOLUTION_PROOF_MISSING_OR_STALE')])
    marker_path = Path(promotion['promotionManifest'])
    if B.sha(marker_path.read_bytes()) != promotion['promotionManifestSha256']:
        raise ValueError('Promotion marker changed while loading run admission')
    marker = json.loads(marker_path.read_text(encoding='utf-8-sig'))
    path = Path(marker.get('runnerResolutionAdmission', ''))
    if not path.is_file():
        return withheld
    if not path.resolve().is_relative_to((state_root/'pipeline/evidence/mlb-game'/promotion['gamePk']).resolve()):
        raise ValueError('Runner-resolution proof escaped its owning game evidence directory')
    if B.sha(path.read_bytes()) != marker.get('runnerResolutionAdmissionSha256'):
        raise ValueError('Runner-resolution proof hash differs from promotion')
    proof = json.loads(path.read_text(encoding='utf-8'))
    if (proof.get('artifactType') != 'baseballo-runner-resolution-admission' or proof.get('contractVersion') != 1
            or proof.get('gamePk') != promotion['gamePk'] or proof.get('implementationSha256') != fingerprint()
            or proof.get('sourceSha256') != promotion['rawSha256']
            or proof.get('authoritativeRdfSha256') != promotion['authoritativeRdfSha256']
            or proof.get('graph') != promotion['authoritativeGraph']):
        return withheld
    if proof.get('status') == 'admitted' and any(not proof.get(key) for key in
            ('sourceCensusSha256','shapeSha256','reportSha256')):
        raise ValueError('Admitted run proof lacks retained validation artifact hashes')
    for suffix, key in (('.source.json','sourceCensusSha256'), ('.shapes.ttl','shapeSha256'), ('.report.ttl','reportSha256')):
        if key in proof and B.sha(path.with_suffix(suffix).read_bytes()) != proof[key]:
            raise ValueError('Runner-resolution proof validation artifact changed: '+key)
    return {**proof, 'proofSha256':B.sha(path.read_bytes())}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('input','rdf','output'):
        parser.add_argument('--'+key, type=Path, required=True)
    parser.add_argument('--game-pk', required=True)
    parser.add_argument('--java', type=Path)
    parser.add_argument('--jena-classpath', type=Path)
    args = parser.parse_args()
    if args.java and not args.jena_classpath:
        parser.error('--java requires --jena-classpath')
    outputs = {args.output.resolve(), *(args.output.with_suffix(s).resolve()
               for s in ('.source.json','.shapes.ttl','.report.ttl'))}
    if outputs & {args.input.resolve(), args.rdf.resolve()}:
        raise ValueError('Runner-resolution proof cannot overwrite source or RDF')
    raw = args.input.read_bytes()
    result = prove(raw=raw, game_pk=args.game_pk, rdf_path=args.rdf, output=args.output,
                   java=args.java, classpath=args.jena_classpath)
    if raw != args.input.read_bytes():
        raise ValueError('Runner-resolution proof source changed during validation')
    print(json.dumps(result))
