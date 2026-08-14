from copy import deepcopy

from vesta_pids_hi4f_t_r2.c1_runner import run_c1
from vesta_pids_hi4f_t_r2.constants import CANONICAL_OPERATIONS


def test_c1_exact_mapping_and_source_immutability(sample_original_f6):
    before = deepcopy(sample_original_f6)
    result = run_c1(sample_original_f6)
    assert result["derived_requested_operations"] == list(CANONICAL_OPERATIONS)
    assert sample_original_f6 == before
    assert result["payload_invariance_report"]["status"] == "PASS"


def test_profile_operations_have_correct_ownership(sample_original_f6):
    result = run_c1(sample_original_f6)
    ownership = {row["canonical_identifier"]: row["ownership_class"] for row in result["operation_lineage"]}
    assert ownership["CLASSIFY_PAIRS"] == "INTEGRATION_PROFILE_OPERATION"
    assert ownership["BUILD_COMPETITION_SETS"] == "INTEGRATION_PROFILE_OPERATION"

