from vesta_pids_hi4f_t_r2.fixture_f7_builder import build_fixture_f7
from vesta_pids_hi4f_t_r2.replay_comparator import compare_runs


def test_f7_candidate_requires_expected_lineage_and_no_backflow(sample_fixture_execution):
    record = build_fixture_f7(sample_fixture_execution)
    assert record["fixture_pass"] is True


def test_replay_is_byte_exact_for_identical_scientific_runs(sample_run_manifest):
    assert compare_runs(sample_run_manifest, sample_run_manifest)["status"] == "BYTE_EXACT_MATCH"

