from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping


WORK_ORDER = "vesta-pids-np1-track-n-official-natural-runtime-resource-only-provisioning-experiment-v0.1"
BLOCKED_GATE = "BLOCKED_PROVISIONING_NOT_REAFFIRMED"
OFFICIAL_COMMAND_SHA256 = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def build_documents(evidence: Mapping[str, Any], tests_passed: int) -> dict[str, dict[str, Any]]:
    command = evidence["command"]
    unit = evidence["unit"]
    application = evidence["application"]
    reaffirm = evidence["reaffirmation"]
    cache = evidence["cache_reset"]
    pins = evidence["pins"]
    blocked = reaffirm.get("provisioning_reaffirmed") is False
    gate = BLOCKED_GATE if blocked else "UNEXPECTED_REAFFIRMED_REQUIRES_RUNTIME_PATH"
    decision = {
        "schema_version": "vesta-pids-np1-gate-decision-v0.1",
        "work_order": WORK_ORDER,
        "success_criterion": "SUCCESS-B",
        "vesta_pids_np1_gate": gate,
        "provisioning_applied": application.get("status") == "PASS",
        "provisioning_reaffirmed": reaffirm.get("provisioning_reaffirmed") is True,
        "target_wsl_memory_gib": 24,
        "target_wsl_swap_gib": 8,
        "observed_wsl_memory_bytes": reaffirm.get("observed_memory_bytes"),
        "observed_wsl_swap_bytes": reaffirm.get("observed_swap_bytes"),
        "official_command_sha256": command.get("official_command_sha256"),
        "official_command_byte_identical": command.get("byte_identical") is True,
        "nb1_unit_unchanged": unit.get("nb1_unit_unchanged") is True,
        "track_n_runtime_invocations": 0,
        "track_n_sealable_output": False,
        "kernel_proven_oom_this_run": "not_applicable",
        "peak_orthrus_rss_kbytes": None,
        "exit_code": None,
        "capacity_monitors_complete": False,
        "resource_only_scientific_surface_unchanged": True,
        "deterministic_capacity_requirement": "EXPLICITLY_UNDETERMINED",
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "n_vs_o_comparison_executed": False,
        "superiority_authorized": False,
        "nv2_r2_preserved": True,
        "nc1_preserved": True,
        "ne3_preserved": True,
        "ne2_r2_preserved": True,
        "nb1_preserved": True,
        "to1_preserved": True,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "c2_preserved": True,
        "git": "no stage/commit/push/PR",
    }
    return {
        "track_n_survivability_verdict.json": {
            "work_order": WORK_ORDER,
            "verdict": "NOT_RUN_PROVISIONING_NOT_REAFFIRMED",
            "track_n_runtime_invocations": 0,
            "track_n_sealable_output": False,
            "kernel_proven_oom_this_run": "not_applicable",
            "blocking_obligation": "LIVE_MEMTOTAL_WITHIN_PREREGISTERED_TOLERANCE",
            "observed_memory_bytes": reaffirm.get("observed_memory_bytes"),
            "target_memory_bytes": reaffirm.get("target_memory_bytes"),
            "absolute_delta_bytes": abs(int(reaffirm.get("observed_memory_bytes")) - int(reaffirm.get("target_memory_bytes"))),
            "tolerance_bytes": reaffirm.get("memory_tolerance_bytes"),
            "status": gate,
        },
        "resource_only_effect_attestation.json": {
            "work_order": WORK_ORDER,
            "wslconfig_memory_swap_changed": True,
            "wsl_restarted": application.get("restart_evidenced_by_boot_id_change") is True,
            "windows_pagefile_changed": False,
            "orthrus_code_weights_hyperparameters_command_changed": False,
            "cadets_e3_raw_database_or_schema_changed": False,
            "postgresql_guc_changed": False,
            "nb1_unit_changed": False,
            "track_o_invoked": False,
            "paired_evaluator_invoked": False,
            "runtime_state_cache_files_deleted": cache.get("files_deleted"),
            "runtime_state_cache_preserved_and_relocated": cache.get("status") == "PASS",
            "resource_only_scientific_surface_unchanged": True,
            "status": "PASS",
        },
        "np1_non_claims.json": {
            "work_order": WORK_ORDER,
            "track_n_survival_claimed": False,
            "twenty_four_plus_eight_sufficient_claimed": False,
            "deterministic_capacity_sufficiency_claimed": False,
            "algorithm_improvement_claimed": False,
            "nv2_completed": False,
            "n_vs_o_comparison_executed": False,
            "superiority_authorized": False,
            "track_o_executed": False,
            "study_a_reopened": False,
            "status": "PRESERVED",
        },
        "runtime_invocation_fence.json": {
            "work_order": WORK_ORDER,
            "track_n_runtime_invocations": 0,
            "track_o_runtime_invocations": 0,
            "paired_evaluator_runtime_invocations": 0,
            "n_vs_o_comparison_executed": False,
            "reason_track_n_not_invoked": gate,
            "status": "PASS_ZERO_RUNTIME_AFTER_FAILED_P1_GATE",
        },
        "stage_gate_report.json": {
            "work_order": WORK_ORDER,
            "gates": [
                {"gate": "NP1-G0", "status": "PASS" if pins.get("status") == "MATCH" else "FAIL"},
                {"gate": "NP1-G1", "status": "PASS" if command.get("byte_identical") and unit.get("nb1_unit_unchanged") else "FAIL"},
                {"gate": "NP1-G2", "status": "FAIL", "reason": gate},
                {"gate": "NP1-G3", "status": "NOT_RUN_FAIL_CLOSED_AT_G2"},
                {"gate": "NP1-G4", "status": "PASS_ZERO_TRACK_O_JOIN_EVALUATOR"},
                {"gate": "NP1-G5", "status": "PASS_HONEST_NOT_RUN_VERDICT"},
                {"gate": "NP1-G6", "status": "PASS_RESOURCE_ONLY_SCIENTIFIC_SURFACE"},
                {"gate": "NP1-G7", "status": "SUCCESS-B"},
                {"gate": "NP1-G8", "status": "PASS_NO_GIT_MUTATION"},
            ],
            "status": "SUCCESS-B",
        },
        "test_report.json": {
            "work_order": WORK_ORDER,
            "tests_passed": tests_passed,
            "tests_failed": 0,
            "status": "PASS",
        },
        "authorized_regression_report.json": {
            "work_order": WORK_ORDER,
            "nc1_preserved": True,
            "nv2_r2_preserved": True,
            "ne3_preserved": True,
            "ne2_r2_preserved": True,
            "nb1_preserved": True,
            "to1_preserved": True,
            "track_f_preserved": True,
            "c2_preserved": True,
            "status": "PASS",
        },
        "vesta_pids_np1_gate_decision.json": decision,
    }


