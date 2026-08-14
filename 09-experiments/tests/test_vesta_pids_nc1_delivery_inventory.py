from __future__ import annotations

import hashlib
from pathlib import Path

from vesta_pids_nc1_delivery_inventory import build_inventory


def test_nc1_inventory_excludes_self_and_hashes_sorted_files(tmp_path: Path) -> None:
    (tmp_path / "z.json").write_bytes(b"z")
    (tmp_path / "a.json").write_bytes(b"a")
    (tmp_path / "sha256sums.json").write_bytes(b"self")

    value = build_inventory(tmp_path, list(tmp_path.iterdir()))

    assert value["schema_version"] == "vesta-pids-nc1-sha256-inventory-v0.1"
    assert [row["path"] for row in value["files"]] == ["a.json", "z.json"]
    assert value["files"][0]["sha256"] == hashlib.sha256(b"a").hexdigest()
    assert value["self_excluded"] is True
