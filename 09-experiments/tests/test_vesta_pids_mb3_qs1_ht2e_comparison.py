from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "09-experiments/scripts"
OUT = ROOT / "09-experiments/results/VESTA_PIDS_MB3_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA2R_v0.1"
MB2 = ROOT / "09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
VA2R = ROOT / "09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def result(name: str):
    return load(OUT / name)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def module():
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("vesta_pids_mb3_test_module", SCRIPTS / "vesta_pids_mb3.py")
    assert spec and spec.loader
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def require_runtime(name: str):
    if not (OUT / name).is_file():
        pytest.skip(f"MB3 runtime artifact not materialized yet: {name}")


def test_phase0_is_outcome_blind_and_all_pins_match():
    pins = result("entry_pin_validation.json")
    manifest = result("phase0_freeze_manifest.json")
    ledger = result("evaluator_invocation_ledger.json")
    assert pins["n_pins"] == 53 and pins["n_mismatch"] == 0 and pins["status"] == "MATCH"
    assert manifest["status"] == "FROZEN_PASS"
    assert manifest["scores_visible"] is False and manifest["gt_loaded"] is False
    if not (OUT / "paired_downstream_comparison_table.json").exists():
        assert ledger["paired_runtime_invocations"] == 0


def test_arm_source_decision_is_exclusive_and_frozen():
    source = result("arm_source_decision.json")
    assert source["frozen_before_scores"] is True
    assert source["arm_n_source"] == "MB2_ARM_N_CONSUMED" and source["arm_n_fallback"] == "NONE"
    assert source["arm_v_source"] == "VA2R_CONSUMED"
    assert "VA1_CONSUMED" in source["forbidden_arm_v"]
    assert "CAUSAL_ROUTE_LAUNDERED_OUTPUT" in source["forbidden_arm_v"]


def test_arm_v_builder_is_deterministic_exact_identity_and_four_partition():
    mb3 = module()
    first, second = mb3.build_arm_v(ROOT), mb3.build_arm_v(ROOT)
    assert mb3.canonical_bytes(first) == mb3.canonical_bytes(second)
    assert first["arm_seal"] == second["arm_seal"]
    assert first["binding_sha256"] == mb3.BINDING_SHA
    assert first["scientific_source"] == "VA2R_CONSUMED"
    assert set(first["partitions"]) == set(mb3.PARTITIONS)
    for row in first["partitions"].values():
        assert row["question_type"] == mb3.QTYPE
        assert row["mechanism_version_id"] == mb3.MECHANISM
        assert row["activation_stack_id"] == mb3.STACK_ID
        assert len(row["selected_subgraph"]["nodes"]) == 2
        assert len(row["selected_subgraph"]["edges"]) == 1


def test_va2r_identity_or_participation_mutation_fails_closed():
    mb3 = module()
    activation = load(VA2R / "activation_run_a.json")
    activation["question_type"] = "CAUSAL_ROUTE"
    with pytest.raises(SystemExit, match="BLOCKED_ARM_V_NOT_EXACT_QS1_HT2E"):
        mb3._validate_va2r(activation)
    activation = load(VA2R / "activation_run_a.json")
    activation["participation"]["n_final_outputs"] = 3
    with pytest.raises(SystemExit, match="BLOCKED_ARM_V_PARTICIPATION_MISMATCH"):
        mb3._validate_va2r(activation)


def test_arm_n_is_byte_identical_to_pinned_mb2_source():
    require_runtime("arm_n_output.json")
    assert (OUT / "arm_n_output.json").read_bytes() == (MB2 / "arm_n_output.json").read_bytes()
    assert digest(OUT / "arm_n_output.json") == "f87686064820dffd479cb8653cbfd3640dfba364ac0e6e3195db62d3527da44c"
    attestation = result("arm_n_source_attestation.json")
    assert attestation["fallback"] == "NONE" and attestation["mechanism_reexecuted"] is False


def test_arm_v_dual_generation_and_pre_evaluator_seal_match():
    require_runtime("pre_evaluator_arm_seal_report.json")
    dual = result("arm_v_dual_generation_report.json")
    pre = result("pre_evaluator_arm_seal_report.json")
    assert dual["status"] == "MATCH" and dual["byte_identical"] is True
    assert dual["generation_a_sha256"] == dual["generation_b_sha256"]
    assert pre["both_arm_seals_present_before_evaluator"] is True
    assert pre["score_artifacts_present"] is False and pre["evaluator_runtime_invocations"] == 0
    assert pre["arm_n_output_sha256"] == digest(OUT / "arm_n_output.json")
    assert pre["arm_v_output_sha256"] == digest(OUT / "arm_v_output.json")


