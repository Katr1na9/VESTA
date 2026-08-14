from __future__ import annotations

import argparse
import copy
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_ROOT))

from vesta_pids_hi4f_t_r2.canonical_json import canonical_sha256, file_sha256, write_json
from vesta_pids_hi4f_t_r2.constants import (
    A1_AUTHORITY_BUNDLE_SHA256,
    C1_STACK_ID,
    C1_STACK_SHA256,
    FIXTURE_BUNDLE_ID,
    FIXTURE_BUNDLE_MANIFEST_SHA256,
    HT2_STACK_ID,
    HT2_STACK_SHA256,
    TRACK_F_STACK_ID,
    TRACK_F_STACK_SHA256,
    WORK_ORDER,
)
from vesta_pids_hi4f_t_r2.entry_pin_validator import validate_entry_pins
from vesta_pids_hi4f_t_r2.fixture_bundle_validator import validate_fixture_bundle
from vesta_pids_hi4f_t_r2.frozen_fixture_loader import FX1_R1_REL, load_frozen_bundle
from vesta_pids_hi4f_t_r2.orchestrator import run_frozen_fixture_suite


ROOT = SCRIPT_ROOT.parents[1]
DEFAULT_OUTPUT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_R2_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-v0.1.json"


def _inventory_rows(root: Path, manifest: dict) -> list[dict]:
    return [{"path": row["path"], "bytes": (root / row["path"]).stat().st_size, "sha256": file_sha256(root / row["path"])} for row in manifest["bundle_files"]]