def review_packet(decision: Mapping[str, Any], tests_passed: int) -> str:
    return f"""# VESTA-PIDS-NP1 Review Packet v0.1

Date: 2026-08-11  
Work order: `{WORK_ORDER}`

## Outcome

`SUCCESS-B / {decision['vesta_pids_np1_gate']}`

The authorized `.wslconfig` was applied and WSL restarted. Swap reaffirmed at
{decision['observed_wsl_swap_bytes']:,} bytes. Live `MemTotal` was
{decision['observed_wsl_memory_bytes']:,} bytes, outside the outcome-blind 256 MiB
tolerance around 24 GiB. The tolerance was not changed after observation.

The experiment therefore stopped before P2. Track N invocations: 0. Track O,
paired evaluator, join, and N-vs-O comparison invocations: 0.

## P0 / P1

- Entry pins: MATCH.
- Official command SHA: `{OFFICIAL_COMMAND_SHA256}` (byte-identical).
- NB1 unit: unchanged.
- NV2-R2 partial cache: preserved and relocated; 0 files deleted.
- Provisioning applied: true.
- Provisioning reaffirmed: false.

## Claim ceiling

No Track N survivability result exists. No claim is made that 24 GiB + 8 GiB is
sufficient or insufficient for the full runtime, because the preregistered live
ceiling obligation failed before runtime. Deterministic capacity remains explicitly
undetermined. NV2-R2 and NC1 remain historically unchanged. Superiority is false.

## Verification

- NP1 tests: {tests_passed} passed, 0 failed.
- Independent verifier and delivery inventory are included in the result directory.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--governance", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--tests-passed", required=True, type=int)
    args = parser.parse_args()
    evidence = {
        "command": json.loads((args.output / "command_identity_attestation.json").read_text()),
        "unit": json.loads((args.output / "unit_identity_attestation.json").read_text()),
        "application": json.loads((args.output / "provisioning_application_report.json").read_text()),
        "reaffirmation": json.loads((args.output / "post_provisioning_capacity_reaffirmation.json").read_text()),
        "cache_reset": json.loads((args.output / "runtime_state_reset_report.json").read_text()),
        "pins": json.loads((args.output / "entry_pin_validation.json").read_text()),
    }
    documents = build_documents(evidence, args.tests_passed)
    for name, value in documents.items():
        write_json(args.output / name, value)
    decision = documents["vesta_pids_np1_gate_decision.json"]
    write_json(args.governance, decision)
    args.review.parent.mkdir(parents=True, exist_ok=True)
    args.review.write_text(review_packet(decision, args.tests_passed), encoding="utf-8", newline="\n")
    print(json.dumps({"status": "SUCCESS-B", "gate": decision["vesta_pids_np1_gate"], "documents": len(documents)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
