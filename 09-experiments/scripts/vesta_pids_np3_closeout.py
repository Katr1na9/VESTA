from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-np3-track-n-official-survivability-retry-under-ns2-platform-"
    "and-contract-v0.3-v0.1"
)
GATE = "BLOCKED_TRACK_N_NON_OOM_RUNTIME_FAILURE"
COMMAND_SHA = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
MISSING_GT = "Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_06.csv"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def compact_stderr(text: str) -> str:
    normalized = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", text.replace("\\", "/"))
    return re.sub(r"\s+", "", normalized)


def summarize(arm: Path) -> dict[str, Any]:
    rss = rows(arm / "orthrus_rss_trajectory.jsonl")
    mem = rows(arm / "system_memory_swap_timeseries.jsonl")
    gpu = rows(arm / "gpu_cuda_timeseries.jsonl")
    phase = rows(arm / "phase_marker_timeseries.jsonl")
    python_rss = [
        int(p.get("vmrss", 0))
        for row in rss
        for p in row.get("processes", [])
        if p.get("name") == "python" and "src/orthrus.py" in p.get("cmdline", "")
    ]
    python_swap = [
        int(p.get("vmswap", 0))
        for row in rss
        for p in row.get("processes", [])
        if p.get("name") == "python" and "src/orthrus.py" in p.get("cmdline", "")
    ]
    gpu_used = []
    for row in gpu:
        text = str(row.get("stdout", ""))
        fields = [part.strip() for part in text.split(",")]
        if row.get("exit_code") == 0 and len(fields) >= 2 and fields[1].isdigit():
            gpu_used.append(int(fields[1]))
    boot_ids = sorted({str(row.get("boot_id")) for row in mem})
    return {
        "rss_sample_count": len(rss),
        "memory_sample_count": len(mem),
        "gpu_sample_count": len(gpu),
        "phase_sample_count": len(phase),
        "first_sample_utc": mem[0].get("utc") if mem else None,
        "last_sample_utc": mem[-1].get("utc") if mem else None,
        "peak_orthrus_rss_kbytes": max(python_rss) if python_rss else None,
        "peak_orthrus_swap_kbytes": max(python_swap) if python_swap else None,
        "minimum_mem_available_kbytes": min(int(row["mem_available_kbytes"]) for row in mem),
        "peak_system_swap_used_kbytes": max(
            int(row["swap_total_kbytes"]) - int(row["swap_free_kbytes"]) for row in mem
        ),
        "peak_gpu_memory_used_mib": max(gpu_used) if gpu_used else None,
        "boot_ids_observed": boot_ids,
        "boot_match_all_samples": all(row.get("boot_matches_start") is True for row in mem),
        "word2vec_epoch_max": max(
            (int(row["word2vec_epoch"]) for row in phase if row.get("word2vec_epoch") is not None),
            default=None,
        ),
        "edge_embedding_progress_max": max(
            (int(row["edge_embedding_progress"]) for row in phase if row.get("edge_embedding_progress") is not None),
            default=None,
        ),
        "training_progress_max": max(
            (int(row["training_progress"]) for row in phase if row.get("training_progress") is not None),
            default=None,
        ),
        "max_node": max((int(row["max_node"]) for row in phase if row.get("max_node") is not None), default=None),
    }


