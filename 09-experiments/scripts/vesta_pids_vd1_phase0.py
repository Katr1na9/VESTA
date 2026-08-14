from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-vd1-mb1r-arm-v-zero-recall-stage-funnel-diagnosis-v0.1"
MB1R_ROOT = Path("09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1")
OUT_REL = Path("09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1")
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"

DIRECT_PINS = {
    "MB1R_REVIEW": ("08-writing/vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-review-packet-v0.1-20260813.md", "0ea257a258ea67b0b515dc8fd975cd0360b80e51017dbc9e60b01a09f77de010"),
    "MB1R_GATE": (str(MB1R_ROOT / "vesta_pids_mb1r_gate_decision.json"), "bbfd1b1e6e79793e2467911771bdced22c15c49f2452a27920edfd77d24960a7"),
    "MB1R_SUMS": (str(MB1R_ROOT / "sha256sums.json"), "64e51ce263bf68cdb8893e96ead1ee2fc4cf2ad88400cc30af47a80e9fbd6942"),
    "PAIRED_TABLE": (str(MB1R_ROOT / "paired_downstream_comparison_table.json"), "ee709ce2eb1a11b646a9744d9b7a578090e695b439a24c1cbc93431431b74d28"),
    "ARM_V_SEAL": (str(MB1R_ROOT / "arm_v_vesta_downstream_output_seal.json"), "c177dfe62cff3ab9d8ee361a6ada4479197fe987c248e1b1215e615c28a2f574"),
    "ARM_V_OUTPUT": (str(MB1R_ROOT / "arm_v_output.json"), "f38589c1e1dc129dcb7b774ddb6345d8be40a68f7c1db535ca68c80afdba870c"),
    "ARM_V_BIND": (str(MB1R_ROOT / "arm_v_input_bind_report.json"), "5c034a91f1c4b8768ff1b608330cb6207db35f6a358340ea591224cf3c8e4913"),
    "MATCHED_INPUT": (str(MB1R_ROOT / "matched_input_attestation.json"), "a164269af25afdf0e227794b0d1017eb0b14e0a89a5af70aada20ee5cc3ea23d"),
    "EFFECT_LEDGER": (str(MB1R_ROOT / "effect_separation_ledger.json"), "60377c5acda74843b5d278f66416e236d516e69f89b632f1d8b565443651dd62"),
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    args = parser.parse_args()
    repo = args.repo_root.resolve()
    out = repo / OUT_REL
    mb1r = repo / MB1R_ROOT
    rows = []
    for pin_id, (relative, expected) in DIRECT_PINS.items():
        actual = sha(repo / relative)
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected,
                     "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    inherited = load(mb1r / "entry_pin_validation.json")
    for row in inherited["rows"]:
        if row["pin_id"] == "ORTHRUS_HEAD":
            actual = subprocess.check_output(["git", "-C", str(repo / row["path"]), "rev-parse", "HEAD"], text=True).strip()
        else:
            actual = sha(repo / row["path"])
        rows.append({"pin_id": "INHERITED_" + row["pin_id"], "path": row["path"],
                     "expected_sha256": row["expected_sha256"], "actual_sha256": actual,
                     "status": "MATCH" if actual == row["expected_sha256"] else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    write(out / "entry_pin_validation.json", {"work_order": WORK_ORDER, "rows": rows,
          "n_pins": len(rows), "n_mismatch": mismatch, "status": "MATCH" if mismatch == 0 else "MISMATCH"})
    if mismatch:
        return 2

    arm = load(mb1r / "arm_v_output.json")
    table = load(mb1r / "paired_downstream_comparison_table.json")
    shared = load(mb1r / "shared_gt_free_projection_report.json")
    documents = {
        "mb1r_preservation.json": {
            "work_order": WORK_ORDER, "mb1r_gate": "PASS_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_SEALED",
            "arm_v_output_sha256": sha(mb1r / "arm_v_output.json"), "arm_v_arm_seal": arm["arm_seal"],
            "predicted_nodes": table["track_o"]["attack_node_precision_recall"]["predicted"],
            "true_positive": table["track_o"]["attack_node_precision_recall"]["true_positive"],
            "truth": table["track_o"]["attack_node_precision_recall"]["truth"],
            "precision": table["track_o"]["attack_node_precision_recall"]["precision"],
            "recall": table["track_o"]["attack_node_precision_recall"]["recall"],
            "mb1r_bytes_mutated": False, "status": "PASS_PRESERVED",
        },
        "arm_v_path_identity_freeze.json": {
            "work_order": WORK_ORDER, "mechanism_id": "VESTA_DETERMINISTIC_POI_ADJACENT_DIRECT_DEPENDENCY",
            "track_o_status": "VESTA_MU1_DIRECT_DEPENDENCY_RECONSTRUCTED", "poi_policy": "MU1_Y_HAT_EQ_1",
            "n_pois": shared["n_pois"], "projection_sha256": shared["projection_sha256"],
            "graph_manifest_sha256": sha(mb1r / "shared_mu1_graph_manifest.json"),
            "binding_sha256": BINDING_SHA, "binding_use": "POST_SELECTION_OUTPUT_IDENTITY_PROJECTION_ONLY",
            "selection_rule": "PER_PARTITION_MIN(timestamp,event_uuid,src_index_id,dst_index_id)",
            "arm_seal": arm["arm_seal"], "arm_output_sha256": sha(mb1r / "arm_v_output.json"), "status": "FROZEN",
        },
        "diagnostic_gt_overlay_fence.json": {
            "work_order": WORK_ORDER, "overlay_stage": "F_POST_SEAL_ONLY", "gt_uuid_rows_read_before_freeze": False,
            "may_control_poi": False, "may_control_reachability": False, "may_control_candidates": False,
            "may_control_selection": False, "may_control_retune": False, "purpose": "EARLIEST_LOSS_CLASSIFICATION_ONLY",
            "status": "FROZEN",
        },
        "no_retune_attestation.json": {
            "work_order": WORK_ORDER, "algorithm_change_authorized": False, "threshold_change_authorized": False,
            "poi_policy_change_authorized": False, "ht2_enablement_authorized": False,
            "mb1r_rerun_for_tuning_authorized": False, "detection_rerun_authorized": False,
            "superiority_authorized": False, "status": "FROZEN_NO_RETUNE",
        },
        "outcome_blind_stage_plan.json": {
            "work_order": WORK_ORDER, "frozen_before_gt_uuid_overlay": True,
            "known_aggregate_seal_facts_only": {"truth_nodes": 72, "sealed_true_positive": 0},
            "stages": [
                {"stage_id": "A", "name": "MU1_EVIDENCE_ADMITTED", "count_unit": "unique_index_id_nodes_in_333_bound_graphs"},
                {"stage_id": "B", "name": "POI_ADJACENT_REACHABLE", "count_unit": "unique_index_id_nodes_incident_to_any_fixed_POI_adjacent_edge"},
                {"stage_id": "C", "name": "DIRECT_DEPENDENCY_CANDIDATES", "count_unit": "POI_adjacent_edge_candidate_occurrences"},
                {"stage_id": "D", "name": "HYPOTHESIS_COMPETITION_OBJECTS", "count_unit": "actual_objects_or_invocations_on_natural_path"},
                {"stage_id": "E", "name": "FINAL_EMIT", "count_unit": "unique_canonical_entity_uuid_nodes_and_event_edges"},
                {"stage_id": "F", "name": "POST_SEAL_GT_HITS", "count_unit": "emitted_node_intersection_with_registered_GT"},
            ],
            "loss_precedence": ["NEVER_IN_MU1_BOUND_GRAPH", "IN_GRAPH_BUT_NOT_REACHABLE_FROM_POI",
                                "REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE", "REACHABLE_BUT_NEVER_HYPOTHESIZED",
                                "HYPOTHESIZED_BUT_LOST_IN_COMPETITION", "SELECTED_BUT_JOIN_OR_IDENTITY_FAILED",
                                "EMITTED_AND_IN_GT"],
            "absent_stage_rule": "D_ABSENT_FROM_NATURAL_PATH_IS_ARCHITECTURE_NONPARTICIPATION_NOT_A_FILTER_STAGE",
            "candidate_loss_rule": "B_OR_C_GT_NODE_NOT_IN_E_IS_REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE",
            "first_irreversible_rule": "EARLIEST_STAGE_WITH_ZERO_SURVIVING_GT_NODES_AFTER_POST_SEAL_OVERLAY",
            "status": "FROZEN",
        },
    }
    manifest_rows = []
    for name, value in documents.items():
        write(out / name, value)
        manifest_rows.append({"path": name, "sha256": sha(out / name)})
    write(out / "phase0_freeze_manifest.json", {"work_order": WORK_ORDER, "documents": manifest_rows,
          "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"),
          "runtime_counters_at_freeze": {"diagnostic_replays": 0, "mb1r_comparison_reruns": 0,
                                         "arm_v_retune_edits": 0, "detection_reruns": 0},
          "phase0_pass_for_diagnosis": True, "status": "FROZEN_PASS"})
    print(json.dumps({"status": "FROZEN_PASS", "pins": len(rows), "documents": len(documents)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
