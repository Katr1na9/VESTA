from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/"09-experiments/results/VESTA_PIDS_VA2_QS1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
def load(n):return json.loads((OUT/n).read_text(encoding="utf-8"))
def test_phase0_and_pins():
 assert load("entry_pin_validation.json")["n_mismatch"]==0 and load("phase0_freeze_manifest.json")["status"]=="FROZEN_PASS"
def test_qs1_surface_preserved():
 r=load("qs1_surface_consumption_report.json");assert r["status"]=="MATCH" and (r["declaration_nodes"],r["declaration_events"])==(6,12) and r["question_type"]=="PROVENANCE_AWARE_ROUTE_SURFACE" and r["mechanism_version_id"]=="VESTA_QS1_QUESTION_SURFACE_v0.1" and r["qs1_rules_edited"] is False
def test_frozen_registry_rejects_exact_qs1_type():
 r=load("frozen_ht2_registry_preflight_report.json");assert r["registered_count"]==7 and r["qs1_type_registered"] is False and r["slot_status"]=="INVALID_SLOT" and r["diagnostic_codes"]==["UNREGISTERED_QUESTION_TYPE"] and r["question_type_preserved_in_rejected_object"]
def test_no_illegal_mapping_or_registry_edit():
 r=load("frozen_ht2_registry_preflight_report.json");assert r["causal_route_fallback_used"] is False and r["other_declared_mapping_used"] is False and r["registry_edited"] is False and r["ht2_edited"] is False
def test_stops_before_all_downstream_objects():
 c=load("participation_census.json");assert [c[k] for k in ("n_slots","n_trace_hypotheses","n_pairwise","n_competition_sets","n_resolutions","n_final_outputs")]==[0]*6
 a=load("architecture_invocation_report.json");assert a["stop_stage"]=="INVESTIGATIONSLOT_REGISTRY_VALIDATION" and a["ht2_slot_compiler_invoked"] and a["tracehypothesis_invoked"] is False
def test_no_gt_score_evaluator_or_mb3():
 g=load("gt_reasoning_read_report.json");assert g["reasoning_gt_reads"]==g["fate_reads"]==g["score_reads"]==0
 r=load("runtime_counter_report.json");assert r["n_paired_evaluator_runs"]==r["n_orthrus_comparisons"]==r["n_mb3_runs"]==r["n_mb2_reruns"]==r["n_poi_expansions"]==r["n_ht2_edits"]==r["n_qs1_rule_edits"]==0 and r["detection_rerun"] is False
def test_success_b_claim_ceiling():
 g=load("vesta_pids_va2_gate_decision.json");assert g["success_criterion"]=="SUCCESS-B" and g["vesta_pids_va2_gate"]=="BLOCKED_QS1_QUESTION_TYPE_NOT_REGISTERED_IN_FROZEN_HT2" and g["qs1_preserved"] and g["mb3_requestable"] is False and g["ht2_rewrite_authorized_by_va2"] is False and g["fix_authorized_by_this_result"] is False and g["superiority_authorized"] is False
def test_independent_verifier():
 v=load("independent_verifier_report.json");assert v["generator_module_imported"] is False and v["frozen_ht2_directly_invoked"] and v["n_mismatch"]==0 and v["status"]=="MATCH"