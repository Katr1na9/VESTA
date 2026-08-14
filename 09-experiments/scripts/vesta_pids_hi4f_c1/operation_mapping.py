from __future__ import annotations

from .result_types import AlignmentError


def map_legacy_operations(operations: list[str], registry: dict) -> dict:
    if not isinstance(operations, list) or any(not isinstance(item, str) for item in operations):
        raise AlignmentError("INVALID_SOURCE_BATCH", "$.requested_operations")
    mapped = []
    lineage = []
    duplicates = 0
    for identifier in operations:
        rule = registry.get(identifier)
        if not isinstance(rule, dict) or rule.get("match_mode", "EXACT") != "EXACT":
            raise AlignmentError("UNREGISTERED_OPERATION_IDENTIFIER", "$.requested_operations", identifier)
        canonical = rule.get("canonical_identifier")
        if canonical in mapped:
            duplicates += 1
            continue
        mapped.append(canonical)
        lineage.append({"source_identifier": identifier, "canonical_identifier": canonical, "ownership_class": "PRODUCER_DECLARED_OPERATION", "mapping_rule_id": rule.get("mapping_rule_id")})
    return {"mapped_operations": mapped, "operation_lineage": lineage, "duplicates_removed": duplicates}
