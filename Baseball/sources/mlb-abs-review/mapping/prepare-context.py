#!/usr/bin/env python3
"""RV2 source mechanics: preserve bytes and select explicit completed ABS rows."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

DATA = 'https://baseballontology.org/data/'
BASE = 'https://baseballontology.org/'
SOURCE = DATA + 'source/mlb-abs-review/'
RULE = SOURCE + 'rule/2026-mlb-abs-challenge-regulation'
DECISION = 'archive/design-records/mlb-abs-review-evidence/review.json'
TOKEN = re.compile(r'^[A-Za-z0-9_-]+$')


def identifier(value):
    if isinstance(value, bool) or not re.fullmatch(r'[1-9][0-9]*', str(value)):
        raise ValueError('Invalid positive source identifier')
    return str(value)


def selected_fields(row):
    challenge = row.get('abs_challenge')
    return {**{k: row.get(k) for k in ('type', 'game_pk', 'play_id', 'batter', 'pitcher',
        'catcher', 'team_batting_id', 'team_fielding_id', 'call', 'is_abs_challenge')},
        'abs_challenge': {k: challenge.get(k) for k in ('is_batter', 'is_in_progress',
            'is_overturned', 'challenge_team_id', 'challenging_player_id',
            'challenging_player_type')} if isinstance(challenge, dict) else challenge}


def prepare(raw: bytes, expected_game: str, prior=None):
    game = identifier(expected_game)
    document = json.loads(raw.decode('utf-8-sig'))
    digest = hashlib.sha256(raw).hexdigest()
    if (document.get('game_status') != 'F' or document.get('game_status_code') != 'F'
            or date.fromisoformat(str(document.get('game_date', ''))).year != 2026):
        raise ValueError('RV2 requires a final 2026 source response')
    teams = {identifier(document.get(k)) for k in ('team_home_id', 'team_away_id')}
    if len(teams) != 2:
        raise ValueError('Game team identifiers conflict')
    grouped = defaultdict(list)
    unresolved, outside, selected = [], [], []
    observed_count, explicit_negative_count = 0, 0
    for side in ('team_home', 'team_away'):
        rows = document.get(side)
        if not isinstance(rows, list):
            raise ValueError('Both full source event arrays are required')
        for index, row in enumerate(rows):
            observed_count += 1
            pointer = f'/{side}/{index}'
            if not isinstance(row, dict) or identifier(row.get('game_pk')) != game:
                raise ValueError('Response contains a different or invalid game')
            pitch = row.get('play_id')
            if not isinstance(pitch, str) or not TOKEN.fullmatch(pitch):
                unresolved.append(dict(pointer=pointer, reason='missing-pitch-identity'))
                continue
            grouped[pitch].append((pointer, row))
    for pitch, records in sorted(grouped.items()):
        unique = {json.dumps(selected_fields(row), sort_keys=True, separators=(',', ':'))
                  for _, row in records}
        if len(unique) != 1:
            unresolved.append(dict(pitchId=pitch, reason='conflicting-or-distinct-same-pitch-observations',
                                   pointers=[p for p, _ in records]))
            continue
        pointer, row = records[0]
        flag = row.get('is_abs_challenge')
        if row.get('type') == 'no_pitch' and flag is not True and not row.get('abs_challenge'):
            outside.append(dict(pitchId=pitch, pointer=pointer, reason='explicit-no-pitch-record'))
            continue
        if type(flag) is not bool:
            unresolved.append(dict(pitchId=pitch, pointer=pointer, reason='missing-explicit-ABS-flag'))
            continue
        if flag is False:
            if row.get('abs_challenge'):
                unresolved.append(dict(pitchId=pitch, pointer=pointer, reason='contradictory-ABS-observation'))
            else:
                explicit_negative_count += 1
            continue
        try:
            if document.get('hasAbs') is False or row.get('type') != 'pitch':
                raise ValueError('ABS review conflicts with explicit non-ABS/non-pitch observation')
            c = row.get('abs_challenge')
            if not isinstance(c, dict) or c.get('is_in_progress') is not False or type(c.get('is_overturned')) is not bool:
                raise ValueError('ABS review is not explicitly completed')
            batter, challenger = identifier(row.get('batter')), identifier(c.get('challenging_player_id'))
            kind = c.get('challenging_player_type')
            if kind not in {'batter', 'catcher', 'pitcher'} or challenger != identifier(row.get(kind)):
                raise ValueError('Challenge agent does not match the explicit participant category')
            if type(c.get('is_batter')) is not bool or c['is_batter'] != (kind == 'batter'):
                raise ValueError('Conflicting challenge participant observations')
            team = identifier(c.get('challenge_team_id'))
            if (team not in teams or team != identifier(row.get('team_batting_id' if kind == 'batter' else 'team_fielding_id'))
                    or {identifier(row.get('team_batting_id')), identifier(row.get('team_fielding_id'))} != teams):
                raise ValueError('Challenge team does not match the named participant')
            call = {'B': 'BallDecisionICE', 'S': 'StrikeDecisionICE'}.get(row.get('call'))
            if call is None:
                raise ValueError('No supported final called Ball/Strike content')
            stem = SOURCE + f'game/{game}/pitch/{pitch}/'
            selected.append(dict(pitchId=pitch, pointer=pointer, sourcePointers=[p for p, _ in records],
                recordIri=stem + 'record/' + digest, reviewIri=stem + 'review',
                challengeIri=stem + 'challenge', originalJudgmentIri=stem + 'original-judgment',
                originalDecisionIri=stem + 'input-decision', operativeDecisionIri=stem + 'output-decision',
                dispositionIri=stem + 'disposition', pitchIri=DATA + f'game/{game}/pitch/{pitch}',
                gameIri=DATA + f'game/{game}', batterIri=DATA + f'player/{batter}',
                challengerIri=DATA + f'player/{challenger}',
                challengerRoleIri=DATA + f'player/{challenger}/team/{team}/role/player',
                teamIri=DATA + f'team/{team}', ruleIri=RULE, operativeClassIri=BASE + call,
                dispositionClassIri=BASE + ('Overturning' if c['is_overturned'] else 'Affirming') + 'BaseballReplayReviewDispositionICE',
                reversed=c['is_overturned']))
        except ValueError as error:
            unresolved.append(dict(pitchId=pitch, pointer=pointer, reason=str(error)))
    conflicts = []
    if prior is not None:
        if str(prior.get('gamePk')) != game or prior.get('sourceModule') != 'mlb-abs-review':
            raise ValueError('Prior accepted ABS census belongs to another source/game')
        current = {row['pitchId']: row for row in selected}
        identity_fields = ('reviewIri', 'pitchIri', 'batterIri', 'challengerIri',
            'challengerRoleIri', 'operativeClassIri', 'dispositionClassIri')
        for old in prior['reviews']:
            new = current.get(old['pitchId'])
            if new is None or any(old.get(k) != new.get(k) for k in identity_fields):
                conflicts.append(dict(pitchId=old['pitchId'], priorRecord=old['recordIri'],
                    reason='later-observation-conflicts-with-accepted-review'))
        excluded = {item['pitchId'] for item in conflicts}
        selected = [row for row in selected if row['pitchId'] not in excluded]
        unresolved.extend(conflicts)
    census = dict(artifactType='baseballo-abs-review-source-census', contractVersion=1,
        sourceModule='mlb-abs-review', decision=DECISION, gamePk=game,
        sourceUrl=f'https://baseballsavant.mlb.com/gf?game_pk={game}', sourceSha256=digest,
        contextBuilderSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        officialDate=document['game_date'], sourceFinal=True, hasAbs=document.get('hasAbs'),
        observedEventCount=observed_count, uniqueEventCount=len(grouped),
        explicitNonAbsPitchCount=explicit_negative_count,
        candidatePitchIds=sorted(p for p, rs in grouped.items()
                                 if any(r.get('is_abs_challenge') is True for _, r in rs)),
        selectedReviewCount=len(selected), unresolved=unresolved, outsidePitchScope=outside,
        priorSourceSha256=prior['sourceSha256'] if prior else None, revisionConflicts=conflicts,
        populationComplete=not unresolved,
        reviews=selected)
    return dict(sourceSha256=digest, gamePk=game, ruleIri=RULE, reviews=selected), census


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expected-game', required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--state-root', type=Path)
    args = parser.parse_args()
    prior = None
    if args.state_root:
        pointer = args.state_root/'pipeline/control/mlb-abs-review/promotions'/f'{identifier(args.expected_game)}.json'
        if pointer.is_file():
            promotion = json.loads(pointer.read_text(encoding='utf-8-sig'))
            path = Path(promotion['sourceCensusPath'])
            owner = (args.state_root/'pipeline/evidence/mlb-abs-review'/identifier(args.expected_game)).resolve()
            if not path.resolve().is_relative_to(owner):
                raise ValueError('Prior ABS census escaped its owner')
            original = path.read_bytes()
            if hashlib.sha256(original).hexdigest() != promotion['sourceCensusSha256']:
                raise ValueError('Prior ABS source census changed')
            prior = json.loads(original)
            if prior['sourceSha256'] != promotion['sourceSha256']:
                raise ValueError('Prior ABS source differs from its promotion')
    context, census = prepare(args.input.read_bytes(), args.expected_game, prior)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(context, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(census, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
