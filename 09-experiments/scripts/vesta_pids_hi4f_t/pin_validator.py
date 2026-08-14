from __future__ import annotations

import hashlib
from pathlib import Path

from .result_types import IntegrationError


def validate_file_pin(path: Path, expected_sha256: str) -> dict:
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected_sha256:
        raise IntegrationError("ENTRY_PIN_MISMATCH", detail=str(path))
    return {"path": path.as_posix(), "expected_sha256": expected_sha256, "actual_sha256": actual, "status": "MATCH"}
