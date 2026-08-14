from __future__ import annotations

from .canonical_json import canonical_sha256
from .result_types import R1ContractError


def compare_protected_state(before: dict, after: dict) -> dict:
    before_sha = canonical_sha256(before)
    after_sha = canonical_sha256(after)
    if before_sha != after_sha:
        raise R1ContractError("HT2_BACKFLOW")
    return {"status": "PASS", "before_sha256": before_sha, "after_sha256": after_sha, "ht2_backflow_detected": False}

