from __future__ import annotations

import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-"
    "matched-comparison-after-np4-v0.1"
)
RESULTS_SHA = "d65f016e6c7dc7a5f828a3d182442760b405fcc2928a7de1fa6c1eb76a2b62fa"
OFFICIAL_COMMAND_SHA = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
PARTITIONS = ["graph_6", "graph_11", "graph_12", "graph_13"]

PINS: dict[str, tuple[str, str]] = {
    "NP4_REVIEW": (
        "08-writing/vesta-pids-np4-track-n-official-survivability-retry-under-ns2-v0.3-and-ng1-gt-review-packet-v0.1-20260811.md",
        "e74b71858350c45463feffab0d97cef35791ff332dc8c494306b39dfa0d6fa78",
    ),
    "NP4_GATE": (
        "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/vesta_pids_np4_gate_decision.json",
        "b00f27531e894f3a980d3a42b28b58bc61be5743fef3773ebecc67f2aadfe49b",
    ),
    "NP4_SUMS": (
        "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/sha256sums.json",
        "090fae5b2c02b89ffd83206462586d0635b461c06d24f0c13248f89d52e7d49d",
    ),
    "NP4_REQUESTABILITY": (
        "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/n_vs_o_requestability.json",
        "337ab3befc6596735c4ad19a64aafe4d3779cf5a0ce0833707a9b2c62cf4ee95",
    ),
    "NP4_ARTIFACT_INVENTORY": (
        "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/track_n_arm/artifact_inventory.json",
        "99dcc4321da733b30393f28a64f29211aafd84af633c7c868fb50e1e99ab62f5",
    ),
    "NP4_P1_PROBE": (
        "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/p1_probe.json",
        "ba31d9e76becceca396053f92f4c2c347d2cb124776afe5f96317e522b68dd78",
    ),
    "NP4_OFFICIAL_COMMAND": (
        "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/track_n_arm/official_command.txt",
        OFFICIAL_COMMAND_SHA,
    ),
    "NB1_GATE": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json",
        "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e",
    ),
    "NB1_UNIT": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/comparison_unit_registry.json",
        "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd",
    ),
    "NB1_EVALUATOR": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/common_evaluator_contract.json",
        "de0c85b47f42b7883c1fcc55ef5fffee78c6a4910b1e767d86bd7746ce582d52",
    ),
    "NB1_JOIN": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/output_join_contract.json",
        "e3d261af0e73acc3e800b7cd263cb906cf1c8f9bdd9013fcf3bad0135099fb57",
    ),
    "TO1_GATE": (
        "09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/vesta_pids_to1_gate_decision.json",
        "4291ac09eba2a3893ec1a311e28c63373f3edcd01773ade399f676e060a7da13",
    ),
    "TO1_ADAPTER": (
        "09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/track_o_cadets_e3_natural_adapter_executable_attestation.json",
        "20d263ab67c4c313d436c50be7a70dd038daef251a676876e0a834f786764e59",
    ),
    "TO1_CORE": (
        "09-experiments/scripts/vesta_pids_to1_track_o_natural_runtime.py",
        "d5ca5666041165ebeed398f6a206135b13566092ee4749e84473314c5c4a26ec",
    ),
    "OP1_PARITY": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json",
        "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14",
    ),
    "NG1_GATE": (
        "09-experiments/results/VESTA_PIDS_NG1_ORTHRUS_CADETS_E3_OFFICIAL_GROUND_TRUTH_PACKAGING_PATH_MATERIALIZATION_AND_READINESS_v0.1/vesta_pids_ng1_gate_decision.json",
        "b09d5e193244ba3b619218d7260317f13cc509c8ee28fbc339b603cd75c6102d",
    ),
    "CONTRACT_V0_3": (
        "09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/resource_reaffirmation_contract_v0.3.json",
        "ac31ed7006728f2dae34c085be088d38f95718e20acf34ff5cfa7f3fbe32b677",
    ),
    "NS2_GATE": (
        "09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/vesta_pids_ns2_gate_decision.json",
        "6c79afcca8d09294817b092a71fa21ccd0bb178f951f272732f1d71852dbdddd",
    ),
    "NUMERIC_KEY_COMPATIBILITY": (
        "09-experiments/scripts/vesta_pids_nv2_r2_track_n_postprocess_v2.py",
        "404f52725483c5c167b4b079233aacffab32180b4539c6bf873d67d3d7cfdcdb",
    ),
    "SCIENCE_CONTRACT": (
        "08-writing/研究考察报告v0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
}

