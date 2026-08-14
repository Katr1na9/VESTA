from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from vesta_pids_ht2 import compile_investigation_slot  # noqa: E402
from vesta_pids_ht2.question_registry import compile_question_registry  # noqa: E402
from vesta_pids_ht2.result_types import HT2ContractError  # noqa: E402
from vesta_pids_ht2_test_support import authority, copy, question_registry, raw_slot, visibility_contract  # noqa: E402


def compile_slot(value: dict) -> dict:
    return compile_investigation_slot(value, question_registry=question_registry(), visibility_contract=visibility_contract(), authority_registry={})


def test_t04_unknown_input_field_is_not_silently_dropped() -> None:
    value = raw_slot(); value["unexpected"] = 1
    result = compile_slot(value)
    assert result["slot_status"] == "INVALID_SLOT"
    assert any(d["diagnostic_code"] == "UNKNOWN_INPUT_FIELD" for d in result["diagnostics"])
    assert result["field_accounting"]["accounted_pct"] == 100


def test_t05_missing_scope_is_not_defaulted() -> None:
    value = raw_slot(); value.pop("scope_id")
    result = compile_slot(value)
    assert result["slot_status"] == "INCOMPLETE_SLOT_FAIL_CLOSED"
    assert "scope_id" not in result


def test_t06_unknown_question_does_not_map_to_other_declared() -> None:
    value = raw_slot(); value["question_type"] = "UNKNOWN_X"
    result = compile_slot(value)
    assert result["slot_status"] == "INVALID_SLOT"
    assert any(d["diagnostic_code"] == "UNREGISTERED_QUESTION_TYPE" for d in result["diagnostics"])


def test_other_declared_requires_complete_extension() -> None:
    value = raw_slot(question_type="OTHER_DECLARED")
    assert compile_slot(value)["slot_status"] == "INVALID_SLOT"
    value["question_extension"] = {"extension_id": "X", "schema_hash": "abc", "required_fields": ["answer"]}
    assert compile_slot(value)["slot_status"] == "VALID_SLOT"


def test_t07_exclusive_without_authority_fails_closed_unknown() -> None:
    result = compile_slot(raw_slot(with_authority=False))
    assert result["slot_status"] == "INCOMPLETE_SLOT_FAIL_CLOSED"
    assert result["effective_competition_cardinality"] == "UNKNOWN"


def test_t08_ground_truth_evaluator_and_posthoc_authorities_invalid() -> None:
    for authority_type in ("GROUND_TRUTH_LABEL", "EVALUATOR_MATCH", "OBSERVED_RUN_FREQUENCY"):
        value = raw_slot(); value["cardinality_basis"] = authority(authority_type)
        assert compile_slot(value)["slot_status"] == "INVALID_SLOT"


def test_t09_slot_key_forbidden_score_input_fails() -> None:
    value = raw_slot(); value["model_score"] = 0.99
    result = compile_slot(value)
    assert result["slot_status"] == "INVALID_SLOT"


def test_t10_slot_key_is_deterministic_and_id_independent() -> None:
    first = raw_slot(); second = copy(first)
    first["investigation_slot_id"] = "declared-A"; second["investigation_slot_id"] = "declared-B"
    assert compile_slot(first)["slot_key"] == compile_slot(second)["slot_key"]


def test_unknown_cardinality_remains_valid_but_nonexclusive() -> None:
    result = compile_slot(raw_slot(cardinality="UNKNOWN", with_authority=False))
    assert result["slot_status"] == "VALID_SLOT"
    assert result["effective_competition_cardinality"] == "UNKNOWN"


def test_t02_question_registry_semantic_drift_fails() -> None:
    registry = question_registry(); registry["entries"] = registry["entries"][:-1]
    try:
        compile_question_registry(registry)
    except HT2ContractError as exc:
        assert exc.diagnostic_code == "HT1_QUESTION_REGISTRY_DRIFT"
    else:
        raise AssertionError("semantic drift was accepted")
