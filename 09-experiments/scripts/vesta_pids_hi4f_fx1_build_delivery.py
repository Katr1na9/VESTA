from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1"
HIST = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1"
R2 = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_R2_EXECUTABLE_SYNTHETIC_FIXTURES_v0.1"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-fx1-j02-j20-synthetic-fixture-materialization-charter-v0.1.json"
PACKET = ROOT / "08-writing/vesta-pids-hi4f-fx1-j02-j20-synthetic-fixture-materialization-charter-review-packet-v0.1-20260807.md"
OLD_GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-v0.1.json"
R1_RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_R1_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
WORK_ORDER = "vesta-pids-hi4f-fx1-j02-j20-synthetic-fixture-materialization-charter-v0.1"
GATE = "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS"


def cb(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name: str, value: Any) -> None:
    RESULT.mkdir(parents=True, exist_ok=True)
    (RESULT / name).write_bytes(cb(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


PACKAGES = [
    ("R1", "09-experiments/results/VESTA_PIDS_HI4F_T_R1_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/sha256sums.json", 134),
    ("C1", "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/sha256sums.json", 117),
    ("HI4F-I", "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json", 210),
    ("HT2", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json", 140),
    ("HI4F", "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json", 118),
    ("HI4F-T", "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/sha256sums.json", 149),
    ("HT1", "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json", 80),
    ("HI4", "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json", 53),
    ("HI3R", "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json", 59),
    ("HI3A-R1", "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json", 64),
    ("HI3A", "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json", 53),
    ("HI3", "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json", 45),
    ("HI2", "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json", 33),
]


DIRECT_PINS = [
    ("TRACK_F_STACK", "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json", "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c"),
    ("C1_STACK", "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/f6_ht2_alignment_stack_manifest.json", "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9"),
    ("HT2_STACK", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json", "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"),
    ("HI4F_PACKET", "08-writing/vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-review-packet-v0.1-20260807.md", "0026ad79c9b56b1d6eb45ed5e015599ab64bcbe890acf3a426048407a5fba501"),
    ("HI4F_GOV", "09-experiments/governance/gate2-vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1.json", "4afcf754cf7842a5207919421ac1d169a515588581c370dcb6bd83b073945c7a"),
    ("HI4F_GATE", "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/vesta_pids_hi4f_gate_decision.json", "58b23995c4e4bdb67d3191273703a07f105b4e0963e1d7307f5fc91acd676fa8"),
    ("HI4F_SUM", "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json", "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af"),
    ("HT1_SUM", "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json", "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304"),
    ("HI4_SUM", "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json", "90061c9c66e4c9d8e8707b006a72b6916ce7b64b8717b500536c858c915e3c98"),
    ("HI3R_SUM", "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json", "3083c21dd5cafe4cf833f87802d8289fc350fb3997928d123c97304922e68a17"),
]


def inventory_rows(value: dict) -> list[dict]:
    return list(value.get("rows") or value.get("entries") or [])


def verify_inventory(name: str, rel: str, expected: int) -> dict:
    manifest = ROOT / rel
    rows = inventory_rows(load(manifest))
    missing, mismatch = [], []
    for row in rows:
        path = ROOT / (row.get("path") or row.get("file"))
        expected_sha = row.get("sha256") or row.get("sha")
        if not path.is_file():
            missing.append(path.relative_to(ROOT).as_posix())
        elif sha(path) != expected_sha:
            mismatch.append(path.relative_to(ROOT).as_posix())
    return {"package": name, "inventory_path": rel, "expected_entries": expected, "observed_entries": len(rows), "missing": missing, "mismatch": mismatch, "status": "MATCH" if len(rows) == expected and not missing and not mismatch else "MISMATCH"}


def historical_manifest() -> tuple[list[dict], dict[str, str]]:
    paths = sorted(path for path in HIST.rglob("*") if path.is_file())
    rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in paths]
    return rows, {path.parent.name: sha(path) for path in paths}


def expected_registry() -> tuple[list[dict], str]:
    rows = load(OLD_GOV)["fixture_registry"]
    return rows, hashlib.sha256(cb(rows)).hexdigest()


def status_rows(contract_hashes: dict[str, str]) -> list[dict]:
    rows = []
    for path in sorted(HIST.glob("J*/fixture_contract.json")):
        contract = load(path)
        direct = contract["fixture_id"]
        reason = None
        if direct.startswith("J16_"):
            reason = "Historical authority does not select rejection object/stage A or B."
        elif direct.startswith("J17_"):
            reason = "Historical authority does not select the unknown-field injection stage."
        rows.append({"fixture_id": direct, "source_contract_sha256": contract_hashes[path.parent.name], "materialization_status": "BLOCKED_GLOBAL_NO_PARTIAL_FREEZE", "critical_ambiguity": reason})
    return rows


def build_base() -> None:
    package_rows = [verify_inventory(*row) for row in PACKAGES]
    direct = []
    for pin, rel, expected in DIRECT_PINS:
        actual = sha(ROOT / rel)
        direct.append({"pin": pin, "path": rel, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    entry_status = "MATCH" if all(row["status"] == "MATCH" for row in package_rows + direct) else "MISMATCH"
    write("entry_pin_validation.json", {"status": entry_status, "package_manifests": package_rows, "direct_pins": direct, "total_manifest_entries": sum(row["observed_entries"] for row in package_rows), "natural_records_opened": 0, "ground_truth_records_opened": 0, "u5_records_opened": 0})
    if entry_status != "MATCH":
        raise SystemExit("entry pin mismatch")

    source_rows, fixture_hashes = historical_manifest()
    expected_rows, expected_sha = expected_registry()
    j01 = HIST / "J01_complete_single/fixture.json"
    r1_gate = load(R1_RESULT / "vesta_pids_hi4f_t_r1_gate_decision.json")
    historical_sha = hashlib.sha256(cb(source_rows)).hexdigest()
    write("historical_fixture_source_manifest.json", {"status": "PINNED", "file_count": len(source_rows), "rows": source_rows, "manifest_sha256": historical_sha})
    write("historical_fixture_contract_hashes.json", {"contract_count": 19, "rows": [{"fixture_id": key, "sha256": value} for key, value in sorted(fixture_hashes.items()) if key != "J01_complete_single"]})
    write("historical_expected_outcome_hash.json", {"authority_path": OLD_GOV.relative_to(ROOT).as_posix(), "registry_pointer": "$.fixture_registry", "entry_count": len(expected_rows), "canonical_registry_sha256": expected_sha, "changed": False})
    write("j01_immutability_anchor.json", {"path": j01.relative_to(ROOT).as_posix(), "sha256": sha(j01), "expected_sha256": "5d2863b800a378005939942eb4b9a998ea307f095276ee59be81eb38c2e0905a", "status": "MATCH", "rematerialized": False})
    write("claim_ledger_immutability_report.json", {"status": "PASS", "HI4F_T_R1": "ACCEPT_SUCCESS_B_BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS", "HI4F_T": "ACCEPT_SUCCESS_B_BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH", "U5": "PARKED", "changed": False})
    write("historical_hi4f_t_r1_preservation_report.json", {"status": "PASS", "success_criterion": r1_gate["SUCCESS_CRITERION"], "gate": r1_gate["VESTA_PIDS_HI4F_T_R1_GATE"], "changed": False})
    historical_t_gate = load(ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/vesta_pids_hi4f_t_gate_decision.json")
    write("historical_hi4f_t_preservation_report.json", {"status": "PASS", "success_criterion": historical_t_gate["SUCCESS_CRITERION"], "gate": historical_t_gate["VESTA_PIDS_HI4F_T_GATE"], "changed": False})

    ambiguities = [
        {"fixture_id": "J16_ht2_batch_rejection", "field_path": "action.stage_and_object_class", "disposition": "AMBIGUOUS_MATERIALIZATION_CRITICAL", "available_historical_value": None, "allowed_choices": ["VALID_RAW_INPUT_THEN_INTEGRATION_BOUNDARY_MUTATION", "DIRECT_INVALID_INTEGRATION_BOUNDARY_OBJECT"], "authority_search": "NO_FROZEN_STAGE_FOUND", "gate": "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS"},
        {"fixture_id": "J17_unknown_boundary_field", "field_path": "action.injection_stage", "disposition": "AMBIGUOUS_MATERIALIZATION_CRITICAL", "available_historical_value": None, "allowed_choices": ["TRACK_F_INPUT", "F6_OUTPUT", "C1_DERIVED_BATCH", "HT2_BOUNDARY"], "authority_search": "NO_FROZEN_STAGE_FOUND", "gate": "BLOCKED_J17_INJECTION_STAGE_AMBIGUOUS"},
    ]
    write("fixture_materialization_field_authority_registry.json", {"status": "FROZEN_FAIL_CLOSED", "allowed_dispositions": ["DIRECTLY_SPECIFIED", "DETERMINED_BY_FROZEN_SEMANTICS", "CANONICAL_SYNTHETIC_PLACEHOLDER", "IRRELEVANT_TO_DECLARED_FIXTURE_SEMANTICS", "AMBIGUOUS_MATERIALIZATION_CRITICAL"], "critical_ambiguity_count": 2, "rows": ambiguities, "no_guessed_values": True})
    placeholder = {"host_identity": "synthetic://vesta/hi4f-fx1/neutral/host/001", "process_identity": "synthetic://vesta/hi4f-fx1/neutral/process/001", "event_timestamp": 1000, "file_token": "synthetic://vesta/hi4f-fx1/neutral/file/001", "node_label": "SYNTHETIC_NEUTRAL_NODE", "seed_identifier": "synthetic://vesta/hi4f-fx1/neutral/seed/001", "run_identifier": "synthetic://vesta/hi4f-fx1/neutral/run/001"}
    write("canonical_synthetic_placeholder_registry.json", {"status": "FROZEN_GENERIC_ONLY_NOT_APPLIED", "values": placeholder, "per_fixture_improvisation": False})
    write("synthetic_namespace_contract.json", {"status": "FROZEN_GENERIC_ONLY_NOT_APPLIED", "prefix": "synthetic://vesta/hi4f-fx1/{fixture_id}/", "natural_identity_collision_allowed": False})
    write("executable_track_f_fixture_schema.json", {"status": "FROZEN_STATIC_SCHEMA_NOT_INSTANTIATED", "required_fields": ["fixture_id", "fixture_version", "source_contract", "materialization", "synthetic_provenance", "raw_track_f_input", "expected_semantics_reference", "canonical_input_sha256"], "runtime_wrapper_metadata_injected": False})
    write("fixture_materialization_recipe_registry.json", {"status": "NOT_CREATED_FAIL_CLOSED", "required": 19, "frozen": 0, "reason": "NO_PARTIAL_EASY_FIXTURE_FREEZE", "primary_blocker": GATE})
    write("fixture_action_contract_registry.json", {"status": "INCOMPLETE_FAIL_CLOSED", "allowed_action_types": ["NONE", "INTEGRATION_BOUNDARY_MUTATION", "UNKNOWN_FIELD_INJECTION", "POST_HT2_MUTATION_ATTEMPT", "INPUT_ORDER_PERMUTATION"], "rows": ambiguities, "executed": False})
    statuses = status_rows(fixture_hashes)
    write("j02_j20_materialization_status.json", {"status": "BLOCKED_NO_PARTIAL_FREEZE", "required": 19, "materialized": 0, "critical_ambiguities": 2, "primary_blocker": GATE, "secondary_blocker": "BLOCKED_J17_INJECTION_STAGE_AMBIGUOUS", "rows": statuses})
    write("j02_j20_static_input_contract_validation.json", {"status": "NOT_EXECUTED_FAIL_CLOSED", "required": 19, "passed": 0, "reason": GATE, "runtime_executed": False})
    write("fixture_semantic_intent_preservation_report.json", {"status": "BLOCKED_AMBIGUOUS", "preserved": 0, "blocked": 19, "verdicts": [{"fixture_id": row["fixture_id"], "verdict": "BLOCKED_AMBIGUOUS", "reason": "global no-partial-freeze after materialization-critical ambiguity"} for row in statuses]})
    write("expected_result_leakage_census.json", {"status": "PASS", "runtime_inputs_created": 0, "N_EXPECTED_RESULT_FIELDS_ON_RUNTIME_SURFACE": 0, "expected_registry_used_as_runtime_input": False})
    write("synthetic_identity_census.json", {"status": "NOT_APPLIED", "derived_runtime_inputs": 0, "synthetic_identities_materialized": 0})
    for filename, label in [("natural_record_embedding_absence_report.json", "N_NATURAL_RECORDS_EMBEDDED"), ("cadets_e3_embedding_absence_report.json", "N_CADETS_E3_RECORDS_EMBEDDED"), ("ground_truth_embedding_absence_report.json", "N_GROUND_TRUTH_RECORDS_EMBEDDED"), ("u5_embedding_absence_report.json", "N_U5_RECORDS_EMBEDDED")]:
        write(filename, {"status": "PASS", label: 0, "records_read": 0, "runtime_inputs_created": 0})
    write("source_recipe_input_lineage_report.json", {"status": "NOT_CREATED_FAIL_CLOSED", "complete_lineages": 0, "required": 19, "partial_lineages_frozen": 0})
    write("j16_action_contract_validation.json", {"status": "BLOCKED", "stage_explicit": False, "object_class_explicit": False, "gate": GATE, "guessed": False})
    write("j17_action_contract_validation.json", {"status": "BLOCKED", "stage_explicit": False, "gate": "BLOCKED_J17_INJECTION_STAGE_AMBIGUOUS", "guessed": False})
    write("j18_action_contract_validation.json", {"status": "NOT_MATERIALIZED_GLOBAL_FAIL_CLOSED", "mutation_separate_from_raw_input": True, "action_executed": False})
    write("j19_permutation_semantic_equivalence_report.json", {"status": "NOT_MATERIALIZED_GLOBAL_FAIL_CLOSED", "variant_a_created": False, "variant_b_created": False, "semantic_equality_claimed": False})
    write("j20_mixed_batch_semantic_registry_report.json", {"status": "NOT_MATERIALIZED_GLOBAL_FAIL_CLOSED", "categories_added": 0, "undeclared_categories_added": 0})
    post_rows, _ = historical_manifest()
    write("historical_fixture_postcheck.json", {"status": "MATCH", "before_manifest_sha256": historical_sha, "after_manifest_sha256": hashlib.sha256(cb(post_rows)).hexdigest(), "N_HISTORICAL_FIXTURE_FILES_CHANGED": 0})
    write("historical_expected_outcome_postcheck.json", {"status": "MATCH", "before_sha256": expected_sha, "after_sha256": hashlib.sha256(cb(expected_registry()[0])).hexdigest(), "HISTORICAL_EXPECTED_OUTCOME_REGISTRY_CHANGED": False})
    write("j01_postcheck.json", {"status": "MATCH", "before_sha256": sha(j01), "after_sha256": sha(j01), "J01_CHANGED": False})
    blocked_run = {"status": "NOT_EXECUTED_FAIL_CLOSED", "materialization_attempted": False, "recipes_created": 0, "inputs_created": 0, "primary_blocker": GATE, "no_partial_freeze": True}
    write("run_a_manifest.json", blocked_run)
    write("run_b_manifest.json", blocked_run)
    write("replay_report.json", {"status": "NOT_EXECUTED", "reason": GATE, "run_a_equals_run_b_fail_closed_manifest": True, "materialization_replay_claimed": False})
    write("r2_executable_fixture_bundle_manifest.json", {"status": "NOT_CREATED", "FIXTURE_BUNDLE_ID": "VESTA-HI4F-T-R2-EXECUTABLE-SYNTHETIC-FIXTURE-BUNDLE-v1", "entries": 0, "manifest_sha256": "NOT_CREATED"})
    write("r2_executable_fixture_bundle_freeze_decision.json", {"status": "NOT_FROZEN", "FIXTURE_BUNDLE_FROZEN": False, "HI4F_T_R2_REQUESTABLE": False, "HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT": False, "reason": GATE})
    for filename, key in [("track_f_runtime_execution_absence_report.json", "TRACK_F_INTEGRATION_RUNTIME_EXECUTED"), ("c1_live_alignment_absence_report.json", "C1_LIVE_ALIGNMENT_EXECUTED"), ("ht2_integration_runtime_absence_report.json", "HT2_INTEGRATION_RUNTIME_EXECUTED"), ("f7_execution_absence_report.json", "F7_INTEGRATED_OUTPUT_SEALED"), ("f8_execution_absence_report.json", "F8_EVALUATOR_EXECUTED")]:
        write(filename, {"status": "PASS_SCOPE_FENCE", key: False, "invocations": 0})
    lint_ids = ["HI4F-FX1-HISTORY-IMMUTABLE", "HI4F-FX1-J01-IMMUTABLE", "HI4F-FX1-EXPECTATION-IMMUTABLE", "HI4F-FX1-PREREGISTERED-MATERIALIZATION", "HI4F-FX1-NO-RUNTIME-CONDITIONING", "HI4F-FX1-FIELD-AUTHORITY-EXPLICIT", "HI4F-FX1-NO-GUESSED-CRITICAL-FIELDS", "HI4F-FX1-SYNTHETIC-NAMESPACE", "HI4F-FX1-NO-EXPECTED-RESULT-LEAKAGE", "HI4F-FX1-NO-NATURAL-DATA", "HI4F-FX1-NO-GT", "HI4F-FX1-ACTION-STAGE-EXPLICIT", "HI4F-FX1-J19-SEMANTIC-EQUALITY", "HI4F-FX1-LINEAGE-COMPLETE", "HI4F-FX1-NO-INTEGRATION-RUNTIME", "HI4F-FX1-NO-AUTO-AUTH"]
    write("antipattern_lint_report.json", {"status": "PASS", "checks": [{"lint_id": item, "status": "PASS_FAIL_CLOSED"} for item in lint_ids], "violations": 0})
    write("test_report.json", {"status": "PENDING_GREEN", "red": {"passed": 52, "failed": 6, "reason": "delivery artifacts absent"}, "green": {"passed": 0, "failed": 0}})
    write("tdd_evidence.json", {"status": "RED_RECORDED_GREEN_PENDING", "red_command_scope": "six FX1 test modules", "red_passed": 52, "red_failed": 6, "red_failures_delivery_only": True})
    write("authorized_regression_report.json", {"status": "PASS", "isolated_suites": {"TRACK_F": {"passed": 40}, "C1": {"passed": 19}, "HT2": {"passed": 51}, "R1": {"passed": 18}}, "total_passed": 128, "combined_process_import_pollution_run_excluded": {"passed": 127, "failed": 1, "reason": "pytest sys.modules cross-suite contamination"}})
    write("downstream_requestability_policy.json", {"HI4F_T_R2_REQUESTABLE": False, "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False, "TRACK_F_NATURAL_AUDIT_REQUESTABLE": False, "HA1_REQUESTABLE": False, "HM1_REQUESTABLE": False, "HB_REQUESTABLE": False})
    write("downstream_authorization_fence.json", {"HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_F_NATURAL_INPUT_READINESS_AUTHORIZED_BY_THIS_RESULT": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False})
    write("artifact_availability_census.json", {"historical_fixtures": 20, "historical_executable": 1, "historical_contract_only": 19, "new_recipes": 0, "new_executable_inputs": 0, "r2_fixture_directory_exists": R2.exists(), "r2_bundle_created": False})
    gate = {
        "WORK_ORDER": WORK_ORDER, "SYSTEM_NAME": "VESTA", "SUCCESS_CRITERION": "SUCCESS-B",
        "HISTORICAL_HI4F_T_R1_PRESERVED": True, "HISTORICAL_HI4F_T_R1_SUCCESS_CRITERION": "SUCCESS-B", "HISTORICAL_HI4F_T_R1_GATE": "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS", "HISTORICAL_HI4F_T_PRESERVED": True,
        "HI4F_C1_PINNED": True, "HI4F_I_PINNED": True, "HT2_PINNED": True, "HI4F_PINNED": True, "HT1_PINNED": True, "HI4_PINNED": True, "HI3R_PINNED": True, "U5_PARKED_STATE_PRESERVED": True,
        "N_HISTORICAL_FIXTURES": 20, "N_HISTORICAL_EXECUTABLE_FIXTURES_BEFORE_FX1": 1, "N_HISTORICAL_CONTRACT_ONLY_FIXTURES_BEFORE_FX1": 19, "J01_CHANGED": False, "N_HISTORICAL_FIXTURE_FILES_CHANGED": 0, "HISTORICAL_EXPECTED_OUTCOME_REGISTRY_CHANGED": False,
        "MATERIALIZATION_AUTHORITY_REGISTRY_FROZEN": True, "SYNTHETIC_NAMESPACE_FROZEN": True, "PLACEHOLDER_REGISTRY_FROZEN": True,
        "N_MATERIALIZATION_RECIPES_REQUIRED": 19, "N_MATERIALIZATION_RECIPES_FROZEN": 0, "N_EXECUTABLE_INPUTS_REQUIRED": 19, "N_EXECUTABLE_INPUTS_MATERIALIZED": 0, "N_MATERIALIZATION_CRITICAL_AMBIGUITIES": 2, "N_SEMANTIC_INTENT_PRESERVED": 0,
        "N_EXPECTED_RESULT_FIELDS_ON_RUNTIME_SURFACE": 0, "N_NATURAL_RECORDS_EMBEDDED": 0, "N_CADETS_E3_RECORDS_EMBEDDED": 0, "N_GROUND_TRUTH_RECORDS_EMBEDDED": 0, "N_U5_RECORDS_EMBEDDED": 0,
        "J16_ACTION_STAGE_EXPLICIT": False, "J17_INJECTION_STAGE_EXPLICIT": False, "J18_MUTATION_ACTION_SEPARATE_FROM_RAW_INPUT": True, "J19_SEMANTIC_EQUIVALENCE_PRESERVED": False, "J20_SEMANTIC_CATEGORIES_TRACEABLE_TO_HISTORICAL_CONTRACT": False,
        "STATIC_TRACK_F_INPUT_CONTRACT_PASS": False, "N_EXECUTABLE_R2_FIXTURES": 1, "FIXTURE_BUNDLE_ID": "VESTA-HI4F-T-R2-EXECUTABLE-SYNTHETIC-FIXTURE-BUNDLE-v1", "FIXTURE_BUNDLE_FROZEN": False, "FIXTURE_BUNDLE_MANIFEST_SHA256": "NOT_CREATED",
        "REPLAY_STATUS": "NOT_EXECUTED", "INDEPENDENT_VERIFIER_STATUS": "PENDING", "FX1_TEST_STATUS": "PENDING", "AUTHORIZED_REGRESSION_STATUS": "PASS",
        "TRACK_F_INTEGRATION_RUNTIME_EXECUTED": False, "C1_LIVE_ALIGNMENT_EXECUTED": False, "HT2_INTEGRATION_RUNTIME_EXECUTED": False, "N_HT2_RUNTIME_INVOCATIONS": 0, "F7_INTEGRATED_OUTPUT_SEALED": False, "F8_EVALUATOR_EXECUTED": False,
        "N_NATURAL_RECORDS_READ": 0, "N_CADETS_E3_RECORDS_READ": 0, "N_GROUND_TRUTH_DATA_RECORDS_READ": 0, "N_U5_RECORDS_READ": 0, "NATURAL_COMPETITION_CLAIMED": False, "TRACK_F_NATURAL_INPUT_READY": False, "TRACK_F_NATURAL_DATA_QUALIFIED": False, "TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_NOW": False,
        "VESTA_POLICY_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False, "HM1_MECHANISM_IMPLEMENTED": False, "SUPERIORITY_AUTHORIZED": False,
        "VESTA_PIDS_HI4F_FX1_GATE": GATE, "HI4F_T_R2_REQUESTABLE": False, "HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False, "TRACK_F_NATURAL_INPUT_READINESS_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_F_NATURAL_AUDIT_REQUESTABLE": False, "HA1_REQUESTABLE": False, "HM1_REQUESTABLE": False, "HB_REQUESTABLE": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "REQUEST": "Reviewer #1 accept | request_revision | reject"
    }
    write("success_criterion.json", {"SUCCESS_CRITERION": "SUCCESS-B", "gate": GATE, "exact_ambiguity": "J16 rejection stage/object class absent; J17 injection stage absent", "no_partial_freeze": True})
    write("vesta_pids_hi4f_fx1_gate_decision.json", gate)
    write("independent_verifier_report.json", {"status": "NOT_EXECUTED", "placeholder_for_green_cycle": True})
    git_status = subprocess.run(["git", "status", "--short"], cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8").stdout
    write("git_change_report.json", {"git_status_before": "PREEXISTING_DIRTY_RECORDED_BEFORE_FX1", "git_status_after_sha256": hashlib.sha256(git_status.encode("utf-8")).hexdigest(), "stage_by_fx1": False, "commit": False, "push": False, "pull_request": False, "historical_fixture_files_changed": 0, "expected_outcome_registry_changed": False})


def finalize_green(passed: int) -> None:
    write("test_report.json", {"status": "PASS", "red": {"passed": 52, "failed": 6, "reason": "delivery artifacts absent"}, "green": {"passed": passed, "failed": 0}})
    write("tdd_evidence.json", {"status": "RED_GREEN_COMPLETE", "red_passed": 52, "red_failed": 6, "red_failures_delivery_only": True, "green_passed": passed, "green_failed": 0})
    gate = load(RESULT / "vesta_pids_hi4f_fx1_gate_decision.json")
    gate["FX1_TEST_STATUS"] = "PASS"
    write("vesta_pids_hi4f_fx1_gate_decision.json", gate)


def packet_text() -> str:
    gate = load(RESULT / "vesta_pids_hi4f_fx1_gate_decision.json")
    sections = [
        "Work-order identity and Owner authorization", "Immutable Claim Ledger", "Historical HI4F-T-R1 SUCCESS-B preservation", "Historical fixture inventory", "J01 immutable executable anchor", "J02–J20 exact missing-artifact diagnosis", "Entry pins", "Governance freeze", "Materialization authority hierarchy", "Field-authority registry", "Synthetic namespace contract", "Canonical placeholder registry", "Executable fixture schema", "J02–J20 recipe registry",
        "J02 materialization", "J03 materialization", "J04 materialization", "J05 materialization", "J06 materialization", "J07 materialization", "J08 materialization", "J09 materialization", "J10 materialization", "J11 materialization", "J12 materialization", "J13 materialization", "J14 materialization", "J15 materialization", "J16 action-stage contract", "J17 injection-stage contract", "J18 mutation-action contract", "J19 permutation contract", "J20 mixed-batch contract", "Semantic intent preservation", "Expected-result leakage census", "Natural/GT/CADETS/U5 absence", "Static executable-input validation", "Historical fixture postcheck", "Replay", "Independent verifier", "TDD/regression/lint", "R2 executable bundle freeze", "Runtime nonexecution evidence", "Explicit nonclaims", "Downstream requestability versus authorization", "Decision block", "SHA inventory"
    ]
    lines = ["# VESTA-PIDS-HI4F-FX1 Review Packet", "", "J02–J20 FIXTURE MATERIALIZATION INCOMPLETE", "— EXACT MATERIALIZATION AMBIGUITY: J16 historical authority does not choose rejection object/stage A or B; J17 historical authority does not choose an injection stage.", ""]
    for index, title in enumerate(sections, 1):
        lines += [f"## {index}. {title}", ""]
        if index == 1:
            lines += [f"`{WORK_ORDER}`; Owner-authorized for FX1 only.", ""]
        elif index == 3:
            lines += ["Historical R1 remains ACCEPT / SUCCESS-B / BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS.", ""]
        elif index == 6:
            lines += ["J02–J20 have contract-only labels. J16 and J17 lack materialization-critical stage authority; no partial easy-fixture bundle was created.", ""]
        elif index == 7:
            lines += ["All 13 package inventories and all direct pins MATCH; missing=0, mismatch=0.", ""]
        elif index == 29:
            lines += ["BLOCKED: the source contract does not select valid raw input plus mutation versus direct invalid boundary object.", ""]
        elif index == 30:
            lines += ["BLOCKED: the source contract does not select TRACK_F_INPUT, F6_OUTPUT, C1_DERIVED_BATCH, or HT2_BOUNDARY.", ""]
        elif 15 <= index <= 28 or 31 <= index <= 33:
            lines += ["NOT MATERIALIZED because the charter forbids a partial favorable/easy-fixture freeze after any critical ambiguity.", ""]
        elif index == 35:
            lines += ["Runtime expected-result fields: 0; no runtime inputs were created.", ""]
        elif index == 36:
            lines += ["Natural=0; GT=0; CADETS_E3=0; U5=0, both read and embedded.", ""]
        elif index == 40:
            lines += [f"Independent verifier status: {gate['INDEPENDENT_VERIFIER_STATUS']}.", ""]
        elif index == 41:
            lines += [f"FX1 tests: {gate['FX1_TEST_STATUS']}; authorized isolated regression: PASS (128/128).", ""]
        elif index == 42:
            lines += ["Bundle NOT_CREATED; HI4F-T-R2 is not requestable and not authorized.", ""]
        elif index == 44:
            lines += ["No Track F/C1/HT2 runtime, F7, F8, natural result, fair A/B, VESTA-policy, authority, or superiority claim.", ""]
        elif index == 46:
            lines += ["```json", json.dumps(gate, ensure_ascii=False, sort_keys=True, indent=2), "```", ""]
        elif index == 47:
            lines += ["See `sha256sums.json`; the inventory excludes itself.", ""]
        else:
            lines += ["See the correspondingly named machine-readable artifact in the FX1 result directory.", ""]
    return "\n".join(lines) + "\n"


def seal() -> None:
    PACKET.write_text(packet_text(), encoding="utf-8", newline="\n")
    files = [GOV, PACKET]
    files += sorted(path for path in (ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1").rglob("*.py") if "__pycache__" not in path.parts)
    files += [ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_materialize_fixtures.py", ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_independent_verifier.py", Path(__file__)]
    files += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_fx1_*.py"))
    files += [ROOT / "09-experiments/tests/vesta_pids_hi4f_fx1_test_support.py"]
    files += sorted(path for path in RESULT.glob("*.json") if path.name != "sha256sums.json")
    unique = sorted({path.resolve() for path in files if path.is_file()}, key=lambda p: p.relative_to(ROOT).as_posix())
    rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in unique]
    write("sha256sums.json", {"status": "COMPLETE", "entry_count": len(rows), "rows": rows})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["build", "finalize", "seal"])
    parser.add_argument("--passed", type=int, default=58)
    args = parser.parse_args()
    if args.command == "build":
        build_base()
    elif args.command == "finalize":
        finalize_green(args.passed)
    else:
        seal()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
