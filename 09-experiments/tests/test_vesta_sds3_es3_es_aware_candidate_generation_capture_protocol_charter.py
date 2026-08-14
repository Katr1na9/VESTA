import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_es3_es_aware_candidate_generation_capture_protocol_charter.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_es3_independent_auditor.py"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-sds3-es3-es-aware-candidate-generation-capture-protocol-charter-v0.1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_governance_is_frozen_before_es4_or_capture():
    data = load_json(GOVERNANCE)
    assert data["results_observed_before_freeze"] is False
    assert data["entry_evidence_inspected_before_freeze"] is True
    assert data["es4_outcomes_observed_before_freeze"] is False
    assert data["deterministic"] is True
    assert len(data["entry_pins"]) == 15
    assert all(value is False for value in data["authorization"].values())


def test_schema_extends_all_es1_fields_at_generation_time(tmp_path):
    m = load_module(SCRIPT, "vesta_es3")
    m.issue_charters(ROOT, tmp_path)
    schema = load_json(tmp_path / "es_aware_candidate_schema_charter.json")
    required = schema["required_fields"]
    assert len(required) == 17
    assert "provenance_record_refs" in required
    assert schema["protocol_id"] == "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1"
    assert schema["version"] == "1.0.0"
    assert schema["all_required_fields_written_at_generation_time"] is True
    assert schema["legacy_protocol_compatibility"]["legacy_is_non_es_complete"] is True


def test_field_provenance_covers_every_required_field_and_fails_closed(tmp_path):
    m = load_module(SCRIPT, "vesta_es3_provenance")
    m.issue_charters(ROOT, tmp_path)
    schema = load_json(tmp_path / "es_aware_candidate_schema_charter.json")
    rules = load_json(tmp_path / "field_provenance_and_derivation_rules.json")
    by_field = {row["field"]: row for row in rules["field_rules"]}
    assert set(by_field) == set(schema["required_fields"])
    for rule in by_field.values():
        assert rule["allowed_sealed_sources"]
        assert rule["derivation_function_class"] in {
            "EXPLICIT_DECLARATION",
            "DETERMINISTIC_EXTRACT",
            "STRUCTURED_ANNOTATION_SEALED_BEFORE_OUTCOME_INSPECTION",
        }
        assert rule["fail_closed_behavior"] == "INCOMPLETE_FAIL_CLOSED"
        assert "SAT_OUTCOME" in rule["forbidden_inferences"]
        assert "GROUND_TRUTH" in rule["forbidden_inferences"]


def test_capture_authority_and_competition_preconditions_are_explicit(tmp_path):
    m = load_module(SCRIPT, "vesta_es3_capture")
    m.issue_charters(ROOT, tmp_path)
    capture = load_json(tmp_path / "es_aware_capture_protocol_charter.json")
    pre = load_json(tmp_path / "competition_set_generation_preconditions.json")
    assert capture["authority_model"] == "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY"
    assert capture["strict_timeline"] == "T0<T1<T2<T3"
    assert capture["capture_before_es_aware_protocol_freeze_for_confirmatory_claims"] == "FORBIDDEN"
    assert pre["competition_sets_constructed_in_es3"] is False
    assert pre["zero_complete_units_is_valid"] is True
    assert pre["zero_competition_sets_is_valid"] is True
    assert pre["shared_generation_batch_implies_rivalry"] is False


def test_anti_default_retrofit_and_shrink_shopping_are_forbidden(tmp_path):
    m = load_module(SCRIPT, "vesta_es3_anti")
    m.issue_charters(ROOT, tmp_path)
    anti = load_json(tmp_path / "anti_silent_default_and_shrink_shopping_rules.json")
    required = {
        "SILENT_SLOT_DEFAULT",
        "SILENT_CARDINALITY_DEFAULT",
        "SILENT_JOINT_TRUTH_DEFAULT",
        "SILENT_MUTEX_DEFAULT",
        "FIELD_SELECTION_TO_MAXIMIZE_FUTURE_CARD_SHRINK",
        "RETROFIT_U4_LEGACY_CANDIDATES",
        "ES2_INCOMPLETENESS_REASON_AS_FIELD_VALUE",
        "SHARED_BATCH_AS_RIVALRY",
    }
    assert required.issubset(set(anti["forbidden_practices"]))
    assert anti["N_U4_CANDIDATES_RELABELED"] == 0


def test_zero_materialization_and_downstream_fences(tmp_path):
    m = load_module(SCRIPT, "vesta_es3_zero")
    summary = m.issue_charters(ROOT, tmp_path)
    zero = load_json(tmp_path / "zero_materialization_honesty_rules.json")
    downstream = load_json(tmp_path / "downstream_authorization_policy.json")
    for key in [
        "N_ES_AWARE_CANDIDATES_MATERIALIZED",
        "N_CAPTURES_PERFORMED",
        "N_EXPLANATION_UNITS_MATERIALIZED",
        "N_COMPETITION_SETS_MATERIALIZED",
        "N_U4_CANDIDATES_RELABELED",
    ]:
        assert zero[key] == 0
    assert zero["ES4_GENERATOR_EXECUTED"] is False
    assert zero["U5_CAPTURE"] is False
    assert downstream["SDS3_ES3_GATE"] == "PASS_READY_FOR_ES4_GENERATOR"
    assert all(value is False for value in downstream["authorization"].values())
    assert summary["N_ES_AWARE_CANDIDATES_MATERIALIZED"] == 0


def test_claims_and_naturalness_ceiling_remain_immutable(tmp_path):
    m = load_module(SCRIPT, "vesta_es3_claims")
    m.issue_charters(ROOT, tmp_path)
    claims = load_json(tmp_path / "claim_immutability_report.json")
    ceiling = load_json(tmp_path / "naturalness_ceiling_obedience_report.json")
    assert claims["ES2_DIAGNOSTIC_INCOMPLETE_PRESERVED"] is True
    assert claims["CS2_E_PRESERVED"] is True
    assert claims["EXEC_NARROW_NEGATIVE_PRESERVED"] is True
    assert claims["ES2_COMPLETE_UNIT_COUNT"] == 0
    assert ceiling["ES3_GENERATES_NATURAL_EVIDENCE"] is False
    assert ceiling["U4_CONFIRMATORY_REUSE_FOR_ES_AWARE_EFFECT"] is False


def test_independent_auditor_passes_and_detects_forbidden_mutation(tmp_path):
    issuer = load_module(SCRIPT, "vesta_es3_for_audit")
    auditor = load_module(AUDITOR, "vesta_es3_auditor")
    issuer.issue_charters(ROOT, tmp_path)
    report = auditor.audit(ROOT, tmp_path)
    assert report["status"] == "MATCH"
    assert report["n_failed"] == 0
    zero_path = tmp_path / "zero_materialization_honesty_rules.json"
    zero = load_json(zero_path)
    zero["N_CAPTURES_PERFORMED"] = 1
    zero_path.write_text(json.dumps(zero, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    mutated = auditor.audit(ROOT, tmp_path)
    assert mutated["status"] == "MISMATCH"
    assert mutated["n_failed"] >= 1
