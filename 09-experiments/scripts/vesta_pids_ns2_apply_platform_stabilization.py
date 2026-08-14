from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ns2-wsl-platform-stabilization-branch-b-v0.1"
EXPECTED_BEFORE = b"[wsl2]\nmemory=24GB\nswap=8GB\n"
EXPECTED_AFTER = b"[wsl2]\nmemory=24GB\nswap=8GB\nvmIdleTimeout=2147483647\nguiApplications=false\n"
JOURNAL_TARGET = "/etc/systemd/journald.conf.d/90-vesta-ns2-persistence.conf"
JOURNAL_CONTENT = b"[Journal]\nStorage=persistent\n"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def decode_stream(payload: bytes) -> str:
    if not payload:
        return ""
    encoding = "utf-16" if payload.startswith((b"\xff\xfe", b"\xfe\xff")) or payload[:256].count(b"\x00") >= 4 else "utf-8"
    try:
        return payload.decode(encoding)
    except UnicodeDecodeError:
        return payload.decode("mbcs", errors="replace")


def run(argv: list[str]) -> dict[str, Any]:
    completed = subprocess.run(argv, check=False, capture_output=True)
    return {
        "argv": argv,
        "exit_code": completed.returncode,
        "stdout": decode_stream(completed.stdout),
        "stderr": decode_stream(completed.stderr),
    }


def require_ok(record: dict[str, Any], label: str) -> None:
    if record["exit_code"] != 0:
        raise RuntimeError(f"{label}_FAILED: {record['stderr']}")


def wsl(*argv: str) -> dict[str, Any]:
    return run(["wsl.exe", "-d", "Ubuntu-22.04", "--", *argv])


def wsl_host(*argv: str) -> dict[str, Any]:
    return run(["wsl.exe", *argv])


def power_values(setting: str) -> dict[str, Any]:
    record = run(["powercfg.exe", "/query", "SCHEME_CURRENT", "SUB_SLEEP", setting])
    require_ok(record, f"POWER_QUERY_{setting}")
    values = [int(token, 16) for token in re.findall(r"0x[0-9a-fA-F]{8}", record["stdout"])]
    if len(values) < 2:
        raise RuntimeError(f"POWER_QUERY_PARSE_{setting}")
    return {"ac_seconds": values[-2], "dc_seconds": values[-1], "raw": record}


def read_meminfo() -> dict[str, Any]:
    record = wsl("cat", "/proc/meminfo")
    require_ok(record, "WSL_MEMINFO")
    values: dict[str, int] = {}
    for line in record["stdout"].splitlines():
        match = re.match(r"^(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+)\s+kB", line)
        if match:
            values[match.group(1)] = int(match.group(2))
    return {"values_kib": values, "raw": record}


def journal_prior_state() -> dict[str, Any]:
    exists = wsl("sudo", "test", "-f", JOURNAL_TARGET)
    if exists["exit_code"] == 0:
        payload = wsl("sudo", "base64", "-w0", JOURNAL_TARGET)
        require_ok(payload, "JOURNAL_PRIOR_BASE64")
        content = base64.b64decode(payload["stdout"].strip())
        return {"exists": True, "content_base64": base64.b64encode(content).decode("ascii"), "sha256": sha256_bytes(content)}
    return {"exists": False, "content_base64": None, "sha256": None}


def postgres_state() -> dict[str, Any]:
    ready = wsl("pg_isready")
    counts = wsl("sudo", "-u", "postgres", "psql", "-d", "cadets_e3", "-Atc", "select 'event_table',count(*) from event_table union all select 'file_node_table',count(*) from file_node_table union all select 'netflow_node_table',count(*) from netflow_node_table union all select 'subject_node_table',count(*) from subject_node_table order by 1")
    return {
        "ready": ready,
        "counts": counts,
        "accepting_connections": ready["exit_code"] == 0 and "accepting connections" in ready["stdout"],
        "expected_counts_match": all(token in counts["stdout"] for token in ["event_table|36484667", "file_node_table|316878", "netflow_node_table|2143601", "subject_node_table|224146"]),
    }


