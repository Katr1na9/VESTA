from __future__ import annotations

from typing import Any


def normalize_numeric_graph_node_keys(graph: Any) -> Any:
    """Return a graph copy whose exact decimal node keys are integers."""
    import networkx as nx

    mapping: dict[Any, int] = {}
    normalized_to_source: dict[int, Any] = {}
    for node in graph.nodes():
        if isinstance(node, bool):
            raise ValueError(f"NON_NUMERIC_ORTHRUS_GRAPH_NODE:{node!r}")
        if isinstance(node, int):
            normalized = node
        elif isinstance(node, str) and node.isascii() and node.isdecimal():
            normalized = int(node)
        else:
            raise ValueError(f"NON_NUMERIC_ORTHRUS_GRAPH_NODE:{node!r}")
        incumbent = normalized_to_source.get(normalized)
        if incumbent is not None and incumbent != node:
            raise ValueError(
                f"ORTHRUS_GRAPH_NODE_NORMALIZATION_COLLISION:{incumbent!r}:{node!r}"
            )
        normalized_to_source[normalized] = node
        mapping[node] = normalized
    return nx.relabel_nodes(graph, mapping, copy=True)


def main() -> int:
    import networkx as nx
    import torch
    import vesta_pids_nv2_r2_track_n_postprocess as legacy

    original_load = torch.load

    def compatibility_load(*args: Any, **kwargs: Any) -> Any:
        value = original_load(*args, **kwargs)
        if isinstance(value, nx.Graph):
            return normalize_numeric_graph_node_keys(value)
        return value

    torch.load = compatibility_load
    try:
        return legacy.main()
    finally:
        torch.load = original_load


if __name__ == "__main__":
    raise SystemExit(main())