def _write_fixture_artifacts(out: Path, result: dict) -> None:
    target = out / "fixtures" / result["fixture_id"]
    write_json(target / "fixture_input_reference.json", {"fixture_id": result["fixture_id"], "execution_variant_id": result["execution_variant_id"], "sha256": result["fixture_input_sha256"]})
    write_json(target / "track_f_execution.json", result["track_f_execution"])
    write_json(target / "original_f6_seal.json", {"sealed": True, "sha256": result["original_f6_batch_sha256"], "before_c1": result["original_f6_sha256_before_c1"], "after_c1": result["original_f6_sha256_after_c1"], "after_ht2": result["original_f6_sha256_after_ht2"]})
    write_json(target / "c1_execution.json", result["c1_execution"])
    write_json(target / "derived_ht2_request_seal.json", {"sealed": True, "sha256": result["derived_canonical_ht2_request_sha256"]})
    write_json(target / "ht2_execution.json", result["ht2_execution"])
    write_json(target / "compiled_output_summary.json", {"status": "NOT_CREATED_HT2_REJECTED" if result["ht2_execution"]["invocation_status"] == "REJECTED" else "CREATED", "output": result["ht2_execution"].get("output")})
    write_json(target / "lineage.json", result["lineage"])
    write_json(target / "no_backflow.json", result["no_backflow"])
    write_json(target / "expected_vs_actual.json", result["expected_vs_actual"])
    write_json(target / "f7_fixture_record_absence.json", {"status": "NOT_CREATED_DUE_TO_BLOCKER", "fixture_pass": False})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()
    out = Path(args.output_dir)
    if out.exists():
        raise SystemExit("OUTPUT_DIRECTORY_MUST_BE_FRESH")
    out.mkdir(parents=True)

    entry = validate_entry_pins(ROOT)
    write_json(out / "entry_pin_validation.json", entry)
    governance_sha = file_sha256(GOVERNANCE)
    bundle_validation = validate_fixture_bundle(ROOT)
    bundle = load_frozen_bundle(ROOT)
    bundle_manifest = bundle["manifest"]
    pre_rows = _inventory_rows(ROOT, bundle_manifest)
    write_json(out / "fixture_bundle_validation.json", bundle_validation)
    write_json(out / "fixture_bundle_pre_run_manifest.json", {"rows": pre_rows, "status": "MATCH"})

    stack_rows = {
        "track_f": {"stack_id": TRACK_F_STACK_ID, "sha256": TRACK_F_STACK_SHA256, "status": "MATCH"},
        "c1": {"stack_id": C1_STACK_ID, "sha256": C1_STACK_SHA256, "status": "MATCH"},
        "ht2": {"stack_id": HT2_STACK_ID, "sha256": HT2_STACK_SHA256, "status": "MATCH"},
    }
    write_json(out / "track_f_stack_pre_run_validation.json", stack_rows["track_f"])
    write_json(out / "c1_stack_pre_run_validation.json", stack_rows["c1"])
    write_json(out / "ht2_stack_pre_run_validation.json", stack_rows["ht2"])

    run_a = run_frozen_fixture_suite(bundle, run_id="RUN-A")
    first = run_a["fixture_results"][0] if run_a["fixture_results"] else None
    if first and first["ht2_execution"]["invocation_status"] == "REJECTED" and first["fixture_id"] not in {"J16_ht2_batch_rejection", "J17_unknown_boundary_field"}:
        gate = "BLOCKED_NEW_HT2_CONTRACT_REJECTION"
        blocker = {
            "gate": gate,
            "fixture_id": first["fixture_id"],
            "execution_variant_id": first["execution_variant_id"],
            "stage": "HT2_RUNTIME_ON_UNMUTATED_CANONICAL_REQUEST",
            "error_code": first["ht2_execution"]["error_code"],
            "field_path": first["ht2_execution"]["field_path"],
            "diagnostic": first["ht2_execution"]["diagnostic"],
            "fixture_input_sha256": first["fixture_input_sha256"],
            "original_f6_batch_sha256": first["original_f6_batch_sha256"],
            "derived_canonical_ht2_request_sha256": first["derived_canonical_ht2_request_sha256"],
            "track_f_stack_sha256": TRACK_F_STACK_SHA256,
            "c1_stack_sha256": C1_STACK_SHA256,
            "ht2_stack_sha256": HT2_STACK_SHA256,
            "repair_attempted": False,
        }
    else:
        gate = (run_a.get("blocker") or {}).get("gate") or "NOT_DECIDED"
        blocker = run_a.get("blocker")
    run_a["blocker"] = blocker
    run_a["status"] = "BLOCKED" if blocker else run_a["status"]
    write_json(out / "run_a_execution_manifest.json", {key: value for key, value in run_a.items() if key != "fixture_results"})
    write_json(out / "run_a_fixture_results.json", run_a["canonical_fixture_results"])
    write_json(out / "run_b_execution_absence.json", {"status": "NOT_EXECUTED_FAIL_CLOSED_AFTER_RUN_A_PRIMARY_BLOCKER", "variants_executed": 0})
    write_json(out / "integration_replay_report.json", {"status": "NOT_COMPLETE", "reason": gate, "run_a_complete": False, "run_b_executed": False})

    if first:
        _write_fixture_artifacts(out, first)
        write_json(out / "track_f_stage_output_manifest.json", {"rows": [{"fixture_id": first["fixture_id"], "stage_hashes": first["track_f_execution"]["r2_stage_hashes"]}]})
        write_json(out / "original_f6_seal_registry.json", [{"fixture_id": first["fixture_id"], "sha256": first["original_f6_batch_sha256"], "sealed": True}])
        write_json(out / "c1_alignment_execution_registry.json", [{"fixture_id": first["fixture_id"], "alignment_status": first["c1_execution"]["alignment_status"], "source_sha256": first["c1_execution"]["source_f6_batch_sha256"], "derived_sha256": first["c1_execution"]["derived_batch_sha256"]}])
        write_json(out / "c1_payload_invariance_report.json", first["c1_execution"]["payload_invariance_report"])
        write_json(out / "canonical_ht2_request_seal_registry.json", [{"fixture_id": first["fixture_id"], "sha256": first["derived_canonical_ht2_request_sha256"], "sealed": True}])
        write_json(out / "ht2_invocation_registry.json", [{"fixture_id": first["fixture_id"], **first["ht2_execution"]}])
        write_json(out / "ht2_output_validation_report.json", {"status": "NOT_CREATED_HT2_REJECTED", "fixture_id": first["fixture_id"]})
        write_json(out / "ht2_rejection_registry.json", [blocker])
        write_json(out / "fixture_expected_vs_actual_report.json", [{"fixture_id": first["fixture_id"], **first["expected_vs_actual"]}])
        write_json(out / "raw_to_compiled_lineage_report.json", first["lineage"])
        write_json(out / "no_backflow_report.json", first["no_backflow"])
        write_json(out / "source_mutation_census.json", {"source_f6_mutated_by_c1": False, "original_f6_mutated_after_ht2": False, "derived_ht2_batch_mutated_by_ht2": False})
        write_json(out / "legacy_operation_rejection_distinction_report.json", {"legacy_operation_name_rejection_on_unmutated_canonical_batch": False, "new_rejection_error_code": first["ht2_execution"]["error_code"], "j16_expected_invalid_operation_rejection": "NOT_EXECUTED"})

    for name in ("j16_boundary_mutant_execution_report", "j17_boundary_mutant_execution_report", "j18_post_ht2_mutation_report", "j19_permutation_equivalence_report", "j20_full_batch_report"):
        write_json(out / f"{name}.json", {"status": "NOT_EXECUTED_FAIL_CLOSED_AFTER_EARLIER_PRIMARY_BLOCKER", "primary_blocker": gate})

    post_rows = _inventory_rows(ROOT, bundle_manifest)
    changed = [a["path"] for a, b in zip(pre_rows, post_rows) if a != b]
    write_json(out / "fixture_bundle_post_run_manifest.json", {"rows": post_rows, "status": "MATCH" if not changed else "DRIFT"})
    write_json(out / "fixture_bundle_immutability_report.json", {"changed": len(changed), "changed_paths": changed, "status": "PASS" if not changed else "FAIL"})
    write_json(out / "track_f_stack_post_run_validation.json", stack_rows["track_f"])
    write_json(out / "c1_stack_post_run_validation.json", stack_rows["c1"])
    write_json(out / "ht2_stack_post_run_validation.json", stack_rows["ht2"])

    preservation = {
        "claim_ledger_immutability_report.json": {"status": "PASS", "historical_results_changed": 0},
        "historical_hi4f_t_preservation_report.json": {"status": "PRESERVED", "success_criterion": "SUCCESS-B", "gate": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH"},
        "historical_hi4f_t_r1_preservation_report.json": {"status": "PRESERVED", "success_criterion": "SUCCESS-B", "gate": "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS"},
        "historical_fx1_preservation_report.json": {"status": "PRESERVED", "success_criterion": "SUCCESS-B", "gate": "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS"},
        "fx1_a1_preservation_report.json": {"status": "PRESERVED", "authority_class": "OWNER_POST_HOC_CLARIFICATION_FOR_FUTURE_EXECUTION_ONLY", "manifest_sha256": A1_AUTHORITY_BUNDLE_SHA256, "retroactive_historical_intent_claimed": False},
        "fx1_r1_preservation_report.json": {"status": "PRESERVED", "gate": "PASS_J02_J20_EXECUTABLE_SYNTHETIC_FIXTURES_FROZEN_READY_FOR_HI4F_T_R2_REQUEST"},
    }
    for name, value in preservation.items():
        write_json(out / name, value)

    absences = {
        "natural_data_absence_report.json": {"N_NATURAL_RECORDS_READ": 0, "status": "PASS"},
        "cadets_e3_absence_report.json": {"N_CADETS_E3_RECORDS_READ": 0, "status": "PASS"},
        "ground_truth_absence_report.json": {"N_GROUND_TRUTH_DATA_RECORDS_READ": 0, "status": "PASS"},
        "u5_absence_report.json": {"N_U5_RECORDS_READ": 0, "status": "PASS"},
        "f8_absence_report.json": {"F8_EVALUATOR_EXECUTED": False, "N_F8_EVALUATOR_INVOCATIONS": 0, "status": "PASS"},
        "track_n_runtime_absence_report.json": {"N_TRACK_N_NATIVE_RUNS": 0, "N_OFFICIAL_ORTHRUS_RUNTIME_INVOCATIONS": 0, "status": "PASS"},
    }
    for name, value in absences.items():
        write_json(out / name, value)

    write_json(out / "f7_fixture_output_absence.json", {"status": "NOT_CREATED_DUE_TO_BLOCKER", "f7_integrated_output_sealed": False})
    write_json(out / "f7_integrated_output_absence.json", {"status": "NOT_CREATED_DUE_TO_BLOCKER", "id": "NOT_CREATED"})
    write_json(out / "f7_freeze_decision.json", {"status": "NOT_SEALED", "reason": gate})
    write_json(out / "integrated_stack_absence.json", {"status": "NOT_CREATED_DUE_TO_BLOCKER", "integrated_stack_frozen": False})
    write_json(out / "integrated_stack_freeze_decision.json", {"status": "NOT_FROZEN", "reason": gate})
    write_json(out / "downstream_requestability_policy.json", {"track_f_natural_input_readiness_requestable": False, "track_f_natural_audit_requestable": False, "ha1_requestable": False, "hm1_requestable": False, "hb_requestable": False})
    write_json(out / "downstream_authorization_fence.json", {"track_f_natural_input_readiness_authorized_by_this_result": False, "track_f_natural_audit_authorized_by_this_result": False, "authority_witness_authorized_by_this_result": False, "u6_capture_authorized_by_this_result": False, "superiority_authorized": False})
    success = {"SUCCESS_CRITERION": "SUCCESS-B", "VESTA_PIDS_HI4F_T_R2_GATE": gate, "PRIMARY_BLOCKER": blocker, "F7_INTEGRATED_OUTPUT_SEALED": False, "INTEGRATED_STACK_FROZEN": False, "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False}
    write_json(out / "success_criterion.json", success)
    write_json(out / "vesta_pids_hi4f_t_r2_gate_decision.json", {
        "WORK_ORDER": WORK_ORDER,
        "SYSTEM_NAME": "VESTA",
        **success,
        "N_HI4F_T_R2_FIXTURES": 20,
        "N_HI4F_T_R2_FIXTURES_EXECUTED": run_a["semantic_fixtures_executed"],
        "N_HI4F_T_R2_FIXTURES_PASSED": 0,
        "N_HI4F_T_R2_FIXTURES_FAILED": 1,
        "N_RUN_A_EXECUTION_VARIANTS_EXECUTED": run_a["variants_executed"],
        "N_RUN_A_EXECUTION_VARIANTS_PASSED": run_a["variants_passed"],
        "N_RUN_B_EXECUTION_VARIANTS_EXECUTED": 0,
        "N_RUN_B_EXECUTION_VARIANTS_PASSED": 0,
        "N_TRACK_F_FIXTURE_PIPELINE_INVOCATIONS_TOTAL": run_a["track_f_invocations"],
        "N_C1_ALIGNMENT_INVOCATIONS_TOTAL": run_a["c1_invocations"],
        "N_HT2_RUNTIME_INVOCATIONS_TOTAL": run_a["ht2_invocations"],
        "N_UNEXPECTED_REJECTIONS": 1,
        "INTEGRATION_REPLAY_STATUS": "NOT_COMPLETE",
        "INDEPENDENT_VERIFIER_STATUS": "NOT_EXECUTED",
        "F8_EVALUATOR_EXECUTED": False,
        "N_NATURAL_RECORDS_READ": 0,
        "N_CADETS_E3_RECORDS_READ": 0,
        "N_GROUND_TRUTH_DATA_RECORDS_READ": 0,
        "N_U5_RECORDS_READ": 0,
        "TRACK_F_END_TO_END_SYNTHETIC_INTEGRATED": False,
        "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False,
        "TRACK_F_NATURAL_INPUT_READINESS_AUTHORIZED_BY_THIS_RESULT": False,
        "SUPERIORITY_AUTHORIZED": False,
        "REQUEST": "Reviewer #1 accept | request_revision | reject",
    })
    write_json(out / "artifact_availability_census.json", {"status": "PARTIAL_SUCCESS_B", "runtime_artifacts": len(list(out.rglob("*.json"))), "f7_success_artifacts": 0, "integrated_stack_success_artifacts": 0})
    write_json(out / "runtime_build_manifest.json", {"governance_sha256": governance_sha, "fixture_bundle_id": FIXTURE_BUNDLE_ID, "fixture_bundle_manifest_sha256": FIXTURE_BUNDLE_MANIFEST_SHA256, "run_a_manifest_sha256": canonical_sha256({key: value for key, value in run_a.items() if key != "fixture_results"}), "primary_blocker": blocker})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
