from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from vesta_pids_hi4f_i import prepare_ht2_batch_input, run_track_f_core
from vesta_pids_hi4f_i.error_codes import ContractError
from vesta_pids_hi4f_i_test_support import HT2_STACK_HASH, synthetic_input
from test_vesta_pids_hi4f_i_hypothesis_emission import charter_bundle


def test_t36_ht2_field_accounting_is_100_percent():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert out["field_accounting"]["track_f_to_ht2_fields_accounted_pct"] == 100
    assert out["field_accounting"]["silent_field_drops"] == 0


def test_t37_ht2_preparation_has_no_silent_defaults():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert out["field_accounting"]["silent_defaults"] == 0


def test_t38_t40_ht2_runtime_outputs_are_absent():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert not ({"compiled_hypotheses", "pairwise_relations", "competition_sets"} & set(out))
    assert out["stage_status"]["F6_INPUT_PREPARATION"] == "HT2_INPUT_PREPARED_RUNTIME_NOT_INVOKED"


def test_t03_stack_manifest_mismatch_fails_closed():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    with pytest.raises(ContractError, match="HT2_STACK_MANIFEST_MISMATCH"):
        prepare_ht2_batch_input(out["raw_slots"], out["raw_hypotheses"], out["ht2_batch_input"]["evidence_indexes"], ht2_raw_input_contract={"required_top_level_fields": list(out["ht2_batch_input"])}, ht2_field_mapping_registry={"rows": []}, ht2_stack_manifest_hash="wrong")


def test_ht2_batch_top_level_contract_is_exact():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert set(out["ht2_batch_input"]) == {"batch_id", "contract_version", "ht1_semantics_manifest_hash", "question_registry", "authority_registry", "visibility_contract", "evidence_indexes", "raw_slots", "raw_hypotheses", "requested_operations", "input_provenance"}
    assert out["ht2_batch_input"]["input_provenance"]["natural_data"] is False
