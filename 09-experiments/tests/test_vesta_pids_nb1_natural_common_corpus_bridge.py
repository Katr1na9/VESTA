from __future__ import annotations

from vesta_pids_nb1_natural_common_corpus_bridge import (
    adapter_contract,
    environment_census,
    evaluator_contract,
    held_out_protocol,
    output_join_contract,
    unit_registry,
)


def test_track_o_adapter_is_dry_bind_only(repo_root) -> None:
    adapter = adapter_contract(repo_root)
    assert adapter["adapter_status"] == "DRY_BIND_VALIDATED"
    assert adapter["natural_records_parsed"] == 0
    assert adapter["natural_reconstruction_executed"] is False
    assert adapter["earlier_or_extra_gt"] == "FORBIDDEN"


def test_whole_official_test_split_is_one_registered_unit(repo_root) -> None:
    registry = unit_registry(repo_root)
    assert registry["n_registered_units"] == 1
    assert registry["silent_favorable_subset"] is False
    assert registry["registered_units"][0]["member_graph_partitions"] == [
        "graph_6", "graph_11", "graph_12", "graph_13"
    ]


def test_joint_binding_requires_no_track_n_patch(repo_root) -> None:
    unit = unit_registry(repo_root)["registered_units"][0]
    assert unit["track_n_bind"] == "OFFICIAL_PATH_FROZEN"
    assert unit["track_o_bind"] == "DRY_BIND_VALIDATED"
    assert unit["semantic_patch_required_for_binding"] is False


def test_held_out_protocol_is_outcome_blind_and_disjoint() -> None:
    held = held_out_protocol()
    assert held["frozen_before_comparative_runtime"] is True
    assert held["held_out_outputs_observed"] is False
    assert set(held["held_out_partitions"]).isdisjoint(held["development_partitions"])
    assert set(held["held_out_partitions"]).isdisjoint(held["smoke_validation_partitions"])


def test_join_fails_closed_without_imputed_zero() -> None:
    join = output_join_contract()
    assert join["paired_evaluation_requires_both_output_seals"] is True
    assert join["join_failure"] == "ABSTAIN_JOIN_FAILURE"
    assert join["imputed_zeros"] is False


def test_evaluator_is_frozen_but_not_run() -> None:
    evaluator = evaluator_contract()
    assert evaluator["frozen"] is True
    assert evaluator["runtime_invocations"] == 0
    assert evaluator["track_n_gt_stripping"] == "FORBIDDEN"
    assert evaluator["zero_imputation"] == "FORBIDDEN"


def test_environment_gap_keeps_runtime_unrequestable(repo_root) -> None:
    env = environment_census(repo_root)
    assert env["TRACK_N_ENVIRONMENT_READY"] is False
    assert env["remaining_blocker"] == "TRACK_N_ENVIRONMENT_NOT_READY"
    assert env["native_preflight_or_runtime_executed"] is False
