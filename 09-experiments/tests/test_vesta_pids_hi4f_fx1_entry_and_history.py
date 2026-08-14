import hashlib

import pytest

from vesta_pids_hi4f_fx1_test_support import GOV, HIST, RESULT, contracts, load


@pytest.mark.parametrize("case_id", ["T01", "T02", "T03", "T04", "T05", "T06", "T21", "T22", "T23", "T24"])
def test_entry_and_history(case_id):
    gov = load(GOV)
    if case_id == "T01":
        assert (RESULT / "entry_pin_validation.json").is_file()
    elif case_id == "T02":
        assert gov["historical_state"]["HISTORICAL_HI4F_T_R1_IMMUTABLE"]
    elif case_id == "T03":
        assert gov["historical_state"]["HISTORICAL_HI4F_T_IMMUTABLE"]
    elif case_id == "T04":
        assert len(contracts()) == 19
    elif case_id == "T05":
        assert gov["historical_state"]["HISTORICAL_EXPECTED_RESULTS_IMMUTABLE"]
    elif case_id == "T06":
        assert hashlib.sha256((HIST / "J01_complete_single" / "fixture.json").read_bytes()).hexdigest() == "5d2863b800a378005939942eb4b9a998ea307f095276ee59be81eb38c2e0905a"
    elif case_id == "T21":
        assert all("cadets" not in c["fixture_id"].lower() for c in contracts())
    elif case_id in {"T22", "T23", "T24"}:
        assert gov["materialization_policy"]["NO_PARTIAL_EASY_FIXTURE_FREEZE"]
