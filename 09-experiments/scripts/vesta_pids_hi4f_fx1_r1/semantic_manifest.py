from __future__ import annotations


INTENTS = {
    "J02_exclusive_competitors": ["SAME_SLOT", "EXCLUSIVE_AUTHORITY", "TWO_DISTINCT_ANSWERS"],
    "J03_duplicate_equivalent": ["SAME_SLOT", "DISTINCT_RAW_IDENTITIES", "SAME_CANONICAL_ANSWER"],
    "J04_multi_allowed": ["SAME_SLOT", "MULTI_ALLOWED", "MULTIPLE_VALID_ANSWERS"],
    "J05_unknown_cardinality": ["UNKNOWN_CARDINALITY", "NO_EXCLUSIVITY_AUTHORITY"],
    "J06_partial_candidate": ["PREREGISTERED_PARTIAL_CONDITION"],
    "J07_no_minimum_witness": ["NO_MINIMUM_SUPPORT_WITNESS", "NO_CANDIDATE_FABRICATION"],
    "J08_one_subgraph_multiple_slots": ["SHARED_SUBGRAPH", "DISTINCT_SLOTS"],
    "J09_same_evidence_different_questions": ["SHARED_EVIDENCE", "DISTINCT_QUESTIONS", "DISTINCT_SLOTS"],
    "J10_explicit_alias_lineage": ["EXPLICIT_REGISTERED_ALIAS", "NO_HEURISTIC_ALIAS"],
    "J11_excluded_outputs_absent": ["EXPLICITLY_ABSENT_BY_HI4F_CHARTER"],
    "J12_evaluator_deferrals": ["THREE_EVALUATOR_RELOCATIONS_DEFERRED", "NO_EVALUATOR_RESULT"],
    "J13_incomplete_no_backflow": ["HISTORICAL_INCOMPLETE_INTENT", "NO_BACKFLOW"],
    "J14_noncompetition_no_backflow": ["HISTORICAL_NONCOMPETITION_INTENT", "NO_BACKFLOW"],
    "J15_competition_set_no_backflow": ["SYNTHETIC_EXCLUSIVE_CANDIDATES", "NO_BACKFLOW"],
    "J16_ht2_batch_rejection": ["VALID_RAW_INPUT", "SEPARATE_FUTURE_REJECTION_ACTION"],
    "J17_unknown_boundary_field": ["VALID_RAW_INPUT", "SEPARATE_FUTURE_UNKNOWN_FIELD_ACTION"],
    "J18_post_ht2_mutation_rejected": ["VALID_RAW_INPUT", "SEPARATE_POST_HT2_MUTATION_ATTEMPT"],
    "J19_permuted_order": ["PERMUTATION_ONLY", "CANONICAL_SEMANTIC_EQUALITY"],
    "J20_mixed_diagnostic_batch": ["REGISTERED_UNKNOWN_AUTHORITY_PROFILE", "REGISTERED_FULL_DIAGNOSTIC_MATRIX"],
}


def build_semantic_manifest(fixture_id: str, authority_profile: str) -> dict:
    return {
        "fixture_id": fixture_id,
        "semantic_intent": INTENTS[fixture_id],
        "authority_profile": authority_profile,
        "verdict": "PRESERVED",
        "expected_outcome_is_external_metadata_only": True,
        "runtime_result_observed": False,
    }

