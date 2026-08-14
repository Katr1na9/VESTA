from vesta_pids_hi4f_t_r2.fixture_f7_builder import build_fixture_f7


def test_rejected_fixture_without_special_action_builds_no_success_record():
    record = build_fixture_f7(
        {
            "fixture_id": "J01_complete_single",
            "execution_variant_id": "J01",
            "special_action_execution": None,
            "ht2_execution": {
                "invocation_status": "REJECTED",
                "output": None,
                "error_code": "INVALID_EVIDENCE_INDEX",
            },
            "expected_vs_actual": {"status": "MISMATCH"},
            "lineage": {"status": "COMPLETE"},
            "no_backflow": {"status": "PASS"},
        }
    )
    assert record["fixture_pass"] is False
    assert record["special_mutant_sha256"] is None
    assert record["ht2_output_sha256"] is None
    assert record["ht2_rejection_record_sha256"] is not None
