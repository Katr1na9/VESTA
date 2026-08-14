from __future__ import annotations

import json
from pathlib import Path

from .canonical_json import file_sha256
from .result_types import R1ContractError


def validate_file_pin(path: Path, expected_sha256: str) -> dict:
    actual = file_sha256(path)
    if actual != expected_sha256:
        raise R1ContractError("ENTRY_PIN_MISMATCH", str(path))
    return {"path": path.as_posix(), "expected_sha256": expected_sha256, "actual_sha256": actual, "status": "MATCH"}


def validate_sha_inventory(path: Path, *, root: Path, expected_count: int) -> dict:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    rows = manifest.get("rows", manifest.get("entries"))
    if not isinstance(rows, list) or len(rows) != expected_count:
        raise R1ContractError("ENTRY_PIN_MISMATCH", f"{path}:COUNT")
    missing: list[str] = []
    mismatch: list[str] = []
    for row in rows:
        candidate = Path(row["path"])
        target = candidate if candidate.is_absolute() else root / candidate
        if not target.is_file():
            missing.append(row["path"])
        elif file_sha256(target) != row["sha256"]:
            mismatch.append(row["path"])
    if missing or mismatch:
        raise R1ContractError("ENTRY_PIN_MISMATCH", (missing + mismatch)[0])
    return {"path": path.as_posix(), "entry_count": len(rows), "missing": 0, "mismatch": 0, "status": "MATCH"}

