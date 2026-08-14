from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_c1.operation_vocabulary import validate_canonical_vocabulary
from vesta_pids_hi4f_c1.result_types import AlignmentError


CANONICAL = ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"]


def test_exact_canonical_vocabulary_passes() -> None:
    assert validate_canonical_vocabulary(CANONICAL)["status"] == "MATCH"


def test_vocabulary_drift_fails() -> None:
    with pytest.raises(AlignmentError, match="CANONICAL_OPERATION_UNAVAILABLE"):
        validate_canonical_vocabulary(CANONICAL[:-1])


def test_unknown_canonical_operation_fails() -> None:
    with pytest.raises(AlignmentError, match="CANONICAL_OPERATION_UNAVAILABLE"):
        validate_canonical_vocabulary([*CANONICAL, "COMPILE_ATTACK_PATHS"])