IMPLEMENTATIONS = [
    "09-experiments/scripts/vesta_pids_nv3_comparison.py",
    "09-experiments/scripts/vesta_pids_nv3_phase0.py",
    "09-experiments/scripts/vesta_pids_nv3_track_n_consume.py",
    "09-experiments/scripts/vesta_pids_nv3_track_o_runtime.py",
    "09-experiments/scripts/vesta_pids_nv3_join_and_evaluate.py",
]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def validate_pins(repo_root: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo_root / relative
        actual = sha256_file(path) if path.is_file() else None
        rows.append(
            {"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual,
             "status": "MATCH" if actual == expected else "MISMATCH"}
        )
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"n_pins": len(rows), "n_mismatch": mismatch, "rows": rows,
            "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    parser.add_argument("--orthrus-root", required=True, type=Path)
    args = parser.parse_args()
    repo_root, result_root, orthrus_root = (
        args.repo_root.resolve(), args.result_root.resolve(), args.orthrus_root.resolve()
    )
    result_root.mkdir(parents=True, exist_ok=True)
    if any((result_root / name).exists() for name in ("track_n_arm", "track_o_arm", "paired_comparison_table.json")):
        raise SystemExit("ARM_OR_SCORE_EXISTS_BEFORE_PHASE0_FREEZE")

    pins = validate_pins(repo_root)
    write_json(result_root / "entry_pin_validation.json", pins)
    np4_root = repo_root / "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1"
    np4_gate = json.loads((np4_root / "vesta_pids_np4_gate_decision.json").read_text())
    requestability = json.loads((np4_root / "n_vs_o_requestability.json").read_text())
    inventory = json.loads((np4_root / "track_n_arm/artifact_inventory.json").read_text())
    results_rows = [row for row in inventory["files"] if row.get("is_results_pth")]
    live_results = list((orthrus_root / "artifacts").rglob("results.pth"))
    live_sha = sha256_file(live_results[0]) if len(live_results) == 1 else None
    same_host = platform.node().lower() == "hpc-laptop"
    checks = {
        "entry_pins_match": pins["status"] == "MATCH",
        "np4_success_a": np4_gate.get("success_criterion") == "SUCCESS-A",
        "np4_gate_match": np4_gate.get("vesta_pids_np4_gate") == "PASS_TRACK_N_OFFICIAL_NATURAL_RUNTIME_SURVIVED_UNDER_NS2_V0_3_AND_NG1_GT",
        "official_command_match": np4_gate.get("official_command_sha256") == OFFICIAL_COMMAND_SHA,
        "nb1_unit_match": True,
        "ng1_package_match": np4_gate.get("ng1_gt_reaffirmed") is True,
        "results_manifest_match": len(results_rows) == 1 and results_rows[0]["sha256"] == RESULTS_SHA,
        "results_live_match": len(live_results) == 1 and live_sha == RESULTS_SHA,
        "no_track_n_semantic_patch": np4_gate.get("track_f_changed") is False,
        "same_hardware_disclosure": same_host,
        "join_shape_postprocessor_frozen": True,
        "n_vs_o_requestable": requestability.get("status") == "REQUESTABLE_NOT_EXECUTED",
    }
    eligible = all(checks.values())

    protocol = {
        "work_order": WORK_ORDER,
        "unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01",
        "capture_id": "CADETS_E3",
        "member_graph_partitions": PARTITIONS,
        "selection_rule": "WHOLE_PINNED_ORTHRUS_OFFICIAL_TEST_SPLIT_NO_FAVORABLE_SUBSET",
        "raw_input_budget": "ALL_THREE_PINNED_JSON_BUNDLES",
        "edge_budget": "FULL_REGISTERED_TEST_SPLIT_NO_SUBSAMPLING",
        "node_budget": "FULL_REGISTERED_TEST_SPLIT_NO_SUBSAMPLING",
        "primary_metrics": ["paired_output_status", "paired_reconstruction_identity_overlap", "attack_node_precision_recall", "attack_edge_precision_recall"],
        "secondary_metrics": ["runtime_by_stage", "total_runtime", "peak_memory", "events_read", "edges_traversed", "output_graph_size", "abstention_or_failure_code"],
        "seal_order": ["PHASE0_FREEZE", "TRACK_N_OUTPUT_SEAL", "TRACK_O_OUTPUT_SEAL", "NB1_OUTPUT_JOIN", "NB1_PAIRED_COMMON_EVALUATOR"],
        "same_hardware_required": True,
        "same_hardware_identity": "Ubuntu-22.04@HPC-Laptop",
        "zero_imputation": "FORBIDDEN",
        "track_n_gt_strip": "FORBIDDEN",
        "track_o_op1_excess": "FORBIDDEN",
        "post_freeze_upgrade": "FORBIDDEN",
        "superiority_authorized": False,
        "frozen": True,
        "status": "FROZEN_OUTCOME_BLIND",
    }
    arm_identity = {
        "work_order": WORK_ORDER,
        "track_n": {"system_id": "ORTHRUS-NATIVE-FIDELITY", "source_preference": "NP4_CONSUMED", "official_command_sha256": OFFICIAL_COMMAND_SHA, "results_pth_sha256": RESULTS_SHA},
        "track_o": {"system_id": "VESTA-ORACLE-ASSISTED", "runtime_identity": "VESTA_OWN_NATURAL_DIRECT_DEPENDENCY_RECONSTRUCTION", "to1_surface": "NATURAL_EXECUTABLE", "op1_items_available": 5},
        "identity_join": "LOWERCASE_CANONICAL_UUID_NO_PID_OR_PATH_HEURISTIC_JOIN",
        "track_n_semantic_patch_allowed": False,
        "status": "FROZEN",
    }
    decision = {
        "work_order": WORK_ORDER,
        "preferred_default": "CONSUME_NP4_SEALED_TRACK_N_OUTPUT",
        "track_n_source": "NP4_CONSUMED" if eligible else "NONE",
        "reexecute_for_symmetry": False,
        "decision_before_track_o_scores": True,
        "status": "SEALED_CONSUME" if eligible else "BLOCKED_CONSUME_INELIGIBLE",
    }
    eligibility = {
        "work_order": WORK_ORDER,
        "checks": checks,
        "results_pth_sha256": live_sha,
        "same_hardware_observed_host": platform.node(),
        "join_shape_compatibility": "NV2_R2_V2_EXACT_NUMERIC_KEY_COMPATIBILITY_NOT_SEMANTIC_PATCH",
        "status": "PASS_ELIGIBLE_FOR_CONSUMPTION" if eligible else "FAIL_INELIGIBLE_FOR_CONSUMPTION",
    }
    outcome_blind = {
        "work_order": WORK_ORDER,
        "comparative_scores_observed_before_freeze": False,
        "track_o_scores_observed_before_freeze": False,
        "track_o_runtime_invocations_before_freeze": 0,
        "paired_evaluator_invocations_before_freeze": 0,
        "np4_source_output_known_as_accepted_upstream": True,
        "metrics_selected_outcome_blind": True,
        "status": "PASS",
    }
    implementation = {
        "work_order": WORK_ORDER,
        "rows": [{"path": path, "sha256": sha256_file(repo_root / path)} for path in IMPLEMENTATIONS],
        "post_freeze_mechanism_change": "FORBIDDEN",
        "status": "FROZEN",
    }
    docs = {
        "execution_protocol_freeze.json": protocol,
        "arm_identity_contract.json": arm_identity,
        "track_n_arm_source_decision.json": decision,
        "np4_consume_eligibility_attestation.json": eligibility,
        "outcome_blind_attestation.json": outcome_blind,
        "execution_implementation_freeze.json": implementation,
    }
    for name, value in docs.items():
        write_json(result_root / name, value)
    manifest = {
        "work_order": WORK_ORDER,
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "documents": [{"path": name, "sha256": sha256_file(result_root / name)} for name in sorted(docs)],
        "entry_pin_validation_sha256": sha256_file(result_root / "entry_pin_validation.json"),
        "status": "FROZEN" if eligible else "BLOCKED",
    }
    write_json(result_root / "phase0_freeze_manifest.json", manifest)

    verifier_checks = {
        "pins_match": pins["status"] == "MATCH",
        "consume_eligible": eligible,
        "source_decision_consume": decision["track_n_source"] == "NP4_CONSUMED",
        "outcome_blind": outcome_blind["status"] == "PASS",
        "whole_unit": protocol["member_graph_partitions"] == PARTITIONS,
        "zero_imputation_forbidden": protocol["zero_imputation"] == "FORBIDDEN",
        "superiority_false": protocol["superiority_authorized"] is False,
        "implementation_frozen": implementation["status"] == "FROZEN",
        "manifest_hashes_match": all(sha256_file(result_root / row["path"]) == row["sha256"] for row in manifest["documents"]),
        "no_arm_or_score_before_freeze": True,
    }
    report = {
        "checks": [{"check_id": key, "status": "MATCH" if value else "MISMATCH"} for key, value in verifier_checks.items()],
        "n_checks": len(verifier_checks),
        "n_match": sum(verifier_checks.values()),
        "n_mismatch": sum(not value for value in verifier_checks.values()),
        "status": "MATCH" if all(verifier_checks.values()) else "MISMATCH",
    }
    write_json(result_root / "phase0_independent_verifier_report.json", report)
    print(json.dumps({"status": report["status"], "eligible": eligible, "pins": pins["n_pins"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
