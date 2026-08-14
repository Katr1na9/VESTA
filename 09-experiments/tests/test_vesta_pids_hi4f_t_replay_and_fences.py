from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t.path_fence import validate_synthetic_fixture_path
from vesta_pids_hi4f_t.result_types import IntegrationError


def test_natural_and_gt_paths_rejected_before_open(tmp_path: Path) -> None:
    with pytest.raises(IntegrationError, match="FORBIDDEN_PATH"):
        validate_synthetic_fixture_path(tmp_path / "ground_truth" / "x.json", [tmp_path / "fixtures"])


def test_fixture_must_be_in_registered_root(tmp_path: Path) -> None:
    outside = tmp_path / "outside.json"
    with pytest.raises(IntegrationError, match="FIXTURE_PATH_OUTSIDE_REGISTERED_ROOT"):
        validate_synthetic_fixture_path(outside, [tmp_path / "fixtures"])
