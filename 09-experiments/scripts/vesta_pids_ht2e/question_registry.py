from __future__ import annotations

from typing import Any

from .canonical_json import sha256_value
from .constants import QUESTION_TYPES
from .result_types import HT2ContractError


def compile_question_registry(registry: dict[str, Any]) -> dict[str, Any]:
    entries = registry.get("entries")
    if not isinstance(entries, list):
        raise HT2ContractError("INVALID_QUESTION_REGISTRY", "$.question_registry.entries")
    mapping: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict) or not entry.get("question_type"):
            raise HT2ContractError("INVALID_QUESTION_REGISTRY", "$.question_registry.entries")
        question_type = entry["question_type"]
        if question_type in mapping:
            raise HT2ContractError("INVALID_QUESTION_REGISTRY", "$.question_registry.entries")
        mapping[question_type] = entry
    if tuple(sorted(mapping)) != tuple(sorted(QUESTION_TYPES)) or len(mapping) != len(QUESTION_TYPES):
        raise HT2ContractError("HT1_QUESTION_REGISTRY_DRIFT", "$.question_registry")
    return {
        "entries_by_type": mapping,
        "question_types": list(QUESTION_TYPES),
        "source_registry_sha256": sha256_value(registry),
    }


def validate_question(
    question_type: Any,
    extension: Any,
    runtime_registry: dict[str, Any],
) -> tuple[bool, str | None]:
    if not isinstance(question_type, str) or question_type not in runtime_registry["entries_by_type"]:
        return False, "UNREGISTERED_QUESTION_TYPE"
    if question_type == "OTHER_DECLARED":
        if not isinstance(extension, dict):
            return False, "UNKNOWN_QUESTION_EXTENSION"
        required = ("extension_id", "schema_hash", "required_fields")
        if any(extension.get(field) in (None, "", []) for field in required):
            return False, "UNKNOWN_QUESTION_EXTENSION"
    return True, None
