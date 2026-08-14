from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t.ht2_runtime_adapter import invoke_exact_ht2


def test_frozen_ht2_rejects_unmodified_track_f_operations() -> None:
    batch = {
        "batch_id": "b",
        "contract_version": "v",
        "ht1_semantics_manifest_hash": "x",
        "question_registry": {},
        "authority_registry": {},
        "visibility_contract": {},
        "evidence_indexes": [],
        "raw_slots": [],
        "raw_hypotheses": [],
        "requested_operations": ["COMPILE_INVESTIGATION_SLOTS", "COMPILE_TRACE_HYPOTHESES"],
        "input_provenance": {"synthetic_or_contract_only": True, "natural_data": False},
    }
    result = invoke_exact_ht2(batch, ht1_semantics_manifest={})
    assert result["accepted"] is False
    assert result["error_code"] == "INVALID_REQUESTED_OPERATIONS"
    assert result["repair_attempted"] is False
