#!/usr/bin/env python3
"""Issue the deterministic ES3 charter. This module performs no generation or capture."""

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
REVIEW_REL = Path(
    "08-writing/"
    "vesta-sds3-es3-es-aware-candidate-generation-capture-protocol-charter-review-packet-v0.1-20260805.md"
)
SCRIPT_REL = Path(
    "09-experiments/scripts/"
    "vesta_sds3_es3_es_aware_candidate_generation_capture_protocol_charter.py"
)
AUDITOR_REL = Path("09-experiments/scripts/vesta_sds3_es3_independent_auditor.py")
TEST_REL = Path(
    "09-experiments/tests/"
    "test_vesta_sds3_es3_es_aware_candidate_generation_capture_protocol_charter.py"
)


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_value(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def validate_pins(root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in governance["entry_pins"]:
        path = root / pin["path"]
        actual = sha256_file(path) if path.is_file() else None
        status = "MATCH" if actual == pin["sha256"] else "MISMATCH"
        rows.append(
            {
                "pin_id": pin["pin_id"],
                "path": pin["path"],
                "expected_sha256": pin["sha256"],
                "actual_sha256": actual,
                "status": status,
            }
        )
    n_mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {
        "schema_version": "vesta.sds3.es3.pin-validation.v0.1",
        "status": "MATCH" if n_mismatch == 0 else "MISMATCH",
        "n_pins": len(rows),
        "n_match": len(rows) - n_mismatch,
        "n_mismatch": n_mismatch,
        "checks": rows,
    }


def field_rule(field: str) -> dict[str, Any]:
    explicit_semantics = {
        "slot_kind",
        "slot_identity",
        "role_identity",
        "object_identity",
        "causal_or_temporal_position",
        "cardinality_constraint",
        "joint_truth_semantics",
        "relation_targets",
        "candidate_obligations",
        "scope_boundary",
    }
    deterministic = {
        "explanation_unit_id",
        "candidate_id",
        "source_pointers",
        "canonical_semantic_signature",
        "generation_protocol_id",
        "generation_protocol_version",
        "provenance_record_refs",
    }
    if field in explicit_semantics:
        derivation = "EXPLICIT_DECLARATION"
        sources = ["SEALED_EXPLANATORY_INTENT_RECORD", "SEALED_STRUCTURAL_ANNOTATION"]
    elif field in deterministic:
        derivation = "DETERMINISTIC_EXTRACT"
        sources = ["SEALED_PUBLIC_EVENT_BYTES", "SEALED_GENERATION_PROTOCOL_MANIFEST", "SEALED_PROVENANCE_RECORD"]
    else:
        derivation = "STRUCTURED_ANNOTATION_SEALED_BEFORE_OUTCOME_INSPECTION"
        sources = ["SEALED_STRUCTURAL_ANNOTATION"]
    forbidden = [
        "SAT_OUTCOME",
        "CHANNEL_APPLICABILITY",
        "CARD_SHRINK_OUTCOME",
        "AUTHORITY_OR_WITNESS_OUTCOME",
        "GROUND_TRUTH",
        "ATTACK_LABEL",
        "EVALUATOR_ORACLE",
        "FUTURE_SHRINK_FORESIGHT",
        "ES2_INCOMPLETENESS_REASON_AS_VALUE",
        "BATCH_MEMBERSHIP_AS_RIVALRY",
    ]
    if field in {"slot_kind", "slot_identity"}:
        forbidden.append("EVENT_ORDINAL_ALONE")
    return {
        "field": field,
        "allowed_sealed_sources": sources,
        "derivation_function_class": derivation,
        "forbidden_inferences": forbidden,
        "fail_closed_behavior": "INCOMPLETE_FAIL_CLOSED",
    }


def charter_documents(governance: dict[str, Any]) -> dict[str, Any]:
    required = list(governance["required_generation_fields"])
    schema = {
        "schema_version": "vesta.sds3.es3.es-aware-candidate-schema-charter.v1",
        "charter_role": "GENERATION_TIME_CONTRACT_NOT_MATERIALIZED_DATA",
        "protocol_id": "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1",
        "version": "1.0.0",
        "required_fields": required,
        "all_required_fields_written_at_generation_time": True,
        "inherits_es1_schema_pin": "b101c097214bce311a30bfa839f6936486e0c8f2585386e35cc6b3c066a53951",
        "slot_kind_enum": [
            "UNIQUE_OBJECT_SLOT",
            "UNIQUE_ROLE_SLOT",
            "UNIQUE_TEMPORAL_SLOT",
            "UNIQUE_CAUSAL_SLOT",
            "NONE_NONCOMPETITIVE",
            "UNDECLARED_FORBIDDEN_IN_ES2",
        ],
        "cardinality_constraint_enum": ["EXACTLY_ONE", "AT_MOST_ONE", "UNCONSTRAINED", "FORBIDDEN_SILENT_DEFAULT"],
        "joint_truth_semantics_enum": [
            "JOINTLY_SATISFIABLE_WITH",
            "MUTUALLY_EXCLUSIVE_WITH",
            "CONDITIONAL_RIVALRY_WITH",
            "INDEPENDENT_OF",
            "UNDECLARED_FORBIDDEN_IN_ES2",
        ],
        "scope_boundary_required_members": ["natural_scope_id", "coverage_mode"],
        "source_pointer_authority": "SEALED_PUBLIC_BYTES_ONLY",
        "provenance_record_refs_nonempty": True,
        "candidate_id_is_pointer_not_rivalry_evidence": True,
        "shared_batch_or_protocol_implies_rivalry": False,
        "legacy_protocol_compatibility": {
            "legacy_protocol_id": "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1",
            "legacy_remains_frozen": True,
            "legacy_is_non_es_complete": True,
            "superseded_for_es_aware_confirmatory_line": True,
            "retrofit_allowed": False,
        },
    }
    provenance = {
        "schema_version": "vesta.sds3.es3.field-provenance-and-derivation-rules.v1",
        "outcome_blind": True,
        "field_rules": [field_rule(field) for field in required],
        "special_constraints": {
            "slot_kind_and_slot_identity_basis": "SEALED_EXPLANATORY_INTENT_OR_SEALED_STRUCTURAL_ANNOTATION",
            "event_ordinal_alone_is_sufficient": False,
            "exactly_one_or_at_most_one_requires_explicit_sealed_basis": True,
            "joint_truth_and_relation_targets_are_declared_not_batch_inferred": True,
            "scope_boundary_binds": ["natural_scope_id", "coverage_mode"],
            "source_pointers": "SEALED_PUBLIC_BYTES_ONLY",
        },
    }
    capture = {
        "schema_version": "vesta.sds3.es3.es-aware-capture-protocol-charter.v1",
        "charter_only": True,
        "capture_performed": False,
        "authority_model": "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY",
        "strict_timeline": "T0<T1<T2<T3",
        "timeline": [
            {"time":"T0","event":"STACK_AND_ES_AWARE_PROTOCOL_FREEZE"},
            {"time":"T1","event":"CAPTURE_PROTOCOL_FREEZE"},
            {"time":"T2","event":"HELD_OUT_CAPTURE"},
            {"time":"T3","event":"BYTE_SEAL"},
        ],
        "future_capture_required_pins": [
            "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1",
            "VESTA-ES1-EXPLANATION-UNIT-SCHEMA",
            "VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1",
            "SENSOR_COVERAGE_RETENTION_PROTOCOL",
            "BLOCK_PARTITION_PROTOCOL",
        ],
        "capture_before_es_aware_protocol_freeze_for_confirmatory_claims": "FORBIDDEN",
        "u5_authorized_by_this_charter": False,
    }
    competition = {
        "schema_version": "vesta.sds3.es3.competition-set-generation-preconditions.v1",
        "competition_sets_constructed_in_es3": False,
        "es3_guarantee": "FUTURE_GENERATED_BYTES_CAN_BE_ADJUDICATED_BY_ES2_AND_ES1_COMPETITION_PROTOCOL_OR_FAIL_CLOSED",
        "later_positive_set_requires": [
            "TWO_OR_MORE_ES2_COMPLETE_UNITS",
            "SAME_SCOPE_BOUNDARY",
            "SAME_SLOT_IDENTITY",
            "RIVAL_CAPABLE_CARDINALITY_OR_EXPLICIT_JOINT_TRUTH",
        ],
        "zero_complete_units_is_valid": True,
        "zero_competition_sets_is_valid": True,
        "singleton_competition_set_forbidden": True,
        "shared_generation_batch_implies_rivalry": False,
        "outcome_blind": True,
    }
    anti = {
        "schema_version": "vesta.sds3.es3.anti-default-and-shrink-shopping-rules.v1",
        "forbidden_practices": [
            "SILENT_SLOT_DEFAULT",
            "SILENT_CARDINALITY_DEFAULT",
            "SILENT_JOINT_TRUTH_DEFAULT",
            "SILENT_MUTEX_DEFAULT",
            "FIELD_SELECTION_TO_MAXIMIZE_FUTURE_CARD_SHRINK",
            "RETROFIT_U4_LEGACY_CANDIDATES",
            "ES2_INCOMPLETENESS_REASON_AS_FIELD_VALUE",
            "AUTHORITY_BEFORE_ES_AWARE_GENERATION",
            "U5_BEFORE_ES4_AND_STACK_FREEZE",
            "SHARED_BATCH_AS_RIVALRY",
        ],
        "u4_role": "DIAGNOSTIC_REGRESSION_INCOMPLETENESS_FIXTURE_ONLY",
        "u4_confirmatory_denominator_for_es_aware_effect": False,
        "N_U4_CANDIDATES_RELABELED": 0,
        "fail_closed_on_missing_semantics": "INCOMPLETE_FAIL_CLOSED",
    }
    zero = {
        "schema_version": "vesta.sds3.es3.zero-materialization-honesty.v1",
        "honest_zero_is_valid_future_outcome": True,
        "N_ES_AWARE_CANDIDATES_MATERIALIZED": 0,
        "N_CAPTURES_PERFORMED": 0,
        "N_EXPLANATION_UNITS_MATERIALIZED": 0,
        "N_COMPETITION_SETS_MATERIALIZED": 0,
        "N_U4_CANDIDATES_RELABELED": 0,
        "ES4_GENERATOR_EXECUTED": False,
        "U5_CAPTURE": False,
    }
    downstream = {
        "schema_version": "vesta.sds3.es3.downstream-authorization-policy.v1",
        "SUCCESS_CRITERION": "SUCCESS-A",
        "SDS3_ES3_GATE": "PASS_READY_FOR_ES4_GENERATOR",
        "gate_meaning": "CHARTER_READY_NOT_ES4_AUTHORIZATION",
        "request_sequence": [
            "NEW_OWNER_WORK_ORDER_FOR_ES4_GENERATOR",
            "IF_ES4_VERIFIER_READY_THEN_NEW_OWNER_WORK_ORDER_FOR_ES_AWARE_STACK_FREEZE",
            "ONLY_AFTER_ACCEPTED_STACK_FREEZE_NEW_OWNER_WORK_ORDER_FOR_U5_HELD_OUT_CAPTURE",
            "THEN_ISOLATION_ES_MATERIALIZATION_COMPETITION_AUDIT",
            "ONLY_IF_N_COMPETITION_SETS_GT_ZERO_AUTHORITY_WITNESS_CHARTER_REQUESTABLE",
        ],
        "if_zero_sets": "HONEST_PARK_OR_MULTI_FACT_COMPLETENESS_TRACK_NO_FORCED_EXCLUSION_AUTHORITY",
        "u4_confirmatory_reuse_for_es_aware_effect": "FORBIDDEN",
        "authorization": dict(governance["authorization"]),
    }
    claims = {
        "schema_version": "vesta.sds3.es3.claim-immutability-report.v1",
        "status": "PRESERVED",
        "ES2_DIAGNOSTIC_INCOMPLETE_PRESERVED": True,
        "ES2_LEGACY_CANDIDATES_ACCOUNTED": 11,
        "ES2_INCOMPLETE_FAIL_CLOSED_COUNT": 11,
        "ES2_COMPLETE_UNIT_COUNT": 0,
        "ES2_COMPETITION_SET_COUNT": 0,
        "CS2_E_PRESERVED": True,
        "CS2_UNRESOLVED_COUNT": 11,
        "EXEC_NARROW_NEGATIVE_PRESERVED": True,
        "EXEC_SAT_TRANSITION": "11_TO_11",
        "rewrites_performed": False,
    }
    naturalness = {
        "schema_version": "vesta.sds3.es3.naturalness-ceiling-obedience.v1",
        "status": "PASS",
        "ES3_GENERATES_NATURAL_EVIDENCE": False,
        "ES3_PROVES_NATURAL_COMPETITION_EXISTS": False,
        "ES3_AUTHORIZES_CAPTURE": False,
        "U4_CONFIRMATORY_REUSE_FOR_ES_AWARE_EFFECT": False,
        "claim_ceiling": "PROTOCOL_CHARTER_READY_ONLY",
    }
    parallel = {
        "schema_version": "vesta.sds3.es3.parallel-fence-report.v1",
        "parallel_work_authorized": False,
        "ES4_GENERATOR_EXECUTED": False,
        "U5_CAPTURE": False,
        "STACK_FREEZE_EXECUTED": False,
        "AUTHORITY_WITNESS_BUILT": False,
        "SDS_ENGINE_RUN": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False,
        "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False,
        "COMMIT_PUSH_PR": False,
        "STACK_UNCHANGED": True,
        "SDS_ENGINE_FROZEN": True,
    }
    gate = {
        "schema_version": "vesta.sds3.es3.gate-decision.v0.1",
        "WORK_ORDER": "vesta-sds3-es3-es-aware-candidate-generation-capture-protocol-charter-v0.1",
        "SYSTEM_NAME": "VESTA",
        "SUCCESS_CRITERION": "SUCCESS-A",
        "ES2_PINNED": True,
        "ES2_DIAGNOSTIC_INCOMPLETE_PRESERVED": True,
        "CS2_E_PRESERVED": True,
        "EXEC_NARROW_NEGATIVE_PRESERVED": True,
        "ES_AWARE_CANDIDATE_SCHEMA_FROZEN": True,
        "FIELD_PROVENANCE_RULES_FROZEN": True,
        "CAPTURE_PROTOCOL_EXTENSIONS_FROZEN": True,
        "ANTI_SILENT_DEFAULT_EXPLICIT": True,
        "ANTI_SHRINK_SHOPPING_EXPLICIT": True,
        "ZERO_COMPLETE_UNITS_HONESTY_EXPLICIT": True,
        **governance["zero_materialization_register"],
        "AUTHORITY_WITNESS_BUILT": False,
        "SDS_ENGINE_RUN": False,
        "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False,
        "SDS3_ES3_GATE": "PASS_READY_FOR_ES4_GENERATOR",
        **governance["authorization"],
        "SDS_ENGINE_FROZEN": True,
        "STACK_UNCHANGED": True,
        "UPLOAD": "Reviewer #1 accept | request_revision | reject",
        "REQUEST": "Reviewer #1 accept | request_revision | reject",
    }
    success = {
        "schema_version": "vesta.sds3.es3.success-criterion.v0.1",
        "SUCCESS_CRITERION": "SUCCESS-A",
        "SDS3_ES3_GATE": "PASS_READY_FOR_ES4_GENERATOR",
        "meaning": "ES_AWARE_GENERATION_AND_FUTURE_CAPTURE_PROTOCOL_CHARTERS_COMPLETE_ZERO_EXECUTION",
        "ES4_AUTHORIZED_BY_THIS_RESULT": False,
        "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
    }
    return {
        "es_aware_candidate_schema_charter.json": schema,
        "field_provenance_and_derivation_rules.json": provenance,
        "es_aware_capture_protocol_charter.json": capture,
        "competition_set_generation_preconditions.json": competition,
        "anti_silent_default_and_shrink_shopping_rules.json": anti,
        "zero_materialization_honesty_rules.json": zero,
        "downstream_authorization_policy.json": downstream,
        "claim_immutability_report.json": claims,
        "naturalness_ceiling_obedience_report.json": naturalness,
        "parallel_fence_report.json": parallel,
        "sds3_es3_gate_decision.json": gate,
        "success_criterion.json": success,
    }


def issue_charters(root: Path, output_dir: Path) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    pins = validate_pins(root, governance)
    if pins["status"] != "MATCH":
        raise RuntimeError("ES3_BLOCKED_PIN_MISMATCH")
    first = charter_documents(governance)
    second = charter_documents(governance)
    first_hashes = {name: sha256_value(value) for name, value in sorted(first.items())}
    second_hashes = {name: sha256_value(value) for name, value in sorted(second.items())}
    replay = {
        "schema_version": "vesta.sds3.es3.replay-report.v0.1",
        "status": "MATCH" if first_hashes == second_hashes else "MISMATCH",
        "dual_in_memory_replay": True,
        "artifact_count": len(first_hashes),
        "run1_hashes": first_hashes,
        "run2_hashes": second_hashes,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, value in first.items():
        write_json(output_dir / name, value)
    write_json(output_dir / "pin_validation.json", pins)
    write_json(output_dir / "replay_report.json", replay)
    write_json(
        output_dir / "tdd_evidence.json",
        {
            "schema_version": "vesta.sds3.es3.tdd-evidence.v0.1",
            "red_command": "python -m pytest -q --basetemp .pytest_tmp_es3_red 09-experiments/tests/test_vesta_sds3_es3_es_aware_candidate_generation_capture_protocol_charter.py",
            "red_result": "EXPECTED_FAIL_7_FAILED_1_PASSED_MISSING_ISSUER_AND_AUDITOR",
            "green_command": "python -m pytest -q --basetemp .pytest_tmp_es3_green 09-experiments/tests/test_vesta_sds3_es3_es_aware_candidate_generation_capture_protocol_charter.py",
            "green_expected": "8_PASSED",
            "red_before_green": True,
        },
    )
    write_json(
        output_dir / "test_report.json",
        {
            "schema_version": "vesta.sds3.es3.test-report.v0.1",
            "es3_unit_tests_expected": 8,
            "es3_unit_tests_status": "PENDING_GREEN_EXECUTION",
            "upstream_regression_status": "PENDING",
        },
    )
    gate = first["sds3_es3_gate_decision.json"]
    return {
        "pin_validation": pins["status"],
        "replay": replay["status"],
        "SDS3_ES3_GATE": gate["SDS3_ES3_GATE"],
        **governance["zero_materialization_register"],
    }


def finalize_manifest(root: Path, output_dir: Path) -> dict[str, Any]:
    include = [root / GOVERNANCE_REL, root / SCRIPT_REL, root / AUDITOR_REL, root / TEST_REL, root / REVIEW_REL]
    include.extend(path for path in output_dir.iterdir() if path.is_file() and path.name != "sha256sums.json")
    rows = []
    for path in sorted(set(include), key=lambda item: item.relative_to(root).as_posix()):
        if not path.is_file():
            raise FileNotFoundError(path)
        rows.append(
            {
                "path": path.relative_to(root).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    manifest = {"schema_version": "vesta.sds3.es3.sha256sums.v0.1", "entries": rows}
    write_json(output_dir / "sha256sums.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--finalize-manifest", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.out.resolve() if args.out else root / DEFAULT_RESULT_REL
    if args.finalize_manifest:
        manifest = finalize_manifest(root, output)
        print(json.dumps({"manifest_entries": len(manifest["entries"])}, sort_keys=True))
    else:
        print(json.dumps(issue_charters(root, output), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
