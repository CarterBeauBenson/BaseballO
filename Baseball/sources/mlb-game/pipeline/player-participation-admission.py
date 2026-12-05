"""Independent roster and player checks over the existing B1 graph contract.

This is validation provenance, never an alternative source of metric values.
Original whole-game admissions remain unchanged. Each player must pass all
applicable B1 membership, result, assignment and count constraints.
"""
import copy
import importlib.util
import json
import re
from pathlib import Path
import tempfile
import urllib.request
from rdflib import Graph, Literal, URIRef, Namespace

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('individual_b1_contract',HERE/'batting-admission.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
PA=B.module(HERE/'pa-boundary-admission.py','individual_pa_boundary')
SHAPE=HERE.parent/'shacl/player-participation-admission.ttl'
SH=Namespace('http://www.w3.org/ns/shacl#')
ROSTER=URIRef('urn:baseballo:validation:player-participation:roster')
INVENTORY=URIRef('urn:baseballo:validation:player-participation:inventory')
# The prior version has identical roster/player checks, but no PA boundaries.
# Preserve those results during the incremental boundary-admission rollout.
PREVIOUS_IMPLEMENTATION='b0ac0af0b8cea1673fdb7bc4bfd1df624b387e7004b5aa495fcbebb81185b769'
PREVIOUS_RUN_SCOPE_IMPLEMENTATION='fe9cfe7f2defc663fc065fb567bee78c15d5e3a2be41e4e156b6107f8a6c2bc7'
PREVIOUS_ADMINISTRATIVE_IMPLEMENTATION='9503a9efedaae32a7234d9635d511af30c0f06824376029fe99a4f302d243bfa'
PREVIOUS_ELIGIBILITY_IMPLEMENTATION='8cb765a70f37e8dc2570cafd8ccd86a5b5cd0ab14761593d29469d7301fafe6c'
PREVIOUS_TRIPLE_PLAY_IMPLEMENTATION='9f58d035a0d434e5bfe76349175ab08d3a7fb0ecf6d0ac637303f509aee07fb3'
RUN_TOTAL_ISSUES={'INNING_RUN_TOTAL_MISMATCH','TEAM_RUN_TOTAL_MISMATCH'}
ROSTER_ISSUES={'ROSTER_IDENTITY_MISMATCH','AMBIGUOUS_PLAYER_TEAM','MISSING_TEAM_ROSTER','AMBIGUOUS_GAME_ROSTER'}
ADMINISTRATIVE_DECISION='archive/design-records/mlb-game-edge-case-recovery/review.json'
SOURCE_RETRY_EVENTS={'other_out','wild_pitch','stolen_base_2b','stolen_base_3b','sac_fly_double_play'}


def fingerprint():
    return B.sha(Path(__file__).read_bytes()+SHAPE.read_bytes()+B.fingerprint().encode()
        +(HERE/'existing-graph-admissions.py').read_bytes()+PA.fingerprint().encode())


def node(name,target,queries):
    constraints=['sh:sparql [ sh:message '+Literal(message).n3()+' ; sh:select '+
                 Literal(B.PREFIXES+query).n3()+' ]' for message,query in queries]
    return B.iri(name)+' a sh:NodeShape ; sh:targetNode '+B.iri(target)+' ; '+ ' ;\n'.join(constraints)+' .'


def members(values):
    return ', '.join(B.iri(v) for v in sorted(set(values))) or '<urn:baseballo:no-members>'


def roster_shape_text(source):
    """The existing independent roster constraint, without batting targets."""
    roster=source['roster']
    if not roster or len({r['player'] for r in roster})!=len(roster):
        raise ValueError('A complete unambiguous roster is required')
    missing=[];expected=[]
    for row in roster:
        player,team=row['player'],row['team'];role=player+'/team/'+team.rsplit('/',1)[-1]+'/role/player'
        expected.append('|'.join((role,player,team)))
        missing.append('''{ FILTER NOT EXISTS {
$this obo:BFO_0000055 %s . %s a base:PlayerRole ; obo:BFO_0000197 %s ; cco:ont00001992 %s .
?teamRole a base:%sTeamRole ; obo:BFO_0000197 %s ; obo:BFO_0000054 $this . } }''' %
            (B.iri(role),B.iri(role),B.iri(player),B.iri(team),row['side'].title(),B.iri(team)))
    roster_query='''SELECT $this WHERE { { %s } UNION {
$this obo:BFO_0000055 ?role . ?role a base:PlayerRole .
OPTIONAL { ?role obo:BFO_0000197 ?player } OPTIONAL { ?role cco:ont00001992 ?team }
FILTER(!BOUND(?player) || !BOUND(?team) ||
  CONCAT(STR(?role),"|",STR(?player),"|",STR(?team)) NOT IN (%s)) } }''' % (' UNION '.join(missing),B.terms(expected))
    return node(str(ROSTER),source['game'],[('B1/E1 game roster differs',roster_query)])


def shape_text(source):
    game=B.iri(source['game']);roster=source['roster'];turns=source['members']
    scope='obo:BFO_0000132/obo:BFO_0000132/obo:BFO_0000132 '+game
    missing_turns=['{ FILTER NOT EXISTS { '+B.iri(r['pa'])+' a base:PlateAppearance ; '+scope+' . } }' for r in turns]
    inventory_query='''SELECT $this WHERE { { %s } UNION {
?pa a base:PlateAppearance ; %s . FILTER(?pa NOT IN (%s)) } }''' % (
        ' UNION '.join(missing_turns) or 'FILTER(1 = 0)',scope,members(r['pa'] for r in turns))
    kinds=members(B.BASE+t for t in B.RESULTS.values());shapes=[]
    for person in roster:
        player=person['player'];own=[r for r in turns if r['player']==player
            or any(B.BASE+'data/player/'+b['playerId']==player for b in r.get('actualBatters',[]))]
        absent=[];batters=[];results=[];eligible=[]
        for row in own:
            pa=row['pa'];act=pa+'/batter-act';role=player+'/role/batter'
            participation,expected=B.participation_pattern(row)
            pattern=f'''{B.iri(pa)} a base:PlateAppearance ; {scope} .'''+participation
            batters.extend(expected)
            if row['resultType']:
                result,judgment,decision,record=(pa+s for s in ('/result','/judgment/result','/decision/result','/event-record/result'))
                pattern+=f'''
{B.iri(result)} a base:BaseballInstitutionalProcess, {B.iri(row['resultType'])} ; obo:BFO_0000132 {B.iri(pa)} .
{B.iri(judgment)} a base:BaseballAdjudicationAct ; obo:BFO_0000132 {B.iri(result)} ; cco:ont00001986 {B.iri(decision)} .
{B.iri(decision)} a base:BaseballDecisionICE ; cco:ont00001808 {B.iri(result)} .
{B.iri(record)} a base:BaseballEventRecord ; cco:ont00001808 {B.iri(result)}, {B.iri(judgment)}, {B.iri(decision)} .'''
                results.append('|'.join((pa,result,row['resultType'])))
                if row.get('compoundResultType'):
                    pattern+=f"\n{B.iri(result)} a {B.iri(row['compoundResultType'])} ."
                    results.append('|'.join((pa,result,row['compoundResultType'])))
                # Empty Games needs at least one official PA, not an exact
                # full-game PA total. Reuse the complete ordinary-turn B1
                # pattern, with one actual batter, as a positive witness.
                ordinary_unique=f'''
FILTER NOT EXISTS {{ ?otherAct a base:BatterAct ; obo:BFO_0000132 {B.iri(pa)} .
  FILTER(?otherAct != {B.iri(act)}) }}
FILTER NOT EXISTS {{ {B.iri(act)} obo:BFO_0000055 ?otherRole .
  ?otherRole a base:BatterRole ; obo:BFO_0000197 ?otherPlayer . FILTER(?otherPlayer != $this) }}
'''
                if row['player']==player:
                    eligible.append('{ '+pattern+('' if row.get('officialCredit') else ordinary_unique)+' }')
            absent.append('{ FILTER NOT EXISTS { '+pattern+' } }')
        membership='''SELECT $this WHERE {
{ %s } UNION {
?pa a base:PlateAppearance ; %s .
?act a base:BatterAct ; obo:BFO_0000132 ?pa ; obo:BFO_0000055 ?role .
?role a base:BatterRole ; obo:BFO_0000197 ?player .
FILTER(?player=$this || ?pa IN (%s))
FILTER(CONCAT(STR(?pa),"|",STR(?act),"|",STR(?role),"|",STR(?player)) NOT IN (%s))
} UNION {
?pa a base:PlateAppearance ; %s . FILTER(?pa IN (%s))
?result a base:BaseballInstitutionalProcess, ?type ; obo:BFO_0000132 ?pa .
FILTER(?type IN (%s))
FILTER(CONCAT(STR(?pa),"|",STR(?result),"|",STR(?type)) NOT IN (%s)) } }''' % (
            ' UNION '.join(absent) or 'FILTER(1 = 0)',scope,members(r['pa'] for r in own),B.terms(batters),
            scope,members(r['pa'] for r in own),kinds,B.terms(results))
        # Unknown source counts stay withheld; they are not filled with zero.
        count=person.get('officialPA')
        count_query='SELECT $this WHERE { FILTER(true) }' if not B.integer(count) else '''SELECT $this WHERE {
{ SELECT $this (COUNT(DISTINCT ?pa) AS ?actual) WHERE {
%s obo:BFO_0000055 ?rosterRole .
?rosterRole a base:PlayerRole ; obo:BFO_0000197 $this .
OPTIONAL {
?pa a base:PlateAppearance ; %s .
{ %s }
?result a base:BaseballInstitutionalProcess, ?type ; obo:BFO_0000132 ?pa . FILTER(?type IN (%s))
?judgment a base:BaseballAdjudicationAct ; obo:BFO_0000132 ?result ; cco:ont00001986 ?decision .
?decision a base:BaseballDecisionICE ; cco:ont00001808 ?result .
?record a base:BaseballEventRecord ; cco:ont00001808 ?result, ?judgment, ?decision .
} } GROUP BY $this } FILTER(?actual != %d) }''' % (game,scope,B.counted_player_pattern('?pa','$this'),kinds,count)
        shapes.append(node('urn:baseballo:validation:player-participation:'+player.rsplit('/',1)[-1],player,
            [('B1 player PA/result/batter membership differs',membership),('B1 official player PA count differs',count_query)]))
        if B.integer(count) and count>0 and eligible:
            query='SELECT $this WHERE { FILTER NOT EXISTS { '+' UNION '.join(eligible)+' } }'
            shapes.append(node('urn:baseballo:validation:player-eligibility:'+player.rsplit('/',1)[-1],player,
                [('B1 no independently supported eligible PA',query)]))
    text=SHAPE.read_text(encoding='utf-8').replace('# __ROSTER_SHAPE__',roster_shape_text(source))
    text=text.replace('# __INVENTORY_SHAPE__',node(str(INVENTORY),source['game'],[('B1 complete PA inventory differs',inventory_query)]))
    text=text.replace('# __PLAYER_SHAPES__','\n'.join(shapes))
    Graph().parse(data=text,format='turtle')
    return text


def outcome(source,report):
    """Read SHACL results; source reconciliation issues keep their scope."""
    failures={str(n) for n in report.objects(None,SH.sourceShape)}
    roster=source['roster'];people={r['player'] for r in roster}
    by_index={r['atBatIndex']:r['player'] for r in source['members'] if 'atBatIndex' in r}
    blocked={p:[] for p in people};roster_issues=[];independent=[]
    for issue in source.get('issues',[]):
        if (issue.get('code')=='SOURCE_RECONCILIATION'
                and issue.get('detail',{}).get('code') in RUN_TOTAL_ISSUES):
            # Run totals belong to E1. B1 independently checks every PA,
            # player assignment and official PA total against the graph.
            # Preserve the source discrepancy; it still blocks its own family.
            independent.append(issue)
            continue
        player=issue.get('player')
        if player and not player.startswith(B.BASE):player=B.BASE+'data/player/'+player
        if player not in people:player=by_index.get(issue.get('atBatIndex'))
        affected={player} if player else people
        for p in affected:blocked[p].append(issue)
        if issue.get('code') in ROSTER_ISSUES:
            roster_issues.append(issue)
    roster_ok=str(ROSTER) not in failures and not roster_issues
    inventory_ok=str(INVENTORY) not in failures
    players=[];eligible=[]
    for row in roster:
        player=row['player'];issues=list(blocked[player])
        if not roster_ok:issues.append(dict(code='COMPLETE_GAME_ROSTER'))
        if not inventory_ok:issues.append(dict(code='COMPLETE_PA_INVENTORY'))
        if 'urn:baseballo:validation:player-participation:'+player.rsplit('/',1)[-1] in failures:
            issues.append(dict(code='PLAYER_GRAPH_CONFORMANCE'))
        players.append(dict(player=player,status='withheld' if issues else 'admitted',issues=issues))
        if (roster_ok and B.integer(row.get('officialPA')) and row['officialPA']>0
                and any(r['player']==player and r.get('resultType') for r in source['members'])
                and 'urn:baseballo:validation:player-eligibility:'+player.rsplit('/',1)[-1] not in failures):
            eligible.append(player)
    return dict(rosterComplete=roster_ok,plateAppearanceInventoryComplete=inventory_ok,players=players,
                eligiblePlayers=eligible,independentSourceIssues=independent)


def proof_path(evidence,state,promotion):
    # Keep receipts below Windows MAX_PATH under the two full hash keys.
    return evidence.refresh_path(state,promotion,'players',fingerprint())


def compound_expectations(source):
    """Align retained compound codes with their existing mapped result types.

    The original roster, PA identities and totals are not replaced by another
    response. This derives a validation expectation, never a domain triple or
    a claim that the original census was produced by the current code.
    """
    selected=[r for r in source.get('members',[]) if r.get('eventType')=='strikeout_double_play'
              and r.get('resultType')!=B.BASE+'DoublePlayProcess']
    triples=[r for r in source.get('members',[]) if r.get('eventType')=='triple_play'
             and r.get('resultType') is None]
    if not selected and not triples:return source
    decision='archive/design-records/mlb-game-strikeout-double-play/review.json'
    if selected and json.loads((ROOT/decision).read_text(encoding='utf-8'))['status']!='accepted':
        raise ValueError('Compound expectation requires accepted K1')
    if any(r.get('resultType')!=B.BASE+'StrikeoutProcess' for r in selected):
        raise ValueError('Unexpected retained compound result type')
    projected=copy.deepcopy(source)
    if selected:
        projected['expectationProjection']=dict(decision=decision,kind='accepted-compound-result-classification',
            plateAppearances=[r['pa'] for r in selected],originalProducerSha256=source.get('implementationSha256'))
    for row in projected['members']:
        if row.get('eventType')=='strikeout_double_play':row['resultType']=B.BASE+'DoublePlayProcess'
        elif row.get('eventType')=='triple_play' and row.get('resultType') is None:
            row['resultType']=B.BASE+'BattedBallOutProcess'
    if triples:
        # RML already maps triple_play to BattedBallOutProcess. Complete the
        # retained expectation only; unchanged SHACL must find that precise
        # result, its adjudication, the batter and the official full PA count.
        indices={r['atBatIndex'] for r in triples};players={r['player'] for r in triples}
        def obsolete(issue):
            return ((issue.get('code')=='UNRESOLVED_COMPLETED_RESULT'
                     and issue.get('eventType')=='triple_play' and issue.get('atBatIndex') in indices)
                    or (issue.get('code')=='PLAYER_PA_MISMATCH' and issue.get('player') in players))
        projected['issues']=[i for i in source.get('issues',[]) if not obsolete(i)]
        for person in projected['roster']:
            if person['player'] not in players:continue
            observed=sum(r['player']==person['player'] and bool(r.get('resultType'))
                         for r in projected['members'])
            if person.get('officialPA')!=observed:
                projected['issues'].append(dict(code='PLAYER_PA_MISMATCH',player=person['player'],
                    reported=person.get('officialPA'),observed=observed))
        projected['status']='withheld' if projected['issues'] else 'reconciled'
        projected['retainedResultProjection']=dict(kind='existing-mapped-result-classification',
            mappingPath='sources/mlb-game/mapping/mlb-game.rml.ttl',
            plateAppearances=[r['pa'] for r in triples],
            originalProducerSha256=source.get('implementationSha256'),
            priorIssues=[i for i in source.get('issues',[]) if obsolete(i)])
    return projected


def needs_compound_refresh(proof, *, implementation=None):
    # Older independent-response checks can reject the original graph's roster.
    # Retry that route and unrelated run-total refusals; retain successful checks.
    if not proof or (proof.get('participationReuse',{}).get('implementationSha256')
            or proof.get('implementationSha256'))==(implementation or fingerprint()):return False
    return (('eligiblePlayers' not in proof and any(p.get('status')=='withheld' for p in proof.get('players',[])))
        or (proof.get('rosterComplete') is False
        and proof.get('retainedSourceEvidence',{}).get('kind')=='retained-source-response')
        or any((i.get('code')=='SOURCE_RECONCILIATION' and i.get('detail',{}).get('code') in RUN_TOTAL_ISSUES)
               or i.get('code')=='OFFENSIVE_REPLACEMENT_WITHIN_TURN'
               or (i.get('code')=='UNRESOLVED_COMPLETED_RESULT'
                   and i.get('eventType') in SOURCE_RETRY_EVENTS|{'game_advisory','triple_play'})
               for p in proof.get('players',[]) for i in p.get('issues',[])))


def administrative_expectations(source,manifest):
    """Reuse RML's accepted non-PA selection, then let unchanged B1 SHACL check.

    A game_advisory can contain actual batting. Only the original mapping's
    complete participation inventory can distinguish the pure advisory here;
    the provider label, a missing result, or matching totals alone cannot.
    """
    if (manifest.get('inputSha256')!=source['sourceSha256']
            or manifest.get('metricMappingMembershipVerified') is not True):return source
    acts=manifest.get('batterParticipationEvidence',[])
    actual={(str(r['atBatIndex']),B.BASE+'data/player/'+r['playerId'],r['actIri']) for r in acts}
    indices={r[0] for r in actual}
    removed=[r for r in source['members'] if r.get('eventType')=='game_advisory'
             and r.get('resultType') is None and str(r['atBatIndex']) not in indices]
    if not removed:return source
    dropped={r['pa'] for r in removed};remaining=[r for r in source['members'] if r['pa'] not in dropped]
    expected={(str(r['atBatIndex']),r['player'],r['pa']+'/batter-act') for r in remaining}
    counts=manifest.get('sourceCounts',{})
    if (len(actual)!=len(acts) or actual!=expected or len(expected)!=len(remaining)
            or counts.get('plateAppearances')!=len(remaining) or counts.get('batterActs')!=len(acts)):
        return source
    dropped_indices={r['atBatIndex'] for r in removed}
    paths={'/liveData/plays/allPlays/'+str(i)+'/about/isComplete' for i in dropped_indices}
    def obsolete(issue):
        return ((issue.get('code')=='UNRESOLVED_COMPLETED_RESULT' and issue.get('eventType')=='game_advisory'
                 and issue.get('atBatIndex') in dropped_indices)
                or (issue.get('code')=='SOURCE_RECONCILIATION'
                    and issue.get('detail',{}).get('code')=='INCOMPLETE_SOURCE_PLAY'
                    and issue['detail'].get('path') in paths))
    projected=copy.deepcopy(source)
    projected.update(members=remaining,issues=[i for i in source.get('issues',[]) if not obsolete(i)],
        administrativeRecords=removed,administrativeDecision=ADMINISTRATIVE_DECISION,
        resolvedAdministrativeIssues=[i for i in source.get('issues',[]) if obsolete(i)])
    return projected


def retained_source(evidence,state,promotion):
    """Use a retained census, or a retained failed input as a separate witness.

    A later source response is not relabeled as the promotion's original bytes.
    It must independently match the existing graph through these B1 constraints.
    No source data is acquired and no RML or context builder runs here.
    """
    marker=evidence.checked_marker(promotion)
    original=Path(marker.get('battingAdmission',''))
    owner=(Path(state)/'pipeline/evidence/mlb-game'/promotion['gamePk']).resolve()
    if original.is_file():
        if not original.resolve().is_relative_to(owner) or evidence.sha(original)!=marker.get('battingAdmissionSha256'):
            raise ValueError('Retained participation source proof changed')
        proof=evidence.read(original);source_path=original.with_suffix('.source.json')
        binding=proof.get('sourceRevalidation',{})
        projection=proof.get('targetedSourceProjection',{})
        independent=(binding.get('decision')=='archive/design-records/mlb-game-legacy-batter-act-identity-reuse/review.json'
            and binding.get('mode')=='current-batting-source-census'
            and binding.get('promotionSourceSha256')==promotion['rawSha256']
            and binding.get('sourceSha256')==proof.get('sourceSha256')
            and binding.get('sourceProducerSha256')==proof.get('sourceProducerSha256')
            and all(binding.get(k) for k in ('sourceProducerSha256','originalProofSha256',
                'originalProofPath','originalReceiptSha256'))
            and projection.get('decision')==binding['decision'])
        if ((proof.get('sourceSha256')==promotion['rawSha256'] or independent)
                and proof.get('authoritativeRdfSha256')==promotion['authoritativeRdfSha256']
                and proof.get('gamePk')==promotion['gamePk'] and source_path.is_file()):
            if evidence.sha(source_path)!=proof.get('sourceCensusSha256'):
                raise ValueError('Retained participation census changed')
            version=proof.get('sourceProducerSha256') if independent else proof.get('implementationSha256')
            if version==B.fingerprint() or evidence.code_equivalence('batting',version,B.fingerprint()) is not None:
                source=evidence.read(source_path)
                if independent and (source.get('sourceSha256')!=proof.get('sourceSha256')
                        or source.get('gamePk')!=promotion['gamePk']
                        or source.get('implementationSha256')!=version
                        or source.get('targetedSourceProjection')!=projection):
                    raise ValueError('Q4L retained participation source binding changed')
                projected=compound_expectations(source)
                witness=dict(kind='retained-b1-census',path=str(source_path),sha256=evidence.sha(source_path))
                if independent:witness['sourceRevalidation']=dict(binding)
                if any(r.get('eventType')=='game_advisory' for r in projected['members']):
                    manifest_path=evidence.retained_manifest(state,marker,promotion['gamePk'])
                    if manifest_path.is_file() and evidence.sha(manifest_path)==marker['rmlManifestSha256']:
                        manifest=evidence.read(manifest_path)
                        if manifest.get('outputSha256')==promotion['authoritativeRdfSha256']:
                            projected=administrative_expectations(projected,manifest)
                            if projected.get('administrativeRecords'):
                                witness.update(rmlManifestSha256=marker['rmlManifestSha256'],
                                    administrativeDecision=ADMINISTRATIVE_DECISION)
                # Counts/runner membership are absent from old B1 censuses.
                # Reuse a full retained witness, including checked-in samples,
                # through B1 itself. Project only its exact supported rows;
                # preserve the original roster and every unrelated obligation.
                indices={i['atBatIndex'] for i in projected.get('issues',[])
                    if i.get('code')=='OFFENSIVE_REPLACEMENT_WITHIN_TURN'
                    or (i.get('code')=='UNRESOLVED_COMPLETED_RESULT' and i.get('eventType') in SOURCE_RETRY_EVENTS)}
                if not indices:return projected,witness
                retained=evidence.retained_raw_witness(state,promotion)
                if retained is None:return projected,witness
                raw=Path(retained['path']).read_bytes()
                if B.sha(raw)!=retained['sha256']:raise ValueError('Retained participation response changed')
                current=B.census(raw,promotion['gamePk'])
                unresolved={i['atBatIndex'] for i in current.get('issues',[]) if 'atBatIndex' in i}
                selected={r['atBatIndex'] for r in current['members'] if r['atBatIndex'] in indices
                    and r['atBatIndex'] not in unresolved
                    and (r.get('resultType') or r['pa'] in current.get('interrupted',[]))}
                if not selected:return projected,witness
                projected=B.project_census(projected,current,selected)
                witness['additionalSourceEvidence']=retained
                return projected,witness
    retained=evidence.retained_raw_witness(state,promotion)
    if retained is None:return None
    raw=Path(retained['path']).read_bytes()
    if B.sha(raw)!=retained['sha256']:raise ValueError('Retained participation response changed')
    source=B.census(raw,promotion['gamePk'])
    return compound_expectations(source),retained


def load_version(evidence,state,promotion,version,*,verify_boundary=True):
    path=evidence.refresh_path(state,promotion,'players',version)
    receipt=path.with_suffix('.receipt.json')
    if not receipt.is_file():return None
    record=evidence.read(receipt)
    if record.get('promotionManifestSha256')!=promotion['promotionManifestSha256'] or record.get('proofSha256')!=evidence.sha(path):
        raise ValueError('Player participation receipt changed')
    proof=evidence.read(path)
    expected=dict(artifactType='baseballo-player-participation-admission',contractVersion=1,
        gamePk=promotion['gamePk'],graph=promotion['authoritativeGraph'],
        authoritativeRdfSha256=promotion['authoritativeRdfSha256'],implementationSha256=version)
    if any(proof.get(k)!=v for k,v in expected.items()):raise ValueError('Player participation belongs to another graph')
    for suffix,key in (('.source.json','sourceCensusSha256'),('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
        if evidence.sha(path.with_suffix(suffix))!=proof.get(key):raise ValueError('Player participation artifact changed')
    if verify_boundary:PA.verify(evidence,state,promotion,proof.get('paBoundaries'))
    evidence.checked_marker(promotion)
    return dict(proof,proofSha256=record['proofSha256'])


def load_roster(evidence,state,promotion):
    """Reuse only the unchanged roster target in an exact retained report.

    Batting constraints and PA children can change independently. This view
    supplies no PA count, eligibility, player admission or boundary assertion.
    Original evidence and producer identities are retained, never rewritten.
    """
    from rdflib import BNode
    from rdflib.compare import isomorphic
    def fragment(shapes):
        result=Graph();pending=[ROSTER];seen=set()
        while pending:
            subject=pending.pop()
            if subject in seen:continue
            seen.add(subject)
            for triple in shapes.triples((subject,None,None)):
                result.add(triple)
                if isinstance(triple[2],BNode):pending.append(triple[2])
        return result
    owner=evidence.refresh_path(state,promotion,'players',fingerprint()).parent.parent.resolve()
    for receipt in sorted(owner.glob(promotion['promotionManifestSha256']+'-*/players.receipt.json')):
        if receipt.parent.resolve().parent!=owner:raise ValueError('Roster receipt escaped its game')
        version=receipt.parent.name.removeprefix(promotion['promotionManifestSha256']+'-')
        if not re.fullmatch('[0-9a-f]{64}',version):continue
        proof=load_version(evidence,state,promotion,version,verify_boundary=False)
        if (not proof or proof.get('engine')!='jena' or proof.get('rosterComplete') is not True
                or proof.get('promotionSourceSha256')!=promotion['rawSha256']):continue
        path=receipt.with_name('players.json');source=evidence.read(path.with_suffix('.source.json'))
        if (source.get('gamePk')!=promotion['gamePk'] or source.get('game')!=B.BASE+'data/game/'+promotion['gamePk']
                or source.get('sourceSha256')!=proof.get('validationSourceSha256')):continue
        current_text=SHAPE.read_text(encoding='utf-8').replace('# __ROSTER_SHAPE__',roster_shape_text(source))
        current_text=current_text.replace('# __INVENTORY_SHAPE__','').replace('# __PLAYER_SHAPES__','')
        current=Graph().parse(data=current_text,format='turtle')
        original=Graph().parse(path.with_suffix('.shapes.ttl'),format='turtle')
        if not isomorphic(fragment(current),fragment(original)):continue
        report=Graph().parse(path.with_suffix('.report.ttl'),format='turtle')
        if (ROSTER in report.objects(None,SH.sourceShape)
                or any(i.get('code') in ROSTER_ISSUES for i in source.get('issues',[]))):continue
        return dict(rosterComplete=True,rosterEvidence=dict(
            originalProofPath=str(path),originalProofSha256=proof['proofSha256'],
            originalImplementationSha256=proof['implementationSha256'],
            promotionManifestSha256=promotion['promotionManifestSha256'],
            graph=proof['graph'],authoritativeRdfSha256=proof['authoritativeRdfSha256'],
            promotionSourceSha256=proof['promotionSourceSha256'],validationSourceSha256=proof['validationSourceSha256'],
            sourceCensusSha256=proof['sourceCensusSha256'],shapeSha256=proof['shapeSha256'],
            reportSha256=proof['reportSha256'],engine=proof['engine']))
    return None


def reuse_participation(evidence,state,promotion):
    """Reuse the same checked SHACL report independently of its PA child."""
    owner=evidence.refresh_path(state,promotion,'players',fingerprint()).parent.parent.resolve()
    candidates=sorted(owner.glob(promotion['promotionManifestSha256']+'-*/players.receipt.json'))
    if not candidates:return None
    retained=retained_source(evidence,state,promotion)
    if retained is None:return None
    source,witness=retained;shapes=shape_text(source).encode('utf-8')
    for receipt in candidates:
        if receipt.parent.resolve().parent!=owner:raise ValueError('Participation receipt escaped its game')
        version=receipt.parent.name.removeprefix(promotion['promotionManifestSha256']+'-')
        if not re.fullmatch('[0-9a-f]{64}',version):continue
        proof=load_version(evidence,state,promotion,version,verify_boundary=False)
        if proof is None:continue
        path=receipt.with_name('players.json');original=evidence.read(path.with_suffix('.source.json'))
        if (proof.get('engine')!='jena' or proof.get('promotionSourceSha256')!=promotion['rawSha256']
                or proof.get('validationSourceSha256')!=source.get('sourceSha256')
                or original.get('sourceSha256')!=source.get('sourceSha256')
                or original.get('gamePk')!=promotion['gamePk'] or source.get('gamePk')!=promotion['gamePk']
                or path.with_suffix('.shapes.ttl').read_bytes()!=shapes):continue
        result=outcome(source,Graph().parse(path.with_suffix('.report.ttl'),format='turtle'))
        reused=dict(proof,**result,participationReuse=dict(implementationSha256=fingerprint(),
            originalProofPath=str(path),originalProofSha256=proof['proofSha256'],
            retainedSourceEvidence=witness,shapeSha256=proof['shapeSha256']))
        if not proof.get('paBoundaries'):reused['paBoundaryRefreshPending']=True
        try:PA.verify(evidence,state,promotion,proof.get('paBoundaries'))
        except ValueError as error:
            if not isinstance(error,PA.LinkedProofChanged) and str(error)!='PA boundary producer is not compatible':raise
            reused.pop('paBoundaries',None);reused['paBoundaryRefreshPending']=True
        return reused
    return None


def unused_roster_omission(original,later):
    """The same participation and counts, with an unused zero omitted later."""
    if any(original.get(k)!=later.get(k) for k in ('gamePk','game','members','teamTotals')):
        return False
    old={r['player']:r for r in original['roster']};new={r['player']:r for r in later['roster']}
    if (len(old)!=len(original['roster']) or len(new)!=len(later['roster'])
            or not new.keys()<old.keys() or any(old[p]!=r for p,r in new.items())):
        return False
    participants={r['player'] for r in original['members']}
    participants.update(B.BASE+'data/player/'+a['playerId']
        for r in original['members'] for a in r.get('actualBatters',[]))
    return all(old[p].get('officialPA')==0 and p not in participants for p in old.keys()-new.keys())


def load(evidence,state,promotion):
    current=fingerprint();fallback=None;fallback_source=None
    for version in dict.fromkeys([current,*evidence.prior_versions('players',current),PREVIOUS_IMPLEMENTATION]):
        try:proof=load_version(evidence,state,promotion,version)
        except ValueError as error:
            # A bad or unsupported child is never accepted. Another independently
            # verified compatible proof can still serve this exact promotion.
            if isinstance(error,PA.LinkedProofChanged) or str(error)=='PA boundary producer is not compatible':continue
            raise
        if proof is None:continue
        path=evidence.refresh_path(state,promotion,'players',version).with_suffix('.source.json')
        if fallback is None:
            if proof.get('rosterComplete') is not False:return proof
            fallback=proof;fallback_source=evidence.read(path)
        elif (proof.get('rosterComplete') is True
                and fallback.get('retainedSourceEvidence',{}).get('kind')=='retained-source-response'
                and fallback.get('validationSourceSha256')!=promotion.get('rawSha256')
                and proof.get('validationSourceSha256')==promotion.get('rawSha256')):
            original=evidence.read(path)
            if (original.get('sourceSha256')==promotion.get('rawSha256')
                    and unused_roster_omission(original,fallback_source)):
                return proof
    return fallback if fallback is not None else reuse_participation(evidence,state,promotion)


def prove(evidence,state,promotion,retained,java,classpath,endpoint):
    source,witness=retained;implementation=fingerprint()
    if source.get('gamePk')!=promotion['gamePk'] or source.get('game')!=B.BASE+'data/game/'+promotion['gamePk']:
        raise ValueError('Participation source belongs to another game')
    inventory=B.module(ROOT/'scripts/pipeline/game_promotion_inventory.py','participation_inventory')
    marker=Path(promotion['promotionManifest'])
    def current():
        latest=max(marker.parent.glob('*.json'),key=lambda p:(evidence.read(p).get('promotedAtUtc',''),p.name))
        if latest!=marker or evidence.sha(latest)!=promotion['promotionManifestSha256']:
            raise ValueError('Promotion changed during participation validation')
        record=inventory.validated_promotion_record(Path(state),latest,promotion['gamePk'],inventory.query_index_contract_admission())
        if record['authoritativeRdfSha256']!=promotion['authoritativeRdfSha256']:
            raise ValueError('Participation graph identity changed')
        return record
    record=current();output=proof_path(evidence,state,promotion);output.parent.mkdir(parents=True,exist_ok=True)
    shapes=output.with_suffix('.shapes.ttl');shapes.write_text(shape_text(source),encoding='utf-8',newline='\n')
    query='CONSTRUCT { ?s ?p ?o } WHERE { GRAPH <'+record['authoritativeGraph']+'> { ?s ?p ?o } }'
    request=urllib.request.Request(endpoint,data=query.encode(),headers={'Content-Type':'application/sparql-query','Accept':'text/turtle'})
    session_module=B.module(ROOT/'scripts/pipeline/jena_session.py','participation_jena')
    with tempfile.TemporaryDirectory(prefix='player-existing-graph-') as temporary:
        rdf=Path(temporary)/'graph.ttl'
        with urllib.request.urlopen(request,timeout=120) as response,rdf.open('wb') as stream:
            size=0
            while chunk:=response.read(1024*1024):
                size+=len(chunk)
                if size>128*1024*1024:raise ValueError('Participation graph exceeds single-game read bound')
                stream.write(chunk)
        with session_module.Session(rdf,java,classpath) as session:
            if session.data_count!=record['authoritativeTripleCount']:raise ValueError('Participation graph count changed')
            _,report,_=session.validate_with_jena(data_path=rdf,shape_path=shapes,java=java,classpath=classpath,max_heap='384m')
            boundaries=PA.prove(evidence,state,promotion,rdf,session,java,classpath,
                raw_witness=witness if witness['kind']=='retained-source-response' else None)
            other=(evidence.EXISTING_GRAPH.validate(evidence,state,promotion,witness,rdf,session,java,classpath)
                if witness['kind']=='retained-source-response' else [])
        export_sha=evidence.sha(rdf)
    current()
    if fingerprint()!=implementation or evidence.sha(Path(witness['path']))!=witness['sha256']:
        raise ValueError('Participation inputs changed during validation')
    evidence.EXISTING_GRAPH.commit(evidence,promotion,other)
    evidence.atomic(output.with_suffix('.source.json'),source)
    report_path=output.with_suffix('.report.ttl');report.serialize(destination=report_path,format='turtle')
    result=outcome(source,report)
    proof=dict(artifactType='baseballo-player-participation-admission',contractVersion=1,
        gamePk=promotion['gamePk'],graph=promotion['authoritativeGraph'],
        authoritativeRdfSha256=promotion['authoritativeRdfSha256'],promotionSourceSha256=promotion['rawSha256'],
        validationSourceSha256=source['sourceSha256'],validationExportSha256=export_sha,
        implementationSha256=implementation,engine='jena',retainedSourceEvidence=witness,
        sourceCensusSha256=evidence.sha(output.with_suffix('.source.json')),
        shapeSha256=evidence.sha(shapes),reportSha256=evidence.sha(report_path),paBoundaries=boundaries,**result)
    evidence.atomic(output,proof)
    evidence.atomic(output.with_suffix('.receipt.json'),dict(artifactType='baseballo-admission-evidence-refresh',
        promotionManifestSha256=promotion['promotionManifestSha256'],proofSha256=evidence.sha(output),rdfChanged=False))
    return proof
