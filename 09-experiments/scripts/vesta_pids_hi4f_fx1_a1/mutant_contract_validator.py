from .constants import BOUNDARY_STAGE


def validate_mutant_contract(value: dict) -> list[str]:
    errors = []
    required_true = [
        "source_must_be_sealed_first", "source_must_remain_immutable",
        "mutant_must_receive_new_identity", "mutant_must_receive_new_canonical_sha",
        "only_explicitly_authorized_fields_may_differ",
        "mutant_must_never_replace_success_path_canonical_batch",
    ]
    for key in required_true:
        if value.get(key) is not True:
            errors.append(f"invalid:{key}")
    if value.get("target_stage") != BOUNDARY_STAGE:
        errors.append("invalid:target_stage")
    lineage = value.get("required_mutation_lineage", [])
    for key in ["fixture_id", "source_sha256", "authority_contract_sha256", "target_stage", "target_path", "mutation_type", "mutation_value", "mutant_sha256"]:
        if key not in lineage:
            errors.append(f"missing_lineage:{key}")
    return errors
