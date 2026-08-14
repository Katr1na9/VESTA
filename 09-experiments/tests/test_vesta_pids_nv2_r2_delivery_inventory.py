from __future__ import annotations

import hashlib
from pathlib import Path

from vesta_pids_nv2_r2_delivery_inventory import build_inventory


def test_inventory_is_repo_relative_sorted_and_excludes_manifest(tmp_path: Path) -> None:
    first = tmp_path / "b.txt"
    second = tmp_path / "a.txt"
    manifest = tmp_path / "sha256sums.json"
    first.write_bytes(b"b")
    second.write_bytes(b"a")
    manifest.write_bytes(b"self")

    value = build_inventory(tmp_path, [first, second, manifest])

    assert [row["path"] for row in value["files"]] == ["a.txt", "b.txt"]
    assert value["files"][0]["sha256"] == hashlib.sha256(b"a").hexdigest()
    assert value["n_files"] == 2
    assert value["self_excluded"] is True
