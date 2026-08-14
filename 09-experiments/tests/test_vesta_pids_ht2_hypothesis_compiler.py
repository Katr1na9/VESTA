from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from vesta_pids_ht2 import compile_investigation_slot, compile_trace_hypothesis  # noqa: E402
from vesta_pids_ht2_test_support import copy, evidence_index, question_registry, raw_hypothesis, raw_slot, visibility_contract  # noqa: E402


def compiled_slot(cardinality: str = "EXACTLY_ONE") -> dict:
    return compile_investigation_slot(raw_slot(cardinality=cardinality, with_authority=cardinality != "UNKNOWN"), question_registry=question_registry(), visibility_contract=visibility_contract(), authority_registry={})


def compile_h(value: dict, *, slot: dict | None = None, evidence: dict | None = None) -> dict:
    return compile_trace_hypothesis(value, compiled_slot=slot or compiled_slot(), evidence_index=evidence or evidence_index("actor-A", "actor-B"), question_registry=question_registry(), visibility_contract=visibility_contract())


def test_valid_hypothesis_compiles_complete() -> None:
    assert compile_h(raw_hypothesis("H1", "actor-A"))["completeness_status"] == "COMPLETE"


def test_t11_alias_resolution_uses_explicit_map_only() -> None:
    raw = raw_hypothesis("H1", "actor-A-alias")
    index = evidence_index("actor-A")
    index["identity_alias_map"] = {"actor-A-alias": "actor-A", "entry-actor-A-alias": "entry-actor-A", "event-actor-A-alias": "event-actor-A"}
    result = compile_h(raw, evidence=index)
    assert result["completeness_status"] == "COMPLETE"
    assert result["alias_resolutions_applied"]


def test_t12_missing_evidence_identity_is_invalid() -> None:
    raw = raw_hypothesis("H1", "actor-A")
    raw["ordered_trace_steps"][0]["event_or_edge_id"] = "absent"
    assert compile_h(raw)["completeness_status"] == "INVALID"


def test_t13_duplicate_step_index_not_repaired() -> None:
    raw = raw_hypothesis("H1", "actor-A"); raw["ordered_trace_steps"][1]["step_index"] = 0
    result = compile_h(raw)
    assert result["completeness_status"] != "COMPLETE"
    assert raw["ordered_trace_steps"][1]["step_index"] == 0


def test_t14_broken_continuity_cannot_be_complete() -> None:
    raw = raw_hypothesis("H1", "actor-A"); raw["ordered_trace_steps"][1]["subject_id"] = "actor-B"
    assert compile_h(raw)["completeness_status"] != "COMPLETE"


def test_t15_missing_lineage_cannot_be_complete() -> None:
    raw = raw_hypothesis("H1", "actor-A"); raw.pop("identity_lineage")
    assert compile_h(raw)["completeness_status"] == "INCOMPLETE_FAIL_CLOSED"


def test_t16_same_semantic_answer_has_same_signature() -> None:
    first = raw_hypothesis("H1", "actor-A"); second = raw_hypothesis("H2", "actor-A")
    assert compile_h(first)["canonical_answer_signature_sha256"] == compile_h(second)["canonical_answer_signature_sha256"]


def test_t17_different_causal_route_has_distinct_signature() -> None:
    slot_raw = raw_slot(question_type="CAUSAL_ROUTE"); slot_raw["required_answer_signature_fields"] = ["route"]
    slot = compile_investigation_slot(slot_raw, question_registry=question_registry(), visibility_contract=visibility_contract(), authority_registry={})
    first = raw_hypothesis("H1", "actor-A", question_type="CAUSAL_ROUTE"); second = copy(first); second["hypothesis_id"] = "H2"
    first["answer_signature"] = {"route": ["actor-A", "middle", "focal-slot-A"]}; second["answer_signature"] = {"route": ["actor-A", "other", "focal-slot-A"]}
    index = evidence_index("actor-A"); index["node_ids"].append("other")
    assert compile_h(first, slot=slot, evidence=index)["canonical_answer_signature_sha256"] != compile_h(second, slot=slot, evidence=index)["canonical_answer_signature_sha256"]


def test_missing_entry_and_impact_claims_fail_closed() -> None:
    for field in ("entry_claims", "impact_claims"):
        raw = raw_hypothesis("H1", "actor-A"); raw[field] = []
        assert compile_h(raw)["completeness_status"] == "INCOMPLETE_FAIL_CLOSED"


def test_t32_ground_truth_field_rejected() -> None:
    raw = raw_hypothesis("H1", "actor-A"); raw["ground_truth_label"] = "attack"
    assert compile_h(raw)["completeness_status"] == "INVALID"


def test_t33_track_n_private_state_rejected() -> None:
    raw = raw_hypothesis("H1", "actor-A"); raw["track_n_private_state_imported"] = True
    assert compile_h(raw)["completeness_status"] == "INVALID"
