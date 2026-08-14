from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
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
        fields = rest.strip().split()
        if fields and fields[0].isdigit():
            result[key] = int(fields[0])
    return result


def proc_status(pid: int) -> dict[str, Any]:
    try:
        text = Path(f"/proc/{pid}/status").read_text()
        command = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return {}
    row: dict[str, Any] = {"pid": pid, "cmdline": command}
    for line in text.splitlines():
        if line.startswith(("Name:", "PPid:", "VmRSS:", "VmSwap:", "VmSize:")):
            key, value = line.split(":", 1)
            fields = value.strip().split()
            row[key.lower()] = int(fields[0]) if fields and fields[0].isdigit() else value.strip()
    return row


def process_rows(predicate) -> list[dict[str, Any]]:
    rows = []
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            row = proc_status(int(entry.name))
            if row and predicate(row):
                rows.append(row)
    return sorted(rows, key=lambda row: row["pid"])


def emit(stream, value: Any) -> None:
    stream.write(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
    stream.flush()


def gpu_sample() -> dict[str, Any]:
    try:
        p = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"],
            check=False,
            capture_output=True,
            text=True,
            timeout=4,
        )
        return {"exit_code": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}
    except Exception as exc:
        return {"exit_code": None, "error": type(exc).__name__, "detail": str(exc)}


def tail_text(path: Path, limit: int = 2 * 1024 * 1024) -> str:
    try:
        with path.open("rb") as stream:
            stream.seek(0, os.SEEK_END)
            size = stream.tell()
            stream.seek(max(0, size - limit))
            return stream.read().decode("utf-8", "replace").replace("\r", "\n")
    except FileNotFoundError:
        return ""


def phase_sample(output_dir: Path) -> dict[str, Any]:
    stdout = tail_text(output_dir / "stdout.log")
    stderr = tail_text(output_dir / "stderr.log")
    edge = re.findall(r"Embedding edges:.*?(\d+)/333", stderr)
    training = re.findall(r"Training:.*?(\d+)/1", stderr)
    word2vec = re.findall(r"Epoch:\s*(\d+)/50", stdout)
    max_node = re.findall(r"Max node in CADETS_E3:\s*(\d+)", stdout)
    return {
        "stdout_bytes": (output_dir / "stdout.log").stat().st_size if (output_dir / "stdout.log").exists() else 0,
        "stderr_bytes": (output_dir / "stderr.log").stat().st_size if (output_dir / "stderr.log").exists() else 0,
        "edge_embedding_progress": int(edge[-1]) if edge else None,
        "training_progress": int(training[-1]) if training else None,
        "word2vec_epoch": int(word2vec[-1]) if word2vec else None,
        "max_node": int(max_node[-1]) if max_node else None,
        "results_save_marker": any(marker in stdout.lower() for marker in ["results.pth", "save result", "attack reconstruction"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--stop-file", type=Path, required=True)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    boot_start = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    with (
        (args.output_dir / "orthrus_rss_trajectory.jsonl").open("w", encoding="utf-8", buffering=1) as orthrus,
        (args.output_dir / "system_memory_swap_timeseries.jsonl").open("w", encoding="utf-8", buffering=1) as system,
        (args.output_dir / "postgres_rss_timeseries.jsonl").open("w", encoding="utf-8", buffering=1) as postgres,
        (args.output_dir / "gpu_cuda_timeseries.jsonl").open("w", encoding="utf-8", buffering=1) as gpu,
        (args.output_dir / "phase_marker_timeseries.jsonl").open("w", encoding="utf-8", buffering=1) as phase,
    ):
        sequence = 0
        while not args.stop_file.exists():
            stamp = utc_now()
            memory = meminfo()
            processes = process_rows(lambda row: "src/orthrus.py" in row.get("cmdline", "") and "CADETS_E3" in row.get("cmdline", "") and "--from_weights" in row.get("cmdline", ""))
            pg = process_rows(lambda row: row.get("name") == "postgres")
            current_boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
            emit(orthrus, {"seq": sequence, "utc": stamp, "processes": processes, "summed_rss_kbytes": sum(int(p.get("vmrss", 0)) for p in processes), "summed_swap_kbytes": sum(int(p.get("vmswap", 0)) for p in processes)})
            emit(system, {"seq": sequence, "utc": stamp, "boot_id": current_boot, "boot_matches_start": current_boot == boot_start, "mem_total_kbytes": memory.get("MemTotal"), "mem_available_kbytes": memory.get("MemAvailable"), "swap_total_kbytes": memory.get("SwapTotal"), "swap_free_kbytes": memory.get("SwapFree")})
            emit(postgres, {"seq": sequence, "utc": stamp, "processes": pg, "summed_rss_kbytes": sum(int(p.get("vmrss", 0)) for p in pg), "summed_swap_kbytes": sum(int(p.get("vmswap", 0)) for p in pg)})
            if sequence % 5 == 0:
                emit(gpu, {"seq": sequence, "utc": stamp, **gpu_sample()})
                emit(phase, {"seq": sequence, "utc": stamp, **phase_sample(args.output_dir)})
            sequence += 1
            time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
