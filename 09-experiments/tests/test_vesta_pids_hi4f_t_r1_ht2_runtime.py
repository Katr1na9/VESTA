from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t_r1.ht2_runtime_adapter import InvocationLedger, invoke_only_after_preflight
from vesta_pids_hi4f_t_r1.result_types import R1ContractError


def test_ht2_not_invoked_when_fixture_set_is_ambiguous() -> None:
    ledger = InvocationLedger()
    with pytest.raises(R1ContractError, match="PREFLIGHT_NOT_PASS"):
        invoke_only_after_preflight({}, {}, preflight_passed=False, ledger=ledger)
    assert ledger.count == 0


def test_ht2_repair_flag_is_never_enabled() -> None:
    ledger = InvocationLedger()
    assert ledger.repair_attempted is False

