from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-np3-track-n-official-survivability-retry-under-ns2-platform-and-contract-v0.3-v0.1"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def decode_stream(payload: bytes) -> str:
    if not payload:
        return ""
    enc = "utf-16" if payload.startswith((b"\xff\xfe", b"\xfe\xff")) or payload[:256].count(b"\x00") >= 4 else "utf-8"
    try:
        return payload.decode(enc)
    except UnicodeDecodeError:
        return payload.decode("mbcs", errors="replace")


def run(argv: list[str]) -> dict[str, Any]:
    p = subprocess.run(argv, check=False, capture_output=True)
    return {"argv": argv, "exit_code": p.returncode, "stdout": decode_stream(p.stdout), "stderr": decode_stream(p.stderr)}


def wsl(*argv: str) -> dict[str, Any]:
    return run(["wsl.exe", "-d", "Ubuntu-22.04", "--", *argv])


def power_ac(setting: str) -> tuple[int | None, dict[str, Any]]:
    record = run(["powercfg.exe", "/query", "SCHEME_CURRENT", "SUB_SLEEP", setting])
    values = [int(token, 16) for token in re.findall(r"0x[0-9a-fA-F]{8}", record["stdout"])]
    return (values[-2] if len(values) >= 2 else None), record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--wslconfig", required=True, type=Path)
    args = parser.parse_args()
    freeze = json.loads((args.result / "outcome_blind_attestation.json").read_text(encoding="utf-8"))
    contract = json.loads((args.result.parent / "VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/resource_reaffirmation_contract_v0.3.json").read_text(encoding="utf-8"))
    if freeze.get("status") != "PASS_OUTCOME_BLIND_FREEZE":
        raise SystemExit("NP3_P0_NOT_FROZEN")
    config_text = args.wslconfig.read_text(encoding="ascii")
    mem = wsl("sh", "-lc", "grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo")
    boot = wsl("cat", "/proc/sys/kernel/random/boot_id")
    journal = wsl("sudo", "cat", "/etc/systemd/journald.conf.d/90-vesta-ns2-persistence.conf")
    journal_active = wsl("systemctl", "is-active", "systemd-journald")
    pg = wsl("pg_isready")
    gpu = wsl("/opt/vesta-orthrus-py39/bin/python", "-c", "import json,torch; print(json.dumps({'cuda_available':torch.cuda.is_available(),'device_count':torch.cuda.device_count()},sort_keys=True))")
    standby, standby_raw = power_ac("STANDBYIDLE")
    hibernate, hibernate_raw = power_ac("HIBERNATEIDLE")
    values: dict[str, int] = {}
    for line in mem["stdout"].splitlines():
        match = re.match(r"^(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+)\s+kB", line)
        if match:
            values[match.group(1)] = int(match.group(2))
    mem_bytes = values.get("MemTotal", 0) * 1024
    swap_bytes = values.get("SwapTotal", 0) * 1024
    delta = int(contract["requested_memory_bytes"]) - mem_bytes
    torch_health = json.loads(gpu["stdout"].strip().splitlines()[-1]) if gpu["exit_code"] == 0 and gpu["stdout"].strip() else {}
    checks = {
        "exact_wslconfig_match": config_text == contract["required_wslconfig_content_ascii"],
        "memtotal_equivalence_match": contract["equivalent_memtotal_lower_bytes_inclusive"] <= mem_bytes <= contract["equivalent_memtotal_upper_bytes_inclusive"],
        "delta_match": contract["required_delta_lower_bytes_inclusive"] <= delta <= contract["required_delta_upper_bytes_inclusive"],
        "swaptotal_match": swap_bytes == contract["requested_swap_bytes"],
        "vm_idle_timeout_match": "vmIdleTimeout=2147483647\n" in config_text,
        "gui_applications_off": "guiApplications=false\n" in config_text,
        "ac_standby_zero": standby == 0,
        "ac_hibernate_zero": hibernate == 0,
        "journal_dropin_match": journal["stdout"] == "[Journal]\nStorage=persistent\n",
        "journal_active": journal_active["exit_code"] == 0 and journal_active["stdout"].strip() == "active",
        "postgres_ready": pg["exit_code"] == 0 and "accepting connections" in pg["stdout"],
        "cuda_available": torch_health.get("cuda_available") is True,
        "boot_id_present": bool(boot["stdout"].strip()),
    }
    passed = all(checks.values())
    probe = {
        "work_order": WORK_ORDER,
        "captured_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "contract_id": contract["contract_id"],
        "wslconfig_content_ascii": config_text,
        "observed_memtotal_bytes": mem_bytes,
        "observed_memavailable_bytes": values.get("MemAvailable", 0) * 1024,
        "observed_swaptotal_bytes": swap_bytes,
        "observed_swapfree_bytes": values.get("SwapFree", 0) * 1024,
        "observed_delta_requested_minus_memtotal_bytes": delta,
        "boot_id": boot["stdout"].strip(),
        "ac_standby_seconds": standby,
        "ac_hibernate_seconds": hibernate,
        "journal_dropin": journal["stdout"],
        "journal_service_active": checks["journal_active"],
        "postgres_ready": checks["postgres_ready"],
        "cuda_health": torch_health,
        "checks": checks,
        "status": "PASS" if passed else "FAIL",
    }
    decision = {
        "work_order": WORK_ORDER,
        "contract_id": contract["contract_id"],
        "contract_v0_3_reaffirmed": all(checks[key] for key in ["exact_wslconfig_match", "memtotal_equivalence_match", "delta_match", "swaptotal_match"]),
        "ns2_platform_reaffirmed": all(checks[key] for key in ["vm_idle_timeout_match", "gui_applications_off", "ac_standby_zero", "ac_hibernate_zero", "journal_dropin_match", "journal_active", "postgres_ready", "cuda_available", "boot_id_present"]),
        "track_n_authorized_after_p1": passed,
        "official_track_n_invocations_so_far": 0,
        "status": "PASS" if passed else "FAIL",
    }
    write_json(args.result / "p1_v0_3_and_ns2_probe.json", probe)
    write_json(args.result / "v0_3_and_ns2_reaffirmation_decision.json", decision)
    print(json.dumps({"status": decision["status"], "memtotal": mem_bytes, "swap": swap_bytes, "delta": delta, "boot_id": probe["boot_id"]}, sort_keys=True))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
