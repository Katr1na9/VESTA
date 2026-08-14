from .canonical_json import canonical_sha256


ALLOWED_ACTIONS = {"NONE", "INTEGRATION_BOUNDARY_MUTATION", "UNKNOWN_FIELD_INJECTION", "POST_HT2_MUTATION_ATTEMPT", "INPUT_ORDER_PERMUTATION"}


def build_action_contract(fixture_id: str, action_type: str, stage: str | None, target_field_path: str | None, mutation_definition: dict | None) -> dict:
    if action_type not in ALLOWED_ACTIONS:
        raise ValueError("unregistered action type")
    if fixture_id.startswith(("J16_", "J17_")) and not stage:
        raise ValueError("materialization-critical stage is ambiguous")
    value = {
        "fixture_id": fixture_id,
        "action_type": action_type,
        "stage": stage,
        "target_field_path": target_field_path,
        "mutation_definition": mutation_definition,
        "precondition": "FROZEN_VALID_PRE_ACTION_OBJECT",
        "expected_fail_closed_behavior_reference": "HISTORICAL_EXPECTED_OUTCOME_REGISTRY",
    }
    value["action_contract_sha256"] = canonical_sha256(value)
    return value
