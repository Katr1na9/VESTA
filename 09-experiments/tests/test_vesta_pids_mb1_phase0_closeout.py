from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1"


def read(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_mu1_consumed_without_mutation():
    row = read("mu1_consume_attestation.json")
    assert row["surface_id_match"] is True
    assert row["upstream_evidence_object_count"] == 16
    assert row["mu1_surface_mutated"] is False


def test_identity_joinability_fails_closed():
    row = read("identity_joinability_audit.json")
    assert row["mu1_contains_canonical_entity_uuid"] is False
    assert row["nb1_requires_canonical_entity_uuid"] is True
    assert row["arm_output_joinable_from_mu1_surface_only"] is False
    assert row["blocker"] == "BLOCKED_ARM_OUTPUT_NOT_JOINABLE_FROM_MU1_SURFACE"


def test_no_semantic_coercion_or_scope_expansion():
    row = read("identity_joinability_audit.json")
    assert row["heuristic_join_allowed"] is False
    assert row["index_id_as_uuid_would_be_silent_semantic_coercion"] is True
    assert row["database_uuid_map_would_expand_mu1_surface"] is True
    assert row["raw_tar_uuid_would_expand_mu1_surface"] is True


def test_all_runtime_counters_remain_zero():
    row = read("runtime_absence_report.json")
    assert row["detection_rerun"] is False
    assert row["n_orthrus_reconstruction_from_mu1"] == 0
    assert row["n_vesta_downstream_from_mu1"] == 0
    assert row["n_evaluator_paired_runtime_invocations"] == 0
    assert row["experiment_b_comparison_executed"] is False
    assert row["np4_results_pth_used_as_arm_n"] is False
    assert row["historical_to1_score_reused"] is False
