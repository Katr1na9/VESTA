import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
GENERATOR = ROOT / "09-experiments/scripts/vesta_sds3_es4_es_aware_candidate_generator.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_sds3_es4_independent_verifier.py"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-sds3-es4-es-aware-candidate-generator-verifier-v0.1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def fixtures(*ids):
    rows = load_json(GOVERNANCE)["sealed_fixture_registry"]
    return [row for row in rows if row["fixture_id"] in ids]


def test_governance_frozen_before_mechanism_outcomes():
    data = load_json(GOVERNANCE)
    assert data["results_observed_before_freeze"] is False
    assert data["entry_evidence_inspected_before_freeze"] is True
    assert data["mechanism_outcomes_observed_before_freeze"] is False
    assert data["deterministic"] is True
    assert len(data["entry_pins"]) == 24
    assert data["protocol"]["silent_defaults"] == "FORBIDDEN"
    assert all(value is False for value in data["authorization"].values())


def test_f1_complete_single_noncompetitive_unit():
    m = load_module(GENERATOR, "vesta_es4_f1")
    result = m.generate_from_specs(ROOT, fixtures("F1"))
    assert len(result["generated_candidates"]) == 1
    assert len(result["explanation_units"]) == 1
    assert result["explanation_units"][0]["slot_kind"] == "NONE_NONCOMPETITIVE"
    assert result["competition_sets"] == []
    assert result["silent_defaults_used"] == 0


def test_f2_two_complete_rivals_make_exactly_one_set():
    m = load_module(GENERATOR, "vesta_es4_f2")
    result = m.generate_from_specs(ROOT, fixtures("F2A", "F2B"))
    assert len(result["generated_candidates"]) == 2
    assert len(result["explanation_units"]) == 2
    assert len(result["competition_sets"]) == 1
    assert result["competition_sets"][0]["n_members"] == 2
    assert len(result["inter_unit_relations"]) == 1


def test_f3_missing_required_field_fails_closed():
    m = load_module(GENERATOR, "vesta_es4_f3")
    result = m.generate_from_specs(ROOT, fixtures("F3"))
    assert result["generated_candidates"] == []
    assert result["explanation_units"] == []
    assert result["incompleteness_records"][0]["status"] == "INCOMPLETE_FAIL_CLOSED"
    assert "slot_kind" in result["incompleteness_records"][0]["missing_required_fields"]


def test_f4_silent_exactly_one_mutex_attempt_is_refused():
    m = load_module(GENERATOR, "vesta_es4_f4")
    result = m.generate_from_specs(ROOT, fixtures("F4"))
    row = result["incompleteness_records"][0]
    assert row["status"] == "REJECTED_INVALID"
    assert row["reason_code"] == "SILENT_DEFAULT_ATTEMPT_REFUSED"
    assert result["silent_default_attempts_refused"] == 1
    assert result["silent_defaults_used"] == 0


def test_f5_nonpublic_pointer_fails_closed():
    m = load_module(GENERATOR, "vesta_es4_f5")
    result = m.generate_from_specs(ROOT, fixtures("F5"))
    assert result["generated_candidates"] == []
    row = result["incompleteness_records"][0]
    assert row["status"] == "INCOMPLETE_FAIL_CLOSED"
    assert row["reason_code"] == "NONPUBLIC_OR_UNSEALED_SOURCE_POINTER"


def test_f6_zero_input_is_honest_zero():
    m = load_module(GENERATOR, "vesta_es4_f6")
    result = m.generate_from_specs(ROOT, [])
    assert result["n_inputs"] == 0
    assert result["generated_candidates"] == []
    assert result["explanation_units"] == []
    assert result["competition_sets"] == []
    assert result["hidden_candidate_drops"] == 0


def test_u4_legacy_remains_11_of_11_incomplete_without_retrofit():
    m = load_module(GENERATOR, "vesta_es4_u4")
    report = m.adjudicate_u4_legacy(ROOT)
    assert report["n_legacy_inputs"] == 11
    assert report["n_incomplete_fail_closed"] == 11
    assert report["n_complete_units"] == 0
    assert report["hidden_drops"] == 0
    assert report["u4_candidate_relabel_performed"] is False


def test_full_fixture_run_has_no_hidden_drops_and_is_deterministic(tmp_path):
    m = load_module(GENERATOR, "vesta_es4_full")
    first = m.run_es4(ROOT, tmp_path / "run1")
    second = m.run_es4(ROOT, tmp_path / "run2")
    assert first["fixture_digest"] == second["fixture_digest"]
    assert first["n_fixture_complete_units"] == 3
    assert first["n_fixture_competition_sets"] == 1
    assert first["hidden_candidate_drops"] == 0
    assert first["hidden_relation_drops"] == 0
    assert first["hidden_set_drops"] == 0
    assert first["silent_defaults_used"] == 0


def test_independent_verifier_passes_and_detects_provenance_mutation(tmp_path):
    generator = load_module(GENERATOR, "vesta_es4_for_verify")
    verifier = load_module(VERIFIER, "vesta_es4_verifier")
    out = tmp_path / "run"
    generator.run_es4(ROOT, out)
    report = verifier.audit(ROOT, out)
    assert report["status"] == "PASS"
    assert report["generator_module_imported"] is False
    candidate_path = out / "generated_es_aware_candidates.jsonl"
    rows = [json.loads(line) for line in candidate_path.read_text(encoding="utf-8").splitlines()]
    rows[0]["provenance_record_refs"] = ["forged-ref"]
    candidate_path.write_text("".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
    mutated = verifier.audit(ROOT, out)
    assert mutated["status"] == "FAIL"
    assert mutated["n_failed"] >= 1
