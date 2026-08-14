from __future__ import annotations

from vesta_pids_nv1_matched_comparison import (
    BLOCK_GATE,
    blocker_replay,
    comparison_corpus_manifest,
    gt_accounting_contract,
    matched_surface,
    metric_budget_contract,
)


def test_phase0_has_no_jointly_executable_corpus() -> None:
    manifest = comparison_corpus_manifest()
    assert manifest["n_candidate_corpora_censused"] == 2
    assert manifest["n_comparison_units_registered"] == 0
    assert manifest["phase0_executable_corpus_complete"] is False
    assert manifest["status"] == BLOCK_GATE


def test_synthetic_candidate_cannot_redefine_track_n() -> None:
    rows = {row["candidate_id"]: row for row in comparison_corpus_manifest()["candidate_corpora"]}
    synthetic = rows["CANDIDATE_SYNTHETIC_OP3_J01_J20"]
    assert synthetic["track_o_compatible"] is True
    assert synthetic["track_n_official_compatible"] is False
    assert synthetic["disposition"] == "REJECTED_PRE_RUN_NOT_JOINTLY_COMPATIBLE"


def test_cadets_candidate_lacks_track_o_protocol() -> None:
    rows = {row["candidate_id"]: row for row in comparison_corpus_manifest()["candidate_corpora"]}
    cadets = rows["CANDIDATE_NATURAL_CADETS_E3"]
    assert cadets["track_n_official_compatible"] is True
    assert cadets["track_o_compatible"] is False
    assert cadets["track_n_environment_ready"] is False


def test_no_favorable_subset() -> None:
    manifest = comparison_corpus_manifest()
    assert manifest["silent_favorable_subset"] is False
    assert manifest["registered_units"] == []


def test_surface_preserves_official_track_n_and_op1_parity() -> None:
    surface = matched_surface()
    assert surface["track_n_gt_stripping_patch"] == "FORBIDDEN"
    assert surface["track_o_op1_gt_availability"]["n_items"] == 5
    assert surface["availability_equality_required"] is True
    assert surface["availability_equality_demonstrable_on_registered_units"] is False


def test_metric_contract_never_imputes_blocker_as_zero() -> None:
    contract = metric_budget_contract()
    assert "never a zero score" in contract["abstention_rule"]
    assert contract["paired_metrics_computable"] is False
    assert contract["instantiated_budgets"] == []


def test_gt_availability_and_consumption_are_distinct() -> None:
    contract = gt_accounting_contract()
    assert contract["availability_and_consumption_are_distinct"] is True
    assert contract["zero_consumption_count_due_to_no_runtime_is_not_nonuse_evidence"] is True
    assert len(contract["op1_item_domain"]) == 5


def test_static_blocker_replay_is_deterministic() -> None:
    left = blocker_replay()
    right = blocker_replay()
    assert left == right
    assert left["status"] == "BLOCKER_REPLAY_MATCH"
    assert left["track_n_runtime_replays"] == 0
    assert left["track_o_runtime_replays"] == 0
