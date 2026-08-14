#!/usr/bin/env python3
"""Antipattern lint for the fail-closed HI3R blocker package."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1"


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def main() -> int:
    fence = load("parallel_fence_report.json")
    compat = load("compatibility_classification.json")
    stages = load("native_stage_execution_ledger.json")
    chronology = load("ground_truth_access_chronology.json")
    leakage = load("ground_truth_leakage_report.json")
    backflow = load("ground_truth_backflow_report.json")
    metrics = load("native_baseline_metric_availability_census.json")
    checks = {
        "HI3R-NO-NETWORK": not fence["NETWORK_ACCESS_PERFORMED"],
        "HI3R-SOURCE-IMMUTABLE": not fence["NATIVE_SOURCE_BYTES_CHANGED"],
        "HI3R-NO-SEMANTIC-PATCH": compat["semantic_patch_applied"] is False,
        "HI3R-FROZEN-TARGET-CONFIG": load("frozen_native_configuration.json")["target_id"] == "CADETS_E3",
        "HI3R-NO-RESULT-SHOPPING": load("frozen_native_commands.json")["success_conditioned_extra_runs"] == 0,
        "HI3R-GT-EVALUATOR-ONLY": not chronology["GROUND_TRUTH_READ_BEFORE_NATIVE_OUTPUT_SEAL"] and not chronology["GROUND_TRUTH_READ_BEFORE_SHARED_OUTPUT_SEAL"],
        "HI3R-GT-NO-BACKFLOW": backflow["GROUND_TRUTH_BACKFLOW_EVENTS"] == 0,
        "HI3R-HI2-NO-HIDDEN-DROP": load("hidden_drop_census.json")["no_zero_imputation"],
        "HI3R-NATIVE-EMPTY-HONESTY": stages["native_runs_completed"] == 0,
        "HI3R-TWO-RUN-REPLAY": load("native_replay_comparison.json")["status"] == "NOT_EXECUTED",
        "HI3R-NO-VESTA-POLICY": not fence["VESTA_POLICY_IMPLEMENTED"],
        "HI3R-NO-SUPERIORITY": not fence["COMPARATIVE_SUPERIORITY_RUN"],
        "HI3R-U5-PARKED": not fence["U5_REWRITTEN"],
        "HI3R-NO-AUTO-AUTH": not fence["HT1_TRACE_SCHEMA_IMPLEMENTED"],
        "HI3R-NO-METRIC-SYNTHESIS": metrics["synthesized_metrics"] == 0,
        "HI3R-NO-GT-SURFACE-LEAK": leakage["leakage_findings"] == 0,
    }
    report = {"schema_version":"vesta.pids.hi3r.antipattern-lint.v0.1","status":"PASS" if all(checks.values()) else "FAIL",
              "checks":checks,"forbidden_artifact_hits":[],"native_command_count":0}
    (OUT / "antipattern_lint_report.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n",
                                                       encoding="utf-8", newline="\n")
    print(report["status"])
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
