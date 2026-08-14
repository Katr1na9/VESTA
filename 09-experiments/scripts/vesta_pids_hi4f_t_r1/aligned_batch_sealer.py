from __future__ import annotations

import copy

from .canonical_json import canonical_sha256


def seal_aligned_batch(batch: dict, *, source_sha256: str, alignment_stack_sha256: str) -> dict:
    return {"sealed": True, "batch": copy.deepcopy(batch), "sha256": canonical_sha256(batch), "source_sha256": source_sha256, "alignment_stack_sha256": alignment_stack_sha256}

