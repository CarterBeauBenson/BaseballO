"""RV1 retained-input completion through the existing targeted transaction.

The reviewed context selects meaning. This owner binds its selected identities
to the current graph and limits removal to the original umpire's agency.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rdflib import Graph, Namespace, RDF, URIRef

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('review_transaction',HERE/'targeted-award-addition.py')
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
INPUTS=W.module(HERE/'targeted-offensive-attribution-addition.py','review_retained_inputs')
DECISION='archive/design-records/mlb-game-reviewed-pitch-completion/review.json'
CONTROL='pipeline/control/mlb-game/review-addition'
MAPS=('M2OperativeReviewMap','M2OperativeDecisionMap','M2OriginalJudgmentMap',
      'M2OriginalDecisionMap','M2OriginalProcessMap','M2DispositionMap','M2RecordMap',
      'M2BallOnFieldAgencyMap','M2StrikeOnFieldAgencyMap')
SUCCESS={'complete','already-complete','already-present'}
BASE=Namespace('https://baseballontology.org/')
BFO=Namespace('http://purl.obolibrary.org/obo/')
CCO=Namespace('https://www.commoncoreontologies.org/')


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def prepared_context(raw):
    with tempfile.TemporaryDirectory(prefix='rv1-context-') as temporary:
        source=Path(temporary)/'input.json';output=Path(temporary)/'context.json';source.write_bytes(raw)
        subprocess.run([sys.executable,'-B',str(W.ROOT/'scripts/pipeline/prepare-rml-context.py'),
                        str(source),str(output)],check=True,capture_output=True,timeout=120)
        return W.read(output)


def select(raw,game_pk):
    document=json.loads(raw)
    if str(document.get('gamePk'))!=game_pk:raise ValueError('RV1 source game differs')
    game=document.get('gameData',{}).get('game',{})
    if str(game.get('season'))!='2026' or game.get('type')!='R':return None
    context=prepared_context(raw)
    rows=[r for r in context['_baseballO']['metricPitchReviews'] if r['reviewOutcome']=='overturning']
    if not rows:return None
    officials=[o.get('official',{}).get('id') for o in document['liveData']['boxscore'].get('officials',[])
               if o.get('officialType')=='Home Plate']
    if len(officials)!=1 or not str(officials[0]).isdecimal():
        raise ValueError('RV1 original on-field umpire identity is not unique')
    selected={r['playId'] for r in rows}
    plays=[]
    for play in context['liveData']['plays']['allPlays']:
        events=[dict(isPitch=e['isPitch'],playId=e['playId'],details=dict(call=e['details']['call']),
                     _baseballO=e['_baseballO']) for e in play.get('playEvents',[]) if e.get('playId') in selected]
        if events:plays.append(dict(playEvents=events))
    if len(selected)!=len(rows) or sum(len(p['playEvents']) for p in plays)!=len(rows):
        raise ValueError('RV1 selected pitch identities are not unique')
    return dict(gamePk=game_pk,sourceSha256=hashlib.sha256(raw).hexdigest(),rows=rows,
        context=dict(gamePk=int(game_pk),homePlateUmpire=dict(id=officials[0]),
            _baseballO=dict(metricPitchReviews=rows),liveData=dict(plays=dict(allPlays=plays))))


def current_candidates(review):
    ids=[r.get('playId') for r in review['observations'] if r.get('isPitch') is True]
    return [dict(atBatIndex=str(r['atBatIndex']),eventIndex=r['eventIndex'],playId=r['playId'],
                 callCode=r['eventCall']['code']) for r in review['observations']
        if r.get('isPitch') is True and r.get('playId') and ids.count(r['playId'])==1
        and r.get('reviewDetails',{}).get('inProgress') is False
        and r.get('reviewDetails',{}).get('isOverturned') is True
        and (r.get('eventCall') or {}).get('code') in {'B','*B','C'}]


def reconcile_selection(selected,candidates):
    """Older retained bytes may supply only the same current observations."""
    if not selected:return None
    allowed={(r['atBatIndex'],r['eventIndex'],r['playId'],r['callCode']) for r in candidates}
    calls={e['playId']:e['details']['call']['code']
           for p in selected['context']['liveData']['plays']['allPlays'] for e in p['playEvents']}
    rows=[r for r in selected['rows']
          if (r['atBatIndex'],r['eventIndex'],r['playId'],calls[r['playId']]) in allowed]
    if not rows:return None
    selected['rows']=rows;selected['context']['_baseballO']['metricPitchReviews']=rows
    pitches={r['playId'] for r in rows}
    selected['context']['liveData']['plays']['allPlays']=[dict(playEvents=events)
        for p in selected['context']['liveData']['plays']['allPlays']
        if (events:=[e for e in p['playEvents'] if e['playId'] in pitches])]
    return selected


def execution_inputs(raw,game_pk,selected,context,mapping):
    W.atomic(context,selected['context']);W.A.subset_mapping(game_pk,mapping,MAPS)
    # Match run-rml.ps1's existing root-identity template materialization.
    mapping.write_text(mapping.read_text(encoding='utf-8').replace('{$.homePlateUmpire.id}',
        str(selected['context']['homePlateUmpire']['id'])),encoding='utf-8',newline='\n')


def removals(base,delta,game_pk,selected):
    """Compare exact existing counted identities; never merge older judgments."""
    umpire=URIRef(BASE+'data/person/'+str(selected['context']['homePlateUmpire']['id']))
    role=URIRef(str(umpire)+'/role/umpire');removed=Graph();subjects=set()
    for row in selected['rows']:
        for key in ('reviewIri','operativeDecisionIri','originalJudgmentIri','originalDecisionIri',
                    'originalProcessIri','dispositionIri','recordIri'):
            subjects.add(URIRef(row[key]))
        review=URIRef(row['reviewIri']);decision=URIRef(row['operativeDecisionIri']);process=URIRef(row['processIri'])
        original=URIRef(row['originalJudgmentIri']);kind='Ball' if '/process/ball/' in row['processIri'] else 'Strike'
        call=URIRef(BASE+'data/game/'+game_pk+'/call/'+kind.lower()+'/'+row['playId'])
        required=((process,RDF.type,BASE[kind+'Process']),(process,BFO.BFO_0000117,review),
            (review,RDF.type,BASE[kind+'JudgmentAct']),(review,BFO.BFO_0000132,process),
            (review,CCO.ont00001986,decision),(decision,RDF.type,BASE[kind+'DecisionICE']),
            (decision,CCO.ont00001808,process),(call,RDF.type,BASE[kind+'CallAct']),
            (call,CCO.ont00001921,decision))
        if any(t not in base for t in required):
            raise ValueError('RV1 operative identities/content differ from the current counted result')
        for predicate,target in ((BFO.BFO_0000057,umpire),(BFO.BFO_0000055,role),(CCO.ont00001833,umpire)):
            existing=set(base.objects(review,predicate))
            if existing-{target}:raise ValueError('RV1 cannot transfer an unrelated participant or role')
            if existing:
                if (review,RDF.type,BASE.BaseballReplayReviewAct) in base:
                    raise ValueError('RV1 cannot remove agency from an already identified review')
                if (original,predicate,target) not in delta:
                    raise ValueError('RV1 RML omitted the preserved original umpire agency')
                removed.add((review,predicate,target))
    if set(delta.subjects())-subjects or len(delta & removed):
        raise ValueError('RV1 mapping delta exceeds the selected review identities')
    return removed


def revalidate(marker,manifest,rdf,evidence,java,classpath,selected,game_pk,delta):
    # Reuse the source's reviewed constraints; no second interpretation of the
    # original call, disposition or counted process is introduced here.
    data=Graph().parse(rdf)
    focus={URIRef(r[k]) for r in selected['rows'] for k in
           ('reviewIri','originalJudgmentIri','originalDecisionIri','operativeDecisionIri','dispositionIri','processIri')}
    shapes=W.authoritative_scope(data,focus).serialize(format='turtle')
    return W.revalidate(marker,manifest,rdf,evidence,java,classpath,selected,game_pk,delta,
        shape_text=lambda *_:shapes,decisions=dict(decision=DECISION))


def fingerprint():
    paths=[Path(__file__),HERE/'targeted-award-addition.py',HERE/'targeted-offensive-attribution-addition.py',
           W.ROOT/DECISION,W.ROOT/'scripts/pipeline/prepare-rml-context.py',W.A.MAPPING,
           HERE.parent/'shacl/authoritative.ttl']
    return digest({p.relative_to(W.ROOT).as_posix():W.sha(p) for p in paths})


def current_promotion(state,game_pk):
    paths=list((state/'pipeline/evidence/nifi/game-promotion'/game_pk).glob('*.json'))
    if not paths:return None
    path=max(paths,key=lambda p:(W.read(p).get('promotedAtUtc',''),p.name))
    return dict(path=str(path),sha256=W.sha(path))


def next_game(state,limit=25):
    """Inspect existing review inventories; no network or source recovery."""
    control=state/CONTROL;inventory_path=control/'inventory.json'
    inventory=W.read(inventory_path) if inventory_path.is_file() else dict(games={})
    version=fingerprint();inspected=0
    directories=sorted((state/'pipeline/evidence/nifi/game-promotion').glob('*'),key=lambda p:(p.name!='822773',p.name))
    for directory in directories:
        pk=directory.name
        if not pk.isdecimal() or not W.A.SCOPE.active(state,pk):continue
        promotion=current_promotion(state,pk)
        if promotion is None:continue
        marker=W.read(Path(promotion['path']));review_path=Path(marker.get('reviewInventory',''))
        if not review_path.is_file():continue
        if W.sha(review_path)!=marker.get('reviewInventorySha256'):raise ValueError('RV1 retained review inventory changed')
        review=W.read(review_path)
        if review.get('gamePk')!=pk:raise ValueError('RV1 review inventory belongs to another game')
        candidates=current_candidates(review)
        if not candidates:continue
        witnesses=INPUTS.retained_witnesses(state,pk)
        if pk=='822773':
            sample=W.ROOT/'data/raw/samples/2026-08-25/822773.json'
            sha='fa98482cc0ddb8760e77864cd7225ecac498ba8ee86b5a7bfcb8a1753483353d'
            if sample.is_file() and W.sha(sample)==sha and not any(w['sha256']==sha for w in witnesses):
                witnesses.append(dict(gamePk=pk,path=str(sample),sha256=sha,kind='retained-response',decision=DECISION))
        witnesses.sort(key=lambda w:(w['sha256']!=review['sourceSha256'],w['sha256']!=marker['rawSha256'],w['path']))
        if witnesses and witnesses[0]['sha256']==review['sourceSha256']:
            # A current retained response that contradicts/withholds a case
            # cannot be replaced with an older, more convenient response.
            witnesses=witnesses[:1]
        identity=digest(dict(promotion=promotion,reviewInventorySha256=marker['reviewInventorySha256'],
                             witnesses=witnesses,implementationSha256=version))
        previous=W.read(control/(pk+'.json')) if (control/(pk+'.json')).is_file() else {}
        old=inventory['games'].get(pk,{})
        if old.get('identity')==identity and (old.get('status')!='selected' or
                previous.get('requestSha256')==old.get('requestSha256') and
                (previous.get('status') in SUCCESS or previous.get('attempts',0)>=2)):continue
        record=dict(identity=identity,status='retained-input-unavailable');errors=[]
        for witness in witnesses:
            try:
                raw=Path(witness['path']).read_bytes()
                if hashlib.sha256(raw).hexdigest()!=witness['sha256']:raise ValueError('RV1 retained response changed')
                selected=reconcile_selection(select(raw,pk),candidates)
                if not selected:continue
                selection_sha=digest(selected)
                if (previous.get('status') in SUCCESS and previous.get('sourceSha256')==witness['sha256']
                        and previous.get('selectionSha256')==selection_sha):
                    record.update(status='complete');break
                request=dict(gamePk=pk,promotion=promotion,sourceWitness=witness,selectionSha256=selection_sha,
                    implementationSha256=version,reviewInventorySha256=marker['reviewInventorySha256'],
                    allowedReviews=candidates)
                request['requestSha256']=digest(request);W.atomic(control/(pk+'.request.json'),request)
                record.update(status='selected',requestSha256=request['requestSha256'])
                inventory['games'][pk]=record;W.atomic(inventory_path,inventory)
                return dict(gamePk=pk,requestSha256=request['requestSha256'])
            except (OSError,ValueError,subprocess.CalledProcessError) as error:errors.append(str(error))
        if errors:record.update(status='selection-unresolved',errors=errors)
        inventory['games'][pk]=record;inspected+=1
        if inspected>=limit:break
    W.atomic(inventory_path,inventory)
    return None


def tick(state,game_pk,java,mapper,classpath):
    control=state/CONTROL;request=W.read(control/(game_pk+'.request.json'))
    previous=W.read(control/(game_pk+'.json')) if (control/(game_pk+'.json')).is_file() else {}
    same=previous.get('requestSha256')==request['requestSha256']
    if same and (previous.get('status') in SUCCESS or previous.get('attempts',0)>=2):return previous
    available=W.A.MEMORY.available_memory()
    if available is not None and available<1024**3:
        result=dict(gamePk=game_pk,requestSha256=request['requestSha256'],status='waiting-for-memory',
                    availableMemoryBytes=available,attempts=previous.get('attempts',0) if same else 0)
        W.atomic(control/(game_pk+'.json'),result);return result
    result=dict(gamePk=game_pk,requestSha256=request['requestSha256'],sourceSha256=request['sourceWitness']['sha256'],
        selectionSha256=request['selectionSha256'],checkedAtUtc=W.TX.now(),attempts=previous.get('attempts',0)+1 if same else 1)
    try:
        if request['gamePk']!=game_pk or digest({k:v for k,v in request.items() if k!='requestSha256'})!=request['requestSha256']:
            raise ValueError('RV1 request changed')
        if not W.A.SCOPE.active(state,game_pk):raise ValueError('RV1 game leaves active scope')
        if current_promotion(state,game_pk)!=request['promotion'] or fingerprint()!=request['implementationSha256']:
            result.update(status='rediscovery-required',attempts=0)
        else:
            marker=W.read(Path(request['promotion']['path']));inventory=Path(marker['reviewInventory'])
            if (W.sha(inventory)!=request['reviewInventorySha256']
                    or current_candidates(W.read(inventory))!=request['allowedReviews']):
                raise ValueError('RV1 current review inventory changed')
            def selected(raw,pk):
                value=reconcile_selection(select(raw,pk),request['allowedReviews'])
                if digest(value)!=request['selectionSha256']:raise ValueError('RV1 selected review identities changed')
                return value
            result.update(W.add_game(state,game_pk,request['sourceWitness'],java,mapper,classpath,repair=dict(
                decisions=dict(decision=DECISION),select=selected,execution_inputs=execution_inputs,
                removals=removals,revalidate=revalidate,validation_scope='rv1-selected-reviews-and-retained-admissions')))
    except Exception as error:result.update(status='failed',error=str(error))
    W.atomic(control/(game_pk+'.json'),result);return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-root',type=Path,required=True);parser.add_argument('--next',action='store_true')
    parser.add_argument('--game-pk')
    for key in ('java','mapper','jena-classpath'):parser.add_argument('--'+key,type=Path)
    args=parser.parse_args()
    if args.next:print(json.dumps(next_game(args.state_root)));raise SystemExit(0)
    result=tick(args.state_root,args.game_pk,args.java,args.mapper,args.jena_classpath)
    print(json.dumps(result));raise SystemExit(result['status']=='failed')
