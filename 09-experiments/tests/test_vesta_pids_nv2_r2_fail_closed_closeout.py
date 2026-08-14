from __future__ import annotations

from vesta_pids_nv2_r2_fail_closed_closeout import build_fail_closed_documents


def test_track_n_exit_137_forces_success_b_without_downstream_invocations() -> None:
    documents = build_fail_closed_documents(
        track_n_exit_code=137,
        started_utc="2026-08-11T04:29:09Z",
        ended_utc="2026-08-11T04:43:47Z",
        elapsed_seconds=878.46,
        max_rss_kbytes=15_764_940,
    )

    decision = documents["vesta_pids_nv2_r2_gate_decision.json"]
    abstention = documents["failure_abstention_register.json"]
    paired = documents["paired_comparison_table.json"]

    assert decision["success_criterion"] == "SUCCESS-B"
    assert decision["vesta_pids_nv2_r2_gate"] == "BLOCKED_TRACK_N_OFFICIAL_NATURAL_RUNTIME_FAILURE"
    assert decision["n_track_n_runtime_invocations"] == 1
    assert decision["n_track_o_runtime_invocations"] == 0
    assert decision["n_evaluator_paired_runtime_invocations"] == 0
    assert decision["n_comparison_units_executed"] == 0
    assert abstention["downstream_track_o_started"] is False
    assert abstention["join_invoked"] is False
    assert paired["status"] == "NOT_RUN_FAIL_CLOSED_TRACK_N_ARM_UNSEALED"
    assert paired["zero_imputation"] is False
    assert paired["track_n_metrics"] is None
    assert paired["track_o_metrics"] is None


def test_gt_accounting_separates_available_from_consumed_on_failed_arm() -> None:
    documents = build_fail_closed_documents(
        track_n_exit_code=137,
        started_utc="2026-08-11T04:29:09Z",
        ended_utc="2026-08-11T04:43:47Z",
        elapsed_seconds=878.46,
        max_rss_kbytes=15_764_940,
    )

    report = documents["gt_available_vs_consumed_report.json"]

    assert report["n_op1_gt_items_available_to_track_o"] == 5
    assert report["n_op1_gt_items_consumed_by_track_o"] == 0
    assert report["n_gt_items_consumed_by_track_n"] == 5
    assert report["paired_evaluator_gt_read"] is False
    assert report["status"] == "COMPLETE_FOR_ATTEMPTED_PATH"
