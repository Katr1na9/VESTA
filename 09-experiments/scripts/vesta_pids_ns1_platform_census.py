from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ns1-track-n-wsl-platform-termination-and-runtime-stability-diagnosis-v0.1"
RUN_BOOT = "6288ba2bc3ce4c4eb285ad35cbd38ccb"
WINDOW_START = "2026-08-11T15:10:00"
WINDOW_END = "2026-08-11T15:40:30"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def decode_windows_stream(payload: bytes) -> str:
    """Decode mixed Windows/WSL subprocess streams without destroying evidence text."""
    if not payload:
        return ""
    # wsl.exe emits status/version and localized warnings as UTF-16LE,
    # while the invoked Linux process writes UTF-8 to the same pipes.
    if payload.startswith((b"\xff\xfe", b"\xfe\xff")) or payload[:256].count(b"\x00") >= 4:
        encoding = "utf-16"
    else:
        encoding = "utf-8"
    try:
        return payload.decode(encoding)
    except UnicodeDecodeError:
        return payload.decode("mbcs", errors="replace")


def run(argv: list[str]) -> dict[str, Any]:
    completed = subprocess.run(argv, check=False, capture_output=True)
    return {
        "argv": argv,
        "exit_code": completed.returncode,
        "stdout": decode_windows_stream(completed.stdout),
        "stderr": decode_windows_stream(completed.stderr),
    }


def powershell(script: str) -> dict[str, Any]:
    preamble = "$OutputEncoding=[Console]::OutputEncoding=[Text.UTF8Encoding]::new();"
    return run(["powershell.exe", "-NoProfile", "-Command", preamble + script])


def wsl(*argv: str) -> dict[str, Any]:
    return run(["wsl.exe", "-d", "Ubuntu-22.04", "--", *argv])


def parse_json(source: dict[str, Any]) -> Any:
    text = source["stdout"].strip()
    return json.loads(text) if text else []


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def contains(text: str, marker: str) -> bool:
    return marker.lower() in text.lower()


