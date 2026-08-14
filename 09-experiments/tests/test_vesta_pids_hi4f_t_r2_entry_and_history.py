from pathlib import Path

import pytest

from vesta_pids_hi4f_t_r2.entry_pin_validator import validate_entry_pins
from vesta_pids_hi4f_t_r2.result_types import R2ContractError


ROOT = Path(__file__).resolve().parents[2]


def test_entry_pins_match_frozen_stack():
    report = validate_entry_pins(ROOT)
    assert report["status"] == "MATCH"
    assert all(row["missing"] == row["mismatch"] == 0 for row in report["inventories"])


def test_entry_pin_mismatch_fails_closed():
    with pytest.raises(R2ContractError, match="FAIL_ENTRY_PIN_MISMATCH"):
        validate_entry_pins(ROOT, overrides={"fx1_r1_review_packet_sha256": "0" * 64})


def test_historical_ledgers_are_immutable():
    report = validate_entry_pins(ROOT)
    assert report["historical_states"] == {
        "HI4F_T": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH",
        "HI4F_T_R1": "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS",
        "FX1": "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS",
        "HI3R": "BLOCKED_SEMANTIC_PATCH_REQUIRED",
    }

