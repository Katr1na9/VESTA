from __future__ import annotations

HT2_IMPLEMENTATION_VERSION = "vesta.pids.ht2e.v0.1"
HT2_STACK_ID = "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"

QUESTION_TYPES = (
    "ENTRY_ORIGIN",
    "PARENT_PROVENANCE",
    "ARTIFACT_CREATOR",
    "EXECUTION_ACTOR",
    "CAUSAL_ROUTE",
    "IMPACT_CAUSE",
    "OTHER_DECLARED",
    "PROVENANCE_AWARE_ROUTE_SURFACE",
)

CARDINALITIES = ("EXACTLY_ONE", "AT_MOST_ONE", "MULTI_ALLOWED", "UNKNOWN")
EXCLUSIVE_CARDINALITIES = frozenset({"EXACTLY_ONE", "AT_MOST_ONE"})

ALLOWED_AUTHORITIES = frozenset(
    {
        "FROZEN_SYSTEM_INVARIANT",
        "FROZEN_EVENT_SEMANTICS",
        "FROZEN_PROTOCOL_OR_SCHEMA_SEMANTICS",
        "FROZEN_SCENARIO_CHARTER",
        "FROZEN_BENCHMARK_QUESTION_DEFINITION",
    }
)

FORBIDDEN_AUTHORITIES = frozenset(
    {
        "ATTACK_ANNOTATION",
        "EVALUATOR_MATCH",
        "GROUND_TRUTH_LABEL",
        "MODEL_CONFIDENCE",
        "OBSERVED_METRIC",
        "OBSERVED_RUN_FREQUENCY",
        "POST_HOC_NARRATIVE",
        "RECONSTRUCTION_OUTCOME",
        "REVIEWER_INTUITION",
        "U5_INCOMPLETE_RECORD",
    }
)

PRIMARY_RELATIONS = (
    "DUPLICATE_EQUIVALENT",
    "COMPETING_EXCLUSIVE",
    "COMPATIBLE_COEXISTENT",
    "PARTIAL_OVERLAP_NONCOMPETING",
    "INDEPENDENT_DIFFERENT_SLOT",
    "UNRESOLVED_INCOMPLETE",
    "OUT_OF_SCOPE_RELATION",
    "INVALID_RELATION_INPUT",
)

RELATION_PRECEDENCE = (
    "R0_INVALID_INPUT",
    "R1_OUT_OF_SCOPE",
    "R2_DIFFERENT_SLOT",
    "R3_DUPLICATE_ANSWER",
    "R4_INCOMPLETE",
    "R5_CARDINALITY_UNKNOWN",
    "R6_EXCLUSIVE_SLOT",
    "R7_MULTI_ANSWER_SLOT",
    "R8_PARTIAL_EVIDENCE_OVERLAP",
    "R9_FAIL_CLOSED",
)

SLOT_KEY_FIELDS = (
    "question_type",
    "scope_id",
    "evidence_graph_id",
    "focal_object",
    "time_scope",
    "boundary_scope",
    "answer_role",
    "visibility_contract_id",
)

SLOT_KEY_FORBIDDEN_FIELDS = frozenset(
    {
        "evaluation_metric",
        "generator_system_ranking",
        "ground_truth",
        "hypothesis_outcome",
        "model_score",
        "reviewer_preference",
    }
)

TRACE_STEP_ROLES = frozenset(
    {
        "ENTRY",
        "PARENT_ORIGIN",
        "EXECUTION",
        "READ",
        "WRITE",
        "MODIFY",
        "COMMUNICATION",
        "PRIVILEGE_OR_IDENTITY_CHANGE",
        "PROPAGATION",
        "IMPACT",
        "OTHER_DECLARED",
    }
)

TRACE_STEP_REQUIRED_FIELDS = (
    "step_index",
    "step_role",
    "subject_id",
    "event_or_edge_id",
    "object_id",
    "timestamp_or_interval",
    "edge_or_event_type",
    "support_witness_refs",
    "lineage_status",
)

HYPOTHESIS_REQUIRED_FIELDS = (
    "hypothesis_id",
    "investigation_slot_id",
    "question_type",
    "generator_system_id",
    "generator_version",
    "evidence_graph_id",
    "selected_subgraph_ref",
    "focal_claim",
    "answer_signature",
    "trace_scope",
    "entry_claims",
    "ordered_trace_steps",
    "impact_claims",
    "support_witnesses",
    "assumptions",
    "visibility_provenance",
    "identity_lineage",
    "completeness_checklist",
)

COMPLETENESS_STATUSES = (
    "COMPLETE",
    "INCOMPLETE_FAIL_CLOSED",
    "INVALID",
    "OUT_OF_SCOPE",
)

FORMATION_STATUSES = (
    "FORMED",
    "NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES",
    "NOT_FORMED_UNKNOWN_CARDINALITY",
    "NOT_FORMED_MULTI_ALLOWED",
    "NOT_FORMED_DUPLICATES_ONLY",
    "NOT_FORMED_INVALID_INPUT",
)

BATCH_REQUIRED_FIELDS = frozenset(
    {
        "batch_id",
        "contract_version",
        "ht1_semantics_manifest_hash",
        "question_registry",
        "authority_registry",
        "visibility_contract",
        "evidence_indexes",
        "raw_slots",
        "raw_hypotheses",
        "requested_operations",
        "input_provenance",
    }
)

REQUESTED_OPERATIONS = frozenset(
    {
        "COMPILE_SLOTS",
        "COMPILE_HYPOTHESES",
        "CLASSIFY_PAIRS",
        "BUILD_COMPETITION_SETS",
    }
)