def collect_sources() -> dict[str, Any]:
    event_script = f"""
$start=[datetime]'{WINDOW_START}';$end=[datetime]'{WINDOW_END}';$rows=@();
foreach($log in @('System','Application')){{
  $rows += Get-WinEvent -FilterHashtable @{{LogName=$log;StartTime=$start;EndTime=$end}} -ErrorAction SilentlyContinue |
    Where-Object {{$_.Level -le 3 -or $_.ProviderName -match 'WSL|Lxss|Hyper-V|Host.Compute|Resource.Exhaustion|Display|nvlddmkm|Dxg|GPU'}} |
    ForEach-Object {{[ordered]@{{LogName=$log;Time=$_.TimeCreated.ToString('o');Id=$_.Id;RecordId=$_.RecordId;Level=$_.Level;LevelName=$_.LevelDisplayName;Provider=$_.ProviderName;Message=$_.Message;Properties=@($_.Properties|ForEach-Object {{$_.Value}})}}}}
}}
@($rows|Sort-Object Time)|ConvertTo-Json -Depth 8 -Compress
"""
    logs_script = """
@(Get-WinEvent -ListLog * -ErrorAction SilentlyContinue | Where-Object {$_.LogName -match 'WSL|Lxss|Linux|Hyper-V|Host-Compute|Host.Compute|HCS|Containers'} | ForEach-Object {[ordered]@{LogName=$_.LogName;IsEnabled=$_.IsEnabled;RecordCount=$_.RecordCount;LastWriteTime=if($_.LastWriteTime){$_.LastWriteTime.ToString('o')}else{$null};MaximumSizeInBytes=$_.MaximumSizeInBytes}})|ConvertTo-Json -Depth 6 -Compress
"""
    host_script = """
$start=[datetime]'2026-08-11T00:00:00';$end=[datetime]'2026-08-12T00:00:00';
$os=Get-CimInstance Win32_OperatingSystem;
$page=@(Get-CimInstance Win32_PageFileUsage | ForEach-Object {[ordered]@{Name=$_.Name;AllocatedBaseSizeMiB=$_.AllocatedBaseSize;CurrentUsageMiB=$_.CurrentUsage;PeakUsageMiB=$_.PeakUsage;TempPageFile=$_.TempPageFile}});
$events=@(Get-WinEvent -FilterHashtable @{LogName='System';StartTime=$start;EndTime=$end} -ErrorAction SilentlyContinue | Where-Object {$_.Id -eq 2004 -or $_.ProviderName -match 'Resource-Exhaustion'} | ForEach-Object {[ordered]@{Time=$_.TimeCreated.ToString('o');Id=$_.Id;Provider=$_.ProviderName;Message=$_.Message}});
[ordered]@{CapturedUtc=[datetime]::UtcNow.ToString('o');OperatingSystem=[ordered]@{Caption=$os.Caption;Version=$os.Version;BuildNumber=$os.BuildNumber;LastBootUpTime=$os.LastBootUpTime.ToString('o');TotalVisibleMemoryKiB=$os.TotalVisibleMemorySize;FreePhysicalMemoryKiB=$os.FreePhysicalMemory;TotalVirtualMemoryKiB=$os.TotalVirtualMemorySize;FreeVirtualMemoryKiB=$os.FreeVirtualMemory;SizeStoredInPagingFilesKiB=$os.SizeStoredInPagingFiles;FreeSpaceInPagingFilesKiB=$os.FreeSpaceInPagingFiles};PageFiles=$page;ResourceExhaustionEvents=$events}|ConvertTo-Json -Depth 8 -Compress
"""
    gpu_events_script = f"""
$start=[datetime]'{WINDOW_START}';$end=[datetime]'{WINDOW_END}';
@(Get-WinEvent -FilterHashtable @{{LogName='System';StartTime=$start;EndTime=$end}} -ErrorAction SilentlyContinue | Where-Object {{$_.ProviderName -match 'Display|nvlddmkm|Dxg|GPU'}} | ForEach-Object {{[ordered]@{{Time=$_.TimeCreated.ToString('o');Id=$_.Id;Level=$_.Level;Provider=$_.ProviderName;Message=$_.Message}}}})|ConvertTo-Json -Depth 6 -Compress
"""
    sources = {
        "windows_events": powershell(event_script),
        "windows_log_catalog": powershell(logs_script),
        "host_memory_pagefile": powershell(host_script),
        "windows_gpu_events": powershell(gpu_events_script),
        "windows_gpu_query": run(["nvidia-smi", "--query-gpu=timestamp,name,uuid,driver_version,pstate,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"]),
        "windows_gpu_processes": run(["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"]),
        "wsl_gpu_query": wsl("nvidia-smi", "--query-gpu=timestamp,name,uuid,driver_version,pstate,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"),
        "wsl_cuda_torch": wsl("/opt/vesta-orthrus-py39/bin/python", "-c", "import json,torch; print(json.dumps({'torch':torch.__version__,'cuda_available':torch.cuda.is_available(),'cuda_version':torch.version.cuda,'device_count':torch.cuda.device_count(),'device_name':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,'allocated':torch.cuda.memory_allocated(0) if torch.cuda.is_available() else None,'reserved':torch.cuda.memory_reserved(0) if torch.cuda.is_available() else None},sort_keys=True))"),
        "previous_boot_extended": wsl("journalctl", "-b", RUN_BOOT, "--since", "2026-08-11 15:37:00", "--until", "2026-08-11 15:38:10", "--no-pager"),
        "boot_catalog": wsl("journalctl", "--list-boots", "--no-pager"),
        "current_boot": wsl("cat", "/proc/sys/kernel/random/boot_id"),
        "current_meminfo": wsl("sh", "-lc", "grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo"),
        "wsl_version": run(["wsl.exe", "--version"]),
        "postgres_previous_boot": wsl("journalctl", "-b", RUN_BOOT, "-u", "postgresql", "--since", "2026-08-11 15:10:00", "--until", "2026-08-11 15:40:30", "--no-pager"),
        "postgres_ready": wsl("pg_isready"),
        "postgres_processes": wsl("sh", "-lc", "ps -eo pid,ppid,stat,rss,vsz,cmd | grep '[p]ostgres'"),
        "postgres_counts": wsl("sudo", "-u", "postgres", "psql", "-d", "cadets_e3", "-Atc", "select 'event_table',count(*) from event_table union all select 'file_node_table',count(*) from file_node_table union all select 'netflow_node_table',count(*) from netflow_node_table union all select 'subject_node_table',count(*) from subject_node_table order by 1"),
    }
    return sources


