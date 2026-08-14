from __future__ import annotations

from .canonical_json import canonical_sha256
from .result_types import IntegrationError


def assert_exact_f6_batch(candidate: dict, sealed: dict) -> dict:
    candidate_hash = canonical_sha256(candidate)
    sealed_hash = canonical_sha256(sealed)
    if candidate_hash != sealed_hash:
        raise IntegrationError("F6_BATCH_MUTATION_OR_REPAIR", "$.ht2_batch_input")
    return {"status": "MATCH", "candidate_sha256": candidate_hash, "sealed_sha256": sealed_hash, "repair_attempted": False}
