from .constants import FIELD_AUTHORITY_CLASSES


def validate_disposition(value: str) -> bool:
    return value in FIELD_AUTHORITY_CLASSES


def unresolved_critical_fields(registry: dict) -> list[dict]:
    rows = registry.get("rows", [])
    return [row for row in rows if row.get("disposition") == "AMBIGUOUS_MATERIALIZATION_CRITICAL"]


def fx1_critical_ambiguities() -> list[dict]:
    return [
        {
            "fixture_id": "J16_ht2_batch_rejection",
            "field": "action.stage_and_object_class",
            "disposition": "AMBIGUOUS_MATERIALIZATION_CRITICAL",
            "reason": "Historical contract does not choose valid-input-plus-mutation versus direct invalid boundary object.",
        },
        {
            "fixture_id": "J17_unknown_boundary_field",
            "field": "action.injection_stage",
            "disposition": "AMBIGUOUS_MATERIALIZATION_CRITICAL",
            "reason": "Historical contract does not choose TRACK_F_INPUT, F6_OUTPUT, C1_DERIVED_BATCH, or HT2_BOUNDARY.",
        },
    ]
