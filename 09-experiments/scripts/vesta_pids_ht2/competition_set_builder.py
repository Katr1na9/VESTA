from __future__ import annotations

from collections import defaultdict
from typing import Any

from .canonical_json import sha256_value
from .constants import EXCLUSIVE_CARDINALITIES
from .relation_classifier import classify_hypothesis_pair


def _signature_id(hypothesis: dict[str, Any]) -> str:
    value = hypothesis.get("canonical_answer_signature_sha256") or hypothesis.get("canonical_answer_signature")
    return value if isinstance(value, str) else sha256_value(value)


def _hypothesis_hash(hypothesis: dict[str, Any]) -> str:
    return str(hypothesis.get("canonical_hypothesis_hash") or hypothesis.get("compiled_hypothesis_sha256") or sha256_value(hypothesis))


def _slot_for_key(registry: dict[str, Any], slot_key: str) -> dict[str, Any] | None:
    if slot_key in registry:
        return registry[slot_key]
    for slot in registry.values():
        if slot.get("slot_key") == slot_key:
            return slot
    return None


def build_natural_competition_sets(
    compiled_hypotheses: list[dict],
    pairwise_relations: list[dict],
    *,
    compiled_slot_registry: dict,
) -> dict:
    relation_index = {
        tuple(relation.get("ordered_canonical_hypothesis_hashes", [])): relation
        for relation in pairwise_relations
        if len(relation.get("ordered_canonical_hypothesis_hashes", [])) == 2
    }
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for hypothesis in compiled_hypotheses:
        grouped[str(hypothesis.get("canonical_slot_key"))].append(hypothesis)

    records: list[dict[str, Any]] = []
    for slot_key in sorted(grouped):
        original_members = sorted(grouped[slot_key], key=_hypothesis_hash)
        slot = _slot_for_key(compiled_slot_registry, slot_key)
        unique_by_signature: dict[str, dict[str, Any]] = {}
        duplicate_ids: list[str] = []
        for hypothesis in original_members:
            signature = _signature_id(hypothesis)
            if signature in unique_by_signature:
                duplicate_ids.append(str(hypothesis.get("hypothesis_id")))
            else:
                unique_by_signature[signature] = hypothesis
        members = sorted(unique_by_signature.values(), key=_hypothesis_hash)
        statuses = {hypothesis.get("completeness_status") or hypothesis.get("status") for hypothesis in original_members}
        cardinality = (slot or {}).get("effective_competition_cardinality", (slot or {}).get("answer_cardinality", "UNKNOWN"))
        authority_valid = bool((slot or {}).get("cardinality_authority_valid", False))
        visibility_ids = {hypothesis.get("visibility_provenance", {}).get("visibility_contract_id") for hypothesis in original_members}

        pair_records: list[dict[str, Any]] = []
        for index, left in enumerate(members):
            for right in members[index + 1 :]:
                pair_key = tuple(sorted((_hypothesis_hash(left), _hypothesis_hash(right))))
                relation = relation_index.get(pair_key) or classify_hypothesis_pair(left, right, compiled_slot_registry=compiled_slot_registry)
                pair_records.append(relation)

        if slot is None or "INVALID" in statuses or any(hypothesis.get("track_n_private_state_imported") is True for hypothesis in original_members) or len(visibility_ids) != 1:
            formation_status = "NOT_FORMED_INVALID_INPUT"
        elif cardinality == "UNKNOWN" or not authority_valid:
            formation_status = "NOT_FORMED_UNKNOWN_CARDINALITY"
        elif cardinality == "MULTI_ALLOWED":
            formation_status = "NOT_FORMED_MULTI_ALLOWED"
        elif any(status != "COMPLETE" for status in statuses):
            formation_status = "NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES"
        elif len(members) < 2:
            formation_status = "NOT_FORMED_DUPLICATES_ONLY" if duplicate_ids or len(original_members) >= 2 else "NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES"
        elif cardinality not in EXCLUSIVE_CARDINALITIES or not pair_records or any(relation["primary_relation"] != "COMPETING_EXCLUSIVE" for relation in pair_records):
            formation_status = "NOT_FORMED_INVALID_INPUT"
        else:
            formation_status = "FORMED"

        relation_matrix_hash = sha256_value(
            [
                {
                    "pair": relation["ordered_canonical_hypothesis_hashes"],
                    "primary_relation": relation["primary_relation"],
                }
                for relation in sorted(pair_records, key=lambda row: row["ordered_canonical_hypothesis_hashes"])
            ]
        )
        set_material = {
            "investigation_slot_id": (slot or {}).get("investigation_slot_id"),
            "answer_signatures": sorted(unique_by_signature),
            "cardinality_authority_hash": ((slot or {}).get("cardinality_basis") or {}).get("authority_hash"),
            "visibility_contract_id": (slot or {}).get("visibility_contract_id"),
            "formation_protocol_version": "ht1.competition.v0.1",
        }
        record = {
            "competition_set_id": sha256_value(set_material),
            "investigation_slot_id": (slot or {}).get("investigation_slot_id"),
            "question_type": (slot or {}).get("question_type"),
            "slot_cardinality": cardinality,
            "cardinality_authority_reference": ((slot or {}).get("cardinality_basis") or {}).get("authority_reference"),
            "cardinality_authority_hash": ((slot or {}).get("cardinality_basis") or {}).get("authority_hash"),
            "member_hypothesis_ids": [hypothesis.get("hypothesis_id") for hypothesis in members],
            "member_answer_signatures": sorted(unique_by_signature),
            "member_hypothesis_hashes": [_hypothesis_hash(hypothesis) for hypothesis in members],
            "deduplication_status": "APPLIED",
            "duplicate_hypothesis_ids_removed": sorted(duplicate_ids),
            "pairwise_relation_matrix_hash": relation_matrix_hash,
            "visibility_contract_id": (slot or {}).get("visibility_contract_id"),
            "formation_status": formation_status,
        }
        record["competition_set_sha256"] = sha256_value({key: value for key, value in record.items() if key != "competition_set_sha256"})
        records.append(record)
    return {
        "competition_sets": records,
        "formed_sets": [record for record in records if record["formation_status"] == "FORMED"],
        "nonformation_records": [record for record in records if record["formation_status"] != "FORMED"],
    }
