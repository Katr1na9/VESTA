from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-v0.1"
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
CAPTURE_ID = "CADETS_E3"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def graph_partition(path: str) -> str:
    for partition in PARTITIONS:
        if f"/{partition}/" in path.replace("\\", "/"):
            return partition
    raise ValueError(f"UNREGISTERED_GRAPH_PARTITION:{path}")


def shared_projection(detector: Path, native_view: Path, out: Path) -> None:
    import torch

    raw = torch.load(detector, map_location="cpu")
    if not isinstance(raw, dict):
        raise SystemExit("DETECTOR_NOT_MAPPING")
    rows = []
    source_fields: set[str] = set()
    for raw_node_id, value in raw.items():
        if not isinstance(value, dict):
            raise SystemExit("DETECTOR_VALUE_NOT_MAPPING")
        source_fields.update(str(key) for key in value)
        if not {"score", "y_hat"}.issubset(value):
            raise SystemExit("DETECTOR_REQUIRED_FIELD_MISSING")
        node_id = int(raw_node_id)
        score = float(value["score"])
        y_hat = int(value["y_hat"])
        if y_hat not in {0, 1}:
            raise SystemExit("INVALID_Y_HAT")
        rows.append({"node_id": str(node_id), "score_hex": score.hex(), "y_hat": y_hat})
    rows.sort(key=lambda row: int(row["node_id"]))
    projection_bytes = b"".join(canonical(row) for row in rows)
    projection_path = out / "shared_mu1_detector_projection.jsonl"
    projection_path.write_bytes(projection_bytes)
    view = load(native_view)
    graph_rows = view["graphs"]["rows"]
    if len(graph_rows) != 333:
        raise SystemExit("MU1_GRAPH_COUNT_MISMATCH")
    graph_manifest = [{"partition": graph_partition(row["path"]), "path": row["path"],
                       "sha256": row["sha256"], "size_bytes": row["size_bytes"],
                       "time_window": row["time_window"]} for row in graph_rows]
    write(out / "shared_mu1_graph_manifest.json", {"work_order": WORK_ORDER, "rows": graph_manifest,
          "n_graphs": len(graph_manifest), "native_manifest_sha256": view["graphs"]["manifest_record_sha256"], "status": "FROZEN"})
    forbidden_output = {"y_true", "tw_with_max_loss", "path", "cmd", "label"}
    output_keys = set(rows[0]) if rows else set()
    write(out / "shared_gt_free_projection_report.json", {
        "work_order": WORK_ORDER, "source_detector_sha256": sha_file(detector),
        "source_fields_observed_by_adapter_schema": sorted(source_fields),
        "projection_fields": sorted(output_keys), "forbidden_fields_in_projection": sorted(output_keys & forbidden_output),
        "n_records": len(rows), "n_pois": sum(row["y_hat"] == 1 for row in rows),
        "projection_sha256": sha_file(projection_path), "y_true_value_accessed": False,
        "tw_with_max_loss_value_accessed": False, "detection_rerun": False,
        "status": "PASS" if output_keys == {"node_id", "score_hex", "y_hat"} and not output_keys & forbidden_output else "FAIL",
    })


def load_projection(path: Path) -> tuple[dict[str, float], set[str]]:
    scores: dict[str, float] = {}
    pois: set[str] = set()
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if set(row) != {"node_id", "score_hex", "y_hat"}:
                raise SystemExit("PROJECTION_SCHEMA_VIOLATION")
            scores[row["node_id"]] = float.fromhex(row["score_hex"])
            if row["y_hat"] == 1:
                pois.add(row["node_id"])
    return scores, pois


def load_binding(path: Path) -> dict[int, str]:
    if sha_file(path) != BINDING_SHA:
        raise SystemExit("BINDING_SHA_MISMATCH")
    mapping: dict[int, str] = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if set(row) != {"index_id", "canonical_entity_uuid"}:
                raise SystemExit("BINDING_SCHEMA_VIOLATION")
            mapping[int(row["index_id"])] = row["canonical_entity_uuid"]
    return mapping


