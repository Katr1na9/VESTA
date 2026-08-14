from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_c1 import align_requested_operations
from vesta_pids_hi4f_c1.constants import ALIGNMENT_REGISTRY, FULL_PROFILE, HT2_OPERATION_CONTRACT
from vesta_pids_hi4f_c1.path_fence import validate_contract_fixture_path
from vesta_pids_hi4f_c1.result_types import AlignmentError


def source() -> dict:
    return {"batch_id": "b", "contract_version": "v", "raw_slots": [], "raw_hypotheses": [], "evidence_indexes": [], "question_registry": {}, "authority_registry": {}, "visibility_contract": {}, "ht1_semantics_manifest_hash": "x", "input_provenance": {"synthetic_or_contract_only": True, "natural_data": False}, "requested_operations": ["COMPILE_INVESTIGATION_SLOTS", "COMPILE_TRACE_HYPOTHESES"]}


def test_alignment_is_deterministic_and_source_immutable() -> None:
    original = source()
    sealed = copy.deepcopy(original)
    a = align_requested_operations(original, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
    b = align_requested_operations(copy.deepcopy(original), alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
    assert a == b
    assert original == sealed
    assert a["derived_requested_operations"] == ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"]


def test_profile_operations_are_not_claimed_as_producer_intent() -> None:
    result = align_requested_operations(source(), alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
    ownership = {row["canonical_identifier"]: row["ownership_class"] for row in result["operation_lineage"]}
    assert ownership["CLASSIFY_PAIRS"] == "INTEGRATION_PROFILE_OPERATION"
    assert ownership["BUILD_COMPETITION_SETS"] == "INTEGRATION_PROFILE_OPERATION"


def test_path_fence_rejects_natural_gt_cadets_and_u5(tmp_path: Path) -> None:
    for token in ("natural", "ground_truth", "cadets_e3", "u5_records"):
        with pytest.raises(AlignmentError, match="FORBIDDEN_PATH"):
            validate_contract_fixture_path(tmp_path / token / "x.json", [tmp_path / "fixtures"])
