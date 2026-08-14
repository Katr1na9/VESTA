from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_c1.payload_invariance import compare_non_operation_payload
from vesta_pids_hi4f_c1.result_types import AlignmentError


def batch() -> dict:
    return {"batch_id": "b", "raw_slots": [{"id": "s"}], "raw_hypotheses": [{"id": "h"}], "authority_registry": {}, "evidence_indexes": [], "requested_operations": ["OLD"]}


def test_only_requested_operations_may_change() -> None:
    source = batch()
    derived = copy.deepcopy(source)
    derived["requested_operations"] = ["NEW"]
    assert compare_non_operation_payload(source, derived)["changed_field_count"] == 0


@pytest.mark.parametrize("field,replacement", [("raw_slots", []), ("raw_hypotheses", []), ("authority_registry", {"x": 1}), ("evidence_indexes", [{"x": 1}])])
def test_semantic_payload_mutation_fails(field: str, replacement: object) -> None:
    source = batch()
    derived = copy.deepcopy(source)
    derived[field] = replacement
    with pytest.raises(AlignmentError, match="SEMANTIC_PAYLOAD_MUTATION"):
        compare_non_operation_payload(source, derived)
