from __future__ import annotations

import json
from pathlib import Path

from .canonical_json import file_sha256
from .constants import BLOCKED_EXPECTATION_AMBIGUOUS, HISTORICAL_RESULT_DIR


def fixture_inventory(root: Path) -> list[dict]:
    result_dir = root / HISTORICAL_RESULT_DIR
    registry = json.loads((result_dir / "integration_fixture_registry.json").read_text(encoding="utf-8"))
    manifest = json.loads((result_dir / "integration_fixture_manifest.json").read_text(encoding="utf-8"))
    manifest_by_dir = {Path(row["path"]).parent.name: row for row in manifest["rows"]}
    output = []
    for record in registry["rows"]:
        fixture_id = record["fixture_id"]
        row = manifest_by_dir[fixture_id]
        path = root / row["path"]
        payload = json.loads(path.read_text(encoding="utf-8"))
        executable = path.name == "fixture.json" and all(key in payload for key in ("detector_artifacts", "evidence_graph", "input_provenance"))
        output.append({
            "fixture_id": fixture_id,
            "expected": record["expected"],
            "path": row["path"],
            "sha256": file_sha256(path),
            "sealed_sha256": row["sha256"],
            "executable": executable,
            "input_class": "SEALED_EXECUTABLE_SYNTHETIC_INPUT" if executable else "CONTRACT_ONLY_NO_MATERIALIZATION_RULE",
            "status": "READY" if executable else BLOCKED_EXPECTATION_AMBIGUOUS,
            "materialization_attempted": False,
        })
    return output

