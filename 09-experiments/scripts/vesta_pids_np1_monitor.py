from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def meminfo() -> dict[str, int]:
    result: dict[str, int] = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, rest = line.split(":", 1)
        parts = rest.strip().split()
        if parts and parts[0].isdigit():
            result[key] = int(parts[0])
    return result


def proc_status(pid: int) -> dict[str, Any]:
    try:
        text = Path(f"/proc/{pid}/status").read_text()
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return {}
    row: dict[str, Any] = {"pid": pid, "cmdline": cmdline}
    for line in text.splitlines():
        if line.startswith(("Name:", "PPid:", "VmRSS:", "VmSwap:", "VmSize:")):
            key, value = line.split(":", 1)
            parts = value.strip().split()
            row[key.lower()] = int(parts[0]) if parts and parts[0].isdigit() else value.strip()
    return row


def matching_orthrus() -> list[dict[str, Any]]:
    rows = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        row = proc_status(int(entry.name))
        command = row.get("cmdline", "")
        if "src/orthrus.py" in command and "CADETS_E3" in command and "--from_weights" in command:
            rows.append(row)
    return sorted(rows, key=lambda row: row["pid"])


def postgres_rows() -> list[dict[str, Any]]:
    rows = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        row = proc_status(int(entry.name))
        if row.get("name") == "postgres":
            rows.append(row)
    return sorted(rows, key=lambda row: row["pid"])


def emit(stream: Any, value: Any) -> None:
    stream.write(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
    stream.flush()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--stop-file", type=Path, required=True)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (
        (args.output_dir / "orthrus_rss_trajectory.jsonl").open("w", encoding="utf-8", buffering=1) as orthrus,
        (args.output_dir / "system_memory_swap_timeseries.jsonl").open("w", encoding="utf-8", buffering=1) as system,
        (args.output_dir / "postgres_rss_timeseries.jsonl").open("w", encoding="utf-8", buffering=1) as postgres,
    ):
        sequence = 0
        while not args.stop_file.exists():
            stamp = utc_now()
            memory = meminfo()
            processes = matching_orthrus()
            pg = postgres_rows()
            emit(orthrus, {"seq": sequence, "utc": stamp, "processes": processes, "summed_rss_kbytes": sum(int(p.get("vmrss", 0)) for p in processes), "summed_swap_kbytes": sum(int(p.get("vmswap", 0)) for p in processes)})
            emit(system, {"seq": sequence, "utc": stamp, "mem_total_kbytes": memory.get("MemTotal"), "mem_available_kbytes": memory.get("MemAvailable"), "swap_total_kbytes": memory.get("SwapTotal"), "swap_free_kbytes": memory.get("SwapFree")})
            emit(postgres, {"seq": sequence, "utc": stamp, "processes": pg, "summed_rss_kbytes": sum(int(p.get("vmrss", 0)) for p in pg), "summed_swap_kbytes": sum(int(p.get("vmswap", 0)) for p in pg)})
            sequence += 1
            time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
