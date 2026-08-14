from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t_r1.integrated_pipeline import preflight_registered_fixtures
from vesta_pids_hi4f_t_r1.stage_ledger import blocked_stage_ledger


def test_registered_fixture_preflight_blocks_without_partial_execution() -> None:
    result = preflight_registered_fixtures(ROOT)
    assert result["registered"] == 20
    assert result["executable"] == 1
    assert result["ambiguous"] == 19
    assert result["execution_started"] is False
    assert result["gate"] == "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS"


def test_preflight_replay_is_deterministic() -> None:
    assert preflight_registered_fixtures(ROOT) == preflight_registered_fixtures(ROOT)


def test_blocked_ledger_preserves_stage_order() -> None:
    ledger = blocked_stage_ledger()
    assert [row["stage"] for row in ledger] == [f"R{i}" for i in range(16)]
    assert ledger[4]["status"] == "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS"
    assert all(row["status"] == "NOT_EXECUTED" for row in ledger[5:])


def test_no_downstream_auto_authorization() -> None:
    result = preflight_registered_fixtures(ROOT)
    assert result["natural_input_readiness_requestable"] is False
    assert result["natural_input_readiness_authorized"] is False

