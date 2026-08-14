from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-vd1-mb1r-arm-v-zero-recall-stage-funnel-diagnosis-v0.1"
MB1R_WORK_ORDER = "vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-v0.1"
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
CAPTURE_ID = "CADETS_E3"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
GT_FILES = (
    ("darpa/E3-CADETS/node_Nginx_Backdoor_06.csv", "28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff"),
    ("darpa/E3-CADETS/node_Nginx_Backdoor_12.csv", "43947c3b0d48a04104ae6a913e2d25890e7465aeb8ec6eb9272fdb7519833986"),
    ("darpa/E3-CADETS/node_Nginx_Backdoor_13.csv", "0925031e65b24e999d0406cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de"),
)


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


def sha_value(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def projection_pois(path: Path) -> set[str]:
    pois: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"node_id", "score_hex", "y_hat"}:
                raise SystemExit("PROJECTION_SCHEMA_VIOLATION")
            if row["y_hat"] == 1:
                pois.add(row["node_id"])
    if len(pois) != 17:
        raise SystemExit("POI_COUNT_MISMATCH")
    return pois


def binding(path: Path) -> dict[int, str]:
    if sha(path) != BINDING_SHA:
        raise SystemExit("BINDING_SHA_MISMATCH")
    result: dict[int, str] = {}
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"index_id", "canonical_entity_uuid"}:
                raise SystemExit("BINDING_SCHEMA_VIOLATION")
            result[int(row["index_id"])] = row["canonical_entity_uuid"]
    return result


def arm_partition(partition: str, chosen: tuple[tuple[Any, ...], str, str, dict[str, Any]],
                  pois: set[str], mapping: dict[int, str]) -> dict[str, Any]:
    key, src, dst, data = chosen
    selected = {src, dst}
    edge = {"event_uuid": key[1], "subject_uuid": mapping[int(src)], "object_uuid": mapping[int(dst)],
            "event_type": str(data["label"]), "timestamp_nanos": key[0]}
    nodes = sorted({mapping[int(node)] for node in selected})
    entries = sorted({mapping[int(node)] for node in selected & pois})
    body = {
        "unit_id": UNIT_ID, "capture_id": CAPTURE_ID, "member_graph_partition": partition,
        "canonical_entity_uuid": entries[0] if entries else nodes[0], "canonical_event_uuid": edge["event_uuid"],
        "selected_subgraph": {"nodes": nodes, "edges": [edge]},
        "entry_claims": [{"identity": entries[0], "basis": "MU1_GRAPH_DIRECT_DEPENDENCY"}] if entries else [],
        "impact_claims": [{"identity": edge["object_uuid"], "basis": "DIRECT_EVENT_OBJECT"}],
        "ordered_trace_steps": [{"step_index": 0, "source_identity": edge["subject_uuid"],
                                  "target_identity": edge["object_uuid"], "event_identity": edge["event_uuid"],
                                  "event_type": edge["event_type"], "timestamp_nanos": edge["timestamp_nanos"]}],
        "track_o_status": "VESTA_MU1_DIRECT_DEPENDENCY_RECONSTRUCTED",
    }
    return {**body, "output_seal": sha_value(body)}


