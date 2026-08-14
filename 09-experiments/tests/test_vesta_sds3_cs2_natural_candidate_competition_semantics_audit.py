import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_cs2_natural_candidate_competition_semantics_audit.py"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-sds3-cs2-natural-candidate-competition-semantics-audit-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_cs2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def candidate(candidate_id, *, slot_kind=None, slot_identity=None, joint_truth_possible=None):
    record = {
        "candidate_id": candidate_id,
        "domain_hash": "30642515013b1483387f39bca02a65454f21869d4d5ea19b0c29f5f9572b348f",
        "candidate_generation_protocol_id": "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1",
        "candidate_predicates": [{"predicate_id": f"pred-{candidate_id}", "event_family": "fixture.event"}],
        "candidate_obligations": [{"obligation_id": f"obl-{candidate_id}", "requirement": "REQUIRE_REGISTERED_OBSERVATION"}],
        "candidate_source_pointers": [{"event_ordinal": 1}],
    }
    if slot_kind is not None:
        record["structural_slot_declaration"] = {
            "slot_kind": slot_kind,
            "slot_identity": slot_identity,
            "joint_truth_possible": joint_truth_possible,
            "cardinality": "AT_MOST_ONE",
        }
    return record


def test_governance_is_frozen_before_classification():
    data = json.loads(GOVERNANCE.read_text(encoding="utf-8"))
    assert data["results_observed_before_freeze"] is False
    assert data["classification_outcomes_observed_before_freeze"] is False
    assert data["entry_evidence_inspected_before_freeze"] is True
    assert data["classification_protocol"]["missing_unique_slot_or_cardinality_semantics"] == "UNRESOLVED"
    assert data["classification_protocol"]["hidden_drop_allowed"] is False


def test_missing_unique_slot_fails_closed_instead_of_inferred_independent():
    m = load_module()
    result = m.classify_candidates([candidate("a")], {}, "scope", m.load_json(GOVERNANCE))
    row = result["classifications"][0]
    assert row["competition_status"] == "UNRESOLVED"
    assert row["slot_kind"] == "NONE"
    assert row["joint_truth_possible"] == "unknown"
    assert result["domain_verdict"] == "E_UNCLASSIFIABLE_FAIL_CLOSED"


def test_explicit_same_unique_slot_and_mutex_forms_non_singleton_set():
    m = load_module()
    candidates = [
        candidate("b", slot_kind="UNIQUE_ROLE_SLOT", slot_identity="role:primary", joint_truth_possible=False),
        candidate("a", slot_kind="UNIQUE_ROLE_SLOT", slot_identity="role:primary", joint_truth_possible=False),
    ]
    result = m.classify_candidates(candidates, {}, "scope", m.load_json(GOVERNANCE))
    assert [r["candidate_id"] for r in result["classifications"]] == ["a", "b"]
    assert all(r["competition_status"] == "COMPETITIVE_MEMBER" for r in result["classifications"])
    assert len(result["competition_sets"]) == 1
    assert result["competition_sets"][0]["member_candidate_ids"] == ["a", "b"]
    assert result["domain_verdict"] == "A_COMPETITIVE_DOMAIN"


def test_singleton_unique_slot_is_not_laundered_into_competition_set():
    m = load_module()
    result = m.classify_candidates(
        [candidate("a", slot_kind="UNIQUE_OBJECT_SLOT", slot_identity="object:x", joint_truth_possible=False)],
        {},
        "scope",
        m.load_json(GOVERNANCE),
    )
    assert result["competition_sets"] == []
    assert result["classifications"][0]["competition_status"] == "UNRESOLVED"
    assert result["domain_verdict"] == "E_UNCLASSIFIABLE_FAIL_CLOSED"


def test_hidden_drop_and_duplicate_candidate_id_fail_closed():
    m = load_module()
    duplicate = [candidate("a"), candidate("a")]
    try:
        m.classify_candidates(duplicate, {}, "scope", m.load_json(GOVERNANCE))
    except ValueError as exc:
        assert "duplicate candidate_id" in str(exc)
    else:
        raise AssertionError("duplicate candidate_id was silently dropped")


def test_cs2_execution_emits_exactly_11_classifications(tmp_path):
    m = load_module()
    report = m.run_audit(ROOT, tmp_path)
    assert report["n_candidates_classified"] == 11
    assert report["hidden_drops"] == 0
    assert report["domain_hash_unchanged"] is True
    lines = (tmp_path / "candidate_competition_classifications.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 11
    assert report["forbidden_executions_all_false"] is True

