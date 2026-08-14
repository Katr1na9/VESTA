from __future__ import annotations

from .constants import CANONICAL_OPERATION_ORDER
from .result_types import AlignmentError


def validate_canonical_vocabulary(operations: list[str] | tuple[str, ...]) -> dict:
    observed = tuple(operations)
    if len(observed) != len(set(observed)) or set(observed) != set(CANONICAL_OPERATION_ORDER):
        raise AlignmentError("CANONICAL_OPERATION_UNAVAILABLE", "$.canonical_operations")
    return {"status": "MATCH", "canonical_operations": list(CANONICAL_OPERATION_ORDER)}
