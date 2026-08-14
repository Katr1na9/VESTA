from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t_r1.c1_alignment_adapter import assert_c1_mandatory, classify_fixture_readiness
from vesta_pids_hi4f_t_r1.constants import BLOCKED_EXPECTATION_AMBIGUOUS
from vesta_pids_hi4f_t_r1.result_types import R1ContractError


def test_direct_legacy_to_ht2_bypass_fails() -> None:
    with pytest.raises(R1ContractError, match="C1_ALIGNMENT_BYPASS"):
        assert_c1_mandatory(False)


def test_contract_only_fixture_is_not_silently_materialized(tmp_path: Path) -> None:
    path = tmp_path / "fixture_contract.json"
    path.write_text('{"fixture_id":"J02","expected":"X"}', encoding="utf-8")
    result = classify_fixture_readiness(path)
    assert result["status"] == BLOCKED_EXPECTATION_AMBIGUOUS
    assert result["executable"] is False
    assert result["materialization_attempted"] is False


def test_unknown_operation_policy_is_exact_only() -> None:
    from vesta_pids_hi4f_t_r1.constants import LEGACY_MAPPING

    assert set(LEGACY_MAPPING) == {"COMPILE_INVESTIGATION_SLOTS", "COMPILE_TRACE_HYPOTHESES"}

