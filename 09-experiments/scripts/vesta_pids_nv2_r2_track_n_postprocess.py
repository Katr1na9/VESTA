from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import psycopg2
import torch

from vesta_pids_nv2_r2_comparison import (
    build_track_n_partition_output,
    canonical_bytes,
    seal_arm,
)


PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def graph_partition(graph_path: str) -> str:
    parts = Path(graph_path).parts
    matches = [part for part in parts if part in PARTITIONS]
    if len(matches) != 1:
        raise ValueError(f"GRAPH_PARTITION_NOT_UNIQUE:{graph_path}")
    return matches[0]


def load_pois(path: Path) -> dict[int, list[int]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    if len(rows) != 6:
        raise ValueError("ORTHRUS_DETAILED_CSV_SHAPE_MISMATCH")
    pois = [int(value) for value in rows[0] if value != ""]
    time_windows = [int(value) for value in rows[1] if value != ""]
    if len(pois) != len(time_windows):
        raise ValueError("ORTHRUS_DETAILED_CSV_POI_TW_MISMATCH")
    result: dict[int, list[int]] = {}
    for poi, time_window in zip(pois, time_windows):
        result.setdefault(time_window, []).append(poi)
    return result


def exact_node_mapping(node_ids: set[int]) -> dict[int, str]:
    if not node_ids:
        return {}
    connection = psycopg2.connect(
        host="postgres", port=5432, dbname="cadets_e3", user="postgres", password="postgres"
    )
    try:
        mapping: dict[int, str] = {}
        with connection.cursor() as cursor:
            for table in ("subject_node_table", "file_node_table", "netflow_node_table"):
                cursor.execute(
                    f"SELECT index_id, node_uuid FROM {table} WHERE index_id = ANY(%s);",
                    (sorted(node_ids),),
                )
                for index_id, node_uuid in cursor.fetchall():
                    index_id = int(index_id)
                    normalized = str(node_uuid).strip().lower()
                    incumbent = mapping.get(index_id)
                    if incumbent is not None and incumbent != normalized:
                        raise ValueError(f"AMBIGUOUS_DATABASE_INDEX_ID:{index_id}")
                    mapping[index_id] = normalized
    finally:
        connection.close()
    missing = sorted(node_ids - set(mapping))
    if missing:
        raise ValueError(f"MISSING_DATABASE_INDEX_ID:{missing[0]}")
    return mapping


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--orthrus-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    orthrus_root = args.orthrus_root.resolve()
    result_root = args.result_root.resolve()
    arm_root = result_root / "track_n_arm"
    if (arm_root / "exit_code.txt").read_text(encoding="utf-8").strip() != "0":
        raise SystemExit("TRACK_N_RUNTIME_NOT_SUCCESSFUL")
    if not (arm_root / "finished.marker").is_file():
        raise SystemExit("TRACK_N_RUNTIME_NOT_FINISHED")

    result_paths = sorted((orthrus_root / "artifacts").rglob("results.pth"))
    if len(result_paths) != 1:
        raise SystemExit(f"ORTHRUS_RESULTS_PTH_COUNT:{len(result_paths)}")
    results_path = result_paths[0]
    detailed_paths = sorted(results_path.parent.glob("*_detailed.csv"))
    if len(detailed_paths) != 1:
        raise SystemExit(f"ORTHRUS_DETAILED_CSV_COUNT:{len(detailed_paths)}")
    detailed_path = detailed_paths[0]

    raw_results = torch.load(results_path, map_location="cpu")
    if not isinstance(raw_results, dict):
        raise SystemExit("ORTHRUS_RESULTS_NOT_MAPPING")
    tw_to_pois = load_pois(detailed_path)
    selected_by_partition: dict[str, set[int]] = {partition: set() for partition in PARTITIONS}
    pois_by_partition: dict[str, set[int]] = {partition: set() for partition in PARTITIONS}
    edges_by_partition: dict[str, list[dict[str, Any]]] = {partition: [] for partition in PARTITIONS}

    for raw_tw, raw_info in raw_results.items():
        time_window = int(raw_tw)
        info = dict(raw_info)
        partition = graph_partition(str(info["graph_dir"]))
        node_ids = {int(node_id) for node_id in info["subgraph_nodes"]}
        selected_by_partition[partition].update(node_ids)
        pois_by_partition[partition].update(int(value) for value in tw_to_pois.get(time_window, []))
        graph_path = Path(info["graph_dir"])
        if not graph_path.is_absolute():
            graph_path = orthrus_root / graph_path
        graph = torch.load(graph_path, map_location="cpu")
        for source, target, _key, data in graph.subgraph(node_ids).edges(keys=True, data=True):
            edges_by_partition[partition].append(
                {
                    "src": int(source),
                    "dst": int(target),
                    "event_uuid": str(data["event_uuid"]),
                    "event_type": str(data["label"]),
                    "timestamp_nanos": int(data["time"]),
                }
            )

    all_node_ids = set().union(*selected_by_partition.values(), *pois_by_partition.values())
    node_mapping = exact_node_mapping(all_node_ids)
    partition_outputs = {
        partition: build_track_n_partition_output(
            partition,
            node_ids=selected_by_partition[partition],
            node_id_to_uuid=node_mapping,
            poi_node_ids=pois_by_partition[partition],
            edge_rows=edges_by_partition[partition],
        )
        for partition in PARTITIONS
    }
    arm = seal_arm("TRACK_N", partition_outputs)
    write_json(arm_root / "track_n_output.json", arm)
    artifact_manifest = {
        "source_artifacts": [
            {
                "path": str(results_path.relative_to(orthrus_root)).replace("\\", "/"),
                "bytes": results_path.stat().st_size,
                "sha256": sha256_file(results_path),
            },
            {
                "path": str(detailed_path.relative_to(orthrus_root)).replace("\\", "/"),
                "bytes": detailed_path.stat().st_size,
                "sha256": sha256_file(detailed_path),
            },
        ],
        "track_n_output_sha256": sha256_file(arm_root / "track_n_output.json"),
        "arm_seal": arm["arm_seal"],
        "status": "SEALED",
    }
    write_json(arm_root / "track_n_artifact_manifest.json", artifact_manifest)
    write_json(
        arm_root / "track_n_runtime_report.json",
        {
            "runtime_invocations": 1,
            "official_command": (arm_root / "official_command.txt").read_text(encoding="utf-8").strip(),
            "semantic_patch_applied": False,
            "gt_strip_applied": False,
            "gt_items_available": 5,
            "gt_items_consumed_by_official_path": 5,
            "gt_item_consumption": {
                "GT_VISIBILITY_ITEM_01": "RAW_GT_NODE_PATH_UUID_BUNDLE",
                "GT_VISIBILITY_ITEM_02": "GT_SELECTED_TIMEWINDOW_NODE_MEMBERSHIP",
                "GT_VISIBILITY_ITEM_03": "PER_NODE_DERIVED_GT_LABEL_Y_TRUE",
                "GT_VISIBILITY_ITEM_04": "IN_RECONSTRUCTION_RAW_GT_NODE_ID_SET",
                "GT_VISIBILITY_ITEM_05": "POST_TRACE_GT_CLASSIFICATIONS_COUNTS_AND_COLORS",
            },
            "status": "SEALED_OFFICIAL_RUNTIME_OUTPUT",
        },
    )
    print(json.dumps({"status": "SEALED", "arm_seal": arm["arm_seal"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
