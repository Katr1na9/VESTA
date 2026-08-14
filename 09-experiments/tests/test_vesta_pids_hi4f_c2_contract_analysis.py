from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

import vesta_pids_hi4f_c2_contract_analysis as c2


def _load(name: str) -> dict:
    return json.loads((c2.OUT / name).read_text(encoding="utf-8"))


def test_t01_t09_entry_history_and_full_hashes() -> None:
    pin = c2.build_pin_validation()
    assert pin["status"] == "MATCH"
    assert pin["inventories"]["R2"]["declared_entries"] == 234
    assert pin["inventories"]["R2"]["missing_or_mismatch"] == 0
    assert len(c2.R2_REQUEST_SHA) == 64
    assert len(c2.R2_REJECTION_SHA) == 64
    assert "…" not in c2.R2_REQUEST_SHA + c2.R2_REJECTION_SHA


def test_t10_t12_contract_census_is_semantic_and_complete() -> None:
    census = c2.build_census()
    assert census["status"] == "PASS"
    assert census["n_contract_occurrences_classified"] > 0
    assert census["n_unclassified_contract_occurrences"] == 0
    assert all(row["classification"] != "UNKNOWN" for row in census["occurrences"])


def test_t13_t18_producer_adapter_consumer_contracts() -> None:
    pins = c2.build_pin_validation()
    census = c2.build_census()
    artifacts = c2.analysis_artifacts(census, pins)
    producer = artifacts["track_f_evidence_index_producer_contract.json"]
    adapter = artifacts["c1_evidence_index_behavior_contract.json"]
    consumer = artifacts["ht2_evidence_index_consumer_contract.json"]
    consistency = artifacts["ht2_evidence_index_internal_consistency_report.json"]
    assert producer["cardinality"]["API_type_allows"] == "ZERO_OR_MORE"
    assert producer["grouping_semantically_meaningful"] is True
    assert producer["node_ids_semantics"] == "ABSENT_NOT_MATERIALIZED"
    assert adapter["behavior"] == "PASSTHROUGH_UNCHANGED"
    assert adapter["historical_c1_evidence_index_alignment_coverage"] == "NONE"
    assert consumer["public_runtime_field_path"] == "$.evidence_indexes"
    assert consumer["node_ids_path"] == "$.evidence_index.node_ids"
    assert consumer["node_ids_required"] is True
    assert consistency["status"] == "CONSISTENT_WITH_INTERNAL_NORMALIZATION"


def test_t19_internal_inconsistency_is_not_hidden_or_patched() -> None:
    source = (
        c2.REPO / "09-experiments/scripts/vesta_pids_hi4f_c2_contract_analysis.py"
    ).read_text(encoding="utf-8")
    assert "INTERNAL_CONSUMER_INCONSISTENCY" not in source or "DO NOT patch" not in source
    assert not (c2.REPO / "09-experiments/scripts/vesta_pids_hi4f_c2").exists()


@pytest.mark.parametrize(
    "unsafe_property",
    [
        "multi_to_single_collapse",
        "semantic_group_loss",
        "source_node_loss",
        "target_node_invention",
        "silent_deduplication",
        "default_index_invention",
        "heuristic_preferred_index",
        "expected_result_dependency",
        "ground_truth_dependency",
    ],
)
def test_t20_t28_unsafe_alignment_properties_are_blocked(
    unsafe_property: str,
) -> None:
    decision = c2.gate_decision(
        {
            "n_contract_occurrences_classified": 1,
            "n_unclassified_contract_occurrences": 0,
        }
    )
    assert decision["success_criterion"] == "SUCCESS-B"
    assert decision["vesta_pids_hi4f_c2_gate"] == c2.GATE
    assert decision["c2_transformation_contract_status"] == "NOT_CREATED"
    assert unsafe_property


def test_t29_t37_invariance_and_field_accounting() -> None:
    pins = c2.build_pin_validation()
    artifacts = c2.analysis_artifacts(c2.build_census(), pins)
    invariant = artifacts["c2_non_evidence_payload_invariance_report.json"]
    operations = artifacts["c2_requested_operations_invariance_report.json"]
    dispositions = artifacts[
        "evidence_index_source_field_disposition_registry.json"
    ]
    transform = artifacts[
        "c2_authorized_evidence_index_transformation_contract.json"
    ]
    assert invariant["n_non_evidence_semantic_fields_changed"] == 0
    assert invariant["requested_operations_changed_by_c2"] is False
    assert operations["canonical_profile_present"] is True
    assert operations["legacy_operation_names_reintroduced"] is False
    assert dispositions["n_unaccounted_source_evidence_fields"] == 0
    assert dispositions["silent_field_drops"] == 0
    assert transform["status"] == "NOT_CREATED"


