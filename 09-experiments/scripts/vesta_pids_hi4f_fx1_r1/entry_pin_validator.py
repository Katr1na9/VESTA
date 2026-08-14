from __future__ import annotations

import json
from pathlib import Path

from .canonical_json import file_sha256


def validate_pin(path: str | Path, expected_sha256: str) -> dict:
    actual = file_sha256(path)
    if actual != expected_sha256:
        raise ValueError(f"pin mismatch: {path}: {actual} != {expected_sha256}")
    return {"path": str(path).replace("\\", "/"), "expected_sha256": expected_sha256, "actual_sha256": actual, "status": "MATCH"}


def validate_inventory(root: str | Path, inventory_path: str | Path, expected_count: int) -> dict:
    root = Path(root)
    data = json.loads(Path(inventory_path).read_text(encoding="utf-8"))
    rows = data.get("rows", [])
    if data.get("entry_count") != expected_count or len(rows) != expected_count:
        raise ValueError("inventory count mismatch")
    missing, mismatch = [], []
    for row in rows:
        path = root / row["path"]
        if not path.exists():
            missing.append(row["path"])
        elif file_sha256(path) != row["sha256"]:
            mismatch.append(row["path"])
    if missing or mismatch:
        raise ValueError(f"inventory mismatch: missing={missing}, mismatch={mismatch}")
    return {"entry_count": expected_count, "missing": 0, "mismatch": 0, "status": "MATCH"}

