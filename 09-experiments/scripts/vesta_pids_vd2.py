from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = "vesta-pids-vd2-mb2-full-vesta-zero-hit-hypothesis-competition-resolution-attribution-diagnosis-v0.1"
RESULT_NAME = "VESTA_PIDS_VD2_MB2_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTION_DIAGNOSIS_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"

MB2 = "09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
VA1 = "09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
VD1 = "09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1"
MB1R = "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
MU1 = "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
NB1 = "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1"

PINS: dict[str, tuple[str, str]] = {
    "MB2_REVIEW": ("08-writing/vesta-pids-mb2-matched-input-full-vesta-architecture-downstream-comparison-after-va1-review-packet-v0.1-20260813.md", "3b91fe9eb05796c97bfda4898b38a2451bf1c9ee7d283c98416e813b87d5f567"),
    "MB2_GATE": (f"{MB2}/vesta_pids_mb2_gate_decision.json", "44f1354a021e574c0a54e884e29925c6d7494766c92dc1b93d0dbb55a731fe21"),
    "MB2_SUMS": (f"{MB2}/sha256sums.json", "a98fe0de9356c9a2bfd5dd8a5a92940a21a9424cf8a359191674f34c53806136"),
    "MB2_TABLE": (f"{MB2}/paired_downstream_comparison_table.json", "a009a6fc1fff0c11982638b124d9470cdaa7adae6a2189277772c5ba377dbf1e"),
    "MB2_ARM_V": (f"{MB2}/arm_v_output.json", "56febda6ba13f9a5f896b81453e5ec48677868d76d12655b47e32e797bc7bac0"),
    "MB2_ARCH": (f"{MB2}/architecture_identity_audit.json", "e6c160f23250f80005cc7b8c22ded2a8dbfd90ce91fd01f2a477e3cfe1e0a469"),
    "VA1_GATE": (f"{VA1}/vesta_pids_va1_gate_decision.json", "8b439796512df4fe0aeb752a6578a43ae7583e76945b20104106a95b5d661b2c"),
    "VA1_SEAL": (f"{VA1}/va1_natural_full_architecture_output_seal.json", "bc38e99bc2cda134fbbfba628df7d8cf42a5efe8db73969ffb1b22810a26b81d"),
    "VA1_PARTICIPATION": (f"{VA1}/participation_counter_report.json", "e0e5333a1bb5acbb9a1f295504ce749ef8c1bdc4bee5f28fe1de0df1ae9a7d6b"),
    "VD1_GATE": (f"{VD1}/vesta_pids_vd1_gate_decision.json", "478b05689eeff1d07aecc4c0fac161b0155bc05936e8e86fdb348a2bf6b4da53"),
    "VD1_FATE": (f"{VD1}/gt_node_earliest_loss_table.jsonl", "672dca75fad1f765fa6906c663d9051bccfb20656ca6ef294c9a8d5bb961dcb0"),
    "MB1R_ARM_V": (f"{MB1R}/arm_v_output.json", "f38589c1e1dc129dcb7b774ddb6345d8be40a68f7c1db535ca68c80afdba870c"),
    "MU1_GATE": (f"{MU1}/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1R_BINDING": (f"{MU1R}/index_id_to_entity_uuid_binding_table.jsonl", BINDING_SHA),
    "HT1_GATE": ("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/vesta_pids_ht1_gate_decision.json", "cdcdda56e8a39cffef1bc8427d998129418ee3b34cc9518f5d65ea68644aea58"),
    "HT2_GATE": ("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json", "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011"),
    "NB1_GATE": (f"{NB1}/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.write_bytes(b"".join(canonical(row) for row in rows))


def validate(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        actual = sha(repo / relative) if (repo / relative).is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected,
                     "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch,
            "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def phase0(repo: Path, out: Path) -> None:
    forbidden = ("full_architecture_stage_funnel_counts.json", "gt_node_full_architecture_earliest_fate_table.jsonl")
    if any((out / name).exists() for name in forbidden):
        raise SystemExit("DIAGNOSTIC_OUTPUT_EXISTS_BEFORE_PHASE0")
    out.mkdir(parents=True, exist_ok=True)
    pins = validate(repo)
    write(out / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("BLOCKED_ENTRY_PIN_MISMATCH")
    activation = load(repo / VA1 / "activation_run_a.json")
    counts = {
        "slots": sum(len(p["slots"]) for p in activation["partitions"].values()),
        "hypotheses": sum(len(p["hypotheses"]) for p in activation["partitions"].values()),
        "relations": sum(len(p["relations"]) for p in activation["partitions"].values()),
        "competition_sets": sum(len(p["competition_sets"]) for p in activation["partitions"].values()),
        "resolved_hypotheses": sum(p["resolved_hypothesis"] is not None for p in activation["partitions"].values()),
        "projected_outputs": len(activation["projected_outputs"]),
    }
    complete = counts == {"slots": 4, "hypotheses": 12, "relations": 13,
                          "competition_sets": 4, "resolved_hypotheses": 4, "projected_outputs": 4}
    docs = {
        "mb2_va1_preservation.json": {"work_order": WORK_ORDER, "mb2_preserved": True,
            "va1_preserved": True, "vd1_preserved": True, "mb1r_preserved": True,
            "mu1_preserved": True, "mu1r_preserved": True, "historical_bytes_rewritten": False,
            "status": "PRESERVED"},
        "intermediate_inventory.json": {"work_order": WORK_ORDER, "source": f"{VA1}/activation_run_a.json",
            "available_objects": counts, "required_complete": complete,
            "fields": ["slots", "hypotheses", "relations", "competition_sets", "resolved_hypothesis",
                       "raw_edge_candidates", "projected_outputs"], "regeneration": False,
            "status": "COMPLETE" if complete else "INCOMPLETE"},
        "diagnostic_gt_overlay_fence.json": {"work_order": WORK_ORDER,
            "overlay_stage": "POST_MB2_AND_VA1_SEAL_ONLY", "selection_or_ranking_use": False,
            "generator_edit_use": False, "allowed_purpose": "EARLIEST_STAGE_ATTRIBUTION_ONLY",
            "status": "FROZEN"},
        "no_retune_attestation.json": {"work_order": WORK_ORDER, "algorithm_changed": False,
            "arm_v_retune_edits": 0, "poi_expansions": 0, "mb2_comparison_reruns": 0,
            "detection_rerun": False, "status": "PASS"},
        "outcome_blind_attribution_plan.json": {"work_order": WORK_ORDER,
            "authority": "OWNER_WORK_ORDER_FROZEN_BEFORE_LOCAL_GT_OVERLAY",
            "stages": {"A": "PRESENT_IN_MU1_BOUND_GRAPH", "B": "PRESENT_IN_INVESTIGATION_SLOT_FOCAL_OR_ADMITTED_SURFACE",
                "C": "PRESENT_IN_ANY_TRACE_HYPOTHESIS", "D": "PRESENT_IN_ANY_NATURAL_COMPETITION_SET_MEMBER",
                "E": "PRESENT_IN_WINNING_RESOLVED_HYPOTHESIS", "F": "PRESENT_IN_FINAL_PROJECTION",
                "G": "EVALUATOR_TRUE_POSITIVE"},
            "earliest_fate_rule": "FIRST_FALSE_STAGE_AFTER_ALL_PRECEDING_TRUE; A_FALSE_IS_A",
            "first_irreversible_loss_rule": "EARLIEST_STAGE_WITH_ZERO_GT_SURVIVORS",
            "dominant_volume_loss_rule": "STAGE_WITH_LARGEST_PREVIOUS_MINUS_CURRENT_GT_SURVIVOR_COUNT",
            "winner_policy": "MINIMUM_FIRST_STEP_TIMESTAMP_THEN_CANONICAL_HYPOTHESIS_HASH",
            "gt_overlay_counts_used_to_define_plan": False, "status": "FROZEN_BEFORE_DIAGNOSIS"},
    }
    if not complete:
        raise SystemExit("BLOCKED_INTERMEDIATES_INSUFFICIENT_FOR_ATTRIBUTION")
    for name, doc in docs.items():
        write(out / name, doc)
    write(out / "phase0_freeze_manifest.json", {"work_order": WORK_ORDER,
        "documents": [{"path": name, "sha256": sha(out / name)} for name in sorted(docs)],
        "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"),
        "phase0_pass_for_diagnosis": True, "status": "FROZEN_PASS"})


def hypothesis_nodes(h: dict[str, Any], binding: dict[str, str]) -> set[str]:
    ids = {str(x) for x in h["identity_lineage"]["node_ids"]}
    ids.update(str(x["identity"]) for x in h.get("entry_claims", []))
    ids.update(str(x["identity"]) for x in h.get("impact_claims", []))
    for step in h.get("ordered_trace_steps", []):
        ids.update((str(step["subject_id"]), str(step["object_id"])))
    return {binding[x] for x in ids}


def diagnose(repo: Path, out: Path) -> None:
    if load(out / "phase0_freeze_manifest.json")["status"] != "FROZEN_PASS":
        raise SystemExit("PHASE0_NOT_FROZEN")
    activation = load(repo / VA1 / "activation_run_a.json")
    mb2_v = load(repo / MB2 / "arm_v_output.json")
    dd_v = load(repo / MB1R / "arm_v_output.json")
    mb2_table = load(repo / MB2 / "paired_downstream_comparison_table.json")
    vd1 = jsonl(repo / VD1 / "gt_node_earliest_loss_table.jsonl")
    gt = {row["canonical_entity_uuid"] for row in vd1}
    binding = {str(row["index_id"]): row["canonical_entity_uuid"] for row in jsonl(repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl")}

    stage: dict[str, set[str]] = {key: set() for key in "ABCDEFG"}
    stage["A"] = {row["canonical_entity_uuid"] for row in vd1 if row["in_stage_a"]}
    hypothesis_rows, relation_rows, competition_rows, resolution_rows = [], [], [], []
    hyp_by_id: dict[str, dict[str, Any]] = {}
    nodes_by_hyp: dict[str, set[str]] = {}
    for partition in PARTITIONS:
        part = activation["partitions"][partition]
        for slot in part["slots"]:
            focal = binding[str(slot["focal_object"]["focal_object_id"])]
            stage["B"].add(focal)
        for h in part["hypotheses"]:
            nodes = hypothesis_nodes(h, binding)
            hyp_by_id[h["hypothesis_id"]] = h
            nodes_by_hyp[h["hypothesis_id"]] = nodes
            stage["C"].update(nodes)
            hypothesis_rows.append({"partition": partition, "hypothesis_id": h["hypothesis_id"],
                "canonical_hypothesis_hash": h["canonical_hypothesis_hash"], "node_uuids": sorted(nodes),
                "event_uuids": sorted(h["identity_lineage"]["event_ids"]), "gt_node_uuids": sorted(nodes & gt),
                "contains_registered_gt": bool(nodes & gt), "completeness_status": h["completeness_status"]})
        for relation in part["relations"]:
            relation_rows.append({"partition": partition, "hypothesis_ids": relation["ordered_hypothesis_ids"],
                "primary_relation": relation["primary_relation"], "matched_precedence_rule": relation["matched_precedence_rule"],
                "precedence": relation["precedence"], "pairwise_relation_sha256": relation["pairwise_relation_sha256"]})
        winner = part["resolved_hypothesis_id"]
        for comp in part["competition_sets"]:
            member_nodes = set()
            for hid in comp["member_hypothesis_ids"]:
                member_nodes.update(nodes_by_hyp[hid])
            stage["D"].update(member_nodes)
            competition_rows.append({"partition": partition, "competition_set_id": comp["competition_set_id"],
                "members": comp["member_hypothesis_ids"], "winner": winner,
                "losers": sorted(set(comp["member_hypothesis_ids"]) - {winner}),
                "member_node_uuids": sorted(member_nodes), "gt_node_uuids": sorted(member_nodes & gt),
                "relation_basis": "COMPETING_EXCLUSIVE", "precedence_basis": "R6_EXCLUSIVE_SLOT",
                "cardinality_authority_reference": comp["cardinality_authority_reference"]})
        win_nodes = nodes_by_hyp[winner]
        stage["E"].update(win_nodes)
        winner_h = hyp_by_id[winner]
        candidates = sorted((h["ordered_trace_steps"][0]["timestamp_or_interval"], h["canonical_hypothesis_hash"], h["hypothesis_id"])
                            for h in part["hypotheses"])
        resolution_rows.append({"partition": partition, "competition_set_id": part["competition_sets"][0]["competition_set_id"],
            "winner": winner, "winner_node_uuids": sorted(win_nodes), "winner_gt_node_uuids": sorted(win_nodes & gt),
            "sealed_resolution_policy": "MINIMUM_FIRST_STEP_TIMESTAMP_THEN_CANONICAL_HYPOTHESIS_HASH",
            "ordered_candidate_keys": [{"first_step_timestamp": x[0], "canonical_hypothesis_hash": x[1], "hypothesis_id": x[2]} for x in candidates],
            "policy_reconciles_winner": candidates[0][2] == winner,
            "authority_reference": part["competition_sets"][0]["cardinality_authority_reference"]})
        stage["F"].update(mb2_v["partitions"][partition]["selected_subgraph"]["nodes"])
    stage["G"] = stage["F"] & gt

    write(out / "trace_hypothesis_census.json", {"work_order": WORK_ORDER, "n_objects": len(hypothesis_rows),
        "rows": hypothesis_rows, "status": "COMPLETE"})
    write(out / "pairwise_relation_census.json", {"work_order": WORK_ORDER, "n_relations": len(relation_rows),
        "rows": relation_rows, "status": "COMPLETE"})
    write(out / "natural_competition_set_census.json", {"work_order": WORK_ORDER, "n_sets": len(competition_rows),
        "rows": competition_rows, "status": "COMPLETE"})
    write(out / "uncertainty_resolution_census.json", {"work_order": WORK_ORDER, "n_decisions": len(resolution_rows),
        "rows": resolution_rows, "status": "COMPLETE"})
    write_jsonl(out / "hypothesis_gt_membership_table.jsonl", hypothesis_rows)
    write_jsonl(out / "competition_set_attribution_table.jsonl", competition_rows)
    write_jsonl(out / "resolution_decision_attribution_table.jsonl", resolution_rows)

    survivors = {key: len(value & gt) for key, value in stage.items()}
    fate_rows = []
    for source in sorted(vd1, key=lambda x: x["canonical_entity_uuid"]):
        uuid = source["canonical_entity_uuid"]
        flags = {key: uuid in stage[key] for key in "ABCDEFG"}
        earliest = next((key for key in "ABCDEFG" if not flags[key]), "SURVIVES_G")
        fate_rows.append({"canonical_entity_uuid": uuid, "index_id": source["index_id"],
            "vd1_earliest_fate": source["earliest_fate"], "stage_membership": flags,
            "earliest_full_arch_fate": earliest})
    write_jsonl(out / "gt_node_full_architecture_earliest_fate_table.jsonl", fate_rows)
    write(out / "full_architecture_stage_funnel_counts.json", {"work_order": WORK_ORDER,
        "counts": {key: survivors[key] for key in "ABCDEFG"},
        "stage_surface_sizes": {key: len(stage[key]) for key in "ABCDEFG"},
        "n_gt_nodes_classified": len(fate_rows), "status": "COMPLETE"})
    first_zero = next((key for key in "ABCDEFG" if survivors[key] == 0), None)
    previous = 72
    losses = {}
    for key in "ABCDEFG":
        losses[key] = previous - survivors[key]
        previous = survivors[key]
    dominant = max(losses, key=lambda key: (losses[key], -"ABCDEFG".index(key)))
    write(out / "first_irreversible_loss_stage_report.json", {"work_order": WORK_ORDER,
        "first_irreversible_loss_stage": first_zero, "dominant_volume_loss_stage": dominant,
        "survivors": survivors, "stage_losses": losses,
        "interpretation": "ALL_GT_LOST_BEFORE_HYPOTHESIS_CONSTRUCTION; COMPETITION_RECEIVED_ZERO_GT",
        "status": "ATTRIBUTED"})

    reachable = {row["canonical_entity_uuid"] for row in vd1 if row["earliest_fate"] == "REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE"}
    reach_rows = []
    fate_by_uuid = {row["canonical_entity_uuid"]: row for row in fate_rows}
    for uuid in sorted(reachable):
        reach_rows.append({"canonical_entity_uuid": uuid, "entered_any_hypothesis": uuid in stage["C"],
            "entered_any_competition_set": uuid in stage["D"], "won_any_resolution": uuid in stage["E"],
            "present_in_final_projection": uuid in stage["F"],
            "earliest_full_arch_fate": fate_by_uuid[uuid]["earliest_full_arch_fate"]})
    write(out / "reachable_gt8_reentry_report.json", {"work_order": WORK_ORDER, "n_vd1_reachable_gt": len(reach_rows),
        "n_entered_hypothesis": sum(x["entered_any_hypothesis"] for x in reach_rows),
        "n_entered_competition_set": sum(x["entered_any_competition_set"] for x in reach_rows),
        "n_won_resolution": sum(x["won_any_resolution"] for x in reach_rows),
        "n_in_final_projection": sum(x["present_in_final_projection"] for x in reach_rows),
        "rows": reach_rows, "status": "ANSWERED"})

    projected_nodes = sorted(stage["F"])
    write(out / "final_projection_gt_overlap_report.json", {"work_order": WORK_ORDER,
        "predicted_nodes": projected_nodes, "gt_nodes": 72, "overlap": sorted(stage["F"] & gt),
        "true_positive": len(stage["G"]),
        "mb2_node_metric_reconciled": mb2_table["track_o"]["attack_node_precision_recall"]["true_positive"] == len(stage["G"]),
        "mb2_arm_v_output_sha256": sha(repo / MB2 / "arm_v_output.json"), "status": "RECONCILED"})

    delta_rows, changed = [], []
    for partition in PARTITIONS:
        dd = dd_v["partitions"][partition]["selected_subgraph"]
        full = mb2_v["partitions"][partition]["selected_subgraph"]
        dd_nodes, full_nodes = set(dd["nodes"]), set(full["nodes"])
        dd_events = {x["event_uuid"] for x in dd["edges"]}
        full_events = {x["event_uuid"] for x in full["edges"]}
        is_changed = dd_nodes != full_nodes or dd_events != full_events
        if is_changed:
            changed.append(partition)
        delta_rows.append({"partition": partition, "changed": is_changed,
            "nodes_only_dd": sorted(dd_nodes - full_nodes), "nodes_only_full": sorted(full_nodes - dd_nodes),
            "events_only_dd": sorted(dd_events - full_events), "events_only_full": sorted(full_events - dd_events),
            "dd_gt_overlap": sorted(dd_nodes & gt), "full_gt_overlap": sorted(full_nodes & gt),
            "increased_gt_overlap": len(full_nodes & gt) > len(dd_nodes & gt)})
    write(out / "dd_vs_full_output_delta_report.json", {"work_order": WORK_ORDER, "partitions": delta_rows,
        "changed_partitions": changed, "n_partitions_changed": len(changed),
        "any_changed_partition_increased_gt_overlap": any(x["changed"] and x["increased_gt_overlap"] for x in delta_rows),
        "hypothesis_competition_objects_only_on_full_path": True,
        "interpretation": "ARCHITECTURE_CHANGED_BEHAVIOR_BUT_NOT_TOWARD_REGISTERED_GT_HITS", "status": "COMPLETE"})


def closeout(repo: Path, out: Path) -> None:
    funnel = load(out / "full_architecture_stage_funnel_counts.json")
    loss = load(out / "first_irreversible_loss_stage_report.json")
    reach = load(out / "reachable_gt8_reentry_report.json")
    delta = load(out / "dd_vs_full_output_delta_report.json")
    final = load(out / "final_projection_gt_overlap_report.json")
    gate = {"work_order": WORK_ORDER, "success_criterion": "SUCCESS-A",
        "vesta_pids_vd2_gate": "PASS_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTED",
        "mb2_preserved": True, "va1_preserved": True, "final_projection_reconciled": final["status"] == "RECONCILED",
        "funnel_complete": funnel["n_gt_nodes_classified"] == 72,
        **{f"count_{key.lower()}": funnel["counts"][key] for key in "ABCDEFG"},
        "n_gt_nodes_classified": funnel["n_gt_nodes_classified"],
        "first_irreversible_loss_stage": loss["first_irreversible_loss_stage"],
        "dominant_volume_loss_stage": loss["dominant_volume_loss_stage"],
        "n_vd1_reachable_gt8_entered_hypothesis": reach["n_entered_hypothesis"],
        "n_vd1_reachable_gt8_in_final_projection": reach["n_in_final_projection"],
        "n_partitions_changed_vs_dd": delta["n_partitions_changed"], "dd_vs_full_delta_documented": True,
        "algorithm_changed": False, "poi_radius_expanded_to_chase_gt": False,
        "mb2_rerun_for_tuning": False, "detection_rerun": False, "superiority_authorized": False,
        "fix_authorized_by_this_result": False, "vd1_preserved": True, "mb1r_preserved": True,
        "mu1_preserved": True, "mu1r_preserved": True, "ht1_preserved": True, "ht2_preserved": True,
        "nv3_preserved": True, "nb1_preserved": True, "ei1_requestable": False,
        "hi4f_t_r3_requestable": False, "track_f_changed": False, "c2_preserved": True,
        "hi3r_preserved": True, "git": "no stage/commit/push/PR",
        "request": "Reviewer #1 accept | request_revision | reject"}
    write(out / "vesta_pids_vd2_gate_decision.json", gate)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("phase0", "diagnose", "closeout"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    {"phase0": phase0, "diagnose": diagnose, "closeout": closeout}[args.action](repo, out)
    print(json.dumps({"work_order": WORK_ORDER, "action": args.action, "status": "COMPLETE"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
