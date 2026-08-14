from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t_r1.f7_output_sealer import seal_f7
from vesta_pids_hi4f_t_r1.result_types import R1ContractError


def test_f7_cannot_seal_before_all_gates() -> None:
    with pytest.raises(R1ContractError, match="F7_SEAL_ORDER"):
        seal_f7({}, validations={"fixture_expectations": False, "no_backflow": False})


def test_f7_rejects_ground_truth_surface() -> None:
    with pytest.raises(R1ContractError, match="FORBIDDEN_F7_FIELD"):
        seal_f7({"ground_truth": {}}, validations={"fixture_expectations": True, "no_backflow": True})

