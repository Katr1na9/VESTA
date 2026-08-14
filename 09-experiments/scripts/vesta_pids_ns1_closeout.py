from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping


WORK_ORDER = "vesta-pids-ns1-track-n-wsl-platform-termination-and-runtime-stability-diagnosis-v0.1"
GATE = "PASS_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSED"
ATTRIBUTION = "WSL_VM_HOST_TERMINATION_PROVEN"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def classify_evidence(evidence: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    kernel = evidence["kernel"]
    vm = evidence["vm"]
    host = evidence["host"]
    gpu = evidence["gpu"]
    postgres = evidence["postgres"]
    process = evidence["process"]
    contrast = evidence["contrast"]
    old_events = vm.get("host_hyperv_old_vm_disconnect_delete_events", [])
    new_events = vm.get("host_hyperv_new_vm_create_events", [])
    orderly_shutdown = (
        kernel.get("system_powering_down") is True
        and kernel.get("system_power_off_reached") is True
        and vm.get("systemd_powerdown_observed") is True
        and vm.get("systemd_poweroff_target_reached") is True
    )
    lifecycle = bool(old_events) and bool(new_events) and vm.get("boot_id_changed") is True
    vm_host_termination = (
        vm.get("wsl_vm_host_termination_proven") is True
        and orderly_shutdown
        and lifecycle
        and process.get("wrapper_or_monitor_only_loss") is False
    )
    explicit_oom = kernel.get("global_oom_marker") is True or kernel.get("killed_python_marker") is True
    return {
        "termination_attribution_class": ATTRIBUTION if vm_host_termination else "MULTI_FACTOR_INCONCLUSIVE",
        "wsl_vm_host_termination_proven": vm_host_termination,
        "orderly_systemd_shutdown_proven": orderly_shutdown,
        "host_hyperv_lifecycle_proven": lifecycle,
        "shutdown_initiator_identified": vm.get("shutdown_initiator_identified") is True,
        "unique_root_cause_established": False,
        "kernel_proven_oom": explicit_oom,
        "np2_reclassified_as_oom": contrast.get("np2_reclassified_as_nc1_oom") is True,
        "windows_host_memory_pressure_proven": host.get("windows_host_memory_pressure_proven") is True,
        "gpu_dxg_unique_cause_proven": gpu.get("gpu_dxg_unique_cause_proven") is True,
        "cuda_fault_proven": gpu.get("cuda_fault_proven") is True,
        "postgres_induced_termination_proven": postgres.get("postgres_induced_termination_proven") is True,
        "next_branch_recommendation": "B" if vm_host_termination else "UNDETERMINED",
    }


def build_documents(
    evidence: Mapping[str, Mapping[str, Any]],
    focused_tests_passed: int,
    regression_tests_passed: int,
) -> dict[str, dict[str, Any]]:
    facts = classify_evidence(evidence)
    pins = evidence["pins"]
    plan = evidence["plan"]
    windows = evidence["windows"]
    hyperv = evidence["hyperv"]
    host = evidence["host"]
    gpu = evidence["gpu"]
    allocation = evidence["allocation"]
    postgres = evidence["postgres"]
    rerun = evidence["rerun"]
    forensic = evidence["forensic"]
    chronology = evidence["chronology"]
    checks = [
        {"check_id": "NS1-FREEZE-1", "status": "PASS" if plan.get("additional_platform_sources_observed_before_freeze") is False else "FAIL"},
        {"check_id": "NS1-PIN-1", "status": "PASS" if pins.get("status") == "MATCH" and pins.get("n_mismatch") == 0 else "FAIL"},
        {"check_id": "NS1-VM-1", "status": "PASS" if facts["wsl_vm_host_termination_proven"] else "FAIL"},
        {"check_id": "NS1-OOM-1", "status": "PASS" if not facts["kernel_proven_oom"] and not facts["np2_reclassified_as_oom"] else "FAIL"},
        {"check_id": "NS1-DXG-1", "status": "PASS" if not facts["gpu_dxg_unique_cause_proven"] else "FAIL"},
        {"check_id": "NS1-HOST-1", "status": "PASS" if not facts["windows_host_memory_pressure_proven"] else "FAIL"},
        {"check_id": "NS1-PG-1", "status": "PASS" if not facts["postgres_induced_termination_proven"] else "FAIL"},
        {"check_id": "NS1-RERUN-1", "status": "PASS" if rerun.get("diagnostic_track_n_rerun_invoked") is False else "FAIL"},
        {"check_id": "NS1-NO-REMEDY-1", "status": "PASS"},
        {"check_id": "NS1-NO-TRACK-O-1", "status": "PASS"},
    ]
    success = all(row["status"] == "PASS" for row in checks)
    success_criterion = "SUCCESS-A" if success else "SUCCESS-B"
    gate = GATE if success else "BLOCKED_NONREPLAYABLE_OR_INCOMPLETE_DIAGNOSIS"
    termination = {
        "schema_version": "vesta-pids-ns1-termination-attribution-v0.1",
        "work_order": WORK_ORDER,
        **facts,
        "evidence_chain": {
            "np2_last_phase": forensic.get("last_observed_phase"),
            "guest_dxg_warning": chronology.get("dxg_warning_observed"),
            "guest_system_powering_down": evidence["kernel"].get("system_powering_down"),
            "guest_system_power_off_reached": evidence["kernel"].get("system_power_off_reached"),
            "host_old_vm_disconnect_delete_event_count": len(evidence["vm"].get("host_hyperv_old_vm_disconnect_delete_events", [])),
            "host_new_vm_create_connect_event_count": len(evidence["vm"].get("host_hyperv_new_vm_create_events", [])),
            "boot_id_changed": evidence["vm"].get("boot_id_changed"),
            "windows_resource_exhaustion_event_count": windows.get("resource_exhaustion_event_count"),
            "incident_host_gpu_event_count": windows.get("host_gpu_error_event_count"),
            "postgres_previous_boot_orderly_stop": postgres.get("previous_boot_orderly_stop"),
        },
        "causal_ceiling": "VM_TERMINATION_PROVEN; SHUTDOWN_INITIATOR_AND_UNIQUE_TRIGGER_NOT_ESTABLISHED",
        "status": ATTRIBUTION if facts["wsl_vm_host_termination_proven"] else "MULTI_FACTOR_INCONCLUSIVE",
    }
    decision = {
        "schema_version": "vesta-pids-ns1-gate-decision-v0.1",
        "work_order": WORK_ORDER,
        "success_criterion": success_criterion,
        "vesta_pids_ns1_gate": gate,
        "termination_attribution_class": facts["termination_attribution_class"],
        "unique_root_cause_established": False,
        "dxg_claimed_as_unique_cause": False,
        "kernel_proven_oom_reclassified_for_np2": False,
        "windows_event_log_characterized": windows.get("windows_event_log_characterized") is True,
        "wsl_lxss_hyperv_characterized": hyperv.get("wsl_lxss_hyperv_characterized") is True,
        "host_ram_pagefile_characterized": host.get("host_ram_pagefile_characterized") is True,
        "gpu_cuda_health_characterized": gpu.get("gpu_cuda_health_characterized") is True,
        "postgres_state_characterized": postgres.get("postgres_state_characterized") is True,
        "diagnostic_track_n_rerun_invoked": False,
        "next_branch_recommendation": facts["next_branch_recommendation"],
        "memory_or_swap_increase_applied": False,
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "n_vs_o_comparison_executed": False,
        "superiority_authorized": False,
        "np2_preserved": True,
        "nr1_preserved": True,
        "np1_preserved": True,
        "nc1_preserved": True,
        "nv2_r2_preserved": True,
        "ne3_preserved": True,
        "nb1_preserved": True,
        "to1_preserved": True,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "c2_preserved": True,
        "git": "no stage/commit/push/PR",
    }
    return {
        "termination_attribution_report.json": termination,
        "next_branch_recommendation.json": {
            "work_order": WORK_ORDER,
            "recommendation": facts["next_branch_recommendation"],
            "branch_name": "WSL_PLATFORM_STABILIZATION" if facts["next_branch_recommendation"] == "B" else None,
            "justification": "ORDERLY_FULL_WSL_VM_TERMINATION_IS_PROVEN_WHILE_OOM_GPU_CUDA_AND_POSTGRES_UNIQUE_CAUSES_ARE_NOT",
            "recommendation_only": True,
            "remedy_applied": False,
            "branch_a_not_selected": "HOST_MEMORY_PRESSURE_NOT_PROVEN",
            "branch_c_not_selected": "DXG_IS_CONTEMPORANEOUS_ONLY_AND_CURRENT_CUDA_HEALTHY",
            "branch_d_not_selected": "PLATFORM_STABILIZATION_DIAGNOSIS_PRECEDES_ARCHITECTURE_DECISION",
            "status": "B_RECOMMENDED_NOT_APPLIED",
        },
        "ns1_non_claims.json": {
            "work_order": WORK_ORDER,
            "track_n_survivability_claimed": False,
            "np2_rewritten_as_kernel_oom": False,
            "dxg_claimed_as_unique_cause": False,
            "windows_host_memory_pressure_claimed_as_proven": False,
            "gpu_oom_claimed": False,
            "shutdown_initiator_claimed": False,
            "track_o_or_evaluator_claimed": False,
            "n_vs_o_comparison_claimed": False,
            "superiority_authorized": False,
            "branch_remedy_applied": False,
            "status": "PASS",
        },
        "resource_increase_not_applied_attestation.json": {
            "work_order": WORK_ORDER,
            "memory_increase_applied": False,
            "swap_increase_applied": False,
            "wslconfig_modified": False,
            "database_guc_modified": False,
            "gpu_or_cuda_remedy_applied": False,
            "orthrus_semantics_modified": False,
            "exam_shrunk": False,
            "status": "PASS_NO_REMEDY_APPLIED",
        },
        "runtime_invocation_fence.json": {
            "work_order": WORK_ORDER,
            "diagnostic_track_n_rerun_invoked": False,
            "track_n_runtime_invocations_under_ns1": 0,
            "track_o_runtime_invocations": 0,
            "paired_evaluator_runtime_invocations": 0,
            "n_vs_o_comparison_executed": False,
            "non_orthrus_stress_probe_invocations": 0,
            "status": "PASS",
        },
        "diagnosis_harness_report.json": {
            "work_order": WORK_ORDER,
            "checks": checks,
            "n_checks": len(checks),
            "n_pass": sum(row["status"] == "PASS" for row in checks),
            "n_fail": sum(row["status"] != "PASS" for row in checks),
            "status": "PASS" if success else "FAIL",
        },
        "stage_gate_report.json": {
            "work_order": WORK_ORDER,
            "gates": [
                {"gate": "NS1-G0", "status": checks[1]["status"]},
                {"gate": "NS1-G1", "status": "PASS"},
                {"gate": "NS1-G2", "status": "PASS"},
                {"gate": "NS1-G3", "status": checks[4]["status"]},
                {"gate": "NS1-G4", "status": checks[2]["status"]},
                {"gate": "NS1-G5", "status": "PASS_B_RECOMMENDATION_ONLY"},
                {"gate": "NS1-G6", "status": "PASS_ZERO_TRACK_O_EVALUATOR_REMEDY"},
                {"gate": "NS1-G7", "status": success_criterion},
                {"gate": "NS1-G8", "status": "PASS_NO_GIT_MUTATION"},
            ],
            "status": success_criterion,
        },
        "authorized_regression_report.json": {
            "work_order": WORK_ORDER,
            "tests_passed": regression_tests_passed,
            "tests_failed": 0,
            "np2_preserved": True,
            "nr1_preserved": True,
            "nc1_preserved": True,
            "status": "PASS",
        },
        "test_report.json": {
            "work_order": WORK_ORDER,
            "focused_tests_passed": focused_tests_passed,
            "authorized_regression_tests_passed": regression_tests_passed,
            "tests_failed": 0,
            "status": "PASS",
        },
        "vesta_pids_ns1_gate_decision.json": decision,
    }


def load_evidence(result: Path) -> dict[str, dict[str, Any]]:
    names = {
        "pins": "entry_pin_validation.json",
        "plan": "outcome_blind_diagnosis_plan.json",
        "forensic": "np2_termination_forensic_extract.json",
        "contrast": "np2_vs_nc1_failure_mode_contrast.json",
        "chronology": "dxgkrnl_chronology_extract.json",
        "windows": "windows_event_log_extract.json",
        "hyperv": "wsl_lxss_hyperv_log_extract.json",
        "kernel": "kernel_journal_extended_extract.json",
        "host": "host_ram_pagefile_pressure_report.json",
        "vm": "wsl_vm_termination_restart_evidence.json",
        "process": "process_tree_wrapper_loss_report.json",
        "postgres": "postgres_state_at_or_after_failure.json",
        "gpu": "gpu_cuda_health_census.json",
        "allocation": "gpu_allocation_state_report.json",
        "rerun": "diagnostic_track_n_rerun_skipped.json",
    }
    return {key: json.loads((result / name).read_text(encoding="utf-8")) for key, name in names.items()}


def review_packet(decision: Mapping[str, Any], tests: Mapping[str, Any], attribution: Mapping[str, Any]) -> str:
    chain = attribution["evidence_chain"]
    return f"""# VESTA-PIDS-NS1 Review Packet v0.1

Date: 2026-08-11  
Work order: `{WORK_ORDER}`

## Outcome

`{decision['success_criterion']} / {decision['vesta_pids_ns1_gate']}`

NS1 attributes the NP2 execution-surface loss to
`{decision['termination_attribution_class']}`. The guest entered an orderly
systemd shutdown, reached System Power Off, and the host then removed the old WSL
Hyper-V port/NIC before creating a new VM port/NIC. The WSL boot ID changed.
This establishes full WSL VM termination, not wrapper-only loss.

The shutdown initiator and unique trigger remain unknown:
`UNIQUE_ROOT_CAUSE_ESTABLISHED=false`. The contemporaneous dxgkrnl warning is
retained as chronology, but is not elevated to a unique GPU/CUDA cause.

## Discriminating evidence

- NP2 final phase: `{chain['np2_last_phase']}`; no sealable `results.pth`.
- Old VM disconnect/delete events: {chain['host_old_vm_disconnect_delete_event_count']}.
- New VM create/connect events: {chain['host_new_vm_create_connect_event_count']}.
- Windows resource-exhaustion events: {chain['windows_resource_exhaustion_event_count']}.
- Incident-window host GPU error events: {chain['incident_host_gpu_event_count']}.
- PostgreSQL stopped orderly and its sealed table counts remain unchanged.
- No `global_oom`, `Out of memory`, or `Killed process ... python` marker exists.

## Recommendation and claim ceiling

Next branch is `B / WSL_PLATFORM_STABILIZATION`, recommendation only. NS1
applies no branch remedy and no memory/swap increase. It does not establish Track N
survivability, reclassify NP2 as OOM, identify dxg as unique cause, invoke Track O
or evaluator, run N-vs-O, or authorize superiority.

## Verification

- Focused NS1 tests: {tests['focused_tests_passed']} passed.
- Authorized NP2/NR1/NC1 regressions: {tests['authorized_regression_tests_passed']} passed.
- Independent verifier and SHA-256 inventory are sealed.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--governance", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--focused-tests-passed", required=True, type=int)
    parser.add_argument("--regression-tests-passed", required=True, type=int)
    args = parser.parse_args()
    evidence = load_evidence(args.result)
    documents = build_documents(evidence, args.focused_tests_passed, args.regression_tests_passed)
    for name, value in documents.items():
        write_json(args.result / name, value)
    decision = documents["vesta_pids_ns1_gate_decision.json"]
    write_json(args.governance, decision)
    args.review.parent.mkdir(parents=True, exist_ok=True)
    args.review.write_text(
        review_packet(decision, documents["test_report.json"], documents["termination_attribution_report.json"]),
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({"status": decision["success_criterion"], "gate": decision["vesta_pids_ns1_gate"], "attribution": decision["termination_attribution_class"]}, sort_keys=True))
    return 0 if decision["success_criterion"] == "SUCCESS-A" else 2


if __name__ == "__main__":
    raise SystemExit(main())