def natural(args: argparse.Namespace) -> int:
    import torch

    out, mb1r, orthrus = args.out.resolve(), args.mb1r.resolve(), args.orthrus.resolve()
    phase0 = load(out / "phase0_freeze_manifest.json")
    if phase0.get("status") != "FROZEN_PASS" or not phase0.get("phase0_pass_for_diagnosis"):
        raise SystemExit("PHASE0_NOT_FROZEN_PASS")
    projection = mb1r / "shared_mu1_detector_projection.jsonl"
    manifest_path = mb1r / "shared_mu1_graph_manifest.json"
    pois = projection_pois(projection)
    manifest = load(manifest_path)["rows"]
    all_nodes: dict[str, set[str]] = {p: set() for p in PARTITIONS}
    reachable_nodes: dict[str, set[str]] = {p: set() for p in PARTITIONS}
    candidates: dict[str, list[tuple[tuple[Any, ...], str, str, dict[str, Any]]]] = defaultdict(list)
    candidate_events: dict[str, set[str]] = {p: set() for p in PARTITIONS}
    graph_counts = {p: 0 for p in PARTITIONS}
    pois_seen: set[str] = set()
    for row in manifest:
        path = orthrus / row["path"]
        if sha(path) != row["sha256"]:
            raise SystemExit("GRAPH_SHA_MISMATCH")
        graph = torch.load(path, map_location="cpu")
        partition = row["partition"]
        graph_counts[partition] += 1
        all_nodes[partition].update(str(node) for node in graph.nodes())
        local_pois = pois & {str(node) for node in graph.nodes()}
        pois_seen.update(local_pois)
        for src, dst, _edge_key, data in graph.edges(keys=True, data=True):
            if str(src) not in pois and str(dst) not in pois:
                continue
            event_uuid = str(data["event_uuid"]).lower()
            key = (int(data["time"]), event_uuid, int(src), int(dst))
            candidates[partition].append((key, str(src), str(dst), data))
            reachable_nodes[partition].update((str(src), str(dst)))
            candidate_events[partition].add(event_uuid)
    if pois_seen != pois:
        raise SystemExit("POI_NOT_PRESENT_IN_BOUND_GRAPHS")
    if any(not candidates[p] for p in PARTITIONS):
        raise SystemExit("NO_CANDIDATE_IN_PARTITION")
    chosen = {p: min(candidates[p], key=lambda item: item[0]) for p in PARTITIONS}

    # The identity binding enters only after all candidate generation and final edge selection.
    mapping = binding(args.binding.resolve())
    partitions = {p: arm_partition(p, chosen[p], pois, mapping) for p in PARTITIONS}
    sealed = load(mb1r / "arm_v_output.json")
    body = {"work_order": MB1R_WORK_ORDER, "arm_id": "TRACK_O", "unit_id": UNIT_ID, "capture_id": CAPTURE_ID,
            "partitions": {p: partitions[p] for p in PARTITIONS},
            "runtime_seconds": sealed["runtime_seconds"], "binding_sha256": BINDING_SHA,
            "binding_use": "OUTPUT_IDENTITY_PROJECTION_ONLY", "status": "SEALED"}
    replay_arm = {**body, "arm_seal": sha_value(body)}
    reconciled = replay_arm == sealed and canonical(replay_arm) == (mb1r / "arm_v_output.json").read_bytes()
    if not reconciled:
        write(out / "arm_v_replay_reconciliation.json", {"work_order": WORK_ORDER, "status": "MISMATCH",
              "replay_arm_seal": replay_arm["arm_seal"], "sealed_arm_seal": sealed["arm_seal"]})
        return 2

    per_partition = {}
    for p in PARTITIONS:
        emitted_nodes = set(partitions[p]["selected_subgraph"]["nodes"])
        emitted_edges = {edge["event_uuid"] for edge in partitions[p]["selected_subgraph"]["edges"]}
        per_partition[p] = {
            "partition": p, "bound_graphs": graph_counts[p], "stage_a_unique_nodes": len(all_nodes[p]),
            "stage_a_pois_present": len(pois & all_nodes[p]), "stage_b_reachable_nodes": len(reachable_nodes[p]),
            "stage_b_reachable_edge_occurrences": len(candidates[p]), "stage_c_candidate_nodes": len(reachable_nodes[p]),
            "stage_c_candidate_edge_occurrences": len(candidates[p]), "stage_c_unique_candidate_events": len(candidate_events[p]),
            "stage_d_hypotheses": 0, "stage_d_pairwise_invocations": 0, "stage_d_ht2_invocations": 0,
            "stage_e_emitted_nodes": len(emitted_nodes), "stage_e_emitted_edges": len(emitted_edges),
            "selected_key": list(chosen[p][0]), "selected_index_ids": [chosen[p][1], chosen[p][2]],
            "selected_canonical_entity_uuids": sorted(emitted_nodes), "selected_event_uuids": sorted(emitted_edges),
        }
    a_union = set().union(*all_nodes.values())
    b_union = set().union(*reachable_nodes.values())
    e_nodes = {node for p in partitions.values() for node in p["selected_subgraph"]["nodes"]}
    e_edges = {edge["event_uuid"] for p in partitions.values() for edge in p["selected_subgraph"]["edges"]}
    natural_ledger = {
        "work_order": WORK_ORDER, "gt_read": False, "diagnostic_replay_invocations": 1,
        "projection_sha256": sha(projection), "graph_manifest_sha256": sha(manifest_path),
        "binding_sha256": BINDING_SHA, "n_pois": len(pois), "n_pois_seen": len(pois_seen),
        "stage_a_unique_nodes": len(a_union), "stage_b_reachable_nodes": len(b_union),
        "stage_b_reachable_edge_occurrences": sum(len(candidates[p]) for p in PARTITIONS),
        "stage_c_candidate_nodes": len(b_union), "stage_c_candidate_edge_occurrences": sum(len(candidates[p]) for p in PARTITIONS),
        "stage_d_hypotheses": 0, "stage_d_pairwise_invocations": 0, "stage_d_ht2_invocations": 0,
        "stage_e_emitted_nodes": len(e_nodes), "stage_e_emitted_edges": len(e_edges),
        "natural_path_is_direct_dependency_only": True, "status": "PASS_NATURAL_REPLAY_RECONCILED",
    }
    write(out / "natural_stage_ledger_pre_gt.json", natural_ledger)
    write(out / "per_partition_natural_funnel_pre_gt.json", {"work_order": WORK_ORDER, "partitions": per_partition,
          "gt_read": False, "status": "PASS"})
    write(out / "natural_membership_pre_gt.json", {
        "work_order": WORK_ORDER, "gt_read": False,
        "stage_a_index_ids": sorted(a_union, key=int), "stage_b_index_ids": sorted(b_union, key=int),
        "stage_c_index_ids": sorted(b_union, key=int),
        "per_partition": {p: {
            "stage_a_index_ids": sorted(all_nodes[p], key=int),
            "stage_b_index_ids": sorted(reachable_nodes[p], key=int),
            "stage_c_index_ids": sorted(reachable_nodes[p], key=int),
        } for p in PARTITIONS},
        "stage_e_canonical_entity_uuids": sorted(e_nodes), "stage_e_event_uuids": sorted(e_edges),
        "selected_index_ids": sorted({node for p in PARTITIONS for node in (chosen[p][1], chosen[p][2])}, key=int),
        "status": "SEALED_FOR_POST_GT_OVERLAY",
    })
    write(out / "arm_v_replay_reconciliation.json", {
        "work_order": WORK_ORDER, "same_mechanism": True, "same_selection_rule": True,
        "same_binding_sha256": True, "replay_output_byte_equal": True,
        "replay_arm_seal": replay_arm["arm_seal"], "sealed_arm_seal": sealed["arm_seal"],
        "sealed_output_sha256": sha(mb1r / "arm_v_output.json"), "mb1r_comparison_reruns": 0,
        "arm_v_retune_edits": 0, "detection_reruns": 0, "status": "MATCH",
    })
    print(json.dumps({"status": "MATCH", "A": len(a_union), "B": len(b_union),
                      "C_edges": sum(len(candidates[p]) for p in PARTITIONS), "D": 0,
                      "E_nodes": len(e_nodes), "E_edges": len(e_edges)}, sort_keys=True))
    return 0


