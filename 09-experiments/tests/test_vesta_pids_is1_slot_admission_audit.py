from __future__ import annotations
import json
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_IS1_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_MECHANISM_AUDIT_v0.1"
def load(name): return json.loads((OUT / name).read_text(encoding="utf-8"))
def test_phase0_is_frozen_before_overlay_and_pins_match():
    assert load("entry_pin_validation.json")["n_mismatch"] == 0
    assert load("phase0_freeze_manifest.json")["status"] == "FROZEN_PASS"
    assert load("outcome_blind_attestation.json")["diagnostic_overlay_executed"] is False
def test_sealed_slot_inventory_and_gt_blind_predicate_spec():
    inventory = load("slot_object_inventory.json")
    assert inventory["n_sealed_slots"] == 4 and inventory["question_types"] == ["CAUSAL_ROUTE"] and inventory["cardinalities"] == ["AT_MOST_ONE"]
    spec = load("slot_admission_predicate_spec.json")
    assert spec["status"] == "RECOVERED_GT_BLIND" and spec["gt_inputs"] == []
def test_membership_replay_matches_and_separates_surfaces():
    replay, surface = load("slot_membership_replay_report.json"), load("per_partition_slot_surface_table.json")
    assert replay["n_slots_replayed"] == replay["n_slots_match"] == 4 and replay["admission_predicate_replay_match"] and replay["gt_read"] is False
    assert (surface["aggregate_slot_declaration_nodes"], surface["aggregate_candidate_support_nodes"], surface["aggregate_candidate_support_events"]) == (3, 6, 12)
def test_overlay_classifies_all_72_and_explains_gt8():
    rows = [json.loads(line) for line in (OUT / "gt_overlay_slot_exclusion_table.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len({r["canonical_entity_uuid"] for r in rows}) == 72
    assert Counter(r["exclusion_clause"] for r in rows) == Counter({"EXCLUDED_NOT_IN_MU1_BOUND_GRAPH": 4, "EXCLUDED_NOT_INCIDENT_TO_ANY_FIXED_POI_ADJACENT_EDGE": 60, "EXCLUDED_POI_ADJACENT_BUT_OUTSIDE_SELECTED_FOCAL_RETAINED_EDGE_SUPPORT": 8})
    gt8 = load("vd1_reachable_gt8_slot_exclusion_report.json"); assert gt8["n_nodes"] == 8 and gt8["all_explained"]
def test_classification_answers_owner_questions():
    r = load("slot_narrowness_classification.json")
    assert r["primary"] == "SEMANTIC_CONSEQUENCE_OF_CURRENT_QUESTION" and r["implementation_divergence_found"] is False
    assert r["Q3_whether_causal_route_at_most_one_is_inherently_narrow"]["answer"] == "mixed"
    assert r["Q4_narrowness_is_implementation_vs_question_semantics"]["answer"] == "SEMANTIC"
    assert r["Q5_whether_a_broader_surface_can_be_derived_GT_blind"]["answer"] == "requestable_only"
def test_no_rewrite_retune_or_detection_rerun():
    r = load("runtime_counter_report.json")
    assert r["status"] == "PASS" and r["n_slot_membership_rewrites"] == r["n_poi_expansions"] == 0
    assert r["n_ht2_or_cardinality_edits"] == r["n_mb2_comparison_reruns"] == r["n_hypothesis_generator_edits"] == 0 and r["detection_rerun"] is False
def test_gate_and_independent_third_replay_match():
    gate, verifier = load("vesta_pids_is1_gate_decision.json"), load("independent_verifier_report.json")
    assert gate["success_criterion"] == "SUCCESS-A" and gate["vesta_pids_is1_gate"] == "PASS_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_AUDITED"
    assert verifier["generator_module_imported"] is False and verifier["third_replay"] is True and verifier["n_mismatch"] == 0 and verifier["status"] == "MATCH"