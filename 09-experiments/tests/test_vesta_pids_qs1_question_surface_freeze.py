from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/"09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1"
def load(n):return json.loads((OUT/n).read_text(encoding="utf-8"))
def test_phase0_pins_and_gt_blind_fence():
 assert load("entry_pin_validation.json")["n_mismatch"]==0 and load("phase0_freeze_manifest.json")["status"]=="FROZEN_PASS"
 b=load("outcome_blind_attestation.json");assert b["gt_read"] is False and b["fate_read"] is False and b["gt_characterization_omitted"] is True
def test_three_families_and_gt_blind_selection():
 f=load("candidate_family_specs.json");assert f["n_candidate_families"]==3 and f["gt_features"]==[]
 d=load("selected_family_decision.json");assert d["selected_family"]=="FAMILY_PROVENANCE_AWARE_ROUTE_SURFACE" and d["gt_read"] is False and d["fate_table_used"] is False and d["scores_used"] is False
def test_version_and_question_type_are_aligned():
 c=load("qs1_question_semantics_charter.json");s=load("qs1_slot_admission_predicate_spec.json")
 assert c["mechanism_version_id"]==s["mechanism_version_id"]=="VESTA_QS1_QUESTION_SURFACE_v0.1"
 assert c["question_type"]==s["question_type"]=="PROVENANCE_AWARE_ROUTE_SURFACE"
def test_at_most_one_is_preserved_without_reality_uniqueness():
 a=load("qs1_cardinality_authority.json");assert a["answer_cardinality"]=="AT_MOST_ONE" and a["rewritten"] is False and a["reality_uniqueness_claimed"] is False
def test_materialized_surface_hits_exact_fail_closed_metric():
 c=load("qs1_aggregate_surface_census.json");assert (c["declaration_nodes"],c["declaration_events"],c["support_nodes"],c["support_events"])==(6,12,6,12) and c["expected_6_12_match"]
 t=load("qs1_per_partition_slot_surface_table.json");assert t["graph_pins_match"]==333 and t["gt_read"] is False
def test_replay_and_va1_delta_are_structural_only():
 r=load("qs1_membership_replay_report.json");assert r["status"]=="MATCH" and r["n_raw_edge_selection_match"]==4 and r["gt_read"] is False
 d=load("qs1_vs_va1_surface_delta.json");assert (d["delta_nodes"],d["delta_events"])==(3,12) and d["broader_than_va1_declaration_by_sealed_metric"] and d["focal_selection_changed"] is False and d["retained_edge_universe_changed"] is False
def test_no_downstream_or_historical_mutation_and_no_gt_overlay():
 r=load("runtime_counter_report.json");assert r["n_va1_slot_rewrites"]==r["n_mb2_reruns"]==r["n_downstream_hypothesis_activations"]==r["n_matched_input_comparisons"]==r["n_ht2_edits"]==r["n_poi_radius_gt_chase"]==0 and r["detection_rerun"] is False
 g=load("gt_characterization_status.json");assert g["gt_characterization_executed"] is False and g["gt_characterization_omitted"] is True
def test_gate_and_independent_verifier():
 g=load("vesta_pids_qs1_gate_decision.json");assert g["success_criterion"]=="SUCCESS-A" and g["vesta_pids_qs1_gate"]=="PASS_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FROZEN" and g["historical_va1_slot_fixed"] is False and g["superiority_authorized"] is False
 v=load("independent_verifier_report.json");assert v["generator_module_imported"] is False and v["third_raw_graph_replay"] and v["n_mismatch"]==0 and v["status"]=="MATCH"