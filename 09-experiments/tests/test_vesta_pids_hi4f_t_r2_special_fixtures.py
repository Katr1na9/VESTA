from vesta_pids_hi4f_t_r2.special_action_runner import run_special_action


def test_j16_mutant_is_distinct_and_rejected(sample_canonical_request, sample_j16_contract):
    report = run_special_action("J16_ht2_batch_rejection", sample_canonical_request, sample_j16_contract)
    assert report["canonical_source_mutated"] is False
    assert report["mutant_distinct"] is True
    assert report["ht2_execution"]["error_code"] == "INVALID_REQUESTED_OPERATIONS"


def test_j17_unknown_field_is_not_silently_dropped(sample_canonical_request, sample_j17_contract):
    report = run_special_action("J17_unknown_boundary_field", sample_canonical_request, sample_j17_contract)
    assert report["canonical_source_mutated"] is False
    assert report["ht2_execution"]["error_code"] == "REJECT_UNKNOWN_INPUT_FIELD"


def test_j18_post_ht2_mutation_is_detected_and_prevented(sample_ht2_output, sample_j18_contract):
    report = run_special_action("J18_post_ht2_mutation_rejected", sample_ht2_output, sample_j18_contract)
    assert report["mutation_attempt_executed"] is True
    assert report["mutation_attempt_detected"] is True
    assert report["mutation_succeeded"] is False

