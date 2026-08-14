from __future__ import annotations

from typing import Any

from .canonical_json import sha256_value
from .constants import EXCLUSIVE_CARDINALITIES, RELATION_PRECEDENCE


def _signature_id(hypothesis: dict[str, Any]) -> str | None:
    value = hypothesis.get("canonical_answer_signature_sha256")
    if value:
        return str(value)
    value = hypothesis.get("canonical_answer_signature")
    if isinstance(value, str):
        return value
    if value is not None:
        return sha256_value(value)
    return None


def _hypothesis_hash(hypothesis: dict[str, Any]) -> str:
    return str(hypothesis.get("canonical_hypothesis_hash") or hypothesis.get("compiled_hypothesis_sha256") or sha256_value(hypothesis))


def _lookup_slot(registry: dict[str, Any], hypothesis: dict[str, Any]) -> dict[str, Any] | None:
    for key in (hypothesis.get("investigation_slot_id"), hypothesis.get("canonical_slot_key")):
        if key in registry:
            return registry[key]
    for slot in registry.values():
        if slot.get("slot_key") == hypothesis.get("canonical_slot_key"):
            return slot
    return None


def _evidence_id_set(hypothesis: dict[str, Any]) -> set[str]:
    values: set[str] = set()
    for step in hypothesis.get("ordered_trace_steps", []):
        if isinstance(step, dict) and step.get("event_or_edge_id"):
            values.add(str(step["event_or_edge_id"]))
    for witness in hypothesis.get("support_witnesses", []):
        if isinstance(witness, dict) and witness.get("witness_id"):
            values.add(str(witness["witness_id"]))
    return values


def classify_hypothesis_pair(
    hypothesis_a: dict,
    hypothesis_b: dict,
    *,
    compiled_slot_registry: dict,
) -> dict:
    hash_a = _hypothesis_hash(hypothesis_a)
    hash_b = _hypothesis_hash(hypothesis_b)
    ordered_hashes = sorted((hash_a, hash_b))
    ordered_ids = [
        hypothesis_a.get("hypothesis_id"),
        hypothesis_b.get("hypothesis_id"),
    ]
    if hash_b < hash_a:
        ordered_ids.reverse()

    status_a = hypothesis_a.get("completeness_status") or hypothesis_a.get("status")
    status_b = hypothesis_b.get("completeness_status") or hypothesis_b.get("status")
    slot_key_a = hypothesis_a.get("canonical_slot_key")
    slot_key_b = hypothesis_b.get("canonical_slot_key")
    matched_rule: str
    annotations: list[str] = []
    if status_a == "INVALID" or status_b == "INVALID":
        primary = "INVALID_RELATION_INPUT"
        matched_rule = "R0_INVALID_INPUT"
    elif status_a == "OUT_OF_SCOPE" or status_b == "OUT_OF_SCOPE":
        primary = "OUT_OF_SCOPE_RELATION"
        matched_rule = "R1_OUT_OF_SCOPE"
    elif slot_key_a != slot_key_b:
        primary = "INDEPENDENT_DIFFERENT_SLOT"
        matched_rule = "R2_DIFFERENT_SLOT"
    elif status_a == status_b == "COMPLETE" and _signature_id(hypothesis_a) == _signature_id(hypothesis_b):
        primary = "DUPLICATE_EQUIVALENT"
        matched_rule = "R3_DUPLICATE_ANSWER"
    elif status_a != "COMPLETE" or status_b != "COMPLETE":
        primary = "UNRESOLVED_INCOMPLETE"
        matched_rule = "R4_INCOMPLETE"
    else:
        slot = _lookup_slot(compiled_slot_registry, hypothesis_a)
        cardinality = (slot or {}).get("effective_competition_cardinality", (slot or {}).get("answer_cardinality", "UNKNOWN"))
        authority_valid = bool((slot or {}).get("cardinality_authority_valid", False))
        if cardinality == "UNKNOWN" or slot is None:
            primary = "UNRESOLVED_INCOMPLETE"
            matched_rule = "R5_CARDINALITY_UNKNOWN"
        elif cardinality in EXCLUSIVE_CARDINALITIES and authority_valid:
            primary = "COMPETING_EXCLUSIVE"
            matched_rule = "R6_EXCLUSIVE_SLOT"
        elif cardinality == "MULTI_ALLOWED":
            primary = "COMPATIBLE_COEXISTENT"
            matched_rule = "R7_MULTI_ANSWER_SLOT"
        elif _evidence_id_set(hypothesis_a) & _evidence_id_set(hypothesis_b):
            primary = "PARTIAL_OVERLAP_NONCOMPETING"
            matched_rule = "R8_PARTIAL_EVIDENCE_OVERLAP"
        else:
            primary = "UNRESOLVED_INCOMPLETE"
            matched_rule = "R9_FAIL_CLOSED"
    record = {
        "ordered_hypothesis_ids": ordered_ids,
        "ordered_canonical_hypothesis_hashes": ordered_hashes,
        "primary_relation": primary,
        "diagnostic_annotations": annotations,
        "matched_precedence_rule": matched_rule,
        "precedence": list(RELATION_PRECEDENCE),
    }
    record["pairwise_relation_sha256"] = sha256_value({key: value for key, value in record.items() if key != "pairwise_relation_sha256"})
    return record
