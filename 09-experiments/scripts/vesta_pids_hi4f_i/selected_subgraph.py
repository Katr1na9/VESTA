from __future__ import annotations

from .canonical_json import canonical_sha256


def build_selected_subgraph(trace_proposals: list[dict], *, evidence_index: dict, selected_subgraph_contract: dict) -> dict:
    selected_nodes = set()
    selected_edges = set()
    selected_events = set()
    for proposal in trace_proposals:
        selected_nodes.add(proposal["source_identity"])
        selected_nodes.add(proposal["terminal_identity"])
        for step in proposal["ordered_trace_steps"]:
            selected_nodes.update((step["source_identity"], step["target_identity"]))
            selected_edges.add(step["edge_identity"])
            selected_events.add(step["event_identity"])
    all_nodes = {row["identity"] for row in evidence_index["nodes"]}
    all_edges = {row["identity"] for row in evidence_index["edges"]}
    subgraph = {
        "selected_subgraph_id": "",
        "evidence_graph_id": evidence_index["evidence_graph_id"],
        "selected_node_identities": sorted(selected_nodes),
        "selected_edge_identities": sorted(selected_edges),
        "selected_event_identities": sorted(selected_events),
        "visited_but_not_selected_identities": sorted(all_nodes - selected_nodes),
        "rejected_edge_identities": sorted(all_edges - selected_edges),
        "boundary_exclusions": selected_subgraph_contract.get("boundary_exclusions", []),
        "canonical_ordering": ["canonical identity", "timestamp", "event/edge type"],
        "sealed": True,
    }
    digest = canonical_sha256({k: v for k, v in subgraph.items() if k != "selected_subgraph_id"})
    subgraph["selected_subgraph_id"] = f"selected-subgraph-{digest[:16]}"
    subgraph["manifest_hash"] = canonical_sha256(subgraph)
    return subgraph

