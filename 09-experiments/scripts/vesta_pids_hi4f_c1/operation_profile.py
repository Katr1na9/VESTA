from __future__ import annotations

from .constants import CANONICAL_OPERATION_ORDER, FULL_PROFILE_ID
from .result_types import AlignmentError


def validate_profile(profile: dict) -> dict:
    if not isinstance(profile, dict) or profile.get("profile_id") != FULL_PROFILE_ID:
        raise AlignmentError("UNKNOWN_INTEGRATION_PROFILE", "$.integration_profile.profile_id")
    operations = profile.get("canonical_operations")
    if not isinstance(operations, list) or set(operations) != set(CANONICAL_OPERATION_ORDER) or len(operations) != len(CANONICAL_OPERATION_ORDER):
        raise AlignmentError("FULL_INTEGRATION_PROFILE_MISMATCH", "$.integration_profile.canonical_operations")
    ownership = profile.get("operation_ownership", {})
    if ownership:
        required = {"COMPILE_SLOTS": "PRODUCER_DECLARED_OPERATION", "COMPILE_HYPOTHESES": "PRODUCER_DECLARED_OPERATION", "CLASSIFY_PAIRS": "INTEGRATION_PROFILE_OPERATION", "BUILD_COMPETITION_SETS": "INTEGRATION_PROFILE_OPERATION"}
        if ownership != required:
            raise AlignmentError("FULL_INTEGRATION_PROFILE_MISMATCH", "$.integration_profile.operation_ownership")
    return {"status": "MATCH", "profile_id": FULL_PROFILE_ID, "canonical_operations": list(CANONICAL_OPERATION_ORDER)}