def edge_rows(graph: Any, selected: set[str], mapping: dict[int, str]) -> list[dict[str, Any]]:
    rows = []
    for src, dst, _key, data in graph.edges(keys=True, data=True):
        if str(src) not in selected or str(dst) not in selected:
            continue
        rows.append({"event_uuid": str(data["event_uuid"]).lower(), "subject_uuid": mapping[int(src)],
                     "object_uuid": mapping[int(dst)], "event_type": str(data["label"]),
                     "timestamp_nanos": int(data["time"])})
    rows.sort(key=lambda row: (row["timestamp_nanos"], row["event_uuid"], row["subject_uuid"], row["object_uuid"]))
    return rows


def partition_output(partition: str, selected: set[str], pois: set[str], edges: list[dict[str, Any]],
                     mapping: dict[int, str], arm: str) -> dict[str, Any]:
    missing = sorted(int(node) for node in selected if int(node) not in mapping)
    if missing:
        raise SystemExit(f"MISSING_BINDING:{missing[0]}")
    nodes = sorted({mapping[int(node)] for node in selected})
    entries = sorted({mapping[int(node)] for node in selected & pois})
    body: dict[str, Any] = {"unit_id": UNIT_ID, "capture_id": CAPTURE_ID,
        "member_graph_partition": partition, "canonical_entity_uuid": entries[0] if entries else (nodes[0] if nodes else None),
        "canonical_event_uuid": edges[0]["event_uuid"] if edges else None,
        "selected_subgraph": {"nodes": nodes, "edges": edges}}
    if arm == "N":
        body.update({"entry_candidates": entries, "impact_candidates": [],
                     "ordered_attack_steps": [{"step_index": i, "source_identity": e["subject_uuid"],
                       "target_identity": e["object_uuid"], "event_identity": e["event_uuid"],
                       "event_type": e["event_type"], "timestamp_nanos": e["timestamp_nanos"]} for i, e in enumerate(edges)],
                     "native_reconstruction_status": "ORTHRUS_DEPIMPACT_CORE_GT_BLIND_RECONSTRUCTED"})
    else:
        body.update({"entry_claims": [{"identity": entries[0], "basis": "MU1_GRAPH_DIRECT_DEPENDENCY"}] if entries else [],
                     "impact_claims": [{"identity": edges[0]["object_uuid"], "basis": "DIRECT_EVENT_OBJECT"}] if edges else [],
                     "ordered_trace_steps": [{"step_index": i, "source_identity": e["subject_uuid"],
                       "target_identity": e["object_uuid"], "event_identity": e["event_uuid"],
                       "event_type": e["event_type"], "timestamp_nanos": e["timestamp_nanos"]} for i, e in enumerate(edges)],
                     "track_o_status": "VESTA_MU1_DIRECT_DEPENDENCY_RECONSTRUCTED"})
    return {**body, "output_seal": sha_bytes(canonical(body))}


def seal_arm(arm_id: str, partitions: dict[str, Any], runtime_seconds: float) -> dict[str, Any]:
    body = {"work_order": WORK_ORDER, "arm_id": arm_id, "unit_id": UNIT_ID, "capture_id": CAPTURE_ID,
            "partitions": {p: partitions[p] for p in PARTITIONS}, "runtime_seconds": runtime_seconds,
            "binding_sha256": BINDING_SHA, "binding_use": "OUTPUT_IDENTITY_PROJECTION_ONLY", "status": "SEALED"}
    return {**body, "arm_seal": sha_bytes(canonical(body))}


