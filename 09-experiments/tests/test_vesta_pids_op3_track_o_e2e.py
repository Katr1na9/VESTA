from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from vesta_pids_op3.pipeline import (
    OP2_STACK_DIGEST,
    TRACK_O,
    OP3ContractError,
    run_track_o_fixture,
)
from vesta_pids_op3_build_delivery import fixture_specs


ROOT = Path(__file__).resolve().parents[2]
J01 = (
    ROOT
    / "09-experiments/fixtures"
    / "VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1"
    / "J01_complete_single"
    / "fixture.json"
)
HT1 = (
    ROOT
    / "09-experiments/results"
    / "VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"
)


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def question_registry() -> dict:
    return load(HT1 / "investigation_question_type_registry.json")


@pytest.fixture(scope="module")
def ht1_manifest() -> dict:
    return load(HT1 / "sha256sums.json")


def run_j01(question_registry: dict, ht1_manifest: dict) -> dict:
    return run_track_o_fixture(
        load(J01),
        authority_profile="EXCLUSIVE_CAUSAL_ROUTE",
        question_registry=question_registry,
        ht1_semantics_manifest=ht1_manifest,
    )


def test_j01_real_ht2_accepts_op2_index(question_registry: dict, ht1_manifest: dict) -> None:
    result = run_j01(question_registry, ht1_manifest)
    assert result["ht2"]["invocation_status"] == "ACCEPT"
    assert result["ht2"]["error_code"] is None
    assert result["op2_materializer"]["stack_digest"] == OP2_STACK_DIGEST
    assert result["op2_materializer"]["fields_from_op1_gt_items"] == 0


def test_track_o_identity_and_zero_gt_consumption(question_registry: dict, ht1_manifest: dict) -> None:
    result = run_j01(question_registry, ht1_manifest)
    assert result["system_id"] == TRACK_O
    assert result["op1_gt_items_consumed"] == []
    assert result["gt_privilege_effect"] == "NOT_OBSERVED"
    hypotheses = result["stage_outputs"]["O6_RAW_HYPOTHESES"]
    assert hypotheses
    assert {row["generator_system_id"] for row in hypotheses} == {TRACK_O}
    assert all(row["visibility_provenance"]["op1_gt_items_consumed"] == [] for row in hypotheses)


def test_j01_is_deterministic(question_registry: dict, ht1_manifest: dict) -> None:
    left = run_j01(question_registry, ht1_manifest)
    right = run_j01(question_registry, ht1_manifest)
    assert left == right


def test_c1_alignment_is_payload_invariant(question_registry: dict, ht1_manifest: dict) -> None:
    result = run_j01(question_registry, ht1_manifest)
    assert result["c1_alignment"]["status"] == "ALIGNMENT_APPLIED"
    assert result["c1_alignment"]["payload_invariance_status"] == "PASS"


def test_fixture_source_not_mutated(question_registry: dict, ht1_manifest: dict) -> None:
    source = load(J01)
    before = deepcopy(source)
    run_track_o_fixture(
        source,
        authority_profile="EXCLUSIVE_CAUSAL_ROUTE",
        question_registry=question_registry,
        ht1_semantics_manifest=ht1_manifest,
    )
    assert source == before


def test_full_registry_has_20_fixtures_and_21_variants() -> None:
    specs = fixture_specs(ROOT)
    assert len(specs) == 21
    assert len({row["fixture_id"] for row in specs}) == 20
    assert {row["variant_id"] for row in specs} >= {"J01", "J19-A", "J19-B", "J20"}


def test_all_registered_variants_accept_baseline(question_registry: dict, ht1_manifest: dict) -> None:
    for spec in fixture_specs(ROOT):
        result = run_track_o_fixture(
            load(ROOT / spec["path"]),
            authority_profile=spec["authority_profile"],
            question_registry=question_registry,
            ht1_semantics_manifest=ht1_manifest,
        )
        assert result["ht2"]["invocation_status"] == "ACCEPT", spec["variant_id"]


def test_j19_permutation_has_same_semantic_output(question_registry: dict, ht1_manifest: dict) -> None:
    specs = {row["variant_id"]: row for row in fixture_specs(ROOT)}
    outputs = []
    for variant in ("J19-A", "J19-B"):
        spec = specs[variant]
        result = run_track_o_fixture(
            load(ROOT / spec["path"]),
            authority_profile=spec["authority_profile"],
            question_registry=question_registry,
            ht1_semantics_manifest=ht1_manifest,
        )
        outputs.append(result["ht2"]["output"])
    assert outputs[0] == outputs[1]


@pytest.mark.parametrize(
    ("mutation", "code"),
    [
        (lambda value: value["input_provenance"].__setitem__("natural_data", True), "FORBIDDEN_INPUT_PROVENANCE"),
        (lambda value: value["input_provenance"].__setitem__("ground_truth", True), "FORBIDDEN_INPUT_PROVENANCE"),
        (lambda value: value["visibility_contract"].__setitem__("ground_truth_visible", True), "INVALID_SHARED_VISIBILITY"),
        (lambda value: value.__setitem__("expected_result", {}), "UNKNOWN_SHARED_INPUT_FIELD"),
    ],
)
def test_forbidden_policy_inputs_fail_closed(
    mutation, code: str, question_registry: dict, ht1_manifest: dict
) -> None:
    source = load(J01)
    mutation(source)
    with pytest.raises(OP3ContractError) as exc:
        run_track_o_fixture(
            source,
            authority_profile="EXCLUSIVE_CAUSAL_ROUTE",
            question_registry=question_registry,
            ht1_semantics_manifest=ht1_manifest,
        )
    assert exc.value.code == code


def test_source_fixture_identity_must_be_registered(question_registry: dict, ht1_manifest: dict) -> None:
    source = load(J01)
    source["system_id"] = "UNREGISTERED"
    with pytest.raises(OP3ContractError) as exc:
        run_track_o_fixture(
            source,
            authority_profile="EXCLUSIVE_CAUSAL_ROUTE",
            question_registry=question_registry,
            ht1_semantics_manifest=ht1_manifest,
        )
    assert exc.value.code == "UNREGISTERED_SOURCE_FIXTURE_SYSTEM"
