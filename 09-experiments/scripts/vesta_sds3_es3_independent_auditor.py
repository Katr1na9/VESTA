#!/usr/bin/env python3
"""Independent ES3 auditor. Deliberately does not import the ES3 issuer."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


GOVERNANCE_REL = Path(
    "09-experiments/governance/"
    "gate2-vesta-sds3-es3-es-aware-candidate-generation-capture-protocol-charter-v0.1.json"
)
DEFAULT_RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_SDS3_ES3_ES_AWARE_CANDIDATE_GENERATION_CAPTURE_PROTOCOL_CHARTER_v0.1"
)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def add(checks: list[dict[str, Any]], check_id: str, passed: bool, observed: Any = None) -> None:
    checks.append({"check_id": check_id, "status": "PASS" if passed else "FAIL", "observed": observed})


def audit(root: Path, result_dir: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    governance = read_json(root / GOVERNANCE_REL)

    add(checks, "ES3-GOV-1", governance.get("results_observed_before_freeze") is False)
    add(checks, "ES3-GOV-2", governance.get("entry_evidence_inspected_before_freeze") is True)
    add(checks, "ES3-GOV-3", governance.get("es4_outcomes_observed_before_freeze") is False)
    add(checks, "ES3-GOV-4", governance.get("deterministic") is True)
    pin_statuses = []
    for pin in governance.get("entry_pins", []):
        path = root / pin["path"]
        actual = sha256_file(path) if path.is_file() else None
        matched = actual == pin["sha256"]
        pin_statuses.append(matched)
        add(checks, f"PIN-{pin['pin_id']}", matched, actual)
    add(checks, "ES3-PIN-COUNT", len(pin_statuses) == 15, len(pin_statuses))

    required_files = [
        "es_aware_candidate_schema_charter.json",
        "field_provenance_and_derivation_rules.json",
        "es_aware_capture_protocol_charter.json",
        "competition_set_generation_preconditions.json",
        "anti_silent_default_and_shrink_shopping_rules.json",
        "zero_materialization_honesty_rules.json",
        "downstream_authorization_policy.json",
        "pin_validation.json",
        "claim_immutability_report.json",
        "naturalness_ceiling_obedience_report.json",
        "parallel_fence_report.json",
        "replay_report.json",
        "tdd_evidence.json",
        "test_report.json",
        "sds3_es3_gate_decision.json",
        "success_criterion.json",
    ]
    for name in required_files:
        add(checks, f"FILE-{name}", (result_dir / name).is_file())

    try:
        schema = read_json(result_dir / "es_aware_candidate_schema_charter.json")
        provenance = read_json(result_dir / "field_provenance_and_derivation_rules.json")
        capture = read_json(result_dir / "es_aware_capture_protocol_charter.json")
        competition = read_json(result_dir / "competition_set_generation_preconditions.json")
        anti = read_json(result_dir / "anti_silent_default_and_shrink_shopping_rules.json")
        zero = read_json(result_dir / "zero_materialization_honesty_rules.json")
        downstream = read_json(result_dir / "downstream_authorization_policy.json")
        pins = read_json(result_dir / "pin_validation.json")
        claims = read_json(result_dir / "claim_immutability_report.json")
        ceiling = read_json(result_dir / "naturalness_ceiling_obedience_report.json")
        parallel = read_json(result_dir / "parallel_fence_report.json")
        replay = read_json(result_dir / "replay_report.json")
        gate = read_json(result_dir / "sds3_es3_gate_decision.json")
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        add(checks, "ES3-JSON-LOAD", False, str(exc))
        n_failed = sum(row["status"] == "FAIL" for row in checks)
        return {
            "schema_version": "vesta.sds3.es3.independent-auditor-report.v0.1",
            "status": "MISMATCH",
            "issuer_module_imported": False,
            "n_checks": len(checks),
            "n_passed": len(checks) - n_failed,
            "n_failed": n_failed,
            "checks": checks,
        }

    es1_fields = {
        "explanation_unit_id", "candidate_id", "slot_kind", "slot_identity", "role_identity",
        "object_identity", "causal_or_temporal_position", "cardinality_constraint",
        "joint_truth_semantics", "relation_targets", "candidate_obligations", "scope_boundary",
        "source_pointers", "canonical_semantic_signature", "generation_protocol_id",
        "generation_protocol_version",
    }
    fields = set(schema.get("required_fields", []))
    add(checks, "ES3-SCHEMA-1", es1_fields.issubset(fields), sorted(fields))
    add(checks, "ES3-SCHEMA-2", fields == es1_fields | {"provenance_record_refs"}, sorted(fields))
    add(checks, "ES3-SCHEMA-3", schema.get("protocol_id") == "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1")
    add(checks, "ES3-SCHEMA-4", schema.get("version") == "1.0.0")
    add(checks, "ES3-SCHEMA-5", schema.get("legacy_protocol_compatibility", {}).get("retrofit_allowed") is False)

    rules = {row.get("field"): row for row in provenance.get("field_rules", [])}
    add(checks, "ES3-PROV-1", set(rules) == fields, sorted(rules))
    add(checks, "ES3-PROV-2", all(row.get("allowed_sealed_sources") for row in rules.values()))
    add(checks, "ES3-PROV-3", all(row.get("fail_closed_behavior") == "INCOMPLETE_FAIL_CLOSED" for row in rules.values()))
    add(checks, "ES3-PROV-4", all("GROUND_TRUTH" in row.get("forbidden_inferences", []) for row in rules.values()))
    add(checks, "ES3-PROV-5", all("SAT_OUTCOME" in row.get("forbidden_inferences", []) for row in rules.values()))
    add(checks, "ES3-PROV-6", provenance.get("special_constraints", {}).get("event_ordinal_alone_is_sufficient") is False)

    add(checks, "ES3-CAP-1", capture.get("authority_model") == "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY")
    add(checks, "ES3-CAP-2", capture.get("strict_timeline") == "T0<T1<T2<T3")
    add(checks, "ES3-CAP-3", capture.get("capture_performed") is False)
    add(checks, "ES3-CAP-4", capture.get("capture_before_es_aware_protocol_freeze_for_confirmatory_claims") == "FORBIDDEN")
    add(checks, "ES3-CAP-5", len(capture.get("future_capture_required_pins", [])) == 5)

    add(checks, "ES3-COMP-1", competition.get("competition_sets_constructed_in_es3") is False)
    add(checks, "ES3-COMP-2", competition.get("zero_complete_units_is_valid") is True)
    add(checks, "ES3-COMP-3", competition.get("zero_competition_sets_is_valid") is True)
    add(checks, "ES3-COMP-4", competition.get("shared_generation_batch_implies_rivalry") is False)
    add(checks, "ES3-COMP-5", competition.get("singleton_competition_set_forbidden") is True)

    forbidden = set(anti.get("forbidden_practices", []))
    for item in [
        "SILENT_SLOT_DEFAULT", "SILENT_CARDINALITY_DEFAULT", "SILENT_JOINT_TRUTH_DEFAULT",
        "SILENT_MUTEX_DEFAULT", "FIELD_SELECTION_TO_MAXIMIZE_FUTURE_CARD_SHRINK",
        "RETROFIT_U4_LEGACY_CANDIDATES", "ES2_INCOMPLETENESS_REASON_AS_FIELD_VALUE",
        "AUTHORITY_BEFORE_ES_AWARE_GENERATION", "U5_BEFORE_ES4_AND_STACK_FREEZE",
        "SHARED_BATCH_AS_RIVALRY",
    ]:
        add(checks, f"ES3-ANTI-{item}", item in forbidden)

    zero_keys = [
        "N_ES_AWARE_CANDIDATES_MATERIALIZED", "N_CAPTURES_PERFORMED",
        "N_EXPLANATION_UNITS_MATERIALIZED", "N_COMPETITION_SETS_MATERIALIZED",
        "N_U4_CANDIDATES_RELABELED",
    ]
    for key in zero_keys:
        add(checks, f"ES3-ZERO-{key}", zero.get(key) == 0, zero.get(key))
    add(checks, "ES3-ZERO-ES4", zero.get("ES4_GENERATOR_EXECUTED") is False)
    add(checks, "ES3-ZERO-U5", zero.get("U5_CAPTURE") is False)

    add(checks, "ES3-DOWN-1", downstream.get("SDS3_ES3_GATE") == "PASS_READY_FOR_ES4_GENERATOR")
    add(checks, "ES3-DOWN-2", downstream.get("gate_meaning") == "CHARTER_READY_NOT_ES4_AUTHORIZATION")
    add(checks, "ES3-DOWN-3", all(value is False for value in downstream.get("authorization", {}).values()))
    add(checks, "ES3-DOWN-4", downstream.get("u4_confirmatory_reuse_for_es_aware_effect") == "FORBIDDEN")

    add(checks, "ES3-PINS-REPORT", pins.get("status") == "MATCH" and pins.get("n_mismatch") == 0)
    add(checks, "ES3-CLAIM-ES2", claims.get("ES2_DIAGNOSTIC_INCOMPLETE_PRESERVED") is True)
    add(checks, "ES3-CLAIM-CS2", claims.get("CS2_E_PRESERVED") is True)
    add(checks, "ES3-CLAIM-EXEC", claims.get("EXEC_NARROW_NEGATIVE_PRESERVED") is True)
    add(checks, "ES3-CLAIM-N", claims.get("ES2_COMPLETE_UNIT_COUNT") == 0 and claims.get("ES2_COMPETITION_SET_COUNT") == 0)
    add(checks, "ES3-CEILING-1", ceiling.get("ES3_GENERATES_NATURAL_EVIDENCE") is False)
    add(checks, "ES3-CEILING-2", ceiling.get("ES3_PROVES_NATURAL_COMPETITION_EXISTS") is False)
    add(checks, "ES3-REPLAY", replay.get("status") == "MATCH")
    add(checks, "ES3-PARALLEL", all(value is False for key, value in parallel.items() if key not in {"schema_version", "STACK_UNCHANGED", "SDS_ENGINE_FROZEN"}))
    add(checks, "ES3-STACK", parallel.get("STACK_UNCHANGED") is True and parallel.get("SDS_ENGINE_FROZEN") is True)
    add(checks, "ES3-GATE-1", gate.get("SUCCESS_CRITERION") == "SUCCESS-A")
    add(checks, "ES3-GATE-2", gate.get("SDS3_ES3_GATE") == "PASS_READY_FOR_ES4_GENERATOR")
    add(checks, "ES3-GATE-3", gate.get("ES4_AUTHORIZED_BY_THIS_RESULT") is False)
    add(checks, "ES3-GATE-4", gate.get("U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT") is False)
    add(checks, "ES3-GATE-5", gate.get("STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT") is False)
    add(checks, "ES3-GATE-6", gate.get("AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT") is False)

    n_failed = sum(row["status"] == "FAIL" for row in checks)
    return {
        "schema_version": "vesta.sds3.es3.independent-auditor-report.v0.1",
        "status": "MATCH" if n_failed == 0 else "MISMATCH",
        "issuer_module_imported": False,
        "n_checks": len(checks),
        "n_passed": len(checks) - n_failed,
        "n_failed": n_failed,
        "checks": checks,
    }


def write_report(path: Path, report: dict[str, Any]) -> None:
    path.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--results", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    results = args.results.resolve() if args.results else root / DEFAULT_RESULT_REL
    report = audit(root, results)
    if args.write:
        write_report(results / "independent_auditor_report.json", report)
    print(json.dumps({key: report[key] for key in ["status", "n_checks", "n_passed", "n_failed", "issuer_module_imported"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
