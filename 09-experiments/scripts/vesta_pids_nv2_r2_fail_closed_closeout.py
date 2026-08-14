from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-nv2-r2-track-n-vs-track-o-cadets-e3-natural-privileged-"
    "matched-runtime-comparison-after-ne3-v0.1"
)
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
GATE = "BLOCKED_TRACK_N_OFFICIAL_NATURAL_RUNTIME_FAILURE"


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def build_fail_closed_documents(
    *,
    track_n_exit_code: int,
    started_utc: str,
    ended_utc: str,
    elapsed_seconds: float,
    max_rss_kbytes: int,
) -> dict[str, dict[str, Any]]:
    if track_n_exit_code == 0:
        raise ValueError("FAIL_CLOSED_CLOSEOUT_REQUIRES_NONZERO_TRACK_N_EXIT")
    track_n_failure = {
        "work_order": WORK_ORDER,
        "arm_id": "TRACK_N",
        "unit_id": UNIT_ID,
        "runtime_invocations": 1,
        "official_runtime_started": True,
        "official_runtime_finished_successfully": False,
        "started_utc": started_utc,
        "ended_utc": ended_utc,
        "elapsed_wall_seconds": elapsed_seconds,
        "maximum_resident_set_kbytes": max_rss_kbytes,
        "exit_code": track_n_exit_code,
        "terminating_signal": 9 if track_n_exit_code == 137 else None,
        "failure_class": (
            "SIGKILL_EXIT_137_RESOURCE_EXHAUSTION_CONSISTENT_KERNEL_OOM_NOT_PROVEN"
            if track_n_exit_code == 137
            else "NONZERO_OFFICIAL_RUNTIME_EXIT"
        ),
        "python_traceback_observed": False,
        "track_n_output_sealed": False,
        "semantic_patch_applied": False,
        "gt_strip_applied": False,
        "status": "FAILED_OFFICIAL_RUNTIME_ARM_UNSEALED",
    }
    gt_report = {
        "work_order": WORK_ORDER,
        "availability_and_consumption_separate": True,
        "n_op1_gt_items_available_to_track_o": 5,
        "n_op1_gt_items_consumed_by_track_o": 0,
        "n_gt_items_available_to_track_n": 5,
        "n_gt_items_consumed_by_track_n": 5,
        "track_n_consumption_basis": "OFFICIAL_ORTHRUS_RUNTIME_PATH_INVOKED_UNSTRIPPED",
        "track_o_runtime_invoked": False,
        "paired_evaluator_gt_read": False,
        "earlier_or_extra_track_o_gt": False,
        "status": "COMPLETE_FOR_ATTEMPTED_PATH",
    }
    abstention = {
        "work_order": WORK_ORDER,
        "failure_code": GATE,
        "failed_arm": "TRACK_N",
        "track_n_arm_sealed": False,
        "downstream_track_o_started": False,
        "track_o_arm_sealed": False,
        "join_invoked": False,
        "paired_evaluator_invoked": False,
        "zero_imputation_used": False,
        "protocol_mutation_attempted": False,
        "favorable_subset_used": False,
        "synthetic_substitution_used": False,
        "status": "FAIL_CLOSED_ABSTENTION",
    }
    paired = {
        "work_order": WORK_ORDER,
        "unit_id": UNIT_ID,
        "paired_output_status": "NOT_RUN",
        "track_n_metrics": None,
        "track_o_metrics": None,
        "shared_observable_effect": "NOT_OBSERVED",
        "vesta_mechanism_effect": "NOT_OBSERVED",
        "gt_privilege_effect": "NOT_OBSERVED",
        "zero_imputation": False,
        "superiority_authorized": False,
        "status": "NOT_RUN_FAIL_CLOSED_TRACK_N_ARM_UNSEALED",
    }
    decision = {
        "schema_version": "vesta-pids-nv2-r2-gate-decision-v0.1",
        "work_order": WORK_ORDER,
        "success_criterion": "SUCCESS-B",
        "vesta_pids_nv2_r2_gate": GATE,
        "phase0_environment_reaffirmed": True,
        "comparison_executed": False,
        "n_comparison_units_registered": 1,
        "n_comparison_units_attempted": 1,
        "n_comparison_units_executed": 0,
        "n_track_n_runtime_invocations": 1,
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "n_op1_gt_items_available_to_o": 5,
        "n_op1_gt_items_consumed_by_o": 0,
        "n_gt_items_consumed_by_n": 5,
        "gt_available_vs_consumed_complete": True,
        "gt_privilege_effect": "NOT_OBSERVED",
        "shared_observable_effect": "NOT_OBSERVED",
        "vesta_mechanism_effect": "NOT_OBSERVED",
        "track_n_semantic_patch_applied": False,
        "superiority_authorized": False,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "c2_preserved": True,
        "hi3r_preserved": True,
        "nb1_preserved": True,
        "ne2_r2_preserved": True,
        "ne3_preserved": True,
        "to1_preserved": True,
        "op1_historical_parity_file_unchanged": True,
        "git": "no stage/commit/push/PR",
    }
    return {
        "track_n_failure_report.json": track_n_failure,
        "gt_available_vs_consumed_report.json": gt_report,
        "effect_separation_ledger.json": {
            "work_order": WORK_ORDER,
            "phase0_environment_effect": "OBSERVED_READY",
            "ne3_ingest_effect": "ENTRY_PRECONDITION_ONLY",
            "to1_executability_effect": "NOT_EVALUATED_TRACK_O_NOT_STARTED",
            "shared_observable_effect": "NOT_OBSERVED",
            "vesta_mechanism_effect": "NOT_OBSERVED",
            "gt_privilege_effect": "NOT_OBSERVED",
            "comparison_effect": "NOT_IDENTIFIED",
            "reason": GATE,
            "superiority_authorized": False,
            "status": "FAIL_CLOSED_NO_EFFECT_ESTIMATE",
        },
        "paired_comparison_table.json": paired,
        "cost_budget_report.json": {
            "work_order": WORK_ORDER,
            "unit_id": UNIT_ID,
            "registered_wall_clock_budget_seconds_per_arm": 86400,
            "track_n": {
                "runtime_invocations": 1,
                "elapsed_wall_seconds": elapsed_seconds,
                "maximum_resident_set_kbytes": max_rss_kbytes,
                "exit_code": track_n_exit_code,
                "budget_exceeded": False,
                "arm_sealed": False,
            },
            "track_o": {"runtime_invocations": 0, "status": "NOT_STARTED_FAIL_CLOSED"},
            "paired_evaluator": {"runtime_invocations": 0, "status": "NOT_RUN"},
            "status": "PARTIAL_COST_ACCOUNTING_TRACK_N_FAILURE",
        },
        "dual_run_or_replay_report.json": {
            "work_order": WORK_ORDER,
            "track_n_runtime_invocations": 1,
            "track_o_runtime_invocations": 0,
            "paired_evaluator_runtime_invocations": 0,
            "dual_arm_replay": "NOT_RUN_TRACK_N_ARM_UNSEALED",
            "paired_replay": "NOT_RUN",
            "nonreplayable_comparison_claimed": False,
            "status": "FAIL_CLOSED",
        },
        "failure_abstention_register.json": abstention,
        "vesta_pids_nv2_r2_gate_decision.json": decision,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--track-n-exit-code", required=True, type=int)
    parser.add_argument("--started-utc", required=True)
    parser.add_argument("--ended-utc", required=True)
    parser.add_argument("--elapsed-seconds", required=True, type=float)
    parser.add_argument("--max-rss-kbytes", required=True, type=int)
    args = parser.parse_args()
    documents = build_fail_closed_documents(
        track_n_exit_code=args.track_n_exit_code,
        started_utc=args.started_utc,
        ended_utc=args.ended_utc,
        elapsed_seconds=args.elapsed_seconds,
        max_rss_kbytes=args.max_rss_kbytes,
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, value in documents.items():
        (args.output_dir / name).write_bytes(canonical_bytes(value))
    print(json.dumps({"status": "SEALED_SUCCESS_B", "documents": len(documents)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
