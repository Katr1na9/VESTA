from vesta_pids_hi4f_t_r2.ht2_runner import invoke_ht2


def test_unmutated_canonical_request_rejection_is_sealed_without_repair(sample_canonical_request):
    result = invoke_ht2(sample_canonical_request)
    assert result["invocation_status"] == "REJECTED"
    assert result["error_code"] == "INVALID_EVIDENCE_INDEX"
    assert result["field_path"] == "$.evidence_index.node_ids"
    assert result["repair_attempted"] is False


def test_ht2_does_not_mutate_input(sample_canonical_request):
    from copy import deepcopy

    before = deepcopy(sample_canonical_request)
    invoke_ht2(sample_canonical_request)
    assert sample_canonical_request == before
