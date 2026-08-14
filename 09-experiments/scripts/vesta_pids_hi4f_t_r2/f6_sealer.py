from __future__ import annotations

import copy

from .canonical_json import canonical_sha256
from .result_types import R2ContractError


def seal_original_f6(track_f_execution: dict) -> dict:
    batch = track_f_execution.get("ht2_batch_input")
    if not isinstance(batch, dict):
        raise R2ContractError("BLOCKED_TRACK_F_RUNTIME_ON_FROZEN_FIXTURE", detail="missing ht2_batch_input")
    return {"sealed": True, "sha256": canonical_sha256(batch), "batch": copy.deepcopy(batch)}