def test_evaluator_is_one_shot_and_edge_nulls_are_not_zero_imputed():
    require_runtime("paired_downstream_comparison_table.json")
    ledger = result("evaluator_invocation_ledger.json")
    table = result("paired_downstream_comparison_table.json")
    assert ledger["paired_runtime_invocations"] == 1 and ledger["completed"] is True
    assert ledger["status"] == "COMPLETE_NO_REENTRY"
    assert table["zero_imputation"] is False and table["superiority_authorized"] is False
    for arm in ("track_n", "track_o"):
        metric = table[arm]["attack_edge_precision_recall"]
        assert metric["precision"] is None and metric["recall"] is None
        assert metric["status"] == "UNDEFINED_EMPTY_TRUTH" and metric["zero_imputed"] is False


def test_independent_verifier_does_not_import_generator_or_call_evaluator():
    source = (SCRIPTS / "vesta_pids_mb3_independent_verifier.py").read_text(encoding="utf-8")
    assert "import vesta_pids_mb3" not in source
    assert "evaluate_paired_arms(" not in source
    require_runtime("independent_verifier_report.json")
    report = result("independent_verifier_report.json")
    assert report["frozen_evaluator_called"] is False
    assert report["n_mismatch"] == 0 and report["status"] == "MATCH"


def test_exact_va2r_identity_and_participation_are_retained():
    require_runtime("arm_v_identity_attestation.json")
    row = result("arm_v_identity_attestation.json")
    assert row["question_type"] == "PROVENANCE_AWARE_ROUTE_SURFACE"
    assert row["mechanism_version_id"] == "VESTA_QS1_QUESTION_SURFACE_v0.1"
    assert row["activation_stack_id"] == "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
    assert row["exact_identity_preserved"] is True and row["identity_laundering"] is False
    assert row["historical_ht2_v01_activation"] is False
    assert row["natural_path_direct_dependency_only"] is False
    assert row["participation"] == {
        "n_slots": 4, "n_trace_hypotheses": 12, "n_pairwise": 13,
        "n_competition_sets": 4, "n_resolutions": 4, "n_final_outputs": 4,
    }


def test_historical_mb2_is_reference_only_and_not_a_live_arm():
    require_runtime("mb2_historical_va1_reference_table.json")
    row = result("mb2_historical_va1_reference_table.json")
    assert row["live_evaluator_arm"] is False and row["reevaluated_under_mb3"] is False
    assert row["historical_va1_arm_v"]["attack_node_precision_recall"]["precision"] == 0.0
    assert row["historical_va1_arm_v"]["attack_node_precision_recall"]["recall"] == 0.0


def test_claim_ceiling_and_forbidden_counters_hold():
    require_runtime("claim_ceiling_register.json")
    claim = result("claim_ceiling_register.json")
    counters = result("runtime_counter_report.json")
    assert claim["superiority_authorized"] is False and claim["fix_authorized_by_this_result"] is False
    assert claim["undefined_edge_metrics_zero_imputed"] is False
    assert counters["paired_evaluator_runtime_invocations"] == 1
    assert all(counters[key] == 0 for key in (
        "detection_reruns", "poi_expansions", "qs1_or_qr1_edits",
        "va2r_reactivations_for_tuning", "extra_evaluator_invocations"))


def test_stage_gates_and_preservation_close_success_a_without_superiority():
    require_runtime("vesta_pids_mb3_gate_decision.json")
    gate = result("vesta_pids_mb3_gate_decision.json")
    stages = result("stage_gate_report.json")
    preservation = result("historical_preservation_closeout.json")
    assert gate["success_criterion"] == "SUCCESS-A"
    assert gate["vesta_pids_mb3_gate"] == "PASS_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_SEALED"
    assert gate["superiority_authorized"] is False
    assert stages["n_pass"] == stages["n_total"] == 9 and stages["status"] == "PASS"
    assert preservation["status"] == "PASS" and preservation["track_f_changed"] is False
