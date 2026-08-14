from pathlib import Path

WORK_ORDER = "vesta-pids-hi4f-fx1-j02-j20-synthetic-fixture-materialization-charter-v0.1"
HISTORICAL_FIXTURE_DIR = Path("09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1")
R2_FIXTURE_DIR = Path("09-experiments/fixtures/VESTA_PIDS_HI4F_T_R2_EXECUTABLE_SYNTHETIC_FIXTURES_v0.1")
RESULT_DIR = Path("09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1")
GOVERNANCE_PATH = Path("09-experiments/governance/gate2-vesta-pids-hi4f-fx1-j02-j20-synthetic-fixture-materialization-charter-v0.1.json")
SYNTHETIC_PREFIX = "synthetic://vesta/hi4f-fx1/"
FIXTURE_IDS = tuple(f"J{i:02d}" for i in range(1, 21))
MATERIALIZATION_IDS = tuple(f"J{i:02d}" for i in range(2, 21))
FIELD_AUTHORITY_CLASSES = frozenset({
    "DIRECTLY_SPECIFIED", "DETERMINED_BY_FROZEN_SEMANTICS",
    "CANONICAL_SYNTHETIC_PLACEHOLDER", "IRRELEVANT_TO_DECLARED_FIXTURE_SEMANTICS",
    "AMBIGUOUS_MATERIALIZATION_CRITICAL",
})
FORBIDDEN_RUNTIME_KEYS = frozenset({
    "expected_relation", "expected_competition", "expected_complete",
    "correct_hypothesis", "ground_truth_answer", "target_output", "expected_ht2_status",
})
PRIMARY_BLOCKER = "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS"
SECONDARY_BLOCKER = "BLOCKED_J17_INJECTION_STAGE_AMBIGUOUS"
