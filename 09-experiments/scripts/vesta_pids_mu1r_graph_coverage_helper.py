from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import torch


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_id_sha256(values: set[int]) -> str:
    digest = hashlib.sha256()
    for value in sorted(values):
        digest.update(f"{value}\n".encode("ascii"))
    return digest.hexdigest()


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit("usage: helper <native-view.json> <orthrus-root> <binding.jsonl>")
    view_path, orthrus_root, binding_path = map(Path, sys.argv[1:])
    view = json.loads(view_path.read_text(encoding="utf-8"))
    graph_rows = view["graphs"]["rows"]
    if len(graph_rows) != 333 or view["graphs"]["record_count"] != 333:
        raise SystemExit("MU1_GRAPH_MANIFEST_NOT_333")
    required: set[int] = set()
    graph_node_occurrences = 0
    graph_hash_mismatch = []
    non_integer_nodes = []
    for row in graph_rows:
        path = orthrus_root / row["path"]
        actual_sha = sha_file(path)
        if actual_sha != row["sha256"]:
            graph_hash_mismatch.append(row["path"])
            continue
        graph = torch.load(path, map_location="cpu")
        nodes = list(graph.nodes())
        graph_node_occurrences += len(nodes)
        for node in nodes:
            if isinstance(node, bool):
                non_integer_nodes.append(repr(node))
            elif isinstance(node, int):
                required.add(node)
            elif isinstance(node, str) and node.isascii() and node.isdecimal() and str(int(node)) == node:
                required.add(int(node))
            else:
                non_integer_nodes.append(repr(node))
    binding_ids: set[int] = set()
    binding_keys_ok = True
    with binding_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            binding_keys_ok = binding_keys_ok and set(row) == {"index_id", "canonical_entity_uuid"}
            binding_ids.add(int(row["index_id"]))
    missing = sorted(required - binding_ids)
    report = {
        "n_graphs": len(graph_rows),
        "n_graph_node_occurrences": graph_node_occurrences,
        "n_mu1_nodes_required": len(required),
        "n_mu1_nodes_mapped": len(required) - len(missing),
        "n_binding_ids": len(binding_ids),
        "required_index_ids_sha256": canonical_id_sha256(required),
        "n_missing_required": len(missing),
        "missing_required_index_ids": missing[:100],
        "n_graph_hash_mismatch": len(graph_hash_mismatch),
        "graph_hash_mismatch": graph_hash_mismatch,
        "n_non_integer_nodes": len(non_integer_nodes),
        "non_integer_node_samples": non_integer_nodes[:20],
        "binding_keys_identity_only": binding_keys_ok,
        "detector_artifact_loaded": False,
        "detector_cut_coverage_basis": "official MU1 transfer admits a detector node only when node_id is present in a registered window graph; therefore the 333-graph node union covers every detector node_id that can enter reconstruction",
        "gt_read": False,
        "status": "PASS" if not missing and not graph_hash_mismatch and not non_integer_nodes and binding_keys_ok else "FAIL",
    }
    sys.stdout.write(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())