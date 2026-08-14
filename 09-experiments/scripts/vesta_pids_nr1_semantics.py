from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-nr1-wsl-live-memory-ceiling-semantics-and-resource-reaffirmation-contract-v0.1"
PASS_GATE = "PASS_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_REAFFIRMATION_CONTRACT_FROZEN"
TARGET_MEMORY_BYTES = 24 * 1024**3
TARGET_SWAP_BYTES = 8 * 1024**3
N_RESTART_PROBES = 5
BOUNDED_STABLE_RANGE_BYTES = 64 * 1024**2
CONTRACT_MARGIN_BYTES = 32 * 1024**2
CONFIG_CONTENT = "[wsl2]\nmemory=24GB\nswap=8GB\n"

PINS: dict[str, tuple[str, str]] = {
    "NP1_REVIEW": (
        "08-writing/vesta-pids-np1-track-n-official-natural-runtime-resource-only-provisioning-experiment-review-packet-v0.1-20260811.md",
        "8f1e6edc3ad0c7cd8bb10b9619df633f6c4939e4bc08156cc5f6364c20cabfaa",
    ),
    "NP1_GATE": (
        "09-experiments/governance/gate2-vesta-pids-np1-track-n-official-natural-runtime-resource-only-provisioning-experiment-v0.1.json",
        "21ff80b0e1c51ef53ccfcb87734e750f5e6bcc3298575f5a5fab0676aa83d925",
    ),
    "NP1_SUMS": (
        "09-experiments/results/VESTA_PIDS_NP1_TRACK_N_OFFICIAL_NATURAL_RUNTIME_RESOURCE_ONLY_PROVISIONING_EXPERIMENT_v0.1/sha256sums.json",
        "b5eb0c4a05082fdbaf5f6a7de6c0b410248d7e60e697dcb2b2470e17ac4f31dd",
    ),
    "NP1_PLAN": (
        "09-experiments/results/VESTA_PIDS_NP1_TRACK_N_OFFICIAL_NATURAL_RUNTIME_RESOURCE_ONLY_PROVISIONING_EXPERIMENT_v0.1/provisioning_plan.json",
        "5d22d79662e8265a913b4f59568ebc3d3dc4c4af335231ff249a080e27865d13",
    ),
    "NP1_REAFFIRMATION": (
        "09-experiments/results/VESTA_PIDS_NP1_TRACK_N_OFFICIAL_NATURAL_RUNTIME_RESOURCE_ONLY_PROVISIONING_EXPERIMENT_v0.1/post_provisioning_capacity_reaffirmation.json",
        "33e57489d728465e616eef1f15a7b0009d5d90b907b8433a94fa1b4ce88626a2",
    ),
    "NC1_GATE": (
        "09-experiments/governance/gate2-vesta-pids-nc1-track-n-official-natural-runtime-capacity-survivability-qualification-v0.1.json",
        "d8c7d16141383a7db5a089f92022433df08b8dc26df33255c17d2ab17586090a",
    ),
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")


def wsl(*argv: str) -> subprocess.CompletedProcess[str]:
    return run(["wsl.exe", "-d", "Ubuntu-22.04", "--", *argv])


def parse_meminfo(text: str) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in text.replace("\x00", "").splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        fields = rest.strip().split()
        if fields and fields[0].isdigit():
            values[key] = int(fields[0]) * (1024 if len(fields) > 1 and fields[1].lower() == "kb" else 1)
    return values


def validate_pins(root: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = root / relative
        actual = sha256_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch, "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def freeze(root: Path, output: Path, config: Path) -> int:
    if output.exists():
        raise SystemExit("NR1_OUTPUT_ALREADY_EXISTS")
    output.mkdir(parents=True)
    pins = validate_pins(root)
    write_json(output / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("NR1_PIN_MISMATCH")
    config_bytes = config.read_bytes()
    normalized = config_bytes.decode("ascii").replace("\r\n", "\n")
    config_match = normalized == CONFIG_CONTENT
    config_attestation = {
        "work_order": WORK_ORDER,
        "path": str(config),
        "sha256": sha256_file(config),
        "content_ascii": normalized,
        "requested_memory_bytes": TARGET_MEMORY_BYTES,
        "requested_swap_bytes": TARGET_SWAP_BYTES,
        "exact_expected_content": config_match,
        "status": "MATCH" if config_match else "MISMATCH",
    }
    write_json(output / "wslconfig_content_attestation.json", config_attestation)
    if not config_match:
        raise SystemExit("NR1_WSLCONFIG_MISMATCH")
    protocol = {
        "work_order": WORK_ORDER,
        "frozen_utc": utc_now(),
        "target": "Ubuntu-22.04@HPC-Laptop",
        "requested_memory_bytes": TARGET_MEMORY_BYTES,
        "requested_swap_bytes": TARGET_SWAP_BYTES,
        "requested_setpoints": [{"memory_gib": 24, "swap_gib": 8}],
        "alternate_setpoints_used": False,
        "n_restart_probes": N_RESTART_PROBES,
        "restart_method": "WSL_SHUTDOWN_THEN_UBUNTU_2204_TRUE",
        "minimum_wait_after_shutdown_seconds": 3,
        "required_observables": ["WSLCONFIG_BYTES", "BOOT_ID", "MEMTOTAL", "SWAPTOTAL", "MEMAVAILABLE", "COMMITLIMIT"],
        "stability_decision_procedure": {
            "complete_requires": "FIVE_DISTINCT_BOOT_IDS_AND_FIVE_VALID_MEMTOTAL_SWAP_OBSERVATIONS",
            "STABLE": "MEMTOTAL_RANGE_BYTES_EQUALS_ZERO",
            "BOUNDED_STABLE": f"ZERO_LT_MEMTOTAL_RANGE_BYTES_LE_{BOUNDED_STABLE_RANGE_BYTES}",
            "UNSTABLE": f"MEMTOTAL_RANGE_BYTES_GT_{BOUNDED_STABLE_RANGE_BYTES}",
            "INCONCLUSIVE": "ANY_REQUIRED_PROBE_MISSING_OR_BOOT_ID_NOT_DISTINCT_OR_SWAP_NOT_EXACT",
        },
        "contract_decision_procedure": {
            "freeze_contract_only_if": ["STABLE_OR_BOUNDED_STABLE", "ALL_CONFIG_HASHES_MATCH", "ALL_SWAPTOTAL_EXACT", "ALL_BOOT_IDS_DISTINCT", "ZERO_FORBIDDEN_RUNTIME_INVOCATIONS"],
            "delta_definition": "REQUESTED_MEMORY_BYTES_MINUS_MEMTOTAL_BYTES",
            "numeric_band_rule": f"[MAX(0,OBSERVED_DELTA_MIN-{CONTRACT_MARGIN_BYTES}),OBSERVED_DELTA_MAX+{CONTRACT_MARGIN_BYTES}]",
            "margin_bytes_each_side": CONTRACT_MARGIN_BYTES,
            "rule_fixed_before_probe_results": True,
            "requires_orthrus_runtime": False,
        },
        "track_n_runtime_invocations_authorized": 0,
        "track_o_runtime_invocations_authorized": 0,
        "paired_evaluator_invocations_authorized": 0,
        "status": "FROZEN_OUTCOME_BLIND",
    }
    write_json(output / "probe_protocol_freeze.json", protocol)
    write_json(output / "np1_history_preservation_attestation.json", {"work_order": WORK_ORDER, "np1_gate": "BLOCKED_PROVISIONING_NOT_REAFFIRMED", "np1_observed_memtotal_bytes": 25198997504, "np1_memory_tolerance_bytes": 268435456, "np1_gate_rewritten": False, "np1_tolerance_amended": False, "nr1_is_new_pre_runtime_contract_study": True, "status": "PRESERVED"})
    write_json(output / "outcome_blind_attestation.json", {"work_order": WORK_ORDER, "protocol_frozen_before_nr1_multi_restart_aggregation": True, "numeric_classification_thresholds_frozen": True, "contract_band_formula_frozen": True, "orthrus_outcome_observed": False, "track_n_runtime_invocations": 0, "status": "PASS"})
    names = ["entry_pin_validation.json", "wslconfig_content_attestation.json", "probe_protocol_freeze.json", "np1_history_preservation_attestation.json", "outcome_blind_attestation.json"]
    write_json(output / "freeze_manifest.json", {"work_order": WORK_ORDER, "documents": [{"path": name, "sha256": sha256_file(output / name)} for name in names], "status": "SEALED"})
    print(json.dumps({"status": "PASS_NR1_FREEZE", "n_restart_probes": N_RESTART_PROBES}, sort_keys=True))
    return 0


def host_free_memory() -> int | None:
    probe = run(["powershell.exe", "-NoProfile", "-Command", "[int64](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"])
    try:
        return int(probe.stdout.strip()) * 1024 if probe.returncode == 0 else None
    except ValueError:
        return None


def probe(output: Path, config: Path) -> int:
    protocol = json.loads((output / "probe_protocol_freeze.json").read_text(encoding="utf-8"))
    manifest = json.loads((output / "freeze_manifest.json").read_text(encoding="utf-8"))
    if protocol.get("status") != "FROZEN_OUTCOME_BLIND" or manifest.get("status") != "SEALED":
        raise SystemExit("NR1_FREEZE_NOT_SEALED")
    raw = output / "probe_raw"
    raw.mkdir()
    rows = []
    for index in range(1, N_RESTART_PROBES + 1):
        config_sha_before = sha256_file(config)
        shutdown = run(["wsl.exe", "--shutdown"])
        time.sleep(3)
        startup = wsl("true")
        boot = wsl("cat", "/proc/sys/kernel/random/boot_id")
        mem = wsl("cat", "/proc/meminfo")
        forbidden = wsl("pgrep", "-af", "src/orthrus.py")
        info = parse_meminfo(mem.stdout)
        row = {
            "probe_index": index,
            "observed_utc": utc_now(),
            "config_sha256_before": config_sha_before,
            "config_sha256_after": sha256_file(config),
            "shutdown_exit_code": shutdown.returncode,
            "startup_exit_code": startup.returncode,
            "boot_id": boot.stdout.replace("\x00", "").strip(),
            "memtotal_bytes": info.get("MemTotal"),
            "memavailable_bytes": info.get("MemAvailable"),
            "swaptotal_bytes": info.get("SwapTotal"),
            "swapfree_bytes": info.get("SwapFree"),
            "commitlimit_bytes": info.get("CommitLimit"),
            "requested_memory_bytes": TARGET_MEMORY_BYTES,
            "delta_requested_minus_memtotal_bytes": TARGET_MEMORY_BYTES - int(info["MemTotal"]) if "MemTotal" in info else None,
            "host_free_physical_bytes_auxiliary": host_free_memory(),
            "forbidden_orthrus_process_observed": forbidden.returncode == 0 and bool(forbidden.stdout.replace("\x00", "").strip()),
        }
        write_json(raw / f"probe_{index:02d}.json", row)
        rows.append(row)
        print(json.dumps({"probe": index, "boot_id": row["boot_id"], "memtotal_bytes": row["memtotal_bytes"], "swap_bytes": row["swaptotal_bytes"]}, sort_keys=True), flush=True)
    write_json(output / "memtotal_vs_requested_probe_table.json", {"work_order": WORK_ORDER, "requested_memory_bytes": TARGET_MEMORY_BYTES, "n_probes": len(rows), "rows": rows, "status": "SEALED"})
    print(json.dumps({"status": "PROBES_SEALED", "n": len(rows)}, sort_keys=True))
    return 0


def finalize(output: Path) -> int:
    protocol = json.loads((output / "probe_protocol_freeze.json").read_text())
    table = json.loads((output / "memtotal_vs_requested_probe_table.json").read_text())
    rows = table["rows"]
    memtotals = [int(row["memtotal_bytes"]) for row in rows if row.get("memtotal_bytes") is not None]
    deltas = [int(row["delta_requested_minus_memtotal_bytes"]) for row in rows if row.get("delta_requested_minus_memtotal_bytes") is not None]
    boots = [row.get("boot_id") for row in rows]
    config_hashes = {row.get("config_sha256_before") for row in rows} | {row.get("config_sha256_after") for row in rows}
    complete = len(rows) == N_RESTART_PROBES and len(memtotals) == N_RESTART_PROBES and len(set(boots)) == N_RESTART_PROBES and all(row.get("swaptotal_bytes") == TARGET_SWAP_BYTES for row in rows) and len(config_hashes) == 1 and not any(row.get("forbidden_orthrus_process_observed") for row in rows)
    observed_range = max(memtotals) - min(memtotals) if memtotals else None
    if not complete:
        stability = "INCONCLUSIVE"
    elif observed_range == 0:
        stability = "STABLE"
    elif observed_range <= BOUNDED_STABLE_RANGE_BYTES:
        stability = "BOUNDED_STABLE"
    else:
        stability = "UNSTABLE"
    freeze_contract = stability in {"STABLE", "BOUNDED_STABLE"} and complete
    delta_lower = max(0, min(deltas) - CONTRACT_MARGIN_BYTES) if freeze_contract else None
    delta_upper = max(deltas) + CONTRACT_MARGIN_BYTES if freeze_contract else None
    gate = PASS_GATE if freeze_contract else "BLOCKED_MEMTOTAL_DELTA_UNSTABLE_OR_NONREPEATABLE"
    write_json(output / "delta_stability_report.json", {"work_order": WORK_ORDER, "n_probes": len(rows), "memtotal_min_bytes": min(memtotals), "memtotal_max_bytes": max(memtotals), "memtotal_range_bytes": observed_range, "delta_min_bytes": min(deltas), "delta_max_bytes": max(deltas), "delta_mean_bytes": statistics.mean(deltas), "delta_population_stddev_bytes": statistics.pstdev(deltas), "bounded_stable_limit_bytes": BOUNDED_STABLE_RANGE_BYTES, "delta_stability_class": stability, "complete": complete, "status": "SEALED"})
    write_json(output / "swap_reaffirmation_table.json", {"work_order": WORK_ORDER, "requested_swap_bytes": TARGET_SWAP_BYTES, "rows": [{"probe_index": row["probe_index"], "swaptotal_bytes": row["swaptotal_bytes"], "exact_match": row["swaptotal_bytes"] == TARGET_SWAP_BYTES} for row in rows], "all_exact": all(row["swaptotal_bytes"] == TARGET_SWAP_BYTES for row in rows), "status": "MATCH" if all(row["swaptotal_bytes"] == TARGET_SWAP_BYTES for row in rows) else "MISMATCH"})
    write_json(output / "boot_id_and_restart_evidence.json", {"work_order": WORK_ORDER, "boot_ids": boots, "n_distinct_boot_ids": len(set(boots)), "all_distinct": len(set(boots)) == len(boots), "status": "PASS" if len(set(boots)) == N_RESTART_PROBES else "FAIL"})
    write_json(output / "optional_auxiliary_signals.json", {"work_order": WORK_ORDER, "claim_role": "AUXILIARY_ONLY_NOT_CONTRACT_OBLIGATIONS", "rows": [{k: row.get(k) for k in ["probe_index", "memavailable_bytes", "commitlimit_bytes", "host_free_physical_bytes_auxiliary"]} for row in rows], "status": "SEALED"})
    write_json(output / "wsl_live_memory_ceiling_semantics_report.json", {"work_order": WORK_ORDER, "requested_memory_bytes": TARGET_MEMORY_BYTES, "observed_memtotal_min_bytes": min(memtotals), "observed_memtotal_max_bytes": max(memtotals), "observed_delta_min_bytes": min(deltas), "observed_delta_max_bytes": max(deltas), "interpretation": "WSLCONFIG_MEMORY_IS_A_VM_CEILING_WHILE_LINUX_MEMTOTAL_EXCLUDES_A_STABLE_OR_BOUNDED_PLATFORM_RESERVATION" if freeze_contract else "MAPPING_NOT_STABLE_ENOUGH_TO_CHARACTERIZE", "delta_stability_class": stability, "does_not_measure_orthrus_sufficiency": True, "status": "CHARACTERIZED" if freeze_contract else "INCONCLUSIVE"})
    contract = {
        "work_order": WORK_ORDER,
        "contract_id": "resource_reaffirmation_contract_v0.2" if freeze_contract else "none",
        "frozen": freeze_contract,
        "applicable_target": "Ubuntu-22.04@HPC-Laptop",
        "required_wslconfig_content_ascii": CONFIG_CONTENT if freeze_contract else None,
        "requested_memory_bytes": TARGET_MEMORY_BYTES,
        "requested_swap_bytes": TARGET_SWAP_BYTES,
        "required_restart_probe_count": 1,
        "required_live_swap_rule": "SWAPTOTAL_BYTES_EQUALS_8589934592" if freeze_contract else None,
        "required_delta_lower_bytes_inclusive": delta_lower,
        "required_delta_upper_bytes_inclusive": delta_upper,
        "equivalent_memtotal_lower_bytes_inclusive": TARGET_MEMORY_BYTES - delta_upper if freeze_contract else None,
        "equivalent_memtotal_upper_bytes_inclusive": TARGET_MEMORY_BYTES - delta_lower if freeze_contract else None,
        "derivation": f"FIVE_NR1_RESTART_PROBES_PLUS_PREDECLARED_{CONTRACT_MARGIN_BYTES}_BYTE_TWO_SIDED_MARGIN" if freeze_contract else None,
        "requires_track_n_to_validate": False,
        "auto_authorizes_track_n": False,
        "status": "FROZEN" if freeze_contract else "NOT_FROZEN",
    }
    write_json(output / "resource_reaffirmation_contract_v0.2.json", contract)
    write_json(output / "contract_applicability_fence.json", {"work_order": WORK_ORDER, "contract_id": contract["contract_id"], "later_np_retry_only": True, "requires_separate_owner_work_order_for_track_n": True, "track_n_authorized_here": False, "n_vs_o_authorized": False, "sufficiency_claim_authorized": False, "np1_history_rewrite_authorized": False, "status": "PASS"})
    write_json(output / "nr1_non_claims.json", {"work_order": WORK_ORDER, "twenty_four_plus_eight_sufficiency_claimed": False, "twenty_four_plus_eight_insufficiency_claimed": False, "track_n_survivability_claimed": False, "np1_gate_rewritten": False, "np1_tolerance_amended": False, "nv2_completed": False, "superiority_authorized": False, "status": "PRESERVED"})
    write_json(output / "runtime_invocation_fence.json", {"work_order": WORK_ORDER, "n_track_n_runtime_invocations": 0, "n_track_o_runtime_invocations": 0, "n_evaluator_paired_runtime_invocations": 0, "n_vs_o_comparison_executed": False, "status": "PASS_ZERO_RUNTIME"})
    decision = {"schema_version": "vesta-pids-nr1-gate-decision-v0.1", "work_order": WORK_ORDER, "success_criterion": "SUCCESS-A" if freeze_contract else "SUCCESS-B", "vesta_pids_nr1_gate": gate, "np1_preserved": True, "requested_wsl_memory_gib": 24, "requested_wsl_swap_gib": 8, "n_restart_probes_at_24gib": len(rows), "observed_memtotal_min_bytes": min(memtotals), "observed_memtotal_max_bytes": max(memtotals), "observed_memtotal_delta_from_24gib_min_bytes": min(deltas), "observed_memtotal_delta_from_24gib_max_bytes": max(deltas), "delta_stability_class": stability, "resource_reaffirmation_contract_frozen": freeze_contract, "contract_id": contract["contract_id"], "contract_requires_track_n_to_validate": False, "n_track_n_runtime_invocations": 0, "n_track_o_runtime_invocations": 0, "n_evaluator_paired_runtime_invocations": 0, "n_vs_o_comparison_executed": False, "twenty_four_plus_eight_sufficiency_claimed": False, "superiority_authorized": False, "nc1_preserved": True, "nv2_r2_preserved": True, "ne3_preserved": True, "nb1_preserved": True, "to1_preserved": True, "ei1_requestable": False, "hi4f_t_r3_requestable": False, "track_f_changed": False, "c2_preserved": True, "git": "no stage/commit/push/PR"}
    write_json(output / "vesta_pids_nr1_gate_decision.json", decision)
    write_json(output / "stage_gate_report.json", {"work_order": WORK_ORDER, "gates": [{"gate": "NR1-G0", "status": "PASS"}, {"gate": "NR1-G1", "status": "PASS"}, {"gate": "NR1-G2", "status": "PASS" if complete else "FAIL"}, {"gate": "NR1-G3", "status": stability}, {"gate": "NR1-G4", "status": "PASS_CONTRACT_FROZEN" if freeze_contract else "BLOCKED"}, {"gate": "NR1-G5", "status": "PASS_ZERO_RUNTIME"}, {"gate": "NR1-G6", "status": "PASS_NONCLAIMS"}, {"gate": "NR1-G7", "status": decision["success_criterion"]}], "status": decision["success_criterion"]})
    print(json.dumps({"gate": gate, "stability": stability, "contract_frozen": freeze_contract, "delta_lower": delta_lower, "delta_upper": delta_upper}, sort_keys=True))
    return 0 if freeze_contract else 2


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="phase", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("--root", type=Path, required=True)
    f.add_argument("--output", type=Path, required=True)
    f.add_argument("--config", type=Path, required=True)
    p = sub.add_parser("probe")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--config", type=Path, required=True)
    z = sub.add_parser("finalize")
    z.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.phase == "freeze":
        return freeze(args.root.resolve(), args.output.resolve(), args.config.resolve())
    if args.phase == "probe":
        return probe(args.output.resolve(), args.config.resolve())
    return finalize(args.output.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
