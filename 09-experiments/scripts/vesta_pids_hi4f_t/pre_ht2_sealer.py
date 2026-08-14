from __future__ import annotations

import copy

from .canonical_json import canonical_sha256


PROTECTED_FIELDS = ("focal_triggers", "raw_slots", "trace_proposals", "selected_subgraph", "raw_hypotheses", "cost_counters", "ht2_batch_input", "stage_status")


def seal_track_f(output: dict) -> dict:
    protected = {field: copy.deepcopy(output[field]) for field in PROTECTED_FIELDS}
    return {"status": "SEALED_BEFORE_HT2", "protected": protected, "protected_sha256": canonical_sha256(protected), "f6_batch_sha256": canonical_sha256(output["ht2_batch_input"])}
