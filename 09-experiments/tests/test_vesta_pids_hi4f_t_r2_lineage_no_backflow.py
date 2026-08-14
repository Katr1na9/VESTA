from copy import deepcopy

from vesta_pids_hi4f_t_r2.lineage_builder import build_lineage
from vesta_pids_hi4f_t_r2.no_backflow_validator import validate_no_backflow


def test_raw_to_compiled_lineage_is_recomputable(sample_fixture_execution):
    lineage = build_lineage(sample_fixture_execution)
    assert lineage["status"] == "COMPLETE"
    assert lineage["fuzzy_identity_resolution"] is False


def test_no_backflow_detects_no_upstream_mutation(sample_fixture_execution):
    before = deepcopy(sample_fixture_execution["snapshots"]["before"])
    after = deepcopy(sample_fixture_execution["snapshots"]["after"])
    assert validate_no_backflow(before, after)["status"] == "PASS"

