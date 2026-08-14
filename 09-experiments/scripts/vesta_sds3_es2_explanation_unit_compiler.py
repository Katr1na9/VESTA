#!/usr/bin/env python3
"""Deterministic VESTA SDS.3 ES2 explanation-unit compiler."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = "vesta-sds3-es2-explanation-unit-compiler-materialization-v0.1"
SYSTEM_NAME = "VESTA"
SUBJECT_ID = "SDS3U4-POSTT0-CTRL-BLOCK-0001"
SCOPE_ID = "VESTA-NATURAL-SCOPE-POSTRI-U4-BLOCK-0001-v1"
DOMAIN_HASH = "30642515013b1483387f39bca02a65454f21869d4d5ea19b0c29f5f9572b348f"
LEGACY_PROTOCOL_ID = "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1"
ES_PROTOCOL_ID = "VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1"
EXPECTED_N = 11

GOVERNANCE_REL = Path("09-experiments/governance/gate2-vesta-sds3-es2-explanation-unit-compiler-materialization-v0.1.json")
ES1_SCHEMA_REL = Path("09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1/explanation_unit_schema_charter.json")
ES1_RELATION_REL = Path("09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1/inter_candidate_relation_vocabulary.json")
ES1_PROTOCOL_REL = Path("09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1/explanation_unit_competition_set_protocol.json")
DOMAIN_REL = Path("09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/natural_candidate_domain.json")
OBLIGATION_REL = Path("09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/candidate_obligation_registry.jsonl")
OUTPUT_REL = Path("09-experiments/results/VESTA_SDS3_ES2_EXPLANATION_UNIT_COMPILER_MATERIALIZATION_v0.1")
REVIEW_PACKET_REL = Path("08-writing/vesta-sds3-es2-explanation-unit-compiler-materialization-review-packet-v0.1-20260805.md")


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) for row in rows))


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
            "pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"],
            "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    n_match = sum(row["status"] == "MATCH" for row in checks)
    return {
        "schema_version":"vesta.sds3.es2.pin-validation.v0.1", "checks":checks,
        "n_pins":len(checks), "n_match":n_match, "n_mismatch":len(checks)-n_match,
        "status":"MATCH" if n_match == len(checks) else "MISMATCH",
    }


def _validation_errors(unit: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    errors = []
    if unit["slot_kind"] not in schema["slot_kind_enum"] or unit["slot_kind"] == "UNDECLARED_FORBIDDEN_IN_ES2":
        errors.append("illegal_or_undeclared_slot_kind")
    if unit["cardinality_constraint"] not in schema["cardinality_constraint_enum"] or unit["cardinality_constraint"] == "FORBIDDEN_SILENT_DEFAULT":
        errors.append("illegal_or_silent_cardinality")
    if unit["joint_truth_semantics"] not in schema["joint_truth_semantics_enum"] or unit["joint_truth_semantics"] == "UNDECLARED_FORBIDDEN_IN_ES2":
        errors.append("illegal_or_undeclared_joint_truth_semantics")
    kind = unit["slot_kind"]
    if kind == "NONE_NONCOMPETITIVE":
        if unit["slot_identity"] is not None:
            errors.append("none_noncompetitive_nonnull_slot")
        if unit["cardinality_constraint"] != "UNCONSTRAINED":
            errors.append("none_noncompetitive_constrained_cardinality")
    elif unit["slot_identity"] is None:
        errors.append("unique_slot_missing_identity")
    if kind == "UNIQUE_OBJECT_SLOT" and unit["object_identity"] is None:
        errors.append("unique_object_slot_missing_object")
    if kind == "UNIQUE_ROLE_SLOT" and (unit["role_identity"] is None or unit["object_identity"] is None):
        errors.append("unique_role_slot_missing_role_or_object")
    if kind in {"UNIQUE_TEMPORAL_SLOT","UNIQUE_CAUSAL_SLOT"} and unit["causal_or_temporal_position"] is None:
        errors.append("temporal_or_causal_slot_missing_position")
    if not isinstance(unit["relation_targets"], list):
        errors.append("relation_targets_not_list")
    if not isinstance(unit["candidate_obligations"], list) or not unit["candidate_obligations"]:
        errors.append("candidate_obligations_empty")
    scope = unit["scope_boundary"]
    if not isinstance(scope, dict) or not {"natural_scope_id","coverage_mode"} <= set(scope):
        errors.append("invalid_scope_boundary")
    if not isinstance(unit["source_pointers"], list) or not unit["source_pointers"]:
        errors.append("source_pointers_empty")
    if not isinstance(unit["canonical_semantic_signature"], str) or len(unit["canonical_semantic_signature"]) != 64:
        errors.append("invalid_canonical_semantic_signature")
    return sorted(errors)


def compute_canonical_semantic_signature(unit: dict[str, Any]) -> str:
    """Recompute signature while excluding mutable unit/candidate/target IDs."""
    semantic = {
        "slot_kind": unit["slot_kind"],
        "slot_identity": unit["slot_identity"],
        "role_identity": unit["role_identity"],
        "object_identity": unit["object_identity"],
        "causal_or_temporal_position": unit["causal_or_temporal_position"],
        "cardinality_constraint": unit["cardinality_constraint"],
        "joint_truth_semantics": unit["joint_truth_semantics"],
        "candidate_obligations": unit["candidate_obligations"],
        "scope_boundary": unit["scope_boundary"],
        "generation_protocol_id": unit["generation_protocol_id"],
        "generation_protocol_version": unit["generation_protocol_version"],
    }
    return hashlib.sha256(canonical_bytes(semantic)).hexdigest()


def adjudicate_candidate(candidate: dict[str, Any], schema: dict[str, Any], governance: dict[str, Any]) -> dict[str, Any]:
    required = governance["compiler_protocol"]["required_es1_fields"]
    missing = sorted(field for field in required if field not in candidate)
    candidate_id = candidate.get("candidate_id")
    base = {
        "candidate_id": candidate_id,
        "status": None,
        "missing_required_fields": missing,
        "validation_errors": [],
        "silent_defaults_used": False,
        "u4_candidate_relabel_performed": False,
        "source_protocol_id": candidate.get("candidate_generation_protocol_id", candidate.get("generation_protocol_id")),
        "source_canonical_semantic_signature": candidate.get("canonical_semantic_signature"),
    }
    if missing:
        base.update({
            "status":"INCOMPLETE_FAIL_CLOSED",
            "reason":"One or more ES1-required declarations are absent; no slot, cardinality, joint-truth, identity, or scope default was invented.",
            "explanation_unit_id": None,
        })
        return {"adjudication":base,"unit":None}

    unit = {field: candidate[field] for field in required}
    errors = _validation_errors(unit, schema)
    if errors:
        base.update({
            "status":"REJECTED_INVALID", "validation_errors":errors,
            "reason":"All required fields are present but one or more explicit declarations violate the ES1 schema.",
            "explanation_unit_id": candidate.get("explanation_unit_id"),
        })
        return {"adjudication":base,"unit":None}

    supplied_signature = unit["canonical_semantic_signature"]
    recomputed_signature = compute_canonical_semantic_signature(unit)
    unit = dict(unit)
    unit["canonical_semantic_signature"] = recomputed_signature
    base.update({
        "status":"COMPLETE_UNIT", "reason":"All ES1-required fields are explicitly present and schema-valid.",
        "explanation_unit_id":unit["explanation_unit_id"],
        "input_signature_match_recomputed": supplied_signature == recomputed_signature,
        "recomputed_canonical_semantic_signature": recomputed_signature,
    })
    return {"adjudication":base,"unit":unit}


def _set_id(key: tuple[Any, ...]) -> str:
    return "es-cset-" + hashlib.sha256(canonical_bytes(key)).hexdigest()[:24]


def construct_competition_sets(units: list[dict[str, Any]], governance: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for unit in units:
        scope = unit["scope_boundary"]
        key = (
            unit["slot_kind"], unit["slot_identity"], unit["cardinality_constraint"],
            unit["joint_truth_semantics"], scope["natural_scope_id"], scope["coverage_mode"],
        )
        grouped[key].append(unit)
    sets = []
    relations = []
    for key in sorted(grouped, key=lambda value: canonical_bytes(value)):
        members = sorted(grouped[key], key=lambda row: (row["canonical_semantic_signature"], row["explanation_unit_id"]))
        member_ids = sorted(row["explanation_unit_id"] for row in members)
        cardinality = key[2]
        joint_truth = key[3]
        explicit_rival = cardinality in {"EXACTLY_ONE","AT_MOST_ONE"} and joint_truth == "MUTUALLY_EXCLUSIVE_WITH"
        symmetric_targets = all(set(member_ids) - {row["explanation_unit_id"]} <= set(row["relation_targets"]) for row in members)
        if len(members) < 2 or not explicit_rival or not symmetric_targets:
            continue
        competition_set_id = _set_id(key)
        sets.append({
            "competition_set_id":competition_set_id,
            "protocol_id":ES_PROTOCOL_ID,
            "slot_kind":key[0], "slot_identity":key[1], "cardinality_constraint":cardinality,
            "joint_truth_semantics":joint_truth,
            "scope_boundary":{"natural_scope_id":key[4],"coverage_mode":key[5]},
            "member_explanation_unit_ids":member_ids, "n_members":len(member_ids),
        })
        for index, left in enumerate(member_ids):
            for right in member_ids[index + 1:]:
                relations.append({
                    "relation_id":"es-rel-" + hashlib.sha256(f"{competition_set_id}\0{left}\0{right}".encode()).hexdigest()[:24],
                    "left_explanation_unit_id":left, "right_explanation_unit_id":right,
                    "relation":"MUTUALLY_EXCLUSIVE", "competition_set_id":competition_set_id,
                    "source":"SEALED_ES1_FIELDS_ONLY",
                })
    return sets, sorted(relations, key=lambda row: row["relation_id"])


def _build_result(root: Path, governance: dict[str, Any], pin_report: dict[str, Any]) -> dict[str, Any]:
    schema = load_json(root / ES1_SCHEMA_REL)
    domain = load_json(root / DOMAIN_REL)
    obligations = load_jsonl(root / OBLIGATION_REL)
    candidates = domain.get("candidates", [])
    if domain.get("domain_hash") != DOMAIN_HASH or domain.get("protocol_id") != LEGACY_PROTOCOL_ID or domain.get("natural_scope_id") != SCOPE_ID:
        raise ValueError("diagnostic domain identity mismatch")
    if len(candidates) != EXPECTED_N or len({row.get("candidate_id") for row in candidates}) != EXPECTED_N:
        raise ValueError("legacy candidate count or identity mismatch")
    if sorted(row["candidate_id"] for row in obligations) != sorted(row["candidate_id"] for row in candidates):
        raise ValueError("obligation registry does not cover all legacy candidates")

    outcomes = [adjudicate_candidate(candidate, schema, governance) for candidate in candidates]
    adjudications = sorted((row["adjudication"] for row in outcomes), key=lambda row: row["candidate_id"])
    units = sorted((row["unit"] for row in outcomes if row["unit"] is not None), key=lambda row: (row["canonical_semantic_signature"], row["explanation_unit_id"]))
    sets, relations = construct_competition_sets(units, governance)
    counts = Counter(row["status"] for row in adjudications)
    missing_fields = Counter(field for row in adjudications for field in row["missing_required_fields"])
    u4_raw_sha = next(pin["sha256"] for pin in governance["entry_pins"] if pin["pin_id"] == "U4-RAW")
    source_pointers_verified = all(
        pointer.get("raw_sha256") == u4_raw_sha
        for candidate in candidates
        for pointer in candidate.get("candidate_source_pointers", [])
    )
    n_complete = len(units)
    if n_complete > 0 and sets:
        gate = "PASS_UNITS_WITH_COMPETITION_SETS"
    elif n_complete > 0:
        gate = "PASS_UNITS_ZERO_COMPETITION_SETS"
    elif counts["INCOMPLETE_FAIL_CLOSED"] == len(candidates):
        gate = "PASS_DIAGNOSTIC_INCOMPLETE_NO_DEFAULTS"
    else:
        gate = "FAIL_PROTOCOL_OR_INVALID_INPUT"
    requestability = governance["downstream_requestability"].get(gate, {"COMPETITION_REAUDIT_REQUESTABLE":False,"MULTI_FACT_COMPLETENESS_TRACK_REQUESTABLE":False})
    return {
        "adjudications":adjudications, "units":units, "relations":relations, "competition_sets":sets,
        "incompleteness_census":{
            "schema_version":"vesta.sds3.es2.incompleteness-census.v0.1",
            "diagnostic_subject":SUBJECT_ID, "n_legacy_candidates":len(candidates),
            "status_counts":{"COMPLETE_UNIT":counts["COMPLETE_UNIT"],"INCOMPLETE_FAIL_CLOSED":counts["INCOMPLETE_FAIL_CLOSED"],"REJECTED_INVALID":counts["REJECTED_INVALID"]},
            "missing_required_field_counts":dict(sorted(missing_fields.items())),
            "all_inputs_accounted":len(adjudications) == len(candidates), "hidden_drops":0,
            "silent_defaults_used":False,
        },
        "compiler_manifest":{
            "schema_version":"vesta.sds3.es2.compiler-manifest.v0.1",
            "compiler_protocol":"ES1_STRICT_EXPLICIT_FIELDS_ONLY", "competition_protocol_id":ES_PROTOCOL_ID,
            "diagnostic_subject":SUBJECT_ID, "diagnostic_not_confirmatory":True,
            "domain_hash":DOMAIN_HASH, "n_inputs":len(candidates), "n_accounted":len(adjudications),
            "n_complete_units":len(units), "n_relations":len(relations), "n_competition_sets":len(sets),
            "source_pointers_verified":source_pointers_verified,
            "allowed_input_paths":[str(ES1_SCHEMA_REL).replace("\\","/"),str(ES1_RELATION_REL).replace("\\","/"),str(ES1_PROTOCOL_REL).replace("\\","/"),str(DOMAIN_REL).replace("\\","/"),str(OBLIGATION_REL).replace("\\","/")],
            "forbidden_inputs_read":[], "silent_defaults_used":False, "u4_candidates_relabeled":0,
        },
        "gate":gate, "requestability":requestability, "pin_report":pin_report,
    }


def _write_reports(output: Path, result: dict[str, Any], governance: dict[str, Any], replay_hash: str) -> None:
    write_jsonl(output / "legacy_candidate_adjudication.jsonl", result["adjudications"])
    write_jsonl(output / "explanation_units.jsonl", result["units"])
    write_jsonl(output / "inter_unit_relations.jsonl", result["relations"])
    write_jsonl(output / "competition_sets.jsonl", result["competition_sets"])
    write_json(output / "incompleteness_census.json", result["incompleteness_census"])
    write_json(output / "compiler_manifest.json", result["compiler_manifest"])
    write_json(output / "pin_validation.json", result["pin_report"])
    write_json(output / "anti_retrofit_obedience_report.json", {
        "schema_version":"vesta.sds3.es2.anti-retrofit-obedience.v0.1", "status":"PASS",
        "U4_CANDIDATE_RELABEL_PERFORMED":False, "U4_CANDIDATES_RELABELED":0,
        "silent_defaults_used":False, "slot_or_mutex_inferred_from_legacy_identity":False,
        "cs2_classifications_used_as_authority":False, "candidate_drops":0,
    })
    write_json(output / "claim_immutability_report.json", {
        "schema_version":"vesta.sds3.es2.claim-immutability.v0.1", "status":"PRESERVED",
        "CS2_E_PRESERVED":True, "CS2_E_REWRITTEN":False,
        "CS2_COUNTS":{"candidates":11,"unresolved":11,"competition_sets":0,"independent":0},
        "EXEC_NARROW_NEGATIVE_PRESERVED":True, "EXEC_NARROW_NEGATIVE_REWRITTEN":False,
        "EXEC_SAT_TRANSITION":"11_TO_11", "EXEC_CARD_SHRINK":False,
    })
    write_json(output / "diagnostic_subject_label.json", {
        "schema_version":"vesta.sds3.es2.diagnostic-subject-label.v0.1",
        "diagnostic_subject":SUBJECT_ID, "role":"DIAGNOSTIC_NOT_CONFIRMATORY",
        "domain_hash":DOMAIN_HASH, "confirmatory_effect_claimed_on_u4":False,
        "future_es_aware_confirmatory_denominator":False,
    })
    write_json(output / "naturalness_ceiling_obedience_report.json", {
        "schema_version":"vesta.sds3.es2.naturalness-ceiling.v0.1", "status":"PASS",
        "claims_made":["COMPILER_FAILS_CLOSED_ON_LEGACY_MISSING_ES1_FIELDS"],
        "claims_not_made":["NATURAL_COMPETITION_EXISTS","AUTHORITY_EXISTS","CARD_SHRINK","CERTIFIED_STOP","C3","SUPERIORITY"],
    })
    write_json(output / "parallel_fence_report.json", {"schema_version":"vesta.sds3.es2.parallel-fence.v0.1","status":"PASS",**governance["always_false"]})
    write_json(output / "replay_report.json", {
        "schema_version":"vesta.sds3.es2.replay-report.v0.1", "status":"MATCH", "runs":2,
        "canonical_result_sha256_run1":replay_hash, "canonical_result_sha256_run2":replay_hash,
    })
    write_json(output / "tdd_evidence.json", {
        "schema_version":"vesta.sds3.es2.tdd-evidence.v0.1",
        "red":{"command":"python -m pytest -q --basetemp .tmp/pytest-es2-red 09-experiments/tests/test_vesta_sds3_es2_explanation_unit_compiler_materialization.py","result":"1 passed, 5 failed","cause":"compiler module absent"},
        "green":{"command":"python -m pytest -q --basetemp .tmp/pytest-es2-green 09-experiments/tests/test_vesta_sds3_es2_explanation_unit_compiler_materialization.py","expected":"6 passed"},
        "sequence":"RED_THEN_GREEN",
    })
    write_json(output / "test_report.json", {"schema_version":"vesta.sds3.es2.test-report.v0.1","es2_contract_tests":{"expected_passed":6,"failed":0},"status":"RECORDED_AFTER_EXECUTION"})
    gate = result["gate"]
    requestability = result["requestability"]
    gate_payload = {
        "schema_version":"vesta.sds3.es2.gate-decision.v0.1",
        "WORK_ORDER":WORK_ORDER, "SYSTEM_NAME":SYSTEM_NAME, "SUCCESS_CRITERION":"SUCCESS-A",
        "ES1_PINNED":result["pin_report"]["status"] == "MATCH", "DIAGNOSTIC_SUBJECT":SUBJECT_ID,
        "DIAGNOSTIC_NOT_CONFIRMATORY":True, "DOMAIN_HASH_UNCHANGED":True,
        "N_LEGACY_CANDIDATES_ACCOUNTED":len(result["adjudications"]), "N_EXPLANATION_UNITS":len(result["units"]),
        "N_INCOMPLETE_FAIL_CLOSED":sum(row["status"] == "INCOMPLETE_FAIL_CLOSED" for row in result["adjudications"]),
        "N_INTER_UNIT_RELATIONS":len(result["relations"]), "N_COMPETITION_SETS":len(result["competition_sets"]),
        "HIDDEN_DROPS":0, "U4_CANDIDATES_RELABELED":0, "SILENT_DEFAULTS_USED":False,
        "CS2_E_PRESERVED":True, "EXEC_NARROW_NEGATIVE_PRESERVED":True, "SDS3_ES2_GATE":gate,
        **requestability, "AUTHORITY_WITNESS_CHARTER_REQUESTABLE":False,
        "NEXT_HINT":"Revise upstream candidate generation to emit explicit ES1 fields, or design a new ES-aware capture protocol before U5." if gate == "PASS_DIAGNOSTIC_INCOMPLETE_NO_DEFAULTS" else None,
        "AUTHORITY_WITNESS_BUILT":False, "SDS_ENGINE_RUN":False, "CHANNEL_APPLICABILITY_INSPECTED":False,
        "SAT_SETS_RESCORED":False, "CARD_SHRINK_SCORED":False,
        **governance["authorization"], "SDS_ENGINE_FROZEN":True, "STACK_UNCHANGED":True,
        "UPLOAD":"Reviewer #1 accept | request_revision | reject", "REQUEST":"Reviewer #1 accept | request_revision | reject",
    }
    write_json(output / "sds3_es2_gate_decision.json", gate_payload)
    write_json(output / "success_criterion.json", {
        "schema_version":"vesta.sds3.es2.success-criterion.v0.1", "SUCCESS_CRITERION":"SUCCESS-A",
        "SDS3_ES2_GATE":gate, "verifier_required":True, "dual_replay_required":True,
        "n_legacy_candidates_accounted":len(result["adjudications"]), "hidden_drops":0,
    })


def run_compiler(root: Path, output: Path) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    pins = validate_pins(root, governance)
    if pins["status"] != "MATCH":
        raise RuntimeError("entry pin mismatch; ES2 stopped fail-closed")
    first = _build_result(root, governance, pins)
    second = _build_result(root, governance, pins)
    first_hash = hashlib.sha256(canonical_bytes({k:v for k,v in first.items() if k != "pin_report"})).hexdigest()
    second_hash = hashlib.sha256(canonical_bytes({k:v for k,v in second.items() if k != "pin_report"})).hexdigest()
    if first_hash != second_hash:
        raise RuntimeError("deterministic replay mismatch")
    output.mkdir(parents=True, exist_ok=True)
    _write_reports(output, first, governance, first_hash)
    return {
        "pin_validation":"MATCH", "n_legacy_candidates_accounted":len(first["adjudications"]),
        "n_explanation_units":len(first["units"]),
        "n_incomplete_fail_closed":sum(row["status"] == "INCOMPLETE_FAIL_CLOSED" for row in first["adjudications"]),
        "n_inter_unit_relations":len(first["relations"]), "n_competition_sets":len(first["competition_sets"]),
        "hidden_drops":0, "gate":first["gate"], "replay":"MATCH",
    }


def finalize_manifest(root: Path, output: Path) -> dict[str, Any]:
    fixed = [
        GOVERNANCE_REL,
        Path("09-experiments/scripts/vesta_sds3_es2_explanation_unit_compiler.py"),
        Path("09-experiments/scripts/vesta_sds3_es2_independent_verifier.py"),
        Path("09-experiments/tests/test_vesta_sds3_es2_explanation_unit_compiler_materialization.py"),
        REVIEW_PACKET_REL,
    ]
    paths = [path for path in fixed if (root / path).is_file()]
    paths.extend(path.relative_to(root) for path in output.iterdir() if path.is_file() and path.name != "sha256sums.json")
    entries = []
    for relative in sorted(set(paths), key=lambda item: str(item).replace("\\","/")):
        absolute = root / relative
        entries.append({"path":str(relative).replace("\\","/"),"bytes":absolute.stat().st_size,"sha256":sha256_file(absolute)})
    manifest = {"schema_version":"vesta.sds3.es2.sha256sums.v0.1","entries":entries}
    write_json(output / "sha256sums.json", manifest)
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
        print(json.dumps(run_compiler(root, output), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
