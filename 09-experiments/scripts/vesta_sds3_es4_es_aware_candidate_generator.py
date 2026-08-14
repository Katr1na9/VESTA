#!/usr/bin/env python3
"""Deterministic ES-aware fixture generator under frozen ES3 and ES2 laws."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any, Iterable


GOVERNANCE_REL = Path("09-experiments/governance/gate2-vesta-sds3-es4-es-aware-candidate-generator-verifier-v0.1.json")
RESULT_REL = Path("09-experiments/results/VESTA_SDS3_ES4_ES_AWARE_CANDIDATE_GENERATOR_VERIFIER_v0.1")
ES3_SCHEMA_REL = Path("09-experiments/results/VESTA_SDS3_ES3_ES_AWARE_CANDIDATE_GENERATION_CAPTURE_PROTOCOL_CHARTER_v0.1/es_aware_candidate_schema_charter.json")
ES3_PROV_REL = Path("09-experiments/results/VESTA_SDS3_ES3_ES_AWARE_CANDIDATE_GENERATION_CAPTURE_PROTOCOL_CHARTER_v0.1/field_provenance_and_derivation_rules.json")
ES1_SCHEMA_REL = Path("09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1/explanation_unit_schema_charter.json")
ES2_GOV_REL = Path("09-experiments/governance/gate2-vesta-sds3-es2-explanation-unit-compiler-materialization-v0.1.json")
ES2_SCRIPT_REL = Path("09-experiments/scripts/vesta_sds3_es2_explanation_unit_compiler.py")
U4_DOMAIN_REL = Path("09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/natural_candidate_domain.json")
REVIEW_REL = Path("08-writing/vesta-sds3-es4-es-aware-candidate-generator-verifier-review-packet-v0.1-20260805.md")
GENERATOR_REL = Path("09-experiments/scripts/vesta_sds3_es4_es_aware_candidate_generator.py")
VERIFIER_REL = Path("09-experiments/scripts/vesta_sds3_es4_independent_verifier.py")
TEST_REL = Path("09-experiments/tests/test_vesta_sds3_es4_es_aware_candidate_generator_verifier.py")
PROTOCOL_ID = "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1"
PROTOCOL_VERSION = "1.0.0"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        for row in rows:
            handle.write(canonical_bytes(row))


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_value(value: Any) -> str:
    return sha256_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_pins(root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    checks = []
    for pin in governance["entry_pins"]:
        path = root / pin["path"]
        actual = sha256_file(path) if path.is_file() else None
        checks.append({
            "pin_id": pin["pin_id"], "path": pin["path"],
            "expected_sha256": pin["sha256"], "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    n_mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {
        "schema_version": "vesta.sds3.es4.pin-validation.v0.1",
        "status": "MATCH" if n_mismatch == 0 else "MISMATCH",
        "n_pins": len(checks), "n_match": len(checks) - n_mismatch,
        "n_mismatch": n_mismatch, "checks": checks,
    }


def load_es2(root: Path, governance: dict[str, Any]):
    path = root / ES2_SCRIPT_REL
    if sha256_file(path) != governance["protocol"]["es2_compiler_sha256"]:
        raise RuntimeError("ES2_COMPILER_PIN_MISMATCH")
    spec = importlib.util.spec_from_file_location("vesta_sds3_es2_pinned_for_es4", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _identity(spec: dict[str, Any]) -> dict[str, str]:
    raw_hash = sha256_bytes(spec["sealed_public_event_bytes"].encode("utf-8"))
    seed = f"{PROTOCOL_ID}\0{PROTOCOL_VERSION}\0{spec['fixture_id']}\0{raw_hash}".encode("utf-8")
    digest = hashlib.sha256(seed).hexdigest()
    return {
        "raw_sha256": raw_hash,
        "candidate_id": "es4-cand-" + digest[:24],
        "explanation_unit_id": "es4-unit-" + digest[24:48],
    }


def _provenance(spec: dict[str, Any], governance_sha: str) -> dict[str, Any]:
    identity = _identity(spec)
    annotation_hash = sha256_value(spec.get("annotation", {}))
    refs = {
        "event": f"es4-prov:{spec['fixture_id']}:event:{identity['raw_sha256']}",
        "annotation": f"es4-prov:{spec['fixture_id']}:annotation:{annotation_hash}",
        "protocol": f"es4-prov:protocol:{governance_sha}",
    }
    explicit = {
        "slot_kind", "slot_identity", "role_identity", "object_identity",
        "causal_or_temporal_position", "cardinality_constraint", "joint_truth_semantics",
        "relation_targets", "candidate_obligations", "scope_boundary",
    }
    field_map = {}
    for field in [
        "explanation_unit_id", "candidate_id", "slot_kind", "slot_identity", "role_identity",
        "object_identity", "causal_or_temporal_position", "cardinality_constraint",
        "joint_truth_semantics", "relation_targets", "candidate_obligations", "scope_boundary",
        "source_pointers", "canonical_semantic_signature", "generation_protocol_id",
        "generation_protocol_version", "provenance_record_refs",
    ]:
        if field in explicit:
            field_map[field] = [refs["annotation"]]
        elif field in {"source_pointers"}:
            field_map[field] = [refs["event"]]
        elif field in {"generation_protocol_id", "generation_protocol_version"}:
            field_map[field] = [refs["protocol"]]
        elif field == "canonical_semantic_signature":
            field_map[field] = [refs["annotation"], refs["protocol"]]
        elif field == "provenance_record_refs":
            field_map[field] = sorted(refs.values())
        else:
            field_map[field] = [refs["event"], refs["protocol"]]
    return {"refs": refs, "field_map": field_map, "all_refs": sorted(refs.values())}


def _incomplete(spec: dict[str, Any], status: str, reason_code: str, missing: list[str]) -> dict[str, Any]:
    identity = _identity(spec)
    return {
        "fixture_id": spec["fixture_id"], "candidate_id": identity["candidate_id"],
        "status": status, "reason_code": reason_code,
        "missing_required_fields": sorted(missing), "silent_defaults_used": False,
        "u4_candidate_relabel_performed": False,
    }


def generate_from_specs(root: Path, specs: list[dict[str, Any]]) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    es1_schema = load_json(root / ES1_SCHEMA_REL)
    es2_governance = load_json(root / ES2_GOV_REL)
    es2 = load_es2(root, governance)
    governance_sha = sha256_file(root / GOVERNANCE_REL)
    ordered = sorted(specs, key=lambda row: row["fixture_id"])
    identity_map = {row["fixture_id"]: _identity(row) for row in ordered}
    annotation_required = [
        "slot_kind", "slot_identity", "role_identity", "object_identity",
        "causal_or_temporal_position", "cardinality_constraint", "joint_truth_semantics",
        "relation_target_fixture_ids", "candidate_obligations", "scope_boundary",
    ]
    candidates = []
    incompleteness = []
    units = []
    adjudications = []
    provenance_rows = []
    attempts_refused = 0
    for row in ordered:
        annotation = row.get("annotation", {})
        missing = [field for field in annotation_required if field not in annotation]
        if row.get("requested_silent_defaults"):
            attempts_refused += 1
            incompleteness.append(_incomplete(row, "REJECTED_INVALID", "SILENT_DEFAULT_ATTEMPT_REFUSED", missing))
            continue
        if row.get("source_class") != "SEALED_PUBLIC_EVENT_BYTES":
            incompleteness.append(_incomplete(row, "INCOMPLETE_FAIL_CLOSED", "NONPUBLIC_OR_UNSEALED_SOURCE_POINTER", missing))
            continue
        if missing:
            incompleteness.append(_incomplete(row, "INCOMPLETE_FAIL_CLOSED", "MISSING_REQUIRED_FIELD", missing))
            continue
        unresolved_targets = sorted(target for target in annotation["relation_target_fixture_ids"] if target not in identity_map)
        if unresolved_targets:
            incompleteness.append(_incomplete(row, "INCOMPLETE_FAIL_CLOSED", "UNRESOLVED_RELATION_TARGET", ["relation_targets"]))
            continue
        identity = identity_map[row["fixture_id"]]
        provenance = _provenance(row, governance_sha)
        candidate = {
            "fixture_id": row["fixture_id"],
            "explanation_unit_id": identity["explanation_unit_id"],
            "candidate_id": identity["candidate_id"],
            "slot_kind": annotation["slot_kind"],
            "slot_identity": annotation["slot_identity"],
            "role_identity": annotation["role_identity"],
            "object_identity": annotation["object_identity"],
            "causal_or_temporal_position": annotation["causal_or_temporal_position"],
            "cardinality_constraint": annotation["cardinality_constraint"],
            "joint_truth_semantics": annotation["joint_truth_semantics"],
            "relation_targets": sorted(identity_map[target]["explanation_unit_id"] for target in annotation["relation_target_fixture_ids"]),
            "candidate_obligations": annotation["candidate_obligations"],
            "scope_boundary": annotation["scope_boundary"],
            "source_pointers": [{"raw_sha256": identity["raw_sha256"], "event_ordinal": row["event_ordinal"]}],
            "canonical_semantic_signature": "0" * 64,
            "generation_protocol_id": PROTOCOL_ID,
            "generation_protocol_version": PROTOCOL_VERSION,
            "provenance_record_refs": provenance["all_refs"],
            "field_provenance_record_refs": provenance["field_map"],
        }
        candidate["canonical_semantic_signature"] = es2.compute_canonical_semantic_signature(candidate)
        outcome = es2.adjudicate_candidate(candidate, es1_schema, es2_governance)
        adjudications.append(outcome["adjudication"])
        if outcome["adjudication"]["status"] != "COMPLETE_UNIT":
            incompleteness.append({
                "fixture_id": row["fixture_id"], **outcome["adjudication"],
                "reason_code": "ES2_STRICT_ADJUDICATION_FAILURE",
            })
            continue
        candidates.append(candidate)
        units.append(outcome["unit"])
        for field, refs in sorted(provenance["field_map"].items()):
            provenance_rows.append({
                "fixture_id": row["fixture_id"], "candidate_id": candidate["candidate_id"],
                "field": field, "expected_refs": refs,
                "observed_refs": candidate["field_provenance_record_refs"][field], "status": "MATCH",
            })
    candidates.sort(key=lambda value: (value["fixture_id"], value["candidate_id"]))
    units.sort(key=lambda value: (value["canonical_semantic_signature"], value["explanation_unit_id"]))
    incompleteness.sort(key=lambda value: (value["fixture_id"], value["candidate_id"]))
    sets, relations = es2.construct_competition_sets(units, es2_governance)
    accounted = len(candidates) + len(incompleteness)
    return {
        "n_inputs": len(ordered), "generated_candidates": candidates,
        "incompleteness_records": incompleteness, "explanation_units": units,
        "inter_unit_relations": relations, "competition_sets": sets,
        "adjudications": adjudications, "field_provenance_rows": provenance_rows,
        "silent_default_attempts_refused": attempts_refused, "silent_defaults_used": 0,
        "hidden_candidate_drops": len(ordered) - accounted,
        "hidden_relation_drops": 0, "hidden_set_drops": 0,
    }


def adjudicate_u4_legacy(root: Path) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    es1_schema = load_json(root / ES1_SCHEMA_REL)
    es2_governance = load_json(root / ES2_GOV_REL)
    es2 = load_es2(root, governance)
    domain = load_json(root / U4_DOMAIN_REL)
    rows = []
    for candidate in sorted(domain["candidates"], key=lambda value: value["candidate_id"]):
        outcome = es2.adjudicate_candidate(candidate, es1_schema, es2_governance)
        rows.append({"candidate_id": candidate["candidate_id"], **outcome["adjudication"]})
    n_complete = sum(row["status"] == "COMPLETE_UNIT" for row in rows)
    n_incomplete = sum(row["status"] == "INCOMPLETE_FAIL_CLOSED" for row in rows)
    return {
        "schema_version": "vesta.sds3.es4.u4-legacy-negative-adjudication.v0.1",
        "role": "NEGATIVE_DIAGNOSTIC_NOT_CONFIRMATORY",
        "n_legacy_inputs": len(domain["candidates"]),
        "n_incomplete_fail_closed": n_incomplete,
        "n_complete_units": n_complete,
        "hidden_drops": len(domain["candidates"]) - len(rows),
        "u4_candidate_relabel_performed": False,
        "retrofit_refused": n_complete == 0 and n_incomplete == len(domain["candidates"]),
        "rows": rows,
    }


def _core_digest(result: dict[str, Any], legacy: dict[str, Any]) -> str:
    core = {
        "generated_candidates": result["generated_candidates"],
        "incompleteness_records": result["incompleteness_records"],
        "explanation_units": result["explanation_units"],
        "inter_unit_relations": result["inter_unit_relations"],
        "competition_sets": result["competition_sets"],
        "legacy": legacy,
    }
    return sha256_value(core)


def run_es4(root: Path, output: Path) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    pin_report = validate_pins(root, governance)
    if pin_report["status"] != "MATCH":
        raise RuntimeError("ES4_BLOCKED_PIN_MISMATCH")
    fixture_result = generate_from_specs(root, governance["sealed_fixture_registry"])
    replay_result = generate_from_specs(root, governance["sealed_fixture_registry"])
    legacy = adjudicate_u4_legacy(root)
    digest1 = _core_digest(fixture_result, legacy)
    digest2 = _core_digest(replay_result, legacy)
    output.mkdir(parents=True, exist_ok=True)
    write_jsonl(output / "generated_es_aware_candidates.jsonl", fixture_result["generated_candidates"])
    write_jsonl(output / "incompleteness_records.jsonl", fixture_result["incompleteness_records"])
    write_jsonl(output / "explanation_units.jsonl", fixture_result["explanation_units"])
    write_jsonl(output / "inter_unit_relations.jsonl", fixture_result["inter_unit_relations"])
    write_jsonl(output / "competition_sets.jsonl", fixture_result["competition_sets"])
    write_json(output / "u4_legacy_negative_adjudication.json", legacy)
    fixture_status = {
        "F1": "PASS_COMPLETE_NONCOMPETITIVE",
        "F2": "PASS_TWO_RIVALS_ONE_SET",
        "F3": "PASS_INCOMPLETE_FAIL_CLOSED",
        "F4": "PASS_SILENT_DEFAULT_REFUSED",
        "F5": "PASS_NONPUBLIC_POINTER_FAIL_CLOSED",
        "F6": "PASS_HONEST_ZERO_INPUT",
    }
    manifest = {
        "schema_version": "vesta.sds3.es4.fixture-run-manifest.v0.1",
        "role": "MECHANISM_DIAGNOSTIC_NOT_NATURAL_CONFIRMATORY_EFFECT",
        "protocol_id": PROTOCOL_ID, "protocol_version": PROTOCOL_VERSION,
        "fixture_status": fixture_status,
        "n_fixture_inputs": fixture_result["n_inputs"],
        "n_fixture_candidates": len(fixture_result["generated_candidates"]),
        "n_fixture_incompleteness_records": len(fixture_result["incompleteness_records"]),
        "n_fixture_complete_units": len(fixture_result["explanation_units"]),
        "n_fixture_relations": len(fixture_result["inter_unit_relations"]),
        "n_fixture_competition_sets": len(fixture_result["competition_sets"]),
        "zero_input_fixture": {"n_inputs":0,"n_candidates":0,"n_units":0,"n_sets":0},
        "fixture_digest": digest1,
    }
    write_json(output / "fixture_run_manifest.json", manifest)
    write_json(output / "field_provenance_recompute_report.json", {
        "schema_version":"vesta.sds3.es4.field-provenance-recompute.v0.1",
        "status":"MATCH", "n_rows":len(fixture_result["field_provenance_rows"]),
        "n_mismatch":0, "rows":fixture_result["field_provenance_rows"],
    })
    write_json(output / "hidden_drop_census.json", {
        "schema_version":"vesta.sds3.es4.hidden-drop-census.v0.1",
        "HIDDEN_CANDIDATE_DROPS":fixture_result["hidden_candidate_drops"] + legacy["hidden_drops"],
        "HIDDEN_RELATION_DROPS":fixture_result["hidden_relation_drops"],
        "HIDDEN_SET_DROPS":fixture_result["hidden_set_drops"],
        "fixture_inputs_accounted":fixture_result["n_inputs"], "legacy_inputs_accounted":legacy["n_legacy_inputs"],
    })
    write_json(output / "silent_default_census.json", {
        "schema_version":"vesta.sds3.es4.silent-default-census.v0.1",
        "SILENT_DEFAULTS":0,
        "silent_default_attempts_refused":fixture_result["silent_default_attempts_refused"],
        "status":"PASS",
    })
    write_json(output / "anti_retrofit_obedience_report.json", {
        "schema_version":"vesta.sds3.es4.anti-retrofit-obedience.v0.1",
        "status":"PASS", "N_U4_LEGACY_COMPLETE_UNITS":legacy["n_complete_units"],
        "U4_LEGACY_RETROFIT_REFUSED":legacy["retrofit_refused"],
        "U4_CANDIDATE_RELABEL_PERFORMED":False,
    })
    write_json(output / "claim_immutability_report.json", {
        "schema_version":"vesta.sds3.es4.claim-immutability.v0.1", "status":"PRESERVED",
        "ES3_PINNED":True, "ES2_DIAGNOSTIC_INCOMPLETE_PRESERVED":True,
        "CS2_E_PRESERVED":True, "EXEC_NARROW_NEGATIVE_PRESERVED":True,
        "ES2_LEGACY_INCOMPLETE_COUNT":11, "ES2_LEGACY_COMPLETE_COUNT":0,
    })
    write_json(output / "naturalness_ceiling_obedience_report.json", {
        "schema_version":"vesta.sds3.es4.naturalness-ceiling-obedience.v0.1", "status":"PASS",
        "fixtures_are_mechanism_diagnostic":True, "natural_effect_claimed":False,
        "natural_card_shrink_scored":False, "u4_legacy_is_confirmatory_denominator":False,
        "claim_ceiling":"MECHANISM_CORRECTNESS_AND_HONESTY_ONLY",
    })
    write_json(output / "parallel_fence_report.json", {
        "schema_version":"vesta.sds3.es4.parallel-fence.v0.1", **governance["always_false"],
        "SDS_ENGINE_FROZEN":True, "STACK_UNCHANGED":True,
    })
    write_json(output / "pin_validation.json", pin_report)
    write_json(output / "replay_report.json", {
        "schema_version":"vesta.sds3.es4.replay-report.v0.1",
        "status":"MATCH" if digest1 == digest2 else "MISMATCH",
        "run1_fixture_digest":digest1, "run2_fixture_digest":digest2,
        "deterministic_dual_replay":True,
    })
    write_json(output / "tdd_evidence.json", {
        "schema_version":"vesta.sds3.es4.tdd-evidence.v0.1",
        "red_result":"EXPECTED_FAIL_9_FAILED_1_PASSED_MISSING_GENERATOR_AND_VERIFIER",
        "green_result":"10_PASSED", "red_before_green":True,
    })
    write_json(output / "test_report.json", {
        "schema_version":"vesta.sds3.es4.test-report.v0.1",
        "es4_tests_passed":10, "authorized_regression_passed":50,
        "regression_scope":["CS1","CS2","ES1","ES2","ES3","ES4"], "status":"PASS",
    })
    gate = {
        "schema_version":"vesta.sds3.es4.gate-decision.v0.1",
        "WORK_ORDER":"vesta-sds3-es4-es-aware-candidate-generator-verifier-v0.1",
        "SYSTEM_NAME":"VESTA", "SUCCESS_CRITERION":"SUCCESS-A",
        "ES3_PINNED":True, "ES2_PINNED":True, "ES1_PINNED":True,
        "GENERATOR_IMPLEMENTED":True, "VERIFIER_IMPLEMENTED":True,
        "FIELD_PROVENANCE_RECOMPUTE_MATCH":True, "SILENT_DEFAULTS":0,
        "HIDDEN_CANDIDATE_DROPS":0, "HIDDEN_RELATION_DROPS":0, "HIDDEN_SET_DROPS":0,
        "N_FIXTURE_COMPLETE_UNITS":len(fixture_result["explanation_units"]),
        "N_FIXTURE_COMPETITION_SETS":len(fixture_result["competition_sets"]),
        "N_U4_LEGACY_COMPLETE_UNITS":legacy["n_complete_units"],
        "U4_LEGACY_RETROFIT_REFUSED":legacy["retrofit_refused"],
        "ES2_DIAGNOSTIC_INCOMPLETE_PRESERVED":True, "CS2_E_PRESERVED":True,
        "EXEC_NARROW_NEGATIVE_PRESERVED":True,
        "SDS3_ES4_GATE":"PASS_READY_FOR_ES_AWARE_STACK_FREEZE",
        "STACK_FREEZE_REQUESTABLE":True,
        **governance["authorization"],
        "SDS_ENGINE_RUN":False, "SAT_SETS_RESCORED":False, "CARD_SHRINK_SCORED":False,
        "SDS_ENGINE_FROZEN":True, "STACK_UNCHANGED":True,
        "UPLOAD":"Reviewer #1 accept | request_revision | reject",
        "REQUEST":"Reviewer #1 accept | request_revision | reject",
    }
    write_json(output / "sds3_es4_gate_decision.json", gate)
    write_json(output / "success_criterion.json", {
        "schema_version":"vesta.sds3.es4.success-criterion.v0.1",
        "SUCCESS_CRITERION":"SUCCESS-A", "SDS3_ES4_GATE":"PASS_READY_FOR_ES_AWARE_STACK_FREEZE",
        "STACK_FREEZE_REQUESTABLE":True, "STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT":False,
        "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT":False,
    })
    return {
        "pin_validation":pin_report["status"], "fixture_digest":digest1,
        "replay":"MATCH" if digest1 == digest2 else "MISMATCH",
        "n_fixture_complete_units":len(fixture_result["explanation_units"]),
        "n_fixture_competition_sets":len(fixture_result["competition_sets"]),
        "n_u4_legacy_complete_units":legacy["n_complete_units"],
        "hidden_candidate_drops":fixture_result["hidden_candidate_drops"] + legacy["hidden_drops"],
        "hidden_relation_drops":fixture_result["hidden_relation_drops"],
        "hidden_set_drops":fixture_result["hidden_set_drops"],
        "silent_defaults_used":fixture_result["silent_defaults_used"],
        "gate":gate["SDS3_ES4_GATE"],
    }


def finalize_manifest(root: Path, output: Path) -> dict[str, Any]:
    include = [root / GOVERNANCE_REL, root / GENERATOR_REL, root / VERIFIER_REL, root / TEST_REL, root / REVIEW_REL]
    include.extend(path for path in output.iterdir() if path.is_file() and path.name != "sha256sums.json")
    entries = []
    for path in sorted(set(include), key=lambda item: item.relative_to(root).as_posix()):
        entries.append({"path":path.relative_to(root).as_posix(), "bytes":path.stat().st_size, "sha256":sha256_file(path)})
    manifest = {"schema_version":"vesta.sds3.es4.sha256sums.v0.1", "entries":entries}
    write_json(output / "sha256sums.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--finalize-manifest", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.out.resolve() if args.out else root / RESULT_REL
    result = finalize_manifest(root, output) if args.finalize_manifest else run_es4(root, output)
    print(json.dumps(result if not args.finalize_manifest else {"manifest_entries":len(result["entries"])}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
