from __future__ import annotations

from .canonical_json import canonical_sha256
from .result_types import AlignmentError


def semantic_payload(value: dict) -> dict:
    return {key: item for key, item in value.items() if key != "requested_operations"}


def field_hashes(value: dict) -> dict:
    return {key: canonical_sha256(item) for key, item in sorted(semantic_payload(value).items())}


def compare_non_operation_payload(source: dict, derived: dict) -> dict:
    before = field_hashes(source)
    after = field_hashes(derived)
    changed = sorted(set(before) ^ set(after) | {key for key in set(before) & set(after) if before[key] != after[key]})
    if changed:
        raise AlignmentError("SEMANTIC_PAYLOAD_MUTATION", "$." + changed[0])
    return {"status": "PASS", "changed_field_count": 0, "changed_fields": [], "pre_hashes": before, "post_hashes": after, "semantic_payload_sha256_before": canonical_sha256(semantic_payload(source)), "semantic_payload_sha256_after": canonical_sha256(semantic_payload(derived))}
