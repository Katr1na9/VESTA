from __future__ import annotations

from .constants import A1_AUTHORITY_CLASS, A1_BUNDLE_SHA256


def compose_special_action(fixture_id: str, *, authority_class: str = A1_AUTHORITY_CLASS) -> dict:
    if authority_class != A1_AUTHORITY_CLASS:
        raise ValueError("A1 post-hoc authority label drift")
    base = {
        "authority_class": A1_AUTHORITY_CLASS,
        "authority_bundle_sha256": A1_BUNDLE_SHA256,
        "source_object_class": "C1_CANONICAL_DERIVED_HT2_REQUEST",
        "source_object_must_be_sealed": True,
        "canonical_source_mutated_in_place": False,
        "test_object_class": "DERIVED_HT2_REQUEST_TEST_MUTANT",
        "stage": "HT2_BOUNDARY_PRE_INVOCATION",
    }
    if fixture_id == "J16_ht2_batch_rejection":
        return base | {"fixture_id": fixture_id, "target": "$.requested_operations", "mutation": {"op": "append", "value": "COMPILE_ATTACK_PATHS"}, "all_other_fields_unchanged": True}
    if fixture_id == "J17_unknown_boundary_field":
        return base | {"fixture_id": fixture_id, "target": "$.fx1_unknown_boundary_field", "value": "SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1", "all_existing_fields_unchanged": True}
    raise ValueError("A1 authority outside J16/J17 scope")