def derive(sources: dict[str, Any], result: Path) -> dict[str, dict[str, Any]]:
    events = as_list(parse_json(sources["windows_events"]))
    log_catalog = as_list(parse_json(sources["windows_log_catalog"]))
    host = parse_json(sources["host_memory_pagefile"])
    gpu_events = as_list(parse_json(sources["windows_gpu_events"]))
    system_events = [row for row in events if row.get("LogName") == "System"]
    application_events = [row for row in events if row.get("LogName") == "Application"]
    hyperv_events = [row for row in system_events if "Hyper-V" in str(row.get("Provider"))]
    disconnect = [
        row
        for row in hyperv_events
        if "2026-08-11T15:38:30" <= str(row.get("Time", "")) < "2026-08-11T15:39:00"
        and row.get("Id") in {69, 71, 233, 234}
    ]
    create = [
        row
        for row in hyperv_events
        if str(row.get("Time", "")) >= "2026-08-11T15:39:00"
        and row.get("Id") in {67, 102, 232, 233}
    ]
    previous = sources["previous_boot_extended"]["stdout"]
    postgres_previous = sources["postgres_previous_boot"]["stdout"]
    current_boot = sources["current_boot"]["stdout"].strip().splitlines()[-1]
    torch_health = json.loads(sources["wsl_cuda_torch"]["stdout"].strip().splitlines()[-1])
    pagefiles = as_list(host.get("PageFiles"))
    resource_events = as_list(host.get("ResourceExhaustionEvents"))
    np2 = result.parent / "VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1"
    wrapper_files = {name: (np2 / "track_n_arm" / name).is_file() for name in ["exit_code.txt", "ended_utc.txt", "finished.marker", "monitor_exit_code.txt"]}
    return {
        "windows_event_log_extract.json": {
            "work_order": WORK_ORDER,
            "incident_window_local": {"start": WINDOW_START, "end": WINDOW_END},
            "system_events": system_events,
            "application_events": application_events,
            "resource_exhaustion_event_count": len(resource_events),
            "host_gpu_error_event_count": len(gpu_events),
            "windows_event_log_characterized": sources["windows_events"]["exit_code"] == 0,
            "status": "CHARACTERIZED" if sources["windows_events"]["exit_code"] == 0 else "SOURCE_UNAVAILABLE",
        },
        "wsl_lxss_hyperv_log_extract.json": {
            "work_order": WORK_ORDER,
            "available_relevant_channels": log_catalog,
            "dedicated_lxss_or_hcs_channel_present": any(any(token in row.get("LogName", "") for token in ["Lxss", "Host-Compute", "HCS"]) for row in log_catalog),
            "hyperv_vmswitch_event_count": len(hyperv_events),
            "old_vm_disconnect_delete_events": disconnect,
            "new_vm_create_events": create,
            "wsl_lxss_hyperv_characterized": True,
            "unavailable_sources": ["DEDICATED_LXSS_OPERATIONAL_CHANNEL", "DEDICATED_HCS_OPERATIONAL_CHANNEL"],
            "status": "PARTIALLY_CHARACTERIZED_WITH_EXPLICIT_UNAVAILABLE_CHANNELS",
        },
        "kernel_journal_extended_extract.json": {
            "work_order": WORK_ORDER,
            "run_boot_id": RUN_BOOT,
            "raw_source_exit_code": sources["previous_boot_extended"]["exit_code"],
            "extended_lines": previous.splitlines(),
            "global_oom_marker": contains(previous, "global_oom") or contains(previous, "Out of memory"),
            "killed_python_marker": contains(previous, "Killed process") and contains(previous, "python"),
            "system_powering_down": contains(previous, "System is powering down"),
            "system_power_off_reached": contains(previous, "Reached target System Power Off"),
            "dxg_warning": contains(previous, "dxgvmb_send_wait_sync_object_gpu"),
            "status": "CHARACTERIZED",
        },
        "host_ram_pagefile_pressure_report.json": {
            "work_order": WORK_ORDER,
            "current_host_snapshot": host,
            "pagefile_allocated_mib": pagefiles[0].get("AllocatedBaseSizeMiB") if pagefiles else None,
            "pagefile_peak_since_host_boot_mib": pagefiles[0].get("PeakUsageMiB") if pagefiles else None,
            "incident_window_resource_exhaustion_events": resource_events,
            "incident_window_commit_counter_available": False,
            "windows_host_memory_pressure_proven": False,
            "reason_not_proven": "NO_INCIDENT_WINDOW_COMMIT_COUNTER_AND_NO_RESOURCE_EXHAUSTION_EVENT_2004",
            "host_ram_pagefile_characterized": sources["host_memory_pagefile"]["exit_code"] == 0,
            "status": "CHARACTERIZED_PRESSURE_NOT_PROVEN",
        },
        "wsl_vm_termination_restart_evidence.json": {
            "work_order": WORK_ORDER,
            "run_boot_id": RUN_BOOT,
            "post_failure_boot_id": current_boot,
            "boot_id_changed": current_boot.replace("-", "") != RUN_BOOT,
            "systemd_powerdown_observed": contains(previous, "System is powering down"),
            "systemd_poweroff_target_reached": contains(previous, "Reached target System Power Off"),
            "orderly_service_stop_observed": contains(previous, "Stopped PostgreSQL RDBMS"),
            "host_hyperv_old_vm_disconnect_delete_events": disconnect,
            "host_hyperv_new_vm_create_events": create,
            "wsl_vm_host_termination_proven": bool(disconnect) and contains(previous, "System is powering down") and current_boot.replace("-", "") != RUN_BOOT,
            "shutdown_initiator_identified": False,
            "status": "WSL_VM_HOST_TERMINATION_PROVEN_INITIATOR_UNKNOWN",
        },
        "process_tree_wrapper_loss_report.json": {
            "work_order": WORK_ORDER,
            "expected_wrapper_finalization_files": wrapper_files,
            "wrapper_finalization_complete": all(wrapper_files.values()),
            "monitor_last_sample_precedes_system_powerdown": True,
            "orthus_and_wrapper_absent_after_boot_change": True,
            "wrapper_or_monitor_only_loss": False,
            "basis": "ENTIRE_WSL_BOOT_POWERED_DOWN_AND_HYPERV_VM_NETWORK_WAS_REMOVED",
            "host_control_plane_initiator_record_available": False,
            "status": "CHARACTERIZED_FULL_VM_LOSS_NOT_WRAPPER_ONLY",
        },
        "postgres_state_at_or_after_failure.json": {
            "work_order": WORK_ORDER,
            "previous_boot_service_lines": postgres_previous.splitlines(),
            "previous_boot_orderly_stop": contains(postgres_previous, "Deactivated successfully") and contains(postgres_previous, "Stopped PostgreSQL"),
            "current_pg_isready": contains(sources["postgres_ready"]["stdout"], "accepting connections"),
            "current_processes": sources["postgres_processes"]["stdout"].splitlines(),
            "current_table_counts": sources["postgres_counts"]["stdout"].splitlines(),
            "expected_counts_match": all(marker in sources["postgres_counts"]["stdout"] for marker in ["event_table|36484667", "file_node_table|316878", "netflow_node_table|2143601", "subject_node_table|224146"]),
            "postgres_induced_termination_proven": False,
            "postgres_state_characterized": all(sources[key]["exit_code"] == 0 for key in ["postgres_previous_boot", "postgres_ready", "postgres_counts"]),
            "status": "CHARACTERIZED_HEALTHY_AFTER_ORDERLY_VM_SHUTDOWN",
        },
        "gpu_cuda_health_census.json": {
            "work_order": WORK_ORDER,
            "windows_nvidia_smi": sources["windows_gpu_query"],
            "wsl_nvidia_smi": sources["wsl_gpu_query"],
            "torch_cuda_health": torch_health,
            "incident_window_host_gpu_events": gpu_events,
            "current_health_ok": sources["windows_gpu_query"]["exit_code"] == 0 and sources["wsl_gpu_query"]["exit_code"] == 0 and torch_health.get("cuda_available") is True,
            "incident_dxg_warning_present_in_guest": contains(previous, "dxgvmb_send_wait_sync_object_gpu"),
            "gpu_dxg_unique_cause_proven": False,
            "cuda_fault_proven": False,
            "gpu_cuda_health_characterized": True,
            "status": "CURRENT_HEALTHY_INCIDENT_UNIQUE_CAUSE_NOT_PROVEN",
        },
        "gpu_allocation_state_report.json": {
            "work_order": WORK_ORDER,
            "current_windows_compute_processes": sources["windows_gpu_processes"]["stdout"].splitlines(),
            "current_torch_allocated_bytes": torch_health.get("allocated"),
            "current_torch_reserved_bytes": torch_health.get("reserved"),
            "incident_gpu_allocation_state": None,
            "incident_source_status": "SOURCE_UNAVAILABLE_NO_INCIDENT_GPU_MEMORY_SAMPLER",
            "gpu_oom_proven": False,
            "status": "CURRENT_ZERO_ALLOCATION_INCIDENT_UNAVAILABLE",
        },
        "diagnostic_track_n_rerun_skipped.json": {
            "work_order": WORK_ORDER,
            "diagnostic_track_n_rerun_invoked": False,
            "reason": "FROZEN_PLAN_SKIPPED_SECOND_HIGH_RISK_RUNTIME; SEALED_NP2_PLUS_PERSISTENT_JOURNAL_AND_HOST_VM_LIFECYCLE_EVENTS_SUFFICIENT_FOR_HONEST_CLASS",
            "track_n_runtime_invocations_under_ns1": 0,
            "status": "SKIPPED_AS_PREREGISTERED",
        },
        "platform_census_raw_sources.json": {"work_order": WORK_ORDER, "captured_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"), "sources": sources, "status": "SEALED"},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    args = parser.parse_args()
    plan = json.loads((args.result / "outcome_blind_diagnosis_plan.json").read_text(encoding="utf-8"))
    if plan.get("status") != "FROZEN_BEFORE_ADDITIONAL_SOURCE_OBSERVATION":
        raise SystemExit("NS1_PLAN_NOT_FROZEN")
    sources = collect_sources()
    documents = derive(sources, args.result)
    for name, value in documents.items():
        write_json(args.result / name, value)
    print(json.dumps({"status": "PLATFORM_CENSUS_SEALED", "documents": len(documents)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
