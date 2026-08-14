from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from vesta_pids_hi4f_i.deferred_evaluator_registry import deferred_evaluator_operations
from vesta_pids_hi4f_i.excluded_subroutine_registry import excluded_subroutine_operations
from vesta_pids_hi4f_i.gt_dependency_dispositions import build_disposition_registry
from vesta_pids_hi4f_i.shared_input_binding import bind_shared_detector_artifacts
from vesta_pids_hi4f_i_test_support import synthetic_input


def test_t17_three_evaluator_operations_are_deferred():
    rows = deferred_evaluator_operations()
    assert [r["dependency_id"] for r in rows] == ["D3", "D5", "D6"]
    assert all(r["execution_status"] == "DEFERRED_NOT_EXECUTED" for r in rows)


def test_t18_five_excluded_subroutines_are_never_executed():
    rows = excluded_subroutine_operations()
    assert [r["dependency_id"] for r in rows] == ["D1", "D2", "D7", "D8", "D9"]
    assert all(r["runtime_executed"] is False for r in rows)


def test_t19_excluded_outputs_are_explicitly_accounted():
    assert all(r["official_output_fields"] and r["track_f_output_consequence"] in {"EXPLICITLY_ABSENT", "NOT_APPLICABLE", "REPLACED_BY_REGISTERED_SHARED_INPUT_BINDING"} for r in excluded_subroutine_operations())


def test_t20_no_observable_derivation_is_introduced():
    registry = build_disposition_registry()
    assert registry["counts"]["OBSERVABLE_DETERMINISTIC_DERIVATION"] == 0


def test_t21_registry_is_exactly_nine_dependencies():
    registry = build_disposition_registry()
    assert len(registry["rows"]) == 9
    assert registry["unregistered"] == []


def test_t16_d4_shared_binding_is_exact_and_no_fallback():
    bound = bind_shared_detector_artifacts(synthetic_input()["detector_artifacts"])
    assert bound["dependency_id"] == "D4"
    assert bound["mapping_status"] == "EXACT"
    assert bound["fallback_used"] is False
