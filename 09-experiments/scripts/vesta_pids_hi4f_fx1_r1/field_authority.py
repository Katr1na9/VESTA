from __future__ import annotations


ALLOWED = {
    "DIRECTLY_SPECIFIED", "DETERMINED_BY_FROZEN_SEMANTICS",
    "DETERMINED_BY_A1_AUTHORITY", "CANONICAL_SYNTHETIC_PLACEHOLDER",
    "IRRELEVANT_TO_FIXTURE_INTENT", "AMBIGUOUS_MATERIALIZATION_CRITICAL",
}


def validate_field_authority_map(value: dict) -> dict:
    unknown = {v for v in value.values() if v not in ALLOWED}
    if unknown:
        raise ValueError(f"unknown field authority: {sorted(unknown)}")
    if "AMBIGUOUS_MATERIALIZATION_CRITICAL" in value.values():
        raise ValueError("materialization-critical ambiguity remains")
    return {"status": "PASS", "field_count": len(value), "critical_ambiguities": 0}

