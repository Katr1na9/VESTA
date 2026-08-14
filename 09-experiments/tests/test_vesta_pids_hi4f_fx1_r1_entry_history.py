from pathlib import Path

import pytest

from vesta_pids_hi4f_fx1_r1.entry_pin_validator import validate_inventory, validate_pin
from vesta_pids_hi4f_fx1_r1.path_fence import assert_allowed_path
from vesta_pids_hi4f_fx1_r1_test_support import ROOT


def test_t01_a1_pin_mismatch_fails(tmp_path):
    p = tmp_path / "x"
    p.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError):
        validate_pin(p, "0" * 64)


def test_t02_fx1_pin_match():
    p = ROOT / "08-writing" / "vesta-pids-hi4f-fx1-j02-j20-synthetic-fixture-materialization-charter-review-packet-v0.1-20260807.md"
    assert validate_pin(p, "171b4140a7fc9ff4ab9456b9c20833799e02b9ea759f941e838fae2f8cba2f15")["status"] == "MATCH"


@pytest.mark.parametrize("case", ["historical_r1", "historical_fx1", "historical_fixture", "historical_expected", "j01", "a1"])
def test_t03_t08_immutable_paths_rejected(case):
    with pytest.raises(ValueError):
        assert_allowed_path(ROOT / "09-experiments" / "fixtures" / "VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1" / case)


def test_inventory_validator_rejects_bad_count(tmp_path):
    p = tmp_path / "sha256sums.json"
    p.write_text('{"entry_count":0,"rows":[]}', encoding="utf-8")
    with pytest.raises(ValueError):
        validate_inventory(ROOT, p, 1)