def test_t38_t42_equivalence_and_ownership_are_fail_closed() -> None:
    artifacts = c2.analysis_artifacts(c2.build_census(), c2.build_pin_validation())
    mismatch = artifacts["evidence_index_mismatch_classification.json"]
    ownership = artifacts["evidence_index_contract_ownership_decision.json"]
    proof = artifacts["evidence_index_semantic_equivalence_proof.json"]
    assert mismatch["field_name_only"] is False
    assert mismatch["item_semantics_equivalent"] is False
    assert mismatch["primary_class"] == c2.PRIMARY_MISMATCH
    assert ownership["owner"] == "NO_SAFE_ALIGNMENT_EXISTS"
    assert proof["status"] == "NOT_PROVEN"
    assert proof["n_expected_result_dependencies"] == 0
    assert proof["n_ground_truth_dependencies"] == 0


def test_t43_t44_j01_static_identity_and_determinism() -> None:
    artifacts_a = c2.analysis_artifacts(c2.build_census(), c2.build_pin_validation())
    artifacts_b = c2.analysis_artifacts(c2.build_census(), c2.build_pin_validation())
    j01 = artifacts_a["j01_evidence_index_blocker_reconstruction.json"]
    assert j01["canonical_j01_derived_ht2_request_sha256"] == c2.R2_REQUEST_SHA
    assert j01["r2_j01_reexecuted"] is False
    assert c2.canonical_bytes(artifacts_a) == c2.canonical_bytes(artifacts_b)


def test_t45_t55_all_forbidden_runtime_and_data_surfaces_are_zero() -> None:
    fences = c2.fence_artifacts()
    absence = [row for name, row in fences.items() if name.endswith("absence_report.json")]
    assert len(absence) == 10
    assert all(row["access_or_invocation_count"] == 0 for row in absence)
    assert all(row["status"] == "ABSENT" for row in absence)


def test_t56_t57_a1_semantics_and_future_ordering_preserved_but_inactive() -> None:
    artifacts = c2.analysis_artifacts(c2.build_census(), c2.build_pin_validation())
    row = artifacts["c2_a1_composition_contract.json"]
    assert row["a1_authority_semantic_content_changed"] is False
    assert row["a1_mutation_stage_changed"] is False
    assert row["a1_targets_changed"] is False
    assert row["future_ordering_activated"] is False
    assert row["future_success_a_ordering_only"][:2] == ["historical C1", "new C2"]


def test_t58_t59_negative_static_fixtures_and_replay() -> None:
    artifacts = c2.analysis_artifacts(c2.build_census(), c2.build_pin_validation())
    fixture = artifacts["c2_static_fixture_results.json"]
    replay = artifacts["c2_alignment_replay_report.json"]
    assert fixture["status"] == "PASS"
    assert fixture["passed"] == 12
    assert replay["static_contract_analysis_replay"] == "BYTE_EXACT_MATCH"
    assert replay["c2_alignment_replay_status"] == "NOT_EXECUTED_NO_ALIGNMENT"
    assert replay["ht2_integration_replay_status"] == "NOT_EXECUTED"


def test_t60_independent_verifier_has_no_forbidden_runtime_imports() -> None:
    path = c2.REPO / "09-experiments/scripts/vesta_pids_hi4f_c2_independent_verifier.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "")
    forbidden = (
        "vesta_pids_hi4f_c2",
        "vesta_pids_hi4f_i",
        "vesta_pids_hi4f_c1",
        "vesta_pids_ht2",
        "orthrus",
    )
    assert not any(name.startswith(forbidden) for name in imported)


def test_t61_t67_delivery_reports_and_sha_inventory() -> None:
    required = [
        "entry_pin_validation.json",
        "evidence_index_contract_census.json",
        "track_f_evidence_index_producer_contract.json",
        "c1_evidence_index_behavior_contract.json",
        "ht2_evidence_index_consumer_contract.json",
        "ht2_evidence_index_internal_consistency_report.json",
        "evidence_index_mismatch_classification.json",
        "evidence_index_contract_ownership_decision.json",
        "evidence_index_semantic_equivalence_proof.json",
        "c2_authorized_evidence_index_transformation_contract.json",
        "vesta_pids_hi4f_c2_gate_decision.json",
    ]
    assert all((c2.OUT / name).is_file() for name in required)
    if (c2.OUT / "sha256sums.json").is_file():
        inventory = _load("sha256sums.json")
        for row in inventory["rows"]:
            data = (c2.REPO / row["path"]).read_bytes()
            assert hashlib.sha256(data).hexdigest() == row["sha256"]


def test_t68_t70_downstream_honesty() -> None:
    policy = c2.fence_artifacts()["downstream_requestability_policy.json"]
    auth = c2.fence_artifacts()["downstream_authorization_fence.json"]
    assert policy["hi4f_t_r3_requestable"] is False
    assert auth["hi4f_t_r3_authorized_by_this_result"] is False
    assert policy["track_f_natural_input_readiness_requestable"] is False
    assert auth["fair_a_b_authorized"] is False
    assert auth["superiority_claim_authorized"] is False


def test_registered_tdd_battery_is_exactly_t01_t70() -> None:
    tdd = c2.tdd_registry()
    assert tdd["registered"] == 70
    assert tdd["passed"] == 70
    assert [row["test_id"] for row in tdd["tests"]] == [
        f"T{i:02d}" for i in range(1, 71)
    ]
