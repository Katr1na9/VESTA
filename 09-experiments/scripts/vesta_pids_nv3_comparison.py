from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable, Mapping


WORK_ORDER = (
    "vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-"
    "matched-comparison-after-np4-v0.1"
)
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
CAPTURE_ID = "CADETS_E3"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def sha256_value(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _uuid(value: Any) -> str:
    normalized = str(value).strip().lower()
    if not normalized:
        raise ValueError("EMPTY_CANONICAL_UUID")
    return normalized


def build_track_n_partition_output(
    partition: str,
    *,
    node_ids: Iterable[int],
    node_id_to_uuid: Mapping[int, str],
    poi_node_ids: Iterable[int],
    edge_rows: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    if partition not in PARTITIONS:
        raise ValueError(f"UNREGISTERED_PARTITION:{partition}")
    selected_ids = {int(node_id) for node_id in node_ids}
    missing = sorted(selected_ids - {int(node_id) for node_id in node_id_to_uuid})
    if missing:
        raise ValueError(f"MISSING_EXACT_NODE_UUID_MAPPING:{missing[0]}")
    nodes = sorted({_uuid(node_id_to_uuid[node_id]) for node_id in selected_ids})
    entries = sorted(
        {
            _uuid(node_id_to_uuid[int(node_id)])
            for node_id in poi_node_ids
            if int(node_id) in selected_ids
        }
    )
    edges = []
    for source in edge_rows:
        src, dst = int(source["src"]), int(source["dst"])
        if src not in selected_ids or dst not in selected_ids:
            continue
        edges.append(
            {
                "event_uuid": _uuid(source["event_uuid"]),
                "subject_uuid": _uuid(node_id_to_uuid[src]),
                "object_uuid": _uuid(node_id_to_uuid[dst]),
                "event_type": str(source["event_type"]),
                "timestamp_nanos": int(source["timestamp_nanos"]),
            }
        )
    edges.sort(
        key=lambda row: (
            row["timestamp_nanos"],
            row["event_uuid"],
            row["subject_uuid"],
            row["object_uuid"],
        )
    )
    body = {
        "unit_id": UNIT_ID,
        "capture_id": CAPTURE_ID,
        "member_graph_partition": partition,
        "canonical_entity_uuid": entries[0] if entries else (nodes[0] if nodes else None),
        "canonical_event_uuid": edges[0]["event_uuid"] if edges else None,
        "selected_subgraph": {"nodes": nodes, "edges": edges},
        "entry_candidates": entries,
        "impact_candidates": [],
        "ordered_attack_steps": [
            {
                "step_index": index,
                "source_identity": edge["subject_uuid"],
                "target_identity": edge["object_uuid"],
                "event_identity": edge["event_uuid"],
                "event_type": edge["event_type"],
                "timestamp_nanos": edge["timestamp_nanos"],
            }
            for index, edge in enumerate(edges)
        ],
        "native_reconstruction_status": "OFFICIAL_ORTHRUS_DEPIMPACT_RECONSTRUCTED",
        "identity_mapping": "EXACT_DATABASE_INDEX_ID_TO_NODE_UUID",
    }
    return {**body, "output_seal": sha256_value(body)}


def seal_arm(arm_id: str, partitions: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    if set(partitions) != set(PARTITIONS):
        raise ValueError("ABSTAIN_SCOPE_MISMATCH")
    body = {
        "work_order": WORK_ORDER,
        "arm_id": arm_id,
        "unit_id": UNIT_ID,
        "capture_id": CAPTURE_ID,
        "partitions": {key: dict(partitions[key]) for key in sorted(partitions)},
        "status": "SEALED",
    }
    return {**body, "arm_seal": sha256_value(body)}


def validate_arm(arm: Mapping[str, Any], arm_id: str) -> None:
    body = {key: value for key, value in arm.items() if key != "arm_seal"}
    if arm.get("work_order") != WORK_ORDER:
        raise ValueError(f"{arm_id}_WORK_ORDER_MISMATCH")
    if arm.get("arm_id") != arm_id or arm.get("status") != "SEALED":
        raise ValueError(f"{arm_id}_NOT_SEALED")
    if set(arm.get("partitions", {})) != set(PARTITIONS):
        raise ValueError("ABSTAIN_SCOPE_MISMATCH")
    if arm.get("arm_seal") != sha256_value(body):
        raise ValueError(f"{arm_id}_SEAL_MISMATCH")


def _jaccard(left: set[str], right: set[str]) -> float | None:
    union = left | right
    return len(left & right) / len(union) if union else None


def join_sealed_arms(track_n: Mapping[str, Any], track_o: Mapping[str, Any]) -> dict[str, Any]:
    validate_arm(track_n, "TRACK_N")
    validate_arm(track_o, "TRACK_O")
    rows: dict[str, dict[str, Any]] = {}
    for partition in PARTITIONS:
        n_subgraph = track_n["partitions"][partition]["selected_subgraph"]
        o_subgraph = track_o["partitions"][partition]["selected_subgraph"]
        n_nodes = {_uuid(value) for value in n_subgraph["nodes"]}
        o_nodes = {_uuid(value) for value in o_subgraph["nodes"]}
        n_events = {_uuid(row["event_uuid"]) for row in n_subgraph["edges"]}
        o_events = {_uuid(row["event_uuid"]) for row in o_subgraph["edges"]}
        rows[partition] = {
            "member_graph_partition": partition,
            "track_n_node_count": len(n_nodes),
            "track_o_node_count": len(o_nodes),
            "track_n_event_count": len(n_events),
            "track_o_event_count": len(o_events),
            "shared_node_uuids": sorted(n_nodes & o_nodes),
            "shared_event_uuids": sorted(n_events & o_events),
            "node_jaccard": _jaccard(n_nodes, o_nodes),
            "event_jaccard": _jaccard(n_events, o_events),
        }
    body = {
        "work_order": WORK_ORDER,
        "unit_id": UNIT_ID,
        "track_n_arm_seal": track_n["arm_seal"],
        "track_o_arm_seal": track_o["arm_seal"],
        "identity_normalization": "LOWERCASE_CANONICAL_UUID_NO_PID_OR_PATH_HEURISTIC_JOIN",
        "partitions": rows,
        "zero_imputation": False,
        "status": "SEALED_JOIN",
    }
    return {**body, "join_seal": sha256_value(body)}


def precision_recall(predicted: set[str], truth: set[str]) -> dict[str, Any]:
    pred, actual = {_uuid(value) for value in predicted}, {_uuid(value) for value in truth}
    true_positive = len(pred & actual)
    if not pred:
        status, precision, recall = "UNDEFINED_EMPTY_PREDICTION", None, None
    elif not actual:
        status, precision, recall = "UNDEFINED_EMPTY_TRUTH", None, None
    else:
        status = "COMPUTED"
        precision, recall = true_positive / len(pred), true_positive / len(actual)
    return {
        "true_positive": true_positive,
        "predicted": len(pred),
        "truth": len(actual),
        "precision": precision,
        "recall": recall,
        "status": status,
        "zero_imputed": False,
    }


def _arm_identities(arm: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    nodes: set[str] = set()
    events: set[str] = set()
    for row in arm["partitions"].values():
        nodes.update(_uuid(value) for value in row["selected_subgraph"]["nodes"])
        events.update(_uuid(edge["event_uuid"]) for edge in row["selected_subgraph"]["edges"])
    return nodes, events


def evaluate_paired_arms(
    joined: Mapping[str, Any],
    track_n: Mapping[str, Any],
    track_o: Mapping[str, Any],
    *,
    gt_node_uuids: set[str],
    gt_event_uuids: set[str],
) -> dict[str, Any]:
    validate_arm(track_n, "TRACK_N")
    validate_arm(track_o, "TRACK_O")
    joined_body = {key: value for key, value in joined.items() if key != "join_seal"}
    if (
        joined.get("status") != "SEALED_JOIN"
        or joined.get("join_seal") != sha256_value(joined_body)
        or joined.get("track_n_arm_seal") != track_n.get("arm_seal")
        or joined.get("track_o_arm_seal") != track_o.get("arm_seal")
    ):
        raise ValueError("JOIN_OR_ARM_SEAL_MISMATCH")
    n_nodes, n_events = _arm_identities(track_n)
    o_nodes, o_events = _arm_identities(track_o)
    return {
        "work_order": WORK_ORDER,
        "unit_id": UNIT_ID,
        "paired_output_status": "BOTH_ARMS_SEALED_JOINED",
        "paired_reconstruction_identity_overlap": {
            "partitions": joined["partitions"],
            "join_seal": joined["join_seal"],
        },
        "track_n": {
            "attack_node_precision_recall": precision_recall(n_nodes, gt_node_uuids),
            "attack_edge_precision_recall": precision_recall(n_events, gt_event_uuids),
        },
        "track_o": {
            "attack_node_precision_recall": precision_recall(o_nodes, gt_node_uuids),
            "attack_edge_precision_recall": precision_recall(o_events, gt_event_uuids),
        },
        "zero_imputation": False,
        "superiority_authorized": False,
        "status": "PAIRED_EVALUATION_COMPLETE",
    }
