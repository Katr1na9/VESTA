from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1"


def read(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_cut_and_freeze_are_proven():
    assert read("phase0_freeze_manifest.json")["status"] == "FROZEN"
    census = read("orthrus_reconstruction_entry_object_census.json")
    assert census["cut_id"] == "ORTHRUS_ATTACK_RECONSTRUCTION_ENTRY"
    assert census["cut_proof"]["cut_uniquely_identified"] is True
    assert census["tracing_main_invoked"] is False


def test_classification_is_complete_and_gt_is_excluded():
    table = read("per_object_classification_table.json")
    by_id = {row["object_id"]: row for row in table["rows"]}
    assert table["n_unclassified"] == 0
    assert by_id["DET_SCORE"]["included_in_common_surface"] is True
    assert by_id["DET_Y_HAT"]["included_in_common_surface"] is True
    assert by_id["DET_Y_TRUE"]["class"] == "GT_EVALUATOR"
    assert by_id["DET_Y_TRUE"]["included_in_common_surface"] is False
    assert by_id["DET_TW_WITH_MAX_LOSS"]["included_in_common_surface"] is False
    assert all(not row["included_in_common_surface"] for row in table["rows"] if row["class"] in {"GT_EVALUATOR", "FORBIDDEN_TO_VESTA_REASONING"})


def test_semantic_mapping_is_lossless_and_bijective():
    proof = read("semantic_equivalence_proof.json")
    assert proof["mapping_total"] and proof["mapping_injective"] and proof["mapping_surjective"]
    assert proof["node_id_round_trip"] and proof["semantic_set_equality"]
    coverage = read("coverage_report.json")
    assert coverage["orthrus_input_coverage_pct"] == 100.0
    assert coverage["vesta_input_coverage_pct"] == 100.0
    delta = read("information_gain_loss_report.json")
    assert delta["information_gain"] == delta["information_loss"] == 0


def test_leakage_and_runtime_fences():
    leakage = read("gt_leakage_report.json")
    assert leakage["gt_leakage"] == 0
    assert not leakage["y_true_in_vesta_reasoning"]
    blind = read("outcome_blind_attestation.json")
    assert blind["n_orthrus_reconstruction_reruns"] == 0
    assert blind["n_track_o_downstream_runtime_invocations"] == 0
    assert blind["n_evaluator_paired_runtime_invocations"] == 0
