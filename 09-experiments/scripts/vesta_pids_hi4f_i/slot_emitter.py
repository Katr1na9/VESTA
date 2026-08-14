from __future__ import annotations

from .canonical_json import canonical_sha256
from .constants import QUESTION_TYPES
from .error_codes import ContractError


AUTHORITY_REQUIRED = {"authority_reference", "authority_hash", "scope_of_authority", "cardinality_statement", "result_blind", "ground_truth_independent"}


def _cardinality(question_type: str, authority_registry: dict) -> tuple[str, dict]:
    authority = authority_registry.get(question_type)
    if not isinstance(authority, dict) or not AUTHORITY_REQUIRED.issubset(authority) or authority.get("result_blind") is not True or authority.get("ground_truth_independent") is not True:
        return "UNKNOWN", {"status": "NO_VALID_NON_GT_AUTHORITY"}
    statement = authority["cardinality_statement"]
    if statement not in {"EXACTLY_ONE", "AT_MOST_ONE", "MULTI_ALLOWED", "UNKNOWN"}:
        raise ContractError("INVALID_CARDINALITY_AUTHORITY")
    return statement, dict(authority)


def emit_raw_slots(focal_triggers: list[dict], *, question_mapping_registry: dict, authority_registry: dict, visibility_contract: dict) -> dict:
    allowed = set(question_mapping_registry.get("question_types", QUESTION_TYPES))
    slots = []
    for trigger in focal_triggers:
        for question_type in trigger["question_types"]:
            if question_type not in allowed or question_type not in QUESTION_TYPES:
                raise ContractError("UNKNOWN_QUESTION_TYPE", detail=question_type)
            if question_type == "OTHER_DECLARED" and not question_mapping_registry.get("other_declared_extension_schema"):
                raise ContractError("OTHER_DECLARED_EXTENSION_SCHEMA_REQUIRED")
            cardinality, basis = _cardinality(question_type, authority_registry)
            slot = {
                "investigation_slot_id": f"slot-{canonical_sha256([trigger['trigger_id'], question_type])[:16]}",
                "question_type": question_type,
                "scope_id": trigger["scope_id"],
                "evidence_graph_id": question_mapping_registry["evidence_graph_id"],
                "focal_object": {"object_type": trigger["focal_object_type"], "object_id": trigger["focal_object_id"], "trigger_id": trigger["trigger_id"]},
                "time_scope": trigger["time_scope"],
                "boundary_scope": trigger["boundary_scope"],
                "answer_role": "QUESTION_SPECIFIC",
                "required_answer_signature_fields": ["question_specific_semantic_answer"],
                "answer_cardinality": cardinality,
                "cardinality_basis": basis,
                "visibility_contract_id": visibility_contract["visibility_contract_id"],
                "canonicalization_version": "vesta-hi4f-i-canonical-v0.1",
                "detector_seed_ref": trigger["source_artifact_id"],
            }
            slot["slot_key"] = canonical_sha256({k: v for k, v in slot.items() if k != "detector_seed_ref"})
            slots.append(slot)
    slots.sort(key=lambda row: (row["slot_key"], row["investigation_slot_id"]))
    return {"raw_slots": slots, "diagnostics": [], "cost_counters": {"raw_slots_emitted": len(slots)}}