def load_gt(orthrus: Path) -> tuple[set[str], list[dict[str, Any]]]:
    nodes: set[str] = set()
    files = []
    root = orthrus / "Ground_Truth/darpa"
    for relative, expected in GT_FILES:
        path = root / relative
        actual = sha(path)
        if actual != expected:
            raise SystemExit("GT_PIN_MISMATCH")
        selected: set[str] = set()
        with path.open("r", encoding="utf-8", newline="") as stream:
            selected.update(row[0].strip().lower() for row in csv.reader(stream) if row)
        nodes.update(selected)
        files.append({"path": relative, "sha256": actual, "row_unique_nodes": len(selected)})
    return nodes, files


def overlay(args: argparse.Namespace) -> int:
    out, mb1r, orthrus = args.out.resolve(), args.mb1r.resolve(), args.orthrus.resolve()
    natural = load(out / "natural_stage_ledger_pre_gt.json")
    members = load(out / "natural_membership_pre_gt.json")
    reconcile = load(out / "arm_v_replay_reconciliation.json")
    if natural.get("gt_read") is not False or reconcile.get("status") != "MATCH":
        raise SystemExit("NATURAL_REPLAY_NOT_SEALED")
    gt_nodes, gt_files = load_gt(orthrus)
    if len(gt_nodes) != 72:
        raise SystemExit("GT_NODE_COUNT_MISMATCH")
    mapping = binding(args.binding.resolve())
    reverse = {uuid: str(index_id) for index_id, uuid in mapping.items()}
    a = set(members["stage_a_index_ids"])
    b = set(members["stage_b_index_ids"])
    c = set(members["stage_c_index_ids"])
    selected_index = set(members["selected_index_ids"])
    emitted = set(members["stage_e_canonical_entity_uuids"])
    rows = []
    counts: dict[str, int] = defaultdict(int)
    for uuid in sorted(gt_nodes):
        index_id = reverse.get(uuid)
        in_a = index_id in a if index_id is not None else False
        in_b = index_id in b if index_id is not None else False
        in_c = index_id in c if index_id is not None else False
        selected = index_id in selected_index if index_id is not None else False
        is_emitted = uuid in emitted
        if not in_a:
            fate, loss_stage = "NEVER_IN_MU1_BOUND_GRAPH", "A"
        elif not in_b:
            fate, loss_stage = "IN_GRAPH_BUT_NOT_REACHABLE_FROM_POI", "B"
        elif not is_emitted:
            fate, loss_stage = "REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE", "E"
        else:
            fate, loss_stage = "EMITTED_AND_IN_GT", "F_NONE"
        counts[fate] += 1
        rows.append({"canonical_entity_uuid": uuid, "index_id": index_id, "in_stage_a": in_a,
                     "in_stage_b": in_b, "in_stage_c": in_c, "hypothesized_stage_d": False,
                     "selected_index_stage_e": selected, "emitted_stage_e": is_emitted,
                     "evaluator_hit_stage_f": is_emitted, "earliest_fate": fate,
                     "first_irreversible_loss_stage": loss_stage})
    table_path = out / "gt_node_earliest_loss_table.jsonl"
    table_path.write_bytes(b"".join(canonical(row) for row in rows))
    gt_a = sum(row["in_stage_a"] for row in rows)
    gt_b = sum(row["in_stage_b"] for row in rows)
    gt_c = sum(row["in_stage_c"] for row in rows)
    gt_e = sum(row["emitted_stage_e"] for row in rows)
    if gt_e:
        raise SystemExit("SEALED_TP_ZERO_NOT_REPRODUCED")
    if gt_a == 0:
        first_stage = "A_MU1_EVIDENCE_ADMISSION"
    elif gt_b == 0:
        first_stage = "B_POI_ADJACENT_REACHABILITY"
    elif gt_e == 0:
        first_stage = "E_DIRECT_DEPENDENCY_FINAL_SELECTION"
    else:
        first_stage = "NONE"
    per_natural = load(out / "per_partition_natural_funnel_pre_gt.json")["partitions"]
    partition_gt = {p: {"gt_nodes_in_stage_a": 0, "gt_nodes_in_stage_b": 0,
                        "gt_nodes_in_stage_c": 0, "gt_nodes_in_stage_e": 0} for p in PARTITIONS}
    for p in PARTITIONS:
        partition_members = members["per_partition"][p]
        pa = set(partition_members["stage_a_index_ids"])
        pb = set(partition_members["stage_b_index_ids"])
        pc = set(partition_members["stage_c_index_ids"])
        emitted_p = set(load(mb1r / "arm_v_output.json")["partitions"][p]["selected_subgraph"]["nodes"])
        partition_gt[p]["gt_nodes_in_stage_a"] = sum(reverse.get(uuid) in pa for uuid in gt_nodes)
        partition_gt[p]["gt_nodes_in_stage_b"] = sum(reverse.get(uuid) in pb for uuid in gt_nodes)
        partition_gt[p]["gt_nodes_in_stage_c"] = sum(reverse.get(uuid) in pc for uuid in gt_nodes)
        partition_gt[p]["gt_nodes_in_stage_e"] = len(emitted_p & gt_nodes)
    per_partition = {}
    for p in PARTITIONS:
        per_partition[p] = {**per_natural[p], **partition_gt[p], "stage_f_evaluator_hits": partition_gt[p]["gt_nodes_in_stage_e"]}
    stage_counts = {
        "work_order": WORK_ORDER, "count_semantics": {"A": "unique_nodes", "B": "unique_reachable_nodes",
        "C": "candidate_edge_occurrences", "D": "hypothesis_objects", "E": "unique_emitted_nodes", "F": "GT_node_hits"},
        "A": natural["stage_a_unique_nodes"], "B": natural["stage_b_reachable_nodes"],
        "C": natural["stage_c_candidate_edge_occurrences"], "D": 0,
        "E": natural["stage_e_emitted_nodes"], "E_edges": natural["stage_e_emitted_edges"], "F": gt_e,
        "gt_survival": {"A": gt_a, "B": gt_b, "C": gt_c, "D": "NOT_APPLICABLE_ABSENT_FROM_NATURAL_PATH", "E": gt_e, "F": gt_e},
        "fate_counts": dict(sorted(counts.items())), "n_gt_nodes_classified": len(rows), "status": "COMPLETE",
    }
    write(out / "stage_funnel_counts.json", stage_counts)
    write(out / "per_partition_funnel_table.json", {"work_order": WORK_ORDER, "partitions": per_partition,
          "aggregate_is_scientific_unit": True, "status": "COMPLETE"})
    write(out / "first_irreversible_loss_stage_report.json", {
        "work_order": WORK_ORDER, "first_irreversible_loss_stage": first_stage,
        "registered_rule": "EARLIEST_STAGE_WITH_ZERO_SURVIVING_GT_NODES_AFTER_POST_SEAL_OVERLAY",
        "gt_survival_a": gt_a, "gt_survival_b": gt_b, "gt_survival_c": gt_c,
        "stage_d_disposition": "ABSENT_FROM_NATURAL_PATH_NOT_A_FILTER_STAGE", "gt_survival_e": gt_e,
        "unique": True, "status": "DIAGNOSED",
    })
    write(out / "direct_dependency_prune_audit.json", {
        "work_order": WORK_ORDER, "rule": "PER_PARTITION_MIN(timestamp,event_uuid,src_index_id,dst_index_id)",
        "candidate_edge_occurrences": natural["stage_c_candidate_edge_occurrences"],
        "emitted_edges": natural["stage_e_emitted_edges"], "candidate_nodes": natural["stage_c_candidate_nodes"],
        "emitted_nodes": natural["stage_e_emitted_nodes"], "gt_nodes_reachable_before_final_selection": gt_c,
        "gt_nodes_emitted": gt_e, "gt_nodes_dropped_at_final_selection": gt_c - gt_e,
        "diagnostic_gt_used_in_selection": False, "algorithm_changed": False, "status": "COMPLETE",
    })
    runtime_source = (args.repo.resolve() / "09-experiments/scripts/vesta_pids_mb1r_runtime.py").read_text(encoding="utf-8")
    architecture = {
        "work_order": WORK_ORDER, "evidencegraph_binding_used": True, "investigation_slots_invoked": False,
        "hypothesis_objects_created": False, "pairwise_competition_invoked": False,
        "ht2_relation_classifier_invoked": False, "uncertainty_resolution_invoked": False,
        "natural_path_is_direct_dependency_only": True,
        "mechanism_exercised": "VESTA_DETERMINISTIC_POI_ADJACENT_DIRECT_DEPENDENCY",
        "mechanisms_not_exercised": ["INVESTIGATION_SLOTS", "HYPOTHESIS_OBJECTS", "PAIRWISE_COMPETITION",
                                      "HT2_RELATION_CLASSIFIER", "UNCERTAINTY_RESOLUTION"],
        "static_source_markers": {"arm_v_function_present": "def arm_v(" in runtime_source,
                                  "candidate_min_selection_present": "chosen = {p: min(candidates[p]" in runtime_source,
                                  "ht2_reference_present_in_arm_v_runtime": "ht2" in runtime_source.lower(),
                                  "pairwise_reference_present_in_arm_v_runtime": "pairwise" in runtime_source.lower(),
                                  "hypothesis_reference_present_in_arm_v_runtime": "hypothesis" in runtime_source.lower()},
        "status": "COMPLETE_ABSENT_FROM_NATURAL_PATH",
    }
    write(out / "architecture_participation_report.json", architecture)
    write(out / "diagnostic_gt_overlay_report.json", {
        "work_order": WORK_ORDER, "gt_files": gt_files, "gt_node_count": len(gt_nodes),
        "gt_node_set_sha256": sha_value(sorted(gt_nodes)), "overlay_after_reconciled_natural_replay": True,
        "gt_read_by_mechanism": False, "gt_read_by_selection": False, "evaluator_true_positive": gt_e,
        "precision": 0.0, "recall": 0.0, "status": "PASS_POST_SEAL_ONLY",
    })
    emitted_partitions: dict[str, list[str]] = defaultdict(list)
    sealed_arm = load(mb1r / "arm_v_output.json")
    for partition, partition_row in sealed_arm["partitions"].items():
        for uuid in partition_row["selected_subgraph"]["nodes"]:
            emitted_partitions[uuid].append(partition)
    emitted_rows = [{"canonical_entity_uuid": uuid, "member_graph_partitions": sorted(partitions),
                     "evaluator_hit": uuid in gt_nodes,
                     "disposition": "EMITTED_AND_IN_GT" if uuid in gt_nodes else "SELECTED_AND_EMITTED_BUT_NOT_IN_GT"}
                    for uuid, partitions in sorted(emitted_partitions.items())]
    (out / "emitted_node_disposition.jsonl").write_bytes(b"".join(canonical(row) for row in emitted_rows))
    print(json.dumps({"status": "DIAGNOSED", "GT_A": gt_a, "GT_B": gt_b, "GT_C": gt_c,
                      "GT_E": gt_e, "first_stage": first_stage, "fates": counts}, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("natural", "overlay"):
        p = sub.add_parser(command)
        p.add_argument("--repo", required=True, type=Path)
        p.add_argument("--out", required=True, type=Path)
        p.add_argument("--mb1r", required=True, type=Path)
        p.add_argument("--orthrus", required=True, type=Path)
        p.add_argument("--binding", required=True, type=Path)
    args = parser.parse_args()
    return natural(args) if args.command == "natural" else overlay(args)


if __name__ == "__main__":
    raise SystemExit(main())
