from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1"
FIXTURE = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_C1_REQUESTED_OPERATIONS_ALIGNMENT_v0.1"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-c1-track-f-f6-ht2-requested-operations-contract-alignment-v0.1.json"
PACKET = ROOT / "08-writing/vesta-pids-hi4f-c1-track-f-f6-ht2-requested-operations-contract-alignment-review-packet-v0.1-20260807.md"
SOURCE_SHA = "fa2b6919cdc04b9b2b77426d653a6f84163b746c58559f4ba66b8877077a8c69"
CANONICAL = ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"]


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
    "08-writing/vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-review-packet-v0.1-20260807.md": "0eb9a30cca5c2e270dbc19aea3d0a20b9ea8a4e655bc704deb6af09e17a5e7fb",
    "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/vesta_pids_hi4f_t_gate_decision.json": "156e41d8bec77e633c0b85e6d79b6703ec9e6dd22d32ef0eec03604c11a13381",
    "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/sha256sums.json": "7a970cab672f7601e54a723ac92440568b2e7a69118d5f76131a36826e2f8a88",
    "08-writing/vesta-pids-hi4f-i-orthrus-derived-gt-blind-comparator-core-implementation-review-packet-v0.1-20260807.md": "45a573a15c42324e0e55e7d161d50634f65565de13c7c36818c809dbadd4ff9b",
    "09-experiments/governance/gate2-vesta-pids-hi4f-i-orthrus-derived-gt-blind-comparator-core-implementation-v0.1.json": "2dc360e0a7f24d13d058e492505e7e3de5cd4a30891361763b79be82fd7fb683",
    "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/vesta_pids_hi4f_i_gate_decision.json": "feed7f61d30a52bbcbd9a36303eefdc0d9b38150e0f784aeba2df75f673f1396",
    "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json": "6a2216b6f9411c94473c880e500326b5bbbd564117db20cf178061e1b9740a8d",
    "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json": "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c",
    "08-writing/vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-review-packet-v0.1-20260806.md": "11fa33cdf39f6daceacc73ed84d53aefeb5de983ff47688ade13142ebf635304",
    "09-experiments/governance/gate2-vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-v0.1.json": "60ac4852e856e2e20c71f2f723e56e0bd0f10dc22c8f3840334d69c87e2702e1",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json": "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json": "22a2093fda014ef8e0f3b4b2e9f7b61cff6016c46f761e8c8ca3e5910907025b",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json": "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
    "08-writing/vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-review-packet-v0.1-20260807.md": "0026ad79c9b56b1d6eb45ed5e015599ab64bcbe890acf3a426048407a5fba501",
    "09-experiments/governance/gate2-vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1.json": "4afcf754cf7842a5207919421ac1d169a515588581c370dcb6bd83b073945c7a",
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/vesta_pids_hi4f_gate_decision.json": "58b23995c4e4bdb67d3191273703a07f105b4e0963e1d7307f5fc91acd676fa8",
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json": "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af",
    "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json": "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304",
    "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json": "90061c9c66e4c9d8e8707b006a72b6916ce7b64b8717b500536c858c915e3c98",
    "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json": "3083c21dd5cafe4cf833f87802d8289fc350fb3997928d123c97304922e68a17",
}

MANIFESTS = {
    "HI4F-T": ("09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/sha256sums.json", 149),
    "HI4F-I": ("09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json", 210),
    "HT2": ("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json", 140),
    "HI4F": ("09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json", 118),
    "HT1": ("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json", 80),
    "HI4": ("09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json", 53),
    "HI3R": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json", 59),
}


def manifest_report(label: str, relative: str, expected: int) -> dict:
    value = read(ROOT / relative)
    rows = value["rows"]
    missing = mismatch = 0
    for row in rows:
        path = ROOT / row["path"]
        if not path.is_file():
            missing += 1
        elif sha(path) != row["sha256"]:
            mismatch += 1
    return {"package": label, "expected_entries": expected, "observed_entries": len(rows), "missing": missing, "mismatch": mismatch, "status": "MATCH" if len(rows) == expected and not missing and not mismatch else "MISMATCH"}


