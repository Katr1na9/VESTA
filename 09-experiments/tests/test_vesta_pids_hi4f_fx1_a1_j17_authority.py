import pytest

from vesta_pids_hi4f_fx1_a1.authority_validator import validate_j17_authority
from vesta_pids_hi4f_fx1_a1_test_support import RESULT, load, mutate


@pytest.mark.parametrize("case_id,key,value", [
    ("T10", "authority_class", "WRONG"), ("T18", "source_object_class", "RAW"),
    ("T19", "injection_stage", "BEFORE_C1"), ("T20", "canonical_source_mutated_in_place", True),
    ("T21", "target_field_path", "$.wrong"), ("T22", "injected_value", "OTHER"),
    ("T23", "all_existing_fields_must_remain_identical", False),
    ("T28", "specific_runtime_error_code_preregistered_here", True),
])
def test_j17_rejects_authority_drift(case_id, key, value):
    authority = load(RESULT / "j17_owner_injection_stage_authority_v1.json")
    assert validate_j17_authority(mutate(authority, key, value))["status"] == "FAIL"
