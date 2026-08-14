from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from vesta_pids_ht2.evidence_index import validate_evidence_index
from vesta_pids_op2.canonical_json import canonical_bytes
from vesta_pids_op2.materializer import (
    OP2ContractError,
    REQUIRED_EVIDENCE_INDEX_FIELDS,
    SHARED_STAGE,
    materialize_evidence_index,
    validate_gt_bindings,
)


ROOT = Path(__file__).resolve().parents[2]
J01 = (
    ROOT
    / "09-experiments/fixtures"
    / "VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1"
    / "J01_complete_single"
    / "fixture.json"
)


def fixture() -> dict:
    return json.loads(J01.read_text(encoding="utf-8"))


def error_code(exc: pytest.ExceptionInfo[OP2ContractError]) -> str:
    return exc.value.code


def test_materializes_exact_ht2_contract_and_validates() -> None:
    index = materialize_evidence_index(fixture())
    assert set(index) == set(REQUIRED_EVIDENCE_INDEX_FIELDS)
    assert index["evidence_graph_id"] == "graph-1"
    assert index["node_ids"] == ["node-a", "node-b", "node-c"]
    assert index["edge_ids"] == ["edge-ab", "edge-bc"]
    assert index["event_ids"] == ["event-ab", "event-bc"]
    assert validate_evidence_index(index) is index


def test_source_permutation_is_byte_invariant() -> None:
    source = fixture()
    permuted = deepcopy(source)
    permuted["evidence_graph"]["nodes"].reverse()
    permuted["evidence_graph"]["edges"].reverse()
    permuted["evidence_graph"]["events"].reverse()
    assert canonical_bytes(materialize_evidence_index(source)) == canonical_bytes(
        materialize_evidence_index(permuted)
    )


@pytest.mark.parametrize(
    ("path", "code"),
    [
        (("evidence_graph", "nodes"), "MISSING_SHARED_OBSERVABLE_FIELD"),
        (("evidence_graph", "manifest_hash"), "MISSING_SHARED_OBSERVABLE_FIELD"),
        (("visibility_contract", "visibility_contract_id"), "MISSING_SHARED_OBSERVABLE_FIELD"),
    ],
)
def test_missing_shared_source_field_fails_closed(path: tuple[str, str], code: str) -> None:
    source = fixture()
    del source[path[0]][path[1]]
    with pytest.raises(OP2ContractError) as exc:
        materialize_evidence_index(source)
    assert error_code(exc) == code


def test_natural_provenance_is_rejected() -> None:
    source = fixture()
    source["input_provenance"]["natural_data"] = True
    with pytest.raises(OP2ContractError) as exc:
        materialize_evidence_index(source)
    assert error_code(exc) == "NATURAL_DATA_PROVENANCE_FORBIDDEN"


def test_gt_marked_shared_source_is_rejected() -> None:
    source = fixture()
    source["input_provenance"]["ground_truth"] = True
    with pytest.raises(OP2ContractError) as exc:
        materialize_evidence_index(source)
    assert error_code(exc) == "GT_IN_SHARED_OBSERVABLE_FORBIDDEN"


@pytest.mark.parametrize(
    "forbidden_key",
    ["expected_result", "evaluator_output", "future_ht2_output", "study_a_expectation_registry"],
)
def test_forbidden_result_source_is_rejected(forbidden_key: str) -> None:
    source = fixture()
    source[forbidden_key] = {"invented": True}
    with pytest.raises(OP2ContractError) as exc:
        materialize_evidence_index(source)
    assert error_code(exc) == "FORBIDDEN_SOURCE_PRESENT"


def test_item_05_cannot_feed_pre_trace_materialization() -> None:
    with pytest.raises(OP2ContractError) as exc:
        validate_gt_bindings(
            [{"item_id": "GT_VISIBILITY_ITEM_05", "field": "poi_tp_or_fp"}],
            materialization_stage="S2_IN_RECONSTRUCTION_DEPIMPACT_MAIN_ENTRY",
        )
    assert error_code(exc) == "GT_STAGE_EARLY_EXPOSURE"


def test_item_04_cannot_feed_s0_or_s1() -> None:
    for stage in (SHARED_STAGE, "S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION"):
        with pytest.raises(OP2ContractError) as exc:
            validate_gt_bindings(
                [{"item_id": "GT_VISIBILITY_ITEM_04", "field": "ground_truth_nids"}],
                materialization_stage=stage,
            )
        assert error_code(exc) == "GT_STAGE_EARLY_EXPOSURE"


def test_extra_gt_item_and_field_are_rejected() -> None:
    with pytest.raises(OP2ContractError) as exc_item:
        validate_gt_bindings(
            [{"item_id": "GT_VISIBILITY_ITEM_06", "field": "secret"}],
            materialization_stage="S3_POST_TRACE_OUTPUT_GENERATION",
        )
    assert error_code(exc_item) == "GT_PARITY_EXCESS_ITEM"
    with pytest.raises(OP2ContractError) as exc_field:
        validate_gt_bindings(
            [{"item_id": "GT_VISIBILITY_ITEM_01", "field": "secret"}],
            materialization_stage="S3_POST_TRACE_OUTPUT_GENERATION",
        )
    assert error_code(exc_field) == "GT_PARITY_EXCESS_FIELD"


def test_even_stage_legal_gt_binding_is_not_needed_for_index() -> None:
    with pytest.raises(OP2ContractError) as exc:
        materialize_evidence_index(
            fixture(),
            op1_gt_bindings=[
                {"item_id": "GT_VISIBILITY_ITEM_01", "field": "ground_truth_nids"}
            ],
            materialization_stage="S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION",
        )
    assert error_code(exc) == "GT_BINDING_NOT_REQUIRED_FOR_EVIDENCE_INDEX"


def test_edge_endpoint_outside_materialized_graph_fails_closed() -> None:
    source = fixture()
    source["evidence_graph"]["edges"][0]["target"] = "missing-node"
    with pytest.raises(OP2ContractError) as exc:
        materialize_evidence_index(source)
    assert error_code(exc) == "EDGE_ENDPOINT_NOT_MATERIALIZED"


def test_duplicate_identity_fails_closed() -> None:
    source = fixture()
    source["evidence_graph"]["nodes"].append(
        deepcopy(source["evidence_graph"]["nodes"][0])
    )
    with pytest.raises(OP2ContractError) as exc:
        materialize_evidence_index(source)
    assert error_code(exc) == "DUPLICATE_IDENTITY"
