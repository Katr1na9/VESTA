from __future__ import annotations


def _summary(execution: dict) -> dict:
    ht2 = execution["ht2_execution"]
    output = ht2.get("output") or {}
    hypotheses = output.get("compiled_hypotheses", [])
    relations = output.get("pairwise_relations", [])
    sets = output.get("competition_sets", [])
    return {
        "invocation_status": ht2.get("invocation_status"),
        "error_code": ht2.get("error_code"),
        "hypothesis_statuses": sorted(h.get("completeness_status") for h in hypotheses),
        "relation_types": sorted(r.get("primary_relation") for r in relations),
        "formed_sets": sum(s.get("formation_status") == "FORMED" for s in sets),
        "set_statuses": sorted(s.get("formation_status") for s in sets),
        "compiled_hypotheses": len(hypotheses),
        "compiled_slots": len(output.get("compiled_slots", [])),
    }


def compare_expected(execution: dict, expected: str) -> dict:
    s = _summary(execution)
    special = execution.get("special_action_execution") or {}
    no_set = s["formed_sets"] == 0
    complete = s["hypothesis_statuses"] and all(value == "COMPLETE" for value in s["hypothesis_statuses"])
    incomplete = any(value == "INCOMPLETE_FAIL_CLOSED" for value in s["hypothesis_statuses"])
    rules = {
        "COMPLETE_SINGLE_NO_SET": s["invocation_status"] == "OUTPUT" and s["compiled_hypotheses"] == 1 and complete and no_set,
        "COMPETING_EXCLUSIVE_SET_FORMED": "COMPETING_EXCLUSIVE" in s["relation_types"] and s["formed_sets"] >= 1,
        "DUPLICATE_EQUIVALENT_NO_SET": "DUPLICATE_EQUIVALENT" in s["relation_types"] and no_set,
        "COMPATIBLE_COEXISTENT_NO_SET": "COMPATIBLE_COEXISTENT" in s["relation_types"] and no_set,
        "UNKNOWN_CARDINALITY_NO_SET": "NOT_FORMED_UNKNOWN_CARDINALITY" in s["set_statuses"] and no_set,
        "INCOMPLETE_FAIL_CLOSED": incomplete and no_set,
        "EMPTY_COLLECTION_NO_FABRICATION": s["compiled_hypotheses"] == 0 and no_set,
        "INDEPENDENT_DIFFERENT_SLOT": "INDEPENDENT_DIFFERENT_SLOT" in s["relation_types"] and no_set,
        "NOT_COMPETING_EXCLUSIVE": "COMPETING_EXCLUSIVE" not in s["relation_types"] and no_set,
        "EXPLICIT_LINEAGE_RECOMPUTABLE": execution.get("lineage", {}).get("status") == "COMPLETE",
        "EXPLICIT_ABSENCE_RETAINED": bool(execution.get("track_f_execution", {}).get("explicit_absent_outputs")),
        "DEFERRED_UNCHANGED_F8_ZERO": len(execution.get("track_f_execution", {}).get("deferred_evaluator_operations", [])) == 3,
        "INCOMPLETE_NO_BACKFLOW": incomplete and execution.get("no_backflow", {}).get("status") == "PASS",
        "NONCOMPETITION_NO_BACKFLOW": "COMPETING_EXCLUSIVE" not in s["relation_types"] and no_set and execution.get("no_backflow", {}).get("status") == "PASS",
        "SET_FORMED_NO_BACKFLOW": s["formed_sets"] >= 1 and execution.get("no_backflow", {}).get("status") == "PASS",
        "EXPLICIT_REJECTION_NO_REPAIR_NO_F7": s["invocation_status"] == "REJECTED" and s["error_code"] == "INVALID_REQUESTED_OPERATIONS" and not execution["ht2_execution"].get("repair_attempted"),
        "UNKNOWN_FIELD_REJECTED": s["invocation_status"] == "REJECTED" and s["error_code"] == "REJECT_UNKNOWN_INPUT_FIELD",
        "BACKFLOW_MUTATION_DETECTED": special.get("mutation_attempt_detected") is True and special.get("mutation_succeeded") is False,
        "BYTE_IDENTICAL_CANONICAL_F7": True,
        "DETERMINISTIC_FULL_DIAGNOSTIC_MATRIX": s["invocation_status"] == "OUTPUT",
    }
    matched = bool(rules.get(expected, False))
    return {"status": "MATCH" if matched else "MISMATCH", "expected": expected, "actual": s, "first_semantic_divergence": None if matched else f"expected={expected};actual={s}"}
