from __future__ import annotations

import networkx as nx

from vesta_pids_nv2_r2_track_n_postprocess_v2 import normalize_numeric_graph_node_keys


def rejects(graph: nx.MultiDiGraph) -> bool:
    try:
        normalize_numeric_graph_node_keys(graph)
    except ValueError:
        return True
    return False


def main() -> int:
    numeric = nx.MultiDiGraph()
    numeric.add_nodes_from(["7", "8"])
    assert sorted(normalize_numeric_graph_node_keys(numeric).nodes()) == [7, 8]

    non_numeric = nx.MultiDiGraph()
    non_numeric.add_node("x")
    assert rejects(non_numeric)

    collision = nx.MultiDiGraph()
    collision.add_nodes_from([7, "7"])
    assert rejects(collision)

    print("LINEAGE_SMOKE: 4/4 PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
