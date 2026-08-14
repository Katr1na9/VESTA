from __future__ import annotations

import copy

from .action_contract_builder import build_j16_action, build_j17_action, build_j18_action
from .canonical_json import canonical_sha256
from .constants import FIXTURE_IDS, HI4F_CHARTER_SHA256, HT2_STACK_SHA256, SYSTEM_ID
from .lineage_builder import build_lineage
from .recipe_validator import validate_recipe
from .semantic_manifest import build_semantic_manifest
from .static_input_validator import validate_static_input
from .synthetic_namespace import synthetic_id


def _node(fid: str, role: str, index: int, object_type="FILE", timestamp=200):
    return {"identity": synthetic_id(fid, role, index), "object_type": object_type, "host_id": synthetic_id(fid, "host", 1), "process_id": synthetic_id(fid, "process", 1), "timestamp": timestamp}


def build_raw_input(fixture_id: str) -> dict:
    seed = _node(fixture_id, "node", 1, "PROCESS", 100)
    mid = _node(fixture_id, "node", 2, "FILE", 200)
    terminal = _node(fixture_id, "node", 3, "FILE", 300)
    nodes = [seed, mid, terminal]
    edges = [
        {"identity": synthetic_id(fixture_id, "edge", 1), "source": seed["identity"], "target": mid["identity"], "event_id": synthetic_id(fixture_id, "event", 1), "event_type": "EVENT_WRITE", "timestamp": 200, "host_id": seed["host_id"], "process_id": seed["process_id"]},
        {"identity": synthetic_id(fixture_id, "edge", 2), "source": mid["identity"], "target": terminal["identity"], "event_id": synthetic_id(fixture_id, "event", 2), "event_type": "EVENT_WRITE", "timestamp": 300, "host_id": seed["host_id"], "process_id": seed["process_id"]},
    ]
    events = [{"identity": e["event_id"], "event_type": e["event_type"], "timestamp": e["timestamp"]} for e in edges]
    alias = {}
    question_types = ["CAUSAL_ROUTE"]
    if fixture_id.startswith(("J02_", "J03_", "J04_", "J05_", "J14_", "J15_", "J20_")):
        branch = _node(fixture_id, "node", 4, "FILE", 300)
        nodes.append(branch)
        edge = {"identity": synthetic_id(fixture_id, "edge", 3), "source": mid["identity"], "target": branch["identity"], "event_id": synthetic_id(fixture_id, "event", 3), "event_type": "EVENT_WRITE", "timestamp": 300, "host_id": seed["host_id"], "process_id": seed["process_id"]}
        edges.append(edge)
        events.append({"identity": edge["event_id"], "event_type": edge["event_type"], "timestamp": edge["timestamp"]})
        if fixture_id.startswith("J03_"):
            alias[branch["identity"]] = terminal["identity"]
    if fixture_id.startswith(("J06_", "J07_", "J13_")):
        nodes, edges, events = [seed], [], []
    if fixture_id.startswith(("J08_", "J09_")):
        question_types = ["CAUSAL_ROUTE", "ARTIFACT_CREATOR"]
    if fixture_id.startswith("J10_"):
        alias[mid["identity"]] = terminal["identity"]
    return {
        "run_id": synthetic_id(fixture_id, "run", 1),
        "contract_version": "v0.1",
        "system_id": SYSTEM_ID,
        "input_provenance": {"source_type": "SYNTHETIC", "natural_data": False, "cadets_e3": False, "ground_truth": False, "u5": False},
        "shared_reconstruction_input": {"scope_id": synthetic_id(fixture_id, "scope", 1), "evidence_graph_id": synthetic_id(fixture_id, "graph", 1), "time_scope": {"start": 100, "end": 500}, "boundary_scope": {"host_id": seed["host_id"], "process_id": seed["process_id"]}},
        "evidence_graph": {"evidence_graph_id": synthetic_id(fixture_id, "graph", 1), "nodes": nodes, "edges": edges, "events": events, "identity_alias_map": alias, "manifest_hash": synthetic_id(fixture_id, "source", 1)},
        "detector_artifacts": {"batch_id": synthetic_id(fixture_id, "batch", 1), "model_id": synthetic_id(fixture_id, "model", 1), "artifact_id": synthetic_id(fixture_id, "artifact", 1), "anomaly_scores": [{"identity": seed["identity"], "score": 0.9}], "frozen_seeds": [{"identity": seed["identity"], "source_artifact_id": synthetic_id(fixture_id, "seed", 1), "question_types": question_types}], "frozen_POIs": []},
        "visibility_contract": {"visibility_contract_id": "track-f-gt-blind-v0.1", "ground_truth_visible": False, "evaluator_output_visible": False, "track_n_private_state_visible": False},
        "mechanism_configuration": {"allowed_directions": ["FORWARD"], "allowed_event_types": ["EVENT_WRITE"], "max_depth": 2, "time_window": {"start": 100, "end": 500}, "enforce_host_boundary": True, "enforce_process_boundary": True, "max_trace_proposals": 8},
        "charter_hashes": {"hi4f_charter_package_hash": HI4F_CHARTER_SHA256, "semantic_divergence_registry_hash": "e0e03601ba244716bb25ea41fb924efa6ac18ae0fc31ea98543998f9b5605dbe", "stage_charter_hash": "47511d6948dc2ed533249154403335b652a25bbbea7c858b01496731274af003", "determinism_contract_hash": "331b7b2291d4fe3ea604c6db5f51e5bba4978ee6e4745b3e370be4d471b3c811", "ht2_stack_manifest_hash": HT2_STACK_SHA256},
    }


