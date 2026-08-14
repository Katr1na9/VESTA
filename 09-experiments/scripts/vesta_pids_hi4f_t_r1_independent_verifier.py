from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = Path(args.result_dir)
    output = Path(args.output)
    a = json.loads((result / "run_a" / "fixture_preflight.json").read_text(encoding="utf-8"))
    b = json.loads((result / "run_b" / "fixture_preflight.json").read_text(encoding="utf-8"))
    replay = json.loads((result / "replay_report.json").read_text(encoding="utf-8"))
    checks = {
        "registered_20": a["registered"] == b["registered"] == 20,
        "one_executable": a["executable"] == b["executable"] == 1,
        "nineteen_ambiguous": a["ambiguous"] == b["ambiguous"] == 19,
        "no_partial_execution": not a["execution_started"] and not b["execution_started"],
        "no_favorable_subset": not a["favorable_subset_selected"] and not b["favorable_subset_selected"],
        "no_materialization": not a["materialization_attempted"] and not b["materialization_attempted"],
        "no_ht2_runtime": a["ht2_runtime_invocations"] == b["ht2_runtime_invocations"] == 0,
        "no_f7": not a["f7_sealed"] and not b["f7_sealed"],
        "no_f8": not a["f8_executed"] and not b["f8_executed"],
        "success_b_gate": a["gate"] == b["gate"] == "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS",
        "byte_replay": replay["status"] == "BYTE_EXACT_MATCH" and replay["all_equal"],
        "fixture_hashes_sealed": all(row["sha256"] == row["sealed_sha256"] for row in a["fixture_rows"] + b["fixture_rows"]),
        "downstream_not_requestable": not a["natural_input_readiness_requestable"] and not b["natural_input_readiness_requestable"],
    }
    report = {
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
        "checks": checks,
        "issuer_module_imported": False,
        "track_f_runtime_imported": False,
        "c1_runtime_imported": False,
        "ht2_runtime_imported": False,
        "ht2_runtime_invoked": False,
        "natural_data_read": False,
        "cadets_e3_read": False,
        "ground_truth_read": False,
        "u5_read": False,
        "semantic_reimplementation_claimed": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(canonical_bytes(report))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())

