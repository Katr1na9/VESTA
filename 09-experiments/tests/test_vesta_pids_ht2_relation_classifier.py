from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from vesta_pids_ht2 import classify_hypothesis_pair, compile_investigation_slot, compile_trace_hypothesis  # noqa: E402
from vesta_pids_ht2.constants import PRIMARY_RELATIONS, RELATION_PRECEDENCE  # noqa: E402
from vesta_pids_ht2_test_support import copy, evidence_index, question_registry, raw_hypothesis, raw_slot, visibility_contract  # noqa: E402


def compiled_triplet(cardinality: str = "EXACTLY_ONE", answers: tuple[str, str] = ("actor-A", "actor-B")) -> tuple[dict, dict, dict]:
    slot = compile_investigation_slot(raw_slot(cardinality=cardinality, with_authority=cardinality != "UNKNOWN"), question_registry=question_registry(), visibility_contract=visibility_contract(), authority_registry={})
    index = evidence_index(*answers)
    left = compile_trace_hypothesis(raw_hypothesis("H1", answers[0]), compiled_slot=slot, evidence_index=index, question_registry=question_registry(), visibility_contract=visibility_contract())
    right = compile_trace_hypothesis(raw_hypothesis("H2", answers[1]), compiled_slot=slot, evidence_index=index, question_registry=question_registry(), visibility_contract=visibility_contract())
    return slot, left, right


def classify(slot: dict, left: dict, right: dict) -> dict:
    return classify_hypothesis_pair(left, right, compiled_slot_registry={slot["investigation_slot_id"]: slot, slot["slot_key"]: slot})


def test_registry_has_exactly_eight_primary_relations() -> None:
    assert len(PRIMARY_RELATIONS) == 8


def test_t18_duplicate_equivalent_classification() -> None:
    slot, left, _ = compiled_triplet(answers=("actor-A", "actor-A"))
    right = copy(left); right["hypothesis_id"] = "H2"
    assert classify(slot, left, right)["primary_relation"] == "DUPLICATE_EQUIVALENT"


def test_t19_exclusive_competition_classification() -> None:
    slot, left, right = compiled_triplet()
    assert classify(slot, left, right)["primary_relation"] == "COMPETING_EXCLUSIVE"


def test_t20_multi_allowed_compatibility_classification() -> None:
    slot, left, right = compiled_triplet("MULTI_ALLOWED")
    assert classify(slot, left, right)["primary_relation"] == "COMPATIBLE_COEXISTENT"


def test_t21_different_slot_independence_precedes_overlap() -> None:
    slot, left, right = compiled_triplet()
    right = copy(right); right["canonical_slot_key"] = "different-slot"
    assert classify(slot, left, right)["primary_relation"] == "INDEPENDENT_DIFFERENT_SLOT"


def test_t22_incomplete_pair_is_unresolved() -> None:
    slot, left, right = compiled_triplet(); right = copy(right); right["completeness_status"] = "INCOMPLETE_FAIL_CLOSED"
    assert classify(slot, left, right)["primary_relation"] == "UNRESOLVED_INCOMPLETE"


def test_t23_invalid_input_relation() -> None:
    slot, left, right = compiled_triplet(); right = copy(right); right["completeness_status"] = "INVALID"
    assert classify(slot, left, right)["primary_relation"] == "INVALID_RELATION_INPUT"


def test_t24_input_order_reversal_preserves_relation_and_pair_identity() -> None:
    slot, left, right = compiled_triplet()
    forward = classify(slot, left, right); reverse = classify(slot, right, left)
    assert forward["primary_relation"] == reverse["primary_relation"]
    assert forward["ordered_canonical_hypothesis_hashes"] == reverse["ordered_canonical_hypothesis_hashes"]


def test_frozen_precedence_is_exact() -> None:
    assert RELATION_PRECEDENCE == ("R0_INVALID_INPUT", "R1_OUT_OF_SCOPE", "R2_DIFFERENT_SLOT", "R3_DUPLICATE_ANSWER", "R4_INCOMPLETE", "R5_CARDINALITY_UNKNOWN", "R6_EXCLUSIVE_SLOT", "R7_MULTI_ANSWER_SLOT", "R8_PARTIAL_EVIDENCE_OVERLAP", "R9_FAIL_CLOSED")
