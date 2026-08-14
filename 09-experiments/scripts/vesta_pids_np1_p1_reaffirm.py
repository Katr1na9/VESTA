from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-np1-track-n-official-natural-runtime-resource-only-provisioning-experiment-v0.1"
TARGET_MEMORY_BYTES = 24 * 1024**3
TARGET_SWAP_BYTES = 8 * 1024**3
MEMORY_TOLERANCE_BYTES = 256 * 1024**2
SWAP_TOLERANCE_BYTES = 16 * 1024**2


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def wsl(*argv: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["wsl.exe", "-d", "Ubuntu-22.04", "--", *argv],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def parse_meminfo(text: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for line in text.replace("\x00", "").splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        fields = rest.strip().split()
        if fields and fields[0].isdigit():
            result[key] = int(fields[0]) * (1024 if len(fields) > 1 and fields[1].lower() == "kb" else 1)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    baseline = json.loads((args.output / "baseline_capacity_census.json").read_text())
    plan = json.loads((args.output / "provisioning_plan.json").read_text())
    mem_probe = wsl("cat", "/proc/meminfo")
    boot_probe = wsl("cat", "/proc/sys/kernel/random/boot_id")
    commit_probe = wsl("git", "-C", "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", "rev-parse", "HEAD")
    artifact_probe = wsl("find", "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543/artifacts", "-type", "f")
    info = parse_meminfo(mem_probe.stdout)
    memory = info.get("MemTotal")
    swap = info.get("SwapTotal")
    boot_id = boot_probe.stdout.replace("\x00", "").strip()
    config_text = args.config.read_text(encoding="utf-8")
    config_ok = config_text.replace("\r\n", "\n") == "[wsl2]\nmemory=24GB\nswap=8GB\n"
    memory_ok = isinstance(memory, int) and abs(memory - TARGET_MEMORY_BYTES) <= MEMORY_TOLERANCE_BYTES
    swap_ok = isinstance(swap, int) and abs(swap - TARGET_SWAP_BYTES) <= SWAP_TOLERANCE_BYTES
    boot_changed = boot_id != baseline["wsl"]["boot_id"]
    source_ok = commit_probe.stdout.replace("\x00", "").strip() == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    cache_empty = not artifact_probe.stdout.replace("\x00", "").strip()
    reaffirmed = all([mem_probe.returncode == 0, boot_probe.returncode == 0, config_ok, memory_ok, swap_ok, boot_changed, source_ok, cache_empty])
    application = {
        "work_order": WORK_ORDER,
        "applied_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "config_path": str(args.config),
        "before_exists": baseline["wslconfig"]["exists"],
        "before_sha256": baseline["wslconfig"]["sha256"],
        "after_exists": args.config.is_file(),
        "after_sha256": sha256_file(args.config),
        "after_content": config_text,
        "before_boot_id": baseline["wsl"]["boot_id"],
        "after_boot_id": boot_id,
        "restart_evidenced_by_boot_id_change": boot_changed,
        "target_memory_bytes": plan["target_wsl_memory_bytes"],
        "target_swap_bytes": plan["target_wsl_swap_bytes"],
        "windows_pagefile_changed": False,
        "allowed_resource_surface_only": config_ok,
        "status": "PASS" if config_ok and boot_changed else "BLOCKED",
    }
    reaffirmation = {
        "work_order": WORK_ORDER,
        "observed_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "observed_memory_bytes": memory,
        "observed_swap_bytes": swap,
        "target_memory_bytes": TARGET_MEMORY_BYTES,
        "target_swap_bytes": TARGET_SWAP_BYTES,
        "memory_tolerance_bytes": MEMORY_TOLERANCE_BYTES,
        "swap_tolerance_bytes": SWAP_TOLERANCE_BYTES,
        "memory_match": memory_ok,
        "swap_match": swap_ok,
        "boot_id": boot_id,
        "boot_id_changed": boot_changed,
        "orthrus_commit_match": source_ok,
        "artifact_cache_empty": cache_empty,
        "provisioning_reaffirmed": reaffirmed,
        "status": "PASS" if reaffirmed else "BLOCKED_PROVISIONING_NOT_REAFFIRMED",
    }
    write_json(args.output / "provisioning_application_report.json", application)
    write_json(args.output / "post_provisioning_capacity_reaffirmation.json", reaffirmation)
    print(json.dumps(reaffirmation, sort_keys=True))
    return 0 if reaffirmed else 2


if __name__ == "__main__":
    raise SystemExit(main())
