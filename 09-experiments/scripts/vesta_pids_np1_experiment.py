from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = (
    "vesta-pids-np1-track-n-official-natural-runtime-resource-only-"
    "provisioning-experiment-v0.1"
)
OFFICIAL_COMMAND_SHA256 = (
    "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
)
OFFICIAL_COMMAND = (
    "PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights "
    "--detection.gnn_training.encoder.graph_attention.dropout=0.25 "
    "--detection.gnn_training.node_hid_dim=256 "
    "--detection.gnn_training.node_out_dim=256 "
    "--detection.gnn_training.lr=0.001 "
    "--detection.gnn_training.num_epochs=20 --seed=4"
)
TARGET_MEMORY_BYTES = 24 * 1024**3
TARGET_SWAP_BYTES = 8 * 1024**3
EXPECTED_ORTHRUS_COMMIT = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"

PINS: dict[str, tuple[str, str]] = {
    "NC1_REVIEW": (
        "08-writing/vesta-pids-nc1-track-n-official-natural-runtime-capacity-survivability-qualification-review-packet-v0.1-20260811.md",
        "84da2df999891a11f110014ccc4c94ae35b3f1b6641255ef4fb642d26d94fdab",
    ),
    "NC1_GATE": (
        "09-experiments/governance/gate2-vesta-pids-nc1-track-n-official-natural-runtime-capacity-survivability-qualification-v0.1.json",
        "d8c7d16141383a7db5a089f92022433df08b8dc26df33255c17d2ab17586090a",
    ),
    "NC1_SUMS": (
        "09-experiments/results/VESTA_PIDS_NC1_TRACK_N_OFFICIAL_NATURAL_RUNTIME_CAPACITY_SURVIVABILITY_QUALIFICATION_v0.1/sha256sums.json",
        "abe52a2bab7659c1e6d937c152584edf5f9d362f75635ac3f0947201e70cecbf",
    ),
    "NC1_RECOMMENDATION": (
        "09-experiments/results/VESTA_PIDS_NC1_TRACK_N_OFFICIAL_NATURAL_RUNTIME_CAPACITY_SURVIVABILITY_QUALIFICATION_v0.1/provisioning_delta_recommendation.json",
        "d3dae210412cef8d7bc5b178d82125b74fac1110722edf2b73f7a9b08a1084d5",
    ),
    "NC1_ATTRIBUTION": (
        "09-experiments/results/VESTA_PIDS_NC1_TRACK_N_OFFICIAL_NATURAL_RUNTIME_CAPACITY_SURVIVABILITY_QUALIFICATION_v0.1/sigkill_attribution_report.json",
        "2ee424e472f4a4a5a0083f37e84765f202a2d563686e0a31cd50074796830c13",
    ),
    "NV2_R2_GATE": (
        "09-experiments/results/VESTA_PIDS_NV2_R2_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_RUNTIME_COMPARISON_AFTER_NE3_v0.1/vesta_pids_nv2_r2_gate_decision.json",
        "65c34ecbdbc91ed414678892af8d31dc12f3ccda033b9c4a09722567e2bde1f8",
    ),
    "NE3_GATE": (
        "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/vesta_pids_ne3_gate_decision.json",
        "0f7d2cac6eebae08be1275ba16726b0a0d4b0d26020542c131720ebcbb5996f3",
    ),
    "NB1_GATE": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json",
        "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e",
    ),
    "NB1_UNIT": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/comparison_unit_registry.json",
        "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd",
    ),
    "NE2_R2_TARGET": (
        "09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/track_n_target_environment_identity.json",
        "52fd9fd525a0bceda229d64efdf35db305cc42265b49eef7bfb48d0746aece08",
    ),
    "SCIENCE_CONTRACT": (
        "08-writing/\u7814\u7a76\u8003\u5bdf\u62a5\u544av0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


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


def run(argv: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv,
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def wsl(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return run(["wsl.exe", "-d", "Ubuntu-22.04", "--", *argv])


def parse_meminfo(text: str) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        parts = rest.strip().split()
        if parts and parts[0].isdigit():
            multiplier = 1024 if len(parts) > 1 and parts[1].lower() == "kb" else 1
            values[key] = int(parts[0]) * multiplier
    return values


def validate_pins(root: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = root / relative
        actual = sha256_file(path) if path.is_file() else None
        rows.append(
            {
                "pin_id": pin_id,
                "path": relative,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "status": "MATCH" if actual == expected else "MISMATCH",
            }
        )
    mismatches = sum(row["status"] != "MATCH" for row in rows)
    return {
        "work_order": WORK_ORDER,
        "n_pins": len(rows),
        "n_mismatch": mismatches,
        "rows": rows,
        "status": "MATCH" if mismatches == 0 else "MISMATCH",
    }


def inventory_tree(root: Path, jsonl_path: Path) -> dict[str, Any]:
    digest = hashlib.sha256()
    n_files = 0
    total_bytes = 0
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as out:
        if root.is_dir():
            for path in sorted(p for p in root.rglob("*") if p.is_file()):
                relative = path.relative_to(root).as_posix()
                size = path.stat().st_size
                file_sha = sha256_file(path)
                row = {"path": relative, "bytes": size, "sha256": file_sha}
                encoded = canonical_bytes(row)
                out.write(encoded.decode("utf-8"))
                digest.update(encoded)
                n_files += 1
                total_bytes += size
    return {
        "root": str(root),
        "n_files": n_files,
        "total_bytes": total_bytes,
        "inventory_sha256": digest.hexdigest(),
    }


def host_census() -> dict[str, Any]:
    ps = run(
        [
            "powershell.exe",
            "-NoProfile",
            "-Command",
            "$c=Get-CimInstance Win32_ComputerSystem;"
            "$o=Get-CimInstance Win32_OperatingSystem;"
            "$p=@(Get-CimInstance Win32_PageFileUsage | Select-Object Name,AllocatedBaseSize,CurrentUsage,PeakUsage);"
            "[ordered]@{total_physical_bytes=[int64]$c.TotalPhysicalMemory;"
            "free_physical_kbytes=[int64]$o.FreePhysicalMemory;pagefiles=$p}|ConvertTo-Json -Compress -Depth 5",
        ]
    )
    if ps.returncode != 0:
        raise RuntimeError(f"HOST_CENSUS_FAILED:{ps.stderr}")
    return json.loads(ps.stdout)


def phase_p0(root: Path, output: Path, orthrus_root: Path) -> int:
    if output.exists():
        raise SystemExit("NP1_OUTPUT_ALREADY_EXISTS")
    output.mkdir(parents=True)
    pin_report = validate_pins(root)
    write_json(output / "entry_pin_validation.json", pin_report)
    if pin_report["status"] != "MATCH":
        raise SystemExit("NP1_ENTRY_PIN_MISMATCH")

    official_file = (
        root
        / "09-experiments/results/VESTA_PIDS_NV2_R2_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_RUNTIME_COMPARISON_AFTER_NE3_v0.1/track_n_arm/official_command.txt"
    )
    command_text = official_file.read_text(encoding="utf-8").rstrip("\r\n")
    command_sha = sha256_file(official_file)
    commit_probe = run(["git", "-C", str(orthrus_root), "rev-parse", "HEAD"])
    tracked_probe = run(["git", "-C", str(orthrus_root), "status", "--short", "--untracked-files=no"])
    command_match = command_sha == OFFICIAL_COMMAND_SHA256 and command_text == OFFICIAL_COMMAND
    source_commit = commit_probe.stdout.strip().replace("\x00", "")
    write_json(
        output / "command_identity_attestation.json",
        {
            "work_order": WORK_ORDER,
            "official_command": command_text,
            "official_command_file": official_file.relative_to(root).as_posix(),
            "official_command_sha256": command_sha,
            "expected_sha256": OFFICIAL_COMMAND_SHA256,
            "byte_identical": command_match,
            "orthrus_commit": source_commit,
            "expected_orthrus_commit": EXPECTED_ORTHRUS_COMMIT,
            "tracked_source_status_short": tracked_probe.stdout,
            "semantic_patch_applied": False,
            "status": "MATCH" if command_match and source_commit == EXPECTED_ORTHRUS_COMMIT and not tracked_probe.stdout.strip() else "MISMATCH",
        },
    )

    unit_path = root / PINS["NB1_UNIT"][0]
    unit = json.loads(unit_path.read_text(encoding="utf-8"))
    selected = [u for u in unit.get("registered_units", []) if u.get("unit_id") == UNIT_ID]
    write_json(
        output / "unit_identity_attestation.json",
        {
            "work_order": WORK_ORDER,
            "unit_id": UNIT_ID,
            "nb1_unit_sha256": sha256_file(unit_path),
            "expected_sha256": PINS["NB1_UNIT"][1],
            "whole_official_test_split": unit.get("selection_rule") == "WHOLE_PINNED_ORTHRUS_OFFICIAL_TEST_SPLIT_NO_FAVORABLE_SUBSET",
            "registered_unit": selected[0] if len(selected) == 1 else None,
            "nb1_unit_unchanged": len(selected) == 1 and sha256_file(unit_path) == PINS["NB1_UNIT"][1],
            "status": "MATCH" if len(selected) == 1 and sha256_file(unit_path) == PINS["NB1_UNIT"][1] else "MISMATCH",
        },
    )

    mem = wsl(["cat", "/proc/meminfo"])
    boot = wsl(["cat", "/proc/sys/kernel/random/boot_id"])
    meminfo = parse_meminfo(mem.stdout.replace("\x00", ""))
    wslconfig = Path.home() / ".wslconfig"
    baseline = {
        "work_order": WORK_ORDER,
        "observed_utc": utc_now(),
        "host": host_census(),
        "wsl": {
            "distribution": "Ubuntu-22.04",
            "boot_id": boot.stdout.strip().replace("\x00", ""),
            "memory_total_bytes": meminfo.get("MemTotal"),
            "memory_available_bytes": meminfo.get("MemAvailable"),
            "swap_total_bytes": meminfo.get("SwapTotal"),
            "swap_free_bytes": meminfo.get("SwapFree"),
        },
        "wslconfig": {
            "path": str(wslconfig),
            "exists": wslconfig.is_file(),
            "sha256": sha256_file(wslconfig) if wslconfig.is_file() else None,
            "content": wslconfig.read_text(encoding="utf-8") if wslconfig.is_file() else None,
        },
        "status": "SEALED_PRE_APPLY",
    }
    write_json(output / "baseline_capacity_census.json", baseline)

    inventory = inventory_tree(orthrus_root / "artifacts", output / "pre_run_artifact_inventory.jsonl")
    write_json(
        output / "pre_run_artifact_cache_census.json",
        {
            "work_order": WORK_ORDER,
            **inventory,
            "origin": "NV2_R2_FAILED_OFFICIAL_TRACK_N_RUNTIME",
            "reuse_for_np1": False,
            "reason": "REUSE_WOULD_CHANGE_THE_FULL_OFFICIAL_WORKLOAD",
            "deletion_authorized": False,
            "preservation_required": True,
            "status": "SEALED_BEFORE_RUNTIME_STATE_RESET",
        },
    )
    write_json(
        output / "provisioning_plan.json",
        {
            "work_order": WORK_ORDER,
            "target_wsl_memory_bytes": TARGET_MEMORY_BYTES,
            "target_wsl_swap_bytes": TARGET_SWAP_BYTES,
            "target_wsl_memory_gib": 24,
            "target_wsl_swap_gib": 8,
            "allowed_mutation_surface": ["WINDOWS_USER_WSLCONFIG_MEMORY", "WINDOWS_USER_WSLCONFIG_SWAP", "WSL_SHUTDOWN_RESTART"],
            "candidate_source": PINS["NC1_RECOMMENDATION"][0],
            "candidate_is_deterministic_requirement": False,
            "deterministic_sufficiency_claimed_before_run": False,
            "memory_tolerance_bytes": 256 * 1024**2,
            "swap_tolerance_bytes": 16 * 1024**2,
            "track_n_invocations_planned": 1,
            "track_o_invocations_planned": 0,
            "paired_evaluator_invocations_planned": 0,
            "status": "FROZEN_OUTCOME_BLIND",
        },
    )
    write_json(
        output / "outcome_blind_attestation.json",
        {
            "work_order": WORK_ORDER,
            "frozen_utc": utc_now(),
            "np1_track_n_outcome_observed_before_freeze": False,
            "track_n_runtime_invocations_before_freeze": 0,
            "track_o_runtime_invocations_before_freeze": 0,
            "paired_evaluator_invocations_before_freeze": 0,
            "n_vs_o_comparison_executed": False,
            "deterministic_sufficiency_claimed_before_run": False,
            "cache_reset_rule_frozen": "PRESERVE_AND_RELOCATE_NV2_R2_PARTIAL_CACHE_THEN_REQUIRE_EMPTY_ARTIFACT_ROOT",
            "status": "PASS",
        },
    )
    required = [
        "entry_pin_validation.json",
        "command_identity_attestation.json",
        "unit_identity_attestation.json",
        "baseline_capacity_census.json",
        "provisioning_plan.json",
        "outcome_blind_attestation.json",
        "pre_run_artifact_cache_census.json",
        "pre_run_artifact_inventory.jsonl",
    ]
    rows = [{"path": name, "sha256": sha256_file(output / name)} for name in required]
    status = all(
        json.loads((output / name).read_text(encoding="utf-8")).get("status") in {"MATCH", "PASS", "SEALED_PRE_APPLY", "FROZEN_OUTCOME_BLIND", "SEALED_BEFORE_RUNTIME_STATE_RESET"}
        for name in required
        if name.endswith(".json")
    )
    write_json(
        output / "p0_freeze_manifest.json",
        {"work_order": WORK_ORDER, "frozen_utc": utc_now(), "documents": rows, "status": "SEALED" if status else "BLOCKED"},
    )
    print(json.dumps({"status": "PASS_P0_FREEZE" if status else "BLOCKED_P0", **inventory}, sort_keys=True))
    return 0 if status else 2


def reset_cache(output: Path, orthrus_root: Path, archive: Path) -> int:
    manifest = json.loads((output / "p0_freeze_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("status") != "SEALED":
        raise SystemExit("P0_NOT_SEALED")
    source = orthrus_root / "artifacts"
    if archive.exists():
        raise SystemExit("CACHE_ARCHIVE_ALREADY_EXISTS")
    before = json.loads((output / "pre_run_artifact_cache_census.json").read_text(encoding="utf-8"))
    archive.parent.mkdir(parents=True, exist_ok=True)
    source.rename(archive)
    source.mkdir()
    after_files = sum(1 for p in source.rglob("*") if p.is_file())
    archive_files = sum(1 for p in archive.rglob("*") if p.is_file())
    report = {
        "work_order": WORK_ORDER,
        "operation": "ATOMIC_SAME_VOLUME_RELOCATION_AND_EMPTY_ROOT_RECREATION",
        "source": str(source),
        "archive": str(archive),
        "files_before": before["n_files"],
        "bytes_before": before["total_bytes"],
        "files_in_archive_after": archive_files,
        "files_in_runtime_artifact_root_after": after_files,
        "files_deleted": 0,
        "raw_or_database_objects_changed": False,
        "scientific_surface_changed": False,
        "reason": "RESTORE_PRE_NV2_RUNTIME_EMPTY_CACHE_INITIAL_CONDITION",
        "status": "PASS" if archive_files == before["n_files"] and after_files == 0 else "MISMATCH",
    }
    write_json(output / "runtime_state_reset_report.json", report)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS" else 3


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="phase", required=True)
    p0 = sub.add_parser("p0")
    p0.add_argument("--root", type=Path, required=True)
    p0.add_argument("--output", type=Path, required=True)
    p0.add_argument("--orthrus-root", type=Path, required=True)
    reset = sub.add_parser("reset-cache")
    reset.add_argument("--output", type=Path, required=True)
    reset.add_argument("--orthrus-root", type=Path, required=True)
    reset.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.phase == "p0":
        return phase_p0(args.root.resolve(), args.output.resolve(), args.orthrus_root.resolve())
    return reset_cache(args.output.resolve(), args.orthrus_root.resolve(), args.archive.resolve())


if __name__ == "__main__":
    raise SystemExit(main())




