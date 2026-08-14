from __future__ import annotations

import ast
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest


REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "09-experiments/scripts"
sys.path.insert(0, str(SCRIPTS))

import vesta_pids_as1 as as1


OUT = REPO / as1.RESULT_REL
QS1 = REPO / as1.QS1_REL


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_phase0_is_frozen_before_materialization():
    manifest = load("phase0_freeze_manifest.json")
    assert manifest["phase0_status"] == "FROZEN_PASS"
    assert manifest["answer_materialization_started_at_freeze"] is False
    assert manifest["results_observed_before_freeze"] is False


def test_phase0_core_hashes_match():
    manifest = load("phase0_freeze_manifest.json")
    for row in manifest["core_phase0_artifacts"]:
        assert hashlib.sha256((OUT / row["path"]).read_bytes()).hexdigest() == row["sha256"]


def test_direct_and_transitive_pins_match():
    pins = load("entry_pin_validation.json")
    assert (pins["n_direct_match"], pins["n_direct_mismatch"]) == (7, 0)
    assert (pins["transitive"]["accepted_rows_match"], pins["transitive"]["accepted_rows_mismatch"]) == (84, 0)


def test_exactly_three_families_and_selected_family():
    families = load("candidate_family_specs.json")
    assert families["n_candidate_families"] == 3
    assert [row["family_id"] for row in families["families"]] == [
        "FAMILY_VA2R_SOURCE_PLUS_FOCAL_ROUTE_ENDPOINTS",
        "FAMILY_ROUTE_INTERNAL_PROVENANCE_PARTICIPANTS",
        as1.SELECTED_FAMILY,
    ]
    assert load("selected_family_decision.json")["selected_family"] == as1.SELECTED_FAMILY


def test_selection_is_gt_fate_and_score_blind():
    decision = load("selected_family_decision.json")
    assert decision["gt_read"] is False
    assert decision["fate_table_used"] is False
    assert decision["mb3_scores_used"] is False
    assert load("candidate_family_specs.json")["gt_features"] == []


def test_materialized_partition_relation_counts():
    table = load("as1_per_partition_answer_space_table.json")
    assert {row["partition"]: row["n_answer_relations"] for row in table["rows"]} == as1.EXPECTED_RELATIONS


def test_aggregate_counts_are_6_12_12_20():
    census = load("as1_aggregate_answer_space_census.json")
    assert [census["answer_nodes"], census["answer_events"], census["answer_relation_instances"], census["typed_answer_atoms"]] == [6, 12, 12, 20]


def test_relation_order_is_canonical():
    answers = [json.loads(line) for line in (OUT / "as1_answer_objects.jsonl").read_text(encoding="utf-8").splitlines()]
    for answer in answers:
        observed = [(r["timestamp_nanos"], r["event_uuid"], r["graph_sha256"]) for r in answer["ordered_relations"]]
        assert observed == sorted(observed)


def test_answer_hashes_recompute():
    answers = [json.loads(line) for line in (OUT / "as1_answer_objects.jsonl").read_text(encoding="utf-8").splitlines()]
    for answer in answers:
        expected = answer.pop("canonical_answer_sha256")
        assert hashlib.sha256(as1.canonical_bytes(answer)).hexdigest() == expected


def test_projection_retains_full_semantic_payload():
    projection = load("as1_final_projection_outputs.json")
    assert projection["projection_count"] == 4
    for output in projection["outputs"].values():
        assert output["participants"]
        assert output["ordered_relations"]
        assert output["scope_and_lineage"]
        assert output["canonical_answer_sha256"]


def test_typed_atom_metric_is_proper_superset():
    delta = load("as1_vs_va2r_answer_space_delta.json")
    key = lambda atom: json.dumps(atom, sort_keys=True, separators=(",", ":"))
    baseline = set(map(key, delta["baseline_endpoint_atoms"]))
    prospective = set(map(key, delta["as1_typed_answer_atoms"]))
    assert baseline < prospective
    assert len(prospective - baseline) == 12
    assert delta["broader_than_va2r_source_plus_focal_by_sealed_metric"] is True


def test_at_most_one_is_unchanged():
    authority = load("as1_cardinality_authority.json")
    assert authority["cardinality"] == "AT_MOST_ONE"
    assert authority["at_most_one_rewritten"] is False


def test_gt_characterization_is_omitted():
    status = load("gt_characterization_status.json")
    assert status["gt_characterization_executed"] is False
    assert status["gt_read"] is False


def test_dual_generation_matches_all_core_artifacts():
    report = load("dual_generation_report.json")
    assert report["n_match"] == len(as1.CORE_ARTIFACTS) == 15
    assert report["n_mismatch"] == 0
    assert all(row["status"] == "MATCH" for row in report["core_artifacts"])


def test_generator_is_byte_deterministic(tmp_path: Path):
    a, b = tmp_path / "a", tmp_path / "b"
    as1.generate(REPO, a, OUT)
    as1.generate(REPO, b, OUT)
    for name in as1.CORE_ARTIFACTS:
        assert (a / name).read_bytes() == (b / name).read_bytes()


def test_membership_rejects_event_outside_declared_scope():
    table = json.loads((QS1 / "qs1_per_partition_slot_surface_table.json").read_text(encoding="utf-8"))
    row = copy.deepcopy(table["rows"][0])
    row["provenance_records"][0]["event_uuid"] = "00000000-0000-0000-0000-000000000000"
    with pytest.raises(SystemExit, match="EVENT_MEMBERSHIP_MISMATCH"):
        as1.validate_row(row)


def test_membership_rejects_cardinality_drift():
    table = json.loads((QS1 / "qs1_per_partition_slot_surface_table.json").read_text(encoding="utf-8"))
    row = copy.deepcopy(table["rows"][0])
    row["answer_cardinality"] = "MULTI_ALLOWED"
    with pytest.raises(SystemExit, match="CARDINALITY_DRIFT"):
        as1.validate_row(row)


def test_independent_verifier_source_does_not_import_generator():
    path = SCRIPTS / "vesta_pids_as1_independent_verifier.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
    assert "vesta_pids_as1" not in imported


def test_independent_verifier_fresh_process_matches():
    command = [sys.executable, str(SCRIPTS / "vesta_pids_as1_independent_verifier.py"), "--repo", str(REPO), "--out", str(OUT)]
    completed = subprocess.run(command, cwd=REPO, capture_output=True, text=True, check=False)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    report = load("independent_verifier_report.json")
    assert report["status"] == "MATCH"
    assert report["generator_module_imported"] is False


def test_no_forbidden_runtime_is_declared():
    counters = load("runtime_counter_report.json")
    assert counters["n_va3_activations"] == 0
    assert counters["n_mb4_comparisons"] == 0
    assert counters["n_evaluator_runs"] == 0
    assert counters["n_ht2e_competition_runs"] == 0
    assert counters["n_historical_mutations"] == 0


def test_claim_ceiling_forbids_fix_and_superiority():
    claims = load("claim_ceiling_register.json")
    assert claims["superiority_authorized"] is False
    assert claims["fix_authorized_by_this_result"] is False
    assert claims["historical_va2r_answer_fixed"] is False
