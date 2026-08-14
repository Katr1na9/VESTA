from __future__ import annotations


def canonical_row_key(row: dict) -> tuple:
    return (str(row.get("target", row.get("identity", ""))), int(row.get("timestamp", 0)), str(row.get("event_type", "")), str(row.get("identity", "")))


def build_graph_index(graph: dict) -> dict:
    nodes = {row["identity"]: dict(row) for row in graph["nodes"]}
    events = {row["identity"]: dict(row) for row in graph["events"]}
    edges = {row["identity"]: dict(row) for row in graph["edges"]}
    adjacency: dict[str, list[dict]] = {}
    reverse: dict[str, list[dict]] = {}
    for edge in graph["edges"]:
        adjacency.setdefault(edge["source"], []).append(dict(edge))
        reverse.setdefault(edge["target"], []).append(dict(edge))
    for rows in adjacency.values():
        rows.sort(key=canonical_row_key)
    for rows in reverse.values():
        rows.sort(key=lambda row: (str(row.get("source", "")), int(row.get("timestamp", 0)), str(row.get("event_type", "")), str(row.get("identity", ""))))
    return {"nodes": nodes, "edges": edges, "events": events, "adjacency": adjacency, "reverse_adjacency": reverse, "identity_alias_map": dict(sorted(graph["identity_alias_map"].items()))}

