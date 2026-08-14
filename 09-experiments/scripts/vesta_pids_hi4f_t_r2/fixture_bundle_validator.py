from __future__ import annotations

from pathlib import Path

from .canonical_json import file_sha256, load_json
from .constants import FIXTURE_BUNDLE_ID, FIXTURE_BUNDLE_MANIFEST_SHA256
from .frozen_fixture_loader import FX1_R1_REL, load_frozen_bundle
from .result_types import R2ContractError


def validate_fixture_bundle(root: Path) -> dict:
    manifest = load_json(root / FX1_R1_REL / "r2_executable_fixture_bundle_manifest.json")
    if manifest.get("FIXTURE_BUNDLE_ID") != FIXTURE_BUNDLE_ID or manifest.get("FIXTURE_BUNDLE_MANIFEST_SHA256") != FIXTURE_BUNDLE_MANIFEST_SHA256:
        raise R2ContractError("FAIL_FROZEN_FIXTURE_BUNDLE_DRIFT")
    rows = manifest.get("bundle_files", [])
    missing = mismatch = 0
    for row in rows:
        path = root / row["path"]
        if not path.is_file():
            missing += 1
        elif file_sha256(path) != row["sha256"] or path.stat().st_size != row["bytes"]:
            mismatch += 1
    bundle = load_frozen_bundle(root)
    if missing or mismatch or len(bundle["fixtures"]) != 20 or len(bundle["variants"]) != 21:
        raise R2ContractError("FAIL_FROZEN_FIXTURE_BUNDLE_DRIFT", detail=f"missing={missing},mismatch={mismatch}")
    return {"status": "MATCH", "bundle_id": FIXTURE_BUNDLE_ID, "manifest_sha256": FIXTURE_BUNDLE_MANIFEST_SHA256, "files": len(rows), "missing": missing, "mismatch": mismatch, "fixtures": 20, "variants": 21}

