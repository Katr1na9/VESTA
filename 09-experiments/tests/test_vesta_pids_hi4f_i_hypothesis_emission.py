from __future__ import annotations

import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from vesta_pids_hi4f_i import run_track_f_core
from vesta_pids_hi4f_i_test_support import synthetic_input


def charter_bundle():
    return {"ht1_semantics_manifest_hash": "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304", "question_registry": {"question_types": ["ENTRY_ORIGIN", "PARENT_PROVENANCE", "ARTIFACT_CREATOR", "EXECUTION_ACTOR", "CAUSAL_ROUTE", "IMPACT_CAUSE", "OTHER_DECLARED"]}, "authority_registry": {}, "hi4f_charter_hash": "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af"}


def test_t30_selected_subgraph_is_sealed_before_hypotheses():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert out["selected_subgraph"]["sealed"] is True
    assert out["stage_ledger"]["F4"]["completed_before"] == "F5"


def test_t31_selected_subgraph_is_not_collapsed_into_hypothesis():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert out["raw_hypotheses"][0]["selected_subgraph_ref"] == out["selected_subgraph"]["selected_subgraph_id"]
    assert "selected_nodes" not in out["raw_hypotheses"][0]


def test_t32_t33_missing_claims_remain_explicit_in_partial_candidate():
    value = synthetic_input()
    value["mechanism_configuration"]["max_depth"] = 1
    out = run_track_f_core(value, charter_bundle=charter_bundle())
    assert out["raw_hypotheses"][0]["status"] == "RAW_PARTIAL_CANDIDATE_EMITTED"
    assert out["raw_hypotheses"][0]["explicit_missing_fields"]


def test_t34_no_witness_emits_no_empty_candidate():
    value = synthetic_input()
    value["evidence_graph"]["edges"] = []
    value["evidence_graph"]["events"] = []
    out = run_track_f_core(value, charter_bundle=charter_bundle())
    assert out["raw_hypotheses"] == []
    assert out["non_emission_records"][0]["status"] == "NOT_EMITTED_NO_MINIMUM_WITNESS"


def test_i20_one_subgraph_can_support_multiple_hypotheses():
    value = synthetic_input()
    value["detector_artifacts"]["frozen_seeds"][0]["question_types"] = ["CAUSAL_ROUTE", "ENTRY_ORIGIN"]
    out = run_track_f_core(value, charter_bundle=charter_bundle())
    assert len(out["raw_hypotheses"]) == 2
    assert len({h["selected_subgraph_ref"] for h in out["raw_hypotheses"]}) == 1


def test_i21_missing_authority_is_unknown_not_exclusive():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert out["raw_slots"][0]["answer_cardinality"] == "UNKNOWN"
