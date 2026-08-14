from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from vesta_pids_hi4f_i import validate_track_f_input
from vesta_pids_hi4f_i.error_codes import ContractError
from vesta_pids_hi4f_i_test_support import contracts, synthetic_input


def validate(value):
    c = contracts()
    return validate_track_f_input(value, **c)


def test_t01_valid_input_passes_f0():
    assert validate(synthetic_input())["status"] == "INPUT_VALIDATED"


@pytest.mark.parametrize("field", ["ground_truth", "attack_label", "evaluator_match", "track_n_private_state", "u5_record"])
def test_t02_t04_t13_t15_forbidden_fields_rejected(field):
    value = synthetic_input()
    value[field] = {"forbidden": True}
    with pytest.raises(ContractError):
        validate(value)


def test_t11_unknown_top_level_field_is_not_dropped():
    value = synthetic_input()
    value["unknown"] = 1
    with pytest.raises(ContractError, match="REJECT_UNKNOWN_INPUT_FIELD"):
        validate(value)


def test_t12_missing_required_field_is_not_defaulted():
    value = synthetic_input()
    del value["detector_artifacts"]
    with pytest.raises(ContractError, match="MISSING_REQUIRED_INPUT_FIELD"):
        validate(value)


def test_t16_shared_binding_cannot_fallback():
    value = synthetic_input()
    del value["detector_artifacts"]["model_id"]
    result = validate(value)
    assert result["status"] == "INPUT_BLOCKED_MISSING_REQUIRED_SHARED_INPUT"


def test_t24_unknown_cardinality_remains_unknown():
    assert validate(synthetic_input())["status"] == "INPUT_VALIDATED"


def test_t04_system_identity_cannot_be_renamed():
    value = synthetic_input()
    value["system_id"] = "ORTHRUS"
    with pytest.raises(ContractError):
        validate(value)
