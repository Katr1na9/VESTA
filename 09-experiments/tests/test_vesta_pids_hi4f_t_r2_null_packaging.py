from vesta_pids_hi4f_t_r2.expected_semantics_comparator import compare_expected


def test_no_special_action_is_a_valid_none_value():
    execution = {
        "ht2_execution": {
            "invocation_status": "REJECTED",
            "output": None,
            "error_code": "INVALID_EVIDENCE_INDEX",
            "repair_attempted": False,
        },
        "special_action_execution": None,
    }
    report = compare_expected(execution, "COMPLETE_SINGLE_NO_SET")
    assert report["status"] == "MISMATCH"
    assert report["actual"]["error_code"] == "INVALID_EVIDENCE_INDEX"
