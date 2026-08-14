from __future__ import annotations

from copy import deepcopy
from typing import Any

from .canonical_json import sha256_value
from .constants import (
    ALLOWED_AUTHORITIES,
    CARDINALITIES,
    EXCLUSIVE_CARDINALITIES,
    FORBIDDEN_AUTHORITIES,
    SLOT_KEY_FIELDS,
    SLOT_KEY_FORBIDDEN_FIELDS,
)
from .diagnostic_codes import diagnostic, sort_diagnostics
from .field_accounting import account_fields
from .question_registry import compile_question_registry, validate_question

SLOT_ALLOWED_FIELDS = frozenset(
    {
        "investigation_slot_id",
        "question_type",
        "question_extension",
        "scope_id",
        "evidence_graph_id",
        "focal_object",
        "time_scope",
        "boundary_scope",
        "answer_role",
        "required_answer_signature_fields",
        "answer_cardinality",
        "cardinality_basis",
        "visibility_contract_id",
        "canonicalization_version",
        "slot_key",
        "detector_seed_ref",
    }
)

AUTHORITY_REQUIRED_FIELDS = (
    "authority_reference",
    "authority_hash",
    "scope_of_authority",
    "cardinality_statement",
    "result_blind",
    "ground_truth_independent",
)


def _visibility_contract_accepts(contract: dict[str, Any], contract_id: Any) -> bool:
    if contract.get("visibility_contract_id") == contract_id:
        return True
    if contract_id in contract and isinstance(contract[contract_id], dict):
        return True
    return contract.get("id") == contract_id


def validate_cardinality_authority(cardinality: Any, authority: Any) -> dict[str, Any]:
    if cardinality not in CARDINALITIES:
        return {"valid": False, "invalid": True, "effective_cardinality": "UNKNOWN", "reason": "UNKNOWN_SLOT_CARDINALITY"}
    if cardinality == "UNKNOWN":
        return {"valid": authority is None, "invalid": False, "effective_cardinality": "UNKNOWN", "reason": "FAIL_CLOSED_UNKNOWN"}
    if cardinality == "MULTI_ALLOWED" and authority is None:
        return {"valid": True, "invalid": False, "effective_cardinality": "MULTI_ALLOWED", "reason": "MULTI_ALLOWED_NO_EXCLUSIVITY_AUTHORITY_REQUIRED"}
    if not isinstance(authority, dict):
        return {"valid": False, "invalid": False, "effective_cardinality": "UNKNOWN", "reason": "MISSING_CARDINALITY_AUTHORITY"}
    authority_type = authority.get("authority_type")
    if authority_type in FORBIDDEN_AUTHORITIES:
        if authority_type in {"GROUND_TRUTH_LABEL", "ATTACK_ANNOTATION"}:
            reason = "GROUND_TRUTH_CARDINALITY_AUTHORITY"
        elif authority_type == "EVALUATOR_MATCH":
            reason = "EVALUATOR_OUTPUT_CARDINALITY_AUTHORITY"
        else:
            reason = "POST_HOC_CARDINALITY_AUTHORITY"
        return {"valid": False, "invalid": True, "effective_cardinality": "UNKNOWN", "reason": reason}
    present = all(field in authority and authority[field] not in (None, "") for field in AUTHORITY_REQUIRED_FIELDS)
    valid = (
        authority_type in ALLOWED_AUTHORITIES
        and present
        and authority.get("result_blind") is True
        and authority.get("ground_truth_independent") is True
    )
    return {
        "valid": valid,
        "invalid": False,
        "effective_cardinality": cardinality if valid else "UNKNOWN",
        "reason": "VALID" if valid else "INVALID_CARDINALITY_AUTHORITY",
    }


