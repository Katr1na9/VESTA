from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .result_types import IntegrationError


def validate_stack_manifest(root: Path, manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    checked = []
    for row in manifest["rows"]:
        path = root / row["path"]
        actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        checked.append({"path": row["path"], "expected_sha256": row["sha256"], "actual_sha256": actual, "status": "MATCH" if actual == row["sha256"] else "MISMATCH"})
    mismatches = [row for row in checked if row["status"] != "MATCH"]
    if mismatches:
        raise IntegrationError("STACK_MANIFEST_MISMATCH", detail=mismatches[0]["path"])
    return {"stack_id": manifest.get("stack_id"), "entry_count": len(checked), "mismatch_count": 0, "status": "MATCH", "rows": checked}