def arm_n(projection: Path, graph_manifest: Path, orthrus: Path, binding_path: Path, out: Path) -> None:
    import torch
    sys.path.insert(0, str(orthrus / "src"))
    from attack_reconstruction.tracing_methods.depimpact_utils import DEPIMPACT

    scores, pois = load_projection(projection)
    manifest = load(graph_manifest)["rows"]
    start = time.time()
    raw_selected: dict[str, set[str]] = {p: set() for p in PARTITIONS}
    graph_cache: list[tuple[str, Any]] = []
    pois_seen: set[str] = set()
    for row in manifest:
        path = orthrus / row["path"]
        if sha_file(path) != row["sha256"]:
            raise SystemExit("GRAPH_SHA_MISMATCH")
        graph = torch.load(path, map_location="cpu")
        graph_cache.append((row["partition"], graph))
        local_pois = sorted(pois & {str(n) for n in graph.nodes()}, key=int)
        for poi in local_pois:
            selected = {str(n) for n in DEPIMPACT(graph, poi, scores, "component", "degree").run()}
            raw_selected[row["partition"]].update(selected)
            pois_seen.add(poi)
    if pois_seen != pois:
        raise SystemExit("POI_NOT_PRESENT_IN_MU1_GRAPHS")
    mapping = load_binding(binding_path)
    partitions: dict[str, Any] = {}
    for partition in PARTITIONS:
        selected = raw_selected[partition]
        edges: list[dict[str, Any]] = []
        for p, graph in graph_cache:
            if p == partition:
                edges.extend(edge_rows(graph, selected, mapping))
        edges.sort(key=lambda row: (row["timestamp_nanos"], row["event_uuid"], row["subject_uuid"], row["object_uuid"]))
        partitions[partition] = partition_output(partition, selected, pois, edges, mapping, "N")
    arm = seal_arm("TRACK_N", partitions, time.time() - start)
    write(out / "arm_n_output.json", arm)
    write(out / "arm_n_orthrus_reconstruction_output_seal.json", {"work_order": WORK_ORDER,
          "arm_seal": arm["arm_seal"], "output_sha256": sha_file(out / "arm_n_output.json"),
          "n_pois": len(pois), "n_pois_seen": len(pois_seen), "runtime_invocations": 1, "status": "SEALED"})


def arm_v(projection: Path, graph_manifest: Path, orthrus: Path, binding_path: Path, out: Path) -> None:
    import torch

    _scores, pois = load_projection(projection)
    manifest = load(graph_manifest)["rows"]
    start = time.time()
    candidates: dict[str, list[tuple[tuple[Any, ...], str, str, dict[str, Any]]]] = defaultdict(list)
    for row in manifest:
        path = orthrus / row["path"]
        if sha_file(path) != row["sha256"]:
            raise SystemExit("GRAPH_SHA_MISMATCH")
        graph = torch.load(path, map_location="cpu")
        for src, dst, _key, data in graph.edges(keys=True, data=True):
            if str(src) not in pois and str(dst) not in pois:
                continue
            event_uuid = str(data["event_uuid"]).lower()
            key = (int(data["time"]), event_uuid, int(src), int(dst))
            candidates[row["partition"]].append((key, str(src), str(dst), data))
    if any(not candidates[p] for p in PARTITIONS):
        raise SystemExit("NO_POI_ADJACENT_DIRECT_DEPENDENCY_IN_PARTITION")
    chosen = {p: min(candidates[p], key=lambda item: item[0]) for p in PARTITIONS}
    mapping = load_binding(binding_path)
    partitions: dict[str, Any] = {}
    for partition in PARTITIONS:
        key, src, dst, data = chosen[partition]
        selected = {src, dst}
        edge = {"event_uuid": key[1], "subject_uuid": mapping[int(src)], "object_uuid": mapping[int(dst)],
                "event_type": str(data["label"]), "timestamp_nanos": key[0]}
        partitions[partition] = partition_output(partition, selected, pois, [edge], mapping, "V")
    arm = seal_arm("TRACK_O", partitions, time.time() - start)
    write(out / "arm_v_output.json", arm)
    write(out / "arm_v_vesta_downstream_output_seal.json", {"work_order": WORK_ORDER,
          "arm_seal": arm["arm_seal"], "output_sha256": sha_file(out / "arm_v_output.json"),
          "runtime_invocations": 1, "historical_to1_scores_reused": False, "status": "SEALED"})


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    shared = sub.add_parser("shared")
    shared.add_argument("--detector", type=Path, required=True); shared.add_argument("--native-view", type=Path, required=True); shared.add_argument("--out", type=Path, required=True)
    for name in ("arm-n", "arm-v"):
        p = sub.add_parser(name); p.add_argument("--projection", type=Path, required=True); p.add_argument("--graph-manifest", type=Path, required=True)
        p.add_argument("--orthrus", type=Path, required=True); p.add_argument("--binding", type=Path, required=True); p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "shared": shared_projection(args.detector, args.native_view, args.out)
    elif args.command == "arm-n": arm_n(args.projection, args.graph_manifest, args.orthrus, args.binding, args.out)
    else: arm_v(args.projection, args.graph_manifest, args.orthrus, args.binding, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
