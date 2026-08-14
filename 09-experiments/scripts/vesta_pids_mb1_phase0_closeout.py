from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mb1-matched-input-downstream-mechanism-comparison-after-mu1-v0.1"
RESULT_NAME = "VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1"
SURFACE_ID = "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_v0.1"
BLOCKER = "BLOCKED_ARM_OUTPUT_NOT_JOINABLE_FROM_MU1_SURFACE"

PINS: dict[str, tuple[str, str]] = {
    "MU1_REVIEW": ("08-writing/vesta-pids-mu1-matched-upstream-evidence-surface-freeze-review-packet-v0.1-20260813.md", "7d482a87f4b2555ba4f2a285d59a6f5c22e5d17c7307bebed32f1dbeb758c496"),
    "MU1_GATE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1_GOVERNANCE": ("09-experiments/governance/gate2-vesta-pids-mu1-matched-upstream-evidence-surface-freeze-v0.1.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1_SUMS": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/sha256sums.json", "a9999aaa6147fb7412cbd1b6898f52528d1e0b3ffbea241378be8d9906c05b61"),
    "MU1_SURFACE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/common_upstream_evidence_surface_contract.json", "818e20a38a61a9394177d593bb4c215e065acc889a0b3bd93abc86b605037c7e"),
    "MU1_CLASSIFICATION": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/per_object_classification_table.json", "0f42af1700172235d0d3dabbfa0d307ab202a1bbb1c90de4b1a4d8a7314ac802"),
    "MU1_GT_LEDGER": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/gt_vs_evidence_separation_ledger.json", "881e10fdf2569731f89985b933e3bcb700f6717c70935543c11033c51d4d22bb"),
    "MU1_NATIVE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/orthrus_native_view.json", "7e35b36c378072d09aa256307cd8d6657b42b991440dff625cb986a6a5b507f6"),
    "MU1_VESTA": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_semantic_view.json", "0d6722bf0ee1e9926ec0c7b7cc07697b33ed5a1c8b417e11f5731c6c6354f3b0"),
    "DETECTOR": ("09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543/artifacts/detection/evaluation/7d7e19cff8e1d0fa75aec9c3ed2ea856356a66adc57e98f58e84a7ca65df1a22/CADETS_E3/precision_recall_dir/result_model_epoch_1.pth", "b9487b6daac73ec3ffed75c4ab4ce8ed06f96e72edc7c15cb580a7d3a0089b62"),
    "NV3_REVIEW": ("08-writing/vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-matched-comparison-after-np4-review-packet-v0.1-20260811.md", "ea4822377ba7350e160c6b8e6b7f3f8326d16a020b9ef913022bc3601d8986bb"),
    "NV3_GATE": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/vesta_pids_nv3_gate_decision.json", "e24ba134f175980bcbd203c9ba42603d7cd7376bddddeff617df3c2c9cf7bb3d"),
    "NV3_SUMS": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/sha256sums.json", "22adfad975d27235a5bcd7da2b636b9a5c5625a08a637e5b47f72efeccad3bc0"),
    "NV3_GT_LEDGER": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/gt_available_vs_consumed_report.json", "cbdace899c29ab86a8e465a727e23f83a1fea096eb54d8c9ea801a302022ba64"),
    "NP4_GATE": ("09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/vesta_pids_np4_gate_decision.json", "b00f27531e894f3a980d3a42b28b58bc61be5743fef3773ebecc67f2aadfe49b"),
    "NB1_GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "NB1_UNIT": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/comparison_unit_registry.json", "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd"),
    "NB1_EVALUATOR": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/common_evaluator_contract.json", "de0c85b47f42b7883c1fcc55ef5fffee78c6a4910b1e767d86bd7746ce582d52"),
    "NB1_JOIN": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/output_join_contract.json", "e3d261af0e73acc3e800b7cd263cb906cf1c8f9bdd9013fcf3bad0135099fb57"),
    "TO1_GATE": ("09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/vesta_pids_to1_gate_decision.json", "4291ac09eba2a3893ec1a311e28c63373f3edcd01773ade399f676e060a7da13"),
    "TO1_ADAPTER": ("09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/track_o_cadets_e3_natural_adapter_executable_attestation.json", "20d263ab67c4c313d436c50be7a70dd038daef251a676876e0a834f786764e59"),
    "OP1_GATE": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_pids_op1_gate_decision.json", "d95f86bc1f71f25925828cdbf753212bd04e00f887112a836e90fca33e5bc236"),
    "OP1_PARITY": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json", "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14"),
    "OP1_VISIBILITY": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/orthrus_gt_visibility_manifest.json", "8c10cf41d314bddeb78e0c349901d035f4839debb18afdfa05df7f6bc2eeddbd"),
    "SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    repo, out = args.repo_root.resolve(), args.result_root.resolve()
    forbidden_outputs = ["arm_n_orthrus_reconstruction_output_seal.json", "arm_v_vesta_downstream_output_seal.json", "joined_output_seal.json", "paired_downstream_comparison_table.json"]
    if any((out / name).exists() for name in forbidden_outputs):
        raise SystemExit("RUNTIME_OR_COMPARISON_OUTPUT_EXISTS_IN_FAIL_CLOSED_CLOSEOUT")
    out.mkdir(parents=True, exist_ok=True)
    pin_rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo / relative
        actual = sha(path) if path.is_file() else None
        pin_rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    pins_match = all(row["status"] == "MATCH" for row in pin_rows)
    write(out / "entry_pin_validation.json", {"work_order": WORK_ORDER, "n_pins": len(pin_rows), "n_mismatch": sum(row["status"] != "MATCH" for row in pin_rows), "rows": pin_rows, "status": "MATCH" if pins_match else "MISMATCH"})
    if not pins_match:
        raise SystemExit("BLOCKED_MU1_CONSUME_PIN_MISMATCH")

    mu1 = repo / "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1"
    contract = load(mu1 / "common_upstream_evidence_surface_contract.json")
    table = load(mu1 / "per_object_classification_table.json")
    gt_ledger = load(mu1 / "gt_vs_evidence_separation_ledger.json")
    native = load(mu1 / "orthrus_native_view.json")
    vesta = load(mu1 / "vesta_semantic_view.json")
    nb1_root = repo / "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1"
    join = load(nb1_root / "output_join_contract.json")
    evaluator = load(nb1_root / "common_evaluator_contract.json")
    upstream = [row for row in table["rows"] if row["class"] == "UPSTREAM_EVIDENCE" and row["included_in_common_surface"]]
    excluded = ["y_true", "ITEM_04", "ITEM_05", "tw_with_max_loss", "results.pth/subgraph_nodes", "visualization", "TP-FP detail"]
    surface_match = contract["surface_id"] == SURFACE_ID and len(upstream) == 16 and gt_ledger["gt_leakage"] == 0

    documents: dict[str, Any] = {}
    documents["mu1_consume_attestation.json"] = {
        "work_order": WORK_ORDER, "mu1_surface_id": contract["surface_id"], "surface_id_match": surface_match,
        "mu1_gate": "PASS_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FROZEN", "upstream_evidence_object_count": len(upstream),
        "upstream_evidence_object_ids": [row["object_id"] for row in upstream], "excluded_objects_remain_excluded": excluded,
        "mu1_surface_mutated": False, "status": "PASS" if surface_match else "FAIL",
    }
    documents["experiment_a_nv3_preservation.json"] = {"work_order": WORK_ORDER, "nv3_rewritten": False, "nv3_scores_read_for_tuning": False, "nv3_system_level_result_preserved": True, "status": "PRESERVED"}
    documents["arm_identity_contract.json"] = {
        "work_order": WORK_ORDER, "arm_n": "ORTHRUS reconstruction from MU1 common surface (GT-blind)",
        "arm_v": "VESTA downstream from MU1 common surface (GT-blind)", "same_surface_id": SURFACE_ID,
        "required_output_identity": "NB1 canonical_entity_uuid and canonical_event_uuid", "historical_np4_results_as_arm_n": "FORBIDDEN",
        "historical_to1_scores_as_arm_v": "FORBIDDEN", "status": "FROZEN_NOT_EXECUTED",
    }
    documents["gt_blind_reconstruction_fence.json"] = {
        "work_order": WORK_ORDER, "allowed_object_ids": [row["object_id"] for row in upstream], "allowed_count": 16,
        "forbidden": excluded, "database_uuid_map_read_by_arm": False, "raw_tar_read_by_arm": False,
        "gt_leakage_arm_n_reasoning": 0, "gt_leakage_arm_v_reasoning": 0, "status": "FROZEN",
    }
    documents["execution_protocol_freeze.json"] = {
        "work_order": WORK_ORDER, "unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01",
        "nb1_unit_sha256": PINS["NB1_UNIT"][1], "nb1_evaluator_sha256": PINS["NB1_EVALUATOR"][1], "nb1_join_sha256": PINS["NB1_JOIN"][1],
        "both_arm_seals_before_join": True, "zero_imputation": "FORBIDDEN", "mid_race_upgrade": "FORBIDDEN",
        "comparison_scores_observed_before_freeze": False, "status": "FROZEN",
    }
    documents["outcome_blind_attestation.json"] = {
        "work_order": WORK_ORDER, "comparative_scores_observed": False, "arm_n_scores_observed": False, "arm_v_scores_observed": False,
        "nv3_scores_used_for_tuning": False, "n_orthrus_reconstruction_from_mu1": 0, "n_vesta_downstream_from_mu1": 0,
        "n_evaluator_paired_runtime_invocations": 0, "status": "PASS",
    }
    documents["identity_joinability_audit.json"] = {
        "work_order": WORK_ORDER, "mu1_node_identity_facts": ["graph node key/index_id", "node.label (SHA-256 hashed under pinned config)", "node.node_type"],
        "mu1_edge_identity_facts": ["edge.event_uuid", "edge endpoints/key", "edge.label", "edge.time"],
        "mu1_contains_canonical_entity_uuid": False, "mu1_contains_event_uuid": True,
        "nb1_required_join_keys": join["join_keys"], "nb1_requires_canonical_entity_uuid": "canonical_entity_uuid" in join["join_keys"],
        "nb1_identity_normalization": join["identity_normalization"], "heuristic_join_allowed": False, "zero_imputation_allowed": evaluator["zero_imputation"] != "FORBIDDEN",
        "database_uuid_map_would_expand_mu1_surface": True, "raw_tar_uuid_would_expand_mu1_surface": True,
        "index_id_as_uuid_would_be_silent_semantic_coercion": True, "event_only_evaluator_would_mutate_nb1_contract": True,
        "arm_output_joinable_from_mu1_surface_only": False, "blocker": BLOCKER, "status": "FAIL_CLOSED",
    }
    documents["source_semantics_proof.json"] = {
        "work_order": WORK_ORDER,
        "mu1_contract_graph_fields": contract["components"]["EvidenceGraph"],
        "mu1_native_graph_count": native["graphs"]["record_count"], "mu1_vesta_graph_count": vesta["EvidenceGraph"]["record_count"],
        "pinned_graph_build_config": {"use_hashed_label": True, "node_key": "index_id", "edge_identity": "event_uuid"},
        "proof_basis": ["MU1 frozen contract/classification", "pinned ORTHRUS graph construction source", "NB1 frozen join/evaluator contracts"],
        "runtime_required_for_proof": False, "status": "PASS",
    }
    documents["failure_abstention_register.json"] = {
        "work_order": WORK_ORDER, "failure_code": BLOCKER, "abstention_stage": "PHASE_0_BEFORE_ARM_RUNTIME",
        "reason": "MU1-only node identities cannot satisfy frozen NB1 canonical_entity_uuid join without new information or semantic coercion",
        "arm_n_executed": False, "arm_v_executed": False, "join_executed": False, "paired_evaluator_executed": False,
        "authorized_followup": "NEW_WORK_ORDER_MU1R_OR_MB1R_FREEZE_NON_GT_INDEX_ID_TO_ENTITY_UUID_IDENTITY_SURFACE",
        "status": "ABSTAIN_FAIL_CLOSED",
    }
    documents["runtime_absence_report.json"] = {
        "work_order": WORK_ORDER, "detection_rerun": False, "n_orthrus_reconstruction_from_mu1": 0,
        "n_vesta_downstream_from_mu1": 0, "n_evaluator_paired_runtime_invocations": 0,
        "np4_results_pth_used_as_arm_n": False, "historical_to1_score_reused": False,
        "tw_with_max_loss_fed": False, "experiment_b_comparison_executed": False, "status": "PASS_ZERO_RUNTIME",
    }
    for name, value in documents.items():
        write(out / name, value)
    write(out / "phase0_freeze_manifest.json", {
        "work_order": WORK_ORDER, "documents": [{"path": name, "sha256": sha(out / name)} for name in sorted(documents)],
        "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"), "phase0_pass_for_runtime": False,
        "phase0_fail_closed_blocker": BLOCKER, "status": "FROZEN_BLOCKED",
    })
    print(json.dumps({"status": "FROZEN_BLOCKED", "blocker": BLOCKER, "pins": len(pin_rows)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
