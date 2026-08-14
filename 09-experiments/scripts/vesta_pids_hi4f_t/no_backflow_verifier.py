from __future__ import annotations

from .canonical_json import canonical_sha256


def compare_protected_artifacts(before: dict, after: dict) -> dict:
    left = canonical_sha256(before)
    right = canonical_sha256(after)
    return {"status": "PASS" if left == right else "FAIL_HT2_BACKFLOW", "before_sha256": left, "after_sha256": right, "backflow_detected": left != right}
