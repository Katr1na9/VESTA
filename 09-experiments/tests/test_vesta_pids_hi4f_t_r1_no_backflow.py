from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t_r1.no_backflow_verifier import compare_protected_state
from vesta_pids_hi4f_t_r1.result_types import R1ContractError


def test_equal_protected_state_has_no_backflow() -> None:
    assert compare_protected_state({"raw_hypotheses": []}, {"raw_hypotheses": []})["ht2_backflow_detected"] is False


def test_mutated_protected_state_fails() -> None:
    with pytest.raises(R1ContractError, match="HT2_BACKFLOW"):
        compare_protected_state({"raw_hypotheses": []}, {"raw_hypotheses": [1]})

