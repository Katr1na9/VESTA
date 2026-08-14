REQUIRED_LINEAGE = {
    "historical_contract_sha256", "A1_authority_sha256", "recipe_sha256",
    "derived_fixture_input_sha256", "action_contract_sha256",
}


def validate_composition(value: dict) -> list[str]:
    errors = []
    if value.get("composition") != "HISTORICAL_FIXTURE_CONTRACT + A1_OWNER_AUTHORITY_CLARIFICATION":
        errors.append("invalid:composition")
    if value.get("modifies_historical_contract") is not False:
        errors.append("invalid:historical_mutation")
    if value.get("modifies_a1_authority") is not False:
        errors.append("invalid:authority_mutation")
    missing = REQUIRED_LINEAGE - set(value.get("future_recipe_lineage", []))
    errors.extend(f"missing:{item}" for item in sorted(missing))
    return errors
