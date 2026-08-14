from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


EXPECTED_GATE = "PASS_WSL_PLATFORM_STABILIZATION_BRANCH_B_APPLIED_AND_TRACK_N_RETRY_REQUESTABLE"
EXPECTED_CONFIG = "[wsl2]\nmemory=24GB\nswap=8GB\nvmIdleTimeout=2147483647\nguiApplications=false\n"


def load(root: Path, name: str) -> dict[str, Any]:
    return json.loads((root / name).read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root: Path, result: Path, wslconfig: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    entry = load(result, "entry_pin_validation.json")
    post_pins = load(result, "post_apply_pin_validation.json")
    manifest = load(result, "s0_freeze_manifest.json")
    outcome = load(result, "outcome_blind_attestation.json")
    selected = load(result, "selected_measure_set_freeze.json")
    successor = load(result, "resource_contract_successor_preapply_freeze.json")
    contract = load(result, "resource_reaffirmation_contract_v0.3.json")
    before = load(result, "before_platform_state.json")
    after = load(result, "after_platform_state.json")
    application = load(result, "platform_stabilization_application_report.json")
    rollback = load(result, "rollback_report.json")
    reaffirm = load(result, "post_stabilization_platform_reaffirmation.json")
    initial_contract = load(result, "resource_contract_v0_3_reaffirmation_result.json")
    smoke_plan = load(result, "stability_smoke_plan_freeze.json")
    smoke = load(result, "stability_smoke_report.json")
    smoke_contract = load(result, "post_smoke_resource_contract_reaffirmation.json")
    delta = load(result, "measure_application_delta_report.json")
    science = load(result, "scientific_surface_non_mutation_report.json")
    requestability = load(result, "track_n_survivability_retry_requestability.json")
    nonclaims = load(result, "ns2_non_claims.json")
    branch_a = load(result, "branch_a_not_executed_attestation.json")
    fence = load(result, "runtime_invocation_fence.json")
    decision = load(result, "vesta_pids_ns2_gate_decision.json")

    manifest_match = all(
        (result / row["path"]).is_file() and sha256_file(result / row["path"]) == row["sha256"]
        for row in manifest["documents"]
    )
    selected_ids = [row["measure_id"] for row in selected["selected_measures"]]
    before_config = before["wslconfig"]["content_ascii"]
    after_config = after["wslconfig"]["content_ascii"]
    current_config = wslconfig.read_text(encoding="ascii")
    measure_effects = {row["measure_id"]: row["effect"] for row in delta["measures"]}
    scripts = [
        root / "09-experiments/scripts/vesta_pids_ns2_apply_platform_stabilization.py",
        root / "09-experiments/scripts/vesta_pids_ns2_stability_smoke.py",
    ]
    runtime_sources = "\n".join(path.read_text(encoding="utf-8") for path in scripts)

    check("ENTRY_PINS_8_OF_8", entry.get("status") == "MATCH" and entry.get("n_pins") == 8 and entry.get("n_mismatch") == 0, [entry.get("n_pins"), entry.get("n_mismatch")])
    check("POST_APPLY_PINS_8_OF_8", post_pins.get("status") == "MATCH" and post_pins.get("n_pins") == 8 and post_pins.get("n_mismatch") == 0, [post_pins.get("n_pins"), post_pins.get("n_mismatch")])
    check("S0_FREEZE_MANIFEST", manifest.get("status") == "SEALED_BEFORE_PLATFORM_CONFIGURATION_OBSERVATION" and manifest_match, manifest_match)
    check("OUTCOME_BLIND_FREEZE", outcome.get("current_wslconfig_observed_before_freeze") is False and outcome.get("platform_apply_outcome_observed_before_freeze") is False, outcome.get("status"))
    check("EXACT_FROZEN_MEASURE_SET", selected.get("status") == "FROZEN" and selected_ids == ["NS2-M1-WSL-IDLE-LONG", "NS2-M2-WSL-GUI-OFF", "NS2-M3-HOST-AC-NOSLEEP", "NS2-M4-JOURNAL-PERSIST"], selected_ids)
    check("V03_FROZEN_BEFORE_APPLY", successor.get("successor_frozen_before_apply") is True and contract.get("frozen_before_platform_apply") is True and successor.get("successor_contract_sha256") == sha256_file(result / "resource_reaffirmation_contract_v0.3.json"), successor.get("successor_contract_sha256"))
    check("BEFORE_V02_EXACT", before_config == "[wsl2]\nmemory=24GB\nswap=8GB\n", before_config)
    check("AFTER_V03_EXACT", after_config == EXPECTED_CONFIG and current_config == EXPECTED_CONFIG and contract.get("required_wslconfig_content_ascii") == EXPECTED_CONFIG, current_config)
    check("NO_MEMORY_SWAP_CAPACITY_CHANGE", "memory=24GB" in before_config and "memory=24GB" in after_config and "swap=8GB" in before_config and "swap=8GB" in after_config and branch_a.get("branch_a_memory_swap_increase_applied") is False, branch_a.get("status"))
    check("ONLY_FROZEN_MEASURES_APPLIED", application.get("status") == "PASS" and application.get("only_frozen_measures_applied") is True and application.get("applied_measure_count") == 4, application.get("status"))
    check("M3_ALREADY_COMPLIANT_HONEST", measure_effects.get("NS2-M3-HOST-AC-NOSLEEP") == "ENFORCED_ALREADY_COMPLIANT" and before["power"]["standby"]["ac_seconds"] == 0 and before["power"]["hibernate"]["ac_seconds"] == 0, measure_effects.get("NS2-M3-HOST-AC-NOSLEEP"))
    check("POWER_AC_ZERO_AFTER", after["power"]["standby"]["ac_seconds"] == 0 and after["power"]["hibernate"]["ac_seconds"] == 0, [after["power"]["standby"]["ac_seconds"], after["power"]["hibernate"]["ac_seconds"]])
    check("JOURNAL_PERSISTENCE", reaffirm.get("journal_persistence_applied") is True and after["journal"]["service_active"] is True and after["journal"]["persistent_directory_exists"] is True, reaffirm.get("journal_persistence_applied"))
    check("ROLLBACK_NOT_INVOKED", rollback.get("invoked") is False and rollback.get("status") == "NOT_NEEDED", rollback.get("status"))
    check("INITIAL_V03_REAFFIRMATION", initial_contract.get("contract_reaffirmed") is True and initial_contract.get("memory_or_swap_capacity_increased") is False, initial_contract.get("status"))
    check("PLATFORM_REAFFIRMED", reaffirm.get("platform_reaffirmed") is True and reaffirm.get("gpu_cuda_compute_healthy") is True and reaffirm.get("postgres_healthy_and_counts_unchanged") is True, reaffirm.get("status"))
    check("SMOKE_FROZEN", smoke_plan.get("results_observed_before_freeze") is False and smoke_plan.get("official_track_n_allowed") is False, smoke_plan.get("status"))
    check("TWO_RESTARTS_PASS", smoke.get("status") == "PASS" and len(smoke.get("restart_cycles", [])) == 2 and smoke.get("restart_boot_ids_distinct") is True and all(row["journal_active"] and row["postgres_ready"] for row in smoke["restart_cycles"]), len(smoke.get("restart_cycles", [])))
    check("IDLE_HOLD_SAME_BOOT", smoke["idle_hold"]["duration_seconds"] == 75 and smoke["idle_hold"]["same_boot_after_hold"] is True, smoke["idle_hold"])
    check("FINAL_GPU_POSTGRES_COUNTS", smoke.get("final_cuda_healthy") is True and smoke.get("final_postgres_ready") is True and smoke.get("final_database_counts_match") is True, [smoke.get("final_cuda_healthy"), smoke.get("final_postgres_ready"), smoke.get("final_database_counts_match")])
    check("POST_SMOKE_V03", smoke_contract.get("contract_reaffirmed") is True and smoke_contract.get("memory_or_swap_capacity_increased") is False, smoke_contract.get("status"))
    check("SCIENTIFIC_SURFACE_UNCHANGED", science.get("scientific_surface_unchanged") is True and science.get("official_command_pin_match_after_apply") is True and science.get("orthrus_code_weights_hyperparameters_command_changed") is False, science.get("status"))
    check("NO_OFFICIAL_RUNTIME_SOURCE", "src/orthrus.py" not in runtime_sources and "PYTHONHASHSEED=0 python" not in runtime_sources, "runtime_script_static_scan")
    check("ZERO_FORBIDDEN_RUNTIME", fence.get("official_track_n_survivability_invocations") == 0 and fence.get("track_o_runtime_invocations") == 0 and fence.get("paired_evaluator_runtime_invocations") == 0 and fence.get("n_vs_o_comparison_executed") is False, fence)
    check("REQUESTABLE_NOT_SURVIVAL", requestability.get("status") == "REQUESTABLE" and requestability.get("requestable") is True and requestability.get("official_track_n_executed_by_ns2") is False and requestability.get("does_not_establish_track_n_survivability") is True, requestability.get("status"))
    check("NO_CLAIM_UPLIFT", nonclaims.get("track_n_survivability_claimed") is False and nonclaims.get("wsl_stable_forever_claimed") is False and nonclaims.get("unique_root_cause_claimed_solved") is False and nonclaims.get("superiority_authorized") is False, nonclaims.get("status"))
    check("SUCCESS_A_GATE", decision.get("success_criterion") == "SUCCESS-A" and decision.get("vesta_pids_ns2_gate") == EXPECTED_GATE and decision.get("track_n_survivability_retry_requestable") is True, [decision.get("success_criterion"), decision.get("vesta_pids_ns2_gate")])
    check("HISTORY_PRESERVED", all(decision.get(key) is True for key in ["ns1_preserved", "np2_preserved", "nr1_preserved", "np1_preserved", "nc1_preserved", "nv2_r2_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"]), "preservation_bits")

    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {
        "schema_version": "vesta-pids-ns2-independent-verifier-v0.1",
        "n_checks": len(checks),
        "n_match": len(checks) - mismatch,
        "n_mismatch": mismatch,
        "checks": checks,
        "generator_imported": False,
        "official_track_n_or_track_o_invoked_by_verifier": False,
        "status": "MATCH" if mismatch == 0 else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--wslconfig", required=True, type=Path)
    args = parser.parse_args()
    report = verify(args.root, args.result, args.wslconfig)
    (args.result / "independent_verifier_report.json").write_bytes(
        (json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    )
    print(json.dumps({"status": report["status"], "checks": report["n_checks"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