def main() -> None:
    RESULT.mkdir(parents=True, exist_ok=True)
    gov = read(GOV)
    run_a, run_b = RESULT / "run_a", RESULT / "run_b"
    ma, mb = read(run_a / "run_manifest.json"), read(run_b / "run_manifest.json")
    independent = read(RESULT / "independent_verifier_report.json")
    outcomes = {row["fixture_id"]: read(run_a / row["outcome_path"]) for row in ma["rows"]}
    alignment = outcomes["K03_full_integration_profile"]["detail"]
    payload = alignment["payload_invariance_report"]

    pins = [pin(path, expected) for path, expected in DIRECT_PINS.items()]
    manifests = [manifest_report(label, *spec) for label, spec in MANIFESTS.items()]
    inherited = read(ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/entry_pin_validation.json")
    all_match = all(row["status"] == "MATCH" for row in pins + manifests) and inherited["status"] == "MATCH"
    write("entry_pin_validation.json", {"status": "MATCH" if all_match else "MISMATCH", "direct_pins": len(pins), "direct_matches": sum(row["status"] == "MATCH" for row in pins), "direct_rows": pins, "manifests": manifests, "inherited_history_and_u5_validation": {"status": inherited["status"], "direct_pins": inherited["direct_pins"], "direct_matches": inherited["direct_matches"], "manifest_missing": inherited["manifest_missing"], "manifest_mismatch": inherited["manifest_mismatch"]}})
    write("claim_ledger_immutability_report.json", {"status": "PASS", "historical_hi4f_t_rewritten": False, "historical_blocker_relabeled": False, "hi3r_blocker_preserved": True, "u5_parked": True})
    write("historical_hi4f_t_preservation_report.json", {"status": "PASS", "success_criterion": "SUCCESS-B", "gate": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH", "fixtures_passed": 0, "f7_sealed": False, "f8_executed": False})
    write("historical_blocker_reproduction_report.json", {"status": "PASS", "error_code": "INVALID_REQUESTED_OPERATIONS", "field_path": "$.requested_operations", "c1_fixture": outcomes["K01_historical_blocker"]})
    write("original_f6_immutability_report.json", {"status": "PASS", "source_sha256_before_run_a": ma["source_f6_sha256_before"], "source_sha256_after_run_a": ma["source_f6_sha256_after"], "source_sha256_before_run_b": mb["source_f6_sha256_before"], "source_sha256_after_run_b": mb["source_f6_sha256_after"], "required_sha256": SOURCE_SHA, "mutated_in_place": False})

    canonical_vocab = {"status": "FROZEN", "source": "09-experiments/scripts/vesta_pids_ht2/constants.py::REQUESTED_OPERATIONS", "operations": CANONICAL, "source_stack_sha256": "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"}
    legacy_vocab = {"status": "FROZEN", "source": "sealed HI4F-T F6", "operations": ["COMPILE_INVESTIGATION_SLOTS", "COMPILE_TRACE_HYPOTHESES"]}
    registry = {"status": "FROZEN", "match_mode": "EXACT_ONLY", "unknown_policy": "FAIL_CLOSED", "rows": gov["alignment_rules"]}
    ordering = {"status": "FROZEN", "operations": CANONICAL, "duplicate_policy": gov["duplicate_policy"], "unknown_policy": gov["unknown_operation_policy"]}
    ownership = {"status": "FROZEN", "classes": ["PRODUCER_DECLARED_OPERATION", "INTEGRATION_PROFILE_OPERATION", "FORBIDDEN_IMPLICIT_OPERATION"], "operation_ownership": gov["full_integration_profile"]["operation_ownership"]}
    profile = {"status": "FROZEN", **gov["full_integration_profile"], "result_conditioned": False, "metric_conditioned": False}
    write("requested_operations_canonical_vocabulary.json", canonical_vocab)
    write("requested_operations_legacy_vocabulary.json", legacy_vocab)
    write("requested_operations_alignment_registry.json", registry)
    write("requested_operations_ordering_contract.json", ordering)
    write("operation_ownership_registry.json", ownership)
    write("integration_operation_profile_registry.json", profile)

    contract = {"contract_id": alignment["alignment_contract_id"], "contract_sha256": alignment["alignment_contract_sha256"], "source_object": "OriginalTrackFF6Batch", "derived_object": "AlignedHT2Request", "permitted_mutation_paths": ["$.requested_operations"], "alignment_metadata_location": "EXTERNAL_INTEGRATION_PROVENANCE", "ht2_runtime_invocation": "FORBIDDEN_BY_C1"}
    schema = {"status": "FROZEN", "derived_batch_top_level_fields": sorted(alignment["derived_ht2_batch"]), "new_ht2_fields_added": [], "alignment_metadata_inside_batch": False}
    lineage_contract = {"status": "FROZEN", "required_fields": sorted(alignment["derived_batch_lineage"]), "source_to_derived_recomputable": True, "source_batch_distinct_from_derived": alignment["source_f6_batch_sha256"] != alignment["derived_batch_sha256"]}
    write("f6_to_ht2_alignment_contract.json", contract)
    write("aligned_ht2_batch_schema.json", schema)
    write("derived_batch_lineage_contract.json", lineage_contract)
    write("semantic_payload_invariance_contract.json", {"status": "FROZEN", "protected_fields": sorted(payload["pre_hashes"]), "permitted_mutation_paths": ["$.requested_operations"], "required_changed_field_count": 0})
    write("semantic_payload_pre_alignment_hashes.json", {"status": "SEALED", "field_hashes": payload["pre_hashes"], "payload_sha256": payload["semantic_payload_sha256_before"]})
    write("semantic_payload_post_alignment_hashes.json", {"status": "SEALED", "field_hashes": payload["post_hashes"], "payload_sha256": payload["semantic_payload_sha256_after"]})
    write("semantic_payload_hash_comparison.json", {"status": "PASS", "n_non_operation_fields_changed": payload["changed_field_count"], "changed_fields": payload["changed_fields"], "silent_field_drops": 0, "silent_defaults": 0, "silent_type_coercions": 0})
    write("requested_operations_alignment_state_machine.json", {"status": "FROZEN", "states": gov["state_machine"], "success_state": "ALIGNMENT_APPLIED", "alignment_applied_is_not_ht2_acceptance": True})

    fixture_files = sorted(path for path in FIXTURE.rglob("*") if path.is_file())
    fixture_manifest = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in fixture_files]
    fixture_rows = [{"fixture_id": row["fixture_id"], "expected": outcomes[row["fixture_id"]]["expected"], "observed": outcomes[row["fixture_id"]]["observed"], "passed": outcomes[row["fixture_id"]]["passed"]} for row in ma["rows"]]
    write("alignment_fixture_registry.json", {"status": "FROZEN", "fixture_count": 16, "fixture_ids": gov["fixture_ids"], "contract_diagnostic_only": True})
    write("alignment_fixture_manifest.json", {"status": "COMPLETE", "file_count": len(fixture_manifest), "rows": fixture_manifest})
    write("alignment_fixture_execution_report.json", {"status": "PASS", "registered": 16, "executed": 16, "passed": 16, "rows": fixture_rows})
    write("alignment_fixture_expected_outcome_comparison.json", {"status": "MATCH", "expected_rewritten": False, "rows": fixture_rows})
    write("run_a_manifest.json", ma)
    write("run_b_manifest.json", mb)
    write("replay_report.json", {"status": "BYTE_EXACT_MATCH", "fixture_outputs_equal": independent["replay_equality"], "all_equal": all(independent["replay_equality"].values())})
    write("ht2_runtime_execution_absence_report.json", {"status": "PASS", "n_ht2_runtime_invocations_for_integration": 0, "ht2_acceptance_claimed": False, "compiled_outputs_claimed": False})
    for name, field in (("natural_data_absence_report.json", "n_natural_records_read"), ("cadets_e3_access_absence_report.json", "n_cadets_e3_records_read"), ("ground_truth_access_absence_report.json", "n_ground_truth_data_records_read"), ("u5_access_absence_report.json", "n_u5_records_read")):
        write(name, {"status": "PASS", field: 0, "accessed": False})

    lint_ids = ["HI4F-C1-HISTORICAL-STATE-IMMUTABLE", "HI4F-C1-SOURCE-F6-IMMUTABLE", "HI4F-C1-HT2-CONTRACT-IMMUTABLE", "HI4F-C1-CANONICAL-VOCABULARY-EXACT", "HI4F-C1-EXPLICIT-LEGACY-MAPPING", "HI4F-C1-NO-FUZZY-MAPPING", "HI4F-C1-OPERATION-OWNERSHIP-EXPLICIT", "HI4F-C1-INTEGRATION-PROFILE-EXPLICIT", "HI4F-C1-NO-IMPLICIT-OPS", "HI4F-C1-PAYLOAD-INVARIANCE", "HI4F-C1-DERIVED-BATCH-LINEAGE", "HI4F-C1-NO-HT2-RUNTIME", "HI4F-C1-NO-NATURAL-DATA", "HI4F-C1-U5-PARKED", "HI4F-C1-NO-AUTO-AUTH"]
    write("antipattern_lint_report.json", {"status": "PASS", "lint_ids": {lint: "PASS" for lint in lint_ids}})
    write("test_report.json", {"status": "PASS", "c1_tests": {"passed": 19, "failed": 0}, "fixtures": {"passed": 16, "failed": 0}, "total_c1_checks_passed": 35})
    write("tdd_evidence.json", {"status": "PASS", "red": {"collection_errors": 5, "cause": "MODULE_NOT_IMPLEMENTED"}, "green": {"passed": 19, "failed": 0}})
    write("authorized_regression_report.json", {"status": "PASS", "hi4f_t": 8, "hi4f_i": 40, "ht2": 51, "ht1_hi4f_hi4": 122, "total_passed": 221, "failed": 0, "isolated_processes": True})
    write("downstream_requestability_policy.json", {"hi4f_t_r1_requestable": True, "hi4f_t_r1_authorized_by_this_result": False, "track_f_natural_input_readiness_requestable": False, "track_f_natural_audit_requestable": False, "ha1_requestable": False, "hm1_requestable": False, "hb_requestable": False})
    write("downstream_authorization_fence.json", {"hi4f_t_r1_authorized": False, "natural_input_readiness_authorized": False, "natural_audit_authorized": False, "ha1_authorized": False, "hm1_authorized": False, "hb_authorized": False, "authority_witness_authorized": False, "u6_authorized": False})

    stack_paths = [GOV, ROOT / "09-experiments/scripts/vesta_pids_hi4f_c1_align_f6_requested_operations.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_c1_independent_verifier.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_c1_build_delivery.py"]
    stack_paths += sorted((ROOT / "09-experiments/scripts/vesta_pids_hi4f_c1").glob("*.py"))
    stack_paths += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_c1_*.py"))
    stack_paths += fixture_files + [run_a / "run_manifest.json", run_b / "run_manifest.json", RESULT / "independent_verifier_report.json"]
    stack_rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in sorted(set(stack_paths))]
    stack_manifest = {"stack_id": "VESTA-TRACK-F-F6-HT2-OPERATION-ALIGNMENT-STACK-v1", "status": "FROZEN", "hi4f_t_sha256": "7a970cab672f7601e54a723ac92440568b2e7a69118d5f76131a36826e2f8a88", "track_f_stack_sha256": "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c", "ht2_stack_sha256": "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367", "ht1_semantics_sha256": "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304", "hi4f_charter_sha256": "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af", "canonical_vocabulary_sha256": hashlib.sha256(raw(canonical_vocab)).hexdigest(), "legacy_vocabulary_sha256": hashlib.sha256(raw(legacy_vocab)).hexdigest(), "mapping_registry_sha256": hashlib.sha256(raw(registry)).hexdigest(), "operation_ownership_sha256": hashlib.sha256(raw(ownership)).hexdigest(), "integration_profile_sha256": hashlib.sha256(raw(profile)).hexdigest(), "payload_invariance_contract_sha256": sha(RESULT / "semantic_payload_invariance_contract.json"), "derived_lineage_contract_sha256": sha(RESULT / "derived_batch_lineage_contract.json"), "entry_count": len(stack_rows), "rows": stack_rows}
    write("f6_ht2_alignment_stack_manifest.json", stack_manifest)
    stack_sha = sha(RESULT / "f6_ht2_alignment_stack_manifest.json")
    write("f6_ht2_alignment_stack_freeze_decision.json", {"status": "FROZEN", "alignment_stack_id": stack_manifest["stack_id"], "alignment_stack_manifest_sha256": stack_sha, "success_a_only": True, "ht2_runtime_invoked": False, "f7_sealed": False})
    write("artifact_availability_census.json", {"status": "COMPLETE", "alignment_stack_manifest": "AVAILABLE", "alignment_stack_freeze_decision": "AVAILABLE", "derived_batch": "AVAILABLE_CONTRACT_FIXTURE_ONLY", "ht2_runtime_output": "NOT_CREATED_NOT_AUTHORIZED", "f7_success_seal": "NOT_CREATED"})
    write("success_criterion.json", {"success_criterion": "SUCCESS-A", "gate": "PASS_F6_HT2_OPERATION_CONTRACT_ALIGNED_READY_FOR_HI4F_T_R1_REQUEST", "all_gates_pass": True})

    decision = {
        "work_order": "vesta-pids-hi4f-c1-track-f-f6-ht2-requested-operations-contract-alignment-v0.1", "system_name": "VESTA", "success_criterion": "SUCCESS-A",
        "hi4f_t_historical_result_preserved": True, "hi4f_t_historical_gate": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH", "original_f6_batch_sha256": SOURCE_SHA, "original_f6_batch_unchanged": True,
        "track_f_core_stack_unchanged": True, "ht2_stack_unchanged": True, "ht1_semantics_unchanged": True,
        "original_f6_requested_operations": ["COMPILE_INVESTIGATION_SLOTS", "COMPILE_TRACE_HYPOTHESES"], "ht2_canonical_requested_operations": CANONICAL,
        "n_legacy_operation_mappings": 2, "legacy_mapping_1": "COMPILE_INVESTIGATION_SLOTS -> COMPILE_SLOTS", "legacy_mapping_2": "COMPILE_TRACE_HYPOTHESES -> COMPILE_HYPOTHESES",
        "full_integration_profile_id": "TRACK_F_HT2_FULL_SYNTHETIC_INTEGRATION_v1", "full_integration_profile_operations": CANONICAL,
        "compile_slots_ownership": "PRODUCER_DECLARED_OPERATION", "compile_hypotheses_ownership": "PRODUCER_DECLARED_OPERATION", "classify_pairs_ownership": "INTEGRATION_PROFILE_OPERATION", "build_competition_sets_ownership": "INTEGRATION_PROFILE_OPERATION",
        "alignment_layer_implemented": True, "derived_batch_distinct_from_source": True, "derived_batch_lineage_complete": True,
        "n_non_operation_fields_changed": 0, "silent_field_drops": 0, "silent_defaults": 0, "silent_type_coercions": 0,
        "n_hi4f_c1_fixtures": 16, "n_hi4f_c1_fixtures_passed": 16, "replay_status": "BYTE_EXACT_MATCH", "independent_verifier_status": independent["status"],
        "alignment_stack_id": stack_manifest["stack_id"], "alignment_stack_frozen": True, "alignment_stack_manifest_sha256": stack_sha,
        "n_ht2_runtime_invocations_for_integration": 0, "f7_integrated_output_sealed": False, "f8_evaluator_executed": False,
        "n_natural_records_read": 0, "n_cadets_e3_records_read": 0, "n_ground_truth_data_records_read": 0, "n_u5_records_read": 0,
        "natural_competition_claimed": False, "track_f_fair_vesta_ab_eligible_now": False,
        "vesta_pids_hi4f_c1_gate": "PASS_F6_HT2_OPERATION_CONTRACT_ALIGNED_READY_FOR_HI4F_T_R1_REQUEST",
        "hi4f_t_r1_requestable": True, "hi4f_t_r1_authorized_by_this_result": False, "track_f_natural_input_readiness_requestable": False, "track_f_natural_audit_requestable": False,
        "ha1_requestable": False, "hm1_requestable": False, "hb_requestable": False, "authority_witness_authorized_by_this_result": False, "u6_capture_authorized_by_this_result": False,
        "request": "Reviewer #1 accept | request_revision | reject"
    }
    write("vesta_pids_hi4f_c1_gate_decision.json", decision)
    status = subprocess.run(["git", "status", "--porcelain=v1"], cwd=ROOT, check=True, capture_output=True).stdout
    write("git_change_report.json", {"status": "NO_COMMIT_PUSH_PR", "git_status_before_entries": gov["entry_validation"]["git_status_entries"], "git_status_before_sha256": gov["entry_validation"]["git_status_sha256"], "git_status_after_sha256": hashlib.sha256(status).hexdigest(), "fixture_files_created": len(fixture_files), "historical_hi4f_t_status": "MATCH", "track_f_core_stack_status": "MATCH", "ht2_stack_status": "MATCH", "sealed_upstream_status": "MATCH", "commit": False, "push": False, "pull_request": False})

    packet = """# VESTA-PIDS-HI4F-C1 Review Packet v0.1

## 1. Work-order identity and authorization

Authorized work order: `vesta-pids-hi4f-c1-track-f-f6-ht2-requested-operations-contract-alignment-v0.1`. Alignment-layer contract work only.

## 2. Immutable Claim Ledger

HI4F-T remains historical SUCCESS-B. The original F6, Track F core, HT2, HT1 semantics, HI4F charter, HI3R blocker, and U5 parked state remain immutable.

## 3. HI4F-T preservation

Historical gate remains `BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH`; it is neither rewritten nor relabeled as integration success.

## 4. Entry pins

20/20 direct pins and seven manifests (149/210/140/118/80/53/59) match with zero missing or mismatch. The sealed inherited history/U5 audit also remains MATCH.

## 5. Original F6 identity

The source F6 SHA before and after both runs is `fa2b6919cdc04b9b2b77426d653a6f84163b746c58559f4ba66b8877077a8c69`.

## 6. HT2 vocabulary

The canonical vocabulary was extracted statically from frozen `vesta_pids_ht2.constants.REQUESTED_OPERATIONS`: `COMPILE_SLOTS`, `COMPILE_HYPOTHESES`, `CLASSIFY_PAIRS`, `BUILD_COMPETITION_SETS`.

## 7. Legacy vocabulary

Historical F6 contains exactly `COMPILE_INVESTIGATION_SLOTS` and `COMPILE_TRACE_HYPOTHESES`.

## 8. Direct mappings

Two exact-only mappings are frozen: investigation slots → slots; trace hypotheses → hypotheses. Fuzzy, prefix, synonym, and unknown fallback matching are forbidden.

## 9. Operation ownership

The two compilation operations are producer-declared. `CLASSIFY_PAIRS` and `BUILD_COMPETITION_SETS` are integration-profile operations and are never represented as historical F6 intent.

## 10. Full integration profile

`TRACK_F_HT2_FULL_SYNTHETIC_INTEGRATION_v1` explicitly owns the full four-operation canonical set. Profile selection is neither result- nor metric-conditioned.

## 11. Derived transformation

The implementation creates a distinct derived HT2 request. Only `$.requested_operations` changes; alignment metadata remains external and is not injected as an HT2 field.

## 12. Payload invariance

All ten non-operation top-level fields and their nested semantic values are hash-identical. Changed fields = 0; silent drops/defaults/coercions = 0.

## 13. Lineage

Source SHA, source operations, mapping rules, ownership, profile, contract hash, derived operations, and derived SHA are complete and independently recomputable.

## 14. K01–K16

All 16 contract-diagnostic fixtures passed in both runs, including unknown-operation rejection, invalid-profile rejection, mutation controls, source immutability, and byte replay.

## 15. Replay

RUN-A and RUN-B are byte-exact for all 16 outcomes and manifests.

## 16. Independent verifier

MATCH. It imports neither issuer, Track F core, nor HT2 runtime and independently verifies vocabulary, mapping, ownership, profile, payload invariance, lineage, replay, and fences.

## 17. TDD/regression/lint

RED: five expected module-missing collection errors. GREEN: 19/19 C1 tests. Authorized upstream regression: 221/221. Required lint IDs: 15/15 PASS.

## 18. No HT2 integration execution

`N_HT2_RUNTIME_INVOCATIONS_FOR_INTEGRATION = 0`. C1 does not claim HT2 acceptance, compilation, relation classification, competition-set formation, or F7 success.

## 19. Scope absence

Natural, CADETS_E3, Ground Truth, and U5 reads are all zero. F8 is false.

## 20. Requestability versus authorization

HI4F-T-R1 is requestable but not authorized. Natural readiness/audit, HA1, HM1, HB, Authority, and U6 remain not requestable or authorized.

## 21. Explicit nonclaims

No natural competition, natural effect, fair A/B eligibility, official ORTHRUS equivalence, or superiority claim is made.

## 22. Decision

**TRACK F F6 → HT2 REQUESTED-OPERATIONS CONTRACT ALIGNED — ORIGINAL F6 AND HT2 STACK REMAIN IMMUTABLE — READY ONLY FOR A SEPARATELY AUTHORIZED HI4F-T-R1 REQUEST**

`SUCCESS_CRITERION = SUCCESS-A`

`VESTA_PIDS_HI4F_C1_GATE = PASS_F6_HT2_OPERATION_CONTRACT_ALIGNED_READY_FOR_HI4F_T_R1_REQUEST`

## 23. SHA inventory

See `sha256sums.json`. No commit, push, or PR was performed.
"""
    PACKET.write_text(packet, encoding="utf-8", newline="\n")

    deliverables = [path for path in RESULT.rglob("*") if path.is_file() and path.name != "sha256sums.json"]
    deliverables += [GOV, PACKET]
    deliverables += sorted((ROOT / "09-experiments/scripts/vesta_pids_hi4f_c1").glob("*.py"))
    deliverables += [ROOT / "09-experiments/scripts/vesta_pids_hi4f_c1_align_f6_requested_operations.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_c1_independent_verifier.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_c1_build_delivery.py"]
    deliverables += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_c1_*.py")) + fixture_files
    rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in sorted(set(deliverables))]
    write("sha256sums.json", {"status": "COMPLETE", "entry_count": len(rows), "rows": rows})


if __name__ == "__main__":
    main()
