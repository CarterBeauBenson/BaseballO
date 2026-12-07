"""SR1B source selection and conformance for distinct scoring corrections.

The predecessor's checked source census identifies the original account.
The revised response supplies the corrected classification and record text.
Neither source acquisition time nor an IRI establishes temporal ordering.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

from rdflib import Literal, URIRef

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('revised_scoring_batting',HERE/'batting-admission.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
R=B.module(HERE/'runner-resolution-admission.py','revised_scoring_runners')
D=B.module(HERE/'defensive-admission.py','revised_scoring_contacts')
BASE=B.BASE
DECISION='archive/design-records/mlb-game-revised-scoring-process/review.json'
SHAPE=HERE.parent/'shacl/revised-scoring.ttl'
MAPS=tuple('RevisedScoring'+part+'Map' for part in ('Process','Judgment','Decision','Record','ErrorRule'))
PHYSICAL=('act','episode','resolution','pa','player','origin','destination','outcome','stealAttempt')


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def identities(pa, predecessor, classification, source_sha):
    prefix=pa+'/scoring-correction/'+digest([predecessor,classification])
    # A new source record can report the same correction without inventing a
    # second process/judgment/decision or mixing two captures' text on one ICE.
    return dict(processIri=prefix+'/result',judgmentIri=prefix+'/judgment',
        decisionIri=prefix+'/decision',recordIri=prefix+'/source-record/'+source_sha,
        predecessorDecisionIri=predecessor,ruleIri=BASE+'data/rule/error')


def select(raw,game_pk,previous,*,indices=None):
    """Select the reviewed Single-to-Error transition, independent of game ID."""
    document=json.loads(raw)
    if str(document.get('gamePk'))!=str(game_pk):raise ValueError('Scoring revision source game differs')
    game=BASE+'data/game/'+str(game_pk)
    if any(value.get('game')!=game for value in previous.values()):
        raise ValueError('Scoring predecessor censuses belong to another game')
    current=B.census(raw,str(game_pk));runners=R.census(raw,str(game_pk));contacts=D.census(raw,str(game_pk))
    if current.get('status')!='reconciled' or runners.get('status')!='reconciled':
        raise ValueError('Revised scoring source is not reconciled')
    old={row['pa']:row for row in previous['batting']['members']}
    plays={str(p['atBatIndex']):p for p in document['liveData']['plays']['allPlays']}
    if len(plays)!=len(document['liveData']['plays']['allPlays']):
        raise ValueError('Revised scoring PA identity is ambiguous')
    rows=[]
    for member in current['members']:
        index=str(member['atBatIndex']);pa=member['pa'];prior=old.get(pa,{})
        if indices is not None and int(index) not in indices:continue
        if (prior.get('eventType'),member.get('eventType'))!=('single','field_error'):continue
        if prior.get('resultType')!=BASE+'SingleProcess' or member.get('resultType')!=BASE+'ErrorProcess':
            raise ValueError('Scoring revision types differ from their source classifications')
        if member.get('player')!=prior.get('player'):
            raise ValueError('Scoring revision changes the batter identity')
        before=[{key:r.get(key) for key in PHYSICAL} for r in previous['runner']['resolutions'] if r['pa']==pa]
        after=[{key:r.get(key) for key in PHYSICAL} for r in runners['resolutions'] if r['pa']==pa]
        if not before or sorted(before,key=digest)!=sorted(after,key=digest):
            raise ValueError('Scoring revision changes physical runner referents')
        contact=lambda source:[r['resolution'] for r in source['plays'] if str(r['atBatIndex'])==index]
        old_contacts=contact(previous['defensive']);new_contacts=contact(contacts)
        if len(old_contacts)!=1 or old_contacts!=new_contacts:
            raise ValueError('Scoring revision changes the physical contact identity')
        play=plays[index];description=play['result'].get('description')
        if (type(play['result'].get('rbi')) is not int or play['result']['rbi']!=0
                or not isinstance(description,str) or not description.strip()):
            raise ValueError('Scoring revision lacks its supported zero-RBI account or record text')
        predecessor=pa+'/decision/result'
        rows.append(dict(atBatIndex=index,plateAppearance=pa,player=member['player'],
            previousProcessIri=pa+'/result',previousJudgmentIri=pa+'/judgment/result',
            previousRecordIri=pa+'/event-record/result',classification='field_error',
            description=description,contactPlay=old_contacts[0],resolutions=before,
            **identities(pa,predecessor,'field_error',B.sha(raw))))
    return dict(gamePk=str(game_pk),sourceSha256=B.sha(raw),rows=rows) if rows else None


def shapes(selected):
    """Source-owned SHACL checks the new chain and preserved original account."""
    parts=[]
    for row in selected['rows']:
        values={key:URIRef(row[key]).n3() for key in ('plateAppearance','previousProcessIri',
            'previousJudgmentIri','previousRecordIri','predecessorDecisionIri','processIri',
            'judgmentIri','decisionIri','recordIri','ruleIri','contactPlay')}
        text=SHAPE.read_text(encoding='utf-8').replace('__TARGET__',row['recordIri'])
        for key,value in values.items():text=text.replace('__'+key+'__',value)
        literal=Literal(row['description']).n3().replace('\\','\\\\').replace('"','\\"')
        text=text.replace('__description__',literal)
        runs=[URIRef(r['resolution']).n3() for r in row['resolutions'] if r['outcome']=='RunProcess']
        rbi=('?credit a base:ScoringJudgmentAct ; cco:ont00001921 <'+B.SCORING.RBI_RULE+
            '> ; cco:ont00001986 ?creditDecision . ?creditDecision cco:ont00001808 ?creditedRun . '+
            'FILTER(?creditedRun IN ('+', '.join(runs)+'))') if runs else 'FILTER(false)'
        text=text.replace('__rbiConflict__',rbi)
        parts.append(text)
    return '\n'.join(parts)
