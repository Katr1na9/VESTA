from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t.pin_validator import validate_file_pin
from vesta_pids_hi4f_t.result_types import IntegrationError


def test_pin_mismatch_fails_closed(tmp_path: Path) -> None:
    value = tmp_path / "value.json"
    value.write_text("{}", encoding="utf-8")
    with pytest.raises(IntegrationError, match="ENTRY_PIN_MISMATCH"):
        validate_file_pin(value, "0" * 64)


def test_exact_pin_matches(tmp_path: Path) -> None:
    value = tmp_path / "value.json"
    value.write_text("{}", encoding="utf-8")
    assert validate_file_pin(value, hashlib.sha256(b"{}").hexdigest())["status"] == "MATCH"
