from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path


MODULE_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = MODULE_ROOT / "nifi" / "prepare-quarantine-replay.py"
SPEC = importlib.util.spec_from_file_location("baseballo_quarantine_replay", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


PROOF_GAMES = ("831445", "823685", "831470", "823298", "823523")


def write_json(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value) + "\n", encoding="utf-8")


def input_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def add_quarantine(state: Path, game_pk: str, run_id: str) -> Path:
    path = state / "pipeline" / "quarantine" / "mlb-game" / game_pk / run_id / "input.json"
    write_json(
        path,
        {
            "gamePk": int(game_pk),
            "gameData": {"status": {"abstractGameState": "Final"}},
        },
    )
    return path


def add_promotion(state: Path, game_pk: str, raw_sha256: str, name: str = "promotion.json") -> Path:
    path = (
        state
        / "pipeline"
        / "evidence"
        / "nifi"
        / "game-promotion"
        / game_pk
        / name
    )
    write_json(
        path,
        {
            "artifactType": "baseball-nifi-game-promotion",
            "gamePk": game_pk,
            "promotedAtUtc": "2099-01-01T00:00:00Z",
            "rawSha256": raw_sha256,
            "authoritativeTripleCount": 10,
            "queryIndexTripleCount": 4,
        },
    )
    return path