def materialize_fixture(fixture_contract: dict, *, materialization_recipe: dict, frozen_contract_bundle: dict, field_authority_registry: dict, synthetic_namespace_contract: dict, placeholder_registry: dict, owner_authority: dict | None = None) -> dict:
    fixture_id = fixture_contract["fixture_id"]
    validate_recipe(materialization_recipe)
    if fixture_id.startswith(("J16_", "J17_")) and owner_authority is None:
        raise ValueError("A1 authority required")
    raw = build_raw_input(fixture_id)
    validate_static_input(raw)
    authority_profile = frozen_contract_bundle.get("authority_profile", "UNKNOWN")
    semantic = build_semantic_manifest(fixture_id, authority_profile)
    action = build_j16_action() if fixture_id.startswith("J16_") else build_j17_action() if fixture_id.startswith("J17_") else build_j18_action() if fixture_id.startswith("J18_") else None
    recipe_sha = canonical_sha256(materialization_recipe)
    raw_sha = canonical_sha256(raw)
    semantic_sha = canonical_sha256(semantic)
    action_sha = canonical_sha256(action) if action else None
    lineage = build_lineage(fixture_id, materialization_recipe["source_contract_sha256"], materialization_recipe["historical_expected_registry_sha256"], recipe_sha, raw_sha, semantic_sha, action_sha)
    return {"materialization_status": "MATERIALIZED", "fixture_id": fixture_id, "historical_contract_sha256": materialization_recipe["source_contract_sha256"], "owner_authority_sha256": materialization_recipe.get("A1_authority_reference") or "NONE", "recipe_sha256": recipe_sha, "executable_raw_input": raw, "executable_raw_input_sha256": raw_sha, "semantic_manifest": semantic, "lineage": lineage, "action_contract": action, "diagnostics": []}


def materialize_fixture_bundle(fixture_specs: list[dict], *, materialization_contract_bundle: dict) -> dict:
    if len(fixture_specs) != 19 or {row.get("fixture_id") for row in fixture_specs} != set(FIXTURE_IDS):
        return {"bundle_status": "NOT_FROZEN", "partial_output": False}
    return {"bundle_status": "FROZEN", "fixture_count": 19, "partial_output": False}

