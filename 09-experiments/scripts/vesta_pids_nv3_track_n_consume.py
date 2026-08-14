from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

from vesta_pids_nv2_r2_track_n_postprocess_v2 import normalize_numeric_graph_node_keys
from vesta_pids_nv3_comparison import (
    PARTITIONS,
    WORK_ORDER,
    build_track_n_partition_output,
    canonical_bytes,
    seal_arm,
)


EXPECTED_RESULTS_SHA256 = "d65f016e6c7dc7a5f828a3d182442760b405fcc2928a7de1fa6c1eb76a2b62fa"
EXPECTED_DETAILED_SHA256 = "378aaa39621911df1c6143933513b684201dc3ad655c4bbb6d0c337fee916451"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def graph_partition(graph_path: str) -> str:
    matches = [part for part in Path(graph_path).parts if part in PARTITIONS]
    if len(matches) != 1:
        raise ValueError(f"GRAPH_PARTITION_NOT_UNIQUE:{graph_path}")
    return matches[0]


def load_pois(path: Path) -> dict[int, list[int]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    if len(rows) != 6:
        raise ValueError("ORTHRUS_DETAILED_CSV_SHAPE_MISMATCH")
    pois = [int(value) for value in rows[0] if value]
    time_windows = [int(value) for value in rows[1] if value]
    if len(pois) != len(time_windows):
        raise ValueError("ORTHRUS_DETAILED_CSV_POI_TW_MISMATCH")
    result: dict[int, list[int]] = {}
    for poi, time_window in zip(pois, time_windows):
        result.setdefault(time_window, []).append(poi)
    return result


def exact_node_mapping(node_ids: set[int]) -> dict[int, str]:
    import psycopg2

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


def load_with_numeric_graph_compatibility(path: Path, *, map_location: str = "cpu") -> Any:
    import networkx as nx
    import torch

    value = torch.load(path, map_location=map_location)
    return normalize_numeric_graph_node_keys(value) if isinstance(value, nx.Graph) else value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--orthrus-root", required=True, type=Path)
    parser.add_argument("--np4-result-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    orthrus_root = args.orthrus_root.resolve()
    np4_root = args.np4_result_root.resolve()
    result_root = args.result_root.resolve()

    phase0 = json.loads((result_root / "phase0_independent_verifier_report.json").read_text())
    source = json.loads((result_root / "track_n_arm_source_decision.json").read_text())
    eligibility = json.loads((result_root / "np4_consume_eligibility_attestation.json").read_text())
    if phase0.get("status") != "MATCH" or source.get("track_n_source") != "NP4_CONSUMED":
        raise SystemExit("PHASE0_OR_SOURCE_DECISION_NOT_SEALED")
    if eligibility.get("status") != "PASS_ELIGIBLE_FOR_CONSUMPTION":
        raise SystemExit("NP4_CONSUME_INELIGIBLE")

    arm_root = result_root / "track_n_arm"
    if arm_root.exists():
        raise SystemExit("TRACK_N_ARM_ROOT_ALREADY_EXISTS")
    arm_root.mkdir(parents=True)

    artifact_manifest = json.loads((np4_root / "post_run_artifact_manifest.json").read_text())
    declared = {row["path"]: row for row in artifact_manifest["files"]}
    results_rows = [row for row in artifact_manifest["files"] if row.get("is_results_pth")]
    detailed_rows = [row for row in artifact_manifest["files"] if row["path"].endswith("_detailed.csv")]
    if len(results_rows) != 1 or len(detailed_rows) != 1:
        raise SystemExit("NP4_SOURCE_ARTIFACT_SHAPE_MISMATCH")
    results_row, detailed_row = results_rows[0], detailed_rows[0]
    if results_row["sha256"] != EXPECTED_RESULTS_SHA256 or detailed_row["sha256"] != EXPECTED_DETAILED_SHA256:
        raise SystemExit("NP4_SOURCE_ARTIFACT_PIN_MISMATCH")
    results_path = orthrus_root / "artifacts" / results_row["path"]
    detailed_path = orthrus_root / "artifacts" / detailed_row["path"]
    if sha256_file(results_path) != EXPECTED_RESULTS_SHA256:
        raise SystemExit("NP4_RESULTS_PTH_LIVE_SHA_MISMATCH")
    if sha256_file(detailed_path) != EXPECTED_DETAILED_SHA256:
        raise SystemExit("NP4_DETAILED_CSV_LIVE_SHA_MISMATCH")

    raw_results = load_with_numeric_graph_compatibility(results_path)
    if not isinstance(raw_results, dict):
        raise SystemExit("ORTHRUS_RESULTS_NOT_MAPPING")
    tw_to_pois = load_pois(detailed_path)
    selected_by_partition = {partition: set() for partition in PARTITIONS}
    pois_by_partition = {partition: set() for partition in PARTITIONS}
    edges_by_partition: dict[str, list[dict[str, Any]]] = {partition: [] for partition in PARTITIONS}
    for raw_tw, raw_info in raw_results.items():
        time_window, info = int(raw_tw), dict(raw_info)
        partition = graph_partition(str(info["graph_dir"]))
        node_ids = {int(node_id) for node_id in info["subgraph_nodes"]}
        selected_by_partition[partition].update(node_ids)
        pois_by_partition[partition].update(int(value) for value in tw_to_pois.get(time_window, []))
        graph_path = Path(info["graph_dir"])
        if not graph_path.is_absolute():
            graph_path = orthrus_root / graph_path
        graph = load_with_numeric_graph_compatibility(graph_path)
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
    outputs = {
        partition: build_track_n_partition_output(
            partition,
            node_ids=selected_by_partition[partition],
            node_id_to_uuid=node_mapping,
            poi_node_ids=pois_by_partition[partition],
            edge_rows=edges_by_partition[partition],
        )
        for partition in PARTITIONS
    }
    arm = seal_arm("TRACK_N", outputs)
    output_path = arm_root / "track_n_output.json"
    write_json(output_path, arm)
    source_rows = [
        {"path": row["path"], "bytes": row["size_bytes"], "sha256": row["sha256"]}
        for row in (results_row, detailed_row)
    ]
    write_json(
        arm_root / "track_n_artifact_manifest.json",
        {
            "source_work_order": "vesta-pids-np4-track-n-official-survivability-retry-under-ns2-v0.3-and-ng1-gt-v0.1",
            "source_artifacts": source_rows,
            "source_np4_manifest_sha256": sha256_file(np4_root / "post_run_artifact_manifest.json"),
            "track_n_output_sha256": sha256_file(output_path),
            "arm_seal": arm["arm_seal"],
            "status": "SEALED_NP4_CONSUMED",
        },
    )
    report = {
        "work_order": WORK_ORDER,
        "track_n_source": "NP4_CONSUMED",
        "runtime_invocations_in_nv3": 0,
        "np4_results_pth_sha256": EXPECTED_RESULTS_SHA256,
        "representation_postprocessor": "EXACT_ASCII_DECIMAL_STRING_TO_INTEGER_FAIL_CLOSED_ON_NON_NUMERIC_OR_COLLISION",
        "semantic_patch_applied": False,
        "gt_strip_applied": False,
        "gt_items_available": 5,
        "gt_items_consumed_by_official_np4_path": 5,
        "status": "SEALED_NP4_CONSUMED_OUTPUT",
    }
    write_json(arm_root / "track_n_runtime_report.json", report)
    write_json(
        result_root / "track_n_arm_output_seal.json",
        {
            "arm_seal": arm["arm_seal"],
            "output_sha256": sha256_file(output_path),
            "partitions": list(PARTITIONS),
            "track_n_source": "NP4_CONSUMED",
            "runtime_invocations_in_nv3": 0,
            "status": "SEALED",
        },
    )
    print(json.dumps({"status": "SEALED", "arm_seal": arm["arm_seal"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
