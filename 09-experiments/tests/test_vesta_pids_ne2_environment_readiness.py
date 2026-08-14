from __future__ import annotations

from vesta_pids_ne2_environment_readiness import REQUIRED_COMPONENTS, stack_census


def test_required_component_domain_is_exact() -> None:
    assert REQUIRED_COMPONENTS == ["OS", "PYTHON", "JAVA", "POSTGRESQL", "CUDA", "PYTORCH",
                                   "TORCH_GEOMETRIC", "GENSIM", "SEED_POLICY", "CADETS_E3_ASSETS", "A6_CHECKPOINT"]


def test_phase_b_census_uses_three_state_vocabulary() -> None:
    census = stack_census()
    assert {row["status"] for row in census["rows"]} <= {"PASS", "UNSATISFIED", "NOT_PROBEABLE"}
    assert census["n_unsatisfied"] == 1
    assert census["n_not_probeable"] == 10


def test_unprobed_components_are_not_inflated_to_pass_or_absent() -> None:
    census = stack_census()
    assert census["n_pass"] == 0
    assert census["all_hard_requirements_pass"] is False
    assert census["claim_wording"] == "TARGET_STACK_REQUIREMENTS_UNSATISFIED_OR_NOT_PROBEABLE"


def test_phase_b_never_started() -> None:
    census = stack_census()
    assert census["phase_b_started"] is False
    assert all(row["target_reachable"] is False for row in census["rows"])


def test_census_is_deterministic() -> None:
    assert stack_census() == stack_census()
