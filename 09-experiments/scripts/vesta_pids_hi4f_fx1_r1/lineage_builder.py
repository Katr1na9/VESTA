from __future__ import annotations


def build_lineage(fixture_id: str, contract_sha: str, registry_sha: str, recipe_sha: str, input_sha: str, semantic_sha: str, action_sha: str | None) -> dict:
    return {
        "fixture_id": fixture_id,
        "historical_contract_sha256": contract_sha,
        "historical_expected_registry_sha256": registry_sha,
        "A1_authority_sha256": "2a82582c02e76d7a756e2e43a9039add63a862010939908bec735386fee2da3b" if fixture_id.startswith(("J16_", "J17_")) else "NONE",
        "recipe_sha256": recipe_sha,
        "fixture_input_sha256": input_sha,
        "semantic_manifest_sha256": semantic_sha,
        "action_contract_sha256": action_sha or "NONE",
        "LINEAGE_COMPLETE": all([contract_sha, registry_sha, recipe_sha, input_sha, semantic_sha]),
    }

