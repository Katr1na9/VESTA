from __future__ import annotations

import json
from pathlib import Path

from vesta_pids_nv2_r2_fail_closed_independent_verifier import verify_closeout


def _write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def test_verifier_matches_fail_closed_unsealed_track_n_fixture(tmp_path: Path) -> None:
    _write(tmp_path / "phase0_independent_verifier_report.json", {"status": "MATCH"})
    _write(
        tmp_path / "vesta_pids_nv2_r2_gate_decision.json",
        {
            "success_criterion": "SUCCESS-B",
            "vesta_pids_nv2_r2_gate": "BLOCKED_TRACK_N_OFFICIAL_NATURAL_RUNTIME_FAILURE",
            "n_track_n_runtime_invocations": 1,
            "n_track_o_runtime_invocations": 0,
            "n_evaluator_paired_runtime_invocations": 0,
            "comparison_executed": False,
            "superiority_authorized": False,
        },
    )
    _write(
        tmp_path / "failure_abstention_register.json",
        {
            "track_n_arm_sealed": False,
            "downstream_track_o_started": False,
            "join_invoked": False,
            "paired_evaluator_invoked": False,
            "zero_imputation_used": False,
        },
    )
    _write(
        tmp_path / "paired_comparison_table.json",
        {
            "status": "NOT_RUN_FAIL_CLOSED_TRACK_N_ARM_UNSEALED",
            "track_n_metrics": None,
            "track_o_metrics": None,
            "zero_imputation": False,
        },
    )
    (tmp_path / "track_n_arm").mkdir()
    (tmp_path / "track_n_arm" / "exit_code.txt").write_text("137\n", encoding="utf-8")
    (tmp_path / "track_n_arm" / "finished.marker").write_text("FINISHED\n", encoding="utf-8")

    report = verify_closeout(tmp_path)

    assert report["status"] == "MATCH"
    assert report["n_mismatch"] == 0
    assert report["n_checks"] >= 20
