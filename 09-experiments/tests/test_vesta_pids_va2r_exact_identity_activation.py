from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1"
QTYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def run():
    return load("activation_run_a.json")


def test_phase0_and_pins():
    pins = load("entry_pin_validation.json")
    freeze = load("phase0_freeze_manifest.json")
    assert pins["status"] == "MATCH" and pins["n_mismatch"] == 0 and pins["n_pins"] == 19
    assert freeze["status"] == "FROZEN_PASS" and freeze["runtime_outputs_present_at_freeze"] is False


def test_dual_generation_is_byte_identical():
    assert (OUT / "activation_run_a.json").read_bytes() == (OUT / "activation_run_b.json").read_bytes()


def test_qs1_surface_is_sealed_6_12():
    surface = run()["qs1_surface"]
    assert surface["status"] == "MATCH"
    assert (surface["declaration_nodes"], surface["declaration_events"]) == (6, 12)
    assert len(surface["declaration_node_uuids"]) == 6 and len(surface["declaration_event_uuids"]) == 12


def test_ht2e_only_stack_selection():
    value = run()
    assert value["activation_stack_id"] == "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
    assert value["activation_implementation_version"] == "vesta.pids.ht2e.v0.1"
    assert value["historical_ht2_v01_activation"] is False
    assert value["historical_stack_id"] == "VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1"


def test_expected_participation_counts():
    assert run()["participation"] == {"n_slots": 4, "n_trace_hypotheses": 12, "n_pairwise": 13,
        "n_competition_sets": 4, "n_resolutions": 4, "n_final_outputs": 4}


def test_exact_identity_retained_on_all_objects():
    value = run()
    objects = []
    for partition in value["partitions"].values():
        objects += [partition["compiled_slot"]] + partition["hypotheses"] + partition["competition_sets"]
    objects += list(value["projected_outputs"].values())
    assert objects and all(obj["question_type"] == QTYPE for obj in objects)
    assert value["invocation"]["exact_identity_preserved_through_path"]


def test_hypotheses_pairwise_and_competition_are_complete():
    for partition in run()["partitions"].values():
        assert all(h["completeness_status"] == "COMPLETE" for h in partition["hypotheses"])
        assert all(relation["primary_relation"] == "COMPETING_EXCLUSIVE" for relation in partition["relations"])
        assert len(partition["competition_sets"]) == 1
        assert partition["competition_sets"][0]["formation_status"] == "FORMED"


def test_resolution_policy_is_deterministic_va1_policy():
    for partition in run()["partitions"].values():
        member_ids = set(partition["competition_sets"][0]["member_hypothesis_ids"])
        members = [h for h in partition["hypotheses"] if h["hypothesis_id"] in member_ids]
        expected = min(members, key=lambda h: (h["ordered_trace_steps"][0]["timestamp_or_interval"], h["canonical_hypothesis_hash"]))
        assert partition["resolved_hypothesis_id"] == expected["hypothesis_id"]


def test_mu1r_projection_is_post_resolution():
    value = run()
    assert value["fences"]["mu1r_loaded_after_all_resolutions"]
    assert all(row["projection_stage"] == "POST_HT2E_RESOLUTION" for row in value["projected_outputs"].values())
    assert all(row["resolved_hypothesis_id"] == value["partitions"][partition]["resolved_hypothesis_id"]
               for partition, row in value["projected_outputs"].items())


def test_historical_ht2_rejects_same_slots():
    contrast = run()["historical_rejection_contrast"]
    assert len(contrast) == 4
    assert all(row["slot_status"] == "INVALID_SLOT" and row["diagnostic_codes"] == ["UNREGISTERED_QUESTION_TYPE"] for row in contrast)


def test_full_invocation_and_no_direct_dependency_shortcut():
    invocation = run()["invocation"]
    required = ("qs1_mechanism_actually_invoked", "ht2e_actually_invoked", "evidencegraph_invoked",
        "investigationslot_invoked", "tracehypothesis_invoked", "pairwise_invoked", "competition_invoked",
        "resolution_invoked", "final_projection_invoked", "exact_identity_preserved_through_path")
    assert all(invocation[key] for key in required)
    assert invocation["historical_ht2_v01_activation"] is False
    assert invocation["natural_path_direct_dependency_only"] is False


def test_forbidden_paths_and_independent_verifier():
    fences = run()["fences"]
    zero_or_false = ("identity_laundering", "causal_route_fallback", "other_declared_mapping", "reasoning_gt_reads",
        "fate_reads", "score_tuning_reads", "paired_evaluator_executed", "mb3_executed",
        "orthrus_comparison_executed", "poi_expansions", "detection_rerun", "qs1_rules_edited",
        "qr1_rules_edited", "at_most_one_rewritten")
    assert all(fences[key] in (0, False) for key in zero_or_false)
    verifier = load("independent_verifier_report.json")
    assert verifier["status"] == "MATCH" and verifier["n_match"] == verifier["n_checks"] == 34
    assert verifier["generator_module_imported"] is False
