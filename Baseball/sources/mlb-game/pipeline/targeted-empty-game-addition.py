"""NiFi-owned EG1/BK1: bounded missing facts for still-excluded player-games."""
import argparse
import copy
from contextlib import closing
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import urllib.request
from rdflib import Graph

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('eg1_runner',HERE/'targeted-runner-addition.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
W=R.W;ROOT=R.ROOT;C=R.CONTEXT
BK=W.module(HERE/'balk-runner-attribution.py','eg1_balk')
D2=W.module(HERE/'defensive-indifference-running.py','eg1_indifference')
E=W.module(HERE/'admission-evidence.py','eg1_evidence')
K=W.module(HERE/'targeted-compound-addition.py','eg1_compound')
CONTACT=W.module(HERE/'contact-continuation-admission.py','eg1_contact')
SCORING=W.module(HERE/'scoring-admission.py','eg1_scoring')
ATTRIBUTION=W.module(HERE/'targeted-offensive-attribution-addition.py','eg1_attribution_mechanics')
DECISION='archive/design-records/mlb-game-empty-game-completion/review.json'
BALK_DECISION='archive/design-records/mlb-game-balk-runner-attribution/review.json'
WALK_DECISION='archive/design-records/mlb-game-automatic-ball-walk-award/review.json'
INDEPENDENT_DECISION='archive/design-records/mlb-game-defensive-indifference-running/review.json'
REVIEW_WALK_DECISION='archive/design-records/mlb-game-walk-after-reconciled-review/review.json'
SELECTION_DECISION='archive/design-records/mlb-game-empty-game-remaining-selections/review.json'
PA_CREDIT_DECISION='archive/design-records/mlb-game-official-pa-credit/review.json'
INITIAL_CREDIT_DECISION='archive/design-records/mlb-game-initial-batter-credit-normalization/review.json'
INITIAL_CREDIT_EVIDENCE=ROOT/Path(INITIAL_CREDIT_DECISION).parent/'evidence.json'
LEGACY_DECISION='archive/design-records/mlb-game-legacy-batter-act-identity-reuse/review.json'
LEGACY_PATH=HERE/'legacy-batter-act-reuse.py'
ERROR_DECISION='archive/design-records/mlb-game-secondary-error-attribution/review.json'
FINAL_DECISION='archive/design-records/mlb-game-empty-game-final-boundaries/review.json'
INVENTORY=ROOT/Path(DECISION).parent/'candidate-inventory.json'
SUCCESS=R.SUCCESS|{'resolved-by-reader','no-supported-addition'}
PA_MAPS=('PlateAppearanceMap','PlateAppearanceIntervalMap','BatterActMap',
    'PlateAppearanceCoreContainmentMap','PlateAppearanceResultMap','PlateAppearanceResultRecordMap',
    'PlateAppearanceResultJudgmentMap','PlateAppearanceResultDecisionMap',
    'PlateAppearanceResultRecordAdjudicationMap','PlateAppearanceResultContainmentMap','CompoundDoublePlayMap')
RESULT_MAPS=tuple('ResultType_'+kind for kind in ('home_run','field_out','double','walk','force_out',
    'strikeout','single','grounded_into_double_play','sac_fly','double_play','fielders_choice','triple',
    'sac_bunt','field_error','hit_by_pitch','balk','interference'))
RUNNER_MAPS=tuple('Runner'+kind+part+'Map' for kind in ('Out','ScoreOrigin','ScoreBase','Reach','Advance')
    for part in ('Act','Resolution','Record','Judgment','Decision','AdjudicationLinks','RecordAdjudication'))
MAPS=tuple(dict.fromkeys(R.MAPS+BK.MAPS+D2.MAPS+SCORING.MAPS+PA_MAPS+RESULT_MAPS+RUNNER_MAPS+
    ('ReachedBaseArtifactMap','AdvancedToBaseArtifactMap','HomePlateArtifactMap','SafeRuleMap','OutRuleMap',
     'UncaughtThirdStrikeProcessMap','UncaughtThirdStrikeJudgmentMap','UncaughtThirdStrikeDecisionMap',
     'UncaughtThirdStrikeResultRecordMap','UncaughtThirdStrikePlaceholderRecordMap')))


def approved_case(game_pk):
    for decision in (DECISION,BALK_DECISION,WALK_DECISION,INDEPENDENT_DECISION,REVIEW_WALK_DECISION,SELECTION_DECISION,PA_CREDIT_DECISION,ERROR_DECISION,FINAL_DECISION):
        if W.read(ROOT/decision)['status']!='accepted':raise ValueError('EG1 selected repair is not accepted')
    case=next((g for g in W.read(INVENTORY)['games'] if g['gamePk']==game_pk),None)
    if case is None:raise ValueError('Game is outside the approved EG1 inventory')
    return case


def initial_credit_case(game_pk):
    """EG4N's single retrospective witness; future ingestion uses the selector."""
    if game_pk!='822918':return None
    if W.read(ROOT/INITIAL_CREDIT_DECISION)['status']!='accepted':
        raise ValueError('EG4N initial credit normalization is not accepted')
    return W.read(INITIAL_CREDIT_EVIDENCE)


def legacy_helper():
    return W.module(LEGACY_PATH,'eg1_legacy_batter')


def repair_evidence(state):
    """Read prepared source evidence even while offense publication is held.

    The working database is only a discovery input. It never becomes a serving
    publication, and every repair still binds its current promoted graph.
    """
    database=ATTRIBUTION.working_database(state)
    if database.is_file():
        with closing(sqlite3.connect(database.as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('BEGIN')
            names={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            required={'dashboard_checkpoint','dashboard_player_admission',
                'dashboard_player_metric','dashboard_player_game','game_dimension'}
            if required<=names and db.execute('SELECT 1 FROM dashboard_checkpoint LIMIT 1').fetchone():
                identity=hashlib.sha256()
                for query in ('SELECT graph_iri,input_sha256 FROM dashboard_checkpoint ORDER BY graph_iri',
                        'SELECT graph_iri,proof_sha256 FROM dashboard_player_admission ORDER BY graph_iri'):
                    for row in db.execute(query):identity.update(json.dumps(row,separators=(',',':')).encode())
                return dict(buildId='prepared-'+identity.hexdigest(),databasePath=str(database),evidenceMode='prepared',
                    preparedEvidenceSha256=identity.hexdigest())
    pointer=state/'serving/dashboard-current.json'
    return W.read(pointer) if pointer.is_file() else None


def open_repair_evidence(evidence):
    options='?mode=ro' if evidence.get('evidenceMode')=='prepared' else '?mode=ro&immutable=1'
    db=sqlite3.connect(Path(evidence['databasePath']).as_uri()+options,uri=True)
    db.execute('BEGIN')
    return db


def legacy_promotion(state,game_pk):
    """Reuse the current promotion owner; never export or reconstruct RDF."""
    promotion=ATTRIBUTION.latest_promotion(state,game_pk)
    path=Path(promotion['path']);marker=W.read(path)
    checked=W.I.validated_promotion_record(state,path,game_pk,W.I.query_index_contract_admission())
    if checked['authoritativeRdfSha256']!=promotion['authoritativeRdfSha256']:
        raise ValueError('Q4L current promotion RDF differs')
    manifest=W.I.retained_artifact(state,game_pk,marker['rmlManifestSha256'],Path(marker['rmlManifest']))
    content=W.read(manifest)
    rdf=W.I.retained_artifact(state,game_pk,content['outputSha256'],Path(content['outputPath']))
    if not rdf.is_file() or W.sha(rdf)!=promotion['authoritativeRdfSha256']:
        raise ValueError('Q4L requires the exact retained promoted RDF')
    return dict(promotion,rdfPath=str(rdf),graph=checked['authoritativeGraph'])


def legacy_batting_admission(state,promotion,game_pk):
    """Bind the existing B1 owner proof when old promotion lacks that field."""
    marker=W.read(Path(promotion['path']))
    if marker.get('battingAdmission'):return None
    current=W.I.validated_promotion_record(state,Path(promotion['path']),game_pk,W.I.query_index_contract_admission())
    proof=E.EXISTING_GRAPH.load(E,state,current,'batting',SCORING.B)
    if proof is None:raise ValueError('Q4L awaits its existing independent B1 source proof')
    path=E.refresh_path(state,current,'b1',proof['implementationSha256'])
    if E.sha(path)!=proof['proofSha256']:raise ValueError('Q4L independent B1 proof changed')
    binding=dict(decision=LEGACY_DECISION,mode='current-batting-source-census',
        promotionSourceSha256=current['rawSha256'],sourceSha256=proof['sourceSha256'],
        originalProofSha256=proof['proofSha256'],sourceProducerSha256=proof['sourceProducerSha256'],
        originalProofPath=str(path),originalReceiptSha256=E.sha(path.with_suffix('.receipt.json')))
    return dict(path=str(path),sha256=proof['proofSha256'],sourceBinding=binding)


def legacy_requests(state,publication,connection,version,excluded):
    """Bound discovery to prepared regular-season offensive PA exclusions.

    Each positive request is immutable within this existing repair owner.
    Missing inputs and nonmatching cases remain observations in its work list.
    """
    if W.read(ROOT/LEGACY_DECISION)['status']!='accepted':raise ValueError('Q4L is not accepted')
    if not connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='game_dimension'").fetchone():
        return [],[]
    query='''SELECT DISTINCT g.game_pk,g.graph_iri,p.player FROM game_dimension g
        JOIN dashboard_player_metric p USING(graph_iri)
        WHERE g.season=2026 AND g.game_set='regular_season' AND p.complete=0
        AND p.reason='OFFICIAL_PA_POPULATION' AND p.metric_id IN
        ('offensive-reach','hidden-help-rate','empty-game-rate','contribution-path-diversity','tfs','paq-2','paq-a','paq-2.1')
        ORDER BY g.game_pk,p.player'''
    cases={}
    for game_pk,graph,player in connection.execute(query):
        if game_pk not in excluded:cases.setdefault(game_pk,dict(gamePk=game_pk,graph=graph,players=[]))['players'].append(player)
    helper=legacy_helper()
    requests=[];held=[]
    for game_pk,case in cases.items():
        try:
            promotion=legacy_promotion(state,game_pk)
            if promotion['graph']!=case['graph']:raise ValueError('Q4L prepared graph differs from current promotion')
            witnesses=ATTRIBUTION.retained_witnesses(state,game_pk)
            # The accepted worked witness is independently hash-pinned even
            # when its old quarantine receipt was not an EG1 repair receipt.
            if initial_credit_case(game_pk):
                try:
                    witness=acquire(state,game_pk,initial_credit=True)
                    witness['provenance']=dict(path=str(INITIAL_CREDIT_EVIDENCE),sha256=W.sha(INITIAL_CREDIT_EVIDENCE))
                    if not any(w['sha256']==witness['sha256'] for w in witnesses):witnesses.append(witness)
                except ValueError:pass
            if not witnesses:
                held.append(dict(gamePk=game_pk,reason='q4l-no-retained-response'));continue
            rdf=Graph().parse(promotion['rdfPath']);matches=[];issues=[]
            for witness in witnesses:
                try:
                    raw=Path(witness['path']).read_bytes()
                    if hashlib.sha256(raw).hexdigest()!=witness['sha256']:raise ValueError('Q4L retained response changed')
                    selected=helper.select(raw,game_pk,rdf)
                    requested={str(r['atBatIndex']) for r in selected.get('battingCensus',{}).get('members',[])
                        if str(r['atBatIndex']) in selected.get('plateAppearances',[]) and
                        ({r['player'],*(SCORING.B.BASE+'data/player/'+b['playerId'] for b in r.get('actualBatters',[]))}&set(case['players']))}
                    if selected.get('plateAppearances'):
                        selected=helper.select(raw,game_pk,rdf,indices=sorted(requested))
                    if selected.get('plateAppearances'):matches.append((witness,selected))
                    elif selected.get('unresolved'):issues.append(dict(sourceSha256=witness['sha256'],unresolved=selected['unresolved']))
                except (ValueError,KeyError) as error:issues.append(dict(sourceSha256=witness['sha256'],error=str(error)))
            if not matches:
                held.append(dict(gamePk=game_pk,reason='q4l-no-supported-selection',selectionIssues=issues));continue
            # Separate responses cannot silently choose competing identities
            # or official-credit/award facts. Source provenance may differ.
            def scope(selected):
                return dict(plateAppearances=selected['plateAppearances'],context=selected['context'],
                    mapNames=selected['mapNames'],identities=[{k:v for k,v in r.items() if k!='sourceSha256'}
                        for r in selected['identityReuses']])
            if any(scope(s)!=scope(matches[0][1]) for _,s in matches[1:]):
                held.append(dict(gamePk=game_pk,reason='q4l-conflicting-retained-selections'));continue
            witness,selected=matches[0]
            marker=W.read(Path(promotion['path']));proof_path=Path(marker.get('battingAdmission',''))
            if proof_path.is_file():
                if W.sha(proof_path)!=marker.get('battingAdmissionSha256'):raise ValueError('Q4L retained B1 proof changed')
                proof=W.read(proof_path);source_path=proof_path.with_suffix('.source.json')
                if source_path.is_file():
                    if W.sha(source_path)!=proof.get('sourceCensusSha256'):raise ValueError('Q4L retained B1 census changed')
                    recorded=W.read(source_path).get('retainedBatterActIdentities',{})
                    prior=[{k:v for k,v in r.items() if k not in {'provenance','sourceSha256'}}
                        for r in recorded.get('identities',[])]
                    if (recorded.get('decision')==LEGACY_DECISION and all(
                            {k:v for k,v in r.items() if k!='sourceSha256'} in prior for r in selected['identityReuses'])):
                        held.append(dict(gamePk=game_pk,reason='q4l-identity-already-retained'));continue
            request=dict(decision=LEGACY_DECISION,gamePk=game_pk,
                preparedExclusions=case,promotion=promotion,sourceWitness=witness,selected=selected,
                implementationSha256=version,retainedBattingAdmission=legacy_batting_admission(state,promotion,game_pk))
            data=(json.dumps(request,sort_keys=True,separators=(',',':'))+'\n').encode()
            digest=hashlib.sha256(data).hexdigest()
            path=state/'pipeline/control/mlb-game/empty-game-addition'/game_pk/'requests'/(digest+'.json')
            if path.exists():
                if path.read_bytes()!=data:raise ValueError('Q4L immutable request changed')
            else:W.TX.atomic_bytes(path,data)
            requests.append(dict(gamePk=game_pk,players=case['players'],firstRoute=False,
                requestPath=str(path),requestSha256=digest))
        except (ValueError,KeyError,OSError) as error:
            held.append(dict(gamePk=game_pk,reason='q4l-discovery-deferred',error=str(error)))
    return requests,held


def official_credit_turns(state,case,connection=None,*,individual=None,counts=None):
    """Find approved substituted turns still blocking published exact PA rates.

    This schedules the existing EG4 selector; it does not decide statistical
    credit. Source-only replacement warnings and unrelated graph failures do
    not reopen a completed Empty Game or authorize another mapping family.
    """
    if connection is None:
        publication=repair_evidence(state)
        if publication is None:return {}
        if publication['buildId']<=W.read(INVENTORY)['publicationId']:return {}
        with closing(open_repair_evidence(publication)) as db:
            return official_credit_turns(state,case,db)
    if individual is None:
        row=connection.execute('SELECT proof_json FROM dashboard_player_admission WHERE graph_iri=?',
            (case['graph'],)).fetchone()
        if not row:return {}
        individual=json.loads(row[0])
    if counts is None:
        counts=dict(connection.execute('SELECT player,plate_appearances FROM dashboard_player_game WHERE graph_iri=?',
            (case['graph'],)).fetchall())
    approved={p['player'] for p in case['excludedPlayerGames']}
    initial=initial_credit_case(case.get('gamePk'))
    turns={}
    for person in individual.get('players',[]):
        player=person.get('player');issues=person.get('issues',[])
        if (player not in approved or counts.get(player) is not None or person.get('status')!='withheld'
                or not any(i.get('code')=='PLAYER_GRAPH_CONFORMANCE' for i in issues)):continue
        indices={str(i['atBatIndex']) for i in issues
                 if i.get('code')=='OFFENSIVE_REPLACEMENT_WITHIN_TURN' and 'atBatIndex' in i}
        # The current source reader can already clear the initial PH warning.
        # The named credit repair remains outstanding until its graph exists;
        # generic graph-only failures elsewhere do not become source repairs.
        if initial and player==SCORING.B.BASE+'data/player/'+str(initial['play']['matchup']['batter']['id']):
            indices.add(str(initial['atBatIndex']))
        if indices:turns[player]=sorted(indices)
    if not turns:return {}
    rates={r[0] for r in connection.execute('''SELECT DISTINCT player FROM dashboard_player_metric
        WHERE graph_iri=? AND metric_id!='empty-game-rate' AND complete=0 AND reason='OFFICIAL_PA_POPULATION' ''',
        (case['graph'],))}
    return {player:indices for player,indices in turns.items() if player in rates}


def outstanding(state,case,connection=None,*,include_credit=True):
    """Read latest prepared evidence, with the published snapshot as fallback."""
    if connection is None:
        publication=repair_evidence(state)
        if publication is None:return None
        if publication['buildId']<=W.read(INVENTORY)['publicationId']:return None
        with closing(open_repair_evidence(publication)) as db:
            return outstanding(state,case,db,include_credit=include_credit)
    proof=connection.execute('SELECT proof_json FROM dashboard_player_admission WHERE graph_iri=?',
            (case['graph'],)).fetchone()
    counts=dict(connection.execute('SELECT player,plate_appearances FROM dashboard_player_game WHERE graph_iri=?',
            (case['graph'],)).fetchall())
    unknown={p['player'] for p in case['excludedPlayerGames'] if counts.get(p['player']) is None}
    # Complete whole-game B1 admission needs no individual-player proof.
    # Only selected players with unknown PA counts need the newer reader.
    individual=None
    if unknown:
        if not proof:return None
        individual=json.loads(proof[0])
        individual=dict(individual,players=[p for p in individual.get('players',[]) if p.get('player') in unknown])
        if E.PLAYER_PARTICIPATION.needs_compound_refresh(individual):return None
    rows=connection.execute("SELECT player,complete FROM dashboard_player_metric WHERE graph_iri=? AND metric_id='empty-game-rate'",
            (case['graph'],)).fetchall()
    current=dict(rows)
    if any(p['player'] not in current for p in case['excludedPlayerGames']):return None
    credit=(official_credit_turns(state,case,connection,individual=individual,counts=counts)
            if include_credit and unknown else {})
    return [p['player'] for p in case['excludedPlayerGames'] if not current[p['player']] or p['player'] in credit]


def prepare(raw):
    with tempfile.TemporaryDirectory(prefix='baseballo-eg1-context-') as directory:
        source=Path(directory)/'input.json';output=Path(directory)/'context.json'
        source.write_bytes(raw)
        command=subprocess.run([sys.executable,'-B',str(BK.CONTEXT_PATH),str(source),str(output)],
            capture_output=True,text=True,encoding='utf-8',timeout=120)
        if command.returncode:raise ValueError('EG1 context failed: '+command.stderr[-4000:])
        return W.read(output)


def select_official_credit(raw,game_pk,players,turns):
    """Select only existing EG4 credit products, independent of runner repair."""
    case=approved_case(game_pk)
    if not set(players)<={p['player'] for p in case['excludedPlayerGames']} or not set(turns)<=set(players):
        raise ValueError('EG4 selection exceeds approved player-games')
    if str(json.loads(raw).get('gamePk'))!=game_pk:raise ValueError('EG4 source game differs')
    initial=initial_credit_case(game_pk)
    if initial:
        player=SCORING.B.BASE+'data/player/'+str(initial['play']['matchup']['batter']['id'])
        if (players!=[player] or turns!={player:[str(initial['atBatIndex'])]}
                or hashlib.sha256(raw).hexdigest()!=initial['retainedInput']['sha256']):
            raise ValueError('EG4N requires its exact retained source and approved player/turn')
    census=SCORING.B.census(raw,game_pk)
    requested=[(player,str(i)) for player in players for i in turns.get(player,[])]
    if len(requested)!=len(set(requested)):raise ValueError('EG4 duplicate requested turn')
    pas={i for _,i in requested}
    for player,index in requested:
        members=[r for r in census['members'] if str(r['atBatIndex'])==index]
        if len(members)!=1:raise ValueError('EG4 requested turn has no unique source member')
        member=members[0]
        batters={member['player'],*(SCORING.B.BASE+'data/player/'+str(b['playerId']) for b in member.get('actualBatters',[]))}
        if player not in batters:raise ValueError('EG4 requested turn is outside selected batters')
    credits=[r for r in SCORING.S.pa_rows(census) if r['atBatIndex'] in pas]
    if not pas or len(credits)!=len(pas) or {r['atBatIndex'] for r in credits}!=pas:
        raise ValueError('EG4 requested credit is not independently reconciled')
    scoring=dict(officialPACredits=credits,rbiCredits=[],secondaryErrors=[])
    selected=dict(gamePk=game_pk,officialCreditOnly=True,players=players,plateAppearances=sorted(pas),
        scoring=scoring,battingCensus=census,unresolved=[],
        context=dict(gamePk=int(game_pk),**{C.CONTEXT_KEY:scoring}))
    if initial:
        selected['initialBatterCreditDecision']=INITIAL_CREDIT_DECISION
        selected['unresolvedDependencies']=[dict(atBatIndex=initial['atBatIndex'],
            code='RETAINED_ACT_IDENTITY_AND_COUNT_AWARD',
            observedAuthoritativeRdfSha256='e71c0ec6bfb4a709c3ce88ed0aaf0a5e58557605db8b995830b445c7e155daa4',
            detail='This baseline has the generic Crawford act and lacks the Robles act/count award. Their separate Q4/Q5 repair is outside this official-credit addition.')]
    return selected


def select(raw,game_pk,players,*,credit_turns=None):
    case=approved_case(game_pk)
    if not set(players)<={p['player'] for p in case['excludedPlayerGames']}:
        raise ValueError('EG1 selection exceeds approved player-games')
    if credit_turns is not None:return select_official_credit(raw,game_pk,players,credit_turns)
    document=prepare(raw)
    if str(document.get('gamePk'))!=game_pk:raise ValueError('EG1 source game differs')
    player_ids={p.rsplit('/',1)[-1] for p in players}
    plays=document['liveData']['plays']['allPlays']
    pas={str(p['atBatIndex']) for p in plays if str(p.get('matchup',{}).get('batter',{}).get('id')) in player_ids
        or any(b['playerId'] in player_ids for b in p[C.CONTEXT_KEY].get('batterParticipations',[]))
        or any(str(r.get('details',{}).get('runner',{}).get('id')) in player_ids for r in p.get('runners',[]))}
    if not pas:return None
    # SHACL's existing source selector distinguishes unsupported PAs. Keep them
    # as explicit gaps while repairing independent, supported PA patterns.
    census=R.P.R.census(raw,game_pk);game=census['game']
    _,members=R.P.shape_text(dict(resolution=dict(census,
        resolutions=[r for r in census['resolutions'] if r['pa'].rsplit('/',1)[-1] in pas],
        nonMovementRecords=[r for r in census.get('nonMovementRecords',[]) if r['pa'].rsplit('/',1)[-1] in pas]),
        batting=dict(game=game,sourceSha256=census['sourceSha256'],members=[dict(pa=game+'/plate-appearance/'+p) for p in sorted(pas)])))
    unsupported=[m for m in members if m['status']!='pending']
    pas={m['plateAppearance'].rsplit('/',1)[-1] for m in members if m['status']=='pending'}
    if not pas:return dict(noSupportedAddition=True,unresolved=unsupported)
    selected=R.select_case(raw,game_pk,dict(plateAppearances=sorted(pas),allowEmptyRunnerSelection=True))
    episode_keys={(r['atBatIndex'],r['runnerIndex']) for r in selected['episodes']}
    placeholder_keys={(r['pa'].rsplit('/',1)[-1],str(r['runnerIndex'])) for r in census.get('nonMovementRecords',[])
                      if r['pa'].rsplit('/',1)[-1] in pas}
    scoped={str(p['atBatIndex']):p for p in plays if str(p['atBatIndex']) in pas}
    for item in selected['context']['liveData']['plays']['allPlays']:
        rows=item[C.CONTEXT_KEY]['runnerEpisodes']
        if rows:scoped.setdefault(rows[0]['atBatIndex'],item)
    products={rows[0]['atBatIndex']:p[C.CONTEXT_KEY] for p in selected['context']['liveData']['plays']['allPlays']
        if (rows:=p[C.CONTEXT_KEY]['runnerEpisodes'])}
    originals={str(p['atBatIndex']):p for p in plays}
    balks=[];independent=[]
    for pa,play in scoped.items():
        original=originals[pa]
        play['runners']=[r for r in original.get('runners',[])
            if (pa,str(r[C.CONTEXT_KEY]['runnerIndex'])) in episode_keys | placeholder_keys]
        play[C.CONTEXT_KEY].update(products.get(pa,{}))
        rows=[r for r in original[C.CONTEXT_KEY].get('balkAdvances',[])
            if (pa,r['runnerIndex']) in episode_keys]
        play[C.CONTEXT_KEY]['balkAdvances']=rows;balks.extend(rows)
        # A selected history may continue in a later PA. Its existing complete
        # resolution check includes every runner there, so retain the approved
        # D2 type dependencies for that PA too. Only the type overlay expands;
        # runner facts and histories remain limited to the selected episodes.
        rows=original[C.CONTEXT_KEY].get('defensiveIndifferenceActs',[])
        play[C.CONTEXT_KEY]['defensiveIndifferenceActs']=rows;independent.extend(rows)
    selected['context']['liveData']['plays']['allPlays']=list(scoped.values())
    parts=[p for p in document[C.CONTEXT_KEY].get('compoundDoublePlayParts',[]) if p['atBatIndex'] in pas]
    selected['context'][C.CONTEXT_KEY]['compoundDoublePlayParts']=parts
    scoring={name:[row for row in document[C.CONTEXT_KEY].get(name,[])
        if row['atBatIndex'] in pas and (name=='officialPACredits' or (row['atBatIndex'],row['runnerIndex']) in episode_keys)]
        for name in ('officialPACredits','rbiCredits','secondaryErrors')}
    selected['context'][C.CONTEXT_KEY].update(scoring)
    selected.update(balks=balks,independent=independent,plateAppearances=sorted(pas),unresolved=unsupported,players=players,
        contactCensus=CONTACT.census(raw,game_pk),scoring=scoring,
        battingCensus=SCORING.B.census(raw,game_pk) if scoring['officialPACredits'] or parts else {})
    return selected


def execution_inputs(raw,game_pk,selected,context,mapping):
    W.atomic(context,selected['context'])
    if selected.get('legacyBatterIdentityDecision'):
        W.A.subset_mapping(game_pk,mapping,tuple(selected['mapNames']))
        venue=str(selected['context']['gameData']['venue']['id'])
        if not venue.isdecimal():raise ValueError('Q4L venue identity is invalid')
        mapping.write_text(mapping.read_text(encoding='utf-8').replace('{$.gameData.venue.id}',venue),encoding='utf-8',newline='\n')
        return
    if selected.get('officialCreditOnly'):
        W.A.subset_mapping(game_pk,mapping,tuple(name for name in SCORING.MAPS if name.startswith('OfficialPA')))
        return
    # RootSource supplies only existing constant rule/artifact dependencies.
    (context.parent/'game.json').write_bytes(raw)
    uncaught=any(p.get(C.CONTEXT_KEY,{}).get('isUncaughtThirdStrike') for p in selected['context']['liveData']['plays']['allPlays'])
    maps=MAPS if uncaught else tuple(name for name in MAPS if not name.startswith('UncaughtThirdStrike'))
    W.A.subset_mapping(game_pk,mapping,maps)
    venue=str(selected['context']['gameData']['venue']['id'])
    if not venue.isdecimal():raise ValueError('EG1 venue identity is invalid')
    text=mapping.read_text(encoding='utf-8').replace('{$.gameData.venue.id}',venue)
    umpires={str(r.get('official',{}).get('id','')) for r in json.loads(raw).get('liveData',{}).get('boxscore',{}).get('officials',[])
             if r.get('officialType')=='Home Plate'}
    umpire=next(iter(umpires)) if len(umpires)==1 else ''
    if '{$.homePlateUmpire.id}' in text and not umpire.isdecimal():raise ValueError('EG1 home plate umpire identity is unavailable')
    mapping.write_text(text.replace('{$.homePlateUmpire.id}',umpire),encoding='utf-8',newline='\n')


def shapes(game_pk,selected):
    if selected.get('legacyBatterIdentityDecision'):return legacy_helper().shapes(game_pk,selected)
    if selected.get('officialCreditOnly'):return SCORING.shapes(selected['scoring'])
    parts=[R.shapes(game_pk,selected),BK.shapes(game_pk,selected['balks']),
        D2.shapes(game_pk,selected.get('independent',[])),SCORING.shapes(selected.get('scoring',{}))]
    game='https://baseballontology.org/data/game/'+game_pk
    compounds=selected['context'][C.CONTEXT_KEY]['compoundDoublePlayParts']
    for pa in {p['atBatIndex'] for p in compounds}:
        parts.append(K.shapes(game_pk,dict(pa=game+'/plate-appearance/'+pa,result=game+'/plate-appearance/'+pa+'/result',
            parts=[p for p in compounds if p['atBatIndex']==pa])))
    return '\n'.join(parts)


def credit_roster_matches(source,current):
    """Keep the original roster when a later witness omits an unused zero."""
    if source['roster']==current['roster']:return True
    old={r['player']:r for r in source['roster']};new={r['player']:r for r in current['roster']}
    if len(old)!=len(source['roster']) or len(new)!=len(current['roster']):return False
    if not new.keys()<=old.keys() or any(row!=old[player] for player,row in new.items()):return False
    # A zero-PA participant can still have an actual Batter Act. Only an
    # unrelated roster member may lack the later witness; retain its original
    # zero evidence and every original graph/roster obligation unchanged.
    participants={r['player'] for census in (source,current) for r in census['members']}
    participants.update(SCORING.B.BASE+'data/player/'+str(b['playerId'])
        for census in (source,current) for r in census['members'] for b in r.get('actualBatters',[]))
    return all(SCORING.B.integer(old[p].get('officialPA')) and old[p]['officialPA']==0
               and p not in participants for p in old.keys()-new.keys())


def project_census(field,source,selected):
    """Extend only the exact accepted selection; keep every old obligation.

    A later source may support additional histories beyond EG1's selected
    dependencies. Those are not mapped, added to the check or called complete.
    An overlapping history retains its original constraints; the addition's
    own SHACL also checks the selected source, so conflicts still fail.
    """
    if selected.get('officialCreditOnly') and field!='battingAdmission':return None
    if selected.get('legacyBatterIdentityDecision') and field not in {'battingAdmission','clockAdmission'}:return None
    updated=copy.deepcopy(source)
    provenance=dict(decision=DECISION,sourceWitness=selected['sourceWitness'],
        projectionImplementationSha256=W.sha(Path(__file__)))
    if selected.get('initialBatterCreditDecision'):
        provenance['initialBatterCreditDecision']=selected['initialBatterCreditDecision']
    if selected.get('legacyBatterIdentityDecision'):
        provenance.update(decision=LEGACY_DECISION,legacyBatterIdentityDecision=LEGACY_DECISION,
            identityRequest=selected['identityRequest'])
        if field=='clockAdmission':
            projected=legacy_helper().project_clock_census(source,selected)
            if projected is None:return None
            updated,shape,details=projected
            return updated,shape,dict(details,identityRequest=selected['identityRequest'])
    if field=='battingAdmission':
        current=selected.get('battingCensus',{})
        selected_pas={r['subject'] for r in selected.get('scoring',{}).get('officialPACredits',[])}
        selected_pas.update(r['pa'] for r in current.get('members',[]) if r.get('compoundResultType')
            and str(r['atBatIndex']) in selected['plateAppearances'])
        if not selected_pas:return None
        if not selected.get('legacyBatterIdentityDecision') and source.get('retainedBatterActIdentities'):
            current=SCORING.B.preserve_batter_identities(source,current,
                {r['atBatIndex'] for r in current['members'] if r['pa'] in selected_pas})
        new={r['pa']:r for r in current.get('members',[]) if r['pa'] in selected_pas}
        roster_matches=(source['roster']==current['roster'] or
            (selected.get('scoring',{}).get('officialPACredits') and credit_roster_matches(source,current)))
        if len(new)!=len(selected_pas) or not roster_matches:
            raise ValueError('EG4 credit witness differs from the retained roster/counts')
        updated['members']=[copy.deepcopy(new.get(r['pa'],r)) for r in source['members']]
        if selected.get('legacyBatterIdentityDecision'):
            old=source.get('retainedBatterActIdentities',dict(decision=LEGACY_DECISION,identities=[]))
            incoming=current['retainedBatterActIdentities']
            if old['decision']!=LEGACY_DECISION or incoming['decision']!=LEGACY_DECISION:
                raise ValueError('Q4L retained identity decision differs')
            identities=copy.deepcopy(old['identities'])
            for row in incoming['identities']:
                previous=[r for r in identities if r['atBatIndex']==row['atBatIndex']]
                if previous:
                    # A prior verified choice cannot be replaced by this job.
                    if any({k:v for k,v in r.items() if k!='provenance'}!=row for r in previous):
                        raise ValueError('Q4L would change a prior retained identity')
                    continue
                identities.append(dict(copy.deepcopy(row),provenance=copy.deepcopy(selected['identityRequest'])))
            updated['retainedBatterActIdentities']=dict(decision=LEGACY_DECISION,identities=identities)
        indices={r['atBatIndex'] for r in new.values()}
        updated['issues']=[i for i in source['issues'] if not (
            i.get('code') in {'OFFENSIVE_REPLACEMENT_WITHIN_TURN','UNRESOLVED_COMPLETED_RESULT'} and i.get('atBatIndex') in indices)
            and i.get('code')!='PLAYER_PA_MISMATCH']
        from collections import Counter
        counts=Counter(r['player'] for r in updated['members'] if r.get('resultType'))
        for person in updated['roster']:
            if counts[person['player']]!=person['officialPA']:
                updated['issues'].append(dict(code='PLAYER_PA_MISMATCH',player=person['player'],reported=person['officialPA'],observed=counts[person['player']]))
        updated['status']='withheld' if updated['issues'] else 'reconciled'
        provenance.update(officialPACreditDecision=PA_CREDIT_DECISION,updatedPlateAppearances=sorted(selected_pas))
        return updated,SCORING.B.shape_text(updated),provenance
    if field=='runnerResolutionAdmission':
        acts={source['game']+'/runner-act/movement/'+r['atBatIndex']+'/'+r['runnerIndex']
              for r in selected.get('independent',[])}
        changed=[]
        for row in updated['resolutions']:
            if row['act'] in acts and not row.get('stealAttempt'):
                row['stealAttempt']=True;changed.append(row['act'])
        if not changed:return None
        provenance.update(independentRunningDecision=INDEPENDENT_DECISION,updatedActTypes=sorted(changed))
        return updated,R.P.R.shape_text(updated),provenance
    if field=='runnerHistoryAdmission':
        previous={h['lifetimeKey'] for h in source['history']['histories']}
        additions=[h for h in selected['history']['histories'] if h['lifetimeKey'] not in previous]
        if not additions:return None
        keys={h['lifetimeKey'] for h in additions}
        updated['history']['histories'].extend(copy.deepcopy(additions))
        for name in ('episodeMembership','placementAdjudications'):
            updated['history'].setdefault(name,[]).extend(copy.deepcopy([
                r for r in selected['history'].get(name,[]) if r['lifetimeKey'] in keys]))
        provenance['addedHistoryKeys']=sorted(keys)
        return updated,R.H.shape_text(updated),provenance
    if field=='contactContinuationAdmission':
        selected_pas=set(selected['plateAppearances'])
        current={p['atBatIndex']:p for p in selected['contactCensus']['plays'] if p['atBatIndex'] in selected_pas}
        # A selected runner history can continue in a later PA. Its accepted
        # dependency mappings add contact links there too; project those exact
        # obligations, without requiring other runners from the later play.
        prior={p['atBatIndex']:p for p in source['plays']}
        full={p['atBatIndex']:p for p in selected['contactCensus']['plays']}
        dependencies={}
        for play in selected.get('context',{}).get('liveData',{}).get('plays',{}).get('allPlays',[]):
            for link in play.get(C.CONTEXT_KEY,{}).get('battedRunnerResolutions',[]):
                pa=link['atBatIndex']
                if pa not in selected_pas and pa in full:
                    dependencies.setdefault(pa,[]).append(link)
        for pa,links in dependencies.items():
            original=prior.get(pa,dict(links=[],memberships=[]))
            projected=copy.deepcopy(full[pa])
            for key,additions in (
                    ('links',links),
                    ('memberships',[m for m in selected['history'].get('episodeMembership',[]) if m['atBatIndex']==pa])):
                rows=copy.deepcopy(original.get(key,[]))
                for row in additions:
                    if row not in full[pa].get(key,[]):
                        raise ValueError('EG1 contact dependency differs from its source census')
                    if row not in rows:rows.append(copy.deepcopy(row))
                projected[key]=rows
            if any(any(row not in projected[key] for row in full[pa].get(key,[])) for key in ('links','memberships')):
                projected['status']='withheld'
                # The selected history adds only a subset. Other links already
                # present in RDF are allowed only when this same source census
                # independently supports them; their presence is not required.
                projected['allowedLinks']=copy.deepcopy(full[pa]['links'])
            current[pa]=projected
        changed=[]
        for number,old in enumerate(source['plays']):
            new=current.get(old['atBatIndex'])
            if new is None or old==new:continue
            # An addition must retain all previous links and memberships.
            # Its current source census, not this projection, selects new ones.
            if any(any(r not in new.get(key,[]) for r in old.get(key,[])) for key in ('links','memberships')):
                raise ValueError('EG1 contact census would remove an existing source obligation')
            if old.get('playId')!=new.get('playId'):
                raise ValueError('EG1 contact census would change an existing contact identity')
            updated['plays'][number]=copy.deepcopy(new);changed.append(old['atBatIndex'])
        previous_pas={p['atBatIndex'] for p in source['plays']}
        for pa,new in current.items():
            if pa not in previous_pas:
                updated['plays'].append(copy.deepcopy(new));changed.append(pa)
        if not changed:return None
        provenance['updatedContactPlateAppearances']=sorted(changed)
        return updated,CONTACT.shape_text(updated),provenance
    return None


def revalidate(*args):
    if args[6].get('legacyBatterIdentityDecision'):
        values=list(args);prior=args[6].get('retainedBattingAdmission');bindings={}
        if prior:
            values[0]=dict(args[0],battingAdmission=prior['path'],battingAdmissionSha256=prior['sha256'])
            bindings['battingAdmission']=prior['sourceBinding']
        return W.revalidate(*values,shape_text=shapes,decisions=dict(decision=LEGACY_DECISION),
            project_census=project_census,source_bindings=bindings)
    decisions=dict(decision=DECISION,balkDecision=BALK_DECISION,
        automaticWalkDecision=WALK_DECISION,independentRunningDecision=INDEPENDENT_DECISION,
        reviewedWalkDecision=REVIEW_WALK_DECISION,emptySelectionDecision=SELECTION_DECISION,
        officialPACreditDecision=PA_CREDIT_DECISION,secondaryErrorDecision=ERROR_DECISION,finalEmptyGameDecision=FINAL_DECISION)
    if args[6].get('initialBatterCreditDecision'):
        decisions['initialBatterCreditDecision']=args[6]['initialBatterCreditDecision']
    return W.revalidate(*args,shape_text=shapes,decisions=decisions,project_census=project_census)


def acquire(state,game_pk,*,reopen=False,initial_credit=False):
    approved_case(game_pk)
    if initial_credit:
        case=initial_credit_case(game_pk)
        if case is None:raise ValueError('Game is outside EG4N retained credit scope')
        source=state/case['retainedInput']['stateRelativePath'];expected=case['retainedInput']['sha256']
        if source.is_file():
            if W.sha(source)!=expected:raise ValueError('EG4N retained source changed')
            return dict(kind='retained-source-response',path=str(source),sha256=expected,
                gamePk=game_pk,decision=INITIAL_CREDIT_DECISION)
        witness=E.retained_raw_witness(state,dict(gamePk=game_pk,rawSha256=expected))
        if witness and witness['sha256']==expected:
            return dict(witness,gamePk=game_pk,decision=INITIAL_CREDIT_DECISION)
        raise ValueError('EG4N pinned retained source is unavailable; acquisition is outside this selection')
    directory=state/'pipeline/quarantine/mlb-game'/game_pk/'targeted-eg1'
    source=directory/'input.json';manifest=directory/'acquisition.json'
    if manifest.is_file() and source.is_file():
        witness=W.read(manifest)
        if W.sha(source)!=witness['sha256']:raise ValueError('EG1 acquisition changed')
        return witness
    # Prefer any retained game response; its distinct provenance stays explicit.
    marker_root=state/'pipeline/evidence/nifi/game-promotion'/game_pk
    marker=W.read(max(marker_root.glob('*.json'),key=lambda p:W.read(p)['promotedAtUtc']))
    witness=E.retained_raw_witness(state,dict(gamePk=game_pk,rawSha256=marker['rawSha256']))
    if witness:return witness
    if manifest.is_file():
        if not reopen:raise ValueError('EG1 successful input was retired; do not reacquire it implicitly')
        # D2/W5 permit recovery only after their exact successful-case retry
        # predicate matches. Preserve the earlier source receipt unchanged.
        archive=manifest.with_name('acquisition-'+W.sha(manifest)+'.json')
        if not archive.exists():archive.write_bytes(manifest.read_bytes())
    url=f'https://statsapi.mlb.com/api/v1.1/game/{game_pk}/feed/live'
    with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept':'application/json'}),timeout=60) as response:raw=response.read()
    if str(json.loads(raw).get('gamePk'))!=game_pk:raise ValueError('EG1 acquired game differs')
    directory.mkdir(parents=True,exist_ok=True)
    if source.exists():
        if source.read_bytes()!=raw:raise ValueError('EG1 interrupted acquisition has different bytes')
    else:
        temporary=source.with_suffix('.pending');temporary.write_bytes(raw);temporary.replace(source)
    witness=dict(kind='targeted-reacquisition',path=str(source),sha256=W.sha(source),gamePk=game_pk,
        url=url,decision=DECISION,acquiredAtUtc=W.TX.now())
    W.atomic(manifest,witness);return witness


def retire_input(state,result):
    """Only EG1-owned raw copies, and only after an exact successful promotion."""
    if not result.get('promotionEvidence'):return
    marker_path=Path(result['promotionEvidence']);marker=W.read(marker_path)
    addition=marker.get('targetedAddition',{});witness=addition.get('sourceWitness',{})
    if (addition.get('decision')!=DECISION or marker['gamePk']!=result['gamePk']
            or addition.get('sourceWitness')!=result.get('sourceWitness')):return
    owned=state/'pipeline/quarantine/mlb-game'/result['gamePk']/'targeted-eg1/input.json'
    candidates=[Path(addition['deltaPath']).parent/'game.json']
    if Path(witness['path']).resolve()==owned.resolve():candidates.append(owned)
    for source in candidates:
        if not source.exists():continue
        if W.sha(source)!=witness['sha256']:raise ValueError('EG1 raw copy changed before retirement')
        W.atomic(source.with_suffix('.retirement.json'),dict(sourceSha256=witness['sha256'],
            promotionEvidence=str(marker_path),promotionSha256=W.sha(marker_path),retiredAtUtc=W.TX.now()))
        source.unlink()


def fingerprint():
    return hashlib.sha256(Path(__file__).read_bytes()+Path(BK.__file__).read_bytes()+BK.SHAPE.read_bytes()
        +Path(D2.__file__).read_bytes()+D2.SHAPE.read_bytes()
        +Path(SCORING.__file__).read_bytes()+SCORING.SHAPE.read_bytes()
        +(HERE.parent/'shacl/authoritative.ttl').read_bytes()
        +(ROOT/'sparql/query-index/components/20-plate-appearance-results.rq').read_bytes()
        +(ROOT/'scripts/pipeline/test-query-index.ps1').read_bytes()
        +SCORING.B.fingerprint().encode()
        +R.fingerprint().encode()+INVENTORY.read_bytes()+INITIAL_CREDIT_EVIDENCE.read_bytes()
        +(ROOT/INITIAL_CREDIT_DECISION).read_bytes()+LEGACY_PATH.read_bytes()
        +(ROOT/LEGACY_DECISION).read_bytes()).hexdigest()


def automatic_walk_retry(state,case,previous):
    """Reopen only W4 matches in retained EG1 inputs, never every old success."""
    if previous.get('status') not in SUCCESS or previous.get('automaticWalkDecision')==WALK_DECISION:
        return False
    manifest=state/'pipeline/quarantine/mlb-game'/case['gamePk']/'targeted-eg1/acquisition.json'
    witness=(previous.get('sourceWitness') or previous.get('selected',{}).get('sourceWitness')
             or (W.read(manifest) if manifest.is_file() else {}))
    source=Path(witness.get('path',''))
    if not source.is_file():return False
    if W.sha(source)!=witness['sha256']:raise ValueError('W4 retained source changed')
    doc=W.read(source);players={p['player'].rsplit('/',1)[-1] for p in case['excludedPlayerGames']}
    candidates=[p for p in doc['liveData']['plays']['allPlays']
        if p.get('result',{}).get('eventType')=='walk'
        and str(p.get('matchup',{}).get('batter',{}).get('id')) in players
        and p.get('playEvents') and p['playEvents'][-1].get('isPitch') is False
        and p['playEvents'][-1].get('count',{}).get('balls')==4]
    if not candidates:return False
    doc[C.CONTEXT_KEY]={'runnerHistoryReconciliation':C.personal_runner_histories(source.read_bytes())}
    return any(C.runner_metric_evidence(p,str(p['atBatIndex']),str(doc['gameData']['game']['season']),
        document=doc)['awardAdvances'] for p in candidates)


def selection_repair_families(state,case,previous,players=None):
    """D2/W5: exact new selection plus a still-excluded approved player.

    A retained selection can diagnose D2 after raw retirement, but is never an
    ingestion input. The repair uses an independently checked original response.
    """
    pending=official_credit_turns(state,case) if 'graph' in case else {}
    needed={i for player,indices in pending.items() if players is None or player in players for i in indices}
    if previous.get('status') not in SUCCESS:return ['EG4-official-pa-credit'] if needed else []
    d2=previous.get('independentRunningDecision')!=INDEPENDENT_DECISION
    w5=previous.get('reviewedWalkDecision')!=REVIEW_WALK_DECISION
    eg2=previous.get('emptySelectionDecision')!=SELECTION_DECISION
    prior_contacts=previous.get('selected',{}).get('contactCensus')
    prior_context=previous.get('selected',{}).get('context',{})
    if not prior_context and previous.get('deltaPath') and previous.get('executionContextSha256'):
        context=Path(previous['deltaPath']).parent/'game-context.json'
        owner=(state/'pipeline/evidence/mlb-game'/case['gamePk']).resolve()
        if not context.resolve().is_relative_to(owner):raise ValueError('D2/W5 context is outside its game owner')
        if context.is_file():
            if W.sha(context)!=previous['executionContextSha256']:raise ValueError('D2/W5 retained context changed')
            prior_context=W.read(context)
    if prior_contacts is None and prior_context:
        # Successful additive receipts retain a hashed execution context rather
        # than duplicating the full selection. Read its original B2 obligations.
        prior_contacts=dict(plays=[dict(atBatIndex=str(p['atBatIndex']),
            links=p[C.CONTEXT_KEY]['battedRunnerResolutions'])
            for p in prior_context.get('liveData',{}).get('plays',{}).get('allPlays',[])
            if p.get('atBatIndex') is not None and 'battedRunnerResolutions' in p.get(C.CONTEXT_KEY,{})])
    eg2_completion=prior_contacts is not None
    award_completion=bool(prior_context)
    eg4=previous.get('officialPACreditDecision')!=PA_CREDIT_DECISION
    prior_scoring=previous.get('selected',{}).get('scoring')
    if needed:
        prior_credits=(prior_scoring or prior_context.get(C.CONTEXT_KEY,{})).get('officialPACredits',[])
        completed={str(r['atBatIndex']) for r in prior_credits}
        if needed-completed:return ['EG4-official-pa-credit']
    eg4_completion=(not eg4 and prior_scoring is not None and not prior_scoring.get('officialPACredits'))
    scoring_completion=prior_scoring is not None or bool(prior_context)
    eg5=previous.get('secondaryErrorDecision')!=ERROR_DECISION
    if not (d2 or w5 or eg2 or eg2_completion or award_completion or eg4 or eg4_completion or eg5 or scoring_completion):return []
    manifest=state/'pipeline/quarantine/mlb-game'/case['gamePk']/'targeted-eg1/acquisition.json'
    witness=(previous.get('sourceWitness') or previous.get('selected',{}).get('sourceWitness')
             or (W.read(manifest) if manifest.is_file() else {}))
    source=Path(witness.get('path',''));raw=None
    if source.is_file():
        if W.sha(source)!=witness['sha256']:raise ValueError('D2/W5 retained source changed')
        raw=source.read_bytes();doc=json.loads(raw)
    else:
        doc=prior_context
    plays=doc.get('liveData',{}).get('plays',{}).get('allPlays',[])
    if players is None:players=outstanding(state,case)
    if not players:return []
    ids={p.rsplit('/',1)[-1] for p in players}
    families=set()
    old_contacts={str(p['atBatIndex']):p for p in (prior_contacts or {}).get('plays',[])}
    award_key=lambda r:(r['atBatIndex'],r['runnerIndex'],r['ruleIri'])
    old_awards={award_key(r) for p in prior_context.get('liveData',{}).get('plays',{}).get('allPlays',[])
                for r in p.get(C.CONTEXT_KEY,{}).get('awardAdvances',[])}
    contact_history=None
    scoring_rows=None
    previous_scoring=prior_scoring or prior_context.get(C.CONTEXT_KEY,{})
    row_key=lambda r:json.dumps(r,sort_keys=True,separators=(',',':'))
    old_scoring={name:{row_key(r) for r in previous_scoring.get(name,[])} for name in ('secondaryErrors','rbiCredits')}
    old_independent={(r['atBatIndex'],r['runnerIndex']) for p in prior_context.get('liveData',{}).get('plays',{}).get('allPlays',[])
        for r in p.get(C.CONTEXT_KEY,{}).get('defensiveIndifferenceActs',[])}
    if eg4_completion and raw is not None:
        # The earlier attempt emitted no credit because an unrelated neutral
        # defensive prefix blocked B1. Reopen only a newly reconciled credit
        # for a still-excluded player, using the exact retained full response.
        credits=SCORING.S.pa_rows(SCORING.B.census(raw,case['gamePk']))
        if any(row['player'] in players for row in credits):families.add('EG4-official-pa-credit')
    for play in plays:
        batter=str(play.get('matchup',{}).get('batter',{}).get('id'))
        affected=batter in ids or any(str(r.get('details',{}).get('runner',{}).get('id')) in ids for r in play.get('runners',[]))
        substituted=any(e.get('position',{}).get('abbreviation')=='PH' and
            (str(e.get('player',{}).get('id')) in ids or str(e.get('replacedPlayer',{}).get('id')) in ids)
            for e in play.get('playEvents',[]))
        if scoring_completion and raw is not None and affected:
            if scoring_rows is None:scoring_rows=SCORING.select(raw,case['gamePk'])
            if any(str(r['atBatIndex'])==str(play.get('atBatIndex')) and row_key(r) not in old_scoring[name]
                   for name in old_scoring for r in scoring_rows[name]):families.add('EG5-scoring-completion')
        if prior_context and raw is not None and affected:
            if contact_history is None:contact_history=C.personal_runner_histories(raw)
            if any((r['atBatIndex'],r['runnerIndex']) not in old_independent
                   for r in C.defensive_indifference_evidence(play,contact_history)):families.add('EG6-independent-running')
        if (award_completion and raw is not None and affected
                and play.get('result',{}).get('eventType') in {'walk','intent_walk','hit_by_pitch','catcher_interf'}):
            # Earlier repairs can have skipped a then-unresolved turn entirely.
            # Compare selected facts, not decision labels or the successful
            # receipt alone. The unchanged source selector owns award evidence.
            if contact_history is None:contact_history=C.personal_runner_histories(raw)
            doc[C.CONTEXT_KEY]={'runnerHistoryReconciliation':contact_history}
            awards=C.runner_metric_evidence(play,str(play['atBatIndex']),
                str(doc.get('gameData',{}).get('game',{}).get('season')),document=doc)['awardAdvances']
            if any(award_key(r) not in old_awards for r in awards):families.add('EG1-award-completion')
        if (eg2_completion and raw is not None and affected
                and str(play.get('atBatIndex')) in old_contacts
                and play.get('result',{}).get('eventType') in C.BATTED_RUNNER_RESULT_TYPES):
            # Reopen only an earlier withheld B2 selection that the current
            # approved selector can complete from the hash-checked response.
            if contact_history is None:contact_history=C.personal_runner_histories(raw)
            new=C.batted_runner_resolution_links(play,str(play['atBatIndex']),contact_history)
            if any(r not in old_contacts.get(str(play['atBatIndex']),{}).get('links',[]) for r in new):
                families.add('EG2a-contact-prefix')
        if (affected or substituted) and previous.get('finalEmptyGameDecision')!=FINAL_DECISION:
            old_parts=prior_context.get(C.CONTEXT_KEY,{}).get('compoundDoublePlayParts',[])
            if any(p not in old_parts for p in C.compound_double_play_parts(play)):
                families.add('EG6-compound-result')
            if raw is None and prior_context:
                # This hashed context diagnoses a new selection only. Execution
                # still recovers and checks original bytes through EG1's owner.
                complete_rows=all(str(r.get(C.CONTEXT_KEY,{}).get('runnerIndex',i))==str(i)
                    for i,r in enumerate(play.get('runners',[])))
                if complete_rows and any(row_key(r) not in old_scoring['secondaryErrors']
                       for r in C.secondary_error_rows(play,case['gamePk'],not C.accounted_runner_history_reviews(play)['issues'])):
                    families.add('EG6-error-association')
                kinds={r.get('details',{}).get('eventType') for r in play.get('runners',[])}
                placement=any(e.get('details',{}).get('eventType')=='runner_placed' for e in play.get('playEvents',[]))
                if 'other_out' in kinds and ('error' in kinds or placement):
                    if (play.get('result',{}).get('eventType') in C.BATTED_RUNNER_RESULT_TYPES
                            and not old_contacts.get(str(play.get('atBatIndex')),{}).get('links')):
                        families.add('EG6-contact-completion')
        if eg4 and substituted:families.add('EG4-official-pa-credit')
        if eg5 and affected and any(r.get('details',{}).get('eventType') in SCORING.S.ERROR_EVENTS for r in play.get('runners',[])):
            families.add('EG5-secondary-error-attribution')
        # Retained targeted contexts also contain runner-only dependency
        # fragments. They are not complete PA witnesses for an EG2 selector.
        if eg2 and affected and play.get('atBatIndex') is not None:
            result=play.get('result',{}).get('eventType');pa=str(play['atBatIndex'])
            if result in C.BATTED_RUNNER_RESULT_TYPES and any(r.get('details',{}).get('eventType')=='other_out' for r in play.get('runners',[])):
                if any(e.get('isSubstitution') is True or e.get('reviewDetails') or e.get('details',{}).get('hasReview') for e in play.get('playEvents',[])) or play.get('reviewDetails'):
                    families.add('EG2a-contact-prefix')  # Execution reruns the full C1/Q4 selector on original bytes.
            if len(C.nonmovement_strikeout_records(play)) and len([r for r in play.get('runners',[]) if str(r.get('details',{}).get('runner',{}).get('id'))==batter])==3:
                families.add('EG2b-uncaught-continuation')
            if C.compound_double_play_parts(play) and play.get('reviewDetails'):families.add('EG2c-reviewed-compound')
            if result=='hit_by_pitch' and C.accounted_runner_count_reviews(play)['issues'] and not C.accounted_runner_history_reviews(play)['issues']:
                if C.runner_metric_evidence(play,pa,'2026',document=doc)['awardAdvances']:families.add('EG2d-reviewed-hbp')
            if any(e.get('details',{}).get('eventType')=='forced_balk' for e in play.get('playEvents',[])) and C.balk_runner_evidence(play,pa):
                families.add('EG2e-disengagement-balk')
        if d2:
            selected=C.defensive_indifference_evidence(play)
            if selected and (batter in ids or any(r['runnerId'] in ids for r in selected)):families.add('D2-defensive-indifference')
        if (w5 and batter in ids
                and play.get('result',{}).get('eventType') in {'walk','intent_walk'}
                and C.accounted_runner_count_reviews(play)['issues']):
            if C.accounted_runner_history_reviews(play)['issues']:continue
            if raw is not None:doc[C.CONTEXT_KEY]={'runnerHistoryReconciliation':C.personal_runner_histories(raw)}
            season=doc.get('gameData',{}).get('game',{}).get('season')
            if season is None:
                pointer=W.read(state/'serving/dashboard-current.json')
                with closing(sqlite3.connect(Path(pointer['databasePath']).as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
                    dimension=db.execute('SELECT season FROM game_dimension WHERE game_pk=?',(case['gamePk'],)).fetchone()
                if not dimension:continue
                season=dimension[0]  # Diagnostic only; execution rereads the original source season.
            if C.runner_metric_evidence(play,str(play['atBatIndex']),str(season),
                    document=doc)['awardAdvances']:families.add('W5-reviewed-walk')
    return sorted(families)


def selection_repair_retry(state,case,previous):
    return bool(selection_repair_families(state,case,previous))


def repair_plan(state,publication,version,excluded=None):
    """Discover all matching approved repairs once per published remainder.

    Group by shared selector, retain the exact EG1 authorization boundary,
    and never turn a successful receipt into proof of metric completion.
    This is an execution work list, not another semantic admission gate.
    """
    groups={};held=[];resolved=[];resolved_checkpoints={}
    inventory=W.read(INVENTORY)
    excluded=W.A.SCOPE.excluded_games(state) if excluded is None else excluded
    with closing(open_repair_evidence(publication)) as db:
        legacy,legacy_held=legacy_requests(state,publication,db,version,excluded)
        held.extend(legacy_held)
        if legacy:groups['Q4L-legacy-batter-identity']=legacy
        legacy_games={r['gamePk'] for r in legacy}
        for number,case in enumerate(inventory['games']):
            game_pk=case['gamePk']
            if game_pk in excluded or game_pk in legacy_games:continue
            path=state/'pipeline/control/mlb-game/empty-game-addition'/(game_pk+'.json')
            try:
                checkpoint=path.read_bytes() if path.is_file() else None
                previous=json.loads(checkpoint.decode('utf-8-sig')) if checkpoint is not None else {}
                players=outstanding(state,case,db)
                families=selection_repair_families(state,case,previous,players) if players else []
                current_case=dict(case,excludedPlayerGames=[p for p in case['excludedPlayerGames'] if p['player'] in (players or [])])
                if players and automatic_walk_retry(state,current_case,previous):families.append('W4-automatic-walk')
            except Exception as error:
                held.append(dict(gamePk=game_pk,reason='selection-error',error=str(error)));continue
            if players is None:
                held.append(dict(gamePk=game_pk,reason='waiting-for-reader'));continue
            if not players:
                resolved.append(game_pk)
                if checkpoint is not None:
                    resolved_checkpoints[game_pk]=hashlib.sha256(checkpoint).hexdigest()
                continue
            if previous.get('status') in SUCCESS and not families:
                held.append(dict(gamePk=game_pk,players=players,reason='no-unapplied-approved-selection'));continue
            if previous.get('implementationSha256')==version and previous.get('attempts',0)>=2:
                held.append(dict(gamePk=game_pk,players=players,reason='retry-exhausted'))
                if number==0 and not legacy:return dict(publicationId=publication['buildId'],implementationSha256=version,
                    families=[],held=held,resolvedGames=resolved,resolvedCheckpointSha256s=resolved_checkpoints,firstRouteFailed=True)
                continue
            family='+'.join(sorted(families)) if families else 'EG1-existing-runner-patterns'
            groups.setdefault(family,[]).append(dict(gamePk=game_pk,players=players,firstRoute=number==0))
    families=[dict(family=name,players=len({p for item in games for p in item['players']}),
                   playerGames=sum(len(item['players']) for item in games),games=games)
              for name,games in groups.items()]
    families.sort(key=lambda g:(not any(item['firstRoute'] for item in g['games']),-g['players'],-g['playerGames'],g['family']))
    return dict(publicationId=publication['buildId'],implementationSha256=version,
                families=families,held=held,resolvedGames=resolved,resolvedCheckpointSha256s=resolved_checkpoints)


def plan_is_current(plan,publication,version,scope_sha):
    return not plan.get('requiresRediscovery') and (
        plan.get('publicationId'),plan.get('implementationSha256'),plan.get('activeScopeSha256'),plan.get('preparedEvidenceSha256'))==(
        publication['buildId'],version,scope_sha,publication.get('preparedEvidenceSha256'))


def current_repair_plan(state):
    """Read the owner's current work list without discovering or scheduling work."""
    path=state/'pipeline/control/mlb-game/empty-game-repair-plan.json'
    if not path.is_file():return None
    publication=repair_evidence(state)
    if publication is None or publication['buildId']<=W.read(INVENTORY)['publicationId']:return None
    plan=W.read(path)
    scope_sha=hashlib.sha256(json.dumps(W.A.SCOPE.excluded_games(state),sort_keys=True).encode()).hexdigest()
    return plan if plan_is_current(plan,publication,fingerprint(),scope_sha) else None


def next_game(state,*,rediscovered=False):
    version=fingerprint()
    publication=repair_evidence(state)
    if publication is None:return None
    if publication['buildId']<=W.read(INVENTORY)['publicationId']:return None
    path=state/'pipeline/control/mlb-game/empty-game-repair-plan.json'
    plan=W.read(path) if path.is_file() else {}
    excluded=W.A.SCOPE.excluded_games(state)
    scope_sha=hashlib.sha256(json.dumps(excluded,sort_keys=True).encode()).hexdigest()
    if not plan_is_current(plan,publication,version,scope_sha):
        plan=repair_plan(state,publication,version,excluded)
        plan.update(activeScopeSha256=scope_sha,evidenceMode=publication.get('evidenceMode','published'),
            preparedEvidenceSha256=publication.get('preparedEvidenceSha256'))
        W.atomic(path,plan)
    for group in plan['families']:
        for item in group['games']:
            game_pk=item['gamePk']
            if game_pk in excluded:continue
            receipt=state/'pipeline/control/mlb-game/empty-game-addition'/(game_pk+'.json')
            previous=W.read(receipt) if receipt.is_file() else {}
            if item.get('requestSha256'):
                if not legacy_request_current(state,item):
                    invalidate_legacy_plan(state)
                    return None if rediscovered else next_game(state,rediscovered=True)
                if previous.get('requestSha256')==item['requestSha256'] and (previous.get('status') in SUCCESS or previous.get('attempts',0)>=2):continue
                return dict(gamePk=game_pk,family=group['family'],publicationId=plan['publicationId'])
            if previous.get('implementationSha256')==version:
                if previous.get('status') in SUCCESS:continue
                if previous.get('attempts',0)>=2:
                    if item['firstRoute']:return None
                    continue
            return dict(gamePk=game_pk,family=group['family'],publicationId=plan['publicationId'])
    return None


class StaleLegacyRequest(ValueError):
    pass


def invalidate_legacy_plan(state):
    path=state/'pipeline/control/mlb-game/empty-game-repair-plan.json'
    if path.is_file():
        plan=W.read(path);plan['requiresRediscovery']=True;W.atomic(path,plan)


def legacy_request_current(state,item):
    """Check only immutable input identities before skipping exhausted work."""
    try:
        path=Path(item['requestPath'])
        if not path.is_file() or W.sha(path)!=item['requestSha256']:return False
        request=W.read(path);promotion=request['promotion'];witness=request['sourceWitness']
        paths=list((state/'pipeline/evidence/nifi/game-promotion'/item['gamePk']).glob('*.json'))
        if not paths:return False
        latest=max(paths,key=lambda p:(W.read(p)['promotedAtUtc'],p.name))
        if str(latest)!=promotion['path'] or W.sha(latest)!=promotion['sha256']:return False
        return all(Path(p).is_file() and W.sha(Path(p))==sha for p,sha in (
            (witness['path'],witness['sha256']),(witness['provenance']['path'],witness['provenance']['sha256'])))
    except (ValueError,KeyError,OSError):return False


def legacy_tick(state,item,java,mapper,classpath):
    """Execute one immutable Q4L request through the existing additive owner."""
    game_pk=item['gamePk'];request_path=Path(item['requestPath']);request_sha=item['requestSha256']
    owner=(state/'pipeline/control/mlb-game/empty-game-addition'/game_pk/'requests').resolve()
    if not request_path.resolve().is_relative_to(owner) or not request_path.is_file() or W.sha(request_path)!=request_sha:
        invalidate_legacy_plan(state)
        raise ValueError('Q4L immutable request identity differs')
    request=W.read(request_path)
    receipt=state/'pipeline/control/mlb-game/empty-game-addition'/(game_pk+'.json')
    previous=W.read(receipt) if receipt.is_file() else {}
    if previous.get('requestSha256')==request_sha and (previous.get('status') in SUCCESS or previous.get('attempts',0)>=2):return previous
    result=dict(gamePk=game_pk,decision=LEGACY_DECISION,requestPath=str(request_path),requestSha256=request_sha,
        implementationSha256=request['implementationSha256'],sourceWitness=request['sourceWitness'],
        checkedAtUtc=W.TX.now(),attempts=previous.get('attempts',0)+1 if previous.get('requestSha256')==request_sha else 1)
    try:
        if W.read(ROOT/LEGACY_DECISION)['status']!='accepted':raise ValueError('Q4L is not accepted')
        if request['gamePk']!=game_pk or request['decision']!=LEGACY_DECISION:raise ValueError('Q4L request scope differs')
        if not W.A.SCOPE.active(state,game_pk):raise ValueError('Q4L game is outside active scope')
        if fingerprint()!=request['implementationSha256']:raise StaleLegacyRequest('Q4L implementation changed; rediscover request')
        promotion=legacy_promotion(state,game_pk)
        if promotion!=request['promotion']:raise StaleLegacyRequest('Q4L current promotion changed; rediscover request')
        retained=legacy_batting_admission(state,promotion,game_pk)
        if retained!=request.get('retainedBattingAdmission'):
            raise StaleLegacyRequest('Q4L independent B1 proof changed; rediscover request')
        witness=request['sourceWitness'];provenance=witness['provenance']
        if not Path(provenance['path']).is_file() or W.sha(Path(provenance['path']))!=provenance['sha256']:
            raise StaleLegacyRequest('Q4L retained source provenance changed; rediscover request')
        if not Path(witness['path']).is_file():raise StaleLegacyRequest('Q4L retained response is unavailable; rediscover request')
        raw=Path(witness['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=witness['sha256']:raise StaleLegacyRequest('Q4L retained response changed; rediscover request')
        selected=legacy_helper().select(raw,game_pk,Graph().parse(promotion['rdfPath']),indices=request['selected']['plateAppearances'])
        if selected!=request['selected']:raise ValueError('Q4L selected source or identity changed')
        selected.update(legacyBatterIdentityDecision=LEGACY_DECISION,sourceWitness=witness,
            retainedBattingAdmission=retained,
            identityRequest=dict(path=str(request_path),sha256=request_sha,promotion=promotion,sourceSha256=witness['sha256']))
        result.update(W.add_game(state,game_pk,witness,java,mapper,classpath,repair=dict(
            decisions=dict(decision=LEGACY_DECISION),select=lambda raw,pk:selected,
            retain_source_projection=True,
            execution_inputs=execution_inputs,revalidate=revalidate,
            validation_scope='q4l-selected-participation-count-award-credit-and-retained-admissions')))
        result['unresolved']=selected['unresolved']
    except StaleLegacyRequest as error:
        result.update(status='stale-request',error=str(error),
            attempts=previous.get('attempts',0) if previous.get('requestSha256')==request_sha else 0)
        invalidate_legacy_plan(state)
    except Exception as error:result.update(status='failed',error=str(error))
    W.atomic(receipt,result)
    return result


def tick(state,game_pk,java,mapper,classpath):
    plan_path=state/'pipeline/control/mlb-game/empty-game-repair-plan.json'
    if plan_path.is_file():
        plan=W.read(plan_path)
        item=next((r for family in plan.get('families',[]) for r in family['games']
            if r['gamePk']==game_pk and r.get('requestPath')),None)
        if item:return legacy_tick(state,item,java,mapper,classpath)
    case=approved_case(game_pk)
    if not W.A.SCOPE.active(state,game_pk):return dict(gamePk=game_pk,status='outside-active-scope')
    path=state/'pipeline/control/mlb-game/empty-game-addition'/(game_pk+'.json')
    previous=W.read(path) if path.is_file() else {};version=fingerprint()
    reopening=selection_repair_retry(state,case,previous)
    if ((previous.get('status') in SUCCESS and not (reopening or automatic_walk_retry(state,case,previous)))
            or (previous.get('implementationSha256')==version and previous.get('attempts',0)>=2)):return previous
    result=dict(gamePk=game_pk,implementationSha256=version,checkedAtUtc=W.TX.now(),
        automaticWalkDecision=WALK_DECISION,independentRunningDecision=INDEPENDENT_DECISION,
        reviewedWalkDecision=REVIEW_WALK_DECISION,emptySelectionDecision=SELECTION_DECISION,
        officialPACreditDecision=PA_CREDIT_DECISION,secondaryErrorDecision=ERROR_DECISION,finalEmptyGameDecision=FINAL_DECISION,
        attempts=previous.get('attempts',0)+1 if previous.get('implementationSha256')==version else 1)
    try:
        players=outstanding(state,case)
        if players is None:return dict(gamePk=game_pk,status='waiting-for-reader')
        if not players:result.update(status='resolved-by-reader')
        else:
            credit_turns=official_credit_turns(state,case)
            initial_credit=bool(credit_turns) and initial_credit_case(game_pk) is not None
            credit_only=bool(credit_turns) and (initial_credit or outstanding(state,case,include_credit=False)==[])
            witness=acquire(state,game_pk,reopen=reopening,initial_credit=initial_credit)
            selected=select(Path(witness['path']).read_bytes(),game_pk,players,
                credit_turns=credit_turns if credit_only else None)
            if selected is None or selected.get('noSupportedAddition'):
                result.update(status='no-supported-addition',selected=selected,sourceWitness=witness)
            else:
                selected['sourceWitness']=witness
                decisions=dict(decision=DECISION,balkDecision=BALK_DECISION,automaticWalkDecision=WALK_DECISION,
                    independentRunningDecision=INDEPENDENT_DECISION,reviewedWalkDecision=REVIEW_WALK_DECISION,emptySelectionDecision=SELECTION_DECISION,
                    officialPACreditDecision=PA_CREDIT_DECISION,secondaryErrorDecision=ERROR_DECISION,finalEmptyGameDecision=FINAL_DECISION)
                if selected.get('initialBatterCreditDecision'):
                    decisions['initialBatterCreditDecision']=selected['initialBatterCreditDecision']
                    result.update(initialBatterCreditDecision=selected['initialBatterCreditDecision'],
                        unresolvedDependencies=selected['unresolvedDependencies'])
                result.update(W.add_game(state,game_pk,witness,java,mapper,classpath,repair=dict(
                    decisions=decisions,select=lambda raw,pk:selected,
                    execution_inputs=execution_inputs,revalidate=revalidate,
                    validation_scope=('eg4-selected-official-pa-credit-and-retained-admissions' if credit_only
                        else 'eg1-selected-pa-runner-patterns-and-retained-admissions'))))
                result['unresolved']=selected['unresolved']
    except Exception as error:result.update(status='failed',error=str(error))
    W.atomic(path,result)
    if result.get('status') in R.SUCCESS:retire_input(state,result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-root',type=Path,required=True);parser.add_argument('--next',action='store_true')
    parser.add_argument('--game-pk')
    for name in ('java','mapper','jena-classpath'):parser.add_argument('--'+name,type=Path)
    args=parser.parse_args()
    if args.next:print(json.dumps(next_game(args.state_root)));raise SystemExit(0)
    if not all((args.game_pk,args.java,args.mapper,args.jena_classpath)):parser.error('Execution requires game, Java, mapper and Jena')
    result=tick(args.state_root,args.game_pk,args.java,args.mapper,args.jena_classpath)
    print(json.dumps(result));raise SystemExit(result['status']=='failed')
