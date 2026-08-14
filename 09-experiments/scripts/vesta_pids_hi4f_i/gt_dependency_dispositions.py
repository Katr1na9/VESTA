from .deferred_evaluator_registry import deferred_evaluator_operations
from .excluded_subroutine_registry import excluded_subroutine_operations


def build_disposition_registry() -> dict:
    deferred = deferred_evaluator_operations()
    excluded = excluded_subroutine_operations()
    shared = {
        "dependency_id": "D4",
        "track_f_disposition": "SHARED_INPUT_BINDING",
        "mapping_rule_id": "HI4F-D4-SEALED-DETECTOR-ARTIFACT-EXACT",
        "fallback_allowed": False,
    }
    rows = sorted([*deferred, *excluded, shared], key=lambda row: int(row["dependency_id"][1:]))
    return {
        "rows": rows,
        "counts": {
            "EVALUATOR_ONLY_RELOCATION": 3,
            "SHARED_INPUT_BINDING": 1,
            "OBSERVABLE_DETERMINISTIC_DERIVATION": 0,
            "EXCLUDE_GT_DEPENDENT_SUBROUTINE": 5,
        },
        "unregistered": [],
        "unresolved_mechanism_critical": [],
    }
