from __future__ import annotations

import json
from pathlib import Path

from .constants import A1_AUTHORITY_CLASS, A1_BUNDLE_SHA256


def load_a1_authority(a1_root: str | Path) -> dict:
    root = Path(a1_root)
    manifest = json.loads((root / "j16_j17_action_stage_authority_bundle_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("AUTHORITY_BUNDLE_MANIFEST_SHA256") != A1_BUNDLE_SHA256:
        raise ValueError("A1 bundle digest mismatch")
    if manifest.get("authority_class") != A1_AUTHORITY_CLASS:
        raise ValueError("A1 authority class mismatch")
    return {
        "manifest": manifest,
        "j16": json.loads((root / "j16_owner_action_stage_authority_v1.json").read_text(encoding="utf-8")),
        "j17": json.loads((root / "j17_owner_injection_stage_authority_v1.json").read_text(encoding="utf-8")),
    }

