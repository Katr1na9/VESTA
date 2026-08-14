from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


EXPECTED_COMMAND_SHA = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
EXPECTED_GATE = "BLOCKED_PROVISIONING_NOT_REAFFIRMED"


def verify(result: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    load = lambda name: json.loads((result / name).read_text(encoding="utf-8"))
    pins = load("entry_pin_validation.json")
    command = load("command_identity_attestation.json")
    unit = load("unit_identity_attestation.json")
    plan = load("provisioning_plan.json")
    app = load("provisioning_application_report.json")
    reaffirm = load("post_provisioning_capacity_reaffirmation.json")
    cache = load("runtime_state_reset_report.json")
    fence = load("runtime_invocation_fence.json")
    decision = load("vesta_pids_np1_gate_decision.json")
    check("PINS", pins.get("status") == "MATCH" and pins.get("n_mismatch") == 0, pins.get("n_mismatch"))
    check("COMMAND_SHA", command.get("official_command_sha256") == EXPECTED_COMMAND_SHA, command.get("official_command_sha256"))
    check("COMMAND_BYTE_IDENTICAL", command.get("byte_identical") is True, command.get("byte_identical"))
    check("NB1_UNIT", unit.get("nb1_unit_unchanged") is True, unit.get("status"))
    check("PLAN_24_GIB", plan.get("target_wsl_memory_bytes") == 24 * 1024**3, plan.get("target_wsl_memory_bytes"))
    check("PLAN_8_GIB", plan.get("target_wsl_swap_bytes") == 8 * 1024**3, plan.get("target_wsl_swap_bytes"))
    check("NO_PRECLAIM", plan.get("deterministic_sufficiency_claimed_before_run") is False, plan.get("deterministic_sufficiency_claimed_before_run"))
    check("CONFIG_APPLIED", app.get("status") == "PASS" and app.get("allowed_resource_surface_only") is True, app.get("status"))
    check("BOOT_CHANGED", app.get("restart_evidenced_by_boot_id_change") is True, app.get("restart_evidenced_by_boot_id_change"))
    check("SWAP_MATCH", reaffirm.get("swap_match") is True, reaffirm.get("observed_swap_bytes"))
    check("MEMORY_MISMATCH", reaffirm.get("memory_match") is False, reaffirm.get("observed_memory_bytes"))
    check("NOT_REAFFIRMED", reaffirm.get("provisioning_reaffirmed") is False, reaffirm.get("status"))
    check("CACHE_PRESERVED", cache.get("status") == "PASS" and cache.get("files_deleted") == 0, cache.get("files_in_archive_after"))
    check("NO_TRACK_N", fence.get("track_n_runtime_invocations") == 0 and not (result / "track_n_arm").exists(), fence.get("track_n_runtime_invocations"))
    check("NO_TRACK_O", fence.get("track_o_runtime_invocations") == 0, fence.get("track_o_runtime_invocations"))
    check("NO_EVALUATOR", fence.get("paired_evaluator_runtime_invocations") == 0, fence.get("paired_evaluator_runtime_invocations"))
    check("NO_COMPARISON", fence.get("n_vs_o_comparison_executed") is False, fence.get("n_vs_o_comparison_executed"))
    check("SUCCESS_B_GATE", decision.get("success_criterion") == "SUCCESS-B" and decision.get("vesta_pids_np1_gate") == EXPECTED_GATE, decision.get("vesta_pids_np1_gate"))
    check("NO_SUPERIORITY", decision.get("superiority_authorized") is False, decision.get("superiority_authorized"))
    check("HISTORY_PRESERVED", all(decision.get(k) is True for k in ["nv2_r2_preserved", "nc1_preserved", "ne3_preserved", "ne2_r2_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"]), "preservation_bits")
    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {"n_checks": len(checks), "n_mismatch": mismatch, "checks": checks, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", required=True, type=Path)
    args = parser.parse_args()
    report = verify(args.result)
    (args.result / "independent_verifier_report.json").write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
