from __future__ import annotations

from pathlib import Path

from vesta_pids_ne1_environment_readiness import (
    stack_census,
    target_identity,
    wsl_identity,
)


REPO = Path(__file__).resolve().parents[2]


def test_wsl_target_is_not_instantiated() -> None:
    identity = wsl_identity()
    assert identity["distributions"] == []
    assert identity["status"] == "NO_INSTALLED_DISTRIBUTION"


def test_target_is_frozen_without_environment_shopping() -> None:
    target = target_identity(REPO)
    assert target["selection_frozen_before_requirement_probes"] is True
    assert target["selection_rule"] == "EXISTING_DEFAULT_WSL_ONLY_NO_FALLBACK_OR_ENVIRONMENT_SHOPPING"
    assert target["selected_distribution"] is None


def test_all_hard_requirements_are_censused_and_fail_closed() -> None:
    census = stack_census(REPO)
    assert census["n_requirements"] == 11
    assert census["n_pass"] == 0
    assert census["n_fail"] == 11
    assert census["all_hard_requirements_pass"] is False


def test_host_assets_do_not_satisfy_uninstantiated_target() -> None:
    census = stack_census(REPO)
    assert all(row["host_reachable"] for row in census["host_only_asset_observations"])
    assert all(row["target_reachable"] is False for row in census["host_only_asset_observations"])
    assert census["host_observations_not_accepted_as_target_satisfaction"] is True


def test_missing_component_list_is_complete_and_deterministic() -> None:
    left = stack_census(REPO)["missing_components"]
    right = stack_census(REPO)["missing_components"]
    assert left == right
    assert left == ["OS", "PYTHON", "JAVA", "POSTGRESQL", "CUDA", "PYTORCH",
                    "TORCH_GEOMETRIC", "GENSIM", "SEED_POLICY", "CADETS_E3_ASSETS", "A6_CHECKPOINT"]
