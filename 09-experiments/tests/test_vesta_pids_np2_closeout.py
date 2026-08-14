from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_np2_closeout.py"
SPEC = importlib.util.spec_from_file_location("np2_closeout", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def evidence() -> dict:
    return {
        "monitor": {
            "rss_sample_count": 10,
            "memory_sample_count": 10,
            "peak_orthrus_python_rss_kbytes": 23_000_000,
            "peak_system_swap_used_kbytes": 2_000_000,
            "minimum_mem_available_kbytes": 350_000,
        },
        "journal": {
            "kernel_proven_oom": False,
            "dxg_kernel_warning": True,
            "wsl_operation_canceled": True,
            "termination_class": "ABRUPT_WSL_TERMINATION_WITH_DXG_KERNEL_WARNING_NO_OOM_RECORD",
            "dxg_causal_attribution_claimed": False,
        },
        "artifacts": {
            "n_files": 3,
            "results_pth_count": 0,
            "sealable_reconstruction_output": False,
            "partial_artifacts_only": True,
        },
        "reaffirm": {"contract_v0_2_reaffirmed": True},
        "probe": {"memtotal_bytes": 25_198_997_504, "swaptotal_bytes": 8_589_934_592, "delta_requested_minus_memtotal_bytes": 570_806_272},
        "command": {"official_command_sha256": MODULE.OFFICIAL_COMMAND_SHA256, "byte_identical": True},
        "unit": {"nb1_unit_unchanged": True},
        "pins": {"status": "MATCH"},
        "wrapper": {
            "runtime_invocations": 1,
            "run_boot_id": "old",
            "current_boot_id": "new",
            "boot_changed_after_runtime": True,
            "exit_code_recorded": False,
            "exit_code": None,
            "ended_utc_recorded": False,
            "finished_marker_recorded": False,
            "resource_usage_complete": False,
            "monitor_exit_code_recorded": False,
        },
    }


def test_monitor_summary_recomputes_peaks() -> None:
    rss = [{"summed_rss_kbytes": 11, "summed_swap_kbytes": 2, "processes": [{"name": "python", "cmdline": "python src/orthrus.py", "vmrss": 10}]}, {"summed_rss_kbytes": 21, "summed_swap_kbytes": 4, "processes": [{"name": "python", "cmdline": "python src/orthrus.py", "vmrss": 20}]}]
    memory = [{"mem_available_kbytes": 100, "swap_total_kbytes": 1000, "swap_free_kbytes": 900}, {"mem_available_kbytes": 50, "swap_total_kbytes": 1000, "swap_free_kbytes": 700}]
    summary = MODULE.summarize_monitors(rss, memory)
    assert summary["peak_orthrus_python_rss_kbytes"] == 20
    assert summary["peak_system_swap_used_kbytes"] == 300
    assert summary["minimum_mem_available_kbytes"] == 50


def test_dxg_warning_is_not_kernel_oom() -> None:
    journal = MODULE.classify_kernel_journal("WARNING: CPU: 2 Comm: python dxgvmb_send_wait_sync_object_gpu Operation canceled @p9io.cpp")
    assert journal["kernel_proven_oom"] is False
    assert journal["dxg_causal_attribution_claimed"] is False


def test_explicit_oom_requires_global_and_killed_python() -> None:
    journal = MODULE.classify_kernel_journal("global_oom: Out of memory: Killed process 430 (python)")
    assert journal["kernel_proven_oom"] is True


def test_proc_boot_uuid_is_normalized_for_journalctl() -> None:
    assert MODULE.journal_boot_id("6288ba2b-c3ce-4c4e-b285-ad35cbd38ccb\n") == "6288ba2bc3ce4c4eb285ad35cbd38ccb"


def test_success_b_non_oom_gate() -> None:
    docs = MODULE.build_documents(evidence(), 12)
    decision = docs["vesta_pids_np2_gate_decision.json"]
    assert decision["success_criterion"] == "SUCCESS-B"
    assert decision["vesta_pids_np2_gate"] == MODULE.GATE
    assert decision["kernel_proven_oom_this_run"] is False


def test_wrapper_loss_makes_monitors_incomplete() -> None:
    docs = MODULE.build_documents(evidence(), 12)
    assert docs["monitor_completeness_report.json"]["capacity_monitors_complete"] is False
    assert docs["vesta_pids_np2_gate_decision.json"]["exit_code"] is None


def test_no_sealable_output_or_survival_claim() -> None:
    docs = MODULE.build_documents(evidence(), 12)
    assert docs["track_n_survivability_verdict.json"]["track_n_sealable_output"] is False
    assert docs["np2_non_claims.json"]["track_n_survival_claimed"] is False
    assert docs["np2_non_claims.json"]["twenty_four_plus_eight_universal_sufficiency_claimed"] is False


def test_runtime_and_comparison_fences() -> None:
    docs = MODULE.build_documents(evidence(), 12)
    fence = docs["runtime_invocation_fence.json"]
    assert fence["track_n_runtime_invocations"] == 1
    assert fence["track_o_runtime_invocations"] == 0
    assert fence["paired_evaluator_runtime_invocations"] == 0
    assert fence["n_vs_o_comparison_executed"] is False
