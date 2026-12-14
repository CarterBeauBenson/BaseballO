"""Prepared ABS review products from two independently promoted RDF sources.

The source census supplies population accounting only. Every counted review,
its disposition and affected player come from the post-promotion SPARQL join.
"""
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
QUERY=ROOT/'sparql/metrics/review-abs-evidence.rq'
METRICS={'adjudication-volatility','review-dependence-rate'}
MECHANISM='ball-strike-challenge'


def fingerprint():
    return hashlib.sha256(Path(__file__).read_bytes()+QUERY.read_bytes()).hexdigest()


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS dashboard_review_game (
        graph_iri TEXT PRIMARY KEY REFERENCES game_dimension(graph_iri),
        input_sha256 TEXT NOT NULL, complete INTEGER NOT NULL,
        reason TEXT, expected_reviews INTEGER NOT NULL, matched_reviews INTEGER NOT NULL,
        provenance_json TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS dashboard_review_player (
        graph_iri TEXT NOT NULL REFERENCES game_dimension(graph_iri),
        player TEXT NOT NULL, reversed INTEGER NOT NULL, reviews INTEGER NOT NULL,
        PRIMARY KEY(graph_iri,player));
    """)


def source(state, game_pk):
    path=Path(state)/'pipeline/control/mlb-abs-review/promotions'/f'{game_pk}.json'
    if not path.is_file():return None
    raw=path.read_bytes(); value=json.loads(raw)
    if str(value.get('gamePk'))!=str(game_pk):raise ValueError('ABS promotion game differs')
    census_path=Path(value['sourceCensusPath']).resolve()
    owner=(Path(state)/'pipeline/evidence/mlb-abs-review'/str(game_pk)).resolve()
    if not census_path.is_relative_to(owner):raise ValueError('ABS census escaped its owner')
    census_raw=census_path.read_bytes()
    if hashlib.sha256(census_raw).hexdigest()!=value['sourceCensusSha256']:
        raise ValueError('ABS promoted census changed')
    census=json.loads(census_raw)
    if str(census.get('gamePk'))!=str(game_pk) or census.get('sourceSha256')!=value['sourceSha256']:
        raise ValueError('ABS census differs from promotion')
    conflict_path=Path(state)/'pipeline/control/mlb-abs-review/conflicts'/f'{game_pk}.json'
    conflict=json.loads(conflict_path.read_bytes()) if conflict_path.is_file() else None
    if conflict and conflict.get('status')!='unresolved':conflict=None
    return dict(pointer=value,census=census,pointerSha256=hashlib.sha256(raw).hexdigest(),conflict=conflict)


def query(abs_graph, graph, game):
    if not re.fullmatch(r'https://w3id\.org/baseball/graph/game/[0-9]+',graph):raise ValueError('Invalid game graph')
    pk=graph.rsplit('/',1)[-1]
    if game!='https://baseballontology.org/data/game/'+pk:raise ValueError('Invalid game identity')
    if not re.fullmatch(r'https://w3id\.org/baseball/graph/event/mlb-abs-review/'+pk+r'/[a-f0-9]{64}',abs_graph):
        raise ValueError('Invalid ABS graph')
    return QUERY.read_text().replace('__VALUES__','('+ ' '.join('<'+v+'>' for v in (abs_graph,graph,game))+')')


def project(census, bindings, graph, abs_graph):
    expected={r['reviewIri'] for r in census['reviews']}
    observed=defaultdict(set)
    for binding in bindings:
        row={k:v['value'] for k,v in binding.items()}
        if row.get('graph')!=graph or row.get('absGraph')!=abs_graph or row.get('absReview') not in expected:
            raise ValueError('ABS correspondence escaped its promoted population')
        identity=tuple(row.get(k) for k in ('review','original','operative','disposition','decision','affectedPlayer'))
        observed[row['absReview']].add(identity)
    observed_pitches = bool(expected) or census.get('explicitNonAbsPitchCount', 0) > 0
    complete=(census.get('populationComplete') is True and census.get('selectedReviewCount')==len(expected)
              and observed_pitches)
    reason=None if complete else 'ABS_SOURCE_POPULATION'
    if set(observed)!=expected or any(len(rows)!=1 or not all(next(iter(rows))) for rows in observed.values()):
        complete=False; reason='ABS_CANONICAL_REVIEW_CORRESPONDENCE'
    people=defaultdict(lambda:[0,0]); canonical=set()
    if complete:
        for rows in observed.values():
            review,original,operative,disposition,decision,player=next(iter(rows))
            if review in canonical or decision not in {'affirmed','reversed'}:
                complete=False; reason='ABS_CANONICAL_REVIEW_CONFLICT';break
            canonical.add(review);people[player][0]+=int(decision=='reversed');people[player][1]+=1
    return dict(complete=complete,reason=reason,expected=len(expected),matched=len(canonical),
        players=dict(people) if complete else {})


def prepare_game(d,db,state,promotion,selected,*,endpoint,timeout):
    graph=promotion['authoritativeGraph']; game='https://baseballontology.org/data/game/'+str(promotion['gamePk'])
    identity=d.digest([promotion['authoritativeRdfSha256'],selected,fingerprint()])
    if db.execute('SELECT input_sha256 FROM dashboard_review_game WHERE graph_iri=?',(graph,)).fetchone()==(identity,):
        return identity
    provenance=dict(gameSourceSha256=promotion.get('rawSha256'),gameRdfSha256=promotion['authoritativeRdfSha256'])
    if selected is None:
        result=dict(complete=False,reason='ABS_SOURCE_NOT_PREPARED',expected=0,matched=0,players={})
    elif selected.get('conflict'):
        result=dict(complete=False,reason='ABS_SOURCE_REVISION_CONFLICT',expected=0,matched=0,players={})
        provenance['conflict']=selected['conflict']
    else:
        pointer=selected['pointer'];abs_graph=pointer['authoritativeGraph']
        text=query(abs_graph,graph,game)
        bindings=d.query_game_snapshot(state,promotion,
            lambda:d.SOURCE.sparql(endpoint,text,timeout))['results']['bindings']
        result=project(selected['census'],bindings,graph,abs_graph)
        provenance.update(absGraph=abs_graph,absSourceSha256=pointer['sourceSha256'],
            absRdfSha256=pointer['rdfSha256'],absCensusSha256=pointer['sourceCensusSha256'],
            absPromotionSha256=selected['pointerSha256'],querySha256=hashlib.sha256(text.encode()).hexdigest())
        # Source-local and canonical review references remain separately visible.
        provenance['correspondence']=[{k:v['value'] for k,v in row.items()} for row in bindings]
    db.execute('INSERT OR REPLACE INTO dashboard_review_game VALUES (?,?,?,?,?,?,?)',
        (graph,identity,int(result['complete']),result['reason'],result['expected'],result['matched'],d.METRICS._json(provenance)))
    db.execute('DELETE FROM dashboard_review_player WHERE graph_iri=?',(graph,))
    db.executemany('INSERT INTO dashboard_review_player VALUES (?,?,?,?)',
        [(graph,p,*values) for p,values in sorted(result['players'].items())])
    return identity


def read(m,db,metric,scope,people,graphs):
    missing=lambda gap:dict(m.unavailable(gap),playerPopulationComplete=False,playerRecordsComplete=False,
        playerResults=[],playerSummaryGaps=[gap])
    traditional=missing('TRADITIONAL_REVIEW_POPULATION')
    if metric=='review-dependence-rate':
        ball=missing('ABS_LEGAL_ELIGIBILITY_POPULATION')
    elif not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dashboard_review_game'").fetchone():
        ball=missing('ABS_SOURCE_NOT_PREPARED')
    else:
        params=(scope['gameSet'],scope['startDate'],scope['endDate'])
        status={g:(bool(ok),reason) for g,ok,reason in db.execute(
            'SELECT g.graph_iri,r.complete,r.reason FROM game_dimension g LEFT JOIN dashboard_review_game r USING(graph_iri) '
            'WHERE g.game_set=? AND g.official_date BETWEEN ? AND ?',params)}
        scores=defaultdict(lambda:[0,0]);excluded=Counter();output=[];complete_people=0
        for player,rev,total in db.execute('SELECT r.player,SUM(r.reversed),SUM(r.reviews) '
                'FROM dashboard_review_player r JOIN game_dimension g USING(graph_iri) '
                'WHERE g.game_set=? AND g.official_date BETWEEN ? AND ? GROUP BY r.player',params):
            scores[player]=[rev,total]
        for player,person in people.items():
            gaps={status.get(g,(False,'ABS_SOURCE_NOT_PREPARED'))[1] or 'ABS_SOURCE_NOT_PREPARED'
                  for g in person['graphs'] if not status.get(g,(False,None))[0]}
            if not person['roster']:gaps.add('COMPLETE_PARTICIPATION')
            if gaps:excluded.update(gaps);continue
            complete_people+=1;rev,total=scores[player]
            if not total:continue
            output.append(dict(player=player,metricId=metric,mechanism=MECHANISM,status='available',
                completeParticipation=True,dateScope=dict(scope),graphs=sorted(person['graphs']),
                teamGames=len(person['games']),plateAppearances=person['pa'] if person['paKnown'] else None,
                aggregate=dict(kind='mean',sum=m.exact(rev),count=total),value=m.exact(Fraction(rev,total))))
        complete=len(status)==len(graphs) and all(ok for ok,_ in status.values()) and not excluded
        count=sum(r['aggregate']['count'] for r in output);rev=sum(int(r['aggregate']['sum']['numerator']) for r in output)
        ball=dict(m.available(Fraction(rev,count)) if count else m.unavailable('EMPTY_DENOMINATOR'),
            playerRecordsComplete=True,playerPopulationComplete=complete,playerResults=output,
            playerSummaryGaps=sorted(excluded),rankingCoverage=dict(policy='complete-player-selected-range-v1',
                completePlayers=complete_people,excludedPlayers=len(people)-complete_people,rosteredPlayers=len(people),
                exclusionReasons=dict(excluded),leaguePopulationComplete=complete),
            observationPopulation='completed-explicit-abs-reviews',
            sourceCoverage=dict(games=len(graphs),preparedGames=sum(ok for ok,_ in status.values())))
    groups={'traditional-replay':traditional,MECHANISM:ball}
    return dict(status='available' if any(r['status']=='available' for r in groups.values()) else 'unavailable',
        value=None,playerResults=[],byMechanism=groups,playerPopulationComplete=False,
        playerRecordsComplete=ball.get('playerRecordsComplete',False),
        gaps=sorted({g for r in groups.values() for g in r.get('gaps',[])}),
        playerSummaryGaps=sorted({g for r in groups.values() for g in r.get('playerSummaryGaps',[])}))
