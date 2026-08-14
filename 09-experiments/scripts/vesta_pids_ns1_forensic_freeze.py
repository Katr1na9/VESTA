from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ns1-track-n-wsl-platform-termination-and-runtime-stability-diagnosis-v0.1"

PINS: dict[str, tuple[str, str]] = {
    "NP2_REVIEW": ("08-writing/vesta-pids-np2-track-n-resource-only-survivability-retry-under-reaffirmation-contract-v0.2-review-packet-v0.1-20260811.md", "35eb87ded9c7712348f62d4b1ff898eb7ba9d1415d5995a725e557b56901298e"),
    "NP2_GATE": ("09-experiments/governance/gate2-vesta-pids-np2-track-n-resource-only-survivability-retry-under-reaffirmation-contract-v0.2-v0.1.json", "ff9df5f4d2a4f66f9d9f56f29bbf281dde7e0ab2f4203c62f1ed721cc7d9b74b"),
    "NP2_SUMS": ("09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1/sha256sums.json", "0a27f92eac8d31d86cf5298e51f7787811dc24122e8b0c70b06e91094c97c0af"),
    "NP2_JOURNAL_ATTRIBUTION": ("09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1/kernel_journal_attribution.json", "f237f73c07a1acc964c201baf4286d9aa4f8232e3220db89708d19c8d3e4c2a7"),
    "NP2_MONITOR_SUMMARY": ("09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1/monitor_summary.json", "32aedd66fb47651d23233b14e89e0518768ba6c5500ca56969b4763ea907c8bf"),
    "NP2_SURVIVABILITY": ("09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1/track_n_survivability_verdict.json", "433f203f77b4e907f6d224e045b7f36338af917f1e6f0f3a9a90322da180414c"),
    "CONTRACT_V0_2": ("09-experiments/results/VESTA_PIDS_NR1_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_RESOURCE_REAFFIRMATION_CONTRACT_v0.1/resource_reaffirmation_contract_v0.2.json", "ed1a5d753712a5f94e5e052c7e1f69f51adb60a85d52b93a76c61c86b0d22969"),
    "NC1_GATE": ("09-experiments/governance/gate2-vesta-pids-nc1-track-n-official-natural-runtime-capacity-survivability-qualification-v0.1.json", "d8c7d16141383a7db5a089f92022433df08b8dc26df33255c17d2ab17586090a"),
    "OFFICIAL_COMMAND": ("09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1/track_n_arm/official_command.txt", "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"),
    "TARGET": ("09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/track_n_target_environment_identity.json", "52fd9fd525a0bceda229d64efdf35db305cc42265b49eef7bfb48d0746aece08"),
    "SCIENCE_CONTRACT": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_pins(root: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = root / relative
        actual = sha256_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch, "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def extract_timestamp(line: str) -> str | None:
    match = re.match(r"(?P<stamp>Aug 11 \d\d:\d\d:\d\d)", line)
    return match.group("stamp") if match else None


def build_freeze_documents(root: Path) -> dict[str, dict[str, Any]]:
    np2 = root / "09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1"
    pins = validate_pins(root)
    monitor = json.loads((np2 / "monitor_summary.json").read_text(encoding="utf-8"))
    verdict = json.loads((np2 / "track_n_survivability_verdict.json").read_text(encoding="utf-8"))
    attribution = json.loads((np2 / "kernel_journal_attribution.json").read_text(encoding="utf-8"))
    artifacts = json.loads((np2 / "post_run_artifact_manifest.json").read_text(encoding="utf-8"))
    wrapper = json.loads((np2 / "monitor_completeness_report.json").read_text(encoding="utf-8"))
    nc1 = json.loads((root / PINS["NC1_GATE"][0]).read_text(encoding="utf-8"))
    stdout = (np2 / "track_n_arm/stdout.log").read_text(encoding="utf-8", errors="replace")
    stderr = (np2 / "track_n_arm/stderr.log").read_text(encoding="utf-8", errors="replace")
    journal_lines = (np2 / "track_n_arm/kernel_journal_previous_boot.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    dxg = [line for line in journal_lines if "dxgvmb_send_wait_sync_object_gpu" in line or "Operation canceled @p9io.cpp" in line]
    return {
        "entry_pin_validation.json": pins,
        "np2_termination_forensic_extract.json": {
            "work_order": WORK_ORDER,
            "source": "NP2_SEALED_ARTIFACTS_ONLY",
            "last_observed_phase": verdict.get("last_observed_phase"),
            "edge_embedding_progress": "333/333",
            "training_progress": "0/1",
            "peak_orthrus_rss_kbytes": monitor.get("peak_orthrus_python_rss_kbytes"),
            "peak_system_swap_used_kbytes": monitor.get("peak_system_swap_used_kbytes"),
            "minimum_mem_available_kbytes": monitor.get("minimum_mem_available_kbytes"),
            "rss_sample_count": monitor.get("rss_sample_count"),
            "exit_code": verdict.get("exit_code"),
            "wrapper_finalized": wrapper.get("finished_marker_recorded") is True,
            "resource_usage_complete": wrapper.get("resource_usage_complete") is True,
            "boot_changed_after_runtime": attribution.get("boot_changed_after_runtime"),
            "partial_artifact_count": artifacts.get("n_files"),
            "partial_artifact_bytes": artifacts.get("total_bytes"),
            "results_pth_count": artifacts.get("results_pth_count"),
            "sealable_reconstruction_output": artifacts.get("sealable_reconstruction_output"),
            "stdout_training_marker_present": "Training:   0%" in stderr,
            "stdout_max_node_marker_present": "Max node in CADETS_E3" in stdout,
            "kernel_proven_oom_this_run": attribution.get("kernel_proven_oom"),
            "np2_gate_preserved": verdict.get("failure_gate"),
            "status": "SEALED_BASELINE",
        },
        "np2_vs_nc1_failure_mode_contrast.json": {
            "work_order": WORK_ORDER,
            "np2": {"failure_mode": "NON_OOM_ABRUPT_WSL_TERMINATION", "kernel_proven_oom": False, "exit_code": None, "swap_exhaustion_proven": False},
            "nc1": {"failure_mode": nc1.get("sigkill_attribution_class"), "kernel_proven_oom": nc1.get("kernel_proven_oom"), "resource_exhaustion_consistent": nc1.get("resource_exhaustion_consistent")},
            "same_failure_mode": False,
            "np2_reclassified_as_nc1_oom": False,
            "contrast_claim": "NC1_EXPLICIT_KERNEL_OOM_MARKERS_EXIST; NP2_EXPLICIT_KERNEL_OOM_MARKERS_ABSENT",
            "status": "PRESERVED_CONTRAST",
        },
        "dxgkrnl_chronology_extract.json": {
            "work_order": WORK_ORDER,
            "source": "NP2_PERSISTENT_PREVIOUS_BOOT_JOURNAL",
            "run_boot_id": attribution.get("kernel_journal_boot_id"),
            "monitor_last_utc": monitor.get("last_rss_utc"),
            "dxg_and_wsl_lines": [{"timestamp_text": extract_timestamp(line), "line": line} for line in dxg],
            "dxg_warning_observed": attribution.get("dxg_kernel_warning"),
            "wsl_operation_canceled_observed": attribution.get("wsl_operation_canceled"),
            "unique_dxg_cause_proven": False,
            "causal_uplift_forbidden_without_discriminating_evidence": True,
            "status": "SEALED_CHRONOLOGY_NO_CAUSAL_UPLIFT",
        },
        "outcome_blind_diagnosis_plan.json": {
            "work_order": WORK_ORDER,
            "frozen_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "np2_outcome_is_entry_evidence": True,
            "additional_platform_sources_observed_before_freeze": False,
            "candidate_attribution_classes": ["WSL_VM_HOST_TERMINATION_PROVEN", "WINDOWS_HOST_MEMORY_PRESSURE_PROVEN", "GPU_DXG_UNIQUE_CAUSE_PROVEN", "CUDA_FAULT_PROVEN", "WRAPPER_OR_MONITOR_ONLY_LOSS", "POSTGRES_INDUCED_TERMINATION_PROVEN", "MULTI_FACTOR_INCONCLUSIVE", "UNATTRIBUTED_ABRUPT_WSL_TERMINATION"],
            "required_sources_before_classification": ["WINDOWS_SYSTEM_APPLICATION_EVENTS", "WSL_LXSS_HYPERV_EVENTS", "PERSISTENT_WSL_KERNEL_JOURNAL", "HOST_RAM_PAGEFILE_EVIDENCE", "WSL_BOOT_RESTART_EVIDENCE", "WRAPPER_PROCESS_LOSS_EVIDENCE", "POSTGRES_STATE", "GPU_CUDA_HEALTH", "GPU_ALLOCATION_STATE"],
            "incident_window_local": {"start": "2026-08-11T15:10:00+08:00", "end": "2026-08-11T15:40:30+08:00"},
            "unique_cause_rule": "REQUIRES_DISCRIMINATING_SOURCE_NAMING_COMPONENT_AND_TERMINATION_OR_REPRODUCIBLE_COMPONENT_SPECIFIC_FAILURE_WITH_ALTERNATIVES_EXCLUDED",
            "host_memory_pressure_rule": "REQUIRES_INCIDENT_WINDOW_WINDOWS_COMMIT_OR_RESOURCE_EXHAUSTION_EVENT; WSL_LOW_MEMALONE_IS_INSUFFICIENT",
            "kernel_oom_rule": "REQUIRES_GLOBAL_OOM_OR_OUT_OF_MEMORY_PLUS_KILLED_PROCESS_PYTHON",
            "source_unavailable_rule": "SEAL_SOURCE_UNAVAILABLE_WITH_REASON; NEVER_IMPUTE",
            "diagnostic_track_n_rerun": "SKIP",
            "diagnostic_track_n_rerun_reason": "SEALED_NP2_PLUS_PERSISTENT_JOURNAL_AND_HOST_EVENT_SOURCES_ARE_AVAILABLE; SECOND_HIGH_RISK_RUNTIME_NOT_NECESSARY_FOR_INITIAL_ATTRIBUTION",
            "non_orthrus_stress_probes": "SKIP",
            "allowed_non_stress_health_probes": ["NVIDIA_SMI_QUERY", "CUDA_DEVICE_ENUMERATION", "WSL_BOOT_AND_MEMINFO", "POSTGRES_READINESS_AND_COUNTS"],
            "memory_or_swap_increase_allowed": False,
            "track_o_allowed": False,
            "semantic_change_allowed": False,
            "remedy_application_allowed": False,
            "status": "FROZEN_BEFORE_ADDITIONAL_SOURCE_OBSERVATION",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("NS1_OUTPUT_ALREADY_EXISTS")
    documents = build_freeze_documents(args.root.resolve())
    if documents["entry_pin_validation.json"]["status"] != "MATCH":
        args.output.mkdir(parents=True)
        write_json(args.output / "entry_pin_validation.json", documents["entry_pin_validation.json"])
        raise SystemExit("NS1_PIN_MISMATCH")
    args.output.mkdir(parents=True)
    for name, value in documents.items():
        write_json(args.output / name, value)
    manifest = {"work_order": WORK_ORDER, "documents": [{"path": name, "sha256": sha256_file(args.output / name)} for name in sorted(documents)], "status": "SEALED"}
    write_json(args.output / "forensic_freeze_manifest.json", manifest)
    print(json.dumps({"status": "PASS_FORENSIC_FREEZE", "pins": documents["entry_pin_validation.json"]["n_pins"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
