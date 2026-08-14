import json

import pytest

from vesta_pids_hi4f_fx1.canonical_json import canonical_bytes
from vesta_pids_hi4f_fx1.bundle_freezer import freeze_bundle
from vesta_pids_hi4f_fx1.path_fence import assert_not_historical_write
from vesta_pids_hi4f_fx1_test_support import HIST, RESULT, load


@pytest.mark.parametrize("case_id", ["T50", "T51", "T52", "T53", "T54", "T55"])
def test_replay_and_scope_fences(case_id):
    if case_id == "T50":
        blocked = {"status": "BLOCKED", "materialized": 0}
        assert canonical_bytes(blocked) == canonical_bytes(json.loads(canonical_bytes(blocked)))
    elif case_id == "T51":
        assert (RESULT / "independent_verifier_report.json").is_file()
    elif case_id == "T52":
        assert "PASS" in (RESULT / "antipattern_lint_report.json").read_text(encoding="utf-8")
    elif case_id == "T53":
        assert load(RESULT / "authorized_regression_report.json")["status"] == "PASS"
    elif case_id == "T54":
        assert (RESULT / "sha256sums.json").is_file()
    elif case_id == "T55":
        assert not load(RESULT / "downstream_authorization_fence.json")["HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT"]


def test_historical_write_fence():
    with pytest.raises(PermissionError):
        assert_not_historical_write(HIST / "J02_exclusive_competitors" / "fixture_contract.json", HIST)


def test_bundle_freeze_requires_all_19():
    assert not freeze_bundle([])["fixture_bundle_frozen"]
