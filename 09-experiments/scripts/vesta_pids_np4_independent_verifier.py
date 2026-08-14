from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any


EXPECTED_GATE = "PASS_TRACK_N_OFFICIAL_NATURAL_RUNTIME_SURVIVED_UNDER_NS2_V0_3_AND_NG1_GT"
EXPECTED_COMMAND_SHA = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
EXPECTED_RESULTS_SHA = "d65f016e6c7dc7a5f828a3d182442760b405fcc2928a7de1fa6c1eb76a2b62fa"
EXPECTED_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
EXPECTED_GT_HEAD = "012f321f46137650496e639b0ad7e0a66db07a73"


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_drvfs_artifact_path(path: str) -> str:
    return path.replace("\uf03a", ":")


def run_git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False).stdout.strip()


def verify(result: Path, orthrus: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(name: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": name, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    arm = result / "track_n_arm"
    decision = load(result / "vesta_pids_np4_gate_decision.json")
    monitor = load(result / "monitor_summary.json")
    complete = load(result / "monitor_completeness_report.json")
    verdict = load(result / "track_n_survivability_verdict.json")
    gt_runtime = load(result / "gt_runtime_load_report.json")
    artifacts = load(result / "post_run_artifact_manifest.json")
    fence = load(result / "runtime_invocation_fence.json")
    requestability = load(result / "n_vs_o_requestability.json")
    nonclaims = load(result / "np4_non_claims.json")
    surface = load(result / "scientific_surface_preservation.json")
    pins = load(result / "pins_attestation.json")
    command = load(result / "command_identity_attestation.json")
    p1 = load(result / "p1_reaffirmation_decision.json")
    ng1 = load(result / "ng1_gt_reaffirmation.json")
    unit = load(result / "unit_identity_attestation.json")
    np3 = load(result / "np3_history_preservation.json")

    rss_rows = [json.loads(line) for line in (arm / "orthrus_rss_trajectory.jsonl").read_text().splitlines() if line]
    mem_rows = [json.loads(line) for line in (arm / "system_memory_swap_timeseries.jsonl").read_text().splitlines() if line]
    gpu_rows = [json.loads(line) for line in (arm / "gpu_cuda_timeseries.jsonl").read_text().splitlines() if line]
    python_rss = [int(p.get("vmrss", 0)) for row in rss_rows for p in row.get("processes", []) if p.get("name") == "python" and "src/orthrus.py" in p.get("cmdline", "")]
    raw_peak_rss = max(python_rss)
    raw_peak_swap = max(int(row["swap_total_kbytes"]) - int(row["swap_free_kbytes"]) for row in mem_rows)
    raw_min_available = min(int(row["mem_available_kbytes"]) for row in mem_rows)
    gpu_used: list[int] = []
    for row in gpu_rows:
        fields = [part.strip() for part in str(row.get("stdout", "")).split(",")]
        if row.get("exit_code") == 0 and len(fields) >= 2 and fields[1].isdigit():
            gpu_used.append(int(fields[1]))
    stdout = (arm / "stdout.log").read_text(encoding="utf-8", errors="replace")
    stderr = (arm / "stderr.log").read_text(encoding="utf-8", errors="replace")
    combined = stdout + stderr
    kernel = (arm / "kernel_journal_window.log").read_text(encoding="utf-8", errors="replace").lower()
    official_bytes = (arm / "official_command.txt").read_bytes()

    check("PINS_MATCH_19_OF_19", pins.get("status") == "MATCH" and pins.get("n_mismatch") == 0 and pins.get("n_pins") == 19, pins.get("n_pins"))
    check("COMMAND_ATTESTATION", command.get("byte_identical") is True and command.get("official_command_sha256") == EXPECTED_COMMAND_SHA, command.get("official_command_sha256"))
    check("RUNTIME_COMMAND_BYTES", hashlib.sha256(official_bytes).hexdigest() == EXPECTED_COMMAND_SHA, hashlib.sha256(official_bytes).hexdigest())
    check("P1_REAFFIRMED", p1.get("status") == "PASS" and all(p1.get(k) is True for k in ["contract_v0_3_reaffirmed", "ns2_platform_reaffirmed", "ng1_gt_reaffirmed"]), p1.get("status"))
    check("NG1_GT_THREE_OF_THREE", ng1.get("status") == "PASS" and len(ng1.get("rows", [])) == 3 and all(row.get("status") == "MATCH" for row in ng1.get("rows", [])), len(ng1.get("rows", [])))
    check("UNIT_UNCHANGED", unit.get("status") == "MATCH" and all(unit.get(k) is True for k in ["nb1_unit_unchanged", "checkpoint_unchanged", "orthrus_source_unchanged", "gt_package_unchanged"]), unit.get("status"))
    check("NP3_HISTORY_PRESERVED", np3.get("status") == "PRESERVED" and np3.get("np3_official_track_n_invocations_recorded") == 1 and np3.get("np3_post_erratum_rerun_recorded") == 0, np3.get("status"))
    check("ONE_RUNTIME", int((arm / "runtime_invocation_count.txt").read_text().strip()) == 1 and fence.get("exactly_one_track_n_runtime") is True, fence.get("track_n_runtime_invocations"))
    check("WRAPPER_EXIT_ZERO", int((arm / "exit_code.txt").read_text().strip()) == 0 and (arm / "finished.marker").exists(), (arm / "exit_code.txt").read_text().strip())
    check("MONITOR_EXIT_ZERO", int((arm / "monitor_exit_code.txt").read_text().strip()) == 0, (arm / "monitor_exit_code.txt").read_text().strip())
    check("BOOT_CONTINUOUS_FILES", (arm / "boot_id.txt").read_text() == (arm / "boot_id_end.txt").read_text(), complete.get("boot_id_continuous"))
    check("BOOT_CONTINUOUS_SAMPLES", all(row.get("boot_matches_start") is True for row in mem_rows) and len({row.get("boot_id") for row in mem_rows}) == 1, len({row.get("boot_id") for row in mem_rows}))
    check("MONITORS_COMPLETE", complete.get("capacity_monitors_complete") is True and complete.get("status") == "COMPLETE", complete.get("status"))
    check("RAW_RSS_PEAK", monitor.get("peak_orthrus_rss_kbytes") == raw_peak_rss, raw_peak_rss)
    check("RAW_SWAP_PEAK", monitor.get("peak_system_swap_used_kbytes") == raw_peak_swap, raw_peak_swap)
    check("RAW_MIN_AVAILABLE", monitor.get("minimum_mem_available_kbytes") == raw_min_available, raw_min_available)
    check("RAW_GPU_PEAK", monitor.get("peak_gpu_memory_used_mib") == max(gpu_used), max(gpu_used))
    check("TRAINING_COMPLETED", "Training: 100%" in stderr and "GNN training loss Epoch: 01" in stdout, True)
    check("VALIDATION_COMPLETED", bool(re.search(r"val set with model_epoch_1:\s+100%.*22/22", stderr)), True)
    check("TEST_COMPLETED", bool(re.search(r"test set with model_epoch_1:\s+100%.*333/333", stderr)), True)
    check("GT_RUNTIME_LOADED", "Found 4887/4889 edge labels." in stdout and gt_runtime.get("gt_load_succeeded") is True, gt_runtime.get("found_edge_labels"))
    check("EVALUATION_COMPLETED", "Evaluation of model model_epoch_1" in stdout and gt_runtime.get("evaluation_completed") is True, True)
    check("TRACING_AND_RUN_FINISHED", "After attack_reconstruction" in stdout and "Run finished." in stdout and gt_runtime.get("tracing_completed") is True, True)
    explicit_oom = ("out of memory" in kernel or "global_oom" in kernel) and "killed process" in kernel
    check("NO_KERNEL_OOM", explicit_oom is False and decision.get("kernel_proven_oom_this_run") is False, explicit_oom)
    check("SUCCESS_A_GATE", decision.get("success_criterion") == "SUCCESS-A" and decision.get("vesta_pids_np4_gate") == EXPECTED_GATE, decision.get("vesta_pids_np4_gate"))
    check("RESULTS_PTH_DECLARED", artifacts.get("results_pth_count") == 1 and artifacts.get("results_pth_sha256") == EXPECTED_RESULTS_SHA and artifacts.get("sealable_reconstruction_output") is True, artifacts.get("results_pth_count"))

    manifest = {row["path"]: row for row in artifacts.get("files", [])}
    actual = sorted(path for path in (orthrus / "artifacts").rglob("*") if path.is_file())
    actual_map = {normalize_drvfs_artifact_path(path.relative_to(orthrus / "artifacts").as_posix()): path for path in actual}
    inventory_match = len(actual_map) == len(manifest) and all(rel in actual_map and actual_map[rel].stat().st_size == int(row["size_bytes"]) and sha256_file(actual_map[rel]) == row["sha256"] for rel, row in manifest.items())
    check("ARTIFACT_INVENTORY_REPLAY", inventory_match, len(actual_map))
    result_paths = [path for path in actual if path.name == "results.pth"]
    check("RESULTS_PTH_ACTUAL_SHA", len(result_paths) == 1 and sha256_file(result_paths[0]) == EXPECTED_RESULTS_SHA, len(result_paths))
    head = run_git("-C", str(orthrus), "rev-parse", "HEAD")
    tracked = run_git("-C", str(orthrus), "status", "--porcelain", "--untracked-files=no")
    gt_root = orthrus / "Ground_Truth/darpa"
    gt_head = run_git("-C", str(gt_root), "rev-parse", "HEAD")
    gt_tracked = run_git("-C", str(gt_root), "status", "--porcelain", "--untracked-files=no")
    check("ORTHRUS_HEAD", head == EXPECTED_HEAD, head)
    check("ORTHRUS_TRACKED_CLEAN", tracked == "", tracked)
    check("GT_SUBMODULE_HEAD", gt_head == EXPECTED_GT_HEAD, gt_head)
    check("GT_SUBMODULE_TRACKED_CLEAN", gt_tracked == "", gt_tracked)
    check("NO_TRACK_O", fence.get("track_o_runtime_invocations") == 0, fence.get("track_o_runtime_invocations"))
    check("NO_PAIRED_EVALUATOR", fence.get("paired_evaluator_runtime_invocations") == 0, fence.get("paired_evaluator_runtime_invocations"))
    check("NO_COMPARISON", fence.get("n_vs_o_comparison_executed") is False, fence.get("n_vs_o_comparison_executed"))
    check("N_VS_O_REQUESTABLE_SEPARATE_WO", requestability.get("n_vs_o_requestable") is True and requestability.get("separate_owner_work_order_required") is True and requestability.get("status") == "REQUESTABLE_NOT_EXECUTED", requestability.get("status"))
    check("NO_SUPERIORITY", nonclaims.get("superiority_authorized") is False, nonclaims.get("superiority_authorized"))
    check("NO_UNIVERSAL_SUFFICIENCY", nonclaims.get("universal_24_plus_8_sufficiency_claimed") is False, nonclaims.get("universal_24_plus_8_sufficiency_claimed"))
    check("NO_GT_SYNTHESIS", decision.get("gt_synthesis_used") is False and gt_runtime.get("gt_synthesis_used") is False, decision.get("gt_synthesis_used"))
    check("NO_BRANCH_A_INCREASE", decision.get("branch_a_memory_swap_increase_applied") is False, decision.get("branch_a_memory_swap_increase_applied"))
    preserved = ["np3_preserved", "ng1_preserved", "ns2_preserved", "ns1_preserved", "np2_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"]
    check("HISTORY_PRESERVED", all(decision.get(key) is True for key in preserved), preserved)
    check("SCIENTIFIC_SURFACE_PRESERVED", surface.get("scientific_surface_unchanged") is True and surface.get("status") == "PASS", surface.get("status"))
    check("VERDICT_SUCCESS_A", verdict.get("status") == EXPECTED_GATE and verdict.get("results_pth_present") is True and verdict.get("gt_load_succeeded") is True, verdict.get("status"))
    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {"schema_version": "vesta-pids-np4-independent-verifier-v0.1", "n_checks": len(checks), "n_match": len(checks) - mismatch, "n_mismatch": mismatch, "checks": checks, "generator_imported": False, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--orthrus-root", type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.result, args.orthrus_root)
    (args.result / "independent_verifier_report.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": report["status"], "checks": report["n_checks"], "mismatch": report["n_mismatch"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
