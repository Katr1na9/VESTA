WORK_ORDER = "vesta-pids-hi4f-fx1-r1-j02-j20-synthetic-fixture-materialization-retry-v0.1"
SYSTEM_ID = "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"
BUNDLE_ID = "VESTA-HI4F-T-R2-EXECUTABLE-SYNTHETIC-FIXTURE-BUNDLE-v1"
A1_BUNDLE_ID = "VESTA-HI4F-FX1-J16-J17-ACTION-STAGE-AUTHORITY-v1"
A1_BUNDLE_SHA256 = "2a82582c02e76d7a756e2e43a9039add63a862010939908bec735386fee2da3b"
A1_AUTHORITY_CLASS = "OWNER_POST_HOC_CLARIFICATION_FOR_FUTURE_EXECUTION_ONLY"
TRACK_F_STACK_SHA256 = "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c"
C1_STACK_SHA256 = "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9"
HT2_STACK_SHA256 = "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"
HI4F_CHARTER_SHA256 = "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af"
EXPECTED_REGISTRY_SHA256 = "c42ebb4108db9e85abb3445ad3e275a91f3453e0b4be6d413aaf135596f261f3"
FIXTURE_IDS = tuple(
    [
        "J02_exclusive_competitors", "J03_duplicate_equivalent", "J04_multi_allowed",
        "J05_unknown_cardinality", "J06_partial_candidate", "J07_no_minimum_witness",
        "J08_one_subgraph_multiple_slots", "J09_same_evidence_different_questions",
        "J10_explicit_alias_lineage", "J11_excluded_outputs_absent", "J12_evaluator_deferrals",
        "J13_incomplete_no_backflow", "J14_noncompetition_no_backflow",
        "J15_competition_set_no_backflow", "J16_ht2_batch_rejection",
        "J17_unknown_boundary_field", "J18_post_ht2_mutation_rejected",
        "J19_permuted_order", "J20_mixed_diagnostic_batch",
    ]
)
INPUT_FIELDS = frozenset({
    "run_id", "contract_version", "system_id", "input_provenance",
    "shared_reconstruction_input", "evidence_graph", "detector_artifacts",
    "visibility_contract", "mechanism_configuration", "charter_hashes",
})