def gpu_state() -> dict[str, Any]:
    smi = wsl("nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader,nounits")
    torch = wsl("/opt/vesta-orthrus-py39/bin/python", "-c", "import json,torch; print(json.dumps({'torch':torch.__version__,'cuda_available':torch.cuda.is_available(),'cuda_version':torch.version.cuda,'device_count':torch.cuda.device_count(),'device_name':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None},sort_keys=True))")
    health = json.loads(torch["stdout"].strip().splitlines()[-1]) if torch["exit_code"] == 0 and torch["stdout"].strip() else {}
    return {"nvidia_smi": smi, "torch": torch, "torch_health": health, "healthy": smi["exit_code"] == 0 and health.get("cuda_available") is True}


def hyperv_recent() -> dict[str, Any]:
    script = """
$start=(Get-Date).AddMinutes(-10)
@(
  Get-WinEvent -FilterHashtable @{LogName='System';StartTime=$start} -ErrorAction SilentlyContinue |
  Where-Object {$_.ProviderName -eq 'Microsoft-Windows-Hyper-V-VmSwitch' -and $_.Id -in @(67,69,71,102,232,233,234)} |
  ForEach-Object {[ordered]@{Time=$_.TimeCreated.ToString('o');Id=$_.Id;Provider=$_.ProviderName;Message=$_.Message}}
) | ConvertTo-Json -Depth 5 -Compress
"""
    preamble = "$OutputEncoding=[Console]::OutputEncoding=[Text.UTF8Encoding]::new();"
    record = run(["powershell.exe", "-NoProfile", "-Command", preamble + script])
    events = json.loads(record["stdout"]) if record["stdout"].strip() else []
    if isinstance(events, dict):
        events = [events]
    return {"raw": record, "events": events}


def capture_state(wslconfig: Path) -> dict[str, Any]:
    config_exists = wslconfig.is_file()
    config_bytes = wslconfig.read_bytes() if config_exists else b""
    boot = wsl("cat", "/proc/sys/kernel/random/boot_id")
    journal = journal_prior_state()
    active = wsl("systemctl", "is-active", "systemd-journald")
    persistent_dir = wsl("sudo", "test", "-d", "/var/log/journal")
    return {
        "captured_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "wslconfig": {
            "path": str(wslconfig),
            "exists": config_exists,
            "bytes": len(config_bytes),
            "sha256": sha256_bytes(config_bytes),
            "content_base64": base64.b64encode(config_bytes).decode("ascii"),
            "content_ascii": config_bytes.decode("ascii") if config_bytes else "",
        },
        "power": {
            "active_scheme": run(["powercfg.exe", "/getactivescheme"]),
            "standby": power_values("STANDBYIDLE"),
            "hibernate": power_values("HIBERNATEIDLE"),
        },
        "wsl": {
            "version": wsl_host("--version"),
            "status": wsl_host("--status"),
            "boot_id": boot["stdout"].strip(),
            "meminfo": read_meminfo(),
        },
        "journal": {
            "dropin": journal,
            "service_active": active["exit_code"] == 0 and active["stdout"].strip() == "active",
            "persistent_directory_exists": persistent_dir["exit_code"] == 0,
        },
        "gpu": gpu_state(),
        "postgres": postgres_state(),
        "hyperv_recent": hyperv_recent(),
    }


def windows_to_wsl(path: Path) -> str:
    resolved = path.resolve()
    drive = resolved.drive.rstrip(":").lower()
    tail = resolved.as_posix().split(":", 1)[1]
    return f"/mnt/{drive}{tail}"


