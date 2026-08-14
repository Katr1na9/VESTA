from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any


EXPECTED_GATE = "BLOCKED_TRACK_N_NON_OOM_RUNTIME_FAILURE"
EXPECTED_COMMAND_SHA = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
EXPECTED_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
MISSING_GT = "Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_06.csv"


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def compact_stderr(text: str) -> str:
    normalized = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", text.replace("\\", "/"))
    return re.sub(r"\s+", "", normalized)


def normalize_drvfs_artifact_path(path: str) -> str:
    return path.replace("\uf03a", ":")


def verify(result: Path, orthrus: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(name: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": name, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    arm = result / "track_n_arm"
    decision = load(result / "vesta_pids_np3_gate_decision.json")
    monitor = load(result / "monitor_summary.json")
    complete = load(result / "monitor_completeness_report.json")
    verdict = load(result / "track_n_survivability_verdict.json")
    diagnosis = load(result / "evaluation_failure_diagnosis.json")
    artifacts = load(result / "post_run_artifact_manifest.json")
    fence = load(result / "runtime_invocation_fence.json")
    requestability = load(result / "n_vs_o_requestability.json")
    nonclaims = load(result / "np3_non_claims.json")
    pins = load(result / "entry_pin_validation.json")
    command = load(result / "command_identity_attestation.json")
    p1 = load(result / "v0_3_and_ns2_reaffirmation_decision.json")

    rss_rows = [json.loads(line) for line in (arm / "orthrus_rss_trajectory.jsonl").read_text().splitlines() if line]
    mem_rows = [json.loads(line) for line in (arm / "system_memory_swap_timeseries.jsonl").read_text().splitlines() if line]
    gpu_rows = [json.loads(line) for line in (arm / "gpu_cuda_timeseries.jsonl").read_text().splitlines() if line]
    python_rss = [
        int(p.get("vmrss", 0))
        for row in rss_rows
        for p in row.get("processes", [])
        if p.get("name") == "python" and "src/orthrus.py" in p.get("cmdline", "")
    ]
    raw_peak_rss = max(python_rss)
    raw_peak_swap = max(int(row["swap_total_kbytes"]) - int(row["swap_free_kbytes"]) for row in mem_rows)
    raw_min_available = min(int(row["mem_available_kbytes"]) for row in mem_rows)
    gpu_used = []
    for row in gpu_rows:
        fields = [part.strip() for part in str(row.get("stdout", "")).split(",")]
        if row.get("exit_code") == 0 and len(fields) >= 2 and fields[1].isdigit():
            gpu_used.append(int(fields[1]))
    raw_peak_gpu = max(gpu_used)
    stderr = (arm / "stderr.log").read_text(encoding="utf-8", errors="replace")
    stderr_compact = compact_stderr(stderr)
    kernel = (arm / "kernel_journal_window.log").read_text(encoding="utf-8", errors="replace").lower()
    stdout = (arm / "stdout.log").read_text(encoding="utf-8", errors="replace")
    official_bytes = (arm / "official_command.txt").read_bytes()

    check("PINS_MATCH", pins.get("status") == "MATCH" and pins.get("n_mismatch") == 0, pins.get("n_mismatch"))
    check("COMMAND_ATTESTATION", command.get("byte_identical") is True and command.get("official_command_sha256") == EXPECTED_COMMAND_SHA, command.get("official_command_sha256"))
    check("RUNTIME_COMMAND_BYTES", hashlib.sha256(official_bytes).hexdigest() == EXPECTED_COMMAND_SHA, hashlib.sha256(official_bytes).hexdigest())
    check("P1_REAFFIRMED", p1.get("status") == "PASS" and p1.get("contract_v0_3_reaffirmed") is True and p1.get("ns2_platform_reaffirmed") is True, p1.get("status"))
    check("ONE_RUNTIME", int((arm / "runtime_invocation_count.txt").read_text().strip()) == 1 and fence.get("exactly_one_track_n_runtime") is True, fence.get("track_n_runtime_invocations"))
    check("WRAPPER_EXIT", int((arm / "exit_code.txt").read_text().strip()) == 1 and (arm / "finished.marker").exists(), (arm / "exit_code.txt").read_text().strip())
    check("MONITOR_EXIT", int((arm / "monitor_exit_code.txt").read_text().strip()) == 0, (arm / "monitor_exit_code.txt").read_text().strip())
    check("BOOT_CONTINUOUS_FILES", (arm / "boot_id.txt").read_text() == (arm / "boot_id_end.txt").read_text(), complete.get("boot_id_continuous"))
    check("BOOT_CONTINUOUS_SAMPLES", all(row.get("boot_matches_start") is True for row in mem_rows) and len({row.get("boot_id") for row in mem_rows}) == 1, len({row.get("boot_id") for row in mem_rows}))
    check("MONITORS_COMPLETE", complete.get("capacity_monitors_complete") is True and complete.get("status") == "COMPLETE", complete.get("status"))
    check("RAW_RSS_PEAK", monitor.get("peak_orthrus_rss_kbytes") == raw_peak_rss, raw_peak_rss)
    check("RAW_SWAP_PEAK", monitor.get("peak_system_swap_used_kbytes") == raw_peak_swap, raw_peak_swap)
    check("RAW_MIN_AVAILABLE", monitor.get("minimum_mem_available_kbytes") == raw_min_available, raw_min_available)
    check("RAW_GPU_PEAK", monitor.get("peak_gpu_memory_used_mib") == raw_peak_gpu, raw_peak_gpu)
    check("TRAINING_COMPLETED", "Training: 100%" in stderr and "1/1" in stderr and "GNN training loss Epoch: 01" in stdout, True)
    check("VALIDATION_COMPLETED", bool(re.search(r"val set with model_epoch_1:\s+100%.*22/22", stderr)), True)
    check("TEST_COMPLETED", bool(re.search(r"test set with model_epoch_1:\s+100%.*333/333", stderr)), True)
    check("MISSING_GT_CONFIRMED", "FileNotFoundError" in stderr and MISSING_GT in stderr_compact and diagnosis.get("missing_path_observed_in_stderr") is True, MISSING_GT)
    explicit_oom = ("out of memory" in kernel or "global_oom" in kernel) and "killed process" in kernel
    check("NO_KERNEL_OOM", explicit_oom is False and decision.get("kernel_proven_oom_this_run") is False, explicit_oom)
    check("NON_OOM_FAILURE_CLASS", diagnosis.get("status") == "CONFIRMED_NON_OOM_RUNTIME_FAILURE" and verdict.get("failure_class") == "NON_OOM_RUNTIME_FAILURE", verdict.get("failure_class"))
    check("SUCCESS_B_GATE", decision.get("success_criterion") == "SUCCESS-B" and decision.get("vesta_pids_np3_gate") == EXPECTED_GATE, decision.get("vesta_pids_np3_gate"))
    check("NO_RESULTS_PTH_DECLARED", artifacts.get("results_pth_count") == 0 and artifacts.get("sealable_reconstruction_output") is False, artifacts.get("results_pth_count"))

    manifest_rows = artifacts.get("files", [])
    manifest = {row["path"]: row for row in manifest_rows}
    actual = sorted(p for p in (orthrus / "artifacts").rglob("*") if p.is_file())
    # DrvFS projects Linux colon as U+F03A on the Windows view.
    actual_map = {
        normalize_drvfs_artifact_path(p.relative_to(orthrus / "artifacts").as_posix()): p
        for p in actual
    }
    inventory_match = len(actual_map) == len(manifest) and all(
        rel in actual_map
        and actual_map[rel].stat().st_size == int(row["size_bytes"])
        and sha256_file(actual_map[rel]) == row["sha256"]
        for rel, row in manifest.items()
    )
    check("ARTIFACT_INVENTORY_REPLAY", inventory_match, len(actual_map))
    check("NO_RESULTS_PTH_ACTUAL", not any(path.name == "results.pth" for path in actual), sum(path.name == "results.pth" for path in actual))
    head = subprocess.run(["git", "-C", str(orthrus), "rev-parse", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()
    tracked = subprocess.run(["git", "-C", str(orthrus), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True, check=False).stdout.strip()
    check("ORTHRUS_HEAD", head == EXPECTED_HEAD, head)
    check("ORTHRUS_TRACKED_CLEAN", tracked == "", tracked)
    check("NO_TRACK_O", fence.get("track_o_runtime_invocations") == 0, fence.get("track_o_runtime_invocations"))
    check("NO_PAIRED_EVALUATOR", fence.get("paired_evaluator_runtime_invocations") == 0, fence.get("paired_evaluator_runtime_invocations"))
    check("NO_COMPARISON", fence.get("n_vs_o_comparison_executed") is False, fence.get("n_vs_o_comparison_executed"))
    check("N_VS_O_NOT_REQUESTABLE", requestability.get("n_vs_o_requestable") is False and requestability.get("status") == "NOT_REQUESTABLE", requestability.get("status"))
    check("NO_SUPERIORITY", nonclaims.get("superiority_authorized") is False, nonclaims.get("superiority_authorized"))
    check("NO_UNIVERSAL_SUFFICIENCY", nonclaims.get("universal_24_plus_8_sufficiency_claimed") is False, nonclaims.get("universal_24_plus_8_sufficiency_claimed"))
    check("NO_UNIQUE_CAUSE", nonclaims.get("unique_root_cause_claimed_solved") is False, nonclaims.get("unique_root_cause_claimed_solved"))
    preserved = ["ns2_preserved", "ns1_preserved", "np2_preserved", "nr1_preserved", "nc1_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"]
    check("HISTORY_PRESERVED", all(decision.get(key) is True for key in preserved), preserved)
    check("NO_BRANCH_A_INCREASE", decision.get("branch_a_memory_swap_increase_applied") is False, decision.get("branch_a_memory_swap_increase_applied"))
    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {
        "schema_version": "vesta-pids-np3-independent-verifier-v0.1",
        "n_checks": len(checks),
        "n_match": len(checks) - mismatch,
        "n_mismatch": mismatch,
        "checks": checks,
        "generator_imported": False,
        "status": "MATCH" if mismatch == 0 else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--orthrus-root", type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.result, args.orthrus_root)
    (args.result / "independent_verifier_report.json").write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({"status": report["status"], "checks": report["n_checks"], "mismatch": report["n_mismatch"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
