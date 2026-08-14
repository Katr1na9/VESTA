from __future__ import annotations

import copy

from .canonical_json import canonical_sha256


def seal_canonical_request(derived: dict) -> dict:
    return {"sealed": True, "sha256": canonical_sha256(derived), "request": copy.deepcopy(derived)}
