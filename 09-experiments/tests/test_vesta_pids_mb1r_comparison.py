from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from vesta_pids_mb1r_comparison import (  # noqa: E402
    PARTITIONS,
    build_track_n_partition_output,
    evaluate_paired_arms,
    join_sealed_arms,
    precision_recall,
    seal_arm,
)
from vesta_pids_nv2_r2_track_n_postprocess_v2 import (  # noqa: E402
    normalize_numeric_graph_node_keys,
)


def partition_row(partition: str, node: str, event: str) -> dict:
    body = {
        "unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01",
        "capture_id": "CADETS_E3",
        "member_graph_partition": partition,
        "canonical_entity_uuid": node,
        "canonical_event_uuid": event,
        "selected_subgraph": {
            "nodes": [node],
            "edges": [{"event_uuid": event, "subject_uuid": node, "object_uuid": node,
                       "event_type": "EVENT_WRITE", "timestamp_nanos": 1}],
        },
    }
    from vesta_pids_mb1r_comparison import sha256_value
    return {**body, "output_seal": sha256_value(body)}


def arm(arm_id: str, prefix: str) -> dict:
    return seal_arm(arm_id, {p: partition_row(p, f"{prefix}-{p}", f"event-{p}") for p in PARTITIONS})


def test_arm_seal_is_deterministic() -> None:
    assert arm("TRACK_N", "n") == arm("TRACK_N", "n")


def test_join_requires_exact_scope() -> None:
    incomplete = {p: partition_row(p, p, p) for p in PARTITIONS[:-1]}
    with pytest.raises(ValueError, match="ABSTAIN_SCOPE_MISMATCH"):
        seal_arm("TRACK_N", incomplete)


def test_join_rejects_tampered_arm() -> None:
    track_n, track_o = arm("TRACK_N", "n"), arm("TRACK_O", "o")
    track_n["partitions"]["graph_6"]["selected_subgraph"]["nodes"].append("tamper")
    with pytest.raises(ValueError, match="TRACK_N_SEAL_MISMATCH"):
        join_sealed_arms(track_n, track_o)


def test_empty_prediction_is_not_zero_imputed() -> None:
    result = precision_recall(set(), {"truth"})
    assert result["precision"] is None
    assert result["recall"] is None
    assert result["zero_imputed"] is False


def test_evaluator_requires_both_sealed_arms() -> None:
    track_n, track_o = arm("TRACK_N", "n"), arm("TRACK_O", "o")
    joined = join_sealed_arms(track_n, track_o)
    result = evaluate_paired_arms(joined, track_n, track_o, gt_node_uuids={"n-graph_6"}, gt_event_uuids={"event-graph_6"})
    assert result["status"] == "PAIRED_EVALUATION_COMPLETE"
    assert result["zero_imputation"] is False
    assert result["superiority_authorized"] is False


def test_track_n_partition_uses_exact_uuid_mapping() -> None:
    row = build_track_n_partition_output(
        "graph_6", node_ids=[1, 2], node_id_to_uuid={1: "A", 2: "B"}, poi_node_ids=[1],
        edge_rows=[{"src": 1, "dst": 2, "event_uuid": "E", "event_type": "X", "timestamp_nanos": 2}],
    )
    assert row["selected_subgraph"]["nodes"] == ["a", "b"]
    assert row["entry_candidates"] == ["a"]
    assert row["identity_mapping"] == "EXACT_DATABASE_INDEX_ID_TO_NODE_UUID"


def test_numeric_compatibility_is_fail_closed() -> None:
    nx = pytest.importorskip("networkx")
    graph = nx.MultiDiGraph()
    graph.add_node("7")
    assert list(normalize_numeric_graph_node_keys(graph).nodes()) == [7]
    graph.add_node("not-numeric")
    with pytest.raises(ValueError, match="NON_NUMERIC_ORTHRUS_GRAPH_NODE"):
        normalize_numeric_graph_node_keys(graph)


def test_no_superiority_literal_in_protocol_outputs() -> None:
    evaluated = evaluate_paired_arms(
        join_sealed_arms(arm("TRACK_N", "n"), arm("TRACK_O", "o")),
        arm("TRACK_N", "n"), arm("TRACK_O", "o"),
        gt_node_uuids={"truth"}, gt_event_uuids={"truth-event"},
    )
    assert evaluated["superiority_authorized"] is False
    assert "winner" not in json.dumps(evaluated).lower()
