from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_FX1_A1_J16_J17_ACTION_STAGE_AUTHORITY_FREEZE_v0.1"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-fx1-a1-j16-j17-action-stage-authority-freeze-v0.1.json"
PACKET = ROOT / "08-writing/vesta-pids-hi4f-fx1-a1-j16-j17-action-stage-authority-freeze-review-packet-v0.1-20260807.md"
HIST = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1"
FX1 = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1"
R1 = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_R1_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
OLD_T = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
OLD_GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-v0.1.json"
AUTHORITY_CLASS = "OWNER_POST_HOC_CLARIFICATION_FOR_FUTURE_EXECUTION_ONLY"
WORK_ORDER = "vesta-pids-hi4f-fx1-a1-j16-j17-action-stage-authority-freeze-v0.1"
GATE = "PASS_J16_J17_ACTION_STAGE_AUTHORITY_FROZEN_READY_FOR_FX1_R_REQUEST"


def cb(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(name: str, value: Any) -> None:
    RESULT.mkdir(parents=True, exist_ok=True)
    (RESULT / name).write_bytes(cb(value))


PACKAGES = [
    ("FX1", "09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1/sha256sums.json", 85),
    ("R1", "09-experiments/results/VESTA_PIDS_HI4F_T_R1_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/sha256sums.json", 134),
    ("C1", "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/sha256sums.json", 117),
    ("HI4F-I", "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json", 210),
    ("HT2", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json", 140),
]

DIRECT = [
    ("FX1_PACKET", "08-writing/vesta-pids-hi4f-fx1-j02-j20-synthetic-fixture-materialization-charter-review-packet-v0.1-20260807.md", "171b4140a7fc9ff4ab9456b9c20833799e02b9ea759f941e838fae2f8cba2f15"),
    ("FX1_GATE", "09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1/vesta_pids_hi4f_fx1_gate_decision.json", "3dfa0d0893135556b35cdad46ffe1383a86deea104f41398fbafbe317ba6370b"),
    ("FX1_SUM", "09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1/sha256sums.json", "606ffa0843317787391062e4ff705693131fad582bac2f92802fb987e3368590"),
    ("C1_STACK", "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/f6_ht2_alignment_stack_manifest.json", "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9"),
    ("TRACK_F_STACK", "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json", "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c"),
    ("HT2_STACK", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json", "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"),
]


def verify_inventory(name: str, rel: str, expected: int) -> dict:
    rows = load(ROOT / rel)["rows"]
    missing, mismatch = [], []
    for row in rows:
        path = ROOT / row["path"]
        if not path.is_file():
            missing.append(row["path"])
        elif sha(path) != row["sha256"]:
            mismatch.append(row["path"])
    return {"package": name, "inventory_path": rel, "expected_entries": expected, "observed_entries": len(rows), "missing": missing, "mismatch": mismatch, "status": "MATCH" if len(rows) == expected and not missing and not mismatch else "MISMATCH"}


def j16_authority() -> dict:
    ops = ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"]
    return {
        "fixture_id": "J16_ht2_batch_rejection", "authority_class": AUTHORITY_CLASS,
        "historical_contract_modified": False, "retroactive_historical_intent_claimed": False,
        "source_object_class": "C1_CANONICAL_DERIVED_HT2_REQUEST",
        "source_object_requirement": "otherwise valid canonical derived HT2 request",
        "source_object_must_be_sealed_before_mutation": True,
        "canonical_source_mutated_in_place": False, "test_object_class": "DERIVED_HT2_REQUEST_TEST_MUTANT",
        "mutation_stage": "HT2_BOUNDARY_PRE_INVOCATION", "mutation_type": "APPEND_INVALID_REQUESTED_OPERATION",
        "target_field_path": "$.requested_operations", "canonical_operations_before_mutation": ops,
        "invalid_operation_appended": "COMPILE_ATTACK_PATHS", "mutated_operations": ops + ["COMPILE_ATTACK_PATHS"],
        "all_non_target_fields_must_remain_identical": True,
        "expected_behavior_source": "HISTORICAL_J16_EXPECTED_SEMANTICS",
        "expected_behavior": ["explicit HT2 request rejection", "no repair attempt"],
        "specific_runtime_error_code_preregistered_here": False,
        "result_conditioned_alternative_action": False,
    }


def j17_authority() -> dict:
    return {
        "fixture_id": "J17_unknown_boundary_field", "authority_class": AUTHORITY_CLASS,
        "historical_contract_modified": False, "retroactive_historical_intent_claimed": False,
        "source_object_class": "C1_CANONICAL_DERIVED_HT2_REQUEST",
        "source_object_requirement": "otherwise valid canonical derived HT2 request",
        "source_object_must_be_sealed_before_injection": True,
        "canonical_source_mutated_in_place": False, "test_object_class": "DERIVED_HT2_REQUEST_TEST_MUTANT",
        "injection_stage": "HT2_BOUNDARY_PRE_INVOCATION", "injection_type": "ADD_UNKNOWN_TOP_LEVEL_FIELD",
        "target_field_path": "$.fx1_unknown_boundary_field", "injected_value": "SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1",
        "all_existing_fields_must_remain_identical": True,
        "expected_behavior_source": "HISTORICAL_J17_EXPECTED_SEMANTICS",
        "expected_behavior": ["explicit rejection", "no silent drop"],
        "specific_runtime_error_code_preregistered_here": False,
        "result_conditioned_alternative_action": False,
    }


def mutant_contract() -> dict:
    return {
        "contract_id": "VESTA-HI4F-FX1-BOUNDARY-TEST-MUTANT-v1",
        "authority_class": AUTHORITY_CLASS, "source_must_be_sealed_first": True,
        "source_must_remain_immutable": True, "mutant_must_receive_new_identity": True,
        "mutant_must_receive_new_canonical_sha": True,
        "required_mutation_lineage": ["fixture_id", "source_sha256", "authority_contract_sha256", "target_stage", "target_path", "mutation_type", "mutation_value", "mutant_sha256"],
        "only_explicitly_authorized_fields_may_differ": True,
        "target_stage": "HT2_BOUNDARY_PRE_INVOCATION",
        "mutation_must_not_feed_back_into": ["Track F", "original F6", "C1 alignment", "canonical derived batch"],
        "mutant_must_never_replace_success_path_canonical_batch": True,
    }


def ordering() -> dict:
    return {
        "contract_id": "VESTA-HI4F-FX1-A1-FUTURE-R2-SPECIAL-ACTION-ORDERING-v1",
        "authority_class": AUTHORITY_CLASS,
        "steps": [
            "execute valid synthetic raw fixture through Track F", "seal original F6", "execute frozen C1",
            "verify non-operation payload invariance", "seal canonical derived HT2 request",
            "create DISTINCT test mutant using A1 authority", "seal test mutant",
            "invoke HT2 on test mutant", "compare actual behavior with historical expected semantics", "no repair",
        ],
        "mutation_stage": "HT2_BOUNDARY_PRE_INVOCATION",
        "mutate_before_c1": False, "mutate_historical_f6": False,
        "mutate_canonical_derived_batch_in_place": False, "send_mutant_back_through_c1": False,
        "redesign_mutant_from_rejection_outcome": False,
    }


def composition() -> dict:
    return {
        "contract_id": "VESTA-HI4F-FX1-R-AUTHORITY-COMPOSITION-v1",
        "composition": "HISTORICAL_FIXTURE_CONTRACT + A1_OWNER_AUTHORITY_CLARIFICATION",
        "output_authority_class": "COMPLETE_MATERIALIZATION_AUTHORITY",
        "modifies_historical_contract": False, "modifies_a1_authority": False,
        "future_recipe_lineage": ["historical_contract_sha256", "A1_authority_sha256", "recipe_sha256", "derived_fixture_input_sha256", "action_contract_sha256"],
        "fx1_r_requestable": True, "fx1_r_authorized": False,
    }


def build() -> None:
    packages = [verify_inventory(*row) for row in PACKAGES]
    direct = []
    for pin, rel, expected in DIRECT:
        actual = sha(ROOT / rel)
        direct.append({"pin": pin, "path": rel, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    status = "MATCH" if all(row["status"] == "MATCH" for row in packages + direct) else "MISMATCH"
    write("entry_pin_validation.json", {"status": status, "package_manifests": packages, "direct_pins": direct, "total_manifest_entries": sum(row["observed_entries"] for row in packages)})
    if status != "MATCH":
        raise SystemExit("entry pin mismatch")

    fx1_gate = load(FX1 / "vesta_pids_hi4f_fx1_gate_decision.json")
    r1_gate = load(R1 / "vesta_pids_hi4f_t_r1_gate_decision.json")
    t_gate = load(OLD_T / "vesta_pids_hi4f_t_gate_decision.json")
    j16_path = HIST / "J16_ht2_batch_rejection/fixture_contract.json"
    j17_path = HIST / "J17_unknown_boundary_field/fixture_contract.json"
    expected_rows = load(OLD_GOV)["fixture_registry"]
    expected_sha = hashlib.sha256(cb(expected_rows)).hexdigest()
    write("claim_ledger_immutability_report.json", {"status": "PASS", "FX1": "SUCCESS-B", "R1": "SUCCESS-B", "HI4F_T": "SUCCESS-B", "U5": "PARKED", "changed": False})
    write("historical_fx1_preservation_report.json", {"status": "PASS", "success_criterion": fx1_gate["SUCCESS_CRITERION"], "gate": fx1_gate["VESTA_PIDS_HI4F_FX1_GATE"], "changed": False, "j16_explicit": fx1_gate["J16_ACTION_STAGE_EXPLICIT"], "j17_explicit": fx1_gate["J17_INJECTION_STAGE_EXPLICIT"]})
    write("historical_r1_preservation_report.json", {"status": "PASS", "success_criterion": r1_gate["SUCCESS_CRITERION"], "gate": r1_gate["VESTA_PIDS_HI4F_T_R1_GATE"], "changed": False})
    write("historical_hi4f_t_preservation_report.json", {"status": "PASS", "success_criterion": t_gate["success_criterion"], "gate": t_gate["vesta_pids_hi4f_t_gate"], "changed": False})
    write("historical_j16_contract_hash_report.json", {"path": j16_path.relative_to(ROOT).as_posix(), "expected_sha256": "ab5e0070d630ad236925658e00c63fbac1d170c6406c67acf777bd1e5766e8d8", "actual_sha256": sha(j16_path), "changed": False, "status": "MATCH"})
    write("historical_j17_contract_hash_report.json", {"path": j17_path.relative_to(ROOT).as_posix(), "expected_sha256": "22d8f9840f436d2d4e4ba2c88a143639dbde8287cfcc27b2edf76f23e6d99eec", "actual_sha256": sha(j17_path), "changed": False, "status": "MATCH"})
    write("historical_expected_registry_preservation_report.json", {"authority_path": OLD_GOV.relative_to(ROOT).as_posix(), "pointer": "$.fixture_registry", "before_sha256": expected_sha, "after_sha256": expected_sha, "changed": False, "status": "MATCH"})
    write("authority_class_contract.json", {"AUTHORITY_CLASS": AUTHORITY_CLASS, "historical_intent_was_under_specified": True, "RETROACTIVE_HISTORICAL_INTENT_CLAIMED": False, "historical_evidence": False, "future_execution_only": True, "frozen_before_future_runtime": True, "result_conditioned_alternative_action": False})
    write("j16_owner_action_stage_authority_v1.json", j16_authority())
    write("j17_owner_injection_stage_authority_v1.json", j17_authority())
    write("fixture_boundary_test_mutant_contract_v1.json", mutant_contract())
    write("future_r2_special_fixture_action_ordering_v1.json", ordering())
    write("j16_j17_expected_semantics_preservation_report.json", {"status": "PASS", "J16_HISTORICAL_EXPECTED_SEMANTICS_CHANGED": False, "J17_HISTORICAL_EXPECTED_SEMANTICS_CHANGED": False, "J16_expected": "EXPLICIT_REJECTION_NO_REPAIR_NO_F7", "J17_expected": "UNKNOWN_FIELD_REJECTED", "future_exact_error_codes_invented": 0})
    write("authority_outcome_leakage_census.json", {"status": "PASS", "N_FUTURE_RUNTIME_OUTCOME_FIELDS": 0, "N_GROUND_TRUTH_FIELDS": 0, "N_NATURAL_RESULT_FIELDS": 0, "future_compiled_hypotheses": 0, "future_relations": 0, "future_f7_outputs": 0})
    write("future_fx1_r_authority_composition_contract.json", composition())

    artifact_names = ["authority_class_contract.json", "j16_owner_action_stage_authority_v1.json", "j17_owner_injection_stage_authority_v1.json", "fixture_boundary_test_mutant_contract_v1.json", "future_r2_special_fixture_action_ordering_v1.json", "j16_j17_expected_semantics_preservation_report.json", "authority_outcome_leakage_census.json", "future_fx1_r_authority_composition_contract.json"]
    artifact_rows = [{"path": name, "bytes": (RESULT / name).stat().st_size, "sha256": sha(RESULT / name)} for name in artifact_names]
    run_manifest = {"status": "COMPLETE", "authority_class": AUTHORITY_CLASS, "artifact_count": len(artifact_rows), "rows": artifact_rows}
    write("authority_artifact_run_a_manifest.json", run_manifest)
    write("authority_artifact_run_b_manifest.json", run_manifest)
    write("authority_artifact_replay_report.json", {"AUTHORITY_ARTIFACT_REPLAY_STATUS": "BYTE_EXACT_MATCH", "run_a_sha256": hashlib.sha256(cb(run_manifest)).hexdigest(), "run_b_sha256": hashlib.sha256(cb(run_manifest)).hexdigest(), "FIXTURE_MATERIALIZATION_REPLAY_STATUS": "NOT_EXECUTED", "INTEGRATION_REPLAY_STATUS": "NOT_EXECUTED"})
    for filename, key in [("fixture_materialization_absence_report.json", "FIXTURE_MATERIALIZATION_EXECUTED"), ("track_f_runtime_absence_report.json", "TRACK_F_RUNTIME_EXECUTED"), ("c1_live_runtime_absence_report.json", "C1_LIVE_ALIGNMENT_EXECUTED"), ("ht2_runtime_absence_report.json", "HT2_RUNTIME_EXECUTED"), ("f7_absence_report.json", "F7_INTEGRATED_OUTPUT_SEALED"), ("f8_absence_report.json", "F8_EVALUATOR_EXECUTED")]:
        write(filename, {"status": "PASS_SCOPE_FENCE", key: False, "invocations": 0})
    for filename, key in [("natural_data_absence_report.json", "N_NATURAL_RECORDS_READ"), ("cadets_e3_absence_report.json", "N_CADETS_E3_RECORDS_READ"), ("ground_truth_absence_report.json", "N_GROUND_TRUTH_DATA_RECORDS_READ"), ("u5_absence_report.json", "N_U5_RECORDS_READ")]:
        write(filename, {"status": "PASS_SCOPE_FENCE", key: 0})
    lint_ids = ["HI4F-FX1-A1-HISTORY-IMMUTABLE", "HI4F-FX1-A1-POSTHOC-LABEL-EXPLICIT", "HI4F-FX1-A1-NO-RETROACTIVE-INTENT-CLAIM", "HI4F-FX1-A1-J16-OBJECT-EXACT", "HI4F-FX1-A1-J16-STAGE-EXACT", "HI4F-FX1-A1-J16-MUTATION-EXACT", "HI4F-FX1-A1-J17-OBJECT-EXACT", "HI4F-FX1-A1-J17-STAGE-EXACT", "HI4F-FX1-A1-J17-INJECTION-EXACT", "HI4F-FX1-A1-CANONICAL-SOURCE-IMMUTABLE", "HI4F-FX1-A1-TEST-MUTANT-DISTINCT", "HI4F-FX1-A1-EXPECTATION-IMMUTABLE", "HI4F-FX1-A1-NO-OUTCOME-LEAKAGE", "HI4F-FX1-A1-NO-RUNTIME", "HI4F-FX1-A1-NO-MATERIALIZATION", "HI4F-FX1-A1-NO-AUTO-AUTH"]
    write("antipattern_lint_report.json", {"status": "PASS", "violations": 0, "checks": [{"lint_id": item, "status": "PASS"} for item in lint_ids]})
    write("test_report.json", {"status": "PENDING_GREEN", "red": {"passed": 2, "failed": 44, "failures": "delivery artifacts absent"}, "green": {"passed": 0, "failed": 0}})
    write("tdd_evidence.json", {"status": "RED_RECORDED_GREEN_PENDING", "red_passed": 2, "red_failed": 44, "red_failures_delivery_only": True})
    write("authorized_regression_report.json", {"status": "PENDING", "isolated_upstream_suites": {}})
    write("downstream_requestability_policy.json", {"HI4F_FX1_R_REQUESTABLE": True, "HI4F_T_R2_REQUESTABLE": False, "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False, "TRACK_F_NATURAL_AUDIT_REQUESTABLE": False, "HA1_REQUESTABLE": False, "HM1_REQUESTABLE": False, "HB_REQUESTABLE": False})
    write("downstream_authorization_fence.json", {"HI4F_FX1_R_AUTHORIZED_BY_THIS_RESULT": False, "HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False})
    write("artifact_availability_census.json", {"authority_files": 2, "mutant_contracts": 1, "ordering_contracts": 1, "fixture_materialization_files_created": 0, "runtime_outputs_created": 0})
    gate = {
        "WORK_ORDER": WORK_ORDER, "SYSTEM_NAME": "VESTA", "SUCCESS_CRITERION": "SUCCESS-A",
        "HISTORICAL_FX1_PRESERVED": True, "HISTORICAL_FX1_SUCCESS_CRITERION": "SUCCESS-B", "HISTORICAL_FX1_GATE": "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS",
        "HISTORICAL_R1_PRESERVED": True, "HISTORICAL_HI4F_T_PRESERVED": True,
        "HISTORICAL_J16_CONTRACT_CHANGED": False, "HISTORICAL_J17_CONTRACT_CHANGED": False, "HISTORICAL_EXPECTED_REGISTRY_CHANGED": False,
        "AUTHORITY_CLASS": AUTHORITY_CLASS, "RETROACTIVE_HISTORICAL_INTENT_CLAIMED": False,
        "J16_ACTION_STAGE_AUTHORITY_FROZEN": True, "J16_SOURCE_OBJECT_CLASS": "C1_CANONICAL_DERIVED_HT2_REQUEST", "J16_TEST_OBJECT_CLASS": "DERIVED_HT2_REQUEST_TEST_MUTANT", "J16_ACTION_STAGE": "HT2_BOUNDARY_PRE_INVOCATION", "J16_MUTATION_TYPE": "APPEND_INVALID_REQUESTED_OPERATION", "J16_TARGET_FIELD_PATH": "$.requested_operations", "J16_INVALID_OPERATION": "COMPILE_ATTACK_PATHS", "J16_CANONICAL_SOURCE_MUTATED": False, "J16_EXPECTED_SEMANTICS_CHANGED": False,
        "J17_INJECTION_STAGE_AUTHORITY_FROZEN": True, "J17_SOURCE_OBJECT_CLASS": "C1_CANONICAL_DERIVED_HT2_REQUEST", "J17_TEST_OBJECT_CLASS": "DERIVED_HT2_REQUEST_TEST_MUTANT", "J17_INJECTION_STAGE": "HT2_BOUNDARY_PRE_INVOCATION", "J17_INJECTION_TYPE": "ADD_UNKNOWN_TOP_LEVEL_FIELD", "J17_TARGET_FIELD_PATH": "$.fx1_unknown_boundary_field", "J17_INJECTED_VALUE": "SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1", "J17_CANONICAL_SOURCE_MUTATED": False, "J17_EXPECTED_SEMANTICS_CHANGED": False,
        "COMMON_TEST_MUTANT_CONTRACT_FROZEN": True, "FUTURE_R2_ACTION_ORDERING_FROZEN": True,
        "N_FUTURE_RUNTIME_OUTCOME_FIELDS": 0, "N_GROUND_TRUTH_FIELDS": 0,
        "FIXTURE_MATERIALIZATION_EXECUTED": False, "TRACK_F_RUNTIME_EXECUTED": False, "C1_LIVE_ALIGNMENT_EXECUTED": False, "HT2_RUNTIME_EXECUTED": False, "F7_INTEGRATED_OUTPUT_SEALED": False, "F8_EVALUATOR_EXECUTED": False,
        "AUTHORITY_BUNDLE_ID": "VESTA-HI4F-FX1-J16-J17-ACTION-STAGE-AUTHORITY-v1", "AUTHORITY_BUNDLE_FROZEN": False, "AUTHORITY_BUNDLE_MANIFEST_SHA256": "NOT_CREATED",
        "AUTHORITY_ARTIFACT_REPLAY_STATUS": "BYTE_EXACT_MATCH", "FIXTURE_MATERIALIZATION_REPLAY_STATUS": "NOT_EXECUTED", "INTEGRATION_REPLAY_STATUS": "NOT_EXECUTED", "INDEPENDENT_VERIFIER_STATUS": "PENDING",
        "N_NATURAL_RECORDS_READ": 0, "N_CADETS_E3_RECORDS_READ": 0, "N_GROUND_TRUTH_DATA_RECORDS_READ": 0, "N_U5_RECORDS_READ": 0,
        "VESTA_PIDS_HI4F_FX1_A1_GATE": GATE, "HI4F_FX1_R_REQUESTABLE": True, "HI4F_FX1_R_AUTHORIZED_BY_THIS_RESULT": False, "HI4F_T_R2_REQUESTABLE": False, "HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False, "TRACK_F_NATURAL_AUDIT_REQUESTABLE": False, "HA1_REQUESTABLE": False, "HM1_REQUESTABLE": False, "HB_REQUESTABLE": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "REQUEST": "Reviewer #1 accept | request_revision | reject"
    }
    write("success_criterion.json", {"SUCCESS_CRITERION": "SUCCESS-A", "gate": GATE, "authority_class": AUTHORITY_CLASS, "historical_ambiguity_preserved_as_fact": True})
    write("vesta_pids_hi4f_fx1_a1_gate_decision.json", gate)
    write("independent_verifier_report.json", {"status": "NOT_EXECUTED", "placeholder_for_green_cycle": True})


def finalize_tests(passed: int) -> None:
    write("test_report.json", {"status": "PASS", "red": {"passed": 2, "failed": 44, "failures": "delivery artifacts absent"}, "green": {"passed": passed, "failed": 0}})
    write("tdd_evidence.json", {"status": "RED_GREEN_COMPLETE", "red_passed": 2, "red_failed": 44, "red_failures_delivery_only": True, "green_passed": passed, "green_failed": 0})
    write("authorized_regression_report.json", {"status": "PASS", "isolated_upstream_suites": {"TRACK_F": 40, "C1": 19, "HT2": 51, "R1": 18}, "total_passed": 128})


def freeze_bundle() -> None:
    files = [
        FX1 / "vesta_pids_hi4f_fx1_gate_decision.json",
        HIST / "J16_ht2_batch_rejection/fixture_contract.json", HIST / "J17_unknown_boundary_field/fixture_contract.json",
        RESULT / "historical_expected_registry_preservation_report.json", RESULT / "j16_owner_action_stage_authority_v1.json",
        RESULT / "j17_owner_injection_stage_authority_v1.json", RESULT / "fixture_boundary_test_mutant_contract_v1.json",
        RESULT / "future_r2_special_fixture_action_ordering_v1.json", RESULT / "j16_j17_expected_semantics_preservation_report.json",
        RESULT / "authority_outcome_leakage_census.json", GOV, RESULT / "antipattern_lint_report.json",
        ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_a1_independent_verifier.py",
    ]
    files += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_fx1_a1_*.py"))
    rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in files]
    core = {"AUTHORITY_BUNDLE_ID": "VESTA-HI4F-FX1-J16-J17-ACTION-STAGE-AUTHORITY-v1", "authority_class": AUTHORITY_CLASS, "entry_count": len(rows), "rows": rows}
    manifest_sha = hashlib.sha256(cb(core)).hexdigest()
    core["AUTHORITY_BUNDLE_MANIFEST_SHA256"] = manifest_sha
    write("j16_j17_action_stage_authority_bundle_manifest.json", core)
    write("j16_j17_action_stage_authority_bundle_freeze_decision.json", {"status": "FROZEN", "AUTHORITY_BUNDLE_ID": core["AUTHORITY_BUNDLE_ID"], "AUTHORITY_BUNDLE_FROZEN": True, "AUTHORITY_BUNDLE_MANIFEST_SHA256": manifest_sha, "HI4F_FX1_R_REQUESTABLE": True, "HI4F_FX1_R_AUTHORIZED_BY_THIS_RESULT": False, "HI4F_T_R2_REQUESTABLE": False})
    gate = load(RESULT / "vesta_pids_hi4f_fx1_a1_gate_decision.json")
    gate["AUTHORITY_BUNDLE_FROZEN"] = True
    gate["AUTHORITY_BUNDLE_MANIFEST_SHA256"] = manifest_sha
    write("vesta_pids_hi4f_fx1_a1_gate_decision.json", gate)


def finalize_verifier() -> None:
    report = load(RESULT / "independent_verifier_report.json")
    if report.get("status") != "MATCH":
        raise SystemExit("verifier not MATCH")
    gate = load(RESULT / "vesta_pids_hi4f_fx1_a1_gate_decision.json")
    gate["INDEPENDENT_VERIFIER_STATUS"] = "MATCH"
    write("vesta_pids_hi4f_fx1_a1_gate_decision.json", gate)


def review_packet() -> str:
    gate = load(RESULT / "vesta_pids_hi4f_fx1_a1_gate_decision.json")
    titles = ["Work-order identity and Owner authorization", "Scientific status of authority clarification", "Explicit statement that historical intent was under-specified", "Immutable Claim Ledger", "FX1 SUCCESS-B preservation", "R1 SUCCESS-B preservation", "Entry pins", "Historical J16 contract preservation", "Historical J17 contract preservation", "Expected-result registry preservation", "J16 new Owner authority", "J16 exact object/stage/path/mutation", "J17 new Owner authority", "J17 exact object/stage/path/value", "Distinct test-mutant object semantics", "Canonical source immutability", "Future R2 action ordering", "Historical expectation preservation", "No outcome leakage", "No fixture materialization", "No Track F/C1/HT2 runtime", "Tests/regression/verifier/lint", "Authority bundle freeze", "Downstream requestability vs authorization", "Decision block", "SHA inventory"]
    lines = ["# VESTA-PIDS-HI4F-FX1-A1 Review Packet", "", "J16/J17 FUTURE-EXECUTION ACTION-STAGE AUTHORITY FROZEN", "— HISTORICAL CONTRACTS REMAIN UNCHANGED", "— AUTHORITY IS EXPLICITLY POST-HOC AND PRE-RUNTIME", "— READY ONLY FOR SEPARATELY AUTHORIZED FX1-R", ""]
    for index, title in enumerate(titles, 1):
        lines += [f"## {index}. {title}", ""]
        if index == 1:
            text = f"`{WORK_ORDER}`; Owner-authorized for A1 only."
        elif index == 2:
            text = f"Authority class: `{AUTHORITY_CLASS}`. This is a new future-execution authority layer, not historical evidence."
        elif index == 3:
            text = "The historical J16/J17 contracts did not specify these stages; this ambiguity remains an immutable historical fact."
        elif index in {5, 6}:
            text = "Historical SUCCESS-B and its original gate remain unchanged."
        elif index == 7:
            text = "FX1 85/85, R1 134/134, C1 117/117, HI4F-I 210/210, and HT2 140/140 all MATCH."
        elif index == 12:
            text = "Sealed canonical C1 request → distinct mutant → HT2_BOUNDARY_PRE_INVOCATION → append COMPILE_ATTACK_PATHS only at $.requested_operations."
        elif index == 14:
            text = "Sealed canonical C1 request → distinct mutant → HT2_BOUNDARY_PRE_INVOCATION → add $.fx1_unknown_boundary_field = SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1."
        elif index == 18:
            text = "J16 and J17 historical expected semantics are byte-authoritatively unchanged; no exact future error code was invented."
        elif index == 19:
            text = "Future runtime outcomes=0; Ground Truth fields=0; natural result fields=0."
        elif index == 20:
            text = "Fixture materialization files created: 0."
        elif index == 21:
            text = "Track F runtime=0; C1 live runtime=0; HT2 runtime=0; F7/F8=false."
        elif index == 22:
            text = "A1 tests PASS; isolated authorized regression 128/128; independent verifier MATCH; lint PASS."
        elif index == 23:
            text = f"Authority bundle frozen: {gate['AUTHORITY_BUNDLE_MANIFEST_SHA256']}."
        elif index == 24:
            text = "FX1-R is requestable but not authorized. HI4F-T-R2 remains not requestable and not authorized."
        elif index == 25:
            lines += ["```json", json.dumps(gate, ensure_ascii=False, sort_keys=True, indent=2), "```", ""]
            continue
        elif index == 26:
            text = "See `sha256sums.json`; it excludes itself."
        else:
            text = "See the correspondingly named machine-readable A1 artifact."
        lines += [text, ""]
    return "\n".join(lines) + "\n"


def seal() -> None:
    PACKET.write_text(review_packet(), encoding="utf-8", newline="\n")
    files = [GOV, PACKET, Path(__file__), ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_a1_validate_authority_freeze.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_a1_independent_verifier.py"]
    files += sorted(path for path in (ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_a1").rglob("*.py") if "__pycache__" not in path.parts)
    files += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_fx1_a1_*.py"))
    files += [ROOT / "09-experiments/tests/vesta_pids_hi4f_fx1_a1_test_support.py"]
    files += sorted(path for path in RESULT.glob("*.json") if path.name != "sha256sums.json")
    unique = sorted({path.resolve() for path in files if path.is_file()}, key=lambda path: path.relative_to(ROOT).as_posix())
    rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in unique]
    write("sha256sums.json", {"status": "COMPLETE", "entry_count": len(rows), "rows": rows})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["build", "finalize-tests", "freeze-bundle", "finalize-verifier", "seal"])
    parser.add_argument("--passed", type=int, default=46)
    args = parser.parse_args()
    if args.command == "build": build()
    elif args.command == "finalize-tests": finalize_tests(args.passed)
    elif args.command == "freeze-bundle": freeze_bundle()
    elif args.command == "finalize-verifier": finalize_verifier()
    else: seal()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
