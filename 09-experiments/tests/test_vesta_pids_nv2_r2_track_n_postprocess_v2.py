from __future__ import annotations

import unittest

import networkx as nx

from vesta_pids_nv2_r2_track_n_postprocess_v2 import normalize_numeric_graph_node_keys


class NumericGraphNodeKeyCompatibilityTests(unittest.TestCase):
    def test_numeric_string_node_keys_are_relabelled_to_exact_integer_ids(self) -> None:
        graph = nx.MultiDiGraph()
        graph.add_edge("2", "9", event_uuid="evt", time=7, label="EVENT_WRITE")

        normalized = normalize_numeric_graph_node_keys(graph)

        self.assertEqual(set(normalized.nodes()), {2, 9})
        self.assertEqual(list(normalized.edges(data=True))[0][2]["event_uuid"], "evt")

    def test_non_numeric_graph_node_key_fails_closed(self) -> None:
        graph = nx.MultiDiGraph()
        graph.add_node("not-a-numeric-index")

        with self.assertRaisesRegex(ValueError, "NON_NUMERIC_ORTHRUS_GRAPH_NODE"):
            normalize_numeric_graph_node_keys(graph)


if __name__ == "__main__":
    unittest.main()
