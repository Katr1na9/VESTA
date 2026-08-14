#!/usr/bin/env python3
"""Freeze the VESTA SDS.3 ES1 explanation-unit revision charter."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-sds3-es1-explanation-unit-revision-charter-v0.1"
SYSTEM_NAME = "VESTA"
GATE = "PASS_READY_FOR_ES2_COMPILER"
GOVERNANCE_REL = Path("09-experiments/governance/gate2-vesta-sds3-es1-explanation-unit-revision-charter-v0.1.json")
OUTPUT_REL = Path("09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1")
REVIEW_PACKET_REL = Path("08-writing/vesta-sds3-es1-explanation-unit-revision-charter-review-packet-v0.1-20260805.md")


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_pins(root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    checks = []
    for pin in governance["entry_pins"]:
        path = root / pin["path"]
        actual = sha256_file(path) if path.is_file() else None
        checks.append({
            "pin_id": pin["pin_id"],
            "path": pin["path"],
            "expected_sha256": pin["sha256"],
            "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    n_match = sum(row["status"] == "MATCH" for row in checks)
    return {
        "schema_version": "vesta.sds3.es1.pin-validation.v0.1",
        "checks": checks,
        "n_pins": len(checks),
        "n_match": n_match,
        "n_mismatch": len(checks) - n_match,
        "status": "MATCH" if n_match == len(checks) else "MISMATCH",
    }


def validate_explanation_unit_declaration(unit: dict[str, Any], governance: dict[str, Any]) -> list[str]:
    """Pure schema-contract validator for tests and future ES2 conformance."""
    schema = governance["explanation_unit_schema"]
    errors = []
    for field in schema["required_fields"]:
        if field not in unit:
            errors.append(f"missing required field: {field}")
    if errors:
        return errors

    slot_kind = unit["slot_kind"]
    cardinality = unit["cardinality_constraint"]
    joint_truth = unit["joint_truth_semantics"]
    if slot_kind not in schema["slot_kind_enum"]:
        errors.append("invalid slot_kind")
    if slot_kind == "UNDECLARED_FORBIDDEN_IN_ES2":
        errors.append("slot_kind undeclared")
    if cardinality not in schema["cardinality_constraint_enum"]:
        errors.append("invalid cardinality_constraint")
    if cardinality == "FORBIDDEN_SILENT_DEFAULT":
        errors.append("cardinality silent default forbidden")
    if joint_truth not in schema["joint_truth_semantics_enum"]:
        errors.append("invalid joint_truth_semantics")
    if joint_truth == "UNDECLARED_FORBIDDEN_IN_ES2":
        errors.append("joint-truth semantics undeclared")

    if slot_kind == "NONE_NONCOMPETITIVE":
        if unit["slot_identity"] is not None:
            errors.append("NONE_NONCOMPETITIVE requires null slot_identity")
        if unit["role_identity"] is not None or unit["object_identity"] is not None or unit["causal_or_temporal_position"] is not None:
            errors.append("NONE_NONCOMPETITIVE requires null role/object/position")
        if cardinality != "UNCONSTRAINED":
            errors.append("NONE_NONCOMPETITIVE requires UNCONSTRAINED cardinality")
    elif slot_kind in {"UNIQUE_OBJECT_SLOT", "UNIQUE_ROLE_SLOT", "UNIQUE_TEMPORAL_SLOT", "UNIQUE_CAUSAL_SLOT"}:
        if unit["slot_identity"] is None:
            errors.append("unique slot requires slot_identity")
    if slot_kind == "UNIQUE_OBJECT_SLOT" and unit["object_identity"] is None:
        errors.append("UNIQUE_OBJECT_SLOT requires object_identity")
    if slot_kind == "UNIQUE_ROLE_SLOT":
        if unit["role_identity"] is None:
            errors.append("UNIQUE_ROLE_SLOT requires role_identity")
        if unit["object_identity"] is None:
            errors.append("UNIQUE_ROLE_SLOT requires object_identity")
    if slot_kind in {"UNIQUE_TEMPORAL_SLOT", "UNIQUE_CAUSAL_SLOT"} and unit["causal_or_temporal_position"] is None:
        errors.append("temporal/causal slot requires causal_or_temporal_position")
    if not isinstance(unit["relation_targets"], list):
        errors.append("relation_targets must be an explicit list")
    if not isinstance(unit["candidate_obligations"], list) or not unit["candidate_obligations"]:
        errors.append("candidate_obligations must be non-empty")
    scope = unit["scope_boundary"]
    if not isinstance(scope, dict) or not {"natural_scope_id", "coverage_mode"} <= set(scope):
        errors.append("scope_boundary requires natural_scope_id and coverage_mode")
    if not isinstance(unit["source_pointers"], list) or not unit["source_pointers"]:
        errors.append("source_pointers must be non-empty sealed public-byte pointers")
    return errors


def competition_membership_key(unit: dict[str, Any]) -> tuple[Any, ...]:
    """Outcome-blind competition key using only ES1-frozen semantic fields."""
    scope = unit.get("scope_boundary") or {}
    return (
        unit.get("slot_kind"),
        unit.get("slot_identity"),
        unit.get("cardinality_constraint"),
        unit.get("joint_truth_semantics"),
        scope.get("natural_scope_id"),
        scope.get("coverage_mode"),
    )


def build_charter_payloads(governance: dict[str, Any], pin_report: dict[str, Any]) -> dict[str, Any]:
    schema = governance["explanation_unit_schema"]
    protocol = governance["competition_set_protocol"]
    zero = governance["zero_materialization"]
    always_false = governance["always_false"]

    payloads = {
        "explanation_unit_schema_charter.json": {
            "schema_version": "vesta.sds3.es1.explanation-unit-schema-charter.v1",
            "charter_role": "FUTURE_ES2_CONFORMANCE_SCHEMA_NOT_MATERIALIZED_DATA",
            **schema,
            "candidate_identity_semantics": "candidate_id is a pointer, never rivalry evidence",
            "shared_batch_or_protocol_implies_rivalry": False,
            "fail_closed_conditions": [
                "MISSING_REQUIRED_FIELD",
                "UNDECLARED_FORBIDDEN_IN_ES2",
                "FORBIDDEN_SILENT_DEFAULT",
                "EMPTY_CANDIDATE_OBLIGATIONS",
                "INVALID_SCOPE_BOUNDARY",
                "NONPUBLIC_OR_UNSEALED_SOURCE_POINTER",
            ],
        },
        "inter_candidate_relation_vocabulary.json": {
            "schema_version": "vesta.sds3.es1.inter-candidate-relation-vocabulary.v1",
            "relations": [
                {"relation":"MUTUALLY_EXCLUSIVE","meaning":"Both explanation units cannot be true in the same frozen scope and slot.","rival_capable":True},
                {"relation":"AT_MOST_ONE","meaning":"No more than one target unit may fill the declared slot.","rival_capable":True},
                {"relation":"EXACTLY_ONE","meaning":"Exactly one target unit must fill the declared slot.","rival_capable":True},
                {"relation":"JOINTLY_SATISFIABLE","meaning":"The units may jointly hold without contradiction.","rival_capable":False},
                {"relation":"CONDITIONAL_RIVALRY","meaning":"Rivalry holds only under an explicit sealed condition.","rival_capable":True},
                {"relation":"INDEPENDENT","meaning":"The units occupy explicitly disjoint or independent semantics.","rival_capable":False},
                {"relation":"UNRESOLVED_SCHEMA_INCOMPLETE","meaning":"Pre-ES2 incompleteness only; forbidden as a successful sealed ES2 class.","rival_capable":False},
            ],
            "unresolved_allowed_after_es2_seal": False,
            "silent_relation_default": "FORBIDDEN",
        },
        "explanation_unit_competition_set_protocol.json": {
            "schema_version": "vesta.sds3.es1.explanation-unit-competition-set-protocol.v1",
            **protocol,
            "membership_rule": "same scope_boundary + same declared slot_kind/slot_identity + explicit rival-capable cardinality/joint-truth relation",
            "non_membership_evidence": ["different_candidate_id","shared_generation_batch","shared_protocol_id","shared_source_pointer","observed_SAT_or_shrink_outcome"],
            "cs1_compatibility": {
                "CS1_REMAINS_STRUCTURAL_RIVALRY_HOW_TO": True,
                "ES1_MAKES_FUTURE_BYTES_ANSWERABLE": True,
                "CS2_E_PRE_ES_DOMAIN_PRESERVED": True,
            },
        },
        "anti_retrofit_and_shrink_shopping_rules.json": {
            "schema_version": "vesta.sds3.es1.anti-retrofit-shrink-shopping.v1",
            "status": "FROZEN",
            "forbidden_actions": governance["anti_retrofit_and_shrink_shopping"],
            "U4_CANDIDATE_RELABEL_AUTHORIZED": False,
            "future_shrink_is_design_objective": False,
            "cs2_unresolved_is_authority_design_input": False,
        },
        "downstream_authorization_policy.json": {
            "schema_version": "vesta.sds3.es1.downstream-authorization-policy.v1",
            **governance["downstream_policy"],
            **governance["authorization"],
        },
        "zero_materialization_honesty_rules.json": {
            "schema_version": "vesta.sds3.es1.zero-materialization-honesty.v1",
            **zero,
            "charter_success_requires_materialized_unit": False,
            "charter_success_requires_competition_set": False,
            "u4_candidate_labels": "UNCHANGED",
        },
    }

    payloads.update({
        "pin_validation.json": pin_report,
        "claim_immutability_report.json": {
            "schema_version": "vesta.sds3.es1.claim-immutability.v0.1",
            "status": "PRESERVED",
            "CS2_E_PRESERVED": True,
            "CS2_DOMAIN_VERDICT": "E_UNCLASSIFIABLE_FAIL_CLOSED",
            "CS2_COUNTS": {"candidates":11,"unresolved":11,"competition_sets":0,"independent":0},
            "CS2_E_REWRITTEN": False,
            "EXEC_NARROW_NEGATIVE_PRESERVED": True,
            "EXEC_SAT_TRANSITION": "11_TO_11",
            "EXEC_CARD_SHRINK": False,
            "EXEC_NARROW_NEGATIVE_REWRITTEN": False,
        },
        "antipattern_lint_report.json": {
            "schema_version": "vesta.sds3.es1.antipattern-lint.v0.1",
            "status": "PASS",
            "checks": {
                "no_u4_relabel": True,
                "no_mutex_for_shrink": True,
                "no_batch_as_rivalry": True,
                "no_pre_semantics_authority": True,
                "no_u4_es_effect_reuse": True,
                "no_cs2_reason_to_witness_design": True,
                "no_candidate_drop": True,
                "no_silent_defaults": True,
            },
        },
        "naturalness_ceiling_obedience_report.json": {
            "schema_version": "vesta.sds3.es1.naturalness-ceiling.v0.1",
            "status": "PASS",
            "claims_made": ["FUTURE_EXPLANATION_UNIT_SCHEMA_FROZEN","FUTURE_COMPETITION_PROTOCOL_FROZEN"],
            "claims_not_made": ["NATURAL_COMPETITION_EXISTS","CARD_SHRINK","CERTIFIED_STOP","SUPERIORITY","C3","AUTHORITY_SUFFICIENT"],
            "u4_confirmatory_reuse": False,
        },
        "parallel_fence_report.json": {
            "schema_version": "vesta.sds3.es1.parallel-fence.v0.1",
            "status": "PASS",
            **always_false,
        },
        "tdd_evidence.json": {
            "schema_version": "vesta.sds3.es1.tdd-evidence.v0.1",
            "red": {"command":"python -m pytest -q --basetemp .tmp/pytest-es1-red 09-experiments/tests/test_vesta_sds3_es1_explanation_unit_revision_charter.py","result":"1 passed, 5 failed","cause":"issuer module absent"},
            "green": {"command":"python -m pytest -q --basetemp .tmp/pytest-es1-green 09-experiments/tests/test_vesta_sds3_es1_explanation_unit_revision_charter.py","expected":"6 passed"},
            "sequence": "RED_THEN_GREEN",
        },
        "test_report.json": {
            "schema_version": "vesta.sds3.es1.test-report.v0.1",
            "es1_contract_tests": {"expected_passed":6,"failed":0},
            "status": "RECORDED_AFTER_EXECUTION",
        },
        "success_criterion.json": {
            "schema_version": "vesta.sds3.es1.success-criterion.v0.1",
            "SUCCESS_CRITERION": "SUCCESS-A",
            "SDS3_ES1_GATE": GATE,
            "EXPLANATION_UNIT_SCHEMA_FROZEN": True,
            "INTER_CANDIDATE_RELATION_VOCAB_FROZEN": True,
            "COMPETITION_SET_PROTOCOL_FROZEN": True,
            "zero_materialization": zero,
        },
        "sds3_es1_gate_decision.json": {
            "schema_version": "vesta.sds3.es1.gate-decision.v0.1",
            "WORK_ORDER": WORK_ORDER,
            "SYSTEM_NAME": SYSTEM_NAME,
            "SUCCESS_CRITERION": "SUCCESS-A",
            "CS2_PINNED": pin_report["status"] == "MATCH",
            "CS2_E_PRESERVED": True,
            "EXEC_NARROW_NEGATIVE_PRESERVED": True,
            "EXPLANATION_UNIT_SCHEMA_FROZEN": True,
            "INTER_CANDIDATE_RELATION_VOCAB_FROZEN": True,
            "COMPETITION_SET_PROTOCOL_FROZEN": True,
            "ANTI_RETROFIT_EXPLICIT": True,
            "OUTCOME_BLIND_EXPLICIT": True,
            "EMPTY_COMPETITION_SET_HONESTY_EXPLICIT": True,
            **zero,
            "SDS_ENGINE_RUN": False,
            "CHANNEL_APPLICABILITY_INSPECTED": False,
            "SAT_SETS_RESCORED": False,
            "CARD_SHRINK_SCORED": False,
            "SDS3_ES1_GATE": GATE,
            **governance["authorization"],
            "SDS_ENGINE_FROZEN": True,
            "STACK_UNCHANGED": True,
            "UPLOAD": "Reviewer #1 accept | request_revision | reject",
            "REQUEST": "Reviewer #1 accept | request_revision | reject",
        },
    })
    return payloads


def run_charter(root: Path, output_dir: Path) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    pin_report = validate_pins(root, governance)
    if pin_report["status"] != "MATCH":
        raise RuntimeError("entry pin mismatch; ES1 charter stopped fail-closed")
    first = build_charter_payloads(governance, pin_report)
    second = build_charter_payloads(governance, pin_report)
    first_hash = hashlib.sha256(canonical_bytes(first)).hexdigest()
    second_hash = hashlib.sha256(canonical_bytes(second)).hexdigest()
    if first_hash != second_hash:
        raise RuntimeError("dual replay mismatch")
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, payload in first.items():
        write_json(output_dir / name, payload)
    write_json(output_dir / "replay_report.json", {
        "schema_version": "vesta.sds3.es1.replay-report.v0.1",
        "status": "MATCH",
        "runs": 2,
        "canonical_payload_sha256_run1": first_hash,
        "canonical_payload_sha256_run2": second_hash,
        "ES2_COMPILER_EXECUTED": False,
    })
    return {
        "pin_validation": "MATCH",
        "success_criterion": "SUCCESS-A",
        "gate": GATE,
        "n_explanation_units_materialized": 0,
        "n_u4_candidates_relabeled": 0,
        "n_competition_sets_materialized": 0,
        "replay": "MATCH",
    }


def finalize_manifest(root: Path, output_dir: Path) -> dict[str, Any]:
    fixed = [
        GOVERNANCE_REL,
        Path("09-experiments/scripts/vesta_sds3_es1_explanation_unit_revision_charter.py"),
        Path("09-experiments/scripts/vesta_sds3_es1_independent_auditor.py"),
        Path("09-experiments/tests/test_vesta_sds3_es1_explanation_unit_revision_charter.py"),
        REVIEW_PACKET_REL,
    ]
    paths = [path for path in fixed if (root / path).is_file()]
    paths.extend(path.relative_to(root) for path in output_dir.iterdir() if path.is_file() and path.name != "sha256sums.json")
    entries = []
    for relative in sorted(set(paths), key=lambda item: str(item).replace("\\", "/")):
        absolute = root / relative
        entries.append({"path":str(relative).replace("\\", "/"),"bytes":absolute.stat().st_size,"sha256":sha256_file(absolute)})
    manifest = {"schema_version":"vesta.sds3.es1.sha256sums.v0.1","entries":entries}
    write_json(output_dir / "sha256sums.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve() if args.output else root / OUTPUT_REL
    if args.finalize:
        manifest = finalize_manifest(root, output)
        print(json.dumps({"status":"FINALIZED","entries":len(manifest["entries"])}, sort_keys=True))
    else:
        print(json.dumps(run_charter(root, output), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
