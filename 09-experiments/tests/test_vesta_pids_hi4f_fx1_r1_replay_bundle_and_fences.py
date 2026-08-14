import pytest

from vesta_pids_hi4f_fx1_r1.bundle_freezer import freeze_bundle
from vesta_pids_hi4f_fx1_r1.canonical_json import canonical_sha256
from vesta_pids_hi4f_fx1_r1.fixture_materializer import build_raw_input
from vesta_pids_hi4f_fx1_r1_test_support import FIXTURE_IDS


def test_t63_partial_bundle_fails():
    with pytest.raises(ValueError):
        freeze_bundle([{"fixture_id": FIXTURE_IDS[0]}])


def test_t64_favorable_subset_fails():
    with pytest.raises(ValueError):
        freeze_bundle([{"fixture_id": x} for x in FIXTURE_IDS[:-1]], favorable_subset=True)


@pytest.mark.parametrize("forbidden", ["TRACK_F", "C1", "HT2", "F7", "F8"])
def test_t65_t69_runtime_fences(forbidden):
    with pytest.raises(ValueError):
        freeze_bundle([{"fixture_id": x} for x in FIXTURE_IDS], runtime_invocations=[forbidden])


def test_t70_byte_exact_materialization():
    assert canonical_sha256(build_raw_input(FIXTURE_IDS[0])) == canonical_sha256(build_raw_input(FIXTURE_IDS[0]))


def test_t76_t78_full_bundle_only_requestable():
    value = freeze_bundle([{"fixture_id": x} for x in FIXTURE_IDS])
    assert value["FIXTURE_BUNDLE_FROZEN"] is True
    assert value["HI4F_T_R2_REQUESTABLE"] is True
    assert value["HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT"] is False
    assert value["TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE"] is False

