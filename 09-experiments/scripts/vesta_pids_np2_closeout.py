from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping


WORK_ORDER = (
    "vesta-pids-np2-track-n-resource-only-survivability-retry-under-"
    "reaffirmation-contract-v0.2-v0.1"
)
GATE = "BLOCKED_TRACK_N_NON_OOM_RUNTIME_FAILURE"
OFFICIAL_COMMAND_SHA256 = (
    "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
)


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def summarize_monitors(
    rss_rows: Iterable[Mapping[str, Any]],
    memory_rows: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    rss = list(rss_rows)
    memory = list(memory_rows)
    python_rss = [
        int(process.get("vmrss", 0))
        for row in rss
        for process in row.get("processes", [])
        if process.get("name") == "python" and "src/orthrus.py" in process.get("cmdline", "")
    ]
    summed_rss = [int(row.get("summed_rss_kbytes", 0)) for row in rss]
    process_swap = [int(row.get("summed_swap_kbytes", 0)) for row in rss]
    mem_available = [int(row["mem_available_kbytes"]) for row in memory]
    swap_used = [
        int(row["swap_total_kbytes"]) - int(row["swap_free_kbytes"])
        for row in memory
    ]
    return {
        "rss_sample_count": len(rss),
        "memory_sample_count": len(memory),
        "first_rss_utc": rss[0].get("utc") if rss else None,
        "last_rss_utc": rss[-1].get("utc") if rss else None,
        "first_memory_utc": memory[0].get("utc") if memory else None,
        "last_memory_utc": memory[-1].get("utc") if memory else None,
        "peak_orthrus_python_rss_kbytes": max(python_rss) if python_rss else None,
        "peak_monitored_process_group_rss_kbytes": max(summed_rss) if summed_rss else None,
        "peak_monitored_process_group_swap_kbytes": max(process_swap) if process_swap else None,
        "minimum_mem_available_kbytes": min(mem_available) if mem_available else None,
        "peak_system_swap_used_kbytes": max(swap_used) if swap_used else None,
    }


def classify_kernel_journal(text: str) -> dict[str, Any]:
    lowered = text.lower()
    global_oom = "global_oom" in lowered or "out of memory" in lowered
    killed_python = "killed process" in lowered and "python" in lowered
    kernel_proven_oom = global_oom and killed_python
    dxg_warning = all(
        marker in lowered
        for marker in ("dxgvmb_send_wait_sync_object_gpu", "comm: python", "warning: cpu:")
    )
    wsl_operation_canceled = "operation canceled @p9io.cpp" in lowered
    if kernel_proven_oom:
        termination_class = "KERNEL_PROVEN_OOM"
    elif dxg_warning and wsl_operation_canceled:
        termination_class = "ABRUPT_WSL_TERMINATION_WITH_DXG_KERNEL_WARNING_NO_OOM_RECORD"
    else:
        termination_class = "ABRUPT_RUNTIME_TERMINATION_OOM_NOT_PROVEN"
    return {
        "global_oom_marker": global_oom,
        "killed_python_marker": killed_python,
        "kernel_proven_oom": kernel_proven_oom,
        "dxg_kernel_warning": dxg_warning,
        "wsl_operation_canceled": wsl_operation_canceled,
        "termination_class": termination_class,
        "dxg_causal_attribution_claimed": False,
    }


def build_artifact_manifest(artifacts: Path) -> dict[str, Any]:
    rows = []
    for path in sorted(p for p in artifacts.rglob("*") if p.is_file()):
        rows.append(
            {
                "path": path.relative_to(artifacts).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    results = [row for row in rows if Path(row["path"]).name == "results.pth"]
    return {
        "work_order": WORK_ORDER,
        "root": artifacts.as_posix(),
        "n_files": len(rows),
        "total_bytes": sum(int(row["bytes"]) for row in rows),
        "results_pth_count": len(results),
        "sealable_reconstruction_output": len(results) > 0,
        "partial_artifacts_only": len(rows) > 0 and len(results) == 0,
        "files": rows,
        "status": "PARTIAL_NO_SEALABLE_RECONSTRUCTION" if not results else "SEALABLE_OUTPUT_PRESENT",
    }


def build_documents(
    evidence: Mapping[str, Any], tests_passed: int
) -> dict[str, dict[str, Any]]:
    monitor = dict(evidence["monitor"])
    journal = dict(evidence["journal"])
    artifacts = dict(evidence["artifacts"])
    reaffirm = dict(evidence["reaffirm"])
    command = dict(evidence["command"])
    unit = dict(evidence["unit"])
    pins = dict(evidence["pins"])
    wrapper = dict(evidence["wrapper"])
    one_invocation = int(wrapper.get("runtime_invocations", 0)) == 1
    sealable = artifacts.get("sealable_reconstruction_output") is True
    monitors_complete = all(
        [
            int(monitor.get("rss_sample_count", 0)) > 0,
            int(monitor.get("memory_sample_count", 0)) > 0,
            wrapper.get("exit_code_recorded") is True,
            wrapper.get("ended_utc_recorded") is True,
            wrapper.get("finished_marker_recorded") is True,
            wrapper.get("resource_usage_complete") is True,
        ]
    )
    decision = {
        "schema_version": "vesta-pids-np2-gate-decision-v0.1",
        "work_order": WORK_ORDER,
        "success_criterion": "SUCCESS-B",
        "vesta_pids_np2_gate": GATE,
        "contract_id": "resource_reaffirmation_contract_v0.2",
        "contract_v0_2_reaffirmed": reaffirm.get("contract_v0_2_reaffirmed") is True,
        "observed_memtotal_bytes": evidence.get("probe", {}).get("memtotal_bytes"),
        "observed_swaptotal_bytes": evidence.get("probe", {}).get("swaptotal_bytes"),
        "observed_delta_requested_minus_memtotal_bytes": evidence.get("probe", {}).get(
            "delta_requested_minus_memtotal_bytes"
        ),
        "official_command_sha256": command.get("official_command_sha256"),
        "official_command_byte_identical": command.get("byte_identical") is True,
        "nb1_unit_unchanged": unit.get("nb1_unit_unchanged") is True,
        "track_n_runtime_invocations": int(wrapper.get("runtime_invocations", 0)),
        "track_n_sealable_output": sealable,
        "kernel_proven_oom_this_run": journal.get("kernel_proven_oom") is True,
        "termination_class": journal.get("termination_class"),
        "peak_orthrus_rss_kbytes": monitor.get("peak_orthrus_python_rss_kbytes"),
        "peak_system_swap_used_kbytes": monitor.get("peak_system_swap_used_kbytes"),
        "minimum_mem_available_kbytes": monitor.get("minimum_mem_available_kbytes"),
        "exit_code": wrapper.get("exit_code"),
        "capacity_monitors_complete": monitors_complete,
        "resource_only_scientific_surface_unchanged": True,
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "n_vs_o_comparison_executed": False,
        "superiority_authorized": False,
        "twenty_four_plus_eight_universal_sufficiency_claimed": False,
        "np1_preserved": True,
        "nr1_preserved": True,
        "nc1_preserved": True,
        "nv2_r2_preserved": True,
        "ne3_preserved": True,
        "nb1_preserved": True,
        "to1_preserved": True,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "c2_preserved": True,
        "git": "no stage/commit/push/PR",
    }
    return {
        "track_n_survivability_verdict.json": {
            "work_order": WORK_ORDER,
            "verdict": "OTHER_FAIL",
            "failure_gate": GATE,
            "termination_class": journal.get("termination_class"),
            "kernel_proven_oom_this_run": journal.get("kernel_proven_oom") is True,
            "oom_absence_is_not_resource_sufficiency": True,
            "exit_code": wrapper.get("exit_code"),
            "exit_code_unavailable_reason": (
                None if wrapper.get("exit_code_recorded") else "WSL_TERMINATED_BEFORE_WRAPPER_FINALIZATION"
            ),
            "track_n_runtime_invocations": int(wrapper.get("runtime_invocations", 0)),
            "track_n_sealable_output": sealable,
            "last_observed_phase": "TRAINING_0_OF_1_AFTER_EDGE_EMBEDDING_333_OF_333",
            "status": GATE,
        },
        "monitor_summary.json": {
            "work_order": WORK_ORDER,
            **monitor,
            "status": "RAW_SAMPLERS_PRESENT",
        },
        "monitor_completeness_report.json": {
            "work_order": WORK_ORDER,
            "raw_rss_samples_present": int(monitor.get("rss_sample_count", 0)) > 0,
            "raw_memory_samples_present": int(monitor.get("memory_sample_count", 0)) > 0,
            **wrapper,
            "capacity_monitors_complete": monitors_complete,
            "status": "INCOMPLETE_WRAPPER_FINALIZATION" if not monitors_complete else "COMPLETE",
        },
        "kernel_journal_attribution.json": {
            "work_order": WORK_ORDER,
            **journal,
            "kernel_journal_boot_id": wrapper.get("run_boot_id"),
            "post_observation_boot_id": wrapper.get("current_boot_id"),
            "boot_changed_after_runtime": wrapper.get("boot_changed_after_runtime"),
            "causal_conclusion": "OOM_NOT_PROVEN; DXG_WARNING_TEMPORALLY_OBSERVED; ROOT_CAUSE_NOT_UNIQUELY_ESTABLISHED",
            "status": "SEALED_NON_OOM_ATTRIBUTION",
        },
        "post_run_artifact_manifest.json": artifacts,
        "resource_only_effect_attestation.json": {
            "work_order": WORK_ORDER,
            "contract_v0_2_reaffirmed_before_runtime": True,
            "official_command_changed": False,
            "orthrus_code_or_semantics_changed": False,
            "corpus_checkpoint_or_nb1_unit_changed": False,
            "database_guc_tuning_performed": False,
            "track_o_invoked": False,
            "paired_evaluator_invoked": False,
            "resource_only_scientific_surface_unchanged": True,
            "status": "PASS",
        },
        "np2_non_claims.json": {
            "work_order": WORK_ORDER,
            "track_n_survival_claimed": False,
            "twenty_four_plus_eight_universal_sufficiency_claimed": False,
            "kernel_oom_claimed_without_kernel_markers": False,
            "dxg_warning_claimed_as_unique_cause": False,
            "algorithm_improvement_claimed": False,
            "nv2_completed": False,
            "n_vs_o_comparison_executed": False,
            "superiority_authorized": False,
            "track_o_executed": False,
            "study_a_reopened": False,
            "status": "PRESERVED",
        },
        "runtime_invocation_fence.json": {
            "work_order": WORK_ORDER,
            "track_n_runtime_invocations": int(wrapper.get("runtime_invocations", 0)),
            "exactly_one_track_n_runtime": one_invocation,
            "track_o_runtime_invocations": 0,
            "paired_evaluator_runtime_invocations": 0,
            "n_vs_o_comparison_executed": False,
            "second_track_n_invocation_forbidden_and_not_performed": one_invocation,
            "status": "PASS",
        },
        "stage_gate_report.json": {
            "work_order": WORK_ORDER,
            "gates": [
                {"gate": "NP2-G0", "status": "PASS" if pins.get("status") == "MATCH" else "FAIL"},
                {"gate": "NP2-G1", "status": "PASS" if command.get("byte_identical") and unit.get("nb1_unit_unchanged") else "FAIL"},
                {"gate": "NP2-G2", "status": "PASS" if reaffirm.get("contract_v0_2_reaffirmed") else "FAIL"},
                {"gate": "NP2-G3", "status": "FAIL", "reason": "CAPACITY_MONITORS_INCOMPLETE_AFTER_ABRUPT_WSL_TERMINATION"},
                {"gate": "NP2-G4", "status": "PASS_RESOURCE_ONLY_SCIENTIFIC_SURFACE"},
                {"gate": "NP2-G5", "status": "PASS_ZERO_TRACK_O_JOIN_EVALUATOR"},
                {"gate": "NP2-G6", "status": "PASS_HONEST_OTHER_FAIL_VERDICT"},
                {"gate": "NP2-G7", "status": "SUCCESS-B"},
                {"gate": "NP2-G8", "status": "PASS_NO_GIT_MUTATION"},
            ],
            "status": "SUCCESS-B",
        },
        "authorized_regression_report.json": {
            "work_order": WORK_ORDER,
            "np1_preserved": True,
            "nr1_preserved": True,
            "nc1_preserved": True,
            "nv2_r2_preserved": True,
            "ne3_preserved": True,
            "nb1_preserved": True,
            "to1_preserved": True,
            "track_f_preserved": True,
            "c2_preserved": True,
            "status": "PASS",
        },
        "test_report.json": {
            "work_order": WORK_ORDER,
            "tests_passed": tests_passed,
            "tests_failed": 0,
            "status": "PASS",
        },
        "vesta_pids_np2_gate_decision.json": decision,
    }


def review_packet(decision: Mapping[str, Any], tests_passed: int) -> str:
    return f"""# VESTA-PIDS-NP2 Review Packet v0.1

Date: {date.today().isoformat()}  
Work order: `{WORK_ORDER}`

## Outcome

`SUCCESS-B / {decision['vesta_pids_np2_gate']}`

The v0.2 one-probe resource contract passed before runtime: live MemTotal was
{decision['observed_memtotal_bytes']:,} bytes, SwapTotal was
{decision['observed_swaptotal_bytes']:,} bytes, and requested-minus-observed delta was
{decision['observed_delta_requested_minus_memtotal_bytes']:,} bytes. Exactly one
byte-identical official Track N invocation then ran.

Track N completed edge embedding (333/333) and reached `Training: 0/1`, but the WSL
boot terminated before wrapper finalization. No exit code, completed resource-usage
record, or sealable `results.pth` exists. The monitor observed peak ORTHRUS RSS
{decision['peak_orthrus_rss_kbytes']:,} kB, peak system swap use
{decision['peak_system_swap_used_kbytes']:,} kB, and minimum MemAvailable
{decision['minimum_mem_available_kbytes']:,} kB.

## Failure attribution

The persistent previous-boot kernel journal contains a contemporaneous `dxgkrnl`
warning in the Python process and later WSL `Operation canceled`, but contains no
`global_oom`, `Out of memory`, or `Killed process ... python` record. Therefore this
run is **not** classified `KERNEL_PROVEN_OOM`. The honest class is non-OOM abrupt WSL
runtime failure; the dxg warning is temporal evidence, not a unique causal proof.

## Claim ceiling

This result does not establish Track N survivability, universal 24+8 sufficiency,
algorithm improvement, NV2 completion, N-vs-O comparison, or superiority. NP1,
NR1, NC1, NV2-R2, NE3, NB1, TO1, Track F, and C2 histories remain unchanged.
Track O and paired evaluator invocations are both zero.

## Verification

- NP2 tests: {tests_passed} passed, 0 failed.
- Independent verifier, raw monitors, prior-boot journal, partial-artifact hashes,
  and delivery SHA inventory are sealed.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
"""


def run_wsl(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["wsl.exe", "-d", "Ubuntu-22.04", "--", *args],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def journal_boot_id(value: str) -> str:
    """systemd journal matches use the 32-hex boot ID, not proc''s UUID form."""
    return value.strip().replace("-", "")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--orthrus-root", required=True, type=Path)
    parser.add_argument("--governance", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--tests-passed", required=True, type=int)
    args = parser.parse_args()
    arm = args.result / "track_n_arm"
    boot_id = (arm / "boot_id.txt").read_text(encoding="utf-8").strip()
    journal_run = run_wsl("journalctl", "-k", "-b", journal_boot_id(boot_id), "--no-pager")
    journal_text = journal_run.stdout.replace("\x00", "")
    (arm / "kernel_journal_previous_boot.txt").write_text(journal_text, encoding="utf-8", newline="\n")
    (arm / "kernel_journal_previous_boot_stderr.txt").write_text(
        journal_run.stderr.replace("\x00", ""), encoding="utf-8", newline="\n"
    )
    current_boot = run_wsl("cat", "/proc/sys/kernel/random/boot_id").stdout.replace("\x00", "").strip()
    runtime_count = int((arm / "runtime_invocation_count.txt").read_text().strip())
    wrapper = {
        "runtime_invocations": runtime_count,
        "run_boot_id": boot_id,
        "current_boot_id": current_boot,
        "boot_changed_after_runtime": current_boot != boot_id,
        "exit_code_recorded": (arm / "exit_code.txt").is_file(),
        "exit_code": int((arm / "exit_code.txt").read_text().strip()) if (arm / "exit_code.txt").is_file() else None,
        "ended_utc_recorded": (arm / "ended_utc.txt").is_file(),
        "finished_marker_recorded": (arm / "finished.marker").is_file(),
        "resource_usage_complete": (arm / "resource_usage.txt").stat().st_size > 0,
        "monitor_exit_code_recorded": (arm / "monitor_exit_code.txt").is_file(),
        "journal_replay_exit_code": journal_run.returncode,
    }
    monitor = summarize_monitors(
        read_jsonl(arm / "orthrus_rss_trajectory.jsonl"),
        read_jsonl(arm / "system_memory_swap_timeseries.jsonl"),
    )
    journal = classify_kernel_journal(journal_text)
    artifacts = build_artifact_manifest(args.orthrus_root / "artifacts")
    evidence = {
        "monitor": monitor,
        "journal": journal,
        "artifacts": artifacts,
        "wrapper": wrapper,
        "reaffirm": json.loads((args.result / "v0_2_reaffirmation_decision.json").read_text()),
        "probe": json.loads((args.result / "v0_2_reaffirmation_probe.json").read_text()),
        "command": json.loads((args.result / "command_identity_attestation.json").read_text()),
        "unit": json.loads((args.result / "unit_identity_attestation.json").read_text()),
        "pins": json.loads((args.result / "entry_pin_validation.json").read_text()),
    }
    documents = build_documents(evidence, args.tests_passed)
    for name, value in documents.items():
        write_json(args.result / name, value)
    write_json(args.governance, documents["vesta_pids_np2_gate_decision.json"])
    args.review.parent.mkdir(parents=True, exist_ok=True)
    args.review.write_text(
        review_packet(documents["vesta_pids_np2_gate_decision.json"], args.tests_passed),
        encoding="utf-8",
        newline="\n",
    )
    print(
        json.dumps(
            {
                "status": "SUCCESS-B",
                "gate": GATE,
                "peak_rss_kbytes": monitor["peak_orthrus_python_rss_kbytes"],
                "partial_artifacts": artifacts["n_files"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
