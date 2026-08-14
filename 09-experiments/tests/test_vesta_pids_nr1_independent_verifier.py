from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_NR1_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_RESOURCE_REAFFIRMATION_CONTRACT_v0.1"
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_nr1_independent_verifier.py"
SPEC = importlib.util.spec_from_file_location("nr1_verifier", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def test_actual_result_matches() -> None:
    report = MODULE.verify(RESULT)
    assert report["status"] == "MATCH"
    assert report["n_mismatch"] == 0


def copy_result(tmp_path: Path) -> Path:
    for path in RESULT.rglob("*"):
        if path.is_file():
            target = tmp_path / path.relative_to(RESULT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    return tmp_path


def test_tampered_contract_fails(tmp_path: Path) -> None:
    root = copy_result(tmp_path)
    path = root / "resource_reaffirmation_contract_v0.2.json"
    value = json.loads(path.read_text())
    value["required_delta_upper_bytes_inclusive"] += 1
    path.write_text(json.dumps(value))
    assert MODULE.verify(root)["status"] == "MISMATCH"


def test_runtime_artifact_fails(tmp_path: Path) -> None:
    root = copy_result(tmp_path)
    (root / "track_n_arm").mkdir()
    assert MODULE.verify(root)["status"] == "MISMATCH"


def test_reused_boot_id_fails(tmp_path: Path) -> None:
    root = copy_result(tmp_path)
    table_path = root / "memtotal_vs_requested_probe_table.json"
    table = json.loads(table_path.read_text())
    table["rows"][1]["boot_id"] = table["rows"][0]["boot_id"]
    table_path.write_text(json.dumps(table))
    assert MODULE.verify(root)["status"] == "MISMATCH"
