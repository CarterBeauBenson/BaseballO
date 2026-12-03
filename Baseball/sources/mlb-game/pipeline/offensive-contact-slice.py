"""A3's existing contact selector and B2 census, sliced to existing referents."""
import copy
import hashlib

DECISION = 'archive/design-records/mlb-game-contact-membership-completion/review.json'
MAPS = ('BattedBallRunnerResolutionContainmentMap', 'RunnerEpisodeMap',
        'RunnerEpisodeAgentMap', 'RunnerEpisodeRecordMap')


def select(owner, raw, document, case, referents):
    context = owner.C
    histories = document[context.CONTEXT_KEY]['runnerHistoryReconciliation']
    root = owner.W.C.B.BASE+'data/game/'+case['gamePk']
    requested = set(case['plateAppearances'])
    contacts = {(row.get('plateAppearance'), row.get('entity')) for row in case.get('battedPlays', [])}
    selected, plays = [], []
    for play in document['liveData']['plays']['allPlays']:
        pa = str(play['atBatIndex']); pa_iri = root+'/plate-appearance/'+pa
        if pa_iri not in requested: continue
        links = context.batted_runner_resolution_links(play, pa, histories)
        if not links: continue
        contact = root+'/process/batted-ball-play/'+links[0]['playId']
        if (pa_iri, contact) not in contacts: continue
        resolutions = [root+'/runner-resolution/'+r['resolutionKind']+'/'+pa+'/'+r['runnerIndex'] for r in links]
        if any(iri not in referents for iri in resolutions): continue
        rows = [r for r in case['movements'] if r.get('resolution') in resolutions]
        if any(r.get('contactPlay') and r['contactPlay'] != contact for r in rows): continue
        missing = {iri for iri in resolutions if not any(r.get('resolution') == iri
                   and r.get('contactPlay') == contact for r in rows)}
        if not missing: continue
        chosen = [r for r, iri in zip(links, resolutions) if iri in missing]
        keys = {(r['atBatIndex'], r['runnerIndex'], r['resolutionKind']) for r in chosen}
        episode_rows = context.runner_episode_evidence(play, pa)
        episodes = [r for r in episode_rows['runnerEpisodes']
                    if (r['atBatIndex'], r['runnerIndex'], r['resolutionKind']) in keys]
        if len(episodes) != len(chosen): continue
        records = [r for r in episode_rows.get('runnerEpisodeRecords', [])
                   if (r['atBatIndex'], r['runnerIndex'], r['resolutionKind']) in keys]
        selected.append(dict(atBatIndex=pa, battedRunnerResolutions=chosen,
                             runnerEpisodes=episodes, runnerEpisodeRecords=records))
        # A3 adds contact membership, not personal-history membership. Existing
        # history obligations are preserved by projection, never synthesized.
        row = dict(atBatIndex=pa, playId=links[0]['playId'], status='admitted', links=links, memberships=[])
        aliases = context.canonical_runner_observations(play)
        if aliases: row['runnerObservationAliases'] = {str(i):str(c) for i,c in aliases.items()}
        plays.append(row)
    return dict(context=selected, census=dict(gamePk=case['gamePk'],
        sourceSha256=hashlib.sha256(raw).hexdigest(), plays=plays)) if selected else None


def project(source, selected, contact):
    """Retain original source identity and unrelated B2 obligations."""
    new = {p['atBatIndex']: p for p in selected['census']['plays']}
    updated = copy.deepcopy(source); changed = []
    for i, old in enumerate(source['plays']):
        incoming = new.pop(old['atBatIndex'], None)
        if incoming is None: continue
        if old.get('playId') != incoming['playId'] or any(r not in incoming['links'] for r in old.get('allowedLinks',old['links'])):
            raise ValueError('A3 would change an existing contact identity or obligation')
        incoming = dict(old, **incoming)
        incoming['memberships'] = copy.deepcopy(old.get('memberships', []))
        incoming.pop('allowedLinks', None)  # The full supported inventory is now required.
        if incoming != old:
            updated['plays'][i] = incoming; changed.append(old['atBatIndex'])
    for pa, incoming in new.items():
        updated['plays'].append(copy.deepcopy(incoming)); changed.append(pa)
    if not changed: return None
    return updated, contact.shape_text(updated), dict(decision=DECISION,
        retainedSourceSha256=selected['census']['sourceSha256'], updatedContactPlateAppearances=sorted(changed))
