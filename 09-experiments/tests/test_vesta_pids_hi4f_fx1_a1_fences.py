import pytest

from vesta_pids_hi4f_fx1_a1_test_support import RESULT, load


@pytest.mark.parametrize("case_id", [f"T{i}" for i in range(31, 37)] + [f"T{i}" for i in range(41, 47)])
def test_scope_and_delivery_fences(case_id):
    gate = load(RESULT / "vesta_pids_hi4f_fx1_a1_gate_decision.json")
    if case_id == "T31":
        assert gate["TRACK_F_RUNTIME_EXECUTED"] is False
    elif case_id == "T32":
        assert gate["C1_LIVE_ALIGNMENT_EXECUTED"] is False
    elif case_id == "T33":
        assert gate["HT2_RUNTIME_EXECUTED"] is False
    elif case_id == "T34":
        assert gate["FIXTURE_MATERIALIZATION_EXECUTED"] is False
    elif case_id == "T35":
        assert gate["F7_INTEGRATED_OUTPUT_SEALED"] is gate["F8_EVALUATOR_EXECUTED"] is False
    elif case_id == "T36":
        assert gate["N_NATURAL_RECORDS_READ"] == gate["N_CADETS_E3_RECORDS_READ"] == gate["N_GROUND_TRUTH_DATA_RECORDS_READ"] == gate["N_U5_RECORDS_READ"] == 0
    elif case_id == "T41":
        census = load(RESULT / "authority_outcome_leakage_census.json")
        assert census["N_FUTURE_RUNTIME_OUTCOME_FIELDS"] == census["N_GROUND_TRUTH_FIELDS"] == census["N_NATURAL_RESULT_FIELDS"] == 0
    elif case_id == "T42":
        assert load(RESULT / "independent_verifier_report.json")["status"] == "MATCH"
    elif case_id == "T43":
        assert load(RESULT / "authorized_regression_report.json")["status"] == "PASS"
    elif case_id == "T44":
        assert load(RESULT / "antipattern_lint_report.json")["status"] == "PASS"
    elif case_id == "T45":
        assert load(RESULT / "sha256sums.json")["status"] == "COMPLETE"
    elif case_id == "T46":
        assert gate["HI4F_FX1_R_REQUESTABLE"] is True
        assert gate["HI4F_FX1_R_AUTHORIZED_BY_THIS_RESULT"] is False
