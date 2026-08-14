REQUIRED_RECIPE_FIELDS = frozenset({
    "recipe_id", "recipe_version", "source_fixture_id", "source_contract_sha256",
    "historical_expected_registry_sha256", "A1_authority_reference", "field_authority_map",
    "synthetic_namespace_rule", "placeholder_rules", "graph_structure_recipe",
    "identity_recipe", "question_slot_recipe", "authority_recipe", "candidate_condition_recipe",
    "explicit_absence_recipe", "action_contract_reference", "forbidden_sources",
    "canonical_serialization_rule", "expected_materialized_file_set",
})

