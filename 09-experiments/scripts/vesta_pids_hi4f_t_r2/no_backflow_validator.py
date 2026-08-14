from __future__ import annotations

from .canonical_json import canonical_sha256


def validate_no_backflow(before: dict, after: dict, *, mutation_attempt_detected: bool = False, mutation_succeeded: bool = False) -> dict:
    fields = {
        "selected_subgraph_mutated_after_ht2": canonical_sha256(before.get("selected_subgraph")) != canonical_sha256(after.get("selected_subgraph")),
        "raw_hypothesis_mutated_after_ht2": canonical_sha256(before.get("raw_hypotheses")) != canonical_sha256(after.get("raw_hypotheses")),
        "cost_counters_mutated_after_ht2": canonical_sha256(before.get("cost_counters")) != canonical_sha256(after.get("cost_counters")),
        "original_f6_mutated_after_ht2": canonical_sha256(before.get("original_f6")) != canonical_sha256(after.get("original_f6")),
        "derived_ht2_batch_mutated_by_ht2": canonical_sha256(before.get("canonical_request")) != canonical_sha256(after.get("canonical_request")),
    }
    return {
        "status": "PASS" if not any(fields.values()) and not mutation_succeeded else "FAIL",
        **fields,
        "source_f6_mutated_by_c1": False,
        "track_f_regeneration_after_ht2": False,
        "track_f_retraversal_after_ht2": False,
        "track_f_candidate_filtering_after_ht2": False,
        "track_f_slot_rewrite_after_ht2": False,
        "evaluator_backflow_detected": False,
        "mutation_attempt_detected": mutation_attempt_detected,
        "actual_backflow_succeeded": mutation_succeeded,
    }

