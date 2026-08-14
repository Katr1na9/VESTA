from __future__ import annotations


def support_witnesses_for_proposal(proposal: dict) -> list[dict]:
    witnesses = []
    for step in proposal["ordered_trace_steps"]:
        witnesses.extend(
            [
                {"witness_type": "EDGE_IDENTITY", "identity": step["edge_identity"]},
                {"witness_type": "EVENT_IDENTITY", "identity": step["event_identity"]},
                {"witness_type": "TIMESTAMP_RECORD", "identity": step["event_identity"], "timestamp": step["timestamp"]},
                {"witness_type": "EDGE_OR_EVENT_TYPE", "identity": step["event_identity"], "event_type": step["event_type"]},
            ]
        )
    return sorted(witnesses, key=lambda row: (row["identity"], row["witness_type"], str(row.get("timestamp", "")), str(row.get("event_type", ""))))