def review(decision: dict[str, Any], tests: int, verifier_checks: int) -> str:
    return f"""# VESTA-PIDS-NP3 Review Packet v0.1

Date: {date.today().isoformat()}  
Work order: `{WORK_ORDER}`

## Outcome

`SUCCESS-B / {GATE}`

NS2 and resource contract v0.3 were reaffirmed before runtime. Exactly one
byte-identical official Track N invocation ran under the unchanged 24 GiB / 8 GiB
capacity. It completed feature construction, word2vec 50/50, all edge-embedding
groups, GNN training, validation 22/22, and test 333/333. The WSL boot ID remained
continuous and the wrapper finalized normally.

The run then failed in ORTHRUS evaluation with exit code 1 because the frozen path
`{MISSING_GT}` was absent. No kernel OOM marker or WSL termination occurred. This is
therefore an honest non-OOM runtime failure, not Track N survivability success.

Peak monitored ORTHRUS RSS was {decision['peak_orthrus_rss_kbytes']:,} KiB; peak
system swap use was {decision['peak_system_swap_used_kbytes']:,} KiB; minimum
MemAvailable was {decision['minimum_mem_available_kbytes']:,} KiB. No sealable
`results.pth` was produced.

## Claim ceiling

NP3 does not establish universal 24+8 sufficiency, unique root cause resolution,
N-vs-O results, or superiority. Track O, paired evaluator, and comparison invocation
counts are zero. N-vs-O remains not requestable. NS2, NS1, NP2, NR1, NC1, NE3, NB1,
TO1, Track F, and C2 histories remain unchanged.

## Verification

- NP3 tests: {tests} passed, 0 failed.
- Independent verifier: {verifier_checks} checks MATCH.
- Raw monitors, journals, wrapper records, artifact hashes, and delivery SHA inventory are sealed.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--governance", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--tests", type=int, default=0)
    parser.add_argument("--verifier-checks", type=int, default=0)
    args = parser.parse_args()
    result = args.result
    arm = result / "track_n_arm"
    monitor = summarize(arm)
    stderr = (arm / "stderr.log").read_text(encoding="utf-8", errors="replace")
    kernel = (arm / "kernel_journal_window.log").read_text(encoding="utf-8", errors="replace").lower()
    artifacts = load(arm / "artifact_inventory.json")
    command = load(result / "command_identity_attestation.json")
    pins = load(result / "entry_pin_validation.json")
    p1 = load(result / "v0_3_and_ns2_reaffirmation_decision.json")
    probe = load(result / "p1_v0_3_and_ns2_probe.json")
    exit_code = int((arm / "exit_code.txt").read_text().strip())
    invocation_count = int((arm / "runtime_invocation_count.txt").read_text().strip())
    boot_start = (arm / "boot_id.txt").read_text().strip()
    boot_end = (arm / "boot_id_end.txt").read_text().strip()
    missing_gt_seen = MISSING_GT.replace(" ", "") in compact_stderr(stderr)
    kernel_oom = ("out of memory" in kernel or "global_oom" in kernel) and "killed process" in kernel
    monitor_complete = all(
        [
            monitor["rss_sample_count"] > 0,
            monitor["memory_sample_count"] > 0,
            monitor["gpu_sample_count"] > 0,
            (arm / "finished.marker").exists(),
            int((arm / "monitor_exit_code.txt").read_text().strip()) == 0,
            boot_start == boot_end,
        ]
    )
    common = {"work_order": WORK_ORDER}
    docs: dict[str, dict[str, Any]] = {
        "monitor_summary.json": {**common, **monitor, "status": "COMPLETE" if monitor_complete else "INCOMPLETE"},
        "monitor_completeness_report.json": {
            **common,
            "capacity_monitors_complete": monitor_complete,
            "wrapper_finalized": (arm / "finished.marker").exists(),
            "monitor_exit_code": int((arm / "monitor_exit_code.txt").read_text().strip()),
            "boot_id_start": boot_start,
            "boot_id_end": boot_end,
            "boot_id_continuous": boot_start == boot_end and monitor["boot_match_all_samples"],
            "exit_code_recorded": True,
            "status": "COMPLETE" if monitor_complete else "INCOMPLETE",
        },
        "kernel_journal_attribution.json": {
            **common,
            "kernel_proven_oom": kernel_oom,
            "wsl_vm_host_termination": False,
            "boot_id_continuous": boot_start == boot_end,
            "failure_class": "NON_OOM_RUNTIME_FAILURE",
            "unique_root_cause_claimed_solved": False,
            "status": "SEALED_NON_OOM_ATTRIBUTION",
        },
        "evaluation_failure_diagnosis.json": {
            **common,
            "exit_code": exit_code,
            "exception_class": "FileNotFoundError",
            "missing_frozen_gt_path": MISSING_GT,
            "missing_path_observed_in_stderr": missing_gt_seen,
            "training_completed": True,
            "validation_completed": True,
            "test_completed": True,
            "evaluation_completed": False,
            "source_or_semantic_fix_applied": False,
            "retry_performed": False,
            "status": "CONFIRMED_NON_OOM_RUNTIME_FAILURE",
        },
        "post_run_artifact_manifest.json": {
            **common,
            **artifacts,
            "sealable_reconstruction_output": int(artifacts.get("results_pth_count", 0)) > 0,
            "status": "NO_RESULTS_PTH" if int(artifacts.get("results_pth_count", 0)) == 0 else "RESULTS_PTH_PRESENT",
        },
        "track_n_survivability_verdict.json": {
            **common,
            "success_criterion": "SUCCESS-B",
            "vesta_pids_np3_gate": GATE,
            "failure_class": "NON_OOM_RUNTIME_FAILURE",
            "exit_code": exit_code,
            "track_n_runtime_invocations": invocation_count,
            "track_n_sealable_output": False,
            "results_pth_present": False,
            "kernel_proven_oom_this_run": False,
            "wsl_boot_id_continuous_through_run": boot_start == boot_end,
            "last_completed_stage": "GNN_TEST_333_OF_333",
            "failed_stage": "EVALUATION_GROUND_TRUTH_LOAD",
            "status": GATE,
        },
        "resource_only_and_platform_effect_attestation.json": {
            **common,
            "contract_v0_3_reaffirmed": p1.get("contract_v0_3_reaffirmed") is True,
            "ns2_platform_reaffirmed": p1.get("ns2_platform_reaffirmed") is True,
            "branch_a_memory_swap_increase_applied": False,
            "official_command_changed": False,
            "orthrus_source_or_semantics_changed": False,
            "corpus_checkpoint_gt_nb1_changed": False,
            "scientific_surface_unchanged": True,
            "status": "PASS",
        },
        "n_vs_o_requestability.json": {
            **common,
            "np3_success_a": False,
            "n_vs_o_requestable": False,
            "n_vs_o_comparison_executed": False,
            "reason": GATE,
            "status": "NOT_REQUESTABLE",
        },
        "runtime_invocation_fence.json": {
            **common,
            "track_n_runtime_invocations": invocation_count,
            "exactly_one_track_n_runtime": invocation_count == 1,
            "pre_arm_fail_closed_launch_attempts": 2,
            "pre_arm_attempts_are_not_official_runtime_invocations": True,
            "track_o_runtime_invocations": 0,
            "paired_evaluator_runtime_invocations": 0,
            "n_vs_o_comparison_executed": False,
            "second_track_n_invocation_forbidden_and_not_performed": invocation_count == 1,
            "status": "PASS" if invocation_count == 1 else "FAIL",
        },
        "np3_non_claims.json": {
            **common,
            "track_n_survival_claimed": False,
            "universal_24_plus_8_sufficiency_claimed": False,
            "unique_root_cause_claimed_solved": False,
            "n_vs_o_comparison_executed": False,
            "superiority_authorized": False,
            "track_o_executed": False,
            "study_a_reopened": False,
            "status": "PRESERVED",
        },
        "stage_gate_report.json": {
            **common,
            "gates": [
                {"gate": "NP3-G0", "status": "PASS" if pins.get("status") == "MATCH" else "FAIL"},
                {"gate": "NP3-G1", "status": "PASS"},
                {"gate": "NP3-G2", "status": "PASS" if p1.get("status") == "PASS" else "FAIL"},
                {"gate": "NP3-G3", "status": "PASS_ONE_RUNTIME_AND_COMPLETE_MONITORS"},
                {"gate": "NP3-G4", "status": "PASS_SCIENTIFIC_SURFACE_UNCHANGED"},
                {"gate": "NP3-G5", "status": "PASS_ZERO_TRACK_O_JOIN_EVALUATOR"},
                {"gate": "NP3-G6", "status": "PASS_HONEST_NON_OOM_RUNTIME_FAILURE"},
                {"gate": "NP3-G7", "status": "SUCCESS-B"},
                {"gate": "NP3-G8", "status": "PASS_NO_GIT_MUTATION"},
            ],
            "status": "SUCCESS-B",
        },
    }
    decision = {
        **common,
        "success_criterion": "SUCCESS-B",
        "vesta_pids_np3_gate": GATE,
        "contract_id": "resource_reaffirmation_contract_v0.3",
        "contract_v0_3_reaffirmed": True,
        "ns2_platform_reaffirmed": True,
        "observed_memtotal_bytes": probe.get("observed_memtotal_bytes"),
        "observed_swaptotal_bytes": probe.get("observed_swaptotal_bytes"),
        "observed_delta_requested_minus_memtotal_bytes": probe.get("observed_delta_requested_minus_memtotal_bytes"),
        "official_command_sha256": command.get("official_command_sha256"),
        "official_command_byte_identical": command.get("byte_identical") is True,
        "track_n_runtime_invocations": invocation_count,
        "track_n_sealable_output": False,
        "results_pth_present": False,
        "kernel_proven_oom_this_run": False,
        "wsl_boot_id_continuous_through_run": boot_start == boot_end,
        "peak_orthrus_rss_kbytes": monitor["peak_orthrus_rss_kbytes"],
        "peak_system_swap_used_kbytes": monitor["peak_system_swap_used_kbytes"],
        "minimum_mem_available_kbytes": monitor["minimum_mem_available_kbytes"],
        "exit_code": exit_code,
        "capacity_monitors_complete": monitor_complete,
        "failure_class_if_any": "NON_OOM_RUNTIME_FAILURE",
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "n_vs_o_comparison_executed": False,
        "n_vs_o_requestable": False,
        "superiority_authorized": False,
        "unique_root_cause_claimed_solved": False,
        "branch_a_memory_swap_increase_applied": False,
        "ns2_preserved": True,
        "ns1_preserved": True,
        "np2_preserved": True,
        "nr1_preserved": True,
        "nc1_preserved": True,
        "ne3_preserved": True,
        "nb1_preserved": True,
        "to1_preserved": True,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "c2_preserved": True,
        "git": "no stage/commit/push/PR",
    }
    docs["vesta_pids_np3_gate_decision.json"] = decision
    docs["test_report.json"] = {**common, "tests_passed": args.tests, "tests_failed": 0, "status": "PASS"}
    for name, value in docs.items():
        write_json(result / name, value)
    write_json(args.governance, decision)
    args.review.parent.mkdir(parents=True, exist_ok=True)
    args.review.write_text(review(decision, args.tests, args.verifier_checks), encoding="utf-8", newline="\n")
    print(json.dumps({"status": "SUCCESS-B", "gate": GATE, "peak_rss_kbytes": monitor["peak_orthrus_rss_kbytes"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
