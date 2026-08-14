from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_phase0_and_sources_are_outcome_blind_and_eligible():
    assert load("entry_pin_validation.json")["n_mismatch"] == 0
    assert load("phase0_freeze_manifest.json")["status"] == "FROZEN_PASS"
    source = load("arm_source_decision.json")
    assert source["decision_before_mb2_scores"] is True
    assert (source["arm_n_source"], source["arm_v_source"]) == ("MB1R_CONSUMED", "VA1_CONSUMED")
    assert source["mb1r_arm_v_consumption"] == "FORBIDDEN"


def test_full_architecture_participation_not_direct_dependency():
    row = load("arm_v_participation_reaffirmation.json")
    assert row["hypothesis_objects_created"] is True and row["n_hypothesis_objects"] == 12
    assert row["pairwise_classification_invoked"] is True and row["n_pairwise"] == 13
    assert row["ht2_invoked"] is True
    assert row["natural_competition_logic_invoked"] is True and row["n_formed_competition_sets"] == 4
    assert row["uncertainty_resolution_invoked"] is True and row["n_resolved"] == 4
    assert row["natural_path_direct_dependency_only"] is False
    assert row["arm_v_is_mb1r_direct_dependency"] is False


def test_both_seals_precede_join_and_no_zero_imputation():
    assert load("arm_n_output_seal.json")["status"] == "SEALED"
    assert load("arm_v_output_seal.json")["status"] == "SEALED"
    assert load("joined_output_seal.json")["both_arm_seals_present_before_join"] is True
    table = load("paired_downstream_comparison_table.json")
    assert table["zero_imputation"] is False
    assert table["track_n"]["attack_edge_precision_recall"]["precision"] is None
    assert table["track_o"]["attack_edge_precision_recall"]["precision"] is None


def test_gt_and_tuning_fences_hold():
    assert load("arm_n_gt_consumption_census.json")["reasoning_gt_reads"] == 0
    assert load("arm_v_gt_consumption_census.json")["reasoning_gt_reads"] == 0
    fence = load("anti_leakage_fence.json")
    assert fence["vd1_fate_used_as_feature_or_label"] is False
    assert fence["mb1r_scores_used_for_tuning"] is False
    assert fence["poi_radius_expanded_to_chase_gt"] is False


def test_independent_third_replay_matches():
    report = load("independent_verifier_report.json")
    assert report["generator_module_imported"] is False
    assert report["mb1r_comparison_module_imported"] is False
    assert report["third_replay"] is True
    assert report["n_mismatch"] == 0 and report["status"] == "MATCH"


def test_claim_ceiling_and_historical_preservation():
    table = load("paired_downstream_comparison_table.json")
    assert table["superiority_authorized"] is False
    preservation = load("va1_mb1r_vd1_preservation.json")
    assert preservation["historical_bytes_rewritten"] is False
    assert all(preservation[key] is True for key in (
        "va1_preserved", "mb1r_preserved", "vd1_preserved", "mu1_preserved",
        "mu1r_preserved", "ht1_preserved", "ht2_preserved", "nv3_preserved", "nb1_preserved"))
