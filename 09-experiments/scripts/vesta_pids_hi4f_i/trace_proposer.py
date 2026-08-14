from __future__ import annotations

from collections import deque

from .canonical_json import canonical_sha256
from .cost_counters import empty_cost_counters
from .graph_index import build_graph_index


def _resolve_identity(identity: str, index: dict, counters: dict) -> tuple[str | None, dict]:
    counters["identity_resolution_operations"] += 1
    if identity in index["nodes"]:
        return identity, {"source_identity": identity, "track_f_identity": identity, "ht2_facing_identity": identity, "mapping_rule": "IDENTITY", "mapping_status": "EXACT", "recomputable": True}
    alias = index["identity_alias_map"].get(identity)
    if alias in index["nodes"]:
        return alias, {"source_identity": identity, "explicit_alias_resolution": alias, "track_f_identity": alias, "ht2_facing_identity": alias, "mapping_rule": "EXPLICIT_ALIAS_MAP", "mapping_status": "EXACT", "recomputable": True}
    return None, {"source_identity": identity, "track_f_identity": None, "ht2_facing_identity": None, "mapping_rule": "NONE", "mapping_status": "UNRESOLVED", "recomputable": True}


def propose_dependency_traces(focal_triggers: list[dict], *, evidence_index: dict, traversal_contract: dict, mechanism_config: dict) -> dict:
    index = build_graph_index(evidence_index)
    counters = empty_cost_counters()
    proposals = []
    diagnostics = []
    allowed_directions = set(traversal_contract.get("allowed_directions", []))
    allowed_types = set(traversal_contract.get("allowed_event_types", []))
    max_depth = int(traversal_contract.get("max_depth", 0))
    max_proposals = int(mechanism_config.get("max_trace_proposals", 0))
    time_window = traversal_contract.get("time_window", {})
    for trigger in focal_triggers:
        start, lineage = _resolve_identity(trigger["focal_object_id"], index, counters)
        if start is None:
            diagnostics.append({"object_identity": trigger["focal_object_id"], "severity": "ERROR", "error_code": "UNRESOLVED_EXPLICIT_IDENTITY", "field_path": "$.focal_object_id"})
            continue
        queue = deque([(start, [], (start,))])
        while queue and len(proposals) < max_proposals:
            current, steps, path_nodes = queue.popleft()
            counters["nodes_considered"] += 1
            if "FORWARD" in allowed_directions:
                neighbors = index["adjacency"].get(current, [])
            elif "BACKWARD" in allowed_directions:
                neighbors = index["reverse_adjacency"].get(current, [])
            else:
                neighbors = []
            counters["neighbor_enumerations"] += 1
            accepted = []
            for edge in neighbors:
                counters["edges_considered"] += 1
                counters["events_considered"] += 1
                if edge.get("event_type") not in allowed_types:
                    counters["edge_type_rejections"] += 1
                    continue
                timestamp = int(edge.get("timestamp", 0))
                if timestamp < int(time_window.get("start", timestamp)) or timestamp > int(time_window.get("end", timestamp)):
                    counters["time_boundary_rejections"] += 1
                    continue
                boundary = trigger["boundary_scope"]
                if traversal_contract.get("enforce_host_boundary") and edge.get("host_id") != boundary.get("host_id"):
                    counters["host_boundary_rejections"] += 1
                    continue
                if traversal_contract.get("enforce_process_boundary") and edge.get("process_id") != boundary.get("process_id"):
                    counters["process_boundary_rejections"] += 1
                    continue
                target = edge["target"] if "FORWARD" in allowed_directions else edge["source"]
                resolved, target_lineage = _resolve_identity(target, index, counters)
                if resolved is None:
                    diagnostics.append({"object_identity": target, "severity": "ERROR", "error_code": "UNRESOLVED_EXPLICIT_IDENTITY", "field_path": "$.evidence_graph.edges"})
                    continue
                if resolved in path_nodes:
                    counters["cycle_rejections"] += 1
                    continue
                step = {
                    "step_index": len(steps),
                    "source_identity": current if "FORWARD" in allowed_directions else resolved,
                    "target_identity": resolved if "FORWARD" in allowed_directions else current,
                    "edge_identity": edge["identity"],
                    "event_identity": edge["event_id"],
                    "event_type": edge["event_type"],
                    "timestamp": timestamp,
                }
                accepted.append((resolved, step, target_lineage))
            accepted.sort(key=lambda row: (row[0], row[1]["timestamp"], row[1]["event_type"], row[1]["edge_identity"]))
            depth = len(steps)
            if depth > 0 and (not accepted or depth >= max_depth):
                partial = bool(accepted and depth >= max_depth)
                proposal = {
                    "proposal_id": f"proposal-{canonical_sha256([trigger['trigger_id'], steps])[:16]}",
                    "trigger_id": trigger["trigger_id"],
                    "source_identity": start,
                    "terminal_identity": current,
                    "ordered_trace_steps": steps,
                    "trace_depth": depth,
                    "state": "PARTIAL_TRACE_PROPOSAL_EMITTED" if partial else "TRACE_PROPOSAL_EMITTED",
                    "termination_reason": "LOCAL_MAX_DEPTH" if partial else "NO_FURTHER_REGISTERED_EDGE",
                    "source_identity_lineage": lineage,
                }
                proposal["proposal_hash"] = canonical_sha256(proposal)
                proposals.append(proposal)
                counters["partial_trace_proposals_emitted" if partial else "trace_proposals_emitted"] += 1
                continue
            if depth < max_depth:
                for resolved, step, _target_lineage in accepted:
                    queue.append((resolved, [*steps, step], (*path_nodes, resolved)))
    proposals.sort(key=lambda row: (row["trigger_id"], tuple((step["target_identity"], step["timestamp"], step["event_type"], step["edge_identity"]) for step in row["ordered_trace_steps"]), row["proposal_hash"]))
    diagnostics.sort(key=lambda row: (row["object_identity"], row["severity"], row["error_code"], row["field_path"]))
    return {"trace_proposals": proposals, "diagnostics": diagnostics, "cost_counters": counters}

