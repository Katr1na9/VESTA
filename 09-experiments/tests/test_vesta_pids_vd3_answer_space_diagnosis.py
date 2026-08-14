from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "09-experiments/scripts"
OUT = ROOT / "09-experiments/results/VESTA_PIDS_VD3_MB3_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSIS_v0.1"


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def load_jsonl(name: str):
    return [json.loads(line) for line in (OUT / name).read_text(encoding="utf-8").splitlines() if line]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def entry_a_module():
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("vd3_entry_a_test", SCRIPTS / "vesta_pids_vd3_gt_blind.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_phase0_pins_and_outcome_blind_contract_pass():
    pins = load("entry_pin_validation.json")
    phase0 = load("phase0_freeze_manifest.json")
    plan = load("answer_audit_plan.json")
    assert pins["n_pins"] == 84 and pins["n_mismatch"] == 0 and pins["status"] == "MATCH"
    assert phase0["status"] == "FROZEN_PASS"
    assert plan["answer_node_definition"].endswith("route_node_ids")
    assert plan["rule3"]["h_subset_or_equal_d"] is True and plan["rule3"]["broader_allowed"] is False


def test_declaration_census_is_six_nodes_twelve_events():
    row = load("declaration_node_census.json")
    assert row["n_unique_declaration_nodes"] == 6
    assert row["n_unique_declaration_events"] == 12
    assert set(row["per_partition"]) == {"graph_6", "graph_11", "graph_12", "graph_13"}
    assert row["gt_read"] is False and row["aggregate_vs_va2r_embedded"] == "MATCH"


def test_hypothesis_answers_use_canonical_route_nodes_and_are_narrow():
    rows = load_jsonl("hypothesis_answer_object_table.jsonl")
    assert len(rows) == 12
    assert all(row["completeness"] == "COMPLETE" for row in rows)
    assert all(row["answer_shape"] == "SOURCE_PLUS_FOCAL" for row in rows)
    assert all(row["answer_nodes_subset_declaration_surface"] is True for row in rows)
    assert all(row["answer_vs_identity_lineage"] == "MATCH" and row["gt_read"] is False for row in rows)


def test_pairwise_and_competition_only_permute_route_event_choice():
    pairwise = load("pairwise_effect_on_answer_nodes_report.json")
    competition = load("competition_set_answer_space_report.json")
    assert pairwise["n_pairwise"] == 13 and pairwise["pairwise_objects_emit_new_nodes"] is False
    assert competition["n_competition_sets"] == 4
    assert competition["all_competition_member_node_sets_equal"] is True
    assert all(row["coverage_effect"] == "NODE_EQUIVALENT_ROUTE_EVENT_CHOICE_ONLY" for row in competition["rows"])


def test_resolution_and_projection_lineage_match_sealed_outputs():
    winners = load("resolution_winner_answer_report.json")
    projection = load("final_projection_node_event_census.json")
    assert winners["n_resolutions"] == 4
    assert projection["n_final_projections"] == 4
    assert projection["n_unique_final_projection_nodes"] == 6
    assert projection["n_unique_final_projection_events"] == 4
    assert all(row["va2r_vs_mb3"] == "MATCH" for row in projection["rows"])


def test_stage_sets_are_equal_but_answer_semantics_remain_source_focal():
    row = load("declaration_vs_answer_vs_projection_delta.json")
    assert row["cardinalities"] == {"D": 6, "H": 6, "R": 6, "C": 6, "W": 6, "P": 6}
    assert row["relations"]["H_equals_D"] is True
    assert all(not values for values in row["lost_nodes"].values())
    assert row["owner_questions"]["Q3"]["answer"] == "ONLY_ROUTE_EVENT_CHOICE"
    assert row["owner_questions"]["Q4"]["answer"] == "SOURCE_FOCAL_CONSTRAINED"
    assert row["q1_q5_answered"] is True


def test_rule3_accepts_h_equals_d_and_retains_precedence():
    module = entry_a_module()
    nodes = {"a", "b"}
    value = module._classification(nodes, nodes, nodes, nodes, {"SOURCE_PLUS_FOCAL"}, True)
    assert value["primary"] == "EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED"
    assert value["first_stage"] == "HYPOTHESIS_CONSTRUCTION"
    collapsed = module._classification(nodes, nodes, {"a"}, {"a"}, {"SOURCE_PLUS_FOCAL"}, True)
    assert collapsed["primary"] == "ANSWER_SPACE_WIDENED_BUT_RESOLUTION_COLLAPSED_TO_NARROW_WINNER"


def test_classification_and_secondary_label_are_sealed_gt_blind():
    row = load("vd3_bottleneck_classification.json")
    assert row["bottleneck_classification"] == "EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED"
    assert row["first_stage_where_declaration_nodes_cease_to_be_emittable_answers"] == "HYPOTHESIS_CONSTRUCTION"
    assert row["secondary_classifications"] == ["COMPETITION_ONLY_PERMUTES_EQUIVALENT_NARROW_ROUTES"]
    assert row["gt_read"] is False
    assert row["prospective_answer_or_projection_design_wo_requestable"] is True


def test_entry_a_dual_generation_and_all_sealed_hashes_match():
    seal = load("gt_blind_funnel_classification_seal_manifest.json")
    assert seal["dual_generation"] == "MATCH" and seal["n_artifacts"] == 9
    assert seal["gt_read"] is False and seal["entry_a_reentry_allowed"] is False
    for row in seal["rows"]:
        assert row["sha256"] == row["generation_a_sha256"] == row["generation_b_sha256"]
        assert digest(OUT / row["path"]) == row["sha256"]


def test_overlay_starts_after_seal_and_does_not_mutate_classification():
    pre = load("overlay_input_seal_verification.json")
    post = load("post_overlay_seal_preservation.json")
    report = load("gt_overlay_why_zero_hit_report.json")
    rows = load_jsonl("gt_overlay_declaration_answer_projection_table.jsonl")
    assert pre["n_mismatch"] == 0 and pre["status"] == "MATCH"
    assert post["n_mismatch"] == 0 and post["status"] == "MATCH"
    assert len(rows) == 6 and all(row["in_diagnostic_gt_node_set"] is False for row in rows)
    assert report["n_gt_nodes"] == 72 and report["n_final_projection_gt_hits"] == 0
    assert report["classification_revised_by_overlay"] is False
    assert report["answer_or_projection_rules_rewritten"] is False


def test_independent_verifier_replays_without_importing_generators():
    source = (SCRIPTS / "vesta_pids_vd3_independent_verifier.py").read_text(encoding="utf-8")
    assert "import vesta_pids_vd3_gt_blind" not in source
    assert "import vesta_pids_vd3_gt_overlay" not in source
    report = load("independent_verifier_report.json")
    assert report["entry_a_imported"] is False and report["entry_b_imported"] is False
    assert report["evaluator_invoked"] is False
    assert report["n_checks"] == report["n_match"] == 55 and report["n_mismatch"] == 0


def test_forbidden_counters_claim_ceiling_and_stage_gates():
    counters = load("runtime_counter_report.json")
    claim = load("claim_ceiling_register.json")
    gate = load("vesta_pids_vd3_gate_decision.json")
    stages = load("stage_gate_report.json")
    assert all(counters[key] == 0 for key in (
        "surface_expansions", "ht2e_or_cardinality_edits", "mb3_reruns",
        "answer_rule_rewrites", "evaluator_invocations"))
    assert counters["detection_rerun"] is False
    assert claim["fix_authorized_by_this_result"] is False and claim["superiority_authorized"] is False
    assert gate["success_criterion"] == "SUCCESS-A"
    assert gate["vesta_pids_vd3_gate"] == "PASS_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSED"
    assert stages["n_pass"] == stages["n_total"] == 9 and stages["status"] == "PASS"
