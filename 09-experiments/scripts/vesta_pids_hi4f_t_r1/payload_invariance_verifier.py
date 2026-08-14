from __future__ import annotations

from .canonical_json import canonical_sha256
from .result_types import R1ContractError


def verify_nonoperation_invariance(source: dict, derived: dict) -> dict:
    left = {key: value for key, value in source.items() if key != "requested_operations"}
    right = {key: value for key, value in derived.items() if key != "requested_operations"}
    if left != right:
        raise R1ContractError("SEMANTIC_PAYLOAD_MUTATION")
    return {"status": "PASS", "non_operation_fields_changed": 0, "source_sha256": canonical_sha256(left), "derived_sha256": canonical_sha256(right)}