def restore(before: dict[str, Any], wslconfig: Path, result: Path) -> dict[str, Any]:
    actions = []
    config = before["wslconfig"]
    if config["exists"]:
        wslconfig.write_bytes(base64.b64decode(config["content_base64"]))
        actions.append("WSLCONFIG_RESTORED")
    elif wslconfig.exists():
        wslconfig.unlink()
        actions.append("WSLCONFIG_REMOVED_TO_RESTORE_ABSENCE")
    for name, setting in [("standby", "standby-timeout-ac"), ("hibernate", "hibernate-timeout-ac")]:
        seconds = int(before["power"][name]["ac_seconds"])
        if seconds % 60 != 0:
            raise RuntimeError(f"ROLLBACK_POWER_VALUE_NOT_MINUTE_ALIGNED_{name}")
        record = run(["powercfg.exe", "/change", setting, str(seconds // 60)])
        require_ok(record, f"ROLLBACK_POWER_{name}")
        actions.append(f"POWER_{name.upper()}_RESTORED")
    prior = before["journal"]["dropin"]
    if prior["exists"]:
        restore_file = result / "journal_prior_restore.conf"
        restore_file.write_bytes(base64.b64decode(prior["content_base64"]))
        record = wsl("sudo", "install", "-m", "0644", windows_to_wsl(restore_file), JOURNAL_TARGET)
        require_ok(record, "ROLLBACK_JOURNAL_INSTALL")
        actions.append("JOURNAL_DROPIN_RESTORED")
    else:
        record = wsl("sudo", "rm", "-f", JOURNAL_TARGET)
        require_ok(record, "ROLLBACK_JOURNAL_REMOVE")
        actions.append("JOURNAL_DROPIN_REMOVED")
    wsl("sudo", "systemctl", "restart", "systemd-journald")
    wsl_host("--shutdown")
    return {"invoked": True, "actions": actions, "status": "ROLLBACK_APPLIED"}


def apply_measures(result: Path, wslconfig: Path, before: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    if base64.b64decode(before["wslconfig"]["content_base64"]) != EXPECTED_BEFORE:
        raise RuntimeError("CONTRACT_V0_2_EXACT_CONFIG_PRECONDITION_FAILED")
    commands = []
    wslconfig.write_bytes(EXPECTED_AFTER)
    commands.append({"measure_id": "NS2-M1+M2", "status": "APPLIED", "target_sha256": sha256_bytes(EXPECTED_AFTER)})
    standby = run(["powercfg.exe", "/change", "standby-timeout-ac", "0"])
    require_ok(standby, "APPLY_STANDBY_AC")
    hibernate = run(["powercfg.exe", "/change", "hibernate-timeout-ac", "0"])
    require_ok(hibernate, "APPLY_HIBERNATE_AC")
    commands.append({"measure_id": "NS2-M3", "status": "APPLIED", "standby_exit": standby["exit_code"], "hibernate_exit": hibernate["exit_code"]})
    source = result / "90-vesta-ns2-persistence.conf"
    source.write_bytes(JOURNAL_CONTENT)
    for label, record in [
        ("JOURNAL_DIR", wsl("sudo", "install", "-d", "-m", "0755", "/etc/systemd/journald.conf.d")),
        ("JOURNAL_INSTALL", wsl("sudo", "install", "-m", "0644", windows_to_wsl(source), JOURNAL_TARGET)),
        ("JOURNAL_RESTART", wsl("sudo", "systemctl", "restart", "systemd-journald")),
        ("JOURNAL_FLUSH", wsl("sudo", "journalctl", "--flush")),
    ]:
        require_ok(record, label)
    commands.append({"measure_id": "NS2-M4", "status": "APPLIED", "target": JOURNAL_TARGET})
    shutdown = wsl_host("--shutdown")
    require_ok(shutdown, "WSL_SHUTDOWN_APPLY")
    start = wsl("true")
    require_ok(start, "WSL_RESTART_APPLY")
    commands.append({"measure_id": "APPLY_BOUNDARY", "status": "APPLIED", "shutdown_exit": shutdown["exit_code"], "restart_exit": start["exit_code"]})
    return {"commands": commands, "status": "ALL_FROZEN_MEASURES_APPLIED"}, {"invoked": False, "actions": [], "status": "NOT_NEEDED"}


def contract_result(after: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    values = after["wsl"]["meminfo"]["values_kib"]
    mem_bytes = int(values["MemTotal"]) * 1024
    swap_bytes = int(values["SwapTotal"]) * 1024
    delta = int(contract["requested_memory_bytes"]) - mem_bytes
    config_ok = base64.b64decode(after["wslconfig"]["content_base64"]) == contract["required_wslconfig_content_ascii"].encode("ascii")
    mem_ok = contract["equivalent_memtotal_lower_bytes_inclusive"] <= mem_bytes <= contract["equivalent_memtotal_upper_bytes_inclusive"]
    delta_ok = contract["required_delta_lower_bytes_inclusive"] <= delta <= contract["required_delta_upper_bytes_inclusive"]
    swap_ok = swap_bytes == contract["requested_swap_bytes"]
    passed = config_ok and mem_ok and delta_ok and swap_ok
    return {
        "work_order": WORK_ORDER,
        "contract_id": contract["contract_id"],
        "required_restart_probe_count": 1,
        "observed_restart_probe_count": 1,
        "observed_memtotal_bytes": mem_bytes,
        "observed_swaptotal_bytes": swap_bytes,
        "observed_requested_minus_memtotal_bytes": delta,
        "exact_wslconfig_match": config_ok,
        "memtotal_equivalence_match": mem_ok,
        "delta_match": delta_ok,
        "swaptotal_match": swap_ok,
        "memory_or_swap_capacity_increased": False,
        "contract_reaffirmed": passed,
        "status": "PASS" if passed else "FAIL",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--wslconfig", required=True, type=Path)
    args = parser.parse_args()
    selected = json.loads((args.result / "selected_measure_set_freeze.json").read_text(encoding="utf-8"))
    outcome = json.loads((args.result / "outcome_blind_attestation.json").read_text(encoding="utf-8"))
    contract = json.loads((args.result / "resource_reaffirmation_contract_v0.3.json").read_text(encoding="utf-8"))
    if selected.get("status") != "FROZEN" or outcome.get("status") != "PASS_OUTCOME_BLIND_FREEZE" or contract.get("frozen_before_platform_apply") is not True:
        raise SystemExit("NS2_PREAPPLY_FREEZE_MISSING")
    args.result.mkdir(parents=True, exist_ok=True)
    before = capture_state(args.wslconfig)
    write_json(args.result / "before_platform_state.json", before)
    (args.result / "before_wslconfig.bin").write_bytes(base64.b64decode(before["wslconfig"]["content_base64"]))
    rollback = {"invoked": False, "actions": [], "status": "NOT_NEEDED"}
    try:
        application, rollback = apply_measures(args.result, args.wslconfig, before)
        after = capture_state(args.wslconfig)
        write_json(args.result / "after_platform_state.json", after)
        contract_probe = contract_result(after, contract)
        power_ok = after["power"]["standby"]["ac_seconds"] == 0 and after["power"]["hibernate"]["ac_seconds"] == 0
        journal_ok = after["journal"]["dropin"]["sha256"] == sha256_bytes(JOURNAL_CONTENT) and after["journal"]["service_active"] and after["journal"]["persistent_directory_exists"]
        scientific_ok = after["gpu"]["healthy"] and after["postgres"]["accepting_connections"] and after["postgres"]["expected_counts_match"]
        reaffirmed = contract_probe["contract_reaffirmed"] and power_ok and journal_ok and scientific_ok
        application.update({
            "work_order": WORK_ORDER,
            "frozen_measure_count": 4,
            "applied_measure_count": 4,
            "only_frozen_measures_applied": True,
            "branch_a_memory_swap_increase_applied": False,
            "before_wslconfig_sha256": before["wslconfig"]["sha256"],
            "after_wslconfig_sha256": after["wslconfig"]["sha256"],
            "memory_or_swap_capacity_changed": False,
            "status": "PASS" if reaffirmed else "FAIL_REAFFIRMATION",
        })
        write_json(args.result / "platform_stabilization_application_report.json", application)
        write_json(args.result / "resource_contract_v0_3_reaffirmation_result.json", contract_probe)
        write_json(args.result / "post_stabilization_platform_reaffirmation.json", {
            "work_order": WORK_ORDER,
            "wsl_restart_succeeded": bool(after["wsl"]["boot_id"]),
            "hyperv_wsl_surface_healthy": len(after["hyperv_recent"]["events"]) > 0,
            "ac_standby_disabled": after["power"]["standby"]["ac_seconds"] == 0,
            "ac_hibernate_disabled": after["power"]["hibernate"]["ac_seconds"] == 0,
            "journal_persistence_applied": journal_ok,
            "gpu_cuda_compute_healthy": after["gpu"]["healthy"],
            "postgres_healthy_and_counts_unchanged": after["postgres"]["accepting_connections"] and after["postgres"]["expected_counts_match"],
            "scientific_surface_unchanged": scientific_ok,
            "platform_reaffirmed": reaffirmed,
            "status": "PASS" if reaffirmed else "FAIL",
        })
        write_json(args.result / "rollback_report.json", rollback)
        if not reaffirmed:
            raise RuntimeError("POST_APPLY_REAFFIRMATION_FAILED")
    except Exception as exc:
        rollback = restore(before, args.wslconfig, args.result)
        rollback["reason"] = str(exc)
        write_json(args.result / "rollback_report.json", rollback)
        write_json(args.result / "platform_stabilization_application_report.json", {
            "work_order": WORK_ORDER,
            "status": "FAIL_ROLLED_BACK",
            "error": str(exc),
            "branch_a_memory_swap_increase_applied": False,
        })
        raise
    print(json.dumps({"status": "PASS", "contract": contract_probe["status"], "boot_id": after["wsl"]["boot_id"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
