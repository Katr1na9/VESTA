COMMON_REQUIRED = {
    "fixture_id", "authority_class", "historical_contract_modified",
    "source_object_class", "source_object_requirement", "test_object_class",
    "canonical_source_mutated_in_place", "target_field_path",
    "expected_behavior_source", "expected_behavior",
    "specific_runtime_error_code_preregistered_here",
}

J16_REQUIRED = COMMON_REQUIRED | {
    "source_object_must_be_sealed_before_mutation", "mutation_stage", "mutation_type",
    "canonical_operations_before_mutation", "invalid_operation_appended",
    "mutated_operations", "all_non_target_fields_must_remain_identical",
}

J17_REQUIRED = COMMON_REQUIRED | {
    "source_object_must_be_sealed_before_injection", "injection_stage", "injection_type",
    "injected_value", "all_existing_fields_must_remain_identical",
}
