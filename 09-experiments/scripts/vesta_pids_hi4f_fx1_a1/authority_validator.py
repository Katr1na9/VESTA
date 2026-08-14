from .authority_schema import J16_REQUIRED, J17_REQUIRED
from .constants import (
    AUTHORITY_CLASS, BOUNDARY_STAGE, CANONICAL_OPERATIONS, J16_INVALID_OPERATION,
    J16_TARGET, J17_TARGET, J17_VALUE, SOURCE_OBJECT_CLASS, TEST_OBJECT_CLASS,
)
from .result_types import ValidationResult


def _common(value: dict, required: set[str]) -> list[str]:
    errors = [f"missing:{key}" for key in sorted(required - value.keys())]
    checks = {
        "authority_class": AUTHORITY_CLASS,
        "source_object_class": SOURCE_OBJECT_CLASS,
        "test_object_class": TEST_OBJECT_CLASS,
        "historical_contract_modified": False,
        "canonical_source_mutated_in_place": False,
        "specific_runtime_error_code_preregistered_here": False,
    }
    for key, expected in checks.items():
        if value.get(key) != expected:
            errors.append(f"drift:{key}")
    if value.get("retroactive_historical_intent_claimed") is True:
        errors.append("retroactive_historical_intent_claim")
    if value.get("result_conditioned_alternative_action"):
        errors.append("result_conditioned_alternative_action")
    return errors


def validate_j16_authority(value: dict) -> dict:
    errors = _common(value, J16_REQUIRED)
    expected = {
        "fixture_id": "J16_ht2_batch_rejection",
        "mutation_stage": BOUNDARY_STAGE,
        "mutation_type": "APPEND_INVALID_REQUESTED_OPERATION",
        "target_field_path": J16_TARGET,
        "invalid_operation_appended": J16_INVALID_OPERATION,
        "canonical_operations_before_mutation": CANONICAL_OPERATIONS,
        "mutated_operations": CANONICAL_OPERATIONS + [J16_INVALID_OPERATION],
        "source_object_must_be_sealed_before_mutation": True,
        "all_non_target_fields_must_remain_identical": True,
    }
    for key, wanted in expected.items():
        if value.get(key) != wanted:
            errors.append(f"drift:{key}")
    return ValidationResult("PASS" if not errors else "FAIL", tuple(sorted(set(errors)))).as_dict()


def validate_j17_authority(value: dict) -> dict:
    errors = _common(value, J17_REQUIRED)
    expected = {
        "fixture_id": "J17_unknown_boundary_field",
        "injection_stage": BOUNDARY_STAGE,
        "injection_type": "ADD_UNKNOWN_TOP_LEVEL_FIELD",
        "target_field_path": J17_TARGET,
        "injected_value": J17_VALUE,
        "source_object_must_be_sealed_before_injection": True,
        "all_existing_fields_must_remain_identical": True,
    }
    for key, wanted in expected.items():
        if value.get(key) != wanted:
            errors.append(f"drift:{key}")
    return ValidationResult("PASS" if not errors else "FAIL", tuple(sorted(set(errors)))).as_dict()
