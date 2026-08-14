from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-a", required=True)
    parser.add_argument("--run-b", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    a, b = Path(args.run_a), Path(args.run_b)
    names = ["track_f_core_output.json", "pre_ht2_track_f_output_seal.json", "track_f_f6_batch_validation.json", "ht2_runtime_invocation_report.json", "no_backflow_decision.json", "stage_ledger.json"]
    equality = {name: sha(a / name) == sha(b / name) for name in names}
    invocation = json.loads((a / "ht2_runtime_invocation_report.json").read_text(encoding="utf-8"))
    seal = json.loads((a / "pre_ht2_track_f_output_seal.json").read_text(encoding="utf-8"))
    exact = json.loads((a / "track_f_f6_batch_validation.json").read_text(encoding="utf-8"))
    no_backflow = json.loads((a / "no_backflow_decision.json").read_text(encoding="utf-8"))
    checks = {
        "dual_replay_byte_exact": all(equality.values()),
        "exact_f6_batch_unchanged": exact["candidate_sha256"] == exact["sealed_sha256"] == invocation["input_sha256_before"] == invocation["input_sha256_after"] == seal["f6_batch_sha256"],
        "frozen_ht2_rejection_code": invocation["accepted"] is False and invocation["error_code"] == "INVALID_REQUESTED_OPERATIONS",
        "repair_attempted_false": invocation["repair_attempted"] is False,
        "no_backflow": no_backflow["status"] == "PASS" and no_backflow["backflow_detected"] is False,
        "f7_absent": not (a / "f7_integrated_output.json").exists() and not (b / "f7_integrated_output.json").exists(),
    }
    report = {"status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks, "replay_file_equality": equality, "issuer_module_imported": False, "track_f_runtime_invoked": False, "ht2_runtime_invoked": False, "native_runtime_imported": False, "natural_data_read": False, "ground_truth_read": False, "cadets_e3_read": False, "u5_read": False}
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