class QuarantineReplayTests(unittest.TestCase):
    def clock_failure(self, state, game_pk='900001'):
        source = add_quarantine(state, game_pk, 'clock-run')
        write_json(source.parent / 'failure.json', {'failedStage': 'shacl'})
        report = state / 'pipeline/evidence/mlb-game' / game_pk / 'clock-run/metric-source-reconciliation.json'
        write_json(report, dict(artifactType='baseballo-mlb-metric-source-reconciliation',
            gamePk=game_pk, inputSha256=input_hash(source), status='inconsistent',
            reconcilerSha256=MODULE.sha256_file(MODULE_ROOT / 'pipeline/reconcile-metric-source.py'),
            issues=[{'code': 'REVERSED_EVENT_TIMES'}]))
        return source, report

    def test_clock_conflict_is_retained_without_blocking_other_replay_proofs(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            for game in PROOF_GAMES:
                add_quarantine(state, game, 'proof-run')
            source, report = self.clock_failure(state)
            submission = MODULE.create_plan(state, self.contract(state))
            plan = MODULE.read_object(Path(submission['planPath']))
            self.assertEqual(submission['proofCount'], 5)
            self.assertEqual(submission['deferredCount'], 1)
            self.assertEqual(submission['remainderCount'], 0)
            self.assertEqual(plan['deferred'][0]['inputSha256'], input_hash(source))
            self.assertTrue(source.exists())
            self.assertFalse((source.parent / 'resolution.json').exists())

    def test_only_clock_failures_produce_no_fake_proof_or_work(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            self.clock_failure(state)
            submission = MODULE.create_plan(state, self.contract(state))
            self.assertEqual(submission['deferredCount'], 1)
            self.assertEqual(submission['records'], [])

    def test_stale_or_unrelated_evidence_cannot_defer_retry(self):
        for field, value in [('inputSha256', '0' * 64), ('reconcilerSha256', '0' * 64),
                             ('gamePk', '42'), ('issues', [{'code': 'MISSING_RUNNER_IDENTITY'}])]:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temporary:
                state = Path(temporary)
                source, report_path = self.clock_failure(state)
                report = MODULE.read_object(report_path)
                report[field] = value
                write_json(report_path, report)
                candidate = MODULE.current_candidates(state)['900001']
                self.assertIsNone(MODULE.unresolved_clock_failure(state, candidate))

    def contract(self, root: Path) -> Path:
        path = root / "contract.json"
        write_json(
            path,
            {
                "artifactType": "baseballo-nifi-source-flow-contract",
                "sourceModule": "mlb-game",
                "quarantineReplay": {
                    "proofGames": [
                        {"gamePk": game_pk, "reason": "fixture"}
                        for game_pk in PROOF_GAMES
                    ]
                },
            },
        )
        return path

    def test_plan_emits_five_proofs_and_one_gate_before_remainder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            for position, game_pk in enumerate((*PROOF_GAMES, "900001")):
                add_quarantine(state, game_pk, f"run{position}")

            submission = MODULE.create_plan(state, self.contract(state))

            self.assertEqual(submission["proofCount"], 5)
            self.assertEqual(submission["remainderCount"], 1)
            self.assertEqual([item["phase"] for item in submission["records"]], [
                "proof", "proof", "proof", "proof", "proof", "gate"
            ])

    def test_certified_replay_lane_selects_five_current_inputs_for_later_replay(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            contract = self.contract(state)
            initial_paths = {
                game_pk: add_quarantine(state, game_pk, f"initial{position}")
                for position, game_pk in enumerate(PROOF_GAMES)
            }
            initial = MODULE.create_plan(state, contract)
            for game_pk, path in initial_paths.items():
                add_promotion(state, game_pk, input_hash(path))
                path.unlink()
            certified = MODULE.require_proof(state, Path(initial["planPath"]))

            for position in range(6):
                add_quarantine(state, str(900100 + position), f"later{position}")
            later = MODULE.create_plan(state, contract)
            later_plan = MODULE.read_object(Path(later["planPath"]))

            self.assertEqual(later["proofCount"], 5)
            self.assertEqual(later["remainderCount"], 1)
            self.assertEqual(
                later_plan["proofBasis"]["selectionMode"],
                "current-inputs-after-prior-certified-proof",
            )
            self.assertEqual(
                later_plan["proofBasis"]["priorProofEvidence"],
                str(Path(initial["planPath"]).parent / "proof.json"),
            )
            self.assertEqual(
                later_plan["proofBasis"]["priorProofEvidence"],
                certified["planPath"].replace("plan.json", "proof.json"),
            )

    def test_later_replay_still_blocks_without_a_certified_prior_proof(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            for position in range(6):
                add_quarantine(state, str(900200 + position), f"later{position}")

            with self.assertRaisesRegex(ValueError, "no prior certified five-game"):
                MODULE.create_plan(state, self.contract(state))

    def test_scoped_plan_uses_existing_proof_lane_without_replaying_unselected_games(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            for pk in (*PROOF_GAMES, '900001'):
                add_quarantine(state, pk, 'run')
            submission = MODULE.create_plan(state, self.contract(state), list(PROOF_GAMES))
            plan = MODULE.read_object(Path(submission['planPath']))
            self.assertEqual({r['gamePk'] for r in plan['proof']}, set(PROOF_GAMES))
            self.assertEqual(plan['remainder'], [])
            self.assertTrue((state / 'pipeline/quarantine/mlb-game/900001/run/input.json').exists())

    def test_two_named_inputs_need_their_own_promotions_not_retired_representative_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);ids=['849823','849825']
            paths={pk:add_quarantine(state,pk,'run') for pk in [*ids,'900001']}
            submission=MODULE.create_plan(state,self.contract(state),ids)
            path=Path(submission['planPath']);plan=MODULE.read_object(path)
            self.assertEqual(plan['proofBasis']['selectionMode'],'explicit-bounded-current-inputs')
            self.assertEqual([r['gamePk'] for r in plan['proof']],ids)
            self.assertEqual(plan['remainder'],[])
            add_promotion(state,ids[0],input_hash(paths[ids[0]]))
            with self.assertRaisesRegex(RuntimeError,ids[1]):MODULE.require_proof(state,path)
            add_promotion(state,ids[1],'0'*64)
            with self.assertRaisesRegex(RuntimeError,ids[1]):MODULE.require_proof(state,path)
            add_promotion(state,ids[1],input_hash(paths[ids[1]]),'exact.json')
            self.assertEqual(len(MODULE.require_proof(state,path)['promotions']),2)
            self.assertEqual(MODULE.emit_remainder(state,path)['records'],[])
            self.assertTrue(paths['900001'].is_file())
            self.assertIsNone(MODULE.prior_certified_proof(state,list(PROOF_GAMES)))

    def test_remainder_is_blocked_until_all_exact_proof_hashes_are_promoted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            paths = {
                game_pk: add_quarantine(state, game_pk, f"run{position}")
                for position, game_pk in enumerate((*PROOF_GAMES, "900001"))
            }
            submission = MODULE.create_plan(state, self.contract(state))
            plan = Path(submission["planPath"])
            for game_pk in PROOF_GAMES[:-1]:
                add_promotion(state, game_pk, input_hash(paths[game_pk]))

            with self.assertRaisesRegex(RuntimeError, PROOF_GAMES[-1]):
                MODULE.require_proof(state, plan)

            add_promotion(state, PROOF_GAMES[-1], input_hash(paths[PROOF_GAMES[-1]]))
            proof = MODULE.require_proof(state, plan)
            remainder = MODULE.emit_remainder(state, plan)

            self.assertEqual(len(proof["promotions"]), 5)
            self.assertEqual([item["gamePk"] for item in remainder["records"]], ["900001"])

    def test_open_plan_can_reemit_only_its_same_hash_proof_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            for position, game_pk in enumerate(PROOF_GAMES):
                add_quarantine(state, game_pk, f"original{position}")
            submission = MODULE.create_plan(state, self.contract(state))
            for position, item in enumerate(submission["records"][:-1]):
                duplicate = add_quarantine(state, item["gamePk"], f"retry{position}")
                duplicate.write_bytes(Path(item["inputPath"]).read_bytes())

            retry = MODULE.emit_latest_proof(state)

            self.assertEqual(retry["planPath"], submission["planPath"])
            self.assertEqual(retry["proofCount"], 5)
            self.assertEqual(retry["pendingProofCount"], 5)
            self.assertEqual(retry["completedProofCount"], 0)
            proof_records = [item for item in retry["records"] if item["phase"] == "proof"]
            self.assertEqual([item["phase"] for item in retry["records"][-1:]], ["gate"])
            self.assertEqual(
                {item["inputSha256"] for item in proof_records},
                {item["inputSha256"] for item in submission["records"][:-1]},
            )

    def test_proof_retry_reissues_only_gate_after_exact_promotions_complete(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            paths = {
                game_pk: add_quarantine(state, game_pk, f"run{position}")
                for position, game_pk in enumerate(PROOF_GAMES)
            }
            submission = MODULE.create_plan(state, self.contract(state))
            for game_pk, path in paths.items():
                add_promotion(state, game_pk, input_hash(path))
                path.unlink()

            retry = MODULE.emit_latest_proof(state)

            self.assertEqual(retry["proofCount"], 5)
            self.assertEqual(retry["pendingProofCount"], 0)
            self.assertEqual(retry["completedProofCount"], 5)
            self.assertEqual(retry["records"], [
                {"phase": "gate", "planPath": submission["planPath"]}
            ])

    def test_remainder_retry_emits_only_inputs_still_unresolved(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            paths = {
                game_pk: add_quarantine(state, game_pk, f"run{position}")
                for position, game_pk in enumerate((*PROOF_GAMES, "900001", "900002"))
            }
            submission = MODULE.create_plan(state, self.contract(state))
            for game_pk in PROOF_GAMES:
                add_promotion(state, game_pk, input_hash(paths[game_pk]))
            MODULE.require_proof(state, Path(submission["planPath"]))
            paths["900001"].unlink()

            retry = MODULE.emit_latest_remainder(state)

            self.assertEqual(retry["replayCount"], 1)
            self.assertEqual(retry["existingResolutionCount"], 0)
            self.assertEqual(
                [(item["phase"], item["gamePk"]) for item in retry["records"]],
                [("remainder", "900002")],
            )

    def test_scoped_retry_preserves_unselected_quarantines(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            for pk in (*PROOF_GAMES, "900001", "900002"):
                add_quarantine(state, pk, "run")
            MODULE.create_plan(state, self.contract(state))
            retry = MODULE.emit_latest_remainder(state, ["900002"])
            self.assertEqual([r['gamePk'] for r in retry['records']], ['900002'])
            self.assertTrue((state / 'pipeline/quarantine/mlb-game/900001/run/input.json').exists())
            with self.assertRaisesRegex(ValueError, 'owns the unresolved inputs'):
                MODULE.emit_latest_remainder(state, ['900002', '999999'])
            for invalid in ([], ['../900002'], [{}]):
                with self.assertRaises(ValueError):
                    MODULE.emit_latest_remainder(state, invalid)

    def test_replay_readiness_returns_immediately_and_keeps_named_dependency(self) -> None:
        build_id = '20260923T131519Z-0365dbfc11ac'
        running = dict(buildId=build_id, status='running')
        for terminal in ('validated', 'ready-for-promotion', 'failed', 'invalidated', 'interrupted'):
            with patch.object(MODULE, 'read_object', return_value=dict(running, status=terminal)):
                self.assertTrue(MODULE.serving_build_ready(Path('state'), build_id))
        with patch.object(MODULE, 'read_object', return_value=running):
            self.assertFalse(MODULE.serving_build_ready(Path('state'), build_id))
        with self.assertRaises(ValueError):
            MODULE.serving_build_ready(Path('state'), '../outside')
        with patch.object(MODULE, 'read_object', return_value=dict(running, buildId='wrong')):
            with self.assertRaises(ValueError):
                MODULE.serving_build_ready(Path('state'), build_id)

    def test_replay_waits_for_named_dashboard_build_and_uses_its_terminal_evidence(self) -> None:
        build_id = '20261204T131926Z-dashboard-offense-b64b4e8a'
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            path = state / 'serving/dashboard/progress-offense.json'
            write_json(path, dict(buildId=build_id, status='running'))
            self.assertFalse(MODULE.serving_build_ready(state, build_id))
            for status in ('published', 'failed', 'waiting-for-source'):
                write_json(path, dict(buildId=build_id, status=status))
                self.assertTrue(MODULE.serving_build_ready(state, build_id))
            # Another run's terminal state must not release this dependency.
            write_json(path, dict(buildId='newer-build', status='published'))
            with self.assertRaises(FileNotFoundError):
                MODULE.serving_build_ready(state, build_id)
            evidence = state / 'serving/evidence' / (build_id + '.json')
            write_json(evidence, dict(buildId=build_id, status='published'))
            self.assertTrue(MODULE.serving_build_ready(state, build_id))
            write_json(evidence, dict(buildId='wrong-build', status='published'))
            with self.assertRaisesRegex(ValueError, 'requested build'):
                MODULE.serving_build_ready(state, build_id)
            for invalid in ('../'+build_id, build_id+'/../outside', '20261204T131926Z-dashboard-unknown-abcd'):
                with self.assertRaisesRegex(ValueError, 'Invalid serving build ID'):
                    MODULE.serving_build_ready(state, invalid)

    def test_resolution_removes_only_game_local_inputs_after_matching_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            paths = {
                game_pk: add_quarantine(state, game_pk, f"run{position}")
                for position, game_pk in enumerate(PROOF_GAMES)
            }
            older = add_quarantine(state, PROOF_GAMES[0], "older")
            submission = MODULE.create_plan(state, self.contract(state))
            selected = next(
                item for item in submission["records"] if item.get("gamePk") == PROOF_GAMES[0]
            )
            selected_path = Path(selected["inputPath"])
            add_promotion(state, PROOF_GAMES[0], selected["inputSha256"])

            result = MODULE.resolve_input(
                state,
                Path(submission["planPath"]),
                PROOF_GAMES[0],
                selected_path,
                selected["inputSha256"],
            )

            self.assertGreaterEqual(len(result["removedInputs"]), 1)
            self.assertFalse(selected_path.exists())
            self.assertFalse(older.exists())
            self.assertTrue((selected_path.parent / "resolution.json").is_file())
            self.assertTrue(paths[PROOF_GAMES[1]].is_file())


if __name__ == "__main__":
    unittest.main()
