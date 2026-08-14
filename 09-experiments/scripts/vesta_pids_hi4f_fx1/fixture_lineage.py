def build_lineage(fixture_id: str, source_sha256: str, recipe_sha256: str, input_sha256: str, expected_registry_sha256: str) -> dict:
    if not all((source_sha256, recipe_sha256, input_sha256, expected_registry_sha256)):
        raise ValueError("source->recipe->input lineage incomplete")
    return {
        "fixture_id": fixture_id,
        "historical_contract_sha256": source_sha256,
        "materialization_recipe_sha256": recipe_sha256,
        "derived_executable_input_sha256": input_sha256,
        "expected_outcome_registry_sha256": expected_registry_sha256,
    }
