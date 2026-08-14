from .canonical_json import canonical_sha256


def build_semantic_manifest(fixture_id: str, semantic_content: dict) -> dict:
    value = {"fixture_id": fixture_id, "semantic_content": semantic_content}
    value["semantic_manifest_sha256"] = canonical_sha256(value)
    return value
