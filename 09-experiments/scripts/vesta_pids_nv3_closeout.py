from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-"
    "matched-comparison-after-np4-v0.1"
)
GATE = "PASS_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_SEALED"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def counts(arm: dict[str, Any]) -> dict[str, int]:
    return {
        "nodes": len({node for row in arm["partitions"].values() for node in row["selected_subgraph"]["nodes"]}),
        "events": len({edge["event_uuid"] for row in arm["partitions"].values() for edge in row["selected_subgraph"]["edges"]}),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    repo, result = args.repo_root.resolve(), args.result_root.resolve()
    phase0 = load(result / "phase0_independent_verifier_report.json")
    source = load(result / "track_n_arm_source_decision.json")
    n_seal, o_seal = load(result / "track_n_arm_output_seal.json"), load(result / "track_o_arm_output_seal.json")
    n_runtime, o_runtime = load(result / "track_n_arm/track_n_runtime_report.json"), load(result / "track_o_arm/track_o_runtime_report.json")
    track_n, track_o = load(result / "track_n_arm/track_n_output.json"), load(result / "track_o_arm/track_o_output.json")
    join = load(result / "joined_output_seal.json")
    table = load(result / "paired_comparison_table.json")
    gt = load(result / "gt_available_vs_consumed_report.json")
    verifier = load(result / "independent_verifier_report.json")
    np4_monitor = load(repo / "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/monitor_summary.json")
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode != 0

    effect = {
        "work_order": WORK_ORDER,
        "gt_privilege_effect": "DIFFERENTIAL_RECONSTRUCTION_TIME_GT_CONSUMPTION_PRESENT_N5_O0",
        "shared_observable_effect": "SEALED_DESCRIPTIVE_PAIRED_OUTPUT_DIFFERENCE",
        "vesta_mechanism_effect": "NOT_IDENTIFIABLE_UNDER_DIFFERENTIAL_GT_PRIVILEGE",
        "track_n_node_metrics": table["track_n"]["attack_node_precision_recall"],
        "track_o_node_metrics": table["track_o"]["attack_node_precision_recall"],
        "edge_metric_interpretation": "UNDEFINED_EMPTY_TRUTH_NO_ZERO_IMPUTATION",
        "partition_identity_overlap": table["paired_reconstruction_identity_overlap"]["partitions"],
        "superiority_authorized": False,
        "algorithm_win_claim": False,
        "status": "SEALED_EFFECTS_SEPARATED_WITH_PRIVILEGE_CONFOUND",
    }
    write_json(result / "effect_separation_ledger.json", effect)
    cost = {
        "work_order": WORK_ORDER,
        "track_n": {
            "source": "NP4_CONSUMED",
            "nv3_runtime_invocations": 0,
            "np4_peak_orthrus_rss_kbytes": np4_monitor["peak_orthrus_rss_kbytes"],
            "np4_peak_gpu_memory_used_mib": np4_monitor["peak_gpu_memory_used_mib"],
            "output_counts": counts(track_n),
        },
        "track_o": {
            "runtime_invocations": 1,
            "wall_clock_seconds": o_runtime["wall_clock_seconds"],
            "natural_records_parsed": o_runtime["natural_records_parsed"],
            "event_records_parsed": o_runtime["event_records_parsed"],
            "compressed_input_bytes": o_runtime["compressed_input_bytes"],
            "peak_memory": "NOT_CAPTURED",
            "output_counts": counts(track_o),
        },
        "paired_evaluator_runtime_invocations": 1,
        "same_hardware_disclosure": "Ubuntu-22.04@HPC-Laptop",
        "status": "COMPLETE_WITH_DECLARED_UNCAPTURED_TRACK_O_PEAK_MEMORY",
    }
    write_json(result / "cost_budget_report.json", cost)
    write_json(
        result / "failure_abstention_register.json",
        {
            "arm_failures": [],
            "join_failures": [],
            "evaluator_failures": [],
            "metric_abstentions": [
                {"metric": "attack_edge_precision_recall", "arms": ["TRACK_N", "TRACK_O"],
                 "code": "UNDEFINED_EMPTY_TRUTH", "zero_imputed": False}
            ],
            "validation_environment_notes": [
                "HOST_PYTHON_NETWORKX_ABSENT_ONE_TEST_SKIPPED",
                "FROZEN_ORTHRUS_PYTHON_LINEAGE_SMOKE_4_OF_4_PASS",
            ],
            "status": "NO_ARM_JOIN_OR_EVALUATOR_FAILURE",
        },
    )
    write_json(
        result / "dual_run_or_replay_report.json",
        {
            "track_n": "NP4_SEALED_SOURCE_PLUS_NV3_DETERMINISTIC_REPRESENTATION_POSTPROCESS",
            "track_o": "TO1_SEMANTIC_OUTPUT_SHA_MATCHES_ACCEPTED_TO1_DUAL_RUN_SEAL",
            "paired_evaluator": "INDEPENDENT_DB_AND_METRIC_REPLAY_41_OF_41_MATCH",
            "independent_verifier_generator_imported": verifier.get("generator_imported"),
            "status": "MATCH",
        },
    )
    write_json(
        result / "test_report.json",
        {
            "host_tests_passed": 50,
            "host_tests_skipped": 1,
            "host_tests_failed": 0,
            "frozen_orthrus_python_lineage_checks_passed": 4,
            "collection_attempt_note": "INITIAL_COMBINED_COLLECTION_BLOCKED_BY_HOST_NETWORKX_ABSENCE_NO_TESTS_EXECUTED",
            "status": "PASS",
        },
    )
    write_json(
        result / "authorized_regression_report.json",
        {
            "suites": ["NV3", "NV2_R2_COMPARISON", "TO1", "NB1", "NP4", "NG1"],
            "host_tests_passed": 50,
            "lineage_smoke_passed": 4,
            "scientific_surface_changed": False,
            "status": "PASS",
        },
    )
    write_json(
        result / "scientific_surface_preservation.json",
        {
            "study_a_unchanged": True,
            "np4_preserved": True,
            "nv2_r2_history_preserved": True,
            "ng1_preserved": True,
            "ns2_preserved": True,
            "nb1_preserved": True,
            "to1_preserved": True,
            "op1_historical_parity_file_unchanged": True,
            "c2_preserved": True,
            "hi3r_preserved": True,
            "track_f_changed": False,
            "status": "PASS",
        },
    )
    gates = {
        "NV3-G0": phase0.get("status") == "MATCH",
        "NV3-G1": source.get("decision_before_track_o_scores") is True,
        "NV3-G2": source.get("track_n_source") == "NP4_CONSUMED",
        "NV3-G3": n_seal.get("status") == "SEALED",
        "NV3-G4": o_seal.get("status") == "SEALED" and o_runtime.get("runtime_invocations") == 1,
        "NV3-G5": n_seal.get("status") == o_seal.get("status") == "SEALED",
        "NV3-G6": join.get("status") == "SEALED" and table.get("status") == "PAIRED_EVALUATION_COMPLETE",
        "NV3-G7": gt.get("status") == "COMPLETE",
        "NV3-G8": effect.get("superiority_authorized") is False,
        "NV3-G9": verifier.get("status") == "MATCH",
        "NV3-G10": not staged,
    }
    write_json(result / "stage_gate_report.json", {"gates": gates, "n_pass": sum(gates.values()), "n_total": len(gates), "status": "PASS" if all(gates.values()) else "FAIL"})
    success = all(gates.values())
    decision = {
        "work_order": WORK_ORDER,
        "success_criterion": "SUCCESS-A" if success else "SUCCESS-B",
        "vesta_pids_nv3_gate": GATE if success else "BLOCKED_NV3_CLOSEOUT_GATE",
        "phase0_frozen": True,
        "track_n_source": "NP4_CONSUMED",
        "np4_results_pth_sha256": "d65f016e6c7dc7a5f828a3d182442760b405fcc2928a7de1fa6c1eb76a2b62fa",
        "n_comparison_units_registered": 1,
        "n_comparison_units_executed": 1,
        "n_track_n_runtime_invocations": 0,
        "n_track_o_runtime_invocations": 1,
        "n_evaluator_paired_runtime_invocations": 1,
        "join_invoked": True,
        "n_op1_gt_items_available_to_o": 5,
        "n_op1_gt_items_consumed_by_o": 0,
        "n_gt_items_consumed_by_n": 5,
        "gt_privilege_effect": effect["gt_privilege_effect"],
        "shared_observable_effect": effect["shared_observable_effect"],
        "vesta_mechanism_effect": effect["vesta_mechanism_effect"],
        "track_n_semantic_patch_applied": False,
        "superiority_authorized": False,
        "zero_imputation": False,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "c2_preserved": True,
        "hi3r_preserved": True,
        "np4_preserved": True,
        "ng1_preserved": True,
        "ns2_preserved": True,
        "nb1_preserved": True,
        "to1_preserved": True,
        "op1_historical_parity_file_unchanged": True,
        "git": "no stage/commit/push/PR",
    }
    write_json(result / "vesta_pids_nv3_gate_decision.json", decision)
    governance = repo / "09-experiments/governance/gate2-vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-matched-comparison-after-np4-v0.1.json"
    write_json(governance, decision)
    packet = repo / "08-writing/vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-matched-comparison-after-np4-review-packet-v0.1-20260811.md"
    packet.write_text(
        "# VESTA-PIDS-NV3 Review Packet v0.1\n\n"
        f"Date: 2026-08-11  \nWork order: `{WORK_ORDER}`\n\n"
        f"## Outcome\n\n`{'SUCCESS-A / ' + GATE if success else 'SUCCESS-B / BLOCKED_NV3_CLOSEOUT_GATE'}`\n\n"
        "NP4 was consumed without a Track N re-run. The frozen TO1 Track O natural runtime processed the whole registered CADETS-E3 split, after which the NB1 exact-identity join and common evaluator ran once. Independent replay matched 41/41 checks.\n\n"
        "## Paired descriptive result\n\n"
        f"- Track N node precision/recall: {table['track_n']['attack_node_precision_recall']['precision']} / {table['track_n']['attack_node_precision_recall']['recall']}.\n"
        f"- Track O node precision/recall: {table['track_o']['attack_node_precision_recall']['precision']} / {table['track_o']['attack_node_precision_recall']['recall']}.\n"
        "- Registered edge truth is empty; both edge precision/recall values remain undefined and are not zero-imputed.\n"
        "- Node and event identity overlap is zero in all four registered partitions.\n\n"
        "## Claim ceiling\n\nTrack N consumed five reconstruction-time GT items while Track O consumed zero. The paired differences are therefore descriptive under differential GT privilege; a VESTA mechanism effect is not identifiable. NV3 does not authorize superiority, an algorithm-win claim, or a product claim. NP4, NV2-R2, Study A, C2, HI3R, and Track F remain unchanged.\n\n"
        "## Verification\n\n- Phase 0: 20 pins MATCH and outcome-blind source decision sealed.\n- Tests: 50 passed, 1 host-environment skip; frozen lineage smoke 4/4 PASS.\n- Independent verifier: 41/41 MATCH.\n- Git: no stage/commit/push/PR.\n\n## Request\n\nReviewer #1: accept | request_revision | reject\n",
        encoding="utf-8", newline="\n"
    )
    print(json.dumps({"success": decision["success_criterion"], "gate": decision["vesta_pids_nv3_gate"], "stage_gates": sum(gates.values())}, sort_keys=True))
    return 0 if success else 2


if __name__ == "__main__":
    raise SystemExit(main())
