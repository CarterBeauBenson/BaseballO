"""Order existing source jobs by prepared player coverage; never admit a score."""
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def priorities(db, cases, metrics):
    if not cases or not metrics:
        return {}
    # Older/development working stores may not have prepared participation yet.
    # That absence affects ordering only; the existing source jobs still run.
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dashboard_player_game'").fetchone():
        return {}
    fraction = json.loads((ROOT/'web/leaderboard-qualification.json').read_text(encoding='utf-8'))['battingGameFraction']
    numerator, denominator = fraction['numerator'], fraction['denominator']
    # Same full-team schedule and trade treatment as selectedTeamMinimums.
    # Unknown PA counts cannot establish the participation screen. The UI still
    # independently applies its qualification rule to each published result.
    people = db.execute('''WITH selected AS (
        SELECT p.graph_iri,p.player,p.team,p.plate_appearances FROM dashboard_player_game p
        JOIN game_dimension g USING(graph_iri)
        WHERE g.season=2026 AND g.game_set='regular_season'
      ), team_games AS (
        SELECT team,COUNT(DISTINCT graph_iri) AS games FROM selected GROUP BY team
      ) SELECT p.player,MAX(t.games),COUNT(DISTINCT p.graph_iri),
        CASE WHEN COUNT(*)=COUNT(p.plate_appearances)
          THEN COUNT(DISTINCT CASE WHEN p.plate_appearances>0 THEN p.graph_iri END)
          ELSE NULL END FROM selected p JOIN team_games t USING(team) GROUP BY p.player''')
    eligible = {player for player, team_games, exposure, batting in people if batting is not None
                and batting * denominator >= max(team_games, exposure) * numerator}
    selected = {case['gamePk']:{row.get('player') for row in case['unresolved']} for case in cases}
    gaps = defaultdict(set)
    marks = ','.join('?' for _ in metrics)
    for player, metric, game in db.execute(f'''SELECT p.player,p.metric_id,g.game_pk
        FROM dashboard_player_metric p JOIN game_dimension g USING(graph_iri)
        WHERE g.season=2026 AND g.game_set='regular_season' AND p.complete=0
        AND p.metric_id IN ({marks})''', metrics):
        if player in eligible:
            gaps[player, metric].add(game)
    result = defaultdict(lambda:[0, Fraction()])
    for (player, _), games in gaps.items():
        # A candidate is a possible repair, not a promise of completion. Prefer
        # records whose every remaining gap is within this owner's selection.
        if not all(player in selected.get(game, set()) for game in games):
            continue
        for game in games:
            result[game][0] += int(len(games) == 1)
            result[game][1] += Fraction(1, len(games))
    return dict(result)


def ordered(db, cases, metrics, after):
    scores = priorities(db, cases, metrics)
    ranked = sorted(cases, key=lambda case:(-scores.get(case['gamePk'], [0, Fraction()])[0],
        -scores.get(case['gamePk'], [0, Fraction()])[1], case['gamePk']))
    # Rotate through the entire ranked list, including terminal jobs skipped by
    # the owner. Sorting completed jobs first on every tick would starve the
    # rest once they fill the bounded discovery batch.
    position = next((i+1 for i, case in enumerate(ranked) if case['gamePk'] == after), 0)
    return ranked[position:] + ranked[:position]
