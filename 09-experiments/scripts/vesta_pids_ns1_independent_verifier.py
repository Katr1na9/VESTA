from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


EXPECTED_GATE = "PASS_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSED"
EXPECTED_CLASS = "WSL_VM_HOST_TERMINATION_PROVEN"


def load(root: Path, name: str) -> dict[str, Any]:
    return json.loads((root / name).read_text(encoding="utf-8"))


def verify(result: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    pins = load(result, "entry_pin_validation.json")
    plan = load(result, "outcome_blind_diagnosis_plan.json")
    forensic = load(result, "np2_termination_forensic_extract.json")
    contrast = load(result, "np2_vs_nc1_failure_mode_contrast.json")
    chronology = load(result, "dxgkrnl_chronology_extract.json")
    windows = load(result, "windows_event_log_extract.json")
    hyperv = load(result, "wsl_lxss_hyperv_log_extract.json")
    kernel = load(result, "kernel_journal_extended_extract.json")
    host = load(result, "host_ram_pagefile_pressure_report.json")
    vm = load(result, "wsl_vm_termination_restart_evidence.json")
    process = load(result, "process_tree_wrapper_loss_report.json")
    postgres = load(result, "postgres_state_at_or_after_failure.json")
    gpu = load(result, "gpu_cuda_health_census.json")
    allocation = load(result, "gpu_allocation_state_report.json")
    rerun = load(result, "diagnostic_track_n_rerun_skipped.json")
    attribution = load(result, "termination_attribution_report.json")
    recommendation = load(result, "next_branch_recommendation.json")
    nonclaims = load(result, "ns1_non_claims.json")
    resources = load(result, "resource_increase_not_applied_attestation.json")
    fence = load(result, "runtime_invocation_fence.json")
    decision = load(result, "vesta_pids_ns1_gate_decision.json")

    journal_text = "\n".join(kernel.get("extended_lines", [])).lower()
    explicit_oom = ("global_oom" in journal_text or "out of memory" in journal_text) or (
        "killed process" in journal_text and "python" in journal_text
    )
    old_events = vm.get("host_hyperv_old_vm_disconnect_delete_events", [])
    new_events = vm.get("host_hyperv_new_vm_create_events", [])
    old_valid = bool(old_events) and all(
        "2026-08-11T15:38:30" <= row.get("Time", "") < "2026-08-11T15:39:00"
        and row.get("Id") in {69, 71, 233, 234}
        and any(token in (row.get("Message") or "").lower() for token in ("disconnect", "delete"))
        for row in old_events
    )
    new_valid = bool(new_events) and all(
        row.get("Time", "") >= "2026-08-11T15:39:00"
        and row.get("Id") in {67, 102, 232, 233}
        and any(token in (row.get("Message") or "").lower() for token in ("create", "connect", "loaded"))
        for row in new_events
    )
    check("PINS_11_OF_11", pins.get("status") == "MATCH" and pins.get("n_pins") == 11 and pins.get("n_mismatch") == 0, [pins.get("n_pins"), pins.get("n_mismatch")])
    check("FREEZE_BEFORE_OBSERVE", plan.get("additional_platform_sources_observed_before_freeze") is False and plan.get("status") == "FROZEN_BEFORE_ADDITIONAL_SOURCE_OBSERVATION", plan.get("status"))
    check("NP2_NON_OOM_PRESERVED", forensic.get("kernel_proven_oom_this_run") is False and contrast.get("np2_reclassified_as_nc1_oom") is False, contrast.get("np2_reclassified_as_nc1_oom"))
    check("RAW_NO_EXPLICIT_OOM", not explicit_oom and kernel.get("global_oom_marker") is False and kernel.get("killed_python_marker") is False, explicit_oom)
    check("ORDERLY_SYSTEMD_SHUTDOWN", kernel.get("system_powering_down") is True and kernel.get("system_power_off_reached") is True, [kernel.get("system_powering_down"), kernel.get("system_power_off_reached")])
    check("OLD_VM_REMOVAL_EVENTS", old_valid, [(row.get("Time"), row.get("Id")) for row in old_events])
    check("NEW_VM_CREATION_EVENTS", new_valid, [(row.get("Time"), row.get("Id")) for row in new_events])
    check("BOOT_CHANGED", vm.get("boot_id_changed") is True and vm.get("run_boot_id") != vm.get("post_failure_boot_id"), [vm.get("run_boot_id"), vm.get("post_failure_boot_id")])
    check("VM_HOST_TERMINATION", vm.get("wsl_vm_host_termination_proven") is True and attribution.get("wsl_vm_host_termination_proven") is True, attribution.get("status"))
    check("SHUTDOWN_INITIATOR_UNKNOWN", vm.get("shutdown_initiator_identified") is False and attribution.get("unique_root_cause_established") is False, vm.get("shutdown_initiator_identified"))
    check("NO_WINDOWS_RESOURCE_EVENT", windows.get("resource_exhaustion_event_count") == 0 and host.get("incident_window_resource_exhaustion_events") == [], windows.get("resource_exhaustion_event_count"))
    check("HOST_PRESSURE_NOT_PROVEN", host.get("incident_window_commit_counter_available") is False and host.get("windows_host_memory_pressure_proven") is False, host.get("status"))
    check("DXG_CHRONOLOGY_ONLY", chronology.get("dxg_warning_observed") is True and chronology.get("unique_dxg_cause_proven") is False and gpu.get("gpu_dxg_unique_cause_proven") is False, chronology.get("status"))
    check("NO_HOST_GPU_INCIDENT_EVENT", windows.get("host_gpu_error_event_count") == 0 and gpu.get("incident_window_host_gpu_events") == [], windows.get("host_gpu_error_event_count"))
    check("CUDA_CURRENTLY_HEALTHY", gpu.get("current_health_ok") is True and gpu.get("cuda_fault_proven") is False, gpu.get("status"))
    check("GPU_INCIDENT_ALLOCATION_UNAVAILABLE", allocation.get("incident_gpu_allocation_state") is None and allocation.get("gpu_oom_proven") is False, allocation.get("incident_source_status"))
    check("POSTGRES_CLEAN_AND_HEALTHY", postgres.get("previous_boot_orderly_stop") is True and postgres.get("current_pg_isready") is True and postgres.get("expected_counts_match") is True and postgres.get("postgres_induced_termination_proven") is False, postgres.get("status"))
    check("NOT_WRAPPER_ONLY", process.get("wrapper_or_monitor_only_loss") is False and process.get("status") == "CHARACTERIZED_FULL_VM_LOSS_NOT_WRAPPER_ONLY", process.get("status"))
    check("NO_DIAGNOSTIC_RERUN", rerun.get("diagnostic_track_n_rerun_invoked") is False and fence.get("track_n_runtime_invocations_under_ns1") == 0, fence.get("track_n_runtime_invocations_under_ns1"))
    check("BRANCH_B_RECOMMEND_ONLY", recommendation.get("recommendation") == "B" and recommendation.get("recommendation_only") is True and recommendation.get("remedy_applied") is False, recommendation.get("status"))
    check("NO_MEMORY_OR_REMEDY", all(resources.get(key) is False for key in ["memory_increase_applied", "swap_increase_applied", "wslconfig_modified", "database_guc_modified", "gpu_or_cuda_remedy_applied", "orthrus_semantics_modified", "exam_shrunk"]), resources.get("status"))
    check("NO_TRACK_O_EVALUATOR_COMPARISON", fence.get("track_o_runtime_invocations") == 0 and fence.get("paired_evaluator_runtime_invocations") == 0 and fence.get("n_vs_o_comparison_executed") is False, fence)
    check("NO_CAUSAL_OR_SCIENTIFIC_UPLIFT", nonclaims.get("track_n_survivability_claimed") is False and nonclaims.get("dxg_claimed_as_unique_cause") is False and nonclaims.get("superiority_authorized") is False, nonclaims.get("status"))
    check("SUCCESS_A_GATE", decision.get("success_criterion") == "SUCCESS-A" and decision.get("vesta_pids_ns1_gate") == EXPECTED_GATE and decision.get("termination_attribution_class") == EXPECTED_CLASS, [decision.get("success_criterion"), decision.get("vesta_pids_ns1_gate"), decision.get("termination_attribution_class")])
    check("HISTORY_PRESERVED", all(decision.get(key) is True for key in ["np2_preserved", "nr1_preserved", "np1_preserved", "nc1_preserved", "nv2_r2_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"]), "preservation_bits")

    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {
        "schema_version": "vesta-pids-ns1-independent-verifier-v0.1",
        "n_checks": len(checks),
        "n_match": len(checks) - mismatch,
        "n_mismatch": mismatch,
        "checks": checks,
        "generator_imported": False,
        "runtime_or_remedy_invoked_by_verifier": False,
        "status": "MATCH" if mismatch == 0 else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    args = parser.parse_args()
    report = verify(args.result)
    (args.result / "independent_verifier_report.json").write_bytes(
        (json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    )
    print(json.dumps({"status": report["status"], "checks": report["n_checks"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
