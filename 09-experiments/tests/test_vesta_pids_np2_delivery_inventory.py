from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_np2_delivery_inventory.py"
SPEC = importlib.util.spec_from_file_location("np2_inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def test_inventory_excludes_self_and_sorts(tmp_path: Path) -> None:
    (tmp_path / "z.json").write_bytes(b"z")
    (tmp_path / "a.json").write_bytes(b"a")
    (tmp_path / "sha256sums.json").write_bytes(b"self")
    value = MODULE.build_inventory(tmp_path, list(tmp_path.iterdir()))
    assert [row["path"] for row in value["files"]] == ["a.json", "z.json"]
    assert value["files"][0]["sha256"] == hashlib.sha256(b"a").hexdigest()
    assert value["self_excluded"] is True
