"""SR1B's retained-only correction through the existing MLB additive owner."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

from rdflib import Graph, URIRef

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('scoring_revision_transaction',HERE/'targeted-award-addition.py')
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
S=W.module(HERE/'revised-scoring.py','scoring_revision_selection')
CONFIG=HERE/'revised-scoring-candidates.json'
CONTROL='pipeline/control/mlb-game/scoring-revision'
SUCCESS={'complete','already-complete','already-present'}


class AcquisitionReceiptError(ValueError):
    """This scoring candidate is missing its pinned acquisition evidence."""


def fingerprint():
    paths=[Path(__file__),Path(S.__file__),CONFIG,S.SHAPE,W.A.MAPPING,
        HERE/'batting-admission.py',HERE/'runner-resolution-admission.py',HERE/'defensive-admission.py']
    return hashlib.sha256(b''.join(p.read_bytes() for p in paths)+W.fingerprint().encode()).hexdigest()


def current_marker(state,game_pk):
    paths=list((state/'pipeline/evidence/nifi/game-promotion'/game_pk).glob('*.json'))
    return max(paths,key=lambda p:(W.read(p)['promotedAtUtc'],p.name)) if paths else None


def predecessor(state,marker,case):
    sources={};evidence={}
    for key,field in (('batting','battingAdmission'),('runner','runnerResolutionAdmission'),
                      ('defensive','defensiveAdmission')):
        path=Path(marker[field]);proof=W.read(path);source=path.with_suffix('.source.json')
        if W.sha(path)!=marker[field+'Sha256'] or W.sha(source)!=proof['sourceCensusSha256']:
            raise ValueError('SR1B predecessor proof or source census changed')
        if key in {'batting','runner'} and proof.get('status')!='admitted':
            raise ValueError('SR1B predecessor batting/runner evidence is not admitted')
        if key=='batting' and proof['sourceCensusSha256']!=case['originalBattingCensusSha256']:
            raise ValueError('SR1B predecessor differs from its approved original scoring census')
        sources[key]=W.read(source)
        evidence[key]=dict(proofPath=str(path),proofSha256=W.sha(path),sourceCensusPath=str(source),
            sourceCensusSha256=W.sha(source),sourceSha256=proof['sourceSha256'],
            originalStatus=proof['status'],originalProducer=proof.get('sourceProducerSha256',proof.get('implementationSha256')))
    return sources,evidence


def retained_witness(state,case):
    acquisition=state/case['acquisitionPath']
    try:
        receipt_bytes=acquisition.read_bytes()
    except FileNotFoundError as error:
        raise AcquisitionReceiptError('SR1B original acquisition receipt is missing') from error
    except OSError as error:
        raise AcquisitionReceiptError(f'SR1B acquisition receipt is unreadable: {error}') from error
    receipt_sha=hashlib.sha256(receipt_bytes).hexdigest()
    if receipt_sha!=case['acquisitionSha256']:
        raise AcquisitionReceiptError('SR1B original acquisition receipt hash differs')
    try:
        receipt=json.loads(receipt_bytes)
    except ValueError as error:
        raise AcquisitionReceiptError('SR1B acquisition receipt is not valid JSON') from error
    if not isinstance(receipt,dict) or receipt.get('gamePk')!=case['gamePk'] or receipt.get('sha256')!=case['sourceSha256']:
        raise AcquisitionReceiptError('SR1B acquisition receipt belongs to another source')
    paths=[state/case['sourcePath'],*sorted(
        (state/'pipeline/quarantine/mlb-game'/case['gamePk']).glob('*/input.json'))]
    for path in dict.fromkeys(paths):
        if path.is_file() and W.sha(path)==case['sourceSha256']:
            return dict(gamePk=case['gamePk'],kind='retained-source-response',path=str(path),
                sha256=case['sourceSha256'],acquisitionPath=str(acquisition),acquisitionSha256=receipt_sha)
    return None


def selection(raw,game_pk,previous,prior_evidence,case):
    if game_pk!=case['gamePk'] or hashlib.sha256(raw).hexdigest()!=case['sourceSha256']:
        raise ValueError('SR1B execution leaves its approved retained game/source')
    selected=S.select(raw,game_pk,previous,indices={case['atBatIndex']})
    if not selected or [int(row['atBatIndex']) for row in selected['rows']]!=[case['atBatIndex']]:
        raise ValueError('SR1B retained source no longer supplies its exact selected transition')
    return dict(selected,predecessorEvidence=prior_evidence)


def execution_inputs(raw,game_pk,selected,context,mapping):
    W.atomic(context,dict(gamePk=int(game_pk),_baseballO=dict(revisedScoring=selected['rows'])))
    W.A.subset_mapping(game_pk,mapping,S.MAPS)


def removals(base,delta,game_pk,selected):
    # This repair has no deletion authority. Its old entities can occur only
    # as objects of the new correction's source-checked links.
    subjects={URIRef(row[key]) for row in selected['rows'] for key in
              ('processIri','judgmentIri','decisionIri','recordIri','ruleIri')}
    if set(delta.subjects())-subjects:raise ValueError('SR1B mapping changes an unselected or original subject')
    return Graph()


def revalidate(marker,manifest,rdf,evidence,java,classpath,selected,game_pk,delta):
    fields=W.revalidate(marker,manifest,rdf,evidence,java,classpath,selected,game_pk,delta,
        shape_text=lambda *_:S.shapes(selected),decisions=dict(decision=S.DECISION))
    prior=[]
    if marker.get('scoringRevisionManifest'):
        path=Path(marker['scoringRevisionManifest'])
        if W.sha(path)!=marker['scoringRevisionManifestSha256']:
            raise ValueError('Retained scoring correction inventory changed')
        retained=W.read(path)
        if retained.get('gamePk')!=game_pk:raise ValueError('Retained scoring correction belongs to another game')
        prior=retained['revisions']
    revision=dict(selection=selected,sourceSha256=selected['sourceSha256'],
        originalRdfSha256=manifest['outputSha256'],authoritativeRdfSha256=W.sha(rdf),
        shapeSha256=W.sha(evidence/'addition.shapes.ttl'),reportSha256=W.sha(evidence/'addition.report.ttl'))
    revisions={S.digest(row):row for row in [*prior,revision]}
    inventory=dict(artifactType='baseballo-scoring-revision-inventory',contractVersion=1,
        gamePk=game_pk,decision=S.DECISION,revisions=[revisions[key] for key in sorted(revisions)])
    path=evidence/'scoring-revisions.json';W.atomic(path,inventory)
    # All current additive promoters copy their prior marker before merging
    # refreshed fields. This marker also prevents reuse of pre-SR1B query rows.
    return dict(fields,scoringRevisionManifest=str(path),scoringRevisionManifestSha256=W.sha(path))


def next_game(state):
    case=W.read(CONFIG);pk=case['gamePk']
    if W.read(W.ROOT/S.DECISION)['status']!='accepted' or not W.A.SCOPE.active(state,pk):return None
    marker=current_marker(state,pk)
    if marker is None:return None
    control=state/CONTROL/(pk+'.json');prior=W.read(control) if control.is_file() else {}
    if prior.get('status') in SUCCESS:return None
    version=fingerprint()
    if prior.get('implementationSha256')==version and prior.get('attempts',0)>=2:return None
    try:
        witness=retained_witness(state,case)
    except AcquisitionReceiptError as error:
        waiting=dict(gamePk=pk,status='waiting-for-acquisition-receipt',implementationSha256=version,
            expectedSourceSha256=case['sourceSha256'],acquisitionPath=case['acquisitionPath'],
            acquisitionSha256=case['acquisitionSha256'],reason=str(error),attempts=0)
        if prior!=waiting:W.atomic(control,waiting)
        return None
    if witness is None:
        waiting=dict(gamePk=pk,status='waiting-for-retained-source',implementationSha256=version,
            expectedSourceSha256=case['sourceSha256'],acquisitionSha256=case['acquisitionSha256'],attempts=0)
        if prior!=waiting:W.atomic(control,waiting)
        return None
    return dict(gamePk=pk,path=witness['path'],sha256=witness['sha256'])


def tick(state,game_pk,java,mapper,classpath):
    case=W.read(CONFIG)
    if game_pk!=case['gamePk']:raise ValueError('SR1B retrospective execution is limited to its named game')
    candidate=next_game(state)
    control=state/CONTROL/(game_pk+'.json')
    if candidate is None:return W.read(control) if control.is_file() else dict(gamePk=game_pk,status='not-applicable')
    available=W.A.MEMORY.available_memory()
    if available is not None and available<1024**3:
        return dict(gamePk=game_pk,status='waiting-for-memory',availableMemoryBytes=available)
    previous=W.read(control) if control.is_file() else {};version=fingerprint()
    result=dict(gamePk=game_pk,checkedAtUtc=W.TX.now(),implementationSha256=version,
        attempts=previous.get('attempts',0)+1 if previous.get('implementationSha256')==version else 1)
    try:
        marker_path=current_marker(state,game_pk);marker=W.read(marker_path)
        prior,prior_evidence=predecessor(state,marker,case);witness=retained_witness(state,case)
        if witness is None:raise ValueError('SR1B exact retained response disappeared before execution')
        result.update(W.add_game(state,game_pk,witness,java,mapper,classpath,repair=dict(
            decisions=dict(decision=S.DECISION),
            select=lambda raw,pk:dict(selection(raw,pk,prior,prior_evidence,case),
                sourceWitness=witness,implementationSha256=version),
            execution_inputs=execution_inputs,removals=removals,revalidate=revalidate,
            validation_scope='sr1b-separate-scoring-correction-and-retained-admissions')))
    except Exception as error:result.update(status='failed',error=str(error))
    W.atomic(control,result);return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-root',type=Path,required=True);parser.add_argument('--next',action='store_true')
    for key in ('java','mapper','jena-classpath'):parser.add_argument('--'+key,type=Path)
    parser.add_argument('--game-pk');args=parser.parse_args()
    if args.next:print(json.dumps(next_game(args.state_root)));raise SystemExit(0)
    if not all((args.game_pk,args.java,args.mapper,args.jena_classpath)):
        parser.error('Execution requires game, Java, mapper and Jena classpath')
    result=tick(args.state_root,args.game_pk,args.java,args.mapper,args.jena_classpath)
    print(json.dumps(result));raise SystemExit(result['status']=='failed')
