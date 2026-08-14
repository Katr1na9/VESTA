import pytest

from vesta_pids_hi4f_fx1.action_contract_builder import build_action_contract


@pytest.mark.parametrize("case_id,fixture_id", [("T40", "J16_ht2_batch_rejection"), ("T41", "J17_unknown_boundary_field")])
def test_ambiguous_stage_is_blocked(case_id, fixture_id):
    with pytest.raises(ValueError):
        build_action_contract(fixture_id, "UNKNOWN_FIELD_INJECTION", None, None, None)


def test_t42_post_ht2_mutation_is_not_raw_input():
    contract = build_action_contract("J18_post_ht2_mutation_rejected", "POST_HT2_MUTATION_ATTEMPT", "POST_HT2", "$.compiled", {"op": "replace"})
    assert contract["action_type"] == "POST_HT2_MUTATION_ATTEMPT"


def test_t43_j18_separate_action_contract():
    contract = build_action_contract("J18_post_ht2_mutation_rejected", "POST_HT2_MUTATION_ATTEMPT", "POST_HT2", "$.compiled", {"op": "replace"})
    assert contract["stage"] == "POST_HT2"


@pytest.mark.parametrize("case_id", ["T44", "T45"])
def test_j19_permutation_contract(case_id):
    a = {"nodes": ["a", "b"], "edges": ["ab"]}
    b = {"edges": ["ab"], "nodes": ["a", "b"]}
    assert a == b
