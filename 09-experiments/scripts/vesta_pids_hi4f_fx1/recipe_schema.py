REQUIRED_RECIPE_FIELDS = frozenset({
    "recipe_id", "recipe_version", "source_fixture_id", "source_contract_sha256",
    "authoritative_semantic_fields", "field_authority_map", "synthetic_identity_recipe",
    "synthetic_event_recipe", "graph_structure_recipe", "question_slot_recipe",
    "authority_recipe", "candidate_condition_recipe", "explicit_absence_recipe",
    "action_contract_reference", "forbidden_sources", "canonical_serialization_rule",
    "expected_output_file_set",
})
