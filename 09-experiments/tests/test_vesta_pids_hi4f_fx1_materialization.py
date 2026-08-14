import pytest

from vesta_pids_hi4f_fx1.fixture_materializer import materialize_fixture_bundle
from vesta_pids_hi4f_fx1_test_support import contracts


EXPECTED = {
    "J02_exclusive_competitors": "COMPETING_EXCLUSIVE_SET_FORMED",
    "J03_duplicate_equivalent": "DUPLICATE_EQUIVALENT_NO_SET",
    "J04_multi_allowed": "COMPATIBLE_COEXISTENT_NO_SET",
    "J05_unknown_cardinality": "UNKNOWN_CARDINALITY_NO_SET",
    "J06_partial_candidate": "INCOMPLETE_FAIL_CLOSED",
    "J07_no_minimum_witness": "EMPTY_COLLECTION_NO_FABRICATION",
    "J08_one_subgraph_multiple_slots": "INDEPENDENT_DIFFERENT_SLOT",
    "J09_same_evidence_different_questions": "NOT_COMPETING_EXCLUSIVE",
    "J10_explicit_alias_lineage": "EXPLICIT_LINEAGE_RECOMPUTABLE",
    "J11_excluded_outputs_absent": "EXPLICIT_ABSENCE_RETAINED",
    "J12_evaluator_deferrals": "DEFERRED_UNCHANGED_F8_ZERO",
    "J13_incomplete_no_backflow": "INCOMPLETE_NO_BACKFLOW",
    "J14_noncompetition_no_backflow": "NONCOMPETITION_NO_BACKFLOW",
    "J15_competition_set_no_backflow": "SET_FORMED_NO_BACKFLOW",
}


@pytest.mark.parametrize("case_id,fixture_id", [(f"T{i}", fid) for i, fid in zip(range(26, 40), EXPECTED)])
def test_historical_semantic_intent_is_present_but_not_posthoc_materialized(case_id, fixture_id):
    row = next(item for item in contracts() if item["fixture_id"] == fixture_id)
    assert row["expected"] == EXPECTED[fixture_id]
    assert row["execution_status"] == "NOT_EXECUTED_BLOCKED_AT_S5_ON_J01"


def test_t47_complete_bundle_is_not_falsely_declared():
    authority = {"rows": [{"disposition": "AMBIGUOUS_MATERIALIZATION_CRITICAL", "fixture_id": "J16"}]}
    result = materialize_fixture_bundle([{}] * 19, materialization_contract_bundle={"field_authority_registry": authority})
    assert result["status"] == "BLOCKED_AMBIGUOUS_NO_PARTIAL_FREEZE"
    assert result["materialized"] == 0
