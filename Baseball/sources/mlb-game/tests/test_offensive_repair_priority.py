"""Repair order favors usable player results without admitting or starving jobs."""
import importlib.util
from pathlib import Path
import sqlite3
import unittest

spec = importlib.util.spec_from_file_location('repair_priority',
    Path(__file__).resolve().parents[1]/'pipeline/offensive-repair-priority.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)


class RepairPriority(unittest.TestCase):
    def fixture(self):
        db = sqlite3.connect(':memory:')
        db.executescript('''CREATE TABLE game_dimension(graph_iri TEXT,game_pk TEXT,season INTEGER,game_set TEXT);
            CREATE TABLE dashboard_player_game(graph_iri TEXT,player TEXT,team TEXT,plate_appearances INTEGER);
            CREATE TABLE dashboard_player_metric(graph_iri TEXT,player TEXT,metric_id TEXT,complete INTEGER);''')
        for i in range(10):
            game = str(i+100)
            db.execute('INSERT INTO game_dimension VALUES(?,?,2026,?)', (game,game,'regular_season'))
            for player in ('qualified','unknown','two-gaps'):
                pa = None if player == 'unknown' and i == 9 else int(i < 4)
                db.execute('INSERT INTO dashboard_player_game VALUES(?,?,?,?)', (game,player,'A',pa))
            if i < 3:
                db.execute('INSERT INTO dashboard_player_game VALUES(?,?,?,1)', (game,'short-stint','A'))
        cases = []
        for game, player in [('100','short-stint'),('101','unknown'),('102','two-gaps'),
                             ('103','two-gaps'),('104','qualified')]:
            db.execute('INSERT INTO dashboard_player_metric VALUES(?,?,?,0)', (game,player,'offensive-reach'))
            cases.append(dict(gamePk=game,unresolved=[dict(player=player)]))
        return db,cases

    def test_full_team_minimum_unknown_counts_and_last_gap_priority(self):
        db,cases = self.fixture()
        try:
            scores = P.priorities(db,cases,('offensive-reach',))
            self.assertNotIn('100',scores)  # Three batting games do not qualify over a ten-game team range.
            self.assertNotIn('101',scores)  # Missing PA counts cannot establish participation.
            self.assertEqual(scores['104'][0],1)
            self.assertEqual(scores['102'][0],0)
            ranked = P.ordered(db,cases,('offensive-reach',),'')
            self.assertEqual(ranked[0]['gamePk'],'104')
            # One additional gap outside the selected repair family removes the
            # apparent last-gap opportunity, without dropping the source job.
            db.execute('INSERT INTO dashboard_player_metric VALUES(?,?,?,0)', ('109','qualified','offensive-reach'))
            self.assertNotIn('104',P.priorities(db,cases,('offensive-reach',)))
            self.assertEqual(len(P.ordered(db,cases,('offensive-reach',),'')),len(cases))
        finally:
            db.close()

    def test_bounded_cursor_reaches_lower_priority_jobs(self):
        db,cases = self.fixture()
        try:
            seen=[];after=''
            for _ in cases:
                selected=P.ordered(db,cases,('offensive-reach',),after)[0]
                after=selected['gamePk'];seen.append(after)
            self.assertEqual(len(set(seen)),len(cases))
            self.assertEqual(P.ordered(db,cases,('offensive-reach',),after)[0]['gamePk'],seen[0])
        finally:
            db.close()


if __name__ == '__main__':
    unittest.main()
