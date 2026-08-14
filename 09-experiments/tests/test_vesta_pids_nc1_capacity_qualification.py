from __future__ import annotations

from copy import deepcopy

from vesta_pids_nc1_capacity_qualification import build_nc1_documents


def _evidence() -> dict:
    return {
        "nv2_r2": {
            "exit_code": 137,
            "signal": 9,
            "elapsed_seconds": 878.46,
            "peak_rss_kbytes": 15_764_940,
            "command_sha256": "c372d74b",
        },
        "journal": {
            "verified": True,
            "global_oom": True,
            "killed_process": "python",
            "killed_pid": 724,
            "kill_utc": "2026-08-11T04:43:46Z",
            "anon_rss_kbytes": 15_764_576,
            "free_swap_kbytes": 0,
            "total_swap_kbytes": 4_194_304,
        },
        "host": {
            "total_physical_bytes": 34_190_884_864,
            "pagefile_allocated_mib": 2_048,
            "characterized": True,
        },
        "wsl": {
            "memory_total_bytes": 16_682_471_424,
            "swap_total_bytes": 4_294_967_296,
            "wslconfig_present": False,
            "characterized": True,
        },
        "postgres": {
            "rss_sum_kbytes": 81_072,
            "shared_buffers": "128MB",
            "characterized": True,
        },
    }


def test_kernel_oom_evidence_qualifies_resource_only_candidate_without_claiming_capacity() -> None:
    documents = build_nc1_documents(_evidence())

    attribution = documents["sigkill_attribution_report.json"]
    verdict = documents["capacity_survivability_verdict.json"]
    deterministic = documents["deterministic_capacity_requirement.json"]

    assert attribution["sigkill_attribution_class"] == "KERNEL_PROVEN_OOM"
    assert attribution["kernel_proven_oom"] is True
    assert verdict["verdict"] == "SURVIVABILITY_BLOCKED_RESOURCE_CEILING_CANDIDATE"
    assert documents["resource_only_remedy_candidate.json"]["resource_only_remedy_candidate"] is True
    assert deterministic["status"] == "EXPLICITLY_UNDETERMINED"
    assert documents["vesta_pids_nc1_gate_decision.json"]["success_criterion"] == "SUCCESS-A"


def test_missing_killer_identity_cannot_be_upgraded_to_kernel_proven_oom() -> None:
    evidence = deepcopy(_evidence())
    evidence["journal"]["killed_process"] = None
    evidence["journal"]["killed_pid"] = None

    documents = build_nc1_documents(evidence)

    attribution = documents["sigkill_attribution_report.json"]
    assert attribution["sigkill_attribution_class"] == (
        "RESOURCE_EXHAUSTION_CONSISTENT_KERNEL_OOM_NOT_PROVEN"
    )
    assert attribution["kernel_proven_oom"] is False


def test_nc1_never_runs_comparison_or_applies_provisioning() -> None:
    documents = build_nc1_documents(_evidence())

    decision = documents["vesta_pids_nc1_gate_decision.json"]
    skipped = documents["diagnostic_rerun_skipped.json"]

    assert decision["resource_provisioning_applied"] is False
    assert decision["diagnostic_rerun_invoked"] is False
    assert decision["n_track_o_runtime_invocations"] == 0
    assert decision["n_evaluator_paired_runtime_invocations"] == 0
    assert decision["n_vs_o_comparison_executed"] is False
    assert decision["superiority_authorized"] is False
    assert skipped["status"] == "SKIPPED_SUFFICIENT_FORENSIC_AND_CENSUS_EVIDENCE"
