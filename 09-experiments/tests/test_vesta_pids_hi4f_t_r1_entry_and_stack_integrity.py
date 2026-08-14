from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t_r1.pin_validator import validate_file_pin, validate_sha_inventory
from vesta_pids_hi4f_t_r1.result_types import R1ContractError
from vesta_pids_hi4f_t_r1.stack_integrity import compare_stack_snapshots


def test_entry_pin_mismatch_fails_closed(tmp_path: Path) -> None:
    value = tmp_path / "value.json"
    value.write_text("{}", encoding="utf-8")
    with pytest.raises(R1ContractError, match="ENTRY_PIN_MISMATCH"):
        validate_file_pin(value, "0" * 64)


@pytest.mark.parametrize("field", ["rows", "entries"])
def test_sha_inventory_supports_frozen_schema_versions(tmp_path: Path, field: str) -> None:
    target = tmp_path / "target.json"
    target.write_text("{}", encoding="utf-8")
    inventory = tmp_path / "sha256sums.json"
    inventory.write_text(json.dumps({field: [{"path": str(target), "sha256": hashlib.sha256(b"{}").hexdigest()}]}), encoding="utf-8")
    assert validate_sha_inventory(inventory, root=Path("/"), expected_count=1)["status"] == "MATCH"


def test_stack_drift_fails_closed() -> None:
    with pytest.raises(R1ContractError, match="STACK_DRIFT"):
        compare_stack_snapshots({"track_f": "a"}, {"track_f": "b"})

