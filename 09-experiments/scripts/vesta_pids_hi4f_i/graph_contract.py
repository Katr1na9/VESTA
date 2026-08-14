from __future__ import annotations

from .error_codes import ContractError


GRAPH_FIELDS = frozenset({"evidence_graph_id", "nodes", "edges", "events", "identity_alias_map", "manifest_hash"})


def validate_graph(graph: dict) -> dict:
    missing = GRAPH_FIELDS - set(graph)
    unknown = set(graph) - GRAPH_FIELDS
    if missing:
        raise ContractError("MISSING_GRAPH_FIELD", detail=",".join(sorted(missing)))
    if unknown:
        raise ContractError("REJECT_UNKNOWN_GRAPH_FIELD", detail=",".join(sorted(unknown)))
    for name in ("nodes", "edges", "events"):
        identities = [row.get("identity") for row in graph[name]]
        if None in identities or len(identities) != len(set(identities)):
            raise ContractError("INVALID_OR_DUPLICATE_GRAPH_IDENTITY", f"$.evidence_graph.{name}")
    if not isinstance(graph["identity_alias_map"], dict):
        raise ContractError("INVALID_ALIAS_MAP")
    return graph

