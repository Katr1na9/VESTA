from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_VD2_MB2_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTION_DIAGNOSIS_v0.1"


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_phase0_pins_inventory_and_freeze_before_overlay():
    assert load("entry_pin_validation.json")["n_mismatch"] == 0
    assert load("phase0_freeze_manifest.json")["status"] == "FROZEN_PASS"
    assert load("intermediate_inventory.json")["available_objects"] == {
        "slots": 4, "hypotheses": 12, "relations": 13,
        "competition_sets": 4, "resolved_hypotheses": 4, "projected_outputs": 4}
    assert load("outcome_blind_attribution_plan.json")["gt_overlay_counts_used_to_define_plan"] is False


def test_full_architecture_funnel_is_complete_and_loss_is_at_b():
    funnel = load("full_architecture_stage_funnel_counts.json")
    assert funnel["counts"] == {"A": 68, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0, "G": 0}
    assert funnel["n_gt_nodes_classified"] == 72
    loss = load("first_irreversible_loss_stage_report.json")
    assert loss["first_irreversible_loss_stage"] == "B"
    assert loss["dominant_volume_loss_stage"] == "B"


def test_vd1_reachable_gt8_never_reenter_hypotheses():
    report = load("reachable_gt8_reentry_report.json")
    assert report["n_vd1_reachable_gt"] == 8
    assert report["n_entered_hypothesis"] == 0
    assert report["n_entered_competition_set"] == 0
    assert report["n_won_resolution"] == 0
    assert report["n_in_final_projection"] == 0


def test_object_censuses_and_final_projection_reconcile():
    assert load("trace_hypothesis_census.json")["n_objects"] == 12
    assert load("pairwise_relation_census.json")["n_relations"] == 13
    assert load("natural_competition_set_census.json")["n_sets"] == 4
    assert load("uncertainty_resolution_census.json")["n_decisions"] == 4
    final = load("final_projection_gt_overlap_report.json")
    assert final["status"] == "RECONCILED" and final["true_positive"] == 0


def test_dd_vs_full_delta_changes_three_partitions_without_gt_gain():
    delta = load("dd_vs_full_output_delta_report.json")
    assert delta["changed_partitions"] == ["graph_6", "graph_12", "graph_13"]
    assert delta["any_changed_partition_increased_gt_overlap"] is False
    assert delta["hypothesis_competition_objects_only_on_full_path"] is True


def test_no_retune_and_claim_ceiling():
    fence = load("no_retune_attestation.json")
    assert fence["arm_v_retune_edits"] == fence["poi_expansions"] == fence["mb2_comparison_reruns"] == 0
    gate = load("vesta_pids_vd2_gate_decision.json")
    assert gate["algorithm_changed"] is False
    assert gate["superiority_authorized"] is False
    assert gate["fix_authorized_by_this_result"] is False


def test_independent_verifier_matches():
    verifier = load("independent_verifier_report.json")
    assert verifier["generator_module_imported"] is False
    assert verifier["diagnostic_module_imported"] is False
    assert verifier["third_replay"] is True
    assert verifier["n_mismatch"] == 0 and verifier["status"] == "MATCH"
