from __future__ import annotations

import copy

from .canonical_json import canonical_sha256


def seal_source_f6(batch: dict) -> dict:
    return {"sealed": True, "batch": copy.deepcopy(batch), "sha256": canonical_sha256(batch), "requested_operations": copy.deepcopy(batch.get("requested_operations", []))}

