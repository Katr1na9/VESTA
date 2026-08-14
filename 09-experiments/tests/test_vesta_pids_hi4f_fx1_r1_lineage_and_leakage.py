import pytest

from vesta_pids_hi4f_fx1_r1.leakage_census import census_runtime_surface
from vesta_pids_hi4f_fx1_r1.lineage_builder import build_lineage
from vesta_pids_hi4f_fx1_r1_test_support import FIXTURE_IDS


@pytest.mark.parametrize("field", [
    "expected_ht2_status", "expected_relation", "expected_competition", "expected_complete",
    "correct_answer", "ground_truth_answer", "desired_result", "target_result", "expected_pass",
])
def test_t29_expected_result_fields_rejected(field):
    assert census_runtime_surface({field: "x"})["expected_result_fields"] == 1


@pytest.mark.parametrize("field", ["ground_truth", "attack_label", "known_attack", "evaluator", "u5_record", "cadets_e3_record"])
def test_t30_t31_contamination_fields_rejected(field):
    assert census_runtime_surface({field: "x"})["contamination_fields"] == 1


@pytest.mark.parametrize("fixture_id", FIXTURE_IDS)
def test_t62_lineage_complete(fixture_id):
    value = build_lineage(fixture_id, "a" * 64, "b" * 64, "c" * 64, "d" * 64, "e" * 64, None)
    assert value["LINEAGE_COMPLETE"] is True

