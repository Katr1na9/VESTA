from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


PASS_GATE = "PASS_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_REAFFIRMATION_CONTRACT_FROZEN"
TARGET_MEMORY = 24 * 1024**3
TARGET_SWAP = 8 * 1024**3
MARGIN = 32 * 1024**2


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(result: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    def add(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})
    load = lambda name: json.loads((result / name).read_text(encoding="utf-8"))
    pins = load("entry_pin_validation.json")
    freeze = load("freeze_manifest.json")
    protocol = load("probe_protocol_freeze.json")
    history = load("np1_history_preservation_attestation.json")
    blind = load("outcome_blind_attestation.json")
    config = load("wslconfig_content_attestation.json")
    table = load("memtotal_vs_requested_probe_table.json")
    stability = load("delta_stability_report.json")
    swap = load("swap_reaffirmation_table.json")
    boots = load("boot_id_and_restart_evidence.json")
    contract = load("resource_reaffirmation_contract_v0.2.json")
    fence = load("runtime_invocation_fence.json")
    nonclaims = load("nr1_non_claims.json")
    decision = load("vesta_pids_nr1_gate_decision.json")
    rows = table["rows"]
    mem = [int(row["memtotal_bytes"]) for row in rows]
    deltas = [TARGET_MEMORY - value for value in mem]
    raw = sorted((result / "probe_raw").glob("probe_*.json"))
    add("PINS", pins.get("status") == "MATCH" and pins.get("n_mismatch") == 0, pins.get("n_mismatch"))
    add("FREEZE_MANIFEST", freeze.get("status") == "SEALED" and all(sha256(result / row["path"]) == row["sha256"] for row in freeze["documents"]), freeze.get("status"))
    add("OUTCOME_BLIND", protocol.get("status") == "FROZEN_OUTCOME_BLIND" and blind.get("protocol_frozen_before_nr1_multi_restart_aggregation") is True, blind.get("status"))
    add("PROBE_COUNT_FROZEN", protocol.get("n_restart_probes") == 5, protocol.get("n_restart_probes"))
    add("MARGIN_FROZEN", protocol["contract_decision_procedure"].get("margin_bytes_each_side") == MARGIN, protocol["contract_decision_procedure"].get("margin_bytes_each_side"))
    add("CONFIG_EXACT", config.get("exact_expected_content") is True and config.get("requested_memory_bytes") == TARGET_MEMORY and config.get("requested_swap_bytes") == TARGET_SWAP, config.get("sha256"))
    add("RAW_PROBE_COUNT", len(raw) == 5, len(raw))
    add("TABLE_PROBE_COUNT", len(rows) == 5, len(rows))
    add("RAW_TABLE_REPLAY", all(json.loads(raw[i].read_text()) == rows[i] for i in range(5)), "five_rows")
    add("DISTINCT_BOOTS", len({row["boot_id"] for row in rows}) == 5 and boots.get("all_distinct") is True, boots.get("n_distinct_boot_ids"))
    add("CONFIG_STABLE", len({row["config_sha256_before"] for row in rows} | {row["config_sha256_after"] for row in rows}) == 1, "hash_set")
    add("NO_FORBIDDEN_PROCESS", not any(row["forbidden_orthrus_process_observed"] for row in rows), "all_false")
    add("SWAP_EXACT", all(row["swaptotal_bytes"] == TARGET_SWAP for row in rows) and swap.get("all_exact") is True, [row["swaptotal_bytes"] for row in rows])
    add("MEMTOTAL_MIN", stability.get("memtotal_min_bytes") == min(mem), min(mem))
    add("MEMTOTAL_MAX", stability.get("memtotal_max_bytes") == max(mem), max(mem))
    add("MEMTOTAL_RANGE", stability.get("memtotal_range_bytes") == max(mem) - min(mem), max(mem) - min(mem))
    add("DELTA_MIN", stability.get("delta_min_bytes") == min(deltas), min(deltas))
    add("DELTA_MAX", stability.get("delta_max_bytes") == max(deltas), max(deltas))
    add("BOUNDED_STABLE", stability.get("delta_stability_class") == "BOUNDED_STABLE" and 0 < max(mem) - min(mem) <= 64 * 1024**2, stability.get("delta_stability_class"))
    expected_lower = max(0, min(deltas) - MARGIN)
    expected_upper = max(deltas) + MARGIN
    add("CONTRACT_FROZEN", contract.get("frozen") is True and contract.get("contract_id") == "resource_reaffirmation_contract_v0.2", contract.get("status"))
    add("CONTRACT_DELTA_LOWER", contract.get("required_delta_lower_bytes_inclusive") == expected_lower, contract.get("required_delta_lower_bytes_inclusive"))
    add("CONTRACT_DELTA_UPPER", contract.get("required_delta_upper_bytes_inclusive") == expected_upper, contract.get("required_delta_upper_bytes_inclusive"))
    add("CONTRACT_MEMTOTAL_LOWER", contract.get("equivalent_memtotal_lower_bytes_inclusive") == TARGET_MEMORY - expected_upper, contract.get("equivalent_memtotal_lower_bytes_inclusive"))
    add("CONTRACT_MEMTOTAL_UPPER", contract.get("equivalent_memtotal_upper_bytes_inclusive") == TARGET_MEMORY - expected_lower, contract.get("equivalent_memtotal_upper_bytes_inclusive"))
    add("CONTRACT_PRE_RUNTIME", contract.get("requires_track_n_to_validate") is False and contract.get("auto_authorizes_track_n") is False, contract.get("requires_track_n_to_validate"))
    add("ZERO_RUNTIME", fence.get("n_track_n_runtime_invocations") == 0 and fence.get("n_track_o_runtime_invocations") == 0 and fence.get("n_evaluator_paired_runtime_invocations") == 0 and fence.get("n_vs_o_comparison_executed") is False, fence.get("status"))
    add("NO_RUNTIME_ARTIFACT", not (result / "track_n_arm").exists() and not (result / "track_o_arm").exists(), "absent")
    add("NP1_PRESERVED", history.get("np1_gate_rewritten") is False and history.get("np1_tolerance_amended") is False and decision.get("np1_preserved") is True, history.get("status"))
    add("NO_SUFFICIENCY", nonclaims.get("twenty_four_plus_eight_sufficiency_claimed") is False and nonclaims.get("twenty_four_plus_eight_insufficiency_claimed") is False, nonclaims.get("status"))
    add("PASS_GATE", decision.get("success_criterion") == "SUCCESS-A" and decision.get("vesta_pids_nr1_gate") == PASS_GATE, decision.get("vesta_pids_nr1_gate"))
    add("NO_SUPERIORITY", decision.get("superiority_authorized") is False, decision.get("superiority_authorized"))
    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {"n_checks": len(checks), "n_mismatch": mismatch, "checks": checks, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.result)
    (args.result / "independent_verifier_report.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "n_checks": report["n_checks"], "n_mismatch": report["n_mismatch"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
