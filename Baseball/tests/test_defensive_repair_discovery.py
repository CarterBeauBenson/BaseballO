"""Published missing defensive facts must reach the existing bounded owner."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('defensive_repair',ROOT/'sources/mlb-game/pipeline/targeted-defensive-addition.py')
D=importlib.util.module_from_spec(spec);spec.loader.exec_module(D)


class DefensiveDiscovery(unittest.TestCase):
    def fixture(self,root):
        state=root/'state';project=root/'project'
        fixture=project/'data/raw/samples/2026-08-25/822693.json'
        source=state/'pipeline/quarantine/mlb-game/823081/retained/input.json'
        for path,pk in ((fixture,'822693'),(source,'823081')):
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(dict(gamePk=int(pk))),encoding='utf-8')
            (state/'pipeline/evidence/nifi/game-promotion'/pk).mkdir(parents=True)
        database=state/'serving/defense.sqlite';database.parent.mkdir(parents=True)
        proof=dict(graphConforms=False,retainedSourceEvidence=dict(path=str(source),sha256=D.W.sha(source)))
        with closing(sqlite3.connect(database)) as db,db:
            db.executescript('''CREATE TABLE game_dimension(graph_iri TEXT,game_pk TEXT,game_set TEXT,season INTEGER);
                CREATE TABLE metric_suite_defensive_admission(graph_iri TEXT,proof_json TEXT);''')
            db.execute('INSERT INTO game_dimension VALUES (?,?,?,?)',('g','823081','regular_season',2026))
            db.execute('INSERT INTO metric_suite_defensive_admission VALUES (?,?)',('g',json.dumps(proof)))
        D.W.atomic(state/'serving/dashboard-current.json',dict(families=dict(defense=dict(databasePath=str(database)))))
        return state,project,source,database

    def test_pending_game_precedes_fixture_and_completed_witness_does_not_starve_next_input(self):
        with tempfile.TemporaryDirectory() as temp:
            state,project,source,_=self.fixture(Path(temp))
            with patch.object(D,'ROOT',project),patch.object(D,'fingerprint',return_value='version'), \
                 patch.object(D.W.A.SCOPE,'excluded_games',return_value=set()), \
                 patch.object(D.W.A.SCOPE,'exclusion_reason',return_value=None), \
                 patch.object(D,'select',return_value=dict(acts=[{}])):
                witness=D.next_witness(state,limit=1)
                self.assertEqual(witness['gamePk'],'823081')
                self.assertEqual(witness['sha256'],hashlib.sha256(source.read_bytes()).hexdigest())
                D.W.atomic(state/'pipeline/control/mlb-game/defensive-addition/823081.json',dict(
                    status='complete',implementationSha256='version',sourceSha256=witness['sha256']))
                self.assertIsNone(D.next_witness(state,limit=1))
                self.assertEqual(D.next_witness(state,limit=1)['gamePk'],'822693')

    def test_changed_retained_input_and_out_of_scope_games_do_not_receive_priority(self):
        with tempfile.TemporaryDirectory() as temp:
            state,project,source,database=self.fixture(Path(temp))
            source.write_text(json.dumps(dict(gamePk=823081,changed=True)),encoding='utf-8')
            with patch.object(D,'ROOT',project),patch.object(D,'fingerprint',return_value='version'), \
                 patch.object(D.W.A.SCOPE,'excluded_games',return_value=set()), \
                 patch.object(D.W.A.SCOPE,'exclusion_reason',return_value=None),patch.object(D,'select') as select:
                self.assertIsNone(D.next_witness(state,limit=1))
                select.assert_not_called()
                inventory=D.W.read(state/'pipeline/control/mlb-game/defensive-addition/inventory.json')
                self.assertEqual(inventory['inputs'][str(source)]['status'],'retained-input-changed')
                with closing(sqlite3.connect(database)) as db,db:db.execute("UPDATE game_dimension SET game_set='spring_training'")
                self.assertEqual(D.pending_witnesses(state),{})


if __name__=='__main__':unittest.main()
