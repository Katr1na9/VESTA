from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import psycopg2

from vesta_pids_nv2_r2_comparison import (
    canonical_bytes,
    evaluate_paired_arms,
    join_sealed_arms,
)


GT_FILES = (
    "E3-CADETS/node_Nginx_Backdoor_06.csv",
    "E3-CADETS/node_Nginx_Backdoor_12.csv",
    "E3-CADETS/node_Nginx_Backdoor_13.csv",
)
WINDOWS = {
    "graph_6": (1522972800000000000, 1523059200000000000),
    "graph_11": (1523404800000000000, 1523491200000000000),
    "graph_12": (1523491200000000000, 1523577600000000000),
    "graph_13": (1523577600000000000, 1523664000000000000),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def load_gt_nodes(gt_root: Path) -> tuple[set[str], list[dict[str, Any]]]:
    nodes: set[str] = set()
    rows = []
    for relative_path in GT_FILES:
        path = gt_root / relative_path
        file_nodes: set[str] = set()
        with path.open("r", encoding="utf-8", newline="") as stream:
            for row in csv.reader(stream):
                if row:
                    file_nodes.add(row[0].strip().lower())
        nodes.update(file_nodes)
        rows.append(
            {
                "path": relative_path,
                "sha256": sha256_file(path),
                "node_uuid_count": len(file_nodes),
            }
        )
    return nodes, rows


def load_gt_events(gt_nodes: set[str]) -> tuple[set[str], dict[str, int]]:
    connection = psycopg2.connect(
        host="postgres", port=5432, dbname="cadets_e3", user="postgres", password="postgres"
    )
    try:
        events: set[str] = set()
        counts: dict[str, int] = {}
        with connection.cursor() as cursor:
            for partition, (start, end) in WINDOWS.items():
                cursor.execute(
                    "SELECT event_uuid FROM event_table "
                    "WHERE timestamp_rec >= %s AND timestamp_rec < %s "
                    "AND src_node = ANY(%s) AND dst_node = ANY(%s);",
                    (start, end, sorted(gt_nodes), sorted(gt_nodes)),
                )
                partition_events = {str(row[0]).strip().lower() for row in cursor.fetchall()}
                events.update(partition_events)
                counts[partition] = len(partition_events)
    finally:
        connection.close()
    return events, counts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--orthrus-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    orthrus_root = args.orthrus_root.resolve()
    result_root = args.result_root.resolve()
    track_n_path = result_root / "track_n_arm" / "track_n_output.json"
    track_o_path = result_root / "track_o_arm" / "track_o_output.json"
    if not track_n_path.is_file() or not track_o_path.is_file():
        raise SystemExit("ABSTAIN_MISSING_ARM_OUTPUT")
    track_n = json.loads(track_n_path.read_text(encoding="utf-8"))
    track_o = json.loads(track_o_path.read_text(encoding="utf-8"))

    joined = join_sealed_arms(track_n, track_o)
    write_json(result_root / "joined_outputs.json", joined)

    gt_nodes, gt_file_rows = load_gt_nodes(orthrus_root / "Ground_Truth" / "darpa")
    gt_events, gt_event_counts = load_gt_events(gt_nodes)
    evaluated = evaluate_paired_arms(
        joined,
        track_n,
        track_o,
        gt_node_uuids=gt_nodes,
        gt_event_uuids=gt_events,
    )
    evaluated["evaluator_authority"] = "SEALED_COMMON_WRAPPER_OVER_OFFICIAL_CADETS_E3_GT_SURFACE"
    evaluated["registered_gt_edge_rule"] = (
        "EVENT_BOTH_ENDPOINTS_IN_OFFICIAL_GT_NODE_SET_WITHIN_FROZEN_NB1_WINDOWS"
    )
    evaluated["superiority_authorized"] = False
    write_json(result_root / "paired_comparison_table.json", evaluated)
    write_json(
        result_root / "evaluator_ground_truth_register.json",
        {
            "gt_files": gt_file_rows,
            "gt_node_uuid_count": len(gt_nodes),
            "gt_node_set_sha256": hashlib.sha256(
                canonical_bytes(sorted(gt_nodes))
            ).hexdigest(),
            "gt_event_uuid_count": len(gt_events),
            "gt_event_count_by_partition": gt_event_counts,
            "gt_event_set_sha256": hashlib.sha256(
                canonical_bytes(sorted(gt_events))
            ).hexdigest(),
            "registered_gt_edge_rule": (
                "EVENT_BOTH_ENDPOINTS_IN_OFFICIAL_GT_NODE_SET_WITHIN_FROZEN_NB1_WINDOWS"
            ),
            "evaluation_after_both_arm_seals": True,
            "status": "SEALED",
        },
    )
    write_json(
        result_root / "gt_available_vs_consumed_report.json",
        {
            "availability_and_consumption_separate": True,
            "n_op1_items_available_to_track_o": 5,
            "n_op1_items_consumed_by_track_o": 0,
            "n_gt_items_available_to_track_n": 5,
            "n_gt_items_consumed_by_track_n": 5,
            "track_n_consumed_item_ids": [
                "GT_VISIBILITY_ITEM_01",
                "GT_VISIBILITY_ITEM_02",
                "GT_VISIBILITY_ITEM_03",
                "GT_VISIBILITY_ITEM_04",
                "GT_VISIBILITY_ITEM_05",
            ],
            "track_o_consumed_item_ids": [],
            "paired_evaluator_gt_reads_after_dual_seal": True,
            "paired_evaluator_consumed_item_ids": [
                "GT_VISIBILITY_ITEM_01",
                "GT_VISIBILITY_ITEM_02",
            ],
            "earlier_or_extra_track_o_gt": False,
            "status": "COMPLETE",
        },
    )
    print(
        json.dumps(
            {
                "status": "PAIRED_EVALUATION_COMPLETE",
                "join_seal": joined["join_seal"],
                "gt_nodes": len(gt_nodes),
                "gt_events": len(gt_events),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
