from __future__ import annotations

from copy import deepcopy
from typing import Any

from .canonical_json import sha256_value
from .evidence_index import resolve_identity


def _resolve_value(value: Any, evidence_index: dict[str, Any], path: str, applied: list[dict[str, Any]]) -> Any:
    if isinstance(value, str):
        resolved, changed = resolve_identity(value, evidence_index)
        if changed:
            applied.append({"field_path": path, "source_identity": value, "resolved_identity": resolved})
        return resolved
    if isinstance(value, list):
        return [_resolve_value(item, evidence_index, f"{path}[{index}]", applied) for index, item in enumerate(value)]
    if isinstance(value, dict):
        return {key: _resolve_value(item, evidence_index, f"{path}.{key}", applied) for key, item in value.items()}
    return deepcopy(value)


def canonicalize_answer_signature(
    raw_hypothesis: dict[str, Any],
    compiled_slot: dict[str, Any],
    evidence_index: dict[str, Any],
) -> dict[str, Any]:
    answer = raw_hypothesis.get("answer_signature")
    required_fields = compiled_slot.get("required_answer_signature_fields")
    if not isinstance(answer, dict) or not isinstance(required_fields, list) or not required_fields:
        return {"valid": False, "missing_fields": list(required_fields or ["answer_signature"]), "answer_signature_fields_used": [], "alias_resolutions_applied": []}
    missing = [field for field in required_fields if answer.get(field) in (None, "", [])]
    if missing:
        return {"valid": False, "missing_fields": missing, "answer_signature_fields_used": required_fields, "alias_resolutions_applied": []}
    applied: list[dict[str, Any]] = []
    signature = {"question_type": compiled_slot.get("question_type")}
    for field in required_fields:
        signature[field] = _resolve_value(answer[field], evidence_index, f"$.answer_signature.{field}", applied)
    signature_hash = sha256_value(signature)
    return {
        "valid": True,
        "missing_fields": [],
        "answer_signature_fields_used": list(required_fields),
        "canonical_answer_signature": signature,
        "canonical_answer_signature_sha256": signature_hash,
        "alias_resolutions_applied": sorted(applied, key=lambda row: row["field_path"]),
    }
