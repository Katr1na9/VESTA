from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ns2-wsl-platform-stabilization-branch-b-v0.1"
EXPECTED_CONFIG = "[wsl2]\nmemory=24GB\nswap=8GB\nvmIdleTimeout=2147483647\nguiApplications=false\n"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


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
    return {"argv": argv, "exit_code": completed.returncode, "stdout": decode_stream(completed.stdout), "stderr": decode_stream(completed.stderr)}


def wsl(*argv: str) -> dict[str, Any]:
    return run(["wsl.exe", "-d", "Ubuntu-22.04", "--", *argv])


def boot_id() -> str:
    record = wsl("cat", "/proc/sys/kernel/random/boot_id")
    if record["exit_code"] != 0:
        raise RuntimeError("BOOT_ID_QUERY_FAILED")
    return record["stdout"].strip()


def wait_postgres() -> dict[str, Any]:
    attempts = []
    for _ in range(15):
        record = wsl("pg_isready")
        attempts.append({"exit_code": record["exit_code"], "stdout": record["stdout"]})
        if record["exit_code"] == 0 and "accepting connections" in record["stdout"]:
            return {"ready": True, "attempts": attempts}
        time.sleep(1)
    return {"ready": False, "attempts": attempts}


def execute(result: Path, wslconfig: Path) -> dict[str, Any]:
    plan = json.loads((result / "stability_smoke_plan_freeze.json").read_text(encoding="utf-8"))
    if plan.get("status") != "FROZEN_BEFORE_SMOKE_OUTCOME" or plan.get("official_track_n_allowed") is not False:
        raise RuntimeError("SMOKE_PLAN_NOT_FROZEN")
    if wslconfig.read_text(encoding="ascii") != EXPECTED_CONFIG:
        raise RuntimeError("POST_APPLY_CONFIG_DRIFT_BEFORE_SMOKE")
    cycles = []
    for index in range(1, 3):
        shutdown = run(["wsl.exe", "--shutdown"])
        start = wsl("true")
        current_boot = boot_id()
        journal = wsl("systemctl", "is-active", "systemd-journald")
        postgres = wait_postgres()
        cycles.append({
            "cycle": index,
            "shutdown_exit_code": shutdown["exit_code"],
            "start_exit_code": start["exit_code"],
            "boot_id": current_boot,
            "journal_active": journal["exit_code"] == 0 and journal["stdout"].strip() == "active",
            "postgres_ready": postgres["ready"],
            "postgres_attempt_count": len(postgres["attempts"]),
        })
        if any([shutdown["exit_code"] != 0, start["exit_code"] != 0, not cycles[-1]["journal_active"], not postgres["ready"]]):
            raise RuntimeError(f"RESTART_CYCLE_{index}_FAILED")
    idle_boot_before = boot_id()
    idle_started = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    for elapsed in range(15, 76, 15):
        time.sleep(15)
        print(json.dumps({"smoke": "IDLE_HOLD", "elapsed_seconds": elapsed}, sort_keys=True), flush=True)
    idle_boot_after = boot_id()
    idle_ended = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    torch = wsl("/opt/vesta-orthrus-py39/bin/python", "-c", "import json,torch; print(json.dumps({'cuda_available':torch.cuda.is_available(),'device_count':torch.cuda.device_count()},sort_keys=True))")
    torch_health = json.loads(torch["stdout"].strip().splitlines()[-1]) if torch["exit_code"] == 0 and torch["stdout"].strip() else {}
    postgres = wait_postgres()
    counts = wsl("sudo", "-u", "postgres", "psql", "-d", "cadets_e3", "-Atc", "select 'event_table',count(*) from event_table union all select 'file_node_table',count(*) from file_node_table union all select 'netflow_node_table',count(*) from netflow_node_table union all select 'subject_node_table',count(*) from subject_node_table order by 1")
    meminfo = wsl("sh", "-lc", "grep -E '^(MemTotal|SwapTotal):' /proc/meminfo")
    journal_file = wsl("sudo", "cat", "/etc/systemd/journald.conf.d/90-vesta-ns2-persistence.conf")
    unique_boots = len({row["boot_id"] for row in cycles}) == 2
    idle_same = idle_boot_before == idle_boot_after
    counts_ok = all(token in counts["stdout"] for token in ["event_table|36484667", "file_node_table|316878", "netflow_node_table|2143601", "subject_node_table|224146"])
    passed = (
        all(row["journal_active"] and row["postgres_ready"] for row in cycles)
        and unique_boots
        and idle_same
        and torch_health.get("cuda_available") is True
        and postgres["ready"]
        and counts_ok
        and journal_file["stdout"] == "[Journal]\nStorage=persistent\n"
    )
    return {
        "work_order": WORK_ORDER,
        "smoke_profile": "TWO_RESTART_CYCLES_PLUS_75_SECOND_IDLE_HOLD_NO_LOAD",
        "restart_cycles": cycles,
        "restart_boot_ids_distinct": unique_boots,
        "idle_hold": {
            "duration_seconds": 75,
            "started_utc": idle_started,
            "ended_utc": idle_ended,
            "boot_id_before": idle_boot_before,
            "boot_id_after": idle_boot_after,
            "same_boot_after_hold": idle_same,
        },
        "final_cuda_healthy": torch_health.get("cuda_available") is True,
        "final_postgres_ready": postgres["ready"],
        "final_database_counts_match": counts_ok,
        "final_meminfo": meminfo["stdout"].splitlines(),
        "journal_dropin_match": journal_file["stdout"] == "[Journal]\nStorage=persistent\n",
        "official_track_n_survivability_invocations": 0,
        "track_o_invocations": 0,
        "evaluator_invocations": 0,
        "n_vs_o_executed": False,
        "claim_ceiling": "NARROW_PLATFORM_SMOKE_ONLY_NOT_TRACK_N_SURVIVABILITY",
        "status": "PASS" if passed else "FAIL",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--wslconfig", type=Path)
    parser.add_argument("--freeze-only", action="store_true")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.freeze_only == args.execute:
        raise SystemExit("SELECT_EXACTLY_ONE_MODE")
    if args.freeze_only:
        plan = {
            "work_order": WORK_ORDER,
            "frozen_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "profile": "TWO_RESTART_CYCLES_PLUS_75_SECOND_IDLE_HOLD_NO_LOAD",
            "restart_cycles": 2,
            "idle_hold_seconds": 75,
            "non_orthrus_gpu_or_cpu_load": False,
            "official_track_n_allowed": False,
            "track_o_allowed": False,
            "success_rule": "BOTH_RESTARTS_HEALTHY_AND_BOOT_PERSISTS_OVER_IDLE_HOLD_AND_GPU_POSTGRES_JOURNAL_HEALTHY",
            "results_observed_before_freeze": False,
            "status": "FROZEN_BEFORE_SMOKE_OUTCOME",
        }
        write_json(args.result / "stability_smoke_plan_freeze.json", plan)
        print(json.dumps({"status": plan["status"]}, sort_keys=True))
        return 0
    if args.wslconfig is None:
        raise SystemExit("WSLCONFIG_REQUIRED")
    report = execute(args.result, args.wslconfig)
    write_json(args.result / "stability_smoke_report.json", report)
    print(json.dumps({"status": report["status"], "cycles": len(report["restart_cycles"]), "idle_same_boot": report["idle_hold"]["same_boot_after_hold"]}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
