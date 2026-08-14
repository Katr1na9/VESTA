from __future__ import annotations

WORK_ORDER = "vesta-pids-hi4f-c1-track-f-f6-ht2-requested-operations-contract-alignment-v0.1"
ALIGNMENT_STACK_ID = "VESTA-TRACK-F-F6-HT2-OPERATION-ALIGNMENT-STACK-v1"
ALIGNMENT_CONTRACT_ID = "VESTA-TRACK-F-F6-HT2-REQUESTED-OPERATIONS-ALIGNMENT-v0.1"
FULL_PROFILE_ID = "TRACK_F_HT2_FULL_SYNTHETIC_INTEGRATION_v1"
HISTORICAL_F6_SHA256 = "fa2b6919cdc04b9b2b77426d653a6f84163b746c58559f4ba66b8877077a8c69"
CANONICAL_OPERATION_ORDER = (
    "COMPILE_SLOTS",
    "COMPILE_HYPOTHESES",
    "CLASSIFY_PAIRS",
    "BUILD_COMPETITION_SETS",
)
HT2_OPERATION_CONTRACT = {
    "contract_source": "vesta_pids_ht2.constants.REQUESTED_OPERATIONS",
    "canonical_operations": list(CANONICAL_OPERATION_ORDER),
}
ALIGNMENT_REGISTRY = {
    "COMPILE_INVESTIGATION_SLOTS": {"canonical_identifier": "COMPILE_SLOTS", "mapping_rule_id": "C1-MAP-001", "match_mode": "EXACT"},
    "COMPILE_TRACE_HYPOTHESES": {"canonical_identifier": "COMPILE_HYPOTHESES", "mapping_rule_id": "C1-MAP-002", "match_mode": "EXACT"},
}
FULL_PROFILE = {
    "profile_id": FULL_PROFILE_ID,
    "canonical_operations": list(CANONICAL_OPERATION_ORDER),
    "operation_ownership": {
        "COMPILE_SLOTS": "PRODUCER_DECLARED_OPERATION",
        "COMPILE_HYPOTHESES": "PRODUCER_DECLARED_OPERATION",
        "CLASSIFY_PAIRS": "INTEGRATION_PROFILE_OPERATION",
        "BUILD_COMPETITION_SETS": "INTEGRATION_PROFILE_OPERATION",
    },
}
FORBIDDEN_PATH_TOKENS = ("natural", "ground_truth", "ground-truth", "cadets_e3", "cadets-e3", "u5_records", "evaluator_only")
