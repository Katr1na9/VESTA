import hashlib

import pytest

from vesta_pids_hi4f_fx1_a1_test_support import HIST, RESULT, load


@pytest.mark.parametrize("case_id", [f"T{i:02d}" for i in range(1, 9)])
def test_history_and_label_fences(case_id):
    if case_id == "T01":
        assert load(RESULT / "entry_pin_validation.json")["status"] == "MATCH"
    elif case_id == "T02":
        assert load(RESULT / "historical_fx1_preservation_report.json")["changed"] is False
    elif case_id == "T03":
        assert load(RESULT / "historical_r1_preservation_report.json")["changed"] is False
    elif case_id == "T04":
        path = HIST / "J16_ht2_batch_rejection/fixture_contract.json"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == "ab5e0070d630ad236925658e00c63fbac1d170c6406c67acf777bd1e5766e8d8"
    elif case_id == "T05":
        path = HIST / "J17_unknown_boundary_field/fixture_contract.json"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == "22d8f9840f436d2d4e4ba2c88a143639dbde8287cfcc27b2edf76f23e6d99eec"
    elif case_id == "T06":
        assert load(RESULT / "historical_expected_registry_preservation_report.json")["changed"] is False
    elif case_id in {"T07", "T08"}:
        contract = load(RESULT / "authority_class_contract.json")
        assert contract["RETROACTIVE_HISTORICAL_INTENT_CLAIMED"] is False
        assert contract["historical_intent_was_under_specified"] is True
