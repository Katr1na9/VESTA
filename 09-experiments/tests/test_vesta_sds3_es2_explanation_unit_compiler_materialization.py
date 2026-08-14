import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_es2_explanation_unit_compiler.py"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-sds3-es2-explanation-unit-compiler-materialization-v0.1.json"
ES1_SCHEMA = ROOT / "09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1/explanation_unit_schema_charter.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_es2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def complete_candidate(candidate_id="candidate-a", unit_id="unit-a"):
    return {
        "candidate_id": candidate_id,
        "explanation_unit_id": unit_id,
        "slot_kind": "UNIQUE_OBJECT_SLOT",
        "slot_identity": "scope:object:target",
        "role_identity": None,
        "object_identity": "object:target",
        "causal_or_temporal_position": None,
        "cardinality_constraint": "AT_MOST_ONE",
        "joint_truth_semantics": "MUTUALLY_EXCLUSIVE_WITH",
        "relation_targets": ["unit-b" if unit_id == "unit-a" else "unit-a"],
        "candidate_obligations": [{"obligation_id": f"obl-{candidate_id}", "requirement": "REQUIRE_REGISTERED_OBSERVATION"}],
        "scope_boundary": {"natural_scope_id": "scope-fixture", "coverage_mode": "FINITE_REGISTERED"},
        "source_pointers": [{"raw_sha256": "0" * 64, "event_ordinal": 1}],
        "canonical_semantic_signature": "1" * 64,
        "generation_protocol_id": "fixture-es-aware",
        "generation_protocol_version": "1.0.0",
    }


def test_governance_is_frozen_before_materialization():
    data = json.loads(GOVERNANCE.read_text(encoding="utf-8"))
    assert data["results_observed_before_freeze"] is False
    assert data["materialization_outcomes_observed_before_freeze"] is False
    assert data["diagnostic_subject"]["role"] == "DIAGNOSTIC_NOT_CONFIRMATORY"
    assert data["compiler_protocol"]["silent_exactly_one_or_mutex_default"] == "FORBIDDEN"
    assert all(value is False for value in data["authorization"].values())


def test_explicit_complete_candidate_compiles_without_defaults():
    m = load_module()
    outcome = m.adjudicate_candidate(complete_candidate(), m.load_json(ES1_SCHEMA), m.load_json(GOVERNANCE))
    assert outcome["adjudication"]["status"] == "COMPLETE_UNIT"
    assert outcome["adjudication"]["silent_defaults_used"] is False
    assert outcome["unit"]["slot_kind"] == "UNIQUE_OBJECT_SLOT"


def test_missing_semantic_fields_is_incomplete_fail_closed():
    m = load_module()
    candidate = {"candidate_id": "legacy-a", "candidate_obligations": [{"obligation_id": "obl"}]}
    outcome = m.adjudicate_candidate(candidate, m.load_json(ES1_SCHEMA), m.load_json(GOVERNANCE))
    assert outcome["adjudication"]["status"] == "INCOMPLETE_FAIL_CLOSED"
    assert "slot_kind" in outcome["adjudication"]["missing_required_fields"]
    assert outcome["unit"] is None


def test_explicit_illegal_semantics_is_rejected_invalid():
    m = load_module()
    candidate = complete_candidate()
    candidate["slot_kind"] = "INVENTED_UNIQUE_SLOT"
    outcome = m.adjudicate_candidate(candidate, m.load_json(ES1_SCHEMA), m.load_json(GOVERNANCE))
    assert outcome["adjudication"]["status"] == "REJECTED_INVALID"
    assert outcome["adjudication"]["validation_errors"]
    assert outcome["unit"] is None


def test_competition_sets_require_explicit_complete_non_singleton_rivals():
    m = load_module()
    left = complete_candidate("candidate-a", "unit-a")
    right = complete_candidate("candidate-b", "unit-b")
    sets, relations = m.construct_competition_sets([left, right], m.load_json(GOVERNANCE))
    assert len(sets) == 1
    assert sets[0]["member_explanation_unit_ids"] == ["unit-a", "unit-b"]
    assert len(relations) == 1
    sets, relations = m.construct_competition_sets([left], m.load_json(GOVERNANCE))
    assert sets == []
    assert relations == []


def test_u4_diagnostic_run_accounts_for_all_11_without_retrofit(tmp_path):
    m = load_module()
    report = m.run_compiler(ROOT, tmp_path)
    assert report["pin_validation"] == "MATCH"
    assert report["n_legacy_candidates_accounted"] == 11
    assert report["hidden_drops"] == 0
    assert report["n_explanation_units"] == 0
    assert report["n_incomplete_fail_closed"] == 11
    assert report["n_inter_unit_relations"] == 0
    assert report["n_competition_sets"] == 0
    assert report["gate"] == "PASS_DIAGNOSTIC_INCOMPLETE_NO_DEFAULTS"
    assert len((tmp_path / "legacy_candidate_adjudication.jsonl").read_text(encoding="utf-8").splitlines()) == 11
    assert (tmp_path / "explanation_units.jsonl").read_bytes() == b""
    gate = json.loads((tmp_path / "sds3_es2_gate_decision.json").read_text(encoding="utf-8"))
    assert gate["U4_CANDIDATES_RELABELED"] == 0
    assert gate["SILENT_DEFAULTS_USED"] is False
    assert gate["COMPETITION_REAUDIT_AUTHORIZED_BY_THIS_RESULT"] is False