def compile_investigation_slot(
    raw_slot: dict,
    *,
    question_registry: dict,
    visibility_contract: dict,
    authority_registry: dict,
) -> dict:
    del authority_registry  # authority types are frozen by HT1; no observed registry may extend them.
    object_id = str(raw_slot.get("investigation_slot_id", "<missing-slot-id>"))
    accounting = account_fields(raw_slot, allowed=SLOT_ALLOWED_FIELDS, base_path=f"$.raw_slots[{object_id}]")
    diagnostics: list[dict[str, Any]] = []
    for row in accounting["rows"]:
        if row["disposition"] == "REJECTED_UNKNOWN":
            diagnostics.append(diagnostic("UNKNOWN_INPUT_FIELD", severity="ERROR", object_type="InvestigationSlot", object_id=object_id, field_path=row["field_path"], source="investigation_slot_schema.json"))

    runtime_registry = compile_question_registry(question_registry)
    question_type = raw_slot.get("question_type")
    if question_type in (None, ""):
        diagnostics.append(diagnostic("MISSING_QUESTION_TYPE", severity="FAIL_CLOSED", object_type="InvestigationSlot", object_id=object_id, field_path="$.question_type", source="investigation_slot_schema.json"))
    else:
        valid_question, reason = validate_question(question_type, raw_slot.get("question_extension"), runtime_registry)
        if not valid_question:
            diagnostics.append(diagnostic(reason or "UNREGISTERED_QUESTION_TYPE", severity="ERROR", object_type="InvestigationSlot", object_id=object_id, field_path="$.question_type", source="investigation_question_type_registry.json"))

    required_checks = (
        ("scope_id", "MISSING_SCOPE_ID"),
        ("evidence_graph_id", "MISSING_EVIDENCE_GRAPH_ID"),
        ("focal_object", "MISSING_FOCAL_OBJECT"),
        ("time_scope", "MISSING_TIME_SCOPE"),
        ("boundary_scope", "MISSING_BOUNDARY_SCOPE"),
        ("visibility_contract_id", "MISSING_VISIBILITY_CONTRACT"),
        ("answer_role", "MISSING_ANSWER_ROLE"),
    )
    for field, code in required_checks:
        if raw_slot.get(field) in (None, "", {}, []):
            diagnostics.append(diagnostic(code, severity="FAIL_CLOSED", object_type="InvestigationSlot", object_id=object_id, field_path=f"$.{field}", source="investigation_slot_schema.json"))

    if raw_slot.get("visibility_contract_id") not in (None, "") and not _visibility_contract_accepts(visibility_contract, raw_slot.get("visibility_contract_id")):
        diagnostics.append(diagnostic("MISSING_VISIBILITY_CONTRACT", severity="FAIL_CLOSED", object_type="InvestigationSlot", object_id=object_id, field_path="$.visibility_contract_id", source="ht1_object_separation_rules.json"))

    cardinality = raw_slot.get("answer_cardinality")
    authority = validate_cardinality_authority(cardinality, raw_slot.get("cardinality_basis"))
    if authority["reason"] not in {"VALID", "FAIL_CLOSED_UNKNOWN", "MULTI_ALLOWED_NO_EXCLUSIVITY_AUTHORITY_REQUIRED"}:
        severity = "ERROR" if authority["invalid"] else "FAIL_CLOSED"
        diagnostics.append(diagnostic(authority["reason"], severity=severity, object_type="InvestigationSlot", object_id=object_id, field_path="$.cardinality_basis", source="slot_authority_source_policy.json"))
    elif cardinality == "UNKNOWN":
        diagnostics.append(diagnostic("UNKNOWN_SLOT_CARDINALITY", severity="FAIL_CLOSED", object_type="InvestigationSlot", object_id=object_id, field_path="$.answer_cardinality", source="slot_cardinality_semantics.json"))

    forbidden_present = sorted(set(raw_slot) & SLOT_KEY_FORBIDDEN_FIELDS)
    for field in forbidden_present:
        diagnostics.append(diagnostic("SLOT_KEY_FORBIDDEN_INPUT", severity="ERROR", object_type="InvestigationSlot", object_id=object_id, field_path=f"$.{field}", source="investigation_slot_canonicalization_rules.json"))

    slot_key_material = {field: deepcopy(raw_slot.get(field)) for field in SLOT_KEY_FIELDS}
    slot_key = sha256_value(slot_key_material)
    if raw_slot.get("slot_key") not in (None, slot_key):
        diagnostics.append(diagnostic("SLOT_KEY_FORBIDDEN_INPUT", severity="ERROR", object_type="InvestigationSlot", object_id=object_id, field_path="$.slot_key", source="investigation_slot_canonicalization_rules.json"))

    diagnostics = sort_diagnostics(diagnostics)
    has_error = any(item["severity"] == "ERROR" for item in diagnostics)
    has_fail_closed = any(item["severity"] == "FAIL_CLOSED" for item in diagnostics)
    status = "INVALID_SLOT" if has_error else "INCOMPLETE_SLOT_FAIL_CLOSED" if has_fail_closed and cardinality != "UNKNOWN" else "VALID_SLOT"
    if cardinality == "UNKNOWN" and not has_error:
        status = "VALID_SLOT"

    compiled = {field: deepcopy(raw_slot.get(field)) for field in SLOT_ALLOWED_FIELDS if field in raw_slot and field != "slot_key"}
    compiled.update(
        {
            "slot_key": slot_key,
            "canonical_investigation_slot_id": slot_key,
            "effective_competition_cardinality": authority["effective_cardinality"],
            "cardinality_authority_valid": authority["valid"],
            "slot_status": status,
            "input_record_sha256": sha256_value(raw_slot),
            "field_accounting": accounting,
            "diagnostics": diagnostics,
        }
    )
    compiled["compiled_slot_sha256"] = sha256_value({key: value for key, value in compiled.items() if key != "compiled_slot_sha256"})
    return compiled
