from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_c1.operation_profile import validate_profile
from vesta_pids_hi4f_c1.result_types import AlignmentError


FULL = {"profile_id": "TRACK_F_HT2_FULL_SYNTHETIC_INTEGRATION_v1", "canonical_operations": ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"]}


def test_full_profile_is_exact() -> None:
    assert validate_profile(FULL)["status"] == "MATCH"


@pytest.mark.parametrize("missing", ["CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"])
def test_full_profile_cannot_masquerade_when_operation_missing(missing: str) -> None:
    value = {**FULL, "canonical_operations": [op for op in FULL["canonical_operations"] if op != missing]}
    with pytest.raises(AlignmentError, match="FULL_INTEGRATION_PROFILE_MISMATCH"):
        validate_profile(value)


def test_unknown_profile_fails() -> None:
    with pytest.raises(AlignmentError, match="UNKNOWN_INTEGRATION_PROFILE"):
        validate_profile({**FULL, "profile_id": "UNKNOWN"})
