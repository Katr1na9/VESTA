from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_QR1_PROSPECTIVE_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTRATION_EXTENSION_v0.1"
sys.path.insert(0, str(ROOT / "09-experiments/scripts"))
from vesta_pids_ht2e.constants import HT2_IMPLEMENTATION_VERSION, HT2_STACK_ID, QUESTION_TYPES
from vesta_pids_ht2e.question_registry import compile_question_registry
from vesta_pids_qr1_entrypoint import QR1IdentityError, compile_exact_qr1_slot


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_phase0_and_entry_pins():
    assert load("entry_pin_validation.json")["status"] == "MATCH"
    assert load("entry_pin_validation.json")["n_mismatch"] == 0
    assert load("phase0_freeze_manifest.json")["status"] == "FROZEN_PASS"
    assert load("phase0_freeze_manifest.json")["behavioral_reports_present_at_freeze"] is False


def test_registry_is_exact_additive_eight():
    registry = load("qr1_investigation_question_type_registry.json")
    delta = load("qr1_vs_ht1_registry_delta.json")
    assert registry["count"] == len(registry["entries"]) == 8
    assert tuple(e["question_type"] for e in registry["entries"]) == QUESTION_TYPES
    assert delta["additive_only"] and delta["added_types"] == ["PROVENANCE_AWARE_ROUTE_SURFACE"]
    assert delta["modified_historical_types"] == []


def test_new_stack_identity_and_isolation():
    assert HT2_IMPLEMENTATION_VERSION == "vesta.pids.ht2e.v0.1"
    assert HT2_STACK_ID == "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
    manifest = load("qr1_compiler_stack_manifest.json")
    assert manifest["status"] == "PASS"
    assert manifest["module_count"] == 15
    assert manifest["allowed_different_modules"] == ["constants.py", "question_registry.py"]
    assert sum(row["classification"] == "BYTE_IDENTICAL" for row in manifest["rows"]) == 13


def test_historical_stack_rejection_preserved():
    report = load("historical_ht2_v01_still_rejects_qs1_type_report.json")
    assert report["status"] == "PASS"
    assert report["slot_status"] == "INVALID_SLOT"
    assert report["diagnostic_codes"] == ["UNREGISTERED_QUESTION_TYPE"]
    assert report["question_type_preserved_in_rejected_object"]


def test_exact_new_stack_path():
    report = load("qr1_stack_accepts_exact_qs1_type_report.json")
    assert report["status"] == "PASS"
    assert report["slot_status"] == "VALID_SLOT"
    assert report["hypothesis_statuses"] == ["COMPLETE", "COMPLETE"]
    assert report["pairwise_relation"] == "COMPETING_EXCLUSIVE"
    assert report["competition_formation_status"] == "FORMED"
    assert report["competition_question_type"] == "PROVENANCE_AWARE_ROUTE_SURFACE"
    assert report["exact_identity_retained"]


def test_seven_type_nonregression_has_no_tolerance():
    report = load("seven_type_nonregression_report.json")
    assert report["status"] == "PASS" and report["n_pass"] == 7
    assert report["registry_hash_tolerance_used"] is False
    assert all(row["old_sha256"] == row["new_sha256"] and row["excluded_fields"] == [] for row in report["rows"])


def test_identity_laundering_controls():
    report = load("identity_laundering_absence_report.json")
    assert report["status"] == "PASS" and report["identity_laundering"] is False
    assert [row["attempted_question_type"] for row in report["rows"]] == ["CAUSAL_ROUTE", "OTHER_DECLARED"]
    assert all(row["rejected_before_compiler"] and row["diagnostic"] == "QR1_IDENTITY_LAUNDERING_FORBIDDEN" for row in report["rows"])


def test_qr1_entrypoint_rejects_wrong_declared_identity():
    fixture = load("qr1_exact_registration_fixture.json")["slot"]
    raw = {k: v for k, v in fixture.items() if k not in {
        "slot_key", "canonical_investigation_slot_id", "effective_competition_cardinality",
        "cardinality_authority_valid", "slot_status", "input_record_sha256",
        "field_accounting", "diagnostics", "compiled_slot_sha256",
    }}
    try:
        compile_exact_qr1_slot(raw, declared_mechanism_question_type="CAUSAL_ROUTE", question_registry=load("qr1_investigation_question_type_registry.json"), visibility_contract={"visibility_contract_id": "QR1_GT_BLIND_SYNTHETIC_v0.1"}, authority_registry={})
    except QR1IdentityError as exc:
        assert str(exc) == "QR1_IDENTITY_LAUNDERING_FORBIDDEN"
    else:
        raise AssertionError("laundered declared identity accepted")


def test_at_most_one_unchanged():
    report = load("cardinality_authority_unchanged_report.json")
    assert report["status"] == "PASS"
    assert report["byte_equivalent"] and report["module_byte_identical"]
    assert report["at_most_one_rewritten"] is False
    assert report["historical_result"] == report["qr1_result"]


def test_no_forbidden_activation_and_claim_ceiling():
    runtime = load("runtime_counter_report.json")
    assert [runtime[k] for k in (
        "n_va2r_activations", "n_mb3_runs", "n_mu1_natural_full_path_runs",
        "n_historical_ht1_overwrites", "n_historical_ht2_overwrites",
        "n_evaluator_runs", "n_orthrus_comparisons",
    )] == [0] * 7
    gate = load("vesta_pids_qr1_gate_decision.json")
    assert gate["success_criterion"] == "SUCCESS-A"
    assert gate["vesta_pids_qr1_gate"] == "PASS_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTERED"
    assert gate["va2r_requestable"] and gate["mb3_requestable"] is False
    assert gate["superiority_authorized"] is False and gate["fix_authorized_by_this_result"] is False


def test_independent_verifier():
    report = load("independent_verifier_report.json")
    assert report["status"] == "MATCH" and report["n_mismatch"] == 0
    assert report["n_match"] == report["n_checks"] == 18
    assert report["generator_module_imported"] is False
    assert report["historical_and_qr1_stacks_directly_invoked"]


def test_registry_compiler_rejects_missing_or_extra_types():
    registry = load("qr1_investigation_question_type_registry.json")
    missing = json.loads(json.dumps(registry))
    missing["entries"].pop()
    try:
        compile_question_registry(missing)
    except Exception as exc:
        assert "HT1_QUESTION_REGISTRY_DRIFT" in str(exc)
    else:
        raise AssertionError("missing type accepted")
    extra = json.loads(json.dumps(registry))
    extra["entries"].append({"question_type": "UNAUTHORIZED_EXTRA"})
    try:
        compile_question_registry(extra)
    except Exception as exc:
        assert "HT1_QUESTION_REGISTRY_DRIFT" in str(exc)
    else:
        raise AssertionError("extra type accepted")
