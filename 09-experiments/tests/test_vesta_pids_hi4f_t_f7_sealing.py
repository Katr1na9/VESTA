from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t.f7_output_sealer import seal_f7
from vesta_pids_hi4f_t.result_types import IntegrationError


def test_f7_requires_accepted_ht2_and_no_backflow() -> None:
    with pytest.raises(IntegrationError, match="F7_SEAL_ORDER"):
        seal_f7({}, {"accepted": False}, {"status": "PASS"})
