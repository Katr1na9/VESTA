import pytest

from vesta_pids_hi4f_fx1_r1.authority_composition import compose_special_action


def test_t09_posthoc_label_is_required():
    with pytest.raises(ValueError):
        compose_special_action("J16_ht2_batch_rejection", authority_class="HISTORICAL_INTENT")


@pytest.mark.parametrize("fixture_id", [f"J{i:02d}_x" for i in list(range(2, 16)) + [18, 19, 20]])
def test_t10_t11_a1_scope_rejected(fixture_id):
    with pytest.raises(ValueError):
        compose_special_action(fixture_id)


def test_t12_t17_j16_exact():
    value = compose_special_action("J16_ht2_batch_rejection")
    assert value["stage"] == "HT2_BOUNDARY_PRE_INVOCATION"
    assert value["target"] == "$.requested_operations"
    assert value["mutation"] == {"op": "append", "value": "COMPILE_ATTACK_PATHS"}
    assert value["canonical_source_mutated_in_place"] is False
    assert value["test_object_class"] != value["source_object_class"]


def test_t13_t22_j17_exact():
    value = compose_special_action("J17_unknown_boundary_field")
    assert value["stage"] == "HT2_BOUNDARY_PRE_INVOCATION"
    assert value["target"] == "$.fx1_unknown_boundary_field"
    assert value["value"] == "SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1"
    assert value["canonical_source_mutated_in_place"] is False

