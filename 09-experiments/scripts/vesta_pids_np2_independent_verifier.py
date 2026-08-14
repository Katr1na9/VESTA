from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


EXPECTED_GATE = "BLOCKED_TRACK_N_NON_OOM_RUNTIME_FAILURE"
EXPECTED_COMMAND_SHA = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(root: Path, name: str) -> dict[str, Any]:
    return json.loads((root / name).read_text(encoding="utf-8"))


def raw_monitor_peaks(root: Path) -> dict[str, int | None]:
    peak_rss: int | None = None
    with (root / "track_n_arm/orthrus_rss_trajectory.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            for process in row.get("processes", []):
                if process.get("name") == "python" and "src/orthrus.py" in process.get("cmdline", ""):
                    value = int(process.get("vmrss", 0))
                    peak_rss = value if peak_rss is None else max(peak_rss, value)
    peak_swap: int | None = None
    min_available: int | None = None
    with (root / "track_n_arm/system_memory_swap_timeseries.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            used = int(row["swap_total_kbytes"]) - int(row["swap_free_kbytes"])
            available = int(row["mem_available_kbytes"])
            peak_swap = used if peak_swap is None else max(peak_swap, used)
            min_available = available if min_available is None else min(min_available, available)
    return {"peak_rss": peak_rss, "peak_swap": peak_swap, "min_available": min_available}


def verify(result: Path, orthrus_root: Path | None = None) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    pins = load(result, "entry_pin_validation.json")
    command = load(result, "command_identity_attestation.json")
    unit = load(result, "unit_identity_attestation.json")
    reaffirm = load(result, "v0_2_reaffirmation_decision.json")
    monitor = load(result, "monitor_summary.json")
    complete = load(result, "monitor_completeness_report.json")
    journal = load(result, "kernel_journal_attribution.json")
    artifacts = load(result, "post_run_artifact_manifest.json")
    verdict = load(result, "track_n_survivability_verdict.json")
    fence = load(result, "runtime_invocation_fence.json")
    nonclaims = load(result, "np2_non_claims.json")
    decision = load(result, "vesta_pids_np2_gate_decision.json")
    raw = raw_monitor_peaks(result)
    journal_text = (result / "track_n_arm/kernel_journal_previous_boot.txt").read_text(encoding="utf-8").lower()
    check("PINS", pins.get("status") == "MATCH" and pins.get("n_mismatch") == 0, pins.get("n_mismatch"))
    check("COMMAND_SHA", command.get("official_command_sha256") == EXPECTED_COMMAND_SHA, command.get("official_command_sha256"))
    check("COMMAND_BYTE_IDENTICAL", command.get("byte_identical") is True, command.get("byte_identical"))
    check("NB1_UNIT", unit.get("nb1_unit_unchanged") is True, unit.get("status"))
    check("CONTRACT_REAFFIRMED", reaffirm.get("contract_v0_2_reaffirmed") is True, reaffirm.get("status"))
    check("ONE_TRACK_N", fence.get("track_n_runtime_invocations") == 1 and fence.get("exactly_one_track_n_runtime") is True, fence.get("track_n_runtime_invocations"))
    check("RAW_RSS_PEAK", monitor.get("peak_orthrus_python_rss_kbytes") == raw["peak_rss"], raw["peak_rss"])
    check("RAW_SWAP_PEAK", monitor.get("peak_system_swap_used_kbytes") == raw["peak_swap"], raw["peak_swap"])
    check("RAW_MIN_AVAILABLE", monitor.get("minimum_mem_available_kbytes") == raw["min_available"], raw["min_available"])
    check("WRAPPER_NOT_FINALIZED", complete.get("exit_code_recorded") is False and complete.get("finished_marker_recorded") is False, complete.get("status"))
    check("MONITORS_INCOMPLETE", complete.get("capacity_monitors_complete") is False, complete.get("capacity_monitors_complete"))
    explicit_oom = ("global_oom" in journal_text or "out of memory" in journal_text) and "killed process" in journal_text and "python" in journal_text
    check("NO_EXPLICIT_OOM", explicit_oom is False and journal.get("kernel_proven_oom") is False, explicit_oom)
    check("DXG_WARNING", "dxgvmb_send_wait_sync_object_gpu" in journal_text and journal.get("dxg_kernel_warning") is True, journal.get("dxg_kernel_warning"))
    check("NO_DXG_CAUSAL_UPLIFT", journal.get("dxg_causal_attribution_claimed") is False, journal.get("causal_conclusion"))
    check("NO_RESULTS_PTH", artifacts.get("results_pth_count") == 0 and artifacts.get("sealable_reconstruction_output") is False, artifacts.get("results_pth_count"))
    if orthrus_root is not None:
        files = artifacts.get("files", [])
        path_map = {row["path"]: row for row in files}
        actual = sorted(p for p in (orthrus_root / "artifacts").rglob("*") if p.is_file())
        hashes_match = len(actual) == len(files) and all(
            path.relative_to(orthrus_root / "artifacts").as_posix() in path_map
            and path.stat().st_size == path_map[path.relative_to(orthrus_root / "artifacts").as_posix()]["bytes"]
            and sha256_file(path) == path_map[path.relative_to(orthrus_root / "artifacts").as_posix()]["sha256"]
            for path in actual
        )
        check("PARTIAL_ARTIFACT_HASHES", hashes_match, len(actual))
    check("OTHER_FAIL", verdict.get("verdict") == "OTHER_FAIL" and verdict.get("kernel_proven_oom_this_run") is False, verdict.get("verdict"))
    check("SUCCESS_B_GATE", decision.get("success_criterion") == "SUCCESS-B" and decision.get("vesta_pids_np2_gate") == EXPECTED_GATE, decision.get("vesta_pids_np2_gate"))
    check("NO_TRACK_O", fence.get("track_o_runtime_invocations") == 0, fence.get("track_o_runtime_invocations"))
    check("NO_EVALUATOR", fence.get("paired_evaluator_runtime_invocations") == 0, fence.get("paired_evaluator_runtime_invocations"))
    check("NO_COMPARISON", fence.get("n_vs_o_comparison_executed") is False, fence.get("n_vs_o_comparison_executed"))
    check("NO_SUPERIORITY", nonclaims.get("superiority_authorized") is False, nonclaims.get("superiority_authorized"))
    check("HISTORY_PRESERVED", all(decision.get(key) is True for key in ["np1_preserved", "nr1_preserved", "nc1_preserved", "nv2_r2_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"]), "preservation_bits")
    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {
        "schema_version": "vesta-pids-np2-independent-verifier-v0.1",
        "n_checks": len(checks),
        "n_match": len(checks) - mismatch,
        "n_mismatch": mismatch,
        "checks": checks,
        "generator_imported": False,
        "status": "MATCH" if mismatch == 0 else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--orthrus-root", type=Path)
    args = parser.parse_args()
    report = verify(args.result, args.orthrus_root)
    (args.result / "independent_verifier_report.json").write_bytes(
        (json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    )
    print(json.dumps({"status": report["status"], "checks": report["n_checks"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
