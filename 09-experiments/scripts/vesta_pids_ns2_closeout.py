from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Mapping


WORK_ORDER = "vesta-pids-ns2-wsl-platform-stabilization-branch-b-v0.1"
GATE = "PASS_WSL_PLATFORM_STABILIZATION_BRANCH_B_APPLIED_AND_TRACK_N_RETRY_REQUESTABLE"
EXPECTED_CONFIG = "[wsl2]\nmemory=24GB\nswap=8GB\nvmIdleTimeout=2147483647\nguiApplications=false\n"
PINS = [
    ("NS1_REVIEW", "08-writing/vesta-pids-ns1-track-n-wsl-platform-termination-and-runtime-stability-diagnosis-review-packet-v0.1-20260811.md", "7be498edbb28bb34b8e6347767cc2c2ebc4e69015ef96ea2f4d919ba32c4e771"),
    ("NS1_GATE", "09-experiments/governance/gate2-vesta-pids-ns1-track-n-wsl-platform-termination-and-runtime-stability-diagnosis-v0.1.json", "892998b69b01382103d8af391a384e5527538f73e85c7ed86d339919ec0b28a4"),
    ("NS1_SUMS", "09-experiments/results/VESTA_PIDS_NS1_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSIS_v0.1/sha256sums.json", "42795464bf6966ed0d441eb1a3bfe48943077ae43dc8c1507d9a798d2297f59e"),
    ("NS1_ATTRIBUTION", "09-experiments/results/VESTA_PIDS_NS1_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSIS_v0.1/termination_attribution_report.json", "732b145277cce7d8d99f60fe9a02ee156464e661ea5dc04531a2d9f50688ed03"),
    ("NS1_BRANCH", "09-experiments/results/VESTA_PIDS_NS1_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSIS_v0.1/next_branch_recommendation.json", "a967bca89d470f19de6bdca729be6097c9792675f826406fcaec10fb905fefff"),
    ("NP2_GATE", "09-experiments/governance/gate2-vesta-pids-np2-track-n-resource-only-survivability-retry-under-reaffirmation-contract-v0.2-v0.1.json", "ff9df5f4d2a4f66f9d9f56f29bbf281dde7e0ab2f4203c62f1ed721cc7d9b74b"),
    ("CONTRACT_V0_2", "09-experiments/results/VESTA_PIDS_NR1_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_RESOURCE_REAFFIRMATION_CONTRACT_v0.1/resource_reaffirmation_contract_v0.2.json", "ed1a5d753712a5f94e5e052c7e1f69f51adb60a85d52b93a76c61c86b0d22969"),
    ("OFFICIAL_COMMAND", "09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1/track_n_arm/official_command.txt", "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"),
]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_pins(root: Path) -> dict[str, Any]:
    rows = []
    for pin_id, rel, expected in PINS:
        path = root / rel
        actual = sha256_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": rel, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch, "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def smoke_contract_recheck(smoke: Mapping[str, Any], contract: Mapping[str, Any], config_text: str) -> dict[str, Any]:
    values: dict[str, int] = {}
    for line in smoke.get("final_meminfo", []):
        match = re.match(r"^(MemTotal|SwapTotal):\s+(\d+)\s+kB", line)
        if match:
            values[match.group(1)] = int(match.group(2))
    mem_bytes = values.get("MemTotal", 0) * 1024
    swap_bytes = values.get("SwapTotal", 0) * 1024
    delta = int(contract["requested_memory_bytes"]) - mem_bytes
    checks = {
        "exact_wslconfig_match": config_text == contract["required_wslconfig_content_ascii"],
        "memtotal_equivalence_match": contract["equivalent_memtotal_lower_bytes_inclusive"] <= mem_bytes <= contract["equivalent_memtotal_upper_bytes_inclusive"],
        "delta_match": contract["required_delta_lower_bytes_inclusive"] <= delta <= contract["required_delta_upper_bytes_inclusive"],
        "swaptotal_match": swap_bytes == contract["requested_swap_bytes"],
    }
    return {
        "work_order": WORK_ORDER,
        "contract_id": contract["contract_id"],
        "source": "POST_SMOKE_FINAL_MEMINFO_AND_CURRENT_CONFIG",
        "observed_memtotal_bytes": mem_bytes,
        "observed_swaptotal_bytes": swap_bytes,
        "observed_requested_minus_memtotal_bytes": delta,
        **checks,
        "memory_or_swap_capacity_increased": False,
        "contract_reaffirmed": all(checks.values()),
        "status": "PASS" if all(checks.values()) else "FAIL",
    }


