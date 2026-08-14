from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


EXPECTED_GATE = "BLOCKED_TRACK_N_OFFICIAL_NATURAL_RUNTIME_FAILURE"


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_closeout(root: Path) -> dict[str, Any]:
    phase0 = _load(root / "phase0_independent_verifier_report.json")
    decision = _load(root / "vesta_pids_nv2_r2_gate_decision.json")
    abstention = _load(root / "failure_abstention_register.json")
    paired = _load(root / "paired_comparison_table.json")
    rows: list[dict[str, Any]] = []

    def check(check_id: str, observed: Any, expected: Any) -> None:
        rows.append(
            {
                "check_id": check_id,
                "observed": observed,
                "expected": expected,
                "status": "MATCH" if observed == expected else "MISMATCH",
            }
        )

    check("PHASE0_VERIFIER", phase0.get("status"), "MATCH")
    if (root / "entry_pin_validation.json").is_file():
        pins = _load(root / "entry_pin_validation.json")
        check("ENTRY_PINS_STATUS", pins.get("status"), "MATCH")
        check("ENTRY_PINS_MISMATCH", pins.get("n_mismatch"), 0)
    check("SUCCESS_CRITERION", decision.get("success_criterion"), "SUCCESS-B")
    check("GATE", decision.get("vesta_pids_nv2_r2_gate"), EXPECTED_GATE)
    check("TRACK_N_INVOCATIONS", decision.get("n_track_n_runtime_invocations"), 1)
    check("TRACK_O_INVOCATIONS", decision.get("n_track_o_runtime_invocations"), 0)
    check(
        "EVALUATOR_INVOCATIONS",
        decision.get("n_evaluator_paired_runtime_invocations"),
        0,
    )
    check("COMPARISON_EXECUTED", decision.get("comparison_executed"), False)
    check("SUPERIORITY_AUTHORIZED", decision.get("superiority_authorized"), False)
    check("TRACK_N_SEALED", abstention.get("track_n_arm_sealed"), False)
    check("TRACK_O_STARTED", abstention.get("downstream_track_o_started"), False)
    check("JOIN_INVOKED", abstention.get("join_invoked"), False)
    check("PAIRED_EVALUATOR_INVOKED", abstention.get("paired_evaluator_invoked"), False)
    check("ZERO_IMPUTATION_REGISTER", abstention.get("zero_imputation_used"), False)
    check(
        "PAIRED_STATUS",
        paired.get("status"),
        "NOT_RUN_FAIL_CLOSED_TRACK_N_ARM_UNSEALED",
    )
    check("TRACK_N_METRICS", paired.get("track_n_metrics"), None)
    check("TRACK_O_METRICS", paired.get("track_o_metrics"), None)
    check("ZERO_IMPUTATION_TABLE", paired.get("zero_imputation"), False)
    exit_path = root / "track_n_arm" / "exit_code.txt"
    exit_code = int(exit_path.read_text(encoding="utf-8").strip()) if exit_path.is_file() else None
    check("TRACK_N_EXIT_CODE", exit_code, 137)
    check("TRACK_N_FINISHED_MARKER", (root / "track_n_arm" / "finished.marker").is_file(), True)
    check("TRACK_N_OUTPUT_ABSENT", (root / "track_n_arm" / "track_n_output.json").is_file(), False)
    check("TRACK_O_ARM_ABSENT", (root / "track_o_arm").exists(), False)
    check("JOINED_OUTPUT_ABSENT", (root / "joined_outputs.json").is_file(), False)
    n_mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {
        "schema_version": "vesta-pids-nv2-r2-fail-closed-independent-verifier-v0.1",
        "n_checks": len(rows),
        "n_match": len(rows) - n_mismatch,
        "n_mismatch": n_mismatch,
        "rows": rows,
        "verifier_imported_closeout_generator": False,
        "status": "MATCH" if n_mismatch == 0 else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    report = verify_closeout(args.result_root)
    (args.result_root / "independent_verifier_report.json").write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": report["status"], "checks": report["n_checks"]}))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
