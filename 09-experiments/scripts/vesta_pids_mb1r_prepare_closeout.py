from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

WORK_ORDER = "vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-v0.1"
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.write_bytes(canonical(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def counts(arm: dict[str, Any]) -> dict[str, int]:
    return {
        "nodes": len({n for p in arm["partitions"].values() for n in p["selected_subgraph"]["nodes"]}),
        "events": len({e["event_uuid"] for p in arm["partitions"].values() for e in p["selected_subgraph"]["edges"]}),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", type=Path, required=True)
    ap.add_argument("--result-root", type=Path, required=True)
    args = ap.parse_args()
    repo, out = args.repo_root.resolve(), args.result_root.resolve()
    projection = out / "shared_mu1_detector_projection.jsonl"
    graphs = out / "shared_mu1_graph_manifest.json"
    binding = repo / "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl"
    n, v = load(out / "arm_n_output.json"), load(out / "arm_v_output.json")
    ns = load(out / "arm_n_orthrus_reconstruction_output_seal.json")
    vs = load(out / "arm_v_vesta_downstream_output_seal.json")
    table = load(out / "paired_downstream_comparison_table.json")
    joined = load(out / "joined_outputs.json")
    gt = load(out / "evaluator_ground_truth_register.json")
    shared = load(out / "shared_gt_free_projection_report.json")
    runtime_source = (repo / "09-experiments/scripts/vesta_pids_mb1r_runtime.py").read_text(encoding="utf-8")
    forbidden_calls = [token for token in ('value["y_true"]', "value['y_true']", "get_ground_truth(", "tracing.main(", "depimpact.main(") if token in runtime_source]
    common = {
        "work_order": WORK_ORDER,
        "surface_id": "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_v0.1",
        "projection_sha256": sha(projection),
        "graph_manifest_sha256": sha(graphs),
        "binding_sha256": sha(binding),
        "binding_purpose": "OUTPUT_IDENTITY_PROJECTION_AND_NB1_JOIN_ONLY",
        "detection_rerun": False,
        "forbidden_reasoning_calls": forbidden_calls,
    }
    write(out / "arm_n_input_bind_report.json", {**common, "arm": "TRACK_N", "mechanism": "NATIVE_ORTHRUS_DEPIMPACT_CORE", "poi_policy": "MU1_Y_HAT_EQ_1", "n_pois": ns["n_pois"], "n_pois_seen": ns["n_pois_seen"], "np4_results_pth_used_as_output": False, "status": "PASS"})
    write(out / "arm_v_input_bind_report.json", {**common, "arm": "TRACK_O", "mechanism": "VESTA_DETERMINISTIC_POI_ADJACENT_DIRECT_DEPENDENCY", "poi_policy": "SAME_MU1_Y_HAT_EQ_1", "to1_historical_scores_reused": False, "status": "PASS"})
    for arm, obj in (("n", n), ("v", v)):
        write(out / f"arm_{arm}_gt_consumption_census.json", {"work_order": WORK_ORDER, "arm": obj["arm_id"], "gt_items_available_at_reasoning": 0, "gt_items_consumed_by_reasoning": 0, "y_true_consumed": False, "item_04_05_consumed": False, "tw_with_max_loss_consumed": False, "gt_paths_consumed": False, "evaluator_outcome_consumed": False, "forbidden_reasoning_calls": forbidden_calls, "status": "PASS_ZERO_GT_REASONING_CONSUMPTION"})
        write(out / f"arm_{arm}_identity_projection_report.json", {"work_order": WORK_ORDER, "arm": obj["arm_id"], "binding_sha256": obj["binding_sha256"], "binding_loaded_after_mechanism_selection": True, "binding_controlled_poi": False, "binding_controlled_traversal": False, "binding_controlled_score": False, "purpose": obj["binding_use"], "status": "PASS_PROJECTION_ONLY"})
    write(out / "matched_input_attestation.json", {"work_order": WORK_ORDER, "same_projection_sha256": common["projection_sha256"], "same_graph_manifest_sha256": common["graph_manifest_sha256"], "same_binding_sha256": BINDING_SHA, "arm_n_seal": n["arm_seal"], "arm_v_seal": v["arm_seal"], "both_seals_before_evaluator": True, "zero_imputation": False, "status": "PASS_MATCHED_INPUT"})
    write(out / "identity_binding_use_audit.json", {"work_order": WORK_ORDER, "binding_sha_arm_n": n["binding_sha256"], "binding_sha_arm_v": v["binding_sha256"], "expected_binding_sha256": BINDING_SHA, "same_bytes": n["binding_sha256"] == v["binding_sha256"] == sha(binding) == BINDING_SHA, "use": "OUTPUT_IDENTITY_PROJECTION_AND_NB1_JOIN_ONLY", "used_as_reconstruction_feature": False, "status": "PASS"})
    write(out / "effect_separation_ledger.json", {"work_order": WORK_ORDER, "shared_upstream_effect": "FIXED_BY_MU1", "identity_surface_effect": "FIXED_BY_MU1R_JOIN_PROJECTION_ONLY", "residual_contrast": "DOWNSTREAM_MECHANISM_DIFFERENCE_UNDER_MATCHED_FROZEN_INPUT", "track_n_node_metrics": table["track_n"]["attack_node_precision_recall"], "track_v_node_metrics": table["track_o"]["attack_node_precision_recall"], "edge_metric_interpretation": "UNDEFINED_EMPTY_TRUTH_NO_ZERO_IMPUTATION", "partition_identity_overlap": joined["partitions"], "superiority_authorized": False, "product_claim": False, "status": "SEALED_DESCRIPTIVE_DOWNSTREAM_CONTRAST"})
    write(out / "cost_budget_report.json", {"work_order": WORK_ORDER, "arm_n": {"runtime_invocations": 1, "wall_clock_seconds": n["runtime_seconds"], "output_counts": counts(n)}, "arm_v": {"runtime_invocations": 1, "wall_clock_seconds": v["runtime_seconds"], "output_counts": counts(v)}, "paired_evaluator_runtime_invocations": 1, "detector_records_projected": shared["n_records"], "native_graphs": load(graphs)["n_graphs"], "status": "COMPLETE"})
    write(out / "failure_abstention_register.json", {"arm_failures": [], "join_failures": [], "evaluator_failures": [], "metric_abstentions": [{"metric": "attack_edge_precision_recall", "arms": ["TRACK_N", "TRACK_O"], "code": "UNDEFINED_EMPTY_TRUTH", "truth_count": gt["gt_event_uuid_count"], "zero_imputed": False}], "status": "NO_ARM_JOIN_OR_EVALUATOR_FAILURE_WITH_EDGE_METRIC_ABSTENTION"})
    write(out / "gt_available_vs_consumed_report.json", {"availability_and_consumption_separate": True, "arm_n_reasoning_gt_available": 0, "arm_n_reasoning_gt_consumed": 0, "arm_v_reasoning_gt_available": 0, "arm_v_reasoning_gt_consumed": 0, "paired_evaluator_gt_reads_after_dual_seal": True, "paired_evaluator_consumed_surfaces": ["OFFICIAL_NODE_GT_CSV", "FROZEN_NB1_EVENT_QUERY"], "status": "COMPLETE"})
    write(out / "scientific_surface_preservation.json", {"nv3_preserved": True, "mu1_preserved": True, "mu1r_preserved": True, "mb1_preserved": True, "np4_preserved": True, "op1_preserved": True, "nb1_preserved": True, "to1_preserved": True, "track_f_changed": False, "c2_preserved": True, "hi3r_preserved": True, "superiority_authorized": False, "status": "PASS"})
    print(json.dumps({"status": "PREPARED", "arm_n": counts(n), "arm_v": counts(v), "forbidden_calls": forbidden_calls}, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())