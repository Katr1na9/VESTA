from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_c1.operation_mapping import map_legacy_operations
from vesta_pids_hi4f_c1.result_types import AlignmentError


REGISTRY = {
    "COMPILE_INVESTIGATION_SLOTS": {"canonical_identifier": "COMPILE_SLOTS", "mapping_rule_id": "C1-MAP-001"},
    "COMPILE_TRACE_HYPOTHESES": {"canonical_identifier": "COMPILE_HYPOTHESES", "mapping_rule_id": "C1-MAP-002"},
}


def test_two_exact_mappings() -> None:
    result = map_legacy_operations(["COMPILE_INVESTIGATION_SLOTS", "COMPILE_TRACE_HYPOTHESES"], REGISTRY)
    assert result["mapped_operations"] == ["COMPILE_SLOTS", "COMPILE_HYPOTHESES"]


def test_unknown_operation_fails_closed() -> None:
    with pytest.raises(AlignmentError, match="UNREGISTERED_OPERATION_IDENTIFIER"):
        map_legacy_operations(["COMPILE_ATTACK_PATHS"], REGISTRY)


def test_fuzzy_operation_never_matches() -> None:
    with pytest.raises(AlignmentError, match="UNREGISTERED_OPERATION_IDENTIFIER"):
        map_legacy_operations(["compile_investigation_slots"], REGISTRY)


def test_duplicates_are_deterministically_deduplicated() -> None:
    result = map_legacy_operations(["COMPILE_INVESTIGATION_SLOTS", "COMPILE_INVESTIGATION_SLOTS"], REGISTRY)
    assert result["mapped_operations"] == ["COMPILE_SLOTS"]
    assert result["duplicates_removed"] == 1
