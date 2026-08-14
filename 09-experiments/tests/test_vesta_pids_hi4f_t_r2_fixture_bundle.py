from pathlib import Path

import pytest

from vesta_pids_hi4f_t_r2.fixture_bundle_validator import validate_fixture_bundle
from vesta_pids_hi4f_t_r2.frozen_fixture_loader import load_frozen_bundle
from vesta_pids_hi4f_t_r2.result_types import R2ContractError


ROOT = Path(__file__).resolve().parents[2]


def test_bundle_has_20_semantic_fixtures_and_21_variants():
    bundle = load_frozen_bundle(ROOT)
    assert len(bundle["fixtures"]) == 20
    assert len(bundle["variants"]) == 21


def test_bundle_matches_frozen_manifest():
    assert validate_fixture_bundle(ROOT)["status"] == "MATCH"


def test_favorable_subset_rejected():
    bundle = load_frozen_bundle(ROOT)
    with pytest.raises(R2ContractError, match="FAIL_FAVORABLE_SUBSET_SELECTION"):
        load_frozen_bundle(ROOT, selected_fixture_ids=[bundle["fixtures"][0]["fixture_id"]])

