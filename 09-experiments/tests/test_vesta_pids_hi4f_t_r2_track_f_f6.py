from copy import deepcopy

from vesta_pids_hi4f_t_r2.canonical_json import canonical_sha256
from vesta_pids_hi4f_t_r2.f6_sealer import seal_original_f6
from vesta_pids_hi4f_t_r2.track_f_runner import run_track_f


def test_track_f_executes_f0_f6_and_seals_original_f6(sample_fixture_spec):
    result = run_track_f(sample_fixture_spec)
    seal = seal_original_f6(result)
    assert result["stage_status"]["F6_INPUT_PREPARATION"] == "HT2_INPUT_PREPARED_RUNTIME_NOT_INVOKED"
    assert seal["sealed"] is True
    assert seal["sha256"] == canonical_sha256(result["ht2_batch_input"])


def test_track_f_input_is_not_mutated(sample_fixture_spec):
    before = deepcopy(sample_fixture_spec["fixture_input"])
    run_track_f(sample_fixture_spec)
    assert sample_fixture_spec["fixture_input"] == before

