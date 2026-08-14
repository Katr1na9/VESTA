SYSTEM_ID = "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"
DISPLAY_NAME = "ORTHRUS-Derived GT-Blind Comparator"
IMPLEMENTATION_VERSION = "v0.1"
CORE_STACK_ID = "VESTA-TRACK-F-GT-BLIND-CORE-STACK-v1"
HT2_STACK_ID = "VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1"
HT2_STACK_MANIFEST_SHA256 = "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"
HI4F_CHARTER_PACKAGE_SHA256 = "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af"
QUESTION_TYPES = (
    "ENTRY_ORIGIN",
    "PARENT_PROVENANCE",
    "ARTIFACT_CREATOR",
    "EXECUTION_ACTOR",
    "CAUSAL_ROUTE",
    "IMPACT_CAUSE",
    "OTHER_DECLARED",
)
INPUT_TOP_LEVEL_FIELDS = frozenset(
    {
        "run_id",
        "contract_version",
        "system_id",
        "input_provenance",
        "shared_reconstruction_input",
        "evidence_graph",
        "detector_artifacts",
        "visibility_contract",
        "mechanism_configuration",
        "charter_hashes",
    }
)
HT2_TOP_LEVEL_FIELDS = (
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
)

