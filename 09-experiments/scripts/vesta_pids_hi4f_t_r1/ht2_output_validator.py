from __future__ import annotations

from .result_types import R1ContractError

ALLOWED_STATUSES = {"COMPLETE", "INCOMPLETE_FAIL_CLOSED", "INVALID", "OUT_OF_SCOPE"}
ALLOWED_RELATIONS = {"DUPLICATE_EQUIVALENT", "COMPETING_EXCLUSIVE", "COMPATIBLE_COEXISTENT", "PARTIAL_OVERLAP_NONCOMPETING", "INDEPENDENT_DIFFERENT_SLOT", "UNRESOLVED_INCOMPLETE", "OUT_OF_SCOPE_RELATION", "INVALID_RELATION_INPUT"}


def validate_ht2_output(output: dict) -> dict:
    statuses = {row.get("status") for row in output.get("compiled_hypotheses", [])}
    relations = {row.get("relation_type") for row in output.get("pairwise_relations", [])}
    if not statuses <= ALLOWED_STATUSES or not relations <= ALLOWED_RELATIONS:
        raise R1ContractError("RELATION_OR_COMPETITION_SEMANTIC_DRIFT")
    return {"status": "PASS", "compiled_hypotheses": len(output.get("compiled_hypotheses", [])), "pairwise_relations": len(output.get("pairwise_relations", []))}