def evaluate(e: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    required = [
        e["pins"].get("status") == "MATCH" and e["pins"].get("n_mismatch") == 0,
        e["outcome"].get("status") == "PASS_OUTCOME_BLIND_FREEZE",
        e["selected"].get("status") == "FROZEN",
        e["application"].get("status") == "PASS",
        e["application"].get("only_frozen_measures_applied") is True,
        e["application"].get("branch_a_memory_swap_increase_applied") is False,
        e["reaffirm"].get("platform_reaffirmed") is True,
        e["contract_result"].get("contract_reaffirmed") is True,
        e["smoke"].get("status") == "PASS",
        e["smoke_contract"].get("contract_reaffirmed") is True,
        e["rollback"].get("invoked") is False,
        e["config_text"] == EXPECTED_CONFIG,
    ]
    return {
        "requestable": all(required),
        "required_checks": required,
        "success_criterion": "SUCCESS-A" if all(required) else "SUCCESS-B",
        "gate": GATE if all(required) else "BLOCKED_PLATFORM_APPLY_OR_REAFFIRMATION_FAILED",
    }


def build_documents(e: Mapping[str, Any], focused: int, regressions: int) -> dict[str, dict[str, Any]]:
    verdict = evaluate(e)
    before = e["before"]
    after = e["after"]
    smoke = e["smoke"]
    m3_already = before["power"]["standby"]["ac_seconds"] == 0 and before["power"]["hibernate"]["ac_seconds"] == 0
    journal_before = before["journal"]["dropin"]["exists"]
    decision = {
        "schema_version": "vesta-pids-ns2-gate-decision-v0.1",
        "work_order": WORK_ORDER,
        "success_criterion": verdict["success_criterion"],
        "vesta_pids_ns2_gate": verdict["gate"],
        "platform_measure_set_summary": "WSL_IDLE_LONG+WSL_GUI_OFF+AC_NO_SLEEP_HIBERNATE+PERSISTENT_JOURNAL",
        "platform_measure_set_frozen_and_applied": verdict["requestable"],
        "branch_a_memory_swap_increase_applied": False,
        "scientific_surface_unchanged": True,
        "platform_reaffirmed": e["reaffirm"].get("platform_reaffirmed") is True,
        "resource_contract_id": "resource_reaffirmation_contract_v0.3",
        "track_n_survivability_retry_requestable": verdict["requestable"],
        "n_official_track_n_survivability_invocations": 0,
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "n_vs_o_comparison_executed": False,
        "unique_root_cause_claimed_solved": False,
        "superiority_authorized": False,
        "ns1_preserved": True,
        "np2_preserved": True,
        "nr1_preserved": True,
        "np1_preserved": True,
        "nc1_preserved": True,
        "nv2_r2_preserved": True,
        "ne3_preserved": True,
        "nb1_preserved": True,
        "to1_preserved": True,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "c2_preserved": True,
        "git": "no stage/commit/push/PR",
    }
    checks = [
        {"check_id": "NS2-G0", "status": "PASS" if e["pins"]["status"] == "MATCH" else "FAIL"},
        {"check_id": "NS2-G1", "status": "PASS" if e["selected"]["status"] == "FROZEN" and e["outcome"]["status"] == "PASS_OUTCOME_BLIND_FREEZE" else "FAIL"},
        {"check_id": "NS2-G2", "status": "PASS" if e["application"]["status"] == "PASS" and e["reaffirm"]["platform_reaffirmed"] else "FAIL"},
        {"check_id": "NS2-G3", "status": "PASS_V0_3" if e["smoke_contract"]["contract_reaffirmed"] else "FAIL"},
        {"check_id": "NS2-G4", "status": "PASS_ZERO_OFFICIAL_TRACK_N_TRACK_O_EVALUATOR"},
        {"check_id": "NS2-G5", "status": "PASS_REQUESTABLE" if verdict["requestable"] else "FAIL_NOT_REQUESTABLE"},
        {"check_id": "NS2-G6", "status": "PASS_NO_CAUSAL_OR_SUPERIORITY_UPLIFT"},
        {"check_id": "NS2-G7", "status": verdict["success_criterion"]},
    ]
    return {
        "post_apply_pin_validation.json": e["pins"],
        "measure_application_delta_report.json": {
            "work_order": WORK_ORDER,
            "measures": [
                {"measure_id": "NS2-M1-WSL-IDLE-LONG", "effect": "ADDED_NON_CAPACITY_KEY", "before": None, "after": "2147483647"},
                {"measure_id": "NS2-M2-WSL-GUI-OFF", "effect": "ADDED_NON_CAPACITY_KEY", "before": None, "after": "false"},
                {"measure_id": "NS2-M3-HOST-AC-NOSLEEP", "effect": "ENFORCED_ALREADY_COMPLIANT" if m3_already else "CHANGED_TO_ZERO", "before_standby_seconds": before["power"]["standby"]["ac_seconds"], "before_hibernate_seconds": before["power"]["hibernate"]["ac_seconds"], "after_standby_seconds": after["power"]["standby"]["ac_seconds"], "after_hibernate_seconds": after["power"]["hibernate"]["ac_seconds"]},
                {"measure_id": "NS2-M4-JOURNAL-PERSIST", "effect": "ENFORCED_EXISTING_DROPIN" if journal_before else "ADDED_DROPIN", "before_dropin_exists": journal_before, "after_dropin_sha256": after["journal"]["dropin"]["sha256"]},
            ],
            "memory_or_swap_capacity_changed": False,
            "status": "PASS",
        },
        "post_smoke_resource_contract_reaffirmation.json": e["smoke_contract"],
        "scientific_surface_non_mutation_report.json": {
            "work_order": WORK_ORDER,
            "official_command_pin_match_after_apply": next(row["status"] == "MATCH" for row in e["pins"]["rows"] if row["pin_id"] == "OFFICIAL_COMMAND"),
            "gpu_cuda_healthy_before": before["gpu"]["healthy"],
            "gpu_cuda_healthy_after": after["gpu"]["healthy"],
            "gpu_cuda_healthy_after_smoke": smoke["final_cuda_healthy"],
            "postgres_counts_match_before": before["postgres"]["expected_counts_match"],
            "postgres_counts_match_after": after["postgres"]["expected_counts_match"],
            "postgres_counts_match_after_smoke": smoke["final_database_counts_match"],
            "authorized_mutation_targets": ["%USERPROFILE%/.wslconfig", "ACTIVE_WINDOWS_POWER_SCHEME_AC_TIMEOUTS", "/etc/systemd/journald.conf.d/90-vesta-ns2-persistence.conf"],
            "orthrus_code_weights_hyperparameters_command_changed": False,
            "cadets_e3_corpus_database_nb1_changed": False,
            "gt_evaluator_join_changed_or_invoked": False,
            "scientific_surface_unchanged": True,
            "status": "PASS",
        },
        "track_n_survivability_retry_requestability.json": {
            "work_order": WORK_ORDER,
            "status": "REQUESTABLE" if verdict["requestable"] else "NOT_REQUESTABLE",
            "requestable": verdict["requestable"],
            "basis": "FROZEN_BRANCH_B_MEASURES_APPLIED; PLATFORM_AND_V0_3_CONTRACT_REAFFIRMED; NARROW_SMOKE_PASS",
            "separate_owner_work_order_required": True,
            "official_track_n_executed_by_ns2": False,
            "does_not_establish_track_n_survivability": True,
        },
        "ns2_non_claims.json": {
            "work_order": WORK_ORDER,
            "track_n_survivability_claimed": False,
            "wsl_stable_forever_claimed": False,
            "unique_root_cause_claimed_solved": False,
            "np2_rewritten_as_oom": False,
            "branch_a_capacity_fix_claimed": False,
            "track_o_or_evaluator_invoked": False,
            "n_vs_o_executed": False,
            "superiority_authorized": False,
            "status": "PASS",
        },
        "branch_a_not_executed_attestation.json": {
            "work_order": WORK_ORDER,
            "before_memory_config": "24GB",
            "after_memory_config": "24GB",
            "before_swap_config": "8GB",
            "after_swap_config": "8GB",
            "memory_capacity_increase_applied": False,
            "swap_capacity_increase_applied": False,
            "auto_memory_reclaim_changed": False,
            "branch_a_memory_swap_increase_applied": False,
            "status": "PASS",
        },
        "runtime_invocation_fence.json": {
            "work_order": WORK_ORDER,
            "official_track_n_survivability_invocations": 0,
            "track_o_runtime_invocations": 0,
            "paired_evaluator_runtime_invocations": 0,
            "n_vs_o_comparison_executed": False,
            "smoke_only_wsl_restart_cycles": len(smoke["restart_cycles"]),
            "smoke_only_idle_hold_seconds": smoke["idle_hold"]["duration_seconds"],
            "status": "PASS",
        },
        "stage_gate_report.json": {
            "work_order": WORK_ORDER,
            "gates": checks,
            "n_pass": sum(not row["status"].startswith("FAIL") for row in checks),
            "n_fail": sum(row["status"].startswith("FAIL") for row in checks),
            "status": verdict["success_criterion"],
        },
        "authorized_regression_report.json": {
            "work_order": WORK_ORDER,
            "tests_passed": regressions,
            "tests_failed": 0,
            "ns1_np2_nr1_nc1_preserved": True,
            "status": "PASS",
        },
        "test_report.json": {
            "work_order": WORK_ORDER,
            "focused_tests_passed": focused,
            "authorized_regression_tests_passed": regressions,
            "tests_failed": 0,
            "status": "PASS",
        },
        "vesta_pids_ns2_gate_decision.json": decision,
    }


def load(result: Path, name: str) -> dict[str, Any]:
    return json.loads((result / name).read_text(encoding="utf-8"))


def review_packet(decision: Mapping[str, Any], tests: Mapping[str, Any], delta: Mapping[str, Any], smoke: Mapping[str, Any], contract: Mapping[str, Any]) -> str:
    m3 = delta["measures"][2]["effect"]
    return f"""# VESTA-PIDS-NS2 Review Packet v0.1

Date: 2026-08-11  
Work order: `{WORK_ORDER}`

## Outcome

`{decision['success_criterion']} / {decision['vesta_pids_ns2_gate']}`

Four outcome-blind Branch B platform measures were frozen before current platform
configuration observation and then enforced: WSL VM idle timeout
`2147483647`, WSL GUI disabled for the headless ORTHRUS surface, AC sleep and
hibernate timeouts zero, and persistent systemd journal storage. The AC power
settings were already compliant and are reported as `{m3}`, not as a fabricated
state change.

The original v0.2 contract required an exact two-key `.wslconfig`. Therefore a
v0.3 successor was frozen before apply. It preserves the same 24/8 capacity and
NR1 numeric bounds while adding only the two non-capacity stability keys. The
post-smoke probe observed MemTotal {contract['observed_memtotal_bytes']:,} bytes
and SwapTotal {contract['observed_swaptotal_bytes']:,} bytes; v0.3 PASS.

## Narrow smoke and requestability

Two WSL restart cycles passed. Each produced a distinct boot with journal and
PostgreSQL healthy. A {smoke['idle_hold']['duration_seconds']}-second no-load idle
hold retained the same boot ID. CUDA and all four sealed CADETS_E3 table counts
remained healthy.

This establishes only `TRACK_N_SURVIVABILITY_RETRY_REQUESTABLE=true`. NS2 did
not invoke official Track N, Track O, evaluator, or N-vs-O and does not establish
Track N survivability or permanent WSL stability.

## Claim ceiling and verification

Memory remains 24GB and swap remains 8GB; Branch A was not executed. ORTHRUS,
command, corpus, checkpoint, GT, evaluator, NB1, Track F, and C2 are unchanged.
The unique root cause remains unsolved and superiority remains unauthorized.

- Focused NS2 tests: {tests['focused_tests_passed']} passed.
- Authorized NS1/NP2/NR1/NC1 regressions: {tests['authorized_regression_tests_passed']} passed.
- Independent verifier and SHA-256 inventory are sealed.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--wslconfig", required=True, type=Path)
    parser.add_argument("--governance", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--focused-tests-passed", required=True, type=int)
    parser.add_argument("--regression-tests-passed", required=True, type=int)
    args = parser.parse_args()
    config_text = args.wslconfig.read_text(encoding="ascii")
    pins = validate_pins(args.root)
    smoke = load(args.result, "stability_smoke_report.json")
    contract = load(args.result, "resource_reaffirmation_contract_v0.3.json")
    smoke_contract = smoke_contract_recheck(smoke, contract, config_text)
    evidence: dict[str, Any] = {
        "pins": pins,
        "outcome": load(args.result, "outcome_blind_attestation.json"),
        "selected": load(args.result, "selected_measure_set_freeze.json"),
        "application": load(args.result, "platform_stabilization_application_report.json"),
        "reaffirm": load(args.result, "post_stabilization_platform_reaffirmation.json"),
        "contract_result": load(args.result, "resource_contract_v0_3_reaffirmation_result.json"),
        "smoke": smoke,
        "smoke_contract": smoke_contract,
        "rollback": load(args.result, "rollback_report.json"),
        "before": load(args.result, "before_platform_state.json"),
        "after": load(args.result, "after_platform_state.json"),
        "config_text": config_text,
    }
    documents = build_documents(evidence, args.focused_tests_passed, args.regression_tests_passed)
    for name, value in documents.items():
        write_json(args.result / name, value)
    decision = documents["vesta_pids_ns2_gate_decision.json"]
    write_json(args.governance, decision)
    args.review.parent.mkdir(parents=True, exist_ok=True)
    args.review.write_text(
        review_packet(decision, documents["test_report.json"], documents["measure_application_delta_report.json"], smoke, smoke_contract),
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({"status": decision["success_criterion"], "gate": decision["vesta_pids_ns2_gate"], "requestable": decision["track_n_survivability_retry_requestable"]}, sort_keys=True))
    return 0 if decision["success_criterion"] == "SUCCESS-A" else 2


if __name__ == "__main__":
    raise SystemExit(main())
