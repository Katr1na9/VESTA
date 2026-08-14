import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_es1_explanation_unit_revision_charter.py"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-sds3-es1-explanation-unit-revision-charter-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_es1", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def valid_unit():
    return {
        "explanation_unit_id": "eu-fixture-1",
        "candidate_id": "candidate-fixture-1",
        "slot_kind": "UNIQUE_OBJECT_SLOT",
        "slot_identity": "scope:object:target",
        "role_identity": None,
        "object_identity": "object:target",
        "causal_or_temporal_position": None,
        "cardinality_constraint": "AT_MOST_ONE",
        "joint_truth_semantics": "MUTUALLY_EXCLUSIVE_WITH",
        "relation_targets": ["eu-fixture-2"],
        "candidate_obligations": [{"obligation_id": "obl-fixture-1"}],
        "scope_boundary": {"natural_scope_id": "scope-fixture", "coverage_mode": "FINITE_REGISTERED"},
        "source_pointers": [{"sha256": "0" * 64, "event_ordinal": 1}],
        "canonical_semantic_signature": "1" * 64,
        "generation_protocol_id": "fixture-protocol",
        "generation_protocol_version": "1.0.0",
    }


def test_governance_is_pre_outcome_and_zero_materialization():
    governance = json.loads(GOVERNANCE.read_text(encoding="utf-8"))
    assert governance["results_observed_before_freeze"] is False
    assert governance["es2_outcomes_observed_before_freeze"] is False
    assert governance["deterministic"] is True
    assert set(governance["zero_materialization"].values()) == {0, False}
    assert all(value is False for value in governance["authorization"].values())


def test_complete_fixture_satisfies_schema_charter():
    m = load_module()
    errors = m.validate_explanation_unit_declaration(valid_unit(), m.load_json(GOVERNANCE))
    assert errors == []


def test_undeclared_and_silent_defaults_fail_closed():
    m = load_module()
    unit = valid_unit()
    unit["slot_kind"] = "UNDECLARED_FORBIDDEN_IN_ES2"
    unit["cardinality_constraint"] = "FORBIDDEN_SILENT_DEFAULT"
    unit["joint_truth_semantics"] = "UNDECLARED_FORBIDDEN_IN_ES2"
    errors = m.validate_explanation_unit_declaration(unit, m.load_json(GOVERNANCE))
    assert "slot_kind undeclared" in errors
    assert "cardinality silent default forbidden" in errors
    assert "joint-truth semantics undeclared" in errors


def test_none_noncompetitive_requires_null_slot_and_unconstrained_cardinality():
    m = load_module()
    unit = valid_unit()
    unit.update({
        "slot_kind": "NONE_NONCOMPETITIVE",
        "slot_identity": None,
        "object_identity": None,
        "cardinality_constraint": "UNCONSTRAINED",
        "joint_truth_semantics": "INDEPENDENT_OF",
    })
    assert m.validate_explanation_unit_declaration(unit, m.load_json(GOVERNANCE)) == []
    unit["slot_identity"] = "invented-slot"
    assert "NONE_NONCOMPETITIVE requires null slot_identity" in m.validate_explanation_unit_declaration(unit, m.load_json(GOVERNANCE))


def test_competition_function_uses_only_frozen_semantic_fields():
    m = load_module()
    left = valid_unit()
    right = valid_unit()
    right["explanation_unit_id"] = "eu-fixture-2"
    right["candidate_id"] = "candidate-fixture-2"
    right["relation_targets"] = ["eu-fixture-1"]
    assert m.competition_membership_key(left) == m.competition_membership_key(right)
    left["SAT_AFTER"] = False
    right["CARD_SHRINK"] = True
    assert m.competition_membership_key(left) == m.competition_membership_key(right)


def test_charter_execution_emits_frozen_zero_materialization_artifacts(tmp_path):
    m = load_module()
    report = m.run_charter(ROOT, tmp_path)
    assert report["pin_validation"] == "MATCH"
    assert report["success_criterion"] == "SUCCESS-A"
    assert report["gate"] == "PASS_READY_FOR_ES2_COMPILER"
    assert report["n_explanation_units_materialized"] == 0
    assert report["n_u4_candidates_relabeled"] == 0
    assert report["n_competition_sets_materialized"] == 0
    gate = json.loads((tmp_path / "sds3_es1_gate_decision.json").read_text(encoding="utf-8"))
    assert gate["ES2_COMPILER_EXECUTED"] is False
    assert gate["ES2_AUTHORIZED_BY_THIS_RESULT"] is False
    assert gate["CS2_E_PRESERVED"] is True

