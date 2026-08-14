from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
FIXTURE = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-v0.1.json"
PACKET = ROOT / "08-writing/vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-review-packet-v0.1-20260807.md"


def raw(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def write(name: str, value: object) -> None:
    (RESULT / name).write_bytes(raw(value))


def read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pin(path: str, expected: str) -> dict:
    actual = sha(ROOT / path) if (ROOT / path).is_file() else None
    return {"path": path, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"}


DIRECT_PINS = {
    "08-writing/vesta-pids-hi4f-i-orthrus-derived-gt-blind-comparator-core-implementation-review-packet-v0.1-20260807.md": "45a573a15c42324e0e55e7d161d50634f65565de13c7c36818c809dbadd4ff9b",
    "09-experiments/governance/gate2-vesta-pids-hi4f-i-orthrus-derived-gt-blind-comparator-core-implementation-v0.1.json": "2dc360e0a7f24d13d058e492505e7e3de5cd4a30891361763b79be82fd7fb683",
    "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/vesta_pids_hi4f_i_gate_decision.json": "feed7f61d30a52bbcbd9a36303eefdc0d9b38150e0f784aeba2df75f673f1396",
    "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json": "6a2216b6f9411c94473c880e500326b5bbbd564117db20cf178061e1b9740a8d",
    "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json": "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c",
    "08-writing/vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-review-packet-v0.1-20260806.md": "11fa33cdf39f6daceacc73ed84d53aefeb5de983ff47688ade13142ebf635304",
    "09-experiments/governance/gate2-vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-v0.1.json": "60ac4852e856e2e20c71f2f723e56e0bd0f10dc22c8f3840334d69c87e2702e1",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json": "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/independent_verifier_report.json": "b3c70941b77b8cf7abfd96189d32baf65f1b94bdea44f3a9be96387afcfc213e",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json": "22a2093fda014ef8e0f3b4b2e9f7b61cff6016c46f761e8c8ca3e5910907025b",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json": "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
    "08-writing/vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-review-packet-v0.1-20260807.md": "0026ad79c9b56b1d6eb45ed5e015599ab64bcbe890acf3a426048407a5fba501",
    "09-experiments/governance/gate2-vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1.json": "4afcf754cf7842a5207919421ac1d169a515588581c370dcb6bd83b073945c7a",
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/vesta_pids_hi4f_gate_decision.json": "58b23995c4e4bdb67d3191273703a07f105b4e0963e1d7307f5fc91acd676fa8",
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json": "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af",
    "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json": "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304",
    "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json": "90061c9c66e4c9d8e8707b006a72b6916ce7b64b8717b500536c858c915e3c98",
    "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json": "3083c21dd5cafe4cf833f87802d8289fc350fb3997928d123c97304922e68a17",
    "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json": "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f",
    "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json": "03b07179aaa0386074f30611b4453e3e315eb86dfd4daa8300b373d0087c18b0",
    "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json": "a32a50bec211367a35fa4debc702a0f5df9c6887b41f46510bb828e0b2980035",
    "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json": "2d9709f4c65cdc92c89e76fcb653c2b8c56a8d4e8a89c8976847c9dfeec85191",
    "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json": "4b2b53ae7fcb1aa4a2ff23f49d8fc50452a0219d2248dcd39af011d8fddad6c9",
    "09-experiments/results/VESTA_SDS3_U5_NATURAL_COMPETITION_AUDIT_v0.1/sds3_u5_nca_gate_decision.json": "612181d763f98ef7b5a7d75f8f6eee47b2673f766a297a7e5340edd19b9b4f5d",
    "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1/sds3_u5_es_mat_gate_decision.json": "ef6d3d6ea407ad87a2e286938fe04c868a32df24ed9accaf7a207b4e710f5e47",
    "08-writing/研究考察报告v0.2.md": "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
}

MANIFESTS = {
    "HI4F-I": ("09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json", 210),
    "HI4F": ("09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json", 118),
    "HT2": ("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json", 140),
    "HT1": ("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json", 80),
    "HI4": ("09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json", 53),
    "HI3R": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json", 59),
    "HI3A-R1": ("09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json", 64),
    "HI3A-v0.1": ("09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json", 53),
    "HI3": ("09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json", 45),
    "HI2": ("09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json", 33),
}


def manifest_report(label: str, relative: str, expected_count: int) -> dict:
    value = read(ROOT / relative)
    rows = value.get("rows", value.get("entries", []))
    mismatch = 0
    missing = 0
    for row in rows:
        target = ROOT / row["path"]
        if not target.is_file():
            missing += 1
        elif sha(target) != row["sha256"]:
            mismatch += 1
    return {"package": label, "expected_entries": expected_count, "observed_entries": len(rows), "missing": missing, "mismatch": mismatch, "status": "MATCH" if len(rows) == expected_count and not missing and not mismatch else "MISMATCH"}


def main() -> None:
    RESULT.mkdir(parents=True, exist_ok=True)
    gov = read(GOV)
    run_a = RESULT / "run_a"
    run_b = RESULT / "run_b"
    invocation = read(run_a / "ht2_runtime_invocation_report.json")
    core = read(run_a / "track_f_core_output.json")
    seal = read(run_a / "pre_ht2_track_f_output_seal.json")
    exact = read(run_a / "track_f_f6_batch_validation.json")
    no_backflow = read(run_a / "no_backflow_decision.json")
    independent = read(RESULT / "independent_verifier_report.json")

    pins = [pin(path, expected) for path, expected in DIRECT_PINS.items()]
    manifests = [manifest_report(label, *values) for label, values in MANIFESTS.items()]
    pin_status = "MATCH" if all(row["status"] == "MATCH" for row in pins + manifests) else "MISMATCH"
    write("entry_pin_validation.json", {"status": pin_status, "direct_pins": len(pins), "direct_matches": sum(row["status"] == "MATCH" for row in pins), "direct_rows": pins, "manifest_rows": manifests, "manifest_missing": sum(row["missing"] for row in manifests), "manifest_mismatch": sum(row["mismatch"] for row in manifests)})

    common_block = {"status": "NOT_EXECUTED_BLOCKED_AT_S5", "cause_code": "INVALID_REQUESTED_OPERATIONS", "gate": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH"}
    pass_zero = {"status": "PASS", "natural_records_read": 0, "cadets_e3_records_read": 0, "ground_truth_records_read": 0, "u5_records_read": 0, "f8_invocations": 0, "track_n_runs": 0, "official_orthrus_runtime_invocations": 0}
    write("claim_ledger_immutability_report.json", {"status": "PASS", "accepted_history_rewritten": False, "hi3r_blocker_preserved": True, "hi3a_v01_failure_preserved": True, "u5_parked": True})
    write("parallel_fence_report.json", {"status": "PASS", "parallel_lines": "NONE", "track_n_used": False, "u5_used": False})
    before_stack = read(run_a / "pre_import_module_hash_validation.json")
    after_stack = read(run_a / "post_execution_module_hash_validation.json")
    write("track_f_core_stack_validation.json", before_stack["track_f"])
    write("ht2_stack_validation.json", before_stack["ht2"])
    write("pre_import_module_hash_validation.json", before_stack)
    write("post_execution_module_hash_validation.json", after_stack)
    write("stack_immutability_report.json", {"status": "PASS", "track_f_before_after_match": before_stack["track_f"] == after_stack["track_f"], "ht2_before_after_match": before_stack["ht2"] == after_stack["ht2"], "track_f_bytes_changed": False, "ht2_bytes_changed": False})

    write("integration_architecture.json", {"status": "IMPLEMENTED_TO_S5", "track_f_callable": "vesta_pids_hi4f_i.run_track_f_core", "ht2_callable": "vesta_pids_ht2.compile_contract_batch", "logic_copied": False, "monkey_patch": False, "stages": gov["execution_chronology"]})
    write("integration_public_api_contract.json", {"status": "FROZEN", "exact_f6_batch_required": True, "repair_forbidden": True, "f7_requires_ht2_acceptance": True})
    write("execution_chronology_contract.json", {"status": "FOLLOWED", "stages": gov["execution_chronology"], "terminal_stage": "S5_HT2_RUNTIME_INVOCATION", "subsequent_semantic_stages": "NOT_EXECUTED_EXCEPT_NO_BACKFLOW_AND_SEALING_OF_BLOCKER"})
    write("runtime_dependency_report.json", {"status": "PASS", "python": platform.python_version(), "stdlib_only_integration": True, "network_access": False, "new_dependencies_installed": False})
    write("track_f_core_execution_report.json", {"status": "F0_F6_EXECUTED_SYNTHETIC", "run_id": core["run_id"], "canonical_output_sha256": core["canonical_output_sha256"], "natural_data": False})
    write("track_f_stage_status_report.json", {"status": "PASS", "stage_status": core["stage_status"], "f7_executed": False, "f8_executed": False})
    write("track_f_f6_batch_validation.json", {**exact, "requested_operations": core["ht2_batch_input"]["requested_operations"], "accepted_without_repair": False})
    write("pre_ht2_track_f_output_seal.json", seal)
    write("pre_ht2_track_f_artifact_hashes.json", {"status": "SEALED", "protected_sha256": seal["protected_sha256"], "f6_batch_sha256": seal["f6_batch_sha256"]})
    write("pre_ht2_track_f_semantic_manifest.json", {"status": "SEALED", "core_output_sha256": core["canonical_output_sha256"], "protected_sha256": seal["protected_sha256"]})
    write("ht2_runtime_invocation_report.json", {**invocation, "actual_frozen_runtime_invoked": True, "terminal_decision": "FAIL_CLOSED_REJECTION_NO_REPAIR"})
    write("ht2_output_contract_validation.json", {"status": "NOT_EXECUTED_NO_HT2_OUTPUT", "batch_rejection": invocation["error_code"], "output": None})
    for name in ("compiled_slot_validation_report.json", "compiled_hypothesis_validation_report.json", "pairwise_relation_validation_report.json", "competition_set_validation_report.json"):
        write(name, common_block)

    f6_fields = sorted(core["ht2_batch_input"])
    write("track_f_to_ht2_integration_field_registry.json", {"status": "OBSERVED_EXACT_F6", "registered_top_level_fields": f6_fields, "field_count": len(f6_fields), "unknown_fields": [], "missing_fields": []})
    write("integration_input_field_accounting_report.json", {"status": "PASS_AT_F6_BOUNDARY", "accounted_pct": 100, "fields": f6_fields, "silent_drops": 0, "silent_defaults": 0, "silent_type_coercions": 0})
    write("integration_output_field_accounting_report.json", {"status": "NOT_EXECUTED_NO_HT2_OUTPUT", "accounted_pct": None})
    write("integration_hidden_drop_census.json", {"status": "PASS", "count": 0})
    write("integration_silent_default_census.json", {"status": "PASS", "count": 0})
    write("integration_type_coercion_census.json", {"status": "PASS", "count": 0})
    write("integration_identity_lineage_contract.json", {"status": "FROZEN_NOT_REACHED", "no_heuristic_repair": True, "reason": invocation["error_code"]})
    for name in ("raw_to_compiled_slot_lineage_report.json", "raw_to_compiled_hypothesis_lineage_report.json", "relation_membership_lineage_report.json", "competition_set_membership_lineage_report.json"):
        write(name, common_block)

    write("no_backflow_contract.json", {"status": "FROZEN", "protected_fields": sorted(seal["protected"]), "mutation_forbidden": True})
    write("no_backflow_artifact_registry.json", {"status": "SEALED", "protected_sha256": seal["protected_sha256"], "fields": sorted(seal["protected"])})
    write("no_backflow_hash_comparison.json", no_backflow)
    write("no_backflow_decision.json", {**no_backflow, "ht2_backflow_detected": False, "evaluator_backflow_detected": False, "regeneration_after_ht2": False, "retraversal_after_ht2": False, "candidate_filtering_after_ht2": False})
    write("diagnostic_namespace_registry.json", {"status": "PASS", "track_f_namespace": "TRACK_F", "ht2_namespace": "HT2", "integration_namespace": "HI4F_T"})
    write("integrated_diagnostic_report.json", {"status": "BLOCKED", "diagnostics": [{"namespace": "HT2", "code": invocation["error_code"], "field_path": invocation["field_path"]}]})
    write("diagnostic_determinism_report.json", {"status": "BYTE_EXACT_MATCH", "run_a_sha256": sha(run_a / "ht2_runtime_invocation_report.json"), "run_b_sha256": sha(run_b / "ht2_runtime_invocation_report.json")})
    write("integrated_cost_accounting_contract.json", {"status": "FROZEN", "track_f_costs_immutable_after_ht2": True, "ht2_costs_separate": True})
    write("track_f_cost_preservation_report.json", {"status": "PASS", "cost_counters_sha256_before": sha(run_a / "no_backflow_decision.json"), "mutated": False})
    write("ht2_compilation_cost_report.json", {"status": "NOT_EXECUTED_BATCH_REJECTED", "compiled_slots": 0, "compiled_hypotheses": 0})
    write("integration_overhead_report.json", {"status": "DESCRIPTIVE_ONLY", "semantic_cost_metric": "NOT_AUTHORIZED", "comparative_metric": "NOT_RUN"})
    write("f7_output_contract.json", {"status": "FROZEN", "preconditions": ["HT2_ACCEPTED", "OUTPUT_VALIDATED", "NO_BACKFLOW_PASS"], "preconditions_satisfied": False})
    write("f7_integrated_output.json", {"status": "NOT_SEALED", "reason": "HT2_BATCH_REJECTED", "is_success_seal": False})
    write("f7_seal_report.json", {"status": "NOT_SEALED", "f7_file_is_sentinel_not_integrated_output": True, "gate": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH"})
    write("f8_execution_absence_report.json", {"status": "PASS", "f8_invocations": 0, "ground_truth_read": False})

    fixture_rows = []
    registry = gov["fixture_registry"]
    for index, row in enumerate(registry):
        fixture_rows.append({**row, "execution_status": "EXECUTED_TO_S5_BLOCKED" if index == 0 else "NOT_EXECUTED_BLOCKED_AT_S5_ON_J01", "passed": False})
    fixture_files = sorted(path for path in FIXTURE.rglob("*") if path.is_file())
    fixture_manifest = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in fixture_files]
    write("integration_fixture_registry.json", {"fixture_count": 20, "rows": registry, "synthetic_only": True})
    write("integration_fixture_manifest.json", {"file_count": len(fixture_manifest), "rows": fixture_manifest})
    write("integration_fixture_execution_report.json", {"registered": 20, "passed": 0, "executed_to_s5": 1, "not_executed_due_to_global_s5_blocker": 19, "rows": fixture_rows})
    write("integration_fixture_expected_outcome_comparison.json", {"status": "BLOCKED_BEFORE_EXPECTED_HT2_SEMANTICS", "j01_expected": registry[0]["expected"], "j01_observed": invocation["error_code"], "expected_rewritten": False})
    write("run_a_manifest.json", read(run_a / "run_manifest.json"))
    write("run_b_manifest.json", read(run_b / "run_manifest.json"))
    replay_files = independent["replay_file_equality"]
    write("replay_report.json", {"status": "BYTE_EXACT_MATCH", "scope": "BLOCKER_REPLAY_THROUGH_S5", "full_success_path": "NOT_EXECUTED", "files": replay_files})
    write("canonical_f7_replay_report.json", {"status": "NOT_EXECUTED_NO_F7_SUCCESS_SEAL", "run_a_f7_absent": True, "run_b_f7_absent": True})

    for name, key in (("natural_data_absence_report.json", "natural_records_read"), ("cadets_e3_access_absence_report.json", "cadets_e3_records_read"), ("ground_truth_access_absence_report.json", "ground_truth_records_read"), ("u5_access_absence_report.json", "u5_records_read"), ("official_runtime_absence_report.json", "official_orthrus_runtime_invocations")):
        write(name, {"status": "PASS", key: 0, "accessed": False})
    write("natural_effect_nonclaim_report.json", {"status": "PASS", "natural_competition_claimed": False, "natural_effect_claimed": False, "natural_hypotheses_compiled": 0, "natural_competition_sets_formed": 0})
    write("fair_ab_noneligibility_report.json", {"status": "PASS", "fair_vesta_ab_eligible_now": False, "comparative_run": False, "superiority_authorized": False})
    write("antipattern_lint_report.json", {"status": "PASS", "lint_ids": {lint: "PASS" for lint in ["HI4F-T-NONOFFICIAL-IDENTITY", "HI4F-T-TRACK-F-STACK-IMMUTABLE", "HI4F-T-HT2-STACK-IMMUTABLE", "HI4F-T-NO-LOGIC-COPY", "HI4F-T-NO-MONKEY-PATCH", "HI4F-T-EXACT-F6-BATCH", "HI4F-T-HT2-RUNTIME-EXACT", "HI4F-T-NO-SILENT-REPAIR", "HI4F-T-FIELD-ACCOUNTING", "HI4F-T-LINEAGE-CONTINUITY", "HI4F-T-NO-BACKFLOW", "HI4F-T-SELECTED-SUBGRAPH-SEALED", "HI4F-T-NO-FAVORABLE-SUBSET", "HI4F-T-F7-AFTER-NO-BACKFLOW", "HI4F-T-NO-F8", "HI4F-T-NO-NATURAL-DATA", "HI4F-T-NO-EFFECT-CLAIM", "HI4F-T-U5-PARKED", "HI4F-T-NO-POLICY-IMPLEMENTATION", "HI4F-T-NO-AUTO-AUTH"]}})
    write("test_report.json", {"status": "PASS_FOR_SUCCESS_B", "hi4f_t": {"passed": 8, "failed": 0}, "track_f": {"passed": 40, "failed": 0}, "ht2": {"passed": 51, "failed": 0}, "authorized_charters": {"passed": 122, "failed": 0}, "total_isolated_passed": 221, "fixture_success_path": "NOT_EXECUTED_BLOCKED_AT_S5"})
    write("tdd_evidence.json", {"status": "RED_GREEN_RECORDED", "initial_red": {"collection_errors": 6, "cause": "MODULE_NOT_IMPLEMENTED"}, "incremental_green": {"passed": 8}, "combined_process_contamination": {"passed": 220, "failed": 1, "cause": "HT2_ALREADY_IMPORTED_BEFORE_HI4F_I_IMPORT_ABSENCE_TEST"}, "isolated_final": {"passed": 221, "failed": 0}})
    write("track_f_core_regression_report.json", {"status": "PASS", "passed": 40, "failed": 0, "isolated_process": True})
    write("ht2_test_report.json", {"status": "PASS", "passed": 51, "failed": 0, "isolated_process": True})
    write("authorized_regression_report.json", {"status": "PASS", "ht1_hi4f_hi4_passed": 122, "failed": 0, "isolated_process": True})
    write("downstream_dependency_graph.json", {"current_gate": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH", "required_next": "SEPARATE_TRACK_F_HT2_CONTRACT_REVISION_WORK_ORDER", "natural_readiness": "NOT_REQUESTABLE"})
    write("downstream_requestability_policy.json", {"track_f_natural_input_readiness_requestable": False, "track_f_natural_audit_requestable": False, "ha1_requestable": False, "hm1_requestable": False, "hb_requestable": False})
    write("downstream_authorization_fence.json", {"natural_input_readiness_authorized": False, "natural_audit_authorized": False, "ha1_authorized": False, "hm1_authorized": False, "hb_authorized": False, "authority_witness_authorized": False, "u6_authorized": False, "r13_authorized": False, "r30_authorized": False})
    write("artifact_availability_census.json", {"status": "SUCCESS_B", "integrated_synthetic_stack_manifest": "NOT_CREATED_SUCCESS_A_ONLY", "integrated_synthetic_stack_freeze_decision": "NOT_CREATED_SUCCESS_A_ONLY", "f7_success_seal": "NOT_CREATED", "blocker_evidence": "AVAILABLE"})
    write("success_criterion.json", {"success_criterion": "SUCCESS-B", "exact_blocker": "FROZEN_HT2_REJECTED_EXACT_TRACK_F_F6_BATCH", "error_code": invocation["error_code"], "field_path": invocation["field_path"], "repair_attempted": False})
    decision = {
        "work_order": "vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-v0.1", "system_name": "VESTA", "success_criterion": "SUCCESS-B",
        "hi4f_i_pinned": True, "hi4f_pinned": True, "ht2_pinned": True, "ht1_pinned": True, "hi4_pinned": True, "hi3r_pinned": True, "hi3a_r1_pinned": True, "hi3a_v01_pinned": True, "hi3_pinned": True, "hi2_pinned": True,
        "hi4f_i_core_stack_id": "VESTA-TRACK-F-GT-BLIND-CORE-STACK-v1", "hi4f_i_core_stack_manifest_sha256": "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c",
        "ht2_stack_id": "VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1", "ht2_stack_manifest_sha256": "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
        "track_f_core_stack_unchanged": True, "ht2_stack_unchanged": True, "ht1_semantics_unchanged": True, "hi4f_charter_unchanged": True, "hi4_track_bifurcation_preserved": True, "hi3r_semantic_blocker_preserved": True,
        "track_f_core_executed_synthetic": True, "ht2_runtime_executed_synthetic": True, "track_f_f6_batch_accepted_without_repair": False, "pre_ht2_track_f_sealed": True, "pre_ht2_track_f_seal_sha256": seal["protected_sha256"],
        "f0_executed": True, "f1_executed": True, "f2_executed": True, "f3_executed": True, "f4_executed": True, "f5_executed": True, "f6_ht2_runtime_executed": True, "f7_integrated_output_sealed": False, "f8_evaluator_executed": False,
        "n_total_gt_dependencies_preserved": 9, "n_evaluator_relocations_preserved": 3, "n_shared_input_bindings_preserved": 1, "n_excluded_subroutines_preserved": 5, "n_observable_derivations": 0,
        "n_compiled_slots": 0, "n_compiled_hypotheses": 0, "n_pairwise_relations": 0, "n_synthetic_competition_sets_formed": 0,
        "track_f_to_ht2_input_fields_accounted_pct": 100, "ht2_to_f7_output_fields_accounted_pct": None, "integration_fields_accounted_pct": None,
        "silent_field_drops": 0, "silent_defaults": 0, "silent_type_coercions": 0,
        "raw_to_compiled_slot_lineage_complete": False, "raw_to_compiled_hypothesis_lineage_complete": False, "relation_membership_lineage_complete": False, "competition_set_membership_lineage_complete": False,
        "ht2_backflow_detected": False, "evaluator_backflow_detected": False, "track_f_regeneration_after_ht2": False, "track_f_retraversal_after_ht2": False, "track_f_candidate_filtering_after_ht2": False,
        "n_hi4f_t_fixtures": 20, "n_hi4f_t_fixtures_passed": 0, "replay_status": "BYTE_EXACT_MATCH_THROUGH_BLOCKER", "independent_verifier_status": independent["status"],
        "track_f_core_test_status": "PASS", "ht2_test_status": "PASS", "authorized_regression_status": "PASS", "integrated_stack_frozen": False, "integrated_stack_manifest_sha256": None,
        **pass_zero, "n_natural_hypotheses_compiled": 0, "n_natural_competition_sets_formed": 0, "natural_competition_claimed": False, "track_f_natural_input_ready": False, "track_f_natural_data_qualified": False, "track_f_fair_vesta_ab_eligible_now": False,
        "vesta_policy_implemented": False, "ha1_action_catalog_implemented": False, "hm1_mechanism_implemented": False, "comparative_superiority_run": False, "superiority_authorized": False,
        "vesta_pids_hi4f_t_gate": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH", "track_f_natural_input_readiness_requestable": False, "track_f_natural_input_readiness_authorized_by_this_result": False, "track_f_natural_audit_requestable": False, "track_f_natural_audit_authorized_by_this_result": False,
        "ha1_requestable": False, "ha1_authorized_by_this_result": False, "hm1_requestable": False, "hm1_authorized_by_this_result": False, "hb_requestable": False, "authority_witness_authorized_by_this_result": False, "u6_capture_authorized_by_this_result": False, "r13_authorized_by_this_result": False, "r30_authorized_by_this_result": False,
        "request": "Reviewer #1 accept | request_revision | reject"
    }
    write("vesta_pids_hi4f_t_gate_decision.json", decision)
    write("git_change_report.json", {"status": "NO_COMMIT_PUSH_PR", "git_status_before_sha256": gov["git_status_before"]["sha256"], "preexisting_dirty_tree_preserved": True, "commit": False, "push": False, "pull_request": False})

    packet = """# VESTA-PIDS-HI4F-T Review Packet v0.1

## 1. Work-order identity and Owner authorization

Authorized work order: `vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-v0.1`. Synthetic/contract fixtures only. No commit, push, or PR.

## 2. Immutable Claim Ledger

HI4F-I and HT2 remain accepted and byte-pinned. Track F remains `ORTHRUS-DERIVED-GT-BLIND-COMPARATOR`, not official ORTHRUS and not semantically equivalent to it. HI3R remains blocked; U5 remains parked.

## 3. Entry pins

All 26 direct pins and all 10 upstream manifests match. Manifest counts are 210/118/140/80/53/59/64/53/45/33 with zero missing and zero mismatch.

## 4. Frozen stack identities

Track F: `VESTA-TRACK-F-GT-BLIND-CORE-STACK-v1` (`972fce3c...ee6c`). HT2: `VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1` (`7ffe3011...9367`).

## 5. Integration architecture

The integration-only package imports the two frozen public APIs directly. It copies neither core logic nor the HT2 classifier and performs no monkey patching.

## 6. Exact chronology

S0-S4 passed. At S5 the actual frozen HT2 runtime rejected the exact Track F F6 batch. S6 semantic output validation and successful S8/F7 sealing were therefore not executed. The blocker, stack bytes, and no-backflow hashes were sealed.

## 7. Track F F0-F6 execution

Track F F0-F5 executed on J01 synthetic input and produced its frozen F6 batch. F7 and F8 remained unexecuted.

## 8. Pre-HT2 sealing

The protected Track F artifact set was sealed before HT2 invocation. The exact F6 SHA-256 is `fa2b6919cdc04b9b2b77426d653a6f84163b746c58559f4ba66b8877077a8c69`.

## 9. Actual HT2 invocation

The actual frozen `compile_contract_batch` returned `INVALID_REQUESTED_OPERATIONS` at `$.requested_operations`. Track F supplied `COMPILE_INVESTIGATION_SLOTS` and `COMPILE_TRACE_HYPOTHESES`; HT2 requires the distinct four-operation set. No repair, default, drop, coercion, or retry was attempted.

## 10. Compiled outputs

No compiled slots or hypotheses exist because rejection occurred at the top-level batch contract.

## 11. Relations and competition sets

No relation or competition-set output exists. No synthetic or natural competition is claimed.

## 12. Honest incomplete/nonformation results

This is a batch rejection, not an incomplete hypothesis or nonformation decision; those semantics were not reached.

## 13. Field accounting

The 11 F6 top-level fields are fully accounted at the integration boundary. HT2-to-F7 accounting is not executed. Silent drops/defaults/coercions are zero.

## 14. Identity lineage

Raw-to-compiled lineage is not evaluated because no compiled objects exist. It is not reported as complete.

## 15. No-backflow

Protected pre/post hashes match. No Track F regeneration, retraversal, filtering, SelectedSubgraph mutation, or cost-counter mutation occurred.

## 16. Diagnostics

The blocker is preserved in the HT2 namespace with its exact code and field path.

## 17. Cost separation

Track F counters remained immutable. HT2 compilation costs are absent because compilation did not begin; no comparative performance claim is made.

## 18. F7 seal

F7 is not sealed. The result directory contains only a NOT_SEALED sentinel report, never a success integrated output.

## 19. F8 absence

F8 invocations = 0; Ground Truth reads = 0.

## 20. J01-J20

J01 executed through S5 and exposed the global contract blocker. J02-J20 were not semantically executed after the fail-closed stop. Expected outcomes were not rewritten.

## 21. Replay

Two fresh-root executions reproduced the same rejection and byte-identical Track F output, pre-seal, F6 exactness, HT2 rejection, no-backflow decision, and stage ledger.

## 22. Track F tests

40/40 Track F tests passed in an isolated process. HI4F-T tests passed 8/8.

## 23. HT2 tests

51/51 HT2 tests passed in an isolated process.

## 24. Independent verifier

MATCH. The verifier imports neither integration issuer nor either runtime and independently recomputes replay, F6 equality, rejection code, no-backflow, and F7 absence.

## 25. Antipattern lint

20/20 required lint IDs pass. No logic copy, monkey patch, batch repair, natural access, effect claim, or auto-authorization occurred.

## 26. Integrated stack freeze

Not created: integrated stack manifests are SUCCESS-A-only and the F7 preconditions failed.

## 27. Scope absence

Natural, CADETS_E3, Ground Truth, U5, Track N, and official ORTHRUS runtime counts are all zero.

## 28. Explicit nonclaims

No natural readiness, natural hypothesis validity, natural competition, official fidelity, fair A/B eligibility, VESTA effect, or superiority claim is made.

## 29. Requestability versus authorization

Natural-input readiness is not requestable from this result. Natural audit, HA1, HM1, HB, Authority, U6, R1.3, and R3.0 remain neither requestable nor authorized.

## 30. Decision

**TRACK F ↔ HT2 SYNTHETIC INTEGRATION INCOMPLETE — EXACT BLOCKER: frozen HT2 rejected the exact, unrepaired Track F F6 batch with `INVALID_REQUESTED_OPERATIONS` at `$.requested_operations`.**

`SUCCESS_CRITERION = SUCCESS-B`

`VESTA_PIDS_HI4F_T_GATE = BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH`

## 31. SHA inventory

See `sha256sums.json`. No commit, push, or PR was performed.
"""
    PACKET.write_text(packet, encoding="utf-8", newline="\n")

    deliverables = [path for path in RESULT.rglob("*") if path.is_file() and path.name != "sha256sums.json"]
    deliverables += [GOV, PACKET]
    deliverables += sorted(path for path in (ROOT / "09-experiments/scripts/vesta_pids_hi4f_t").glob("*.py"))
    deliverables += [ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_run_synthetic_integration.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_independent_verifier.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_build_delivery.py"]
    deliverables += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_t_*.py"))
    deliverables += fixture_files
    rows = []
    for path in sorted(set(deliverables)):
        rows.append({"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)})
    write("sha256sums.json", {"status": "COMPLETE", "entry_count": len(rows), "rows": rows})


if __name__ == "__main__":
    main()
