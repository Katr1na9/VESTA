from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-v0.1"
RESULT_NAME = "VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
MU1_SURFACE = "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_v0.1"
EXTENDED_SURFACE = "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_PLUS_IDENTITY_v0.1"
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
ORTHRUS_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"


PINS: dict[str, tuple[str, str]] = {
    "MU1R_REVIEW": ("08-writing/vesta-pids-mu1r-non-gt-index-id-entity-uuid-identity-surface-freeze-review-packet-v0.1-20260813.md", "5e9f5a72cf76fccfb9f085cc2e7d4ffd06bbb2209038a8153ab62c33e2724081"),
    "MU1R_GATE": ("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/vesta_pids_mu1r_gate_decision.json", "28103205ee5cd13eb590401bf19b85a90bbb7956340a3cd3f6fb03e8ceca37a4"),
    "MU1R_SUMS": ("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/sha256sums.json", "973e91ae4ab6016434d4f26116928addafa403d7c697632d73f663d9ca928a28"),
    "MU1R_BINDING": ("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl", BINDING_SHA),
    "MU1R_BINDING_CONTRACT": ("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_contract.json", "e8fe61bf7cb7267fa5db861d28d883012102216eddfadf945bf31133bc59797d"),
    "MU1R_EXTENDED_SURFACE": ("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/mu1_plus_identity_extended_surface_contract.json", "6355274efb6faeaff5dfd282b65e203e93d45a15f6be55625797a2652b8ccfca"),
    "MU1_REVIEW": ("08-writing/vesta-pids-mu1-matched-upstream-evidence-surface-freeze-review-packet-v0.1-20260813.md", "7d482a87f4b2555ba4f2a285d59a6f5c22e5d17c7307bebed32f1dbeb758c496"),
    "MU1_GATE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1_CONTRACT": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/common_upstream_evidence_surface_contract.json", "818e20a38a61a9394177d593bb4c215e065acc889a0b3bd93abc86b605037c7e"),
    "MU1_CLASSIFICATION": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/per_object_classification_table.json", "0f42af1700172235d0d3dabbfa0d307ab202a1bbb1c90de4b1a4d8a7314ac802"),
    "MU1_NATIVE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/orthrus_native_view.json", "7e35b36c378072d09aa256307cd8d6657b42b991440dff625cb986a6a5b507f6"),
    "MB1_REVIEW": ("08-writing/vesta-pids-mb1-matched-input-downstream-mechanism-comparison-after-mu1-review-packet-v0.1-20260813.md", "67d938c685312fe835c3675eaf1a581d983738fd365707e0e42d8e75720159e4"),
    "MB1_GATE": ("09-experiments/results/VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1/vesta_pids_mb1_gate_decision.json", "05607d000c7408c78de2d9b68593a02aa52ce402f40c289ab9800de923df16e6"),
    "NV3_GATE": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/vesta_pids_nv3_gate_decision.json", "e24ba134f175980bcbd203c9ba42603d7cd7376bddddeff617df3c2c9cf7bb3d"),
    "NV3_SUMS": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/sha256sums.json", "22adfad975d27235a5bcd7da2b636b9a5c5625a08a637e5b47f72efeccad3bc0"),
    "NP4_GATE": ("09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/vesta_pids_np4_gate_decision.json", "b00f27531e894f3a980d3a42b28b58bc61be5743fef3773ebecc67f2aadfe49b"),
    "NB1_GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "NB1_UNIT": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/comparison_unit_registry.json", "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd"),
    "NB1_EVALUATOR": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/common_evaluator_contract.json", "de0c85b47f42b7883c1fcc55ef5fffee78c6a4910b1e767d86bd7746ce582d52"),
    "NB1_JOIN": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/output_join_contract.json", "e3d261af0e73acc3e800b7cd263cb906cf1c8f9bdd9013fcf3bad0135099fb57"),
    "TO1_GATE": ("09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/vesta_pids_to1_gate_decision.json", "4291ac09eba2a3893ec1a311e28c63373f3edcd01773ade399f676e060a7da13"),
    "TO1_ADAPTER": ("09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/track_o_cadets_e3_natural_adapter_executable_attestation.json", "20d263ab67c4c313d436c50be7a70dd038daef251a676876e0a834f786764e59"),
    "OP1_GATE": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_pids_op1_gate_decision.json", "d95f86bc1f71f25925828cdbf753212bd04e00f887112a836e90fca33e5bc236"),
    "OP1_VISIBILITY": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/orthrus_gt_visibility_manifest.json", "8c10cf41d314bddeb78e0c349901d035f4839debb18afdfa05df7f6bc2eeddbd"),
    "DETECTOR": ("09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543/artifacts/detection/evaluation/7d7e19cff8e1d0fa75aec9c3ed2ea856356a66adc57e98f58e84a7ca65df1a22/CADETS_E3/precision_recall_dir/result_model_epoch_1.pth", "b9487b6daac73ec3ffed75c4ab4ce8ed06f96e72edc7c15cb580a7d3a0089b62"),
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
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo / relative
        actual = sha(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected,
                     "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    orthrus = repo / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    head = subprocess.run(["git", "-C", str(orthrus), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()
    rows.append({"pin_id": "ORTHRUS_HEAD", "path": str(orthrus.relative_to(repo)).replace("\\", "/"),
                 "expected_sha256": ORTHRUS_HEAD, "actual_sha256": head,
                 "status": "MATCH" if head == ORTHRUS_HEAD else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch, "rows": rows,
            "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def phase0(repo: Path, out: Path) -> None:
    forbidden = ["arm_n_orthrus_reconstruction_output_seal.json", "arm_v_vesta_downstream_output_seal.json",
                 "joined_output_seal.json", "paired_downstream_comparison_table.json"]
    if any((out / name).exists() for name in forbidden):
        raise SystemExit("RUNTIME_OUTPUT_EXISTS_BEFORE_PHASE0")
    out.mkdir(parents=True, exist_ok=True)
    pins = validate_pins(repo)
    write(out / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("BLOCKED_MU1_OR_MU1R_CONSUME_PIN_MISMATCH")
    mu1r_root = repo / "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
    mu1_root = repo / "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1"
    mb1_root = repo / "09-experiments/results/VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1"
    nb1_root = repo / "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1"
    binding_contract = load(mu1r_root / "index_id_to_entity_uuid_binding_contract.json")
    extended = load(mu1r_root / "mu1_plus_identity_extended_surface_contract.json")
    coverage = load(mu1r_root / "binding_completeness_report.json")
    mu1 = load(mu1_root / "common_upstream_evidence_surface_contract.json")
    nb1_join = load(nb1_root / "output_join_contract.json")
    nb1_eval = load(nb1_root / "common_evaluator_contract.json")
    mb1_gate = load(mb1_root / "vesta_pids_mb1_gate_decision.json")
    consume_ok = (mu1["surface_id"] == MU1_SURFACE and extended["surface_id"] == EXTENDED_SURFACE
                  and binding_contract["binding_table_sha256"] == BINDING_SHA
                  and coverage["status"] == "PASS" and coverage["n_missing_required"] == 0)
    docs: dict[str, Any] = {}
    docs["mu1_mu1r_consume_attestation.json"] = {
        "work_order": WORK_ORDER, "mu1_surface_id": mu1["surface_id"], "extended_surface_id": extended["surface_id"],
        "binding_sha256": binding_contract["binding_table_sha256"], "n_binding_pairs": binding_contract["n_binding_pairs"],
        "n_required_nodes": coverage["n_mu1_nodes_required"], "n_mapped_nodes": coverage["n_mu1_nodes_mapped"],
        "excluded_remain_excluded": ["y_true", "ITEM_04", "ITEM_05", "tw_with_max_loss", "path", "cmd"],
        "mu1_bytes_rewritten": False, "mu1r_binding_rewritten": False, "status": "PASS" if consume_ok else "FAIL",
    }
    docs["joinability_reaffirmation.json"] = {
        "work_order": WORK_ORDER, "historical_mb1_blocker": mb1_gate["vesta_pids_mb1_gate"],
        "nb1_requires_canonical_entity_uuid": "canonical_entity_uuid" in nb1_join["join_keys"],
        "mu1_contains_canonical_entity_uuid": False, "mu1r_supplies_complete_canonical_entity_uuid": coverage["n_missing_required"] == 0,
        "binding_sha256": BINDING_SHA, "heuristic_join": False, "zero_imputation": False,
        "index_id_as_uuid_coercion": False, "resolved_only_by_mu1r_binding": True,
        "joinability_reaffirmed": consume_ok and "canonical_entity_uuid" in nb1_join["join_keys"],
        "status": "PASS" if consume_ok and "canonical_entity_uuid" in nb1_join["join_keys"] else "FAIL",
    }
    docs["experiment_a_nv3_preservation.json"] = {"work_order": WORK_ORDER, "nv3_rewritten": False,
        "nv3_scores_read_for_tuning": False, "experiment_a_preserved": True, "status": "PRESERVED"}
    docs["mb1_historical_preservation.json"] = {"work_order": WORK_ORDER, "historical_gate": mb1_gate["vesta_pids_mb1_gate"],
        "historical_success_criterion": mb1_gate["success_criterion"], "mb1_rewritten": False, "status": "PRESERVED"}
    docs["arm_identity_contract.json"] = {
        "work_order": WORK_ORDER, "arm_n": "ORTHRUS_DEPIMPACT_FROM_MU1_GT_FREE_PROJECTION",
        "arm_v": "VESTA_DIRECT_DEPENDENCY_FROM_SAME_MU1_EVIDENCE_GRAPHS",
        "shared_mu1_surface_id": MU1_SURFACE, "shared_extended_surface_id": EXTENDED_SURFACE,
        "binding_sha_arm_n": BINDING_SHA, "binding_sha_arm_v": BINDING_SHA,
        "binding_use": "POST_MECHANISM_OUTPUT_IDENTITY_PROJECTION_AND_NB1_JOIN_ONLY",
        "np4_results_pth_as_arm_n": "FORBIDDEN", "to1_historical_scores_as_arm_v": "FORBIDDEN",
        "detector_projection_fields": ["node_id", "score", "y_hat"], "status": "FROZEN_NOT_EXECUTED",
    }
    docs["gt_blind_and_identity_purpose_fence.json"] = {
        "work_order": WORK_ORDER, "arm_reasoning_allowed": "MU1_UPSTREAM_EVIDENCE_ONLY",
        "forbidden_reasoning_fields": ["y_true", "ITEM_04", "ITEM_05", "tw_with_max_loss", "GT paths", "evaluator outcomes"],
        "binding_may_control_poi": False, "binding_may_control_traversal": False, "binding_may_control_score": False,
        "binding_query_stage": "AFTER_MECHANISM_SELECTION_BEFORE_OUTPUT_SEAL", "gt_leakage_arm_n_reasoning": 0,
        "gt_leakage_arm_v_reasoning": 0, "status": "FROZEN",
    }
    docs["execution_protocol_freeze.json"] = {
        "work_order": WORK_ORDER, "unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01",
        "partitions": ["graph_6", "graph_11", "graph_12", "graph_13"],
        "nb1_unit_sha256": PINS["NB1_UNIT"][1], "nb1_evaluator_sha256": PINS["NB1_EVALUATOR"][1],
        "nb1_join_sha256": PINS["NB1_JOIN"][1], "both_arm_seals_before_join": True,
        "zero_imputation": nb1_eval["zero_imputation"], "mid_race_upgrade": "FORBIDDEN",
        "arm_n_runtime_limit": 1, "arm_v_runtime_limit": 1, "paired_evaluator_runtime_limit": 1,
        "status": "FROZEN_NOT_EXECUTED",
    }
    docs["outcome_blind_attestation.json"] = {
        "work_order": WORK_ORDER, "comparison_scores_observed_before_freeze": False,
        "arm_n_output_observed_before_freeze": False, "arm_v_output_observed_before_freeze": False,
        "nv3_scores_used_for_tuning": False, "n_orthrus_reconstruction_from_mu1": 0,
        "n_vesta_downstream_from_mu1": 0, "n_evaluator_paired_runtime_invocations": 0,
        "detection_rerun": False, "status": "PASS",
    }
    if not all(doc["status"] in {"PASS", "PRESERVED", "FROZEN", "FROZEN_NOT_EXECUTED"} for doc in docs.values()):
        raise SystemExit("BLOCKED_PHASE0_DOCUMENT_FAILURE")
    for name, value in docs.items():
        write(out / name, value)
    write(out / "phase0_freeze_manifest.json", {
        "work_order": WORK_ORDER, "documents": [{"path": name, "sha256": sha(out / name)} for name in sorted(docs)],
        "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"), "phase0_pass_for_runtime": True,
        "runtime_invocations_at_freeze": {"arm_n": 0, "arm_v": 0, "evaluator": 0}, "status": "FROZEN_PASS",
    })


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    phase0(repo, out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
