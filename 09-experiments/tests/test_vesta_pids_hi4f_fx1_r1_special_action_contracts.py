import copy

import pytest

from vesta_pids_hi4f_fx1_r1.action_contract_builder import build_j18_action, build_permutation_contract, build_j20_traceability
from vesta_pids_hi4f_fx1_r1.authority_composition import compose_special_action
from vesta_pids_hi4f_fx1_r1.fixture_materializer import build_raw_input


@pytest.mark.parametrize("fixture_id,forbidden", [
    ("J16_ht2_batch_rejection", "COMPILE_ATTACK_PATHS"),
    ("J17_unknown_boundary_field", "fx1_unknown_boundary_field"),
])
def test_t14_t15_special_payload_not_in_raw_input(fixture_id, forbidden):
    assert forbidden not in str(build_raw_input(fixture_id))


def test_t16_t20_exact_a1_actions():
    assert compose_special_action("J16_ht2_batch_rejection")["stage"] == "HT2_BOUNDARY_PRE_INVOCATION"
    assert compose_special_action("J17_unknown_boundary_field")["value"] == "SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1"


def test_t50_t51_j18_action_separate():
    raw = build_raw_input("J18_post_ht2_mutation_rejected")
    action = build_j18_action()
    assert "mutation" not in str(raw).lower()
    assert action["stage"] == "POST_HT2"
    assert action["target"] == "$.compiled"


def test_t52_t53_j19_permutation_only():
    a = build_raw_input("J19_permuted_order")
    b = copy.deepcopy(a)
    b["evidence_graph"]["nodes"] = list(reversed(b["evidence_graph"]["nodes"]))
    report = build_permutation_contract(a, b)
    assert report["PERMUTATION_ONLY_DIFFERENCE"] is True


def test_t54_t55_j20_traceability():
    report = build_j20_traceability()
    assert report["N_UNREGISTERED_J20_CATEGORIES"] == 0
    assert all(row["historical_path"] for row in report["rows"])

