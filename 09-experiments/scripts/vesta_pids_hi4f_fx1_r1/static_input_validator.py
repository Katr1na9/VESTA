from __future__ import annotations

from .constants import HI4F_CHARTER_SHA256, HT2_STACK_SHA256, INPUT_FIELDS, SYSTEM_ID
from .leakage_census import census_runtime_surface


def validate_static_input(value: dict) -> dict:
    if set(value) != INPUT_FIELDS:
        raise ValueError("Track F top-level input schema mismatch")
    if value["system_id"] != SYSTEM_ID:
        raise ValueError("system_id mismatch")
    p = value["input_provenance"]
    if p != {"source_type": "SYNTHETIC", "natural_data": False, "cadets_e3": False, "ground_truth": False, "u5": False}:
        raise ValueError("synthetic provenance mismatch")
    graph = value["evidence_graph"]
    if set(graph) != {"evidence_graph_id", "nodes", "edges", "events", "identity_alias_map", "manifest_hash"}:
        raise ValueError("graph schema mismatch")
    for collection in ("nodes", "edges", "events"):
        ids = [row.get("identity") for row in graph[collection]]
        if None in ids or len(ids) != len(set(ids)):
            raise ValueError("graph identity invalid")
    if value["charter_hashes"].get("hi4f_charter_package_hash") != HI4F_CHARTER_SHA256:
        raise ValueError("HI4F charter hash mismatch")
    if value["charter_hashes"].get("ht2_stack_manifest_hash") != HT2_STACK_SHA256:
        raise ValueError("HT2 stack hash mismatch")
    census = census_runtime_surface(value)
    if census["status"] != "PASS":
        raise ValueError("runtime surface leakage")
    return {"status": "VALID", "expected_result_fields": 0, "contamination_fields": 0}

