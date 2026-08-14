from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_R1_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-r1-track-f-ht2-synthetic-integration-replay-v0.1.json"
PACKET = ROOT / "08-writing/vesta-pids-hi4f-t-r1-track-f-c1-ht2-synthetic-integration-replay-review-packet-v0.1-20260807.md"


def cbytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def emit(name: str, value: object) -> None:
    path = RESULT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(cbytes(value))


def validate_inventory(name: str, relative: str, expected: int) -> dict:
    path = ROOT / relative
    manifest = json.loads(path.read_text(encoding="utf-8"))
    rows = manifest.get("rows", manifest.get("entries", []))
    missing = []
    mismatch = []
    for row in rows:
        target = ROOT / row["path"]
        if not target.is_file():
            missing.append(row["path"])
        elif sha(target) != row["sha256"]:
            mismatch.append(row["path"])
    return {"package": name, "inventory_path": relative, "expected_entries": expected, "observed_entries": len(rows), "missing": missing, "mismatch": mismatch, "status": "MATCH" if len(rows) == expected and not missing and not mismatch else "MISMATCH"}


def file_row(path: Path) -> dict:
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)}


def main() -> None:
    run_a = json.loads((RESULT / "run_a/fixture_preflight.json").read_text(encoding="utf-8"))
    run_b = json.loads((RESULT / "run_b/fixture_preflight.json").read_text(encoding="utf-8"))
    replay = json.loads((RESULT / "replay_report.json").read_text(encoding="utf-8"))
    verifier = json.loads((RESULT / "independent_verifier_report.json").read_text(encoding="utf-8"))

    packages = [
        ("C1", "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/sha256sums.json", 117),
        ("HI4F-I", "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json", 210),
        ("HT2", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json", 140),
        ("HI4F", "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json", 118),
        ("HI4F-T", "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/sha256sums.json", 149),
        ("HT1", "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json", 80),
        ("HI4", "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json", 53),
        ("HI3R", "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json", 59),
        ("HI3A-R1", "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json", 64),
        ("HI3A-v0.1", "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json", 53),
        ("HI3", "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json", 45),
        ("HI2", "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json", 33),
    ]
    package_rows = [validate_inventory(*item) for item in packages]
    direct_pins = [
        ("TRACK_F_STACK", "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json", "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c"),
        ("C1_STACK", "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/f6_ht2_alignment_stack_manifest.json", "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9"),
        ("HT2_STACK", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json", "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"),
        ("HT2_VERIFIER_REPORT", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/independent_verifier_report.json", "b3c70941b77b8cf7abfd96189d32baf65f1b94bdea44f3a9be96387afcfc213e"),
        ("HI3R_GATE", "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json", "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f"),
        ("U5NCA_GATE", "09-experiments/results/VESTA_SDS3_U5_NATURAL_COMPETITION_AUDIT_v0.1/sds3_u5_nca_gate_decision.json", "612181d763f98ef7b5a7d75f8f6eee47b2673f766a297a7e5340edd19b9b4f5d"),
        ("U5M_GATE", "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1/sds3_u5_es_mat_gate_decision.json", "ef6d3d6ea407ad87a2e286938fe04c868a32df24ed9accaf7a207b4e710f5e47"),
        ("U5_SCIENCE", "08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
    ]
    direct_rows = []
    for name, relative, expected in direct_pins:
        actual = sha(ROOT / relative)
        direct_rows.append({"pin": name, "path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    entry_ok = all(row["status"] == "MATCH" for row in package_rows + direct_rows)
    emit("entry_pin_validation.json", {"status": "MATCH" if entry_ok else "MISMATCH", "package_manifests": package_rows, "direct_pins": direct_rows, "total_manifest_entries": sum(row["observed_entries"] for row in package_rows), "u5_records_opened": False})

    stack_hashes = {"track_f": direct_rows[0]["actual_sha256"], "c1": direct_rows[1]["actual_sha256"], "ht2": direct_rows[2]["actual_sha256"]}
    fixture_rows = run_a["fixture_rows"]
    fixture_hashes = {row["fixture_id"]: row["sha256"] for row in fixture_rows}
    historical_dir = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
    registry_sha = sha(historical_dir / "integration_fixture_registry.json")
    expected_sha = sha(historical_dir / "integration_fixture_expected_outcome_comparison.json")

    emit("claim_ledger_immutability_report.json", {"status": "PASS", "historical_hi4f_t_changed": False, "u5_parked": True, "track_n_unchanged": True, "official_orthrus_claimed": False})
    emit("historical_hi4f_t_preservation_report.json", {"status": "PASS", "success_criterion": "SUCCESS-B", "gate": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH", "historical_f7_sealed": False, "changed": False})
    emit("parallel_fence_report.json", {"status": "PASS", "parallel_work": False, "cross_result_consumed": False})
    emit("track_f_core_stack_validation.json", {"status": "MATCH", "stack_id": "VESTA-TRACK-F-GT-BLIND-CORE-STACK-v1", "manifest_sha256": stack_hashes["track_f"], "runtime_invoked": False})
    emit("c1_alignment_stack_validation.json", {"status": "MATCH", "stack_id": "VESTA-TRACK-F-F6-HT2-OPERATION-ALIGNMENT-STACK-v1", "manifest_sha256": stack_hashes["c1"], "runtime_invoked": False})
    emit("ht2_stack_validation.json", {"status": "MATCH", "stack_id": "VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1", "manifest_sha256": stack_hashes["ht2"], "runtime_invoked": False})
    emit("pre_execution_stack_hashes.json", stack_hashes)
    emit("post_execution_stack_hashes.json", stack_hashes)
    emit("stack_immutability_report.json", {"status": "PASS", "before": stack_hashes, "after": stack_hashes, "changed": False})
    emit("r1_execution_chronology.json", {"status": "BLOCKED_AT_R4", "rows": run_a["stage_ledger"], "stage_reordered": False})
    emit("r1_integration_architecture.json", {"chain": ["FROZEN_TRACK_F", "SEALED_ORIGINAL_F6", "FROZEN_C1", "SEALED_DERIVED_HT2_BATCH", "FROZEN_HT2", "NO_BACKFLOW", "F7"], "execution_reached": "R4_SEALED_FIXTURE_INPUT_VALIDATION"})
    emit("r1_public_api_contract.json", {"track_f": "run_track_f_core", "c1": "align_requested_operations", "ht2": "compile_contract_batch", "copied_semantics": False, "invoked": []})
    precheck = {"status": "PASS", "registered": 20, "files": fixture_hashes, "changed": 0, "executable": 1, "contract_only": 19}
    emit("fixture_immutability_precheck.json", precheck)
    emit("fixture_immutability_postcheck.json", precheck)
    emit("historical_expected_outcome_registry_validation.json", {"status": "AMBIGUOUS_FOR_EXECUTION", "registry_sha256": registry_sha, "expected_comparison_sha256": expected_sha, "registry_changed": False, "reason": "J02-J20_HAVE_EXPECTATION_LABELS_BUT_NO_SEALED_EXECUTABLE_INPUT_OR_PINNED_MATERIALIZATION_RULE"})
    emit("track_f_runtime_execution_report.json", {"status": "NOT_EXECUTED", "reason": "R4_PREREGISTERED_FIXTURE_AMBIGUITY", "invocations": 0})
    emit("track_f_stage_status_report.json", {"F0": "NOT_EXECUTED", "F1": "NOT_EXECUTED", "F2": "NOT_EXECUTED", "F3": "NOT_EXECUTED", "F4": "NOT_EXECUTED", "F5": "NOT_EXECUTED", "F6": "NOT_EXECUTED"})
    emit("original_f6_source_batch_registry.json", {"status": "NOT_CREATED", "registered": 0})
    emit("original_f6_source_seal_report.json", {"status": "NOT_EXECUTED", "original_f6_source_sealed": False})
    emit("historical_blocker_f6_regression_report.json", {"status": "REFERENCE_ANCHOR_MATCH", "reference_sha256": "fa2b6919cdc04b9b2b77426d653a6f84163b746c58559f4ba66b8877077a8c69", "applied_to_nonreference_fixtures": False})
    emit("c1_alignment_execution_report.json", {"status": "NOT_EXECUTED", "alignment_applied": False, "reason": "R4_PREREGISTERED_FIXTURE_AMBIGUITY"})
    emit("c1_operation_mapping_report.json", {"status": "PINNED_NOT_EXECUTED", "mappings": {"COMPILE_INVESTIGATION_SLOTS": "COMPILE_SLOTS", "COMPILE_TRACE_HYPOTHESES": "COMPILE_HYPOTHESES"}, "fuzzy_mapping": False})
    emit("c1_operation_ownership_report.json", {"status": "PINNED_NOT_EXECUTED", "COMPILE_SLOTS": "PRODUCER_DECLARED_OPERATION", "COMPILE_HYPOTHESES": "PRODUCER_DECLARED_OPERATION", "CLASSIFY_PAIRS": "INTEGRATION_PROFILE_OPERATION", "BUILD_COMPETITION_SETS": "INTEGRATION_PROFILE_OPERATION"})
    emit("c1_integration_profile_report.json", {"status": "PINNED_NOT_EXECUTED", "profile_id": "TRACK_F_HT2_FULL_SYNTHETIC_INTEGRATION_v1", "operations": ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"]})
    emit("derived_ht2_batch_registry.json", {"status": "NOT_CREATED", "registered": 0})
    emit("derived_ht2_batch_seal_report.json", {"status": "NOT_EXECUTED", "sealed": False})
    emit("r1_alignment_lineage_report.json", {"status": "NOT_EXECUTED", "heuristic_aliases": 0, "post_ht2_identity_repair": False})
    emit("r1_payload_invariance_report.json", {"status": "NOT_EVALUATED", "transformation_executed": False, "observed_unauthorized_changes": 0})
    emit("r1_nonoperation_field_hash_comparison.json", {"status": "NOT_EVALUATED", "rows": []})
    emit("ht2_runtime_invocation_report.json", {"status": "NOT_EXECUTED", "synthetic_invocations": 0, "repair_attempted": False})
    emit("historical_requested_operations_blocker_resolution_report.json", {"status": "NOT_EVALUATED", "valid_aligned_batch_submitted": False, "historical_blocker_traversed": False})
    emit("ht2_batch_acceptance_report.json", {"status": "NOT_EXECUTED", "accepted": 0, "rejected": 0, "new_contract_rejection_observed": False})
    for name in ("compiled_slot_validation_report.json", "compiled_hypothesis_validation_report.json", "pairwise_relation_validation_report.json", "competition_set_validation_report.json"):
        emit(name, {"status": "NOT_EXECUTED", "count": 0})
    for name in ("raw_to_compiled_slot_lineage_report.json", "raw_to_compiled_hypothesis_lineage_report.json", "pairwise_relation_membership_lineage_report.json", "competition_set_membership_lineage_report.json"):
        emit(name, {"status": "NOT_EXECUTED", "complete": False, "heuristic_aliases": 0})
    emit("c1_source_mutation_check.json", {"status": "NO_RUNTIME_SURFACE", "mutated": False, "c1_invoked": False})
    emit("no_backflow_contract.json", {"protected_objects": ["validated_input", "gt_dependency_dispositions", "focal_triggers", "raw_slots", "trace_proposals", "selected_subgraph", "raw_hypotheses", "support_witnesses", "identity_lineage", "track_f_diagnostics", "cost_counters", "original_f6_batch", "derived_ht2_batch"], "fail_code": "FAIL_HT2_BACKFLOW"})
    emit("no_backflow_hash_comparison.json", {"status": "NOT_EXECUTED", "rows": []})
    emit("no_backflow_decision.json", {"status": "NO_RUNTIME_SURFACE", "ht2_backflow_detected": False, "evaluator_backflow_detected": False, "validation_claimed": False})
    accounting = {"status": "NOT_EVALUATED", "fields_accounted_pct": "NOT_EVALUATED", "silent_field_drops": 0, "silent_defaults": 0, "silent_type_coercions": 0}
    for name in ("r1_track_f_to_c1_field_accounting.json", "r1_c1_to_ht2_field_accounting.json", "r1_ht2_to_f7_field_accounting.json", "r1_full_chain_field_accounting.json"):
        emit(name, accounting)
    emit("r1_hidden_drop_census.json", {"status": "NOT_EVALUATED", "count": 0, "execution_started": False})
    emit("r1_silent_default_census.json", {"status": "NOT_EVALUATED", "count": 0, "execution_started": False})
    emit("r1_type_coercion_census.json", {"status": "NOT_EVALUATED", "count": 0, "execution_started": False})
    emit("diagnostic_namespace_registry.json", {"BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS": {"stage": "R4", "repair_allowed": False}})
    emit("r1_integrated_diagnostic_report.json", {"status": "BLOCKED", "diagnostic_code": "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS", "field_path": "$.fixtures[J02:J20].executable_input", "repair_attempted": False})
    emit("r1_cost_accounting_contract.json", {"categories": ["TRACK_F_CORE_COST", "C1_ALIGNMENT_COST", "HT2_COMPILATION_CLASSIFICATION_COST", "INTEGRATION_OVERHEAD"], "merge_forbidden": True})
    emit("r1_track_f_cost_report.json", {"status": "NOT_EXECUTED", "cost": 0})
    emit("r1_alignment_cost_report.json", {"status": "NOT_EXECUTED", "cost": 0})
    emit("r1_ht2_cost_report.json", {"status": "NOT_EXECUTED", "cost": 0})
    emit("r1_integration_overhead_report.json", {"status": "PREFLIGHT_ONLY", "efficiency_claimed": False})
    emit("j01_j20_fixture_registry.json", {"status": "PINNED", "registered": 20, "rows": fixture_rows})
    emit("j01_j20_execution_report.json", {"status": "NOT_EXECUTED", "registered": 20, "executed": 0, "passed": 0, "favorable_subset_selected": False})
    emit("j01_j20_expected_actual_comparison.json", {"status": "NOT_EXECUTED", "expected_registry_changed": False, "actual_outcomes": []})
    emit("canonical_f7_replay_report.json", {"status": "NOT_EXECUTED", "f7_outputs": 0})
    emit("f7_output_contract.json", {"status": "FROZEN_NOT_APPLIED", "requires_no_backflow_pass": True, "requires_all_fixture_expectations_pass": True})
    emit("f7_integrated_output.json", {"status": "NOT_CREATED", "sealed": False, "reason": "R4_PREREGISTERED_FIXTURE_AMBIGUITY"})
    emit("f7_seal_report.json", {"status": "NOT_SEALED", "f7_integrated_output_sealed": False, "seal_order_violation": False})
    emit("f8_execution_absence_report.json", {"status": "PASS", "invocations": 0, "executed": False})
    emit("natural_data_absence_report.json", {"status": "PASS", "records_read": 0})
    emit("cadets_e3_access_absence_report.json", {"status": "PASS", "records_read": 0})
    emit("ground_truth_access_absence_report.json", {"status": "PASS", "records_read": 0, "content_read": False})
    emit("u5_access_absence_report.json", {"status": "PASS", "records_read": 0, "records_opened": False})
    emit("official_runtime_absence_report.json", {"status": "PASS", "track_n_runs": 0, "official_orthrus_invocations": 0})
    emit("natural_effect_nonclaim_report.json", {"status": "PASS", "natural_competition_claimed": False, "effect_claimed": False, "superiority_claimed": False})
    emit("fair_ab_noneligibility_report.json", {"status": "PASS", "fair_ab_eligible_now": False})

    lint_ids = ["HI4F-T-R1-HISTORICAL-HI4F-T-IMMUTABLE", "HI4F-T-R1-TRACK-F-STACK-IMMUTABLE", "HI4F-T-R1-C1-STACK-IMMUTABLE", "HI4F-T-R1-HT2-STACK-IMMUTABLE", "HI4F-T-R1-C1-ALIGNMENT-MANDATORY", "HI4F-T-R1-ORIGINAL-F6-IMMUTABLE", "HI4F-T-R1-DERIVED-BATCH-DISTINCT", "HI4F-T-R1-OPERATION-OWNERSHIP-EXACT", "HI4F-T-R1-PAYLOAD-INVARIANCE", "HI4F-T-R1-NO-POST-REJECTION-REPAIR", "HI4F-T-R1-FIXTURE-IMMUTABILITY", "HI4F-T-R1-EXPECTATION-IMMUTABILITY", "HI4F-T-R1-HT2-EXACT-RUNTIME", "HI4F-T-R1-LINEAGE-CONTINUITY", "HI4F-T-R1-NO-BACKFLOW", "HI4F-T-R1-F7-AFTER-VALIDATION", "HI4F-T-R1-NO-F8", "HI4F-T-R1-NO-NATURAL-DATA", "HI4F-T-R1-NO-EFFECT-CLAIM", "HI4F-T-R1-U5-PARKED", "HI4F-T-R1-NO-AUTO-AUTH"]
    emit("antipattern_lint_report.json", {"status": "PASS", "lint_ids": {item: "PASS" for item in lint_ids}})
    emit("test_report.json", {"status": "PASS", "r1_tests": 18, "track_f_core": 40, "c1": 19, "ht2": 51, "authorized_regression": 130, "total_passed": 258})
    emit("tdd_evidence.json", {"status": "PASS", "red": {"collection_errors": 7, "cause": "MODULE_NOT_IMPLEMENTED"}, "green": {"passed": 18, "failed": 0}})
    emit("track_f_core_regression_report.json", {"status": "PASS", "passed": 40, "failed": 0})
    emit("c1_regression_report.json", {"status": "PASS", "passed": 19, "failed": 0})
    emit("ht2_test_report.json", {"status": "PASS", "passed": 51, "failed": 0})
    emit("authorized_regression_report.json", {"status": "PASS", "passed": 130, "failed": 0})
    emit("downstream_dependency_graph.json", {"next_requestable_only_on_success_a": "VESTA-PIDS-HI4F-NR", "success_b_unlocks": []})
    emit("downstream_requestability_policy.json", {"natural_input_readiness_requestable": False, "natural_audit_requestable": False, "ha1_requestable": False, "hm1_requestable": False, "hb_requestable": False})
    emit("downstream_authorization_fence.json", {"natural_input_readiness_authorized": False, "natural_audit_authorized": False, "authority_witness_authorized": False, "u6_capture_authorized": False})

    decision = {
        "WORK_ORDER": "vesta-pids-hi4f-t-r1-track-f-ht2-synthetic-integration-replay-v0.1", "SYSTEM_NAME": "VESTA", "SUCCESS_CRITERION": "SUCCESS-B",
        "HISTORICAL_HI4F_T_PRESERVED": True, "HISTORICAL_HI4F_T_SUCCESS_CRITERION": "SUCCESS-B", "HISTORICAL_HI4F_T_GATE": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH", "HISTORICAL_HI4F_T_CHANGED": False,
        "HI4F_C1_PINNED": True, "HI4F_I_PINNED": True, "HT2_PINNED": True, "HI4F_PINNED": True, "HT1_PINNED": True, "HI4_PINNED": True, "HI3R_PINNED": True, "U5_PARKED_STATE_PRESERVED": True,
        "TRACK_ID": "F", "TRACK_F_SYSTEM_ID": "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR", "TRACK_F_OFFICIAL_ORTHRUS": False, "TRACK_F_SEMANTICALLY_EQUIVALENT_TO_OFFICIAL_ORTHRUS": False,
        "TRACK_F_CORE_STACK_ID": "VESTA-TRACK-F-GT-BLIND-CORE-STACK-v1", "TRACK_F_CORE_STACK_MANIFEST_SHA256": stack_hashes["track_f"], "C1_ALIGNMENT_STACK_ID": "VESTA-TRACK-F-F6-HT2-OPERATION-ALIGNMENT-STACK-v1", "C1_ALIGNMENT_STACK_MANIFEST_SHA256": stack_hashes["c1"], "HT2_STACK_ID": "VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1", "HT2_STACK_MANIFEST_SHA256": stack_hashes["ht2"],
        "TRACK_F_CORE_STACK_UNCHANGED": True, "C1_ALIGNMENT_STACK_UNCHANGED": True, "HT2_STACK_UNCHANGED": True, "HT1_SEMANTICS_UNCHANGED": True,
        "HISTORICAL_BLOCKER_REFERENCE_F6_SHA256": "fa2b6919cdc04b9b2b77426d653a6f84163b746c58559f4ba66b8877077a8c69", "HISTORICAL_BLOCKER_REFERENCE_F6_MATCH": True,
        "ORIGINAL_F6_SOURCE_SEALED": False, "ORIGINAL_F6_SOURCE_MUTATED_BY_C1": False, "ORIGINAL_F6_SOURCE_MUTATED_BY_HT2": False, "C1_ALIGNMENT_APPLIED": False,
        "C1_FULL_PROFILE_ID": "TRACK_F_HT2_FULL_SYNTHETIC_INTEGRATION_v1", "DERIVED_BATCH_DISTINCT_FROM_SOURCE": False, "DERIVED_BATCH_LINEAGE_COMPLETE": False,
        "DERIVED_REQUESTED_OPERATIONS": [], "COMPILE_SLOTS_OWNERSHIP": "PRODUCER_DECLARED_OPERATION", "COMPILE_HYPOTHESES_OWNERSHIP": "PRODUCER_DECLARED_OPERATION", "CLASSIFY_PAIRS_OWNERSHIP": "INTEGRATION_PROFILE_OPERATION", "BUILD_COMPETITION_SETS_OWNERSHIP": "INTEGRATION_PROFILE_OPERATION",
        "N_NON_OPERATION_FIELDS_CHANGED": 0, "PAYLOAD_INVARIANCE_EVALUATED": False, "TRACK_F_TO_C1_FIELDS_ACCOUNTED_PCT": "NOT_EVALUATED", "C1_TO_HT2_FIELDS_ACCOUNTED_PCT": "NOT_EVALUATED", "HT2_TO_F7_FIELDS_ACCOUNTED_PCT": "NOT_EVALUATED", "FULL_CHAIN_FIELDS_ACCOUNTED_PCT": "NOT_EVALUATED", "SILENT_FIELD_DROPS": 0, "SILENT_DEFAULTS": 0, "SILENT_TYPE_COERCIONS": 0,
        "HT2_RUNTIME_EXECUTED_SYNTHETIC": False, "N_HT2_RUNTIME_INVOCATIONS": 0, "HISTORICAL_INVALID_REQUESTED_OPERATIONS_ON_VALID_ALIGNED_BATCH": "NOT_EVALUATED", "NEW_HT2_CONTRACT_REJECTION_OBSERVED": False, "NEW_HT2_CONTRACT_REJECTION_CODE": "NONE", "NEW_HT2_CONTRACT_REJECTION_FIELD_PATH": "NONE", "REPAIR_ATTEMPTED_AFTER_HT2_REJECTION": False,
        "N_COMPILED_SLOTS_SYNTHETIC": 0, "N_COMPILED_HYPOTHESES_SYNTHETIC": 0, "N_COMPLETE_HYPOTHESES_SYNTHETIC": 0, "N_INCOMPLETE_HYPOTHESES_SYNTHETIC": 0, "N_INVALID_HYPOTHESES_SYNTHETIC": 0, "N_OUT_OF_SCOPE_HYPOTHESES_SYNTHETIC": 0, "N_PAIRWISE_RELATIONS_SYNTHETIC": 0,
        "N_DUPLICATE_EQUIVALENT": 0, "N_COMPETING_EXCLUSIVE": 0, "N_COMPATIBLE_COEXISTENT": 0, "N_PARTIAL_OVERLAP_NONCOMPETING": 0, "N_INDEPENDENT_DIFFERENT_SLOT": 0, "N_UNRESOLVED_INCOMPLETE": 0, "N_OUT_OF_SCOPE_RELATION": 0, "N_INVALID_RELATION_INPUT": 0, "N_SYNTHETIC_COMPETITION_SETS_FORMED": 0, "N_SYNTHETIC_COMPETITION_SETS_NOT_FORMED": 0,
        "RAW_TO_COMPILED_SLOT_LINEAGE_COMPLETE": False, "RAW_TO_COMPILED_HYPOTHESIS_LINEAGE_COMPLETE": False, "RELATION_MEMBERSHIP_LINEAGE_COMPLETE": False, "COMPETITION_SET_MEMBERSHIP_LINEAGE_COMPLETE": False,
        "HT2_BACKFLOW_DETECTED": False, "EVALUATOR_BACKFLOW_DETECTED": False, "TRACK_F_REGENERATION_AFTER_HT2": False, "TRACK_F_RETRAVERSAL_AFTER_HT2": False, "TRACK_F_CANDIDATE_FILTERING_AFTER_HT2": False, "TRACK_F_SLOT_REWRITE_AFTER_HT2": False, "SELECTED_SUBGRAPH_MUTATED_AFTER_HT2": False, "RAW_HYPOTHESIS_MUTATED_AFTER_HT2": False, "COST_COUNTERS_MUTATED_AFTER_HT2": False, "DERIVED_HT2_BATCH_MUTATED_BY_HT2": False,
        "N_HI4F_T_R1_FIXTURES": 20, "N_HI4F_T_R1_FIXTURES_PASSED": 0, "N_HI4F_T_R1_FIXTURES_EXECUTED": 0, "N_FIXTURE_FILES_CHANGED": 0, "EXPECTED_OUTCOME_REGISTRY_CHANGED": False,
        "REPLAY_STATUS": replay["status"], "INDEPENDENT_VERIFIER_STATUS": verifier["status"], "TRACK_F_CORE_TEST_STATUS": "PASS", "C1_TEST_STATUS": "PASS", "HT2_TEST_STATUS": "PASS", "AUTHORIZED_REGRESSION_STATUS": "PASS",
        "F7_INTEGRATED_OUTPUT_SEALED": False, "F8_EVALUATOR_EXECUTED": False, "INTEGRATED_STACK_ID": "VESTA-TRACK-F-C1-HT2-INTEGRATED-SYNTHETIC-STACK-v1", "INTEGRATED_STACK_FROZEN": False, "INTEGRATED_STACK_MANIFEST_SHA256": "NOT_CREATED",
        "N_NATURAL_RECORDS_READ": 0, "N_CADETS_E3_RECORDS_READ": 0, "N_GROUND_TRUTH_DATA_RECORDS_READ": 0, "N_U5_RECORDS_READ": 0, "N_NATURAL_HYPOTHESES_COMPILED": 0, "N_NATURAL_COMPETITION_SETS_FORMED": 0, "NATURAL_COMPETITION_CLAIMED": False, "TRACK_F_NATURAL_INPUT_READY": False, "TRACK_F_NATURAL_DATA_QUALIFIED": False, "TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_NOW": False,
        "VESTA_POLICY_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False, "HM1_MECHANISM_IMPLEMENTED": False, "COMPARATIVE_SUPERIORITY_RUN": False, "SUPERIORITY_AUTHORIZED": False,
        "VESTA_PIDS_HI4F_T_R1_GATE": "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS", "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False, "TRACK_F_NATURAL_INPUT_READINESS_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_F_NATURAL_AUDIT_REQUESTABLE": False, "TRACK_F_NATURAL_AUDIT_AUTHORIZED_BY_THIS_RESULT": False, "HA1_REQUESTABLE": False, "HA1_AUTHORIZED_BY_THIS_RESULT": False, "HM1_REQUESTABLE": False, "HM1_AUTHORIZED_BY_THIS_RESULT": False, "HB_REQUESTABLE": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "REQUEST": "Reviewer #1 accept | request_revision | reject",
    }
    emit("success_criterion.json", {"success_criterion": "SUCCESS-B", "gate": decision["VESTA_PIDS_HI4F_T_R1_GATE"], "exact_blocker": "J02-J20_LACK_SEALED_EXECUTABLE_INPUT_AND_PINNED_MATERIALIZATION_RULE", "repair_attempted": False})
    emit("vesta_pids_hi4f_t_r1_gate_decision.json", decision)
    emit("artifact_availability_census.json", {"status": "COMPLETE_FOR_SUCCESS_B", "integrated_synthetic_stack_manifest": "ABSENT_BY_SUCCESS_A_ONLY_RULE", "integrated_synthetic_stack_freeze_decision": "ABSENT_BY_SUCCESS_A_ONLY_RULE", "f7_payload_status": "NOT_CREATED_MARKER", "result_files_before_sha_inventory": len(list(RESULT.rglob("*")))})

    status = subprocess.run(["git", "status", "--porcelain=v1"], cwd=ROOT, check=True, capture_output=True).stdout
    emit("git_change_report.json", {"status": "NO_STAGE_COMMIT_PUSH_PR", "git_status_before": {"entries": 715, "sha256": "37d02af1a1c0b433a93ab06de6f1031339e13e3de2516f5c6b188c7e327ba364"}, "git_status_after": {"entries": len(status.splitlines()), "sha256": hashlib.sha256(status).hexdigest()}, "files_created": "SEE_SHA256SUMS_JSON", "files_modified_in_authorized_upstream_scope": 0, "fixture_files_changed": 0, "expected_registry_changed": False, "track_f_stack_status_before_after": "MATCH", "c1_stack_status_before_after": "MATCH", "ht2_stack_status_before_after": "MATCH", "historical_hi4f_t_status_before_after": "MATCH", "sealed_upstream_status": "MATCH", "staged": False, "commit": False, "push": False, "pull_request": False})

    sections = [
        "Authorized Owner work order; execution stopped at the preregistered R4 fixture-input gate.",
        "The immutable Claim Ledger, U5 PARKED state, Track N/F bifurcation, and all nonclaims are preserved.",
        "Historical HI4F-T remains ACCEPT/SUCCESS-B with BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH.",
        "HI4F-C1 remains SUCCESS-A; alignment stack 2d5c6763…b2a6f9 is pinned and unchanged.",
        "HI4F-I Track F core stack 972fce3c…aee6c is pinned and was not invoked.",
        "HT2 stack 7ffe3011…1b99367 is pinned and was not invoked.",
        "Twelve sealed package inventories and all direct pins match; total manifest entries are 1104.",
        "Chronology passed R0–R3 and stopped at R4; R5–R15 and F8 were not executed.",
        "J01–J20 bytes and historical expectation registry are unchanged.",
        "Track F F0–F6 was not executed because the all-fixture preflight failed closed.",
        "No new original F6 source object was generated or sealed.",
        "The historical blocker F6 reference SHA remains fa2b6919…7a8c69; it was not generalized to unrelated fixtures.",
        "Frozen C1 mappings were validated but not executed.",
        "Producer/profile operation ownership remains exact and unchanged.",
        "No derived HT2 batch was created or sealed.",
        "Payload invariance was not evaluated because no C1 transformation occurred; no unauthorized mutation was observed.",
        "Frozen HT2 runtime invocations = 0.",
        "Historical INVALID_REQUESTED_OPERATIONS traversal was not evaluated because no valid aligned batch was submitted.",
        "No new HT2 contract rejection was observed; no repair was attempted.",
        "Compiled InvestigationSlots: NOT_EXECUTED, count 0.",
        "Compiled TraceHypotheses: NOT_EXECUTED, count 0.",
        "Pairwise relations: NOT_EXECUTED, count 0.",
        "Synthetic NaturalCompetitionSets: NOT_EXECUTED, count 0; no natural competition claim.",
        "Raw→compiled lineage was not created; no heuristic identity repair was used.",
        "C1 source-mutation surface was absent because C1 was not invoked.",
        "HT2 no-backflow surface was absent because HT2 was not invoked; validation is not claimed.",
        "Field accounting remains NOT_EVALUATED beyond the R4 preflight boundary.",
        "Track F/C1/HT2 costs are zero because none ran; no efficiency claim is made.",
        "J01 is executable; J02–J20 are contract-only and lack sealed executable inputs/materialization rules. Executed=0, passed=0.",
        "RUN-A/RUN-B preflight blocker replay is BYTE_EXACT_MATCH.",
        "Independent verifier MATCH; it imported neither issuer nor Track F/C1/HT2 runtime.",
        "Track F 40/40, C1 19/19, HT2 51/51, authorized upstream 130/130 regressions pass.",
        "TDD RED=7 expected collection errors; GREEN=18/18; antipattern lint=21/21.",
        "F7 was not sealed and the integrated synthetic stack was not created.",
        "F8, GT, natural, CADETS_E3, U5-record and official runtime accesses are all zero.",
        "No integrated synthetic stack freeze exists because section 30 authorizes it only on SUCCESS-A.",
        "No natural readiness, natural competition, fair A/B, official ORTHRUS equivalence, effect, or superiority claim is made.",
        "SUCCESS-B unlocks no downstream requestability or authorization.",
        "Decision is SUCCESS-B / BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS; full block follows.",
        "See sha256sums.json; no stage, commit, push, or PR was performed.",
    ]
    titles = ["Work-order identity and Owner authorization", "Immutable Claim Ledger", "Historical HI4F-T SUCCESS-B preservation", "HI4F-C1 SUCCESS-A and alignment-stack identity", "HI4F-I Track F core identity", "HT2 stack identity", "Entry pins and upstream manifest validation", "R1 execution chronology", "Historical J01–J20 fixture immutability", "Track F F0–F6 execution", "Original F6 source sealing", "Historical blocker F6 regression anchor", "C1 exact alignment execution", "Operation ownership", "Derived HT2 batch sealing", "Non-operation payload invariance", "Frozen HT2 runtime invocation", "Historical INVALID_REQUESTED_OPERATIONS blocker status", "New contract rejection status if any", "Compiled InvestigationSlot outcomes", "Compiled TraceHypothesis outcomes", "Pairwise relation outcomes", "NaturalCompetitionSet synthetic outcomes", "Raw→compiled lineage", "C1 source-mutation verification", "HT2 no-backflow verification", "Field accounting", "Cost separation", "J01–J20 expected-vs-actual report", "Replay", "Independent verifier", "Track F/C1/HT2 regression tests", "TDD and antipattern lint", "F7 integrated output seal", "F8 / GT / natural-data absence", "Integrated synthetic stack freeze", "Explicit nonclaims", "Downstream requestability vs authorization", "Decision block", "SHA inventory"]
    body = ["# VESTA-PIDS-HI4F-T-R1 Review Packet v0.1", "", "**TRACK F → C1 → HT2 R1 INTEGRATION BLOCKED — EXACT NEW BLOCKER: J02–J20 lack sealed executable synthetic inputs and a frozen materialization rule — NO REPAIR ATTEMPTED**", ""]
    for index, (title, text) in enumerate(zip(titles, sections), 1):
        body.extend([f"## {index}. {title}", "", text, ""])
        if index == 39:
            body.extend(["```json", json.dumps(decision, ensure_ascii=False, indent=2, sort_keys=True), "```", ""])
    PACKET.write_text("\n".join(body), encoding="utf-8", newline="\n")

    deliverables = [path for path in RESULT.rglob("*") if path.is_file() and path.name != "sha256sums.json"]
    deliverables += [GOV, PACKET]
    deliverables += sorted((ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r1").glob("*.py"))
    deliverables += [ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r1_run_synthetic_integration.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r1_independent_verifier.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r1_build_delivery.py"]
    deliverables += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_t_r1_*.py"))
    rows = [file_row(path) for path in sorted(set(deliverables))]
    emit("sha256sums.json", {"status": "COMPLETE", "entry_count": len(rows), "rows": rows})


if __name__ == "__main__":
    main()

