import pytest

from vesta_pids_hi4f_fx1_a1.authority_validator import validate_j16_authority
from vesta_pids_hi4f_fx1_a1_test_support import RESULT, load, mutate


@pytest.mark.parametrize("case_id,key,value", [
    ("T09", "authority_class", "WRONG"), ("T11", "source_object_class", "RAW"),
    ("T12", "mutation_stage", "BEFORE_C1"), ("T13", "canonical_source_mutated_in_place", True),
    ("T14", "target_field_path", "$.wrong"), ("T15", "invalid_operation_appended", "OTHER"),
    ("T16", "canonical_operations_before_mutation", []), ("T17", "all_non_target_fields_must_remain_identical", False),
    ("T27", "specific_runtime_error_code_preregistered_here", True),
])
def test_j16_rejects_authority_drift(case_id, key, value):
    authority = load(RESULT / "j16_owner_action_stage_authority_v1.json")
    assert validate_j16_authority(mutate(authority, key, value))["status"] == "FAIL"
