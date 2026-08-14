from __future__ import annotations

from .result_types import R1ContractError


def compare_stack_snapshots(before: dict, after: dict) -> dict:
    if before != after:
        raise R1ContractError("STACK_DRIFT")
    return {"status": "MATCH", "changed": False, "before": before, "after": after}

