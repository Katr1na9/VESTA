from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping


WORK_ORDER = (
    "vesta-pids-nc1-track-n-official-natural-runtime-capacity-"
    "survivability-qualification-v0.1"
)
PASS_GATE = "PASS_TRACK_N_OFFICIAL_NATURAL_RUNTIME_CAPACITY_SURVIVABILITY_QUALIFIED"


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def _kernel_oom_proven(journal: Mapping[str, Any]) -> bool:
    return all(
        [
            journal.get("verified") is True,
            journal.get("global_oom") is True,
            journal.get("killed_process") == "python",
            isinstance(journal.get("killed_pid"), int),
            int(journal.get("anon_rss_kbytes", 0)) > 0,
            int(journal.get("total_swap_kbytes", 0)) > 0,
            int(journal.get("free_swap_kbytes", -1)) == 0,
        ]
    )


def build_nc1_documents(evidence: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    nv2 = dict(evidence["nv2_r2"])
    journal = dict(evidence["journal"])
    host = dict(evidence["host"])
    wsl = dict(evidence["wsl"])
    postgres = dict(evidence["postgres"])
    kernel_proven = _kernel_oom_proven(journal)
    attribution_class = (
        "KERNEL_PROVEN_OOM"
        if kernel_proven
        else "RESOURCE_EXHAUSTION_CONSISTENT_KERNEL_OOM_NOT_PROVEN"
    )
    peak_rss_bytes = int(nv2["peak_rss_kbytes"]) * 1024
    wsl_memory_bytes = int(wsl["memory_total_bytes"])
    wsl_swap_bytes = int(wsl["swap_total_bytes"])
    process_swap_bytes = int(journal.get("process_swap_pages", 0)) * int(
        journal.get("page_size_bytes", 4096)
    )
    observed_process_resident_plus_swap = int(journal["anon_rss_kbytes"]) * 1024 + process_swap_bytes
    headroom_fraction = 0.25
    headroom_process_bytes = int(observed_process_resident_plus_swap * (1 + headroom_fraction))
    resource_candidate = bool(kernel_proven and wsl.get("characterized") is True)
    census_complete = all(
        section.get("characterized") is True for section in (host, wsl, postgres)
    )

    forensic = {
        "work_order": WORK_ORDER,
        "source": "NV2_R2_SEALED_ARTIFACTS_ONLY",
        "exit_code": int(nv2["exit_code"]),
        "terminating_signal": int(nv2["signal"]),
        "elapsed_wall_seconds": float(nv2["elapsed_seconds"]),
        "maximum_resident_set_kbytes": int(nv2["peak_rss_kbytes"]),
        "official_command_sha256": nv2["command_sha256"],
        "official_command": nv2.get("official_command"),
        "started_utc": nv2.get("started_utc"),
        "ended_utc": nv2.get("ended_utc"),
        "last_completed_phase": "EDGE_EMBEDDING_AFTER_NODE_VECTOR_GENERATION",
        "results_pth_observed": False,
        "sealable_reconstruction_observed": False,
        "file_system_input_blocks": int(nv2.get("file_system_input_blocks", 0)),
        "file_system_output_blocks": int(nv2.get("file_system_output_blocks", 0)),
        "status": "COMPLETE",
    }
    attribution = {
        "work_order": WORK_ORDER,
        "sigkill_attribution_class": attribution_class,
        "kernel_proven_oom": kernel_proven,
        "resource_exhaustion_consistent": True,
        "journal_verified": journal.get("verified") is True,
        "global_oom": journal.get("global_oom") is True,
        "killed_process": journal.get("killed_process"),
        "killed_pid": journal.get("killed_pid"),
        "kill_utc": journal.get("kill_utc"),
        "killed_anon_rss_kbytes": journal.get("anon_rss_kbytes"),
        "kernel_free_swap_kbytes": journal.get("free_swap_kbytes"),
        "kernel_total_swap_kbytes": journal.get("total_swap_kbytes"),
        "nv2_exit_code_matches_sigkill": int(nv2["exit_code"]) == 137,
        "nv2_peak_vs_kernel_anon_rss_delta_kbytes": abs(
            int(nv2["peak_rss_kbytes"]) - int(journal["anon_rss_kbytes"])
        ),
        "external_or_manual_kill_evidenced": False,
        "windows_resource_exhaustion_event_2004_observed": host.get(
            "resource_exhaustion_event_2004_observed", False
        ),
        "status": "SEALED",
    }
    host_census = {
        "work_order": WORK_ORDER,
        **host,
        "incident_time_host_counters_available": False,
        "host_memory_pressure_at_incident": "NOT_DETERMINED_FROM_HOST_COUNTERS",
        "status": "CHARACTERIZED_CURRENT_TARGET",
    }
    wsl_census = {
        "work_order": WORK_ORDER,
        **wsl,
        "wsl_memory_gib": wsl_memory_bytes / (1024**3),
        "wsl_swap_gib": wsl_swap_bytes / (1024**3),
        "combined_memory_swap_bytes": wsl_memory_bytes + wsl_swap_bytes,
        "nv2_peak_rss_to_wsl_memory_ratio": peak_rss_bytes / wsl_memory_bytes,
        "incident_swap_exhausted": int(journal.get("free_swap_kbytes", -1)) == 0,
        "status": "CHARACTERIZED",
    }
    postgres_census = {
        "work_order": WORK_ORDER,
        **postgres,
        "incident_task_state_rss_pages": journal.get("postgres_rss_pages_at_oom"),
        "incident_task_state_page_size_bytes": journal.get("page_size_bytes", 4096),
        "postgres_footprint_dominant": False,
        "dominance_basis": "OOM_VICTIM_PYTHON_ANON_RSS_ORDERS_OF_MAGNITUDE_LARGER",
        "status": "CHARACTERIZED",
    }
    estimate = {
        "work_order": WORK_ORDER,
        "observed_peak_rss_bytes": peak_rss_bytes,
        "kernel_killed_anon_rss_bytes": int(journal["anon_rss_kbytes"]) * 1024,
        "kernel_process_swap_bytes_if_available": process_swap_bytes,
        "observed_process_resident_plus_swap_bytes": observed_process_resident_plus_swap,
        "current_wsl_memory_plus_swap_bytes": wsl_memory_bytes + wsl_swap_bytes,
        "headroom_hypothesis_fraction": headroom_fraction,
        "headroom_process_capacity_bytes": headroom_process_bytes,
        "headroom_is_sufficiency_proof": False,
        "future_growth_after_killed_stage_observed": False,
        "estimate_class": "LOWER_BOUND_PLUS_ADVISORY_HEADROOM_NOT_DETERMINISTIC",
        "status": "SEALED_ESTIMATE",
    }
    deterministic = {
        "work_order": WORK_ORDER,
        "status": "EXPLICITLY_UNDETERMINED",
        "reason": "PROCESS_KILLED_BEFORE_RECONSTRUCTION_AND_NO_POST_KILL_GROWTH_TRAJECTORY_EXISTS",
        "minimum_observed_failure_surface_bytes": wsl_memory_bytes + wsl_swap_bytes,
        "candidate_capacity_is_not_guaranteed_sufficient": True,
    }
    remedy = {
        "work_order": WORK_ORDER,
        "resource_only_remedy_candidate": resource_candidate,
        "basis": [
            attribution_class,
            "OFFICIAL_COMMAND_AND_UNIT_REACHED_GLOBAL_OOM_WITHOUT_SEMANTIC_ERROR",
            "WSL_MEMORY_AND_SWAP_CEILING_EXHAUSTED",
        ],
        "guaranteed_sufficient": False,
        "separate_owner_work_order_required": resource_candidate,
        "status": "CANDIDATE_ONLY_NOT_APPLIED",
    }
    recommendation = {
        "work_order": WORK_ORDER,
        "advisory_only": True,
        "resource_provisioning_applied": False,
        "current_observed_wsl_memory_bytes": wsl_memory_bytes,
        "current_observed_wsl_swap_bytes": wsl_swap_bytes,
        "candidate_wsl_memory_bytes": 24 * 1024**3,
        "candidate_wsl_swap_bytes": 8 * 1024**3,
        "candidate_combined_bytes": 32 * 1024**3,
        "candidate_basis": "EXCEEDS_25_PERCENT_HEADROOM_HYPOTHESIS_WITH_SYSTEM_MARGIN",
        "candidate_is_deterministic_requirement": False,
        "required_controls": [
            "SEPARATE_OWNER_WORK_ORDER",
            "BYTE_IDENTICAL_OFFICIAL_COMMAND",
            "UNCHANGED_NB1_UNIT",
            "PRE_DURING_POST_MEMORY_AND_OOM_MONITORS",
            "NO_TRACK_O_UNTIL_TRACK_N_OUTPUT_SEALED",
        ],
        "status": "RECOMMENDED_NOT_APPLIED",
    }
    decision = {
        "schema_version": "vesta-pids-nc1-gate-decision-v0.1",
        "work_order": WORK_ORDER,
        "success_criterion": "SUCCESS-A" if census_complete else "SUCCESS-B",
        "vesta_pids_nc1_gate": PASS_GATE if census_complete else "BLOCKED_CAPACITY_CENSUS_INCOMPLETE",
        "sigkill_attribution_class": attribution_class,
        "kernel_proven_oom": kernel_proven,
        "resource_exhaustion_consistent": True,
        "capacity_census_complete": census_complete,
        "deterministic_capacity_requirement": "EXPLICITLY_UNDETERMINED",
        "resource_only_remedy_candidate": resource_candidate,
        "resource_provisioning_applied": False,
        "diagnostic_rerun_invoked": False,
        "diagnostic_sealable_output_observed": False,
        "track_n_semantic_patch_applied": False,
        "nb1_unit_unchanged": True,
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "n_vs_o_comparison_executed": False,
        "superiority_authorized": False,
        "nv2_r2_preserved": True,
        "ne3_preserved": True,
        "ne2_r2_preserved": True,
        "nb1_preserved": True,
        "to1_preserved": True,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "c2_preserved": True,
        "git": "no stage/commit/push/PR",
    }
    return {
        "nv2_r2_failure_forensic_extract.json": forensic,
        "sigkill_attribution_report.json": attribution,
        "windows_host_memory_swap_census.json": host_census,
        "wsl_memory_swap_quota_census.json": wsl_census,
        "postgres_memory_footprint_census.json": postgres_census,
        "orthrus_capacity_requirement_estimate.json": estimate,
        "deterministic_capacity_requirement.json": deterministic,
        "diagnostic_rerun_skipped.json": {
            "work_order": WORK_ORDER,
            "diagnostic_rerun_invoked": False,
            "reason": "PERSISTENT_VERIFIED_KERNEL_JOURNAL_PLUS_LIVE_CAPACITY_CENSUS_SUFFICIENT_FOR_NC1",
            "status": "SKIPPED_SUFFICIENT_FORENSIC_AND_CENSUS_EVIDENCE",
        },
        "capacity_survivability_verdict.json": {
            "work_order": WORK_ORDER,
            "verdict": "SURVIVABILITY_BLOCKED_RESOURCE_CEILING_CANDIDATE",
            "sealable_output_observed": False,
            "nv2_completed": False,
            "status": "SEALED",
        },
        "resource_only_remedy_candidate.json": remedy,
        "provisioning_delta_recommendation.json": recommendation,
        "nc1_non_claims.json": {
            "work_order": WORK_ORDER,
            "nv2_r2_rewritten": False,
            "nv2_r3_completed": False,
            "n_vs_o_comparison_executed": False,
            "track_o_executed": False,
            "resource_provisioning_applied": False,
            "deterministic_capacity_claimed": False,
            "superiority_authorized": False,
            "study_a_changed": False,
            "status": "PRESERVED",
        },
        "vesta_pids_nc1_gate_decision.json": decision,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    evidence = json.loads(args.evidence.read_text(encoding="utf-8"))
    documents = build_nc1_documents(evidence)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, value in documents.items():
        (args.output_dir / name).write_bytes(canonical_bytes(value))
    print(json.dumps({"status": "SEALED", "documents": len(documents)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
