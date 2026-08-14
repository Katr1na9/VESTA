import pytest

from vesta_pids_hi4f_fx1_r1.fixture_materializer import materialize_fixture
from vesta_pids_hi4f_fx1_r1.static_input_validator import validate_static_input
from vesta_pids_hi4f_fx1_r1_test_support import FIXTURE_IDS, minimal_recipe


@pytest.mark.parametrize("fixture_id", FIXTURE_IDS)
def test_t32_t49_and_t51_t59_all_fixture_intents_materialize(fixture_id):
    contract = {"fixture_id": fixture_id, "expected": "REGISTERED_EXTERNAL_ONLY"}
    recipe = minimal_recipe(fixture_id)
    if fixture_id.startswith(("J16_", "J17_")):
        recipe["A1_authority_reference"] = "2a82582c02e76d7a756e2e43a9039add63a862010939908bec735386fee2da3b"
    out = materialize_fixture(
        contract,
        materialization_recipe=recipe,
        frozen_contract_bundle={"authority_profile": "UNKNOWN"},
        field_authority_registry={},
        synthetic_namespace_contract={},
        placeholder_registry={},
        owner_authority={} if fixture_id.startswith(("J16_", "J17_")) else None,
    )
    assert out["materialization_status"] == "MATERIALIZED"
    assert validate_static_input(out["executable_raw_input"])["status"] == "VALID"


def test_t57_bundle_requires_all_19():
    from vesta_pids_hi4f_fx1_r1.fixture_materializer import materialize_fixture_bundle
    assert materialize_fixture_bundle([], materialization_contract_bundle={})["bundle_status"] == "NOT_FROZEN"

