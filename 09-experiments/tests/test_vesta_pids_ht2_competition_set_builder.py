from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from vesta_pids_ht2 import build_natural_competition_sets, classify_hypothesis_pair, compile_investigation_slot, compile_trace_hypothesis  # noqa: E402
from vesta_pids_ht2_test_support import copy, evidence_index, question_registry, raw_hypothesis, raw_slot, visibility_contract  # noqa: E402


def compiled_group(cardinality: str = "EXACTLY_ONE") -> tuple[dict, list[dict], dict]:
    slot = compile_investigation_slot(raw_slot(cardinality=cardinality, with_authority=cardinality != "UNKNOWN"), question_registry=question_registry(), visibility_contract=visibility_contract(), authority_registry={})
    index = evidence_index("actor-A", "actor-B", "actor-C")
    members = [compile_trace_hypothesis(raw_hypothesis(f"H{i}", answer), compiled_slot=slot, evidence_index=index, question_registry=question_registry(), visibility_contract=visibility_contract()) for i, answer in enumerate(("actor-A", "actor-B"), 1)]
    registry = {slot["investigation_slot_id"]: slot, slot["slot_key"]: slot}
    return slot, members, registry


def relations(members: list[dict], registry: dict) -> list[dict]:
    return [classify_hypothesis_pair(members[i], members[j], compiled_slot_registry=registry) for i in range(len(members)) for j in range(i + 1, len(members))]


def build(members: list[dict], registry: dict) -> dict:
    return build_natural_competition_sets(members, relations(members, registry), compiled_slot_registry=registry)


def test_exclusive_complete_distinct_hypotheses_form_synthetic_contract_set() -> None:
    _, members, registry = compiled_group()
    assert build(members, registry)["competition_sets"][0]["formation_status"] == "FORMED"


def test_t25_duplicate_members_are_deduplicated_before_formation() -> None:
    _, members, registry = compiled_group()
    duplicate = copy(members[0]); duplicate["hypothesis_id"] = "H-duplicate"
    result = build(members + [duplicate], registry)["competition_sets"][0]
    assert result["formation_status"] == "FORMED"
    assert result["duplicate_hypothesis_ids_removed"] == ["H-duplicate"]


def test_t26_unknown_cardinality_cannot_form_set() -> None:
    _, members, registry = compiled_group("UNKNOWN")
    assert build(members, registry)["competition_sets"][0]["formation_status"] == "NOT_FORMED_UNKNOWN_CARDINALITY"


def test_t27_multi_allowed_cannot_form_set() -> None:
    _, members, registry = compiled_group("MULTI_ALLOWED")
    assert build(members, registry)["competition_sets"][0]["formation_status"] == "NOT_FORMED_MULTI_ALLOWED"


def test_t28_mixed_relation_group_cannot_form_favorable_subset() -> None:
    _, members, registry = compiled_group()
    third = copy(members[1]); third["hypothesis_id"] = "H3"; third["canonical_hypothesis_hash"] = "f" * 64; third["completeness_status"] = "OUT_OF_SCOPE"; third["status"] = "OUT_OF_SCOPE"
    result = build(members + [third], registry)["competition_sets"][0]
    assert result["formation_status"] != "FORMED"


def test_t29_incomplete_hypothesis_cannot_enter_set() -> None:
    _, members, registry = compiled_group(); members[1] = copy(members[1]); members[1]["completeness_status"] = "INCOMPLETE_FAIL_CLOSED"
    assert build(members, registry)["competition_sets"][0]["formation_status"] == "NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES"


def test_t30_competition_set_id_is_independent_of_model_score() -> None:
    _, members, registry = compiled_group(); first = build(members, registry)["competition_sets"][0]["competition_set_id"]
    members[0] = copy(members[0]); members[0]["model_score"] = 0.99
    assert build(members, registry)["competition_sets"][0]["competition_set_id"] == first


def test_t31_competition_set_id_is_input_order_independent() -> None:
    _, members, registry = compiled_group()
    assert build(members, registry)["competition_sets"][0]["competition_set_id"] == build(list(reversed(members)), registry)["competition_sets"][0]["competition_set_id"]


def test_visibility_mismatch_prevents_formation() -> None:
    _, members, registry = compiled_group(); members[1] = copy(members[1]); members[1]["visibility_provenance"] = {"visibility_contract_id": "OTHER"}
    assert build(members, registry)["competition_sets"][0]["formation_status"] == "NOT_FORMED_INVALID_INPUT"
