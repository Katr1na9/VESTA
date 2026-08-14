from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


CLOSEOUT = load_module("ns1_closeout", ROOT / "09-experiments/scripts/vesta_pids_ns1_closeout.py")
CENSUS = load_module("ns1_census", ROOT / "09-experiments/scripts/vesta_pids_ns1_platform_census.py")


def evidence() -> dict:
    return {
        "pins": {"status": "MATCH", "n_mismatch": 0, "n_pins": 11},
        "plan": {"additional_platform_sources_observed_before_freeze": False, "status": "FROZEN_BEFORE_ADDITIONAL_SOURCE_OBSERVATION"},
        "forensic": {"last_observed_phase": "TRAINING_0_OF_1_AFTER_EDGE_EMBEDDING_333_OF_333", "kernel_proven_oom_this_run": False},
        "contrast": {"np2_reclassified_as_nc1_oom": False},
        "chronology": {"dxg_warning_observed": True, "unique_dxg_cause_proven": False},
        "windows": {"resource_exhaustion_event_count": 0, "host_gpu_error_event_count": 0, "windows_event_log_characterized": True},
        "hyperv": {"wsl_lxss_hyperv_characterized": True},
        "kernel": {"system_powering_down": True, "system_power_off_reached": True, "global_oom_marker": False, "killed_python_marker": False},
        "host": {"windows_host_memory_pressure_proven": False, "host_ram_pagefile_characterized": True},
        "vm": {
            "wsl_vm_host_termination_proven": True,
            "systemd_powerdown_observed": True,
            "systemd_poweroff_target_reached": True,
            "boot_id_changed": True,
            "shutdown_initiator_identified": False,
            "host_hyperv_old_vm_disconnect_delete_events": [{"Id": 69}],
            "host_hyperv_new_vm_create_events": [{"Id": 67}],
        },
        "process": {"wrapper_or_monitor_only_loss": False},
        "postgres": {"postgres_induced_termination_proven": False, "previous_boot_orderly_stop": True, "postgres_state_characterized": True},
        "gpu": {"gpu_dxg_unique_cause_proven": False, "cuda_fault_proven": False, "gpu_cuda_health_characterized": True},
        "allocation": {"gpu_oom_proven": False},
        "rerun": {"diagnostic_track_n_rerun_invoked": False},
    }


def test_freeze_before_observe_required() -> None:
    docs = CLOSEOUT.build_documents(evidence(), 10, 20)
    checks = {row["check_id"]: row["status"] for row in docs["diagnosis_harness_report.json"]["checks"]}
    assert checks["NS1-FREEZE-1"] == "PASS"


def test_orderly_vm_host_termination_classification() -> None:
    facts = CLOSEOUT.classify_evidence(evidence())
    assert facts["termination_attribution_class"] == CLOSEOUT.ATTRIBUTION
    assert facts["wsl_vm_host_termination_proven"] is True


def test_missing_host_lifecycle_fails_closed() -> None:
    value = evidence()
    value["vm"]["host_hyperv_old_vm_disconnect_delete_events"] = []
    facts = CLOSEOUT.classify_evidence(value)
    assert facts["termination_attribution_class"] == "MULTI_FACTOR_INCONCLUSIVE"
    assert facts["next_branch_recommendation"] == "UNDETERMINED"


def test_dxg_warning_does_not_imply_unique_cause() -> None:
    facts = CLOSEOUT.classify_evidence(evidence())
    assert facts["gpu_dxg_unique_cause_proven"] is False
    assert facts["unique_root_cause_established"] is False


def test_no_oom_uplift_for_np2() -> None:
    facts = CLOSEOUT.classify_evidence(evidence())
    assert facts["kernel_proven_oom"] is False
    assert facts["np2_reclassified_as_oom"] is False


def test_host_pressure_not_proven_without_incident_evidence() -> None:
    facts = CLOSEOUT.classify_evidence(evidence())
    assert facts["windows_host_memory_pressure_proven"] is False


def test_branch_b_is_recommendation_only() -> None:
    docs = CLOSEOUT.build_documents(evidence(), 10, 20)
    branch = docs["next_branch_recommendation.json"]
    assert branch["recommendation"] == "B"
    assert branch["recommendation_only"] is True
    assert branch["remedy_applied"] is False


def test_success_a_allows_unknown_unique_trigger() -> None:
    docs = CLOSEOUT.build_documents(evidence(), 10, 20)
    decision = docs["vesta_pids_ns1_gate_decision.json"]
    assert decision["success_criterion"] == "SUCCESS-A"
    assert decision["unique_root_cause_established"] is False


def test_zero_track_o_evaluator_memory_change() -> None:
    docs = CLOSEOUT.build_documents(evidence(), 10, 20)
    fence = docs["runtime_invocation_fence.json"]
    resources = docs["resource_increase_not_applied_attestation.json"]
    assert fence["track_o_runtime_invocations"] == 0
    assert fence["paired_evaluator_runtime_invocations"] == 0
    assert fence["n_vs_o_comparison_executed"] is False
    assert resources["memory_increase_applied"] is False
    assert resources["swap_increase_applied"] is False


def test_wsl_utf16_output_decoder() -> None:
    text = "WSL 版本: 2.7.11.0\r\n内核版本: 6.18\r\n"
    assert CENSUS.decode_windows_stream(text.encode("utf-16le")) == text


def test_linux_utf8_output_decoder() -> None:
    text = "System is powering down.\n"
    assert CENSUS.decode_windows_stream(text.encode("utf-8")) == text
