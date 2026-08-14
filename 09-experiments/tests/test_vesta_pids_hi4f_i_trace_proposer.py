from __future__ import annotations

import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from vesta_pids_hi4f_i import instantiate_focal_triggers, propose_dependency_traces, validate_track_f_input
from vesta_pids_hi4f_i_test_support import contracts, synthetic_input


def proposal(value):
    validated = validate_track_f_input(value, **contracts())
    triggers = instantiate_focal_triggers(validated, trigger_rules={"allowed_trigger_types": ["FROZEN_SEED_OR_POI"]})
    return propose_dependency_traces(triggers, evidence_index=value["evidence_graph"], traversal_contract=value["mechanism_configuration"], mechanism_config=value["mechanism_configuration"])


def test_t25_branching_neighbors_use_canonical_order():
    value = synthetic_input()
    value["evidence_graph"]["nodes"].append({"identity": "node-aa", "object_type": "FILE", "host_id": "host-1", "process_id": "proc-root", "timestamp": 150})
    value["evidence_graph"]["edges"].append({"identity": "edge-aaa", "source": "node-a", "target": "node-aa", "event_id": "event-aaa", "event_type": "EVENT_WRITE", "timestamp": 150, "host_id": "host-1", "process_id": "proc-root"})
    value["evidence_graph"]["events"].append({"identity": "event-aaa", "event_type": "EVENT_WRITE", "timestamp": 150})
    out = proposal(value)
    assert [p["terminal_identity"] for p in out["trace_proposals"]][:2] == ["node-aa", "node-c"]


def test_t26_time_boundary_is_enforced():
    value = synthetic_input()
    value["evidence_graph"]["edges"][1]["timestamp"] = 600
    out = proposal(value)
    assert out["cost_counters"]["time_boundary_rejections"] == 1


def test_t27_host_and_process_boundaries_are_enforced():
    value = synthetic_input()
    value["evidence_graph"]["edges"][1]["host_id"] = "host-2"
    out = proposal(value)
    assert out["cost_counters"]["host_boundary_rejections"] == 1


def test_t28_cycle_handling_is_deterministic():
    value = synthetic_input()
    value["evidence_graph"]["edges"].append({"identity": "edge-ca", "source": "node-c", "target": "node-a", "event_id": "event-ca", "event_type": "EVENT_WRITE", "timestamp": 350, "host_id": "host-1", "process_id": "proc-root"})
    value["evidence_graph"]["events"].append({"identity": "event-ca", "event_type": "EVENT_WRITE", "timestamp": 350})
    value["mechanism_configuration"]["max_depth"] = 4
    out = proposal(value)
    assert out["cost_counters"]["cycle_rejections"] == 1


def test_t35_explicit_alias_only_no_heuristic_repair():
    value = synthetic_input()
    value["detector_artifacts"]["frozen_seeds"][0]["identity"] = "NODE-A"
    out = proposal(value)
    assert out["trace_proposals"] == []


def test_t24_permuted_input_order_does_not_change_proposals():
    value = synthetic_input()
    permuted = copy.deepcopy(value)
    permuted["evidence_graph"]["edges"] = list(reversed(permuted["evidence_graph"]["edges"]))
    assert proposal(value)["trace_proposals"] == proposal(permuted)["trace_proposals"]
