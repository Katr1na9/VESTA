from __future__ import annotations

from vesta_pids_nv2_r2_comparison import (
    build_track_n_partition_output,
    evaluate_paired_arms,
    join_sealed_arms,
    precision_recall,
    seal_arm,
)


def partition_output(partition: str, nodes: list[str], event_uuid: str) -> dict:
    return {
        "unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01",
        "capture_id": "CADETS_E3",
        "member_graph_partition": partition,
        "selected_subgraph": {
            "nodes": nodes,
            "edges": [
                {
                    "event_uuid": event_uuid,
                    "subject_uuid": nodes[0],
                    "object_uuid": nodes[-1],
                    "event_type": "EVENT_WRITE",
                    "timestamp_nanos": 1,
                }
            ],
        },
    }


def test_track_n_partition_uses_exact_uuid_mapping_and_canonical_order() -> None:
    row = build_track_n_partition_output(
        "graph_6",
        node_ids={9, 2},
        node_id_to_uuid={2: "BBBB", 9: "AAAA"},
        poi_node_ids=[2],
        edge_rows=[
            {"src": 2, "dst": 9, "event_uuid": "EEEE", "event_type": "EVENT_WRITE", "timestamp_nanos": 7},
            {"src": 9, "dst": 2, "event_uuid": "DDDD", "event_type": "EVENT_READ", "timestamp_nanos": 3},
        ],
    )

    assert row["selected_subgraph"]["nodes"] == ["aaaa", "bbbb"]
    assert [edge["event_uuid"] for edge in row["selected_subgraph"]["edges"]] == ["dddd", "eeee"]
    assert row["entry_candidates"] == ["bbbb"]
    assert row["identity_mapping"] == "EXACT_DATABASE_INDEX_ID_TO_NODE_UUID"


def test_join_uses_exact_identity_intersections_without_heuristics() -> None:
    track_n = seal_arm("TRACK_N", {"graph_6": partition_output("graph_6", ["a", "b"], "evt-1")})
    track_o = seal_arm("TRACK_O", {"graph_6": partition_output("graph_6", ["b", "c"], "evt-2")})

    joined = join_sealed_arms(track_n, track_o)

    row = joined["partitions"]["graph_6"]
    assert row["shared_node_uuids"] == ["b"]
    assert row["shared_event_uuids"] == []
    assert row["node_jaccard"] == 1 / 3
    assert row["event_jaccard"] == 0.0
    assert joined["identity_normalization"] == "LOWERCASE_CANONICAL_UUID_NO_PID_OR_PATH_HEURISTIC_JOIN"


def test_precision_recall_distinguishes_computed_zero_from_imputation() -> None:
    computed_zero = precision_recall({"outside"}, {"truth"})
    empty_prediction = precision_recall(set(), {"truth"})

    assert computed_zero == {
        "true_positive": 0,
        "predicted": 1,
        "truth": 1,
        "precision": 0.0,
        "recall": 0.0,
        "status": "COMPUTED",
        "zero_imputed": False,
    }
    assert empty_prediction["precision"] is None
    assert empty_prediction["recall"] is None
    assert empty_prediction["status"] == "UNDEFINED_EMPTY_PREDICTION"
    assert empty_prediction["zero_imputed"] is False


def test_paired_evaluator_runs_only_over_both_sealed_arms() -> None:
    track_n = seal_arm("TRACK_N", {"graph_6": partition_output("graph_6", ["a", "b"], "evt-1")})
    track_o = seal_arm("TRACK_O", {"graph_6": partition_output("graph_6", ["b", "c"], "evt-2")})
    joined = join_sealed_arms(track_n, track_o)

    evaluated = evaluate_paired_arms(
        joined,
        track_n,
        track_o,
        gt_node_uuids={"a", "b"},
        gt_event_uuids={"evt-1"},
    )

    assert evaluated["track_n"]["attack_node_precision_recall"]["precision"] == 1.0
    assert evaluated["track_n"]["attack_node_precision_recall"]["recall"] == 1.0
    assert evaluated["track_o"]["attack_node_precision_recall"]["precision"] == 0.5
    assert evaluated["track_o"]["attack_node_precision_recall"]["recall"] == 0.5
    assert evaluated["track_n"]["attack_edge_precision_recall"]["status"] == "COMPUTED"
    assert evaluated["track_o"]["attack_edge_precision_recall"]["precision"] == 0.0
    assert evaluated["zero_imputation"] is False
