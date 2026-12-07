#!/usr/bin/env python3
from __future__ import annotations

import argparse
from contextlib import ExitStack, closing
import hashlib
import importlib.util
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MATERIALIZER = ROOT / "scripts" / "pipeline" / "materialize-serving-layer.py"
SPEC = importlib.util.spec_from_file_location("baseballo_serving_materializer", MATERIALIZER)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

A573 = "a573269199d575f513a6481609dd101fd26da113ea8c3daef0b7daae35543629"
B966 = "b966f574263bf0be0e7925e99d4b49175a7056d469b664b7fc5044bda86a16ea"
V1_SEMANTIC = "6955ed9a27854f8e25dded72d13ab845b82d532d78578c6dc7ea8ac77a5abab4"


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def write_json(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_promotion(
    state: Path,
    game_pk: str,
    contract_sha256: str = A573,
    marker_name: str = "promotion.json",
    promoted_at: str = "2026-08-01T05:00:00Z",
    semantic_contract: bool = False,
) -> Path:
    graph = f"https://w3id.org/baseball/graph/game/{game_pk}"
    index_graph = f"https://w3id.org/baseball/graph/query-index/game/{game_pk}"
    raw_sha256 = digest(f"raw-{game_pk}")
    output_sha256 = digest(f"rdf-{game_pk}")
    manifests = state / "pipeline" / "manifests"
    rml_path = manifests / f"game-{game_pk}-rml.json"
    index_path = manifests / f"game-{game_pk}-query-index.json"
    index_artifact = state / "pipeline" / "query-index" / f"game-{game_pk}.nt"
    index_artifact.parent.mkdir(parents=True, exist_ok=True)
    index_artifact.write_bytes(f"index-{game_pk}\n".encode("utf-8"))
    write_json(
        rml_path,
        {
            "gamePk": game_pk,
            "graphIri": graph,
            "inputSha256": raw_sha256,
            "outputSha256": output_sha256,
            "shaclStatus": "validated",
        },
    )
    index_manifest: dict[str, object] = {
        "artifactType": "baseball-query-index-build",
        "contractVersion": 1,
        "gamePk": game_pk,
        "sourceGraph": graph,
        "indexGraph": index_graph,
        "indexResource": f"https://w3id.org/baseball/query-index-build/game/{game_pk}",
        "contractSha256": contract_sha256,
        "sourceRdfSha256": output_sha256,
        "sourceTripleCount": 10,
        "indexPath": str(index_artifact.resolve()),
        "indexSha256": file_sha(index_artifact),
        "indexTripleCount": 4,
    }
    if semantic_contract:
        semantic = json.loads(MODULE.QUERY_INDEX_SEMANTIC_CONTRACT.read_text(encoding="utf-8"))
        index_manifest.update(
            {
                "semanticContractId": semantic["semanticContractId"],
                "semanticContractPath": "sparql/query-index/semantic-contract.json",
                "semanticContractSha256": file_sha(MODULE.QUERY_INDEX_SEMANTIC_CONTRACT),
                "implementationSha256": contract_sha256,
                "implementationFingerprintAlgorithm": "query-index-generation-file-set-v1",
            }
        )
    write_json(index_path, index_manifest)
    marker_path = (
        state
        / "pipeline"
        / "evidence"
        / "nifi"
        / "game-promotion"
        / game_pk
        / marker_name
    )
    write_json(
        marker_path,
        {
            "artifactType": "baseball-nifi-game-promotion",
            "contractVersion": 1,
            "pipelineRunId": f"run-{game_pk}",
            "gamePk": game_pk,
            "promotedAtUtc": promoted_at,
            "rawSha256": raw_sha256,
            "authoritativeGraph": graph,
            "authoritativeTripleCount": 10,
            "queryIndexGraph": index_graph,
            "queryIndexTripleCount": 4,
            "rmlManifest": str(rml_path.resolve()),
            "rmlManifestSha256": file_sha(rml_path),
            "queryIndexManifest": str(index_path.resolve()),
            "queryIndexManifestSha256": file_sha(index_path),
        },
    )
    return marker_path


def term(value: str, kind: str = "uri") -> dict[str, str]:
    return {"type": kind, "value": value}


def dimension(
    game_pk: str, rdf_game_set: str | None = None
) -> dict[str, dict[str, str]]:
    value = {
        "graph": term(f"https://w3id.org/baseball/graph/game/{game_pk}"),
        "game": term(f"https://baseballontology.org/data/game/{game_pk}"),
        "start": term("2026-08-01T19:00:00Z", "literal"),
    }
    if rdf_game_set is not None:
        value["rdfGameSet"] = term(rdf_game_set, "literal")
    return value


def live_pair(game_pk: str, source_count: int = 10, index_count: int = 4) -> dict[str, dict[str, str]]:
    return {
        "sourceGraph": term(f"https://w3id.org/baseball/graph/game/{game_pk}"),
        "indexGraph": term(f"https://w3id.org/baseball/graph/query-index/game/{game_pk}"),
        "game": term(f"https://baseballontology.org/data/game/{game_pk}"),
        "indexResource": term(f"https://w3id.org/baseball/query-index-build/game/{game_pk}"),
        "sourceCount": term(str(source_count), "literal"),
        "indexCount": term(str(index_count), "literal"),
    }


def result(bindings: list[dict[str, object]], variables: list[str] | None = None) -> dict[str, object]:
    return {"head": {"vars": variables or []}, "results": {"bindings": bindings}}


class ServingMaterializerTests(unittest.TestCase):
    def test_inventory_hashes_survive_restart_without_reopening_unchanged_artifacts(self):
        inventory=MODULE._promotion_inventory
        with tempfile.TemporaryDirectory() as temporary,patch.object(inventory,'_FILE_HASHES',{}):
            state=Path(temporary);path=state/'index.nt';path.write_bytes(b'first')
            cache=state/'hashes.json';original=Path.open;opened=[]
            def tracked(p,*args,**kwargs):
                if p==path:opened.append(p)
                return original(p,*args,**kwargs)
            with inventory.artifact_hash_cache(cache,write_json):
                expected=inventory.sha256_file(path)
            inventory._FILE_HASHES.clear()  # Next NiFi process.
            with patch.object(Path,'open',tracked),inventory.artifact_hash_cache(cache,write_json):
                self.assertEqual(inventory.sha256_file(path),expected)
                self.assertEqual(opened,[])
                replacement=state/'replacement.nt';replacement.write_bytes(b'other')
                os.replace(replacement,path)
                self.assertEqual(inventory.sha256_file(path),digest('other'))
                self.assertEqual(opened,[path])
                path.unlink()
                with self.assertRaises(FileNotFoundError):inventory.sha256_file(path)

    def test_invalid_hash_receipts_fall_back_and_eviction_keeps_other_entries(self):
        inventory=MODULE._promotion_inventory
        with tempfile.TemporaryDirectory() as temporary,patch.object(inventory,'_FILE_HASHES',{}):
            state=Path(temporary);path=state/'index.nt';path.write_bytes(b'actual')
            cache=state/'hashes.json'
            with inventory.artifact_hash_cache(cache,write_json):inventory.sha256_file(path)
            record=json.loads(cache.read_text());record['runtime']='another-python-runtime'
            record['files'][str(path.resolve())][1]='0'*64;write_json(cache,record)
            inventory._FILE_HASHES.clear()
            with inventory.artifact_hash_cache(cache,write_json):
                self.assertEqual(inventory.sha256_file(path),digest('actual'))
            inventory._FILE_HASHES.clear();cache.write_text('{broken')
            with inventory.artifact_hash_cache(cache,write_json):
                self.assertEqual(inventory.sha256_file(path),digest('actual'))
            inventory._FILE_HASHES.clear()
            with patch.object(inventory,'_HASH_CACHE_LIMIT',2):
                for name in ('one','two','three'):
                    artifact=state/name;artifact.write_text(name);inventory.sha256_file(artifact)
                self.assertEqual(set(inventory._FILE_HASHES),{str((state/n).resolve()) for n in ('two','three')})

    def test_shared_batting_result_survives_sql_build_without_inflating_totals(self):
        import time
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            make_promotion(state, '1', B966)
            graph = 'https://w3id.org/baseball/graph/game/1'
            participants = ['https://baseballontology.org/data/player/1',
                            'https://baseballontology.org/data/player/2']
            batting = []
            for event, players in [('double', participants), ('strikeout', participants[:1])]:
                for player in players:
                    batting.append({name: {'type': 'literal', 'value': value} for name, value in {
                        'graph': graph, 'result': graph + '/' + event,
                        'plateAppearance': graph + '/pa/' + event,
                        'player': player, 'playerLabel': player.rsplit('/', 1)[-1],
                        'team': 'https://baseballontology.org/data/team/1',
                        'teamLabel': 'Team', 'eventType': event}.items()})
            def source(_endpoint, query, _timeout):
                if '?rdfGameSet ?venue ?venueLabel' in query:
                    return result([dimension('1')])
                if 'AS ?sourceCount' in query or 'AS ?indexCount' in query:
                    return result([live_pair('1')])
                if '# Indexed result identity and dimensions' in query:
                    return result(batting)
                return result([])
            args = argparse.Namespace(state_root=state, endpoint='offline', timeout=1,
                                      max_games=None, no_promote=True)
            with patch.object(MODULE, 'sparql', side_effect=source), patch.object(
                    MODULE, 'official_metadata', return_value={
                        '1': {'gameSet': 'regular_season', 'officialDate': '2026-08-01'}}):
                built = MODULE.build(args)
                # A fresh candidate reuses the completed game partition. Source
                # inventory checks still run; game query/calculation work must not.
                with patch.object(MODULE._metric_suite,'materialize_game',side_effect=AssertionError('recalculated')):
                    resumed = MODULE.build(args)
            self.assertEqual(resumed['benchmark']['reportPartitionCache']['hits'],1)
            self.assertIsNone(resumed['benchmark']['boundedAuthoritativeSparqlMedianPerGameMs'])
            with closing(sqlite3.connect(built['databasePath'])) as first, closing(sqlite3.connect(resumed['databasePath'])) as second:
                for (table,) in first.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='serving_build' AND name NOT LIKE 'sqlite_%'"):
                    self.assertEqual(first.execute('SELECT * FROM "'+table+'"').fetchall(),
                                     second.execute('SELECT * FROM "'+table+'"').fetchall(),table)
            with closing(sqlite3.connect(built['databasePath'])) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM batting_result_fact').fetchone()[0], 3)
                self.assertEqual({r[0] for r in db.execute('SELECT DISTINCT player_iri FROM batting_result_fact')}, set(participants))
                scope = dict(gameSet='regular_season', startDate='2026-08-01', endDate='2026-08-01')
                build = ('build', 'f'*64, 'validated', 17, 0, 3, 0, 0, 0, 0, 0)
                metrics = ['plate_appearances', 'hits', 'doubles', 'strikeouts', 'total_bases']
                for dimensions in (['season'], ['team'], ['player']):
                    response = MODULE._reader.query_explore(db, dict(route='explore', family='batting',
                        dimensions=dimensions, metrics=metrics), build, dict(scope), time.perf_counter())
                    rows = response['results']['bindings']
                    for row in rows:
                        self.assertEqual(row['hits']['value'], '1')
                        self.assertEqual(row['doubles']['value'], '1')
                        self.assertEqual(row['totalBases']['value'], '2')
                    if dimensions != ['player']:
                        self.assertEqual(rows[0]['plateAppearances']['value'], '2')
                        self.assertEqual(rows[0]['strikeouts']['value'], '1')
                    else:
                        self.assertEqual(len(rows), 2)

    def test_index_reconciliation_preserves_source_proofs_and_retains_artifacts(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "promotion_reconciler",
            ROOT / "sources/mlb-game/pipeline/reconcile-promotion-evidence.py",
        )
        reconciler = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reconciler)
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            prior_path = make_promotion(state, "123", semantic_contract=True)
            prior = json.loads(prior_path.read_text())
            prior.update({"battingAdmission": "original-proof.json",
                          "battingAdmissionSha256": digest("original proof"),
                          "reviewInventory": "original-review.json",
                          "reviewInventorySha256": digest("original review")})
            write_json(prior_path, prior)
            reconciler.INVENTORY.retain_game_artifacts(state, "123")
            source = ('<https://baseballontology.org/data/game/123> '
                      '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type> '
                      '<https://baseballontology.org/BaseballGame> .\n')
            source += ''.join(f'<urn:s{i}> <urn:p> <urn:o> .\n' for i in range(9))
            index = ''.join(f'<urn:i{i}> <urn:p> <urn:o> .\n' for i in range(4))
            artifact = state / "pipeline/query-index/game-123.nt"
            artifact.write_text(index, encoding="utf-8", newline="\n")
            manifest_path = state / "pipeline/manifests/game-123-query-index.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["indexSha256"] = file_sha(artifact)
            write_json(manifest_path, manifest)
            def read_graph(endpoint, graph):
                return (index if 'query-index' in graph else source).encode()
            with patch.object(reconciler, "graph_bytes", side_effect=read_graph):
                repaired = reconciler.reconcile_game(state, "http://unused", "123")
                marker = json.loads(repaired.read_text())
                for key in ("battingAdmission", "battingAdmissionSha256", "reviewInventory", "reviewInventorySha256"):
                    self.assertEqual(marker[key], prior[key])
                self.assertEqual(marker["rmlManifestSha256"], prior["rmlManifestSha256"])
                retained = repaired.parent / "artifacts" / (marker["queryIndexManifestSha256"] + ".json")
                self.assertEqual(retained.read_bytes(), manifest_path.read_bytes())
                self.assertEqual(repaired, reconciler.reconcile_game(state, "http://unused", "123"))
                # A rejected candidate must not leave a newer invalid marker.
                repaired.unlink()
                with patch.object(reconciler.INVENTORY, "validated_promotion_record", side_effect=ValueError("rejected")):
                    with self.assertRaisesRegex(ValueError, "rejected"):
                        reconciler.reconcile_game(state, "http://unused", "123")
                self.assertFalse(repaired.exists())

    def test_checked_in_dsq_surface_matches_catalog_with_display_helpers(self) -> None:
        catalog = json.loads(MODULE.DSQ_MATERIALIZATIONS.read_text(encoding="utf-8"))
        advanced = json.loads(MODULE.ADVANCED_CATALOG.read_text(encoding="utf-8"))
        reducers = json.loads(MODULE.ADVANCED_REDUCERS.read_text(encoding="utf-8"))
        entries = MODULE.load_dsq_entries(catalog, advanced, reducers)
        self.assertEqual(len(entries), 56)
        self.assertFalse(any(entry["path"].endswith("metric-display-labels.rq") for entry in entries))

    def test_baserunning_grain_correlates_stolen_base_through_the_resolution_record(self) -> None:
        source = MODULE.EXPLORE_GRAIN_QUERIES["baserunning"].read_text(encoding="utf-8")

        self.assertIn("idx:derivedFrom ?record", source)
        self.assertIn("?record a base:BaseballEventRecord", source)
        self.assertIn("cco:ont00001808 ?resolution", source)
        self.assertIn("?record cco:ont00001808 ?stolenBase", source)
        self.assertNotIn(
            "OPTIONAL {\n      ?stolenBase a base:StolenBaseProcess",
            source,
        )

    def test_per_game_query_uses_exact_named_graphs_and_restores_projected_scope(self) -> None:
        graph = f"{MODULE.GRAPH_PREFIX}822687"
        source = MODULE.EXPLORE_GRAIN_QUERIES["pitching"].read_text(encoding="utf-8")

        query = MODULE.bounded_query(source, graph)

        self.assertNotIn("GRAPH ?graph", query)
        self.assertNotIn("GRAPH ?indexGraph", query)
        self.assertNotIn(MODULE.GRAPH_GUARD, query)
        self.assertNotIn(MODULE.INDEX_GRAPH_GUARD, query)
        self.assertIn(f"GRAPH <{graph}>", query)
        self.assertIn(
            "GRAPH <https://w3id.org/baseball/graph/query-index/game/822687>",
            query,
        )
        self.assertIn(f"idx:sourceGraph <{graph}>", query)

        payload = result([{}], ["graph", "indexGraph", "game"])
        restored = MODULE.restore_scoped_graph_bindings(payload, graph)
        binding = restored["results"]["bindings"][0]
        self.assertEqual(binding["graph"], term(graph))
        self.assertEqual(
            binding["indexGraph"],
            term("https://w3id.org/baseball/graph/query-index/game/822687"),
        )

    def test_mlb_game_types_map_to_five_disjoint_serving_pools(self) -> None:
        expected = {
            "R": "regular_season",
            "S": "preseason",
            "E": "exhibition",
            "F": "postseason",
            "D": "postseason",
            "L": "postseason",
            "W": "postseason",
            "C": "postseason",
            "P": "postseason",
            "A": "all_star",
        }
        self.assertEqual(
            {code: MODULE.provenance_game_set(code) for code in expected},
            expected,
        )
        with self.assertRaisesRegex(ValueError, "Unsupported or missing MLB game type"):
            MODULE.provenance_game_set("unknown")

    def test_official_metadata_reads_compact_batch_and_rml_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            write_json(
                state / "pipeline" / "control" / "mlb-game" / "batches" / "batch.json",
                {
                    "games": [
                        {
                            "gamePk": "1",
                            "officialDate": "2026-03-03",
                            "gameType": "E",
                        }
                    ]
                },
            )
            write_json(
                state / "pipeline" / "manifests" / "game-2-rml.json",
                {
                    "gamePk": "2",
                    "officialDate": "2026-03-04",
                    "gameType": "S",
                },
            )

            metadata = MODULE.official_metadata(state)

            self.assertEqual(
                metadata["1"],
                {"officialDate": "2026-03-03", "gameSet": "exhibition"},
            )
            self.assertEqual(
                metadata["2"],
                {"officialDate": "2026-03-04", "gameSet": "preseason"},
            )

    def test_build_retention_keeps_candidate_prior_current_and_newest_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = Path(temporary) / "serving"
            builds = store / "builds"
            builds.mkdir(parents=True)
            paths = [builds / f"{name}.sqlite" for name in ("oldest", "rollback", "current", "candidate")]
            for order, path in enumerate(paths, start=1):
                path.write_bytes(path.name.encode("utf-8"))
                os.utime(path, ns=(order, order))
            write_json(
                store / "current.json",
                {"databasePath": str(paths[2].resolve())},
            )

            result = MODULE.enforce_build_retention(store, paths[3], 3)

            self.assertFalse(paths[0].exists())
            self.assertTrue(all(path.exists() for path in paths[1:]))
            self.assertEqual(result["removedBuildCount"], 1)
            self.assertEqual(result["retainedBuildCount"], 3)
            self.assertEqual(result["priorPointerStatus"], "protected")

    def test_inventory_selects_newest_marker_and_accepts_fixed_legacy_bridge(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, "1", A573, "old.json", "2026-08-01T05:00:00Z")
            newest = make_promotion(state, "1", A573, "new.json", "2026-08-02T05:00:00Z")
            make_promotion(state, "2", B966)

            inventory = MODULE.promotion_inventory(state.resolve())

            self.assertEqual(inventory["gameCount"], 2)
            self.assertEqual(inventory["supersededManifestCount"], 1)
            self.assertEqual(Path(inventory["games"]["1"]["promotionManifest"]), newest.resolve())
            self.assertEqual(inventory["queryIndexImplementationSha256Set"], [A573, B966])
            routing = json.loads(MODULE.QUERY_INDEX_ROUTING.read_text(encoding="utf-8"))
            semantic = json.loads(
                MODULE.QUERY_INDEX_SEMANTIC_CONTRACT.read_text(encoding="utf-8")
            )
            self.assertEqual(
                inventory["queryIndexSemanticContractId"],
                semantic["semanticContractId"],
            )
            self.assertEqual(
                inventory["queryIndexSemanticContractSha256"],
                file_sha(MODULE.QUERY_INDEX_SEMANTIC_CONTRACT),
            )
            self.assertEqual(
                inventory["legacyQueryIndexImplementationBridgeSha256Set"],
                sorted(routing["legacyManifestBridge"]["fixedImplementationSha256"]),
            )

    def test_inventory_preserves_checked_scoring_revision_across_later_additions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            marker_path = make_promotion(state, "1")
            marker = json.loads(marker_path.read_text(encoding="utf-8"))
            revision_path = state / "pipeline/evidence/mlb-game/1/scoring/scoring-revisions.json"
            revision = {
                "artifactType": "baseballo-scoring-revision-inventory", "contractVersion": 1,
                "gamePk": "1", "revisions": [{"authoritativeRdfSha256": digest("earlier-rdf")}],
            }
            write_json(revision_path, revision)
            marker.update(scoringRevisionManifest=str(revision_path.resolve()),
                          scoringRevisionManifestSha256=file_sha(revision_path))
            write_json(marker_path, marker)
            record = MODULE.promotion_inventory(state.resolve())["games"]["1"]
            self.assertEqual(record["scoringRevisionManifest"], str(revision_path.resolve()))
            self.assertEqual(record["scoringRevisionManifestSha256"], file_sha(revision_path))
            self.assertEqual(record["authoritativeRdfSha256"], digest("rdf-1"))
            # A missing, edited, cross-game, or unbound receipt must not silently
            # become an ordinary promotion eligible for pre-correction queries.
            for case in ("changed-bytes", "wrong-game", "wrong-contract", "missing-hash", "missing-file"):
                with self.subTest(case=case):
                    value = dict(revision)
                    modified_marker = dict(marker)
                    if case == "wrong-game": value["gamePk"] = "2"
                    if case == "wrong-contract": value["artifactType"] = "other"
                    if case == "changed-bytes": value["revisions"] = []
                    write_json(revision_path, value)
                    if case in ("wrong-game", "wrong-contract"):
                        modified_marker["scoringRevisionManifestSha256"] = file_sha(revision_path)
                    if case == "missing-hash": modified_marker.pop("scoringRevisionManifestSha256")
                    if case == "missing-file": revision_path.unlink()
                    write_json(marker_path, modified_marker)
                    with self.assertRaisesRegex(ValueError, "scoring revision"):
                        MODULE.promotion_inventory(state.resolve())

    def test_inventory_accepts_new_semantic_manifest_without_admitting_implementation_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            unreviewed_implementation = digest("new-generator-implementation")
            make_promotion(
                state,
                "1",
                unreviewed_implementation,
                semantic_contract=True,
            )

            inventory = MODULE.promotion_inventory(state.resolve())

            self.assertEqual(
                inventory["games"]["1"]["queryIndexAdmissionMode"],
                "semantic-contract",
            )
            self.assertEqual(
                inventory["queryIndexImplementationSha256Set"],
                [unreviewed_implementation],
            )

    def test_inventory_accepts_reviewed_backward_compatible_v1_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            marker = make_promotion(
                state,
                "1",
                digest("v1-generator-implementation"),
                semantic_contract=True,
            )
            index_path = state / "pipeline" / "manifests" / "game-1-query-index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["semanticContractId"] = "baseball-query-index-v1"
            index["semanticContractSha256"] = V1_SEMANTIC
            write_json(index_path, index)
            marker_value = json.loads(marker.read_text(encoding="utf-8"))
            marker_value["queryIndexManifestSha256"] = file_sha(index_path)
            write_json(marker, marker_value)

            inventory = MODULE.promotion_inventory(state.resolve())

            self.assertEqual(
                inventory["games"]["1"]["queryIndexAdmissionMode"],
                "compatible-semantic-contract",
            )

    def test_inventory_keeps_promoted_pair_while_replacement_rml_is_staged(self) -> None:
        for shacl_status in ("deferred-to-nifi", "validated"):
            with self.subTest(shacl_status=shacl_status), tempfile.TemporaryDirectory() as temporary:
                state = Path(temporary)
                marker = make_promotion(state, "1", A573)
                promoted_inventory = MODULE.promotion_inventory(state.resolve())
                marker_value = json.loads(marker.read_text(encoding="utf-8"))
                index_path = state / "pipeline" / "manifests" / "game-1-query-index.json"
                index = json.loads(index_path.read_text(encoding="utf-8"))
                staged_input = (
                    state / "pipeline" / "transient" / "mlb-game" / "game-1-abcd-1234.json"
                )
                staged_output = state / "pipeline" / "rdf" / "game-1.ttl"
                staged_input.parent.mkdir(parents=True, exist_ok=True)
                staged_output.parent.mkdir(parents=True, exist_ok=True)
                staged_input.write_bytes(b"replacement payload\n")
                staged_output.write_bytes(b"replacement RDF\n")
                rml_path = state / "pipeline" / "manifests" / "game-1-rml.json"
                write_json(
                    rml_path,
                    {
                        "gamePk": "1",
                        "graphIri": "https://w3id.org/baseball/graph/game/1",
                        "inputPath": str(staged_input.resolve()),
                        "inputSha256": file_sha(staged_input),
                        "outputPath": str(staged_output.resolve()),
                        "outputSha256": file_sha(staged_output),
                        "shaclStatus": shacl_status,
                    },
                )

                inventory = MODULE.promotion_inventory(state.resolve())

                game = inventory["games"]["1"]
                self.assertEqual(
                    game["rmlManifestAdmissionMode"],
                    "pending-staging-over-current-promotion",
                )
                self.assertEqual(game["rmlManifestSha256"], marker_value["rmlManifestSha256"])
                self.assertEqual(game["authoritativeRdfSha256"], index["sourceRdfSha256"])
                self.assertEqual(inventory["fingerprint"], promoted_inventory["fingerprint"])

    def test_retained_promotion_survives_failed_replacement_and_staging_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            marker = make_promotion(state, '1', B966)
            rml_path = state / 'pipeline/manifests/game-1-rml.json'
            rml = json.loads(rml_path.read_text())
            write_json(rml_path, {**rml, 'officialDate': '2026-08-01', 'gameType': 'R'})
            promotion = json.loads(marker.read_text())
            write_json(marker, {**promotion, 'rmlManifestSha256': file_sha(rml_path)})
            before = MODULE.promotion_inventory(state)
            retained = MODULE._promotion_inventory.retain_game_artifacts(state, '1')
            self.assertEqual(MODULE._promotion_inventory.retain_game_artifacts(state, '1'), retained)
            self.assertEqual(len(retained), 3)
            # A later attempt changes metadata, then fails and loses its local
            # files. Published evidence and its fingerprint must remain usable.
            write_json(rml_path, {**rml, 'officialDate': '2026-09-01', 'gameType': 'S'})
            (state / 'pipeline/manifests/game-1-query-index.json').write_text('{}')
            (state / 'pipeline/query-index/game-1.nt').write_bytes(b'failed replacement')
            self.assertEqual(MODULE.promotion_inventory(state), before)
            for path in (rml_path, state / 'pipeline/manifests/game-1-query-index.json',
                         state / 'pipeline/query-index/game-1.nt'):
                path.unlink()
            self.assertEqual(MODULE.promotion_inventory(state), before)
            self.assertEqual(before['games']['1']['officialDate'], '2026-08-01')
            self.assertEqual(before['games']['1']['gameType'], 'R')

    def test_quarantined_replacement_preserves_older_promotion_only_with_exact_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, '1', B966)
            before = MODULE.promotion_inventory(state)
            run = 'a' * 32
            source = state / 'pipeline/transient/mlb-game' / f'game-1-{run}.json'
            output = state / 'pipeline/rdf/game-1.ttl'
            source.parent.mkdir(parents=True)
            output.parent.mkdir(parents=True)
            source.write_bytes(b'replacement input')
            output.write_bytes(b'replacement RDF')
            write_json(state / 'pipeline/manifests/game-1-rml.json', {
                'gamePk': '1', 'graphIri': MODULE.GRAPH_PREFIX + '1',
                'inputPath': str(source), 'inputSha256': file_sha(source),
                'outputPath': str(output), 'outputSha256': file_sha(output),
                'shaclStatus': 'deferred-to-nifi',
            })
            quarantine = state / 'pipeline/quarantine/mlb-game/1' / run
            quarantine.mkdir(parents=True)
            retained = quarantine / 'input.json'
            source.rename(retained)
            failure = dict(artifactType='baseballo-mlb-game-quarantine',
                           contractVersion=1, gamePk='1', pipelineRunId=run,
                           failedStage='shacl', retainedInput=str(retained))
            failure_path = quarantine / 'failure.json'
            write_json(failure_path, failure)
            after = MODULE.promotion_inventory(state)
            self.assertEqual(after['fingerprint'], before['fingerprint'])
            self.assertEqual(after['games']['1']['authoritativeRdfSha256'],
                             before['games']['1']['authoritativeRdfSha256'])
            for field, value in [('gamePk', '2'), ('pipelineRunId', 'b' * 32),
                                 ('retainedInput', str(state / 'unrelated.json'))]:
                with self.subTest(field=field):
                    write_json(failure_path, {**failure, field: value})
                    with self.assertRaisesRegex(ValueError, 'RML manifest hash mismatch'):
                        MODULE.promotion_inventory(state)
            write_json(failure_path, failure)
            retained.write_bytes(b'changed after quarantine')
            with self.assertRaisesRegex(ValueError, 'RML manifest hash mismatch'):
                MODULE.promotion_inventory(state)
            retained.write_bytes(b'replacement input')
            output.write_bytes(b'changed staged RDF')
            with self.assertRaisesRegex(ValueError, 'RML manifest hash mismatch'):
                MODULE.promotion_inventory(state)

    def test_retained_bytes_do_not_bypass_corruption_or_replace_promotion_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            marker = make_promotion(state, '1', B966)
            retained = MODULE._promotion_inventory.retain_game_artifacts(state, '1')
            MODULE.promotion_inventory(state)  # Warm the per-process hash cache.
            for name in retained:
                path = Path(name)
                raw = path.read_bytes()
                with self.subTest(path=path.suffix):
                    path.write_bytes(b'corrupt')
                    with self.assertRaises(ValueError):
                        MODULE.promotion_inventory(state)
                    path.write_bytes(raw)
                    MODULE.promotion_inventory(state)
            marker.unlink()
            with self.assertRaisesRegex(ValueError, 'No valid per-game promotion'):
                MODULE.promotion_inventory(state)

    def test_replaced_index_with_preserved_size_and_mtime_invalidates_retained_hash(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);make_promotion(state,'1',B966)
            retained=MODULE._promotion_inventory.retain_game_artifacts(state,'1')
            MODULE.promotion_inventory(state)
            path=next(Path(p) for p in retained if Path(p).suffix=='.nt')
            raw=path.read_bytes();original=path.stat();replacement=path.with_suffix('.replacement')
            replacement.write_bytes(bytes([raw[0]^1])+raw[1:])
            os.utime(replacement,ns=(original.st_atime_ns,original.st_mtime_ns));os.replace(replacement,path)
            with self.assertRaisesRegex(ValueError,'local artifact hash mismatch'):
                MODULE.promotion_inventory(state)

    def test_inventory_does_not_admit_staged_rml_when_promoted_index_manifest_changed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, "1", A573)
            staged_input = (
                state / "pipeline" / "transient" / "mlb-game" / "game-1-abcd-1234.json"
            )
            staged_output = state / "pipeline" / "rdf" / "game-1.ttl"
            staged_input.parent.mkdir(parents=True, exist_ok=True)
            staged_output.parent.mkdir(parents=True, exist_ok=True)
            staged_input.write_bytes(b"replacement payload\n")
            staged_output.write_bytes(b"replacement RDF\n")
            write_json(
                state / "pipeline" / "manifests" / "game-1-rml.json",
                {
                    "gamePk": "1",
                    "graphIri": "https://w3id.org/baseball/graph/game/1",
                    "inputPath": str(staged_input.resolve()),
                    "inputSha256": file_sha(staged_input),
                    "outputPath": str(staged_output.resolve()),
                    "outputSha256": file_sha(staged_output),
                    "shaclStatus": "validated",
                },
            )
            index_path = state / "pipeline" / "manifests" / "game-1-query-index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["sourceTripleCount"] = 11
            write_json(index_path, index)

            with self.assertRaisesRegex(ValueError, "query-index manifest hash mismatch"):
                MODULE.promotion_inventory(state.resolve())

    def test_inventory_does_not_fall_back_when_newest_marker_is_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            old = make_promotion(state, "1", A573, "old.json", "2026-08-01T05:00:00Z")
            invalid_new = old.parent / "new.json"
            invalid_value = json.loads(old.read_text(encoding="utf-8"))
            invalid_value["promotedAtUtc"] = "2026-08-02T05:00:00Z"
            invalid_value["rmlManifestSha256"] = "f" * 64
            write_json(invalid_new, invalid_value)

            with self.assertRaisesRegex(ValueError, "Newest promotion evidence is invalid"):
                MODULE.promotion_inventory(state.resolve())

    def test_inventory_rejects_unknown_hash_and_unsupported_index_contract_version(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, "1", digest("unknown-query-index-contract"))
            with self.assertRaisesRegex(ValueError, "not in the fixed reviewed bridge"):
                MODULE.promotion_inventory(state.resolve())

        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            marker = make_promotion(state, "1", A573)
            index_path = state / "pipeline" / "manifests" / "game-1-query-index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["contractVersion"] = 2
            write_json(index_path, index)
            marker_value = json.loads(marker.read_text(encoding="utf-8"))
            marker_value["queryIndexManifestSha256"] = file_sha(index_path)
            write_json(marker, marker_value)
            with self.assertRaisesRegex(ValueError, "contractVersion is not supported"):
                MODULE.promotion_inventory(state.resolve())

    def test_inventory_rejects_partial_semantic_identity(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            marker = make_promotion(state, "1")
            index_path = state / "pipeline" / "manifests" / "game-1-query-index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["semanticContractId"] = "baseball-query-index-v1"
            write_json(index_path, index)
            marker_value = json.loads(marker.read_text(encoding="utf-8"))
            marker_value["queryIndexManifestSha256"] = file_sha(index_path)
            write_json(marker, marker_value)

            with self.assertRaisesRegex(ValueError, "partial semantic-contract identity"):
                MODULE.promotion_inventory(state.resolve())

    def test_inventory_rejects_manifest_hash_and_count_relationship_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            marker = make_promotion(state, "1")
            rml_path = state / "pipeline" / "manifests" / "game-1-rml.json"
            rml = json.loads(rml_path.read_text(encoding="utf-8"))
            rml["outputSha256"] = digest("tampered")
            write_json(rml_path, rml)
            with self.assertRaisesRegex(ValueError, "RML manifest hash mismatch"):
                MODULE.promotion_inventory(state.resolve())

            marker_value = json.loads(marker.read_text(encoding="utf-8"))
            marker_value["rmlManifestSha256"] = file_sha(rml_path)
            write_json(marker, marker_value)
            index_path = state / "pipeline" / "manifests" / "game-1-query-index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["sourceRdfSha256"] = rml["outputSha256"]
            index["sourceTripleCount"] = 11
            write_json(index_path, index)
            marker_value["queryIndexManifestSha256"] = file_sha(index_path)
            write_json(marker, marker_value)
            with self.assertRaisesRegex(ValueError, "triple count differs"):
                MODULE.promotion_inventory(state.resolve())

    def test_live_snapshot_rejects_unpromoted_missing_and_stale_graph_pairs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, "1")
            inventory = MODULE.promotion_inventory(state.resolve())
            cases = (
                (
                    [
                        result([dimension("1"), dimension("2")]),
                        result([live_pair("1")]),
                        result([live_pair("1")]),
                    ],
                    "without valid promotion evidence",
                ),
                ([result([]), result([live_pair("1")]), result([live_pair("1")])], "no authoritative game dimension"),
                (
                    [
                        result([dimension("1")]),
                        result([live_pair("1", source_count=11)]),
                        result([live_pair("1")]),
                    ],
                    "triple count differs",
                ),
            )
            for responses, message in cases:
                with self.subTest(message=message), patch.object(MODULE, "sparql", side_effect=responses):
                    with self.assertRaisesRegex(ValueError, message):
                        MODULE.live_graph_state("offline", 1, inventory)

    def test_live_graph_state_preflight_batches_all_promoted_graphs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            for game_pk in ("1", "2", "3"):
                make_promotion(state, game_pk)
            inventory = MODULE.promotion_inventory(state.resolve())
            requested_batches: list[tuple[str, ...]] = []

            def offline_sparql(_endpoint: str, query: str, _timeout: int) -> dict[str, object]:
                graph_ids = tuple(
                    game_pk
                    for game_pk in ("1", "2", "3")
                    if f"<{MODULE.GRAPH_PREFIX}{game_pk}>" in query
                )
                requested_batches.append(graph_ids)
                if "?rdfGameSet ?venue ?venueLabel" in query:
                    return result([dimension(game_pk) for game_pk in graph_ids])
                if "AS ?sourceCount" in query:
                    return result([live_pair(game_pk) for game_pk in graph_ids])
                if "AS ?indexCount" in query:
                    return result([live_pair(game_pk) for game_pk in graph_ids])
                raise AssertionError("unexpected preflight query")

            with (
                patch.object(MODULE, "LIVE_PREFLIGHT_BATCH_SIZE", 2),
                patch.object(MODULE, "sparql", side_effect=offline_sparql),
            ):
                live = MODULE.live_graph_state("offline", 1, inventory)

            self.assertEqual(len(live["dimensions"]), 3)
            self.assertEqual(len(live["graphStates"]), 3)
            self.assertEqual(
                requested_batches,
                [("1", "2"), ("1", "2"), ("1", "2"), ("3",), ("3",), ("3",)],
            )

    def test_corpus_snapshot_rechecks_inventory_around_live_state(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, "1", marker_name="old.json")

            def mutate_inventory(*_args: object) -> dict[str, object]:
                make_promotion(
                    state,
                    "1",
                    marker_name="new.json",
                    promoted_at="2026-08-02T05:00:00Z",
                )
                return {"fingerprint": "a" * 64, "dimensions": [], "graphStates": []}

            with patch.object(MODULE, "live_graph_state", side_effect=mutate_inventory):
                with self.assertRaisesRegex(RuntimeError, "Promotion inventory changed"):
                    MODULE.corpus_snapshot(state.resolve(), "offline", 1)

    def test_build_emits_integrity_evidence_without_equivalence_claim(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            marker = make_promotion(state, "1", B966)
            rml_path = state / 'pipeline/manifests/game-1-rml.json'
            rml = json.loads(rml_path.read_text())
            write_json(rml_path, {**rml, 'officialDate': '2026-08-01', 'gameType': 'R'})
            promotion = json.loads(marker.read_text())
            write_json(marker, {**promotion, 'rmlManifestSha256': file_sha(rml_path)})
            MODULE._promotion_inventory.retain_game_artifacts(state, '1')
            def offline_sparql(_endpoint: str, query: str, _timeout: int) -> dict[str, object]:
                if "?rdfGameSet ?venue ?venueLabel" in query:
                    return result([dimension("1")])
                if "AS ?sourceCount" in query or "AS ?indexCount" in query:
                    return result([live_pair("1")])
                return result([])

            args = argparse.Namespace(
                state_root=state,
                endpoint="offline",
                timeout=1,
                max_games=None,
                no_promote=True,
            )
            with (
                patch.object(MODULE, "sparql", side_effect=offline_sparql),
                patch.object(
                    MODULE,
                    "official_metadata",
                    return_value={"1": {"gameSet": "preseason", "officialDate": "2026-09-01"}},
                ),
            ):
                evidence = MODULE.build(args)

            self.assertEqual(evidence["status"], "validated")
            self.assertEqual(evidence["evidenceSchemaVersion"], 2)
            self.assertIn("integrity", evidence)
            self.assertNotIn("equivalence", evidence)
            preservation = evidence["integrity"]["sourceRowPreservation"]
            self.assertEqual(preservation["game_dimension"]["sourceRowCount"], 1)
            self.assertTrue(all(proof["matches"] for proof in preservation.values()))
            self.assertEqual(
                evidence["sourceCorpusIntegrity"]["queryIndexImplementationSha256Set"],
                [B966],
            )
            self.assertEqual(
                evidence["sourceCorpusIntegrity"]["queryIndexSemanticContractId"],
                "baseball-query-index-v3",
            )
            self.assertEqual(evidence["sourceCorpusIntegrity"]["validatedPromotionGameCount"], 1)
            database = next((state / 'serving/builds').glob('*.sqlite'))
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute(
                    'SELECT official_date,game_set FROM game_dimension').fetchall(),
                    [('2026-08-01', 'regular_season')])

    def test_warm_build_reuses_answers_preserves_rows_and_rechecks_live_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary)
            make_promotion(state,'1',B966)
            calls=[]
            def offline_sparql(_endpoint,query,_timeout):
                calls.append(query)
                if '?rdfGameSet ?venue ?venueLabel' in query:return result([dimension('1')])
                if 'AS ?sourceCount' in query or 'AS ?indexCount' in query:return result([live_pair('1')])
                return result([])
            args=argparse.Namespace(state_root=state,endpoint='offline',timeout=1,max_games=None,no_promote=False)
            with patch.object(MODULE,'sparql',side_effect=offline_sparql), patch.object(
                    MODULE,'official_metadata',return_value={'1':{'gameSet':'regular_season'}}), ExitStack() as stack:
                admissions = [stack.enter_context(patch.object(module, 'promoted_admission',
                    wraps=module.promoted_admission)) for module in (MODULE._batting_admission,
                    MODULE._run_admission, MODULE._resolution_admission, MODULE._count_admission,
                    MODULE._boundary_admission, MODULE._defense_admission)]
                cold=MODULE.build(args)
                cold_calls=len(calls);calls.clear()
                with patch.object(MODULE._metric_suite, 'game_products', side_effect=AssertionError('must reuse')):
                    warm=MODULE.build(args)
                self.assertTrue(all(proof.call_count == 2 for proof in admissions))
            self.assertGreater(cold_calls,len(calls))
            self.assertEqual(len(calls),6)  # Two fresh three-query source snapshots.
            self.assertGreater(warm['benchmark']['queryCache']['hits'],50)
            self.assertEqual(warm['benchmark']['queryCache']['misses'],0)
            self.assertEqual(warm['benchmark']['queryCache']['bypassed'],0)
            self.assertEqual(cold['benchmark']['metricProductCache']['misses'],1)
            self.assertEqual(warm['benchmark']['metricProductCache'],dict(hits=1,misses=0,bypassed=0,discarded=0))
            def retained_metric_rows(build):
                with sqlite3.connect(state/'serving/builds'/(build['buildId']+'.sqlite')) as db:
                    tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'metric_suite_%'")]
                    return {table: db.execute('SELECT * FROM '+table+' ORDER BY 1,2').fetchall() for table in tables}
            self.assertEqual(retained_metric_rows(cold),retained_metric_rows(warm))
            for build in (cold,warm):
                self.assertTrue(build['metricSuite']['buildingBlocksRoundTrip'])
                self.assertEqual({p['metricId'] for p in build['metricReferencePopulations']},
                    {'paq-2','paq-a','recovery-quality','paq-2.1'})
                self.assertTrue(all(not p['populationComplete'] for p in build['metricReferencePopulations']))
            # Both releases are verified before their first reader. Publishing
            # another build cannot evict an in-flight older reader's receipt.
            with patch.object(MODULE._reader,'hash_database_stream',side_effect=AssertionError('must be preverified')):
                for build in (cold,warm):
                    database = Path(build['databasePath'])
                    cache_path = MODULE._reader.database_verification_cache_path(state/'serving',build['databaseSha256'])
                    self.assertEqual(MODULE._reader.verify_database(database,build['databaseSha256'],cache_path),
                        MODULE._reader.file_identity(database))
            self.assertEqual(cold['integrity'],warm['integrity'])
            self.assertEqual(cold['sourceCorpusIntegrity'],warm['sourceCorpusIntegrity'])
            self.assertTrue(warm['sourceCorpusIntegrity']['liveGraphStateRechecked'])
            self.assertEqual(json.loads((state/'serving/current.json').read_text())['buildId'],warm['buildId'])

    def test_repaired_schedule_enters_candidate_without_rewriting_batch_or_reacquiring(self):
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);make_promotion(state,'1',B966)
            batch_path=state/'pipeline/control/mlb-game/batches'/('a'*32+'.json')
            write_json(batch_path,dict(artifactType='baseballo-mlb-game-schedule-batch',contractVersion=1,
                batchId='a'*32,status='pending',createdAtUtc='2026-08-02T00:00:00Z',
                requestedStartDate='2026-08-01',requestedEndDate='2026-08-01',scheduleSha256='original',
                games=[dict(gamePk='1',gameType='R',officialDate='2026-08-01')],
                qualificationCoverage=dict(contractVersion=1,completeResponse=False,days={'2026-08-01':[]})))
            before=batch_path.read_bytes()
            raw=json.dumps(dict(totalGames=2,dates=[dict(date='2026-08-01',totalGames=2,games=[
                dict(gamePk=1,gameType='R',officialDate='2026-08-01',status=dict(abstractGameState='Final')),
                dict(gamePk=2,gameType='R',officialDate='2026-09-22',status=dict(abstractGameState='Final',detailedState='Postponed'))])])).encode()
            repaired=MODULE._schedule_qualification.refresh_incomplete_batches(state,fetch=lambda _:raw,
                now='2026-08-02T01:00:00Z')
            self.assertEqual(repaired['status'],'refreshed')
            def offline_sparql(_endpoint,query,_timeout):
                if '?rdfGameSet ?venue ?venueLabel' in query:return result([dimension('1')])
                if 'AS ?sourceCount' in query or 'AS ?indexCount' in query:return result([live_pair('1')])
                return result([])
            args=argparse.Namespace(state_root=state,endpoint='offline',timeout=1,max_games=None,no_promote=True)
            with patch.object(MODULE,'sparql',side_effect=offline_sparql),patch.object(
                    MODULE._schedule_qualification,'acquire',side_effect=AssertionError('SQL builder cannot acquire')):
                built=MODULE.build(args)
            with closing(sqlite3.connect(built['databasePath'])) as connection:
                text,digest=connection.execute('SELECT proof_json,proof_sha256 FROM metric_suite_schedule_coverage').fetchone()
                proof=json.loads(text)
                self.assertTrue(proof['completeResponse'])
                self.assertEqual(proof['provenanceSha256'],Path(repaired['path']).stem)
                self.assertEqual(digest,MODULE._metric_suite._hash(text))
                check=MODULE._metric_suite.selected_schedule_coverage(connection,
                    dict(gameSet='regular_season',startDate='2026-08-01',endDate='2026-08-01'),
                    ['https://w3id.org/baseball/graph/game/1'])
                self.assertTrue(check['complete']);self.assertEqual(check['expectedGames'],1)
            self.assertEqual(batch_path.read_bytes(),before)

    def test_failed_prepublication_verification_preserves_published_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, '1', B966)
            pointer = state/'serving/current.json'
            write_json(pointer, {'buildId':'prior'})
            before = pointer.read_bytes()
            def offline_sparql(_endpoint, query, _timeout):
                if '?rdfGameSet ?venue ?venueLabel' in query: return result([dimension('1')])
                if 'AS ?sourceCount' in query or 'AS ?indexCount' in query: return result([live_pair('1')])
                return result([])
            args = argparse.Namespace(state_root=state,endpoint='offline',timeout=1,max_games=None,no_promote=False)
            with patch.object(MODULE,'sparql',side_effect=offline_sparql), patch.object(
                    MODULE,'official_metadata',return_value={'1':{'gameSet':'regular_season'}}), patch.object(
                    MODULE._reader,'write_database_verification_cache',side_effect=OSError('receipt unavailable')):
                with self.assertRaisesRegex(OSError,'receipt unavailable'): MODULE.build(args)
            self.assertEqual(pointer.read_bytes(),before)

    def test_implementation_drift_aborts_candidate_and_preserves_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state=Path(temporary);make_promotion(state,'1',B966)
            pointer=state/'serving/current.json'
            write_json(pointer,{'buildId':'prior'})
            before=pointer.read_bytes()
            current=MODULE._metric_suite.fingerprint()
            drift=False
            def offline_sparql(_endpoint,query,_timeout):
                nonlocal drift
                if '?rdfGameSet ?venue ?venueLabel' in query:return result([dimension('1')])
                if 'AS ?sourceCount' in query or 'AS ?indexCount' in query:return result([live_pair('1')])
                drift=True
                return result([])
            args=argparse.Namespace(state_root=state,endpoint='offline',timeout=1,max_games=None,no_promote=False)
            with patch.object(MODULE,'sparql',side_effect=offline_sparql), patch.object(
                    MODULE,'official_metadata',return_value={'1':{'gameSet':'regular_season'}}), patch.object(
                    MODULE._metric_suite,'fingerprint',side_effect=lambda:'changed' if drift else current):
                with self.assertRaises(MODULE._build_guard.InputsChanged):MODULE.build(args)
            self.assertEqual(pointer.read_bytes(),before)
            self.assertEqual(list((state/'serving/builds').glob('*.sqlite')),[])
            progress=json.loads(next((state/'serving/builds').glob('*.progress.json')).read_text())
            self.assertEqual(progress['status'],'invalidated')
            self.assertIn('metric-suite',progress['changedInputs'])

    def test_build_fails_closed_without_game_set_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, "1", B966)
            def offline_sparql(_endpoint: str, query: str, _timeout: int) -> dict[str, object]:
                if "?rdfGameSet ?venue ?venueLabel" in query:
                    return result([dimension("1")])
                if "AS ?sourceCount" in query or "AS ?indexCount" in query:
                    return result([live_pair("1")])
                return result([])

            args = argparse.Namespace(
                state_root=state,
                endpoint="offline",
                timeout=1,
                max_games=None,
                no_promote=True,
            )
            with (
                patch.object(MODULE, "sparql", side_effect=offline_sparql),
                patch.object(MODULE, "official_metadata", return_value={}),
            ):
                with self.assertRaisesRegex(ValueError, "No supported persistent game-set provenance"):
                    MODULE.build(args)

    def test_build_uses_authoritative_rdf_game_set_when_compact_provenance_predates_it(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, "1", B966)
            def offline_sparql(_endpoint: str, query: str, _timeout: int) -> dict[str, object]:
                if "?rdfGameSet ?venue ?venueLabel" in query:
                    return result([dimension("1", "preseason")])
                if "AS ?sourceCount" in query or "AS ?indexCount" in query:
                    return result([live_pair("1")])
                return result([])

            args = argparse.Namespace(
                state_root=state,
                endpoint="offline",
                timeout=1,
                max_games=None,
                no_promote=True,
            )
            with (
                patch.object(MODULE, "sparql", side_effect=offline_sparql),
                patch.object(MODULE, "official_metadata", return_value={}),
            ):
                evidence = MODULE.build(args)

            self.assertEqual(evidence["status"], "validated")

    def test_second_live_snapshot_drift_preserves_existing_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            make_promotion(state, "1")
            pointer = state / "serving" / "current.json"
            write_json(pointer, {"artifactType": "prior-pointer", "buildId": "prior"})
            pointer_before = pointer.read_bytes()
            dimension_calls = 0

            def drifting_sparql(_endpoint: str, query: str, _timeout: int) -> dict[str, object]:
                nonlocal dimension_calls
                if "?rdfGameSet ?venue ?venueLabel" in query:
                    dimension_calls += 1
                    return result([dimension("1")]) if dimension_calls == 1 else result([])
                if "AS ?sourceCount" in query or "AS ?indexCount" in query:
                    return result([live_pair("1")])
                return result([])

            args = argparse.Namespace(
                state_root=state,
                endpoint="offline",
                timeout=1,
                max_games=None,
                no_promote=False,
            )
            with (
                patch.object(MODULE, "sparql", side_effect=drifting_sparql),
                patch.object(
                    MODULE,
                    "official_metadata",
                    return_value={"1": {"gameSet": "regular_season"}},
                ),
            ):
                with self.assertRaisesRegex(ValueError, "no authoritative game dimension"):
                    MODULE.build(args)

            self.assertEqual(dimension_calls, 2)
            self.assertEqual(pointer.read_bytes(), pointer_before)


if __name__ == "__main__":
    unittest.main()
