#!/usr/bin/env python3
"""Independent ES4 verifier; does not import the ES4 generator module."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


GOVERNANCE_REL = Path("09-experiments/governance/gate2-vesta-sds3-es4-es-aware-candidate-generator-verifier-v0.1.json")
RESULT_REL = Path("09-experiments/results/VESTA_SDS3_ES4_ES_AWARE_CANDIDATE_GENERATOR_VERIFIER_v0.1")
PROTOCOL_ID = "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1"
PROTOCOL_VERSION = "1.0.0"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_value(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def identity(spec: dict[str, Any]) -> dict[str, str]:
    raw_hash = hashlib.sha256(spec["sealed_public_event_bytes"].encode("utf-8")).hexdigest()
    seed = f"{PROTOCOL_ID}\0{PROTOCOL_VERSION}\0{spec['fixture_id']}\0{raw_hash}".encode("utf-8")
    digest = hashlib.sha256(seed).hexdigest()
    return {"raw_sha256":raw_hash, "candidate_id":"es4-cand-" + digest[:24], "explanation_unit_id":"es4-unit-" + digest[24:48]}


def semantic_signature(candidate: dict[str, Any]) -> str:
    semantic = {
        "slot_kind":candidate["slot_kind"], "slot_identity":candidate["slot_identity"],
        "role_identity":candidate["role_identity"], "object_identity":candidate["object_identity"],
        "causal_or_temporal_position":candidate["causal_or_temporal_position"],
        "cardinality_constraint":candidate["cardinality_constraint"],
        "joint_truth_semantics":candidate["joint_truth_semantics"],
        "candidate_obligations":candidate["candidate_obligations"],
        "scope_boundary":candidate["scope_boundary"],
        "generation_protocol_id":candidate["generation_protocol_id"],
        "generation_protocol_version":candidate["generation_protocol_version"],
    }
    return sha256_value(semantic)


def expected_provenance(spec: dict[str, Any], governance_sha: str) -> tuple[list[str], dict[str, list[str]]]:
    ident = identity(spec)
    refs = {
        "event":f"es4-prov:{spec['fixture_id']}:event:{ident['raw_sha256']}",
        "annotation":f"es4-prov:{spec['fixture_id']}:annotation:{sha256_value(spec.get('annotation', {}))}",
        "protocol":f"es4-prov:protocol:{governance_sha}",
    }
    explicit = {
        "slot_kind", "slot_identity", "role_identity", "object_identity",
        "causal_or_temporal_position", "cardinality_constraint", "joint_truth_semantics",
        "relation_targets", "candidate_obligations", "scope_boundary",
    }
    mapping = {}
    fields = [
        "explanation_unit_id", "candidate_id", "slot_kind", "slot_identity", "role_identity",
        "object_identity", "causal_or_temporal_position", "cardinality_constraint",
        "joint_truth_semantics", "relation_targets", "candidate_obligations", "scope_boundary",
        "source_pointers", "canonical_semantic_signature", "generation_protocol_id",
        "generation_protocol_version", "provenance_record_refs",
    ]
    for field in fields:
        if field in explicit:
            mapping[field] = [refs["annotation"]]
        elif field == "source_pointers":
            mapping[field] = [refs["event"]]
        elif field in {"generation_protocol_id", "generation_protocol_version"}:
            mapping[field] = [refs["protocol"]]
        elif field == "canonical_semantic_signature":
            mapping[field] = [refs["annotation"], refs["protocol"]]
        elif field == "provenance_record_refs":
            mapping[field] = sorted(refs.values())
        else:
            mapping[field] = [refs["event"], refs["protocol"]]
    return sorted(refs.values()), mapping


def expected_sets(units: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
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
    for key in sorted(grouped, key=canonical_bytes):
        members = sorted(grouped[key], key=lambda row: (row["canonical_semantic_signature"], row["explanation_unit_id"]))
        member_ids = sorted(row["explanation_unit_id"] for row in members)
        rival = key[2] in {"EXACTLY_ONE", "AT_MOST_ONE"} and key[3] == "MUTUALLY_EXCLUSIVE_WITH"
        symmetric = all(set(member_ids) - {row["explanation_unit_id"]} <= set(row["relation_targets"]) for row in members)
        if len(members) < 2 or not rival or not symmetric:
            continue
        set_id = "es-cset-" + hashlib.sha256(canonical_bytes(key)).hexdigest()[:24]
        sets.append({
            "competition_set_id":set_id, "protocol_id":"VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1",
            "slot_kind":key[0], "slot_identity":key[1], "cardinality_constraint":key[2],
            "joint_truth_semantics":key[3],
            "scope_boundary":{"natural_scope_id":key[4],"coverage_mode":key[5]},
            "member_explanation_unit_ids":member_ids, "n_members":len(member_ids),
        })
        for index, left in enumerate(member_ids):
            for right in member_ids[index + 1:]:
                relations.append({
                    "relation_id":"es-rel-" + hashlib.sha256(f"{set_id}\0{left}\0{right}".encode()).hexdigest()[:24],
                    "left_explanation_unit_id":left, "right_explanation_unit_id":right,
                    "relation":"MUTUALLY_EXCLUSIVE", "competition_set_id":set_id,
                    "source":"SEALED_ES1_FIELDS_ONLY",
                })
    return sets, sorted(relations, key=lambda row: row["relation_id"])


def add(checks: list[dict[str, Any]], check_id: str, passed: bool, observed: Any = None) -> None:
    checks.append({"check_id":check_id, "status":"PASS" if passed else "FAIL", "observed":observed})


def audit(root: Path, output: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    governance = read_json(root / GOVERNANCE_REL)
    governance_sha = sha256_file(root / GOVERNANCE_REL)
    add(checks, "ES4-GOV-1", governance.get("results_observed_before_freeze") is False)
    add(checks, "ES4-GOV-2", governance.get("mechanism_outcomes_observed_before_freeze") is False)
    add(checks, "ES4-GOV-3", governance.get("deterministic") is True)
    add(checks, "ES4-GOV-4", governance.get("protocol", {}).get("silent_defaults") == "FORBIDDEN")
    for pin in governance.get("entry_pins", []):
        path = root / pin["path"]
        actual = sha256_file(path) if path.is_file() else None
        add(checks, f"PIN-{pin['pin_id']}", actual == pin["sha256"], actual)

    candidates = read_jsonl(output / "generated_es_aware_candidates.jsonl")
    incomplete = read_jsonl(output / "incompleteness_records.jsonl")
    units = read_jsonl(output / "explanation_units.jsonl")
    relations = read_jsonl(output / "inter_unit_relations.jsonl")
    sets = read_jsonl(output / "competition_sets.jsonl")
    legacy = read_json(output / "u4_legacy_negative_adjudication.json")
    hidden = read_json(output / "hidden_drop_census.json")
    defaults = read_json(output / "silent_default_census.json")
    provenance_report = read_json(output / "field_provenance_recompute_report.json")
    gate = read_json(output / "sds3_es4_gate_decision.json")
    required = set(governance["protocol"]["required_es3_fields"])
    eligible_specs = [row for row in governance["sealed_fixture_registry"] if row["fixture_id"] in {"F1","F2A","F2B"}]
    specs_by_id = {row["fixture_id"]:row for row in eligible_specs}
    identity_map = {key:identity(value) for key, value in specs_by_id.items()}

    add(checks, "ES4-CAND-COUNT", len(candidates) == 3, len(candidates))
    add(checks, "ES4-INCOMPLETE-COUNT", len(incomplete) == 3, len(incomplete))
    add(checks, "ES4-UNIT-COUNT", len(units) == 3, len(units))
    add(checks, "ES4-ORDER", candidates == sorted(candidates, key=lambda row:(row["fixture_id"],row["candidate_id"])))
    for candidate in candidates:
        fid = candidate.get("fixture_id")
        spec = specs_by_id.get(fid)
        add(checks, f"ES4-{fid}-KNOWN", spec is not None)
        if spec is None:
            continue
        ident = identity_map[fid]
        refs, field_map = expected_provenance(spec, governance_sha)
        annotation = spec["annotation"]
        add(checks, f"ES4-{fid}-FIELDS", required <= set(candidate), sorted(set(candidate)))
        add(checks, f"ES4-{fid}-CID", candidate.get("candidate_id") == ident["candidate_id"])
        add(checks, f"ES4-{fid}-UID", candidate.get("explanation_unit_id") == ident["explanation_unit_id"])
        add(checks, f"ES4-{fid}-PTR", candidate.get("source_pointers") == [{"raw_sha256":ident["raw_sha256"],"event_ordinal":spec["event_ordinal"]}])
        add(checks, f"ES4-{fid}-PROV", candidate.get("provenance_record_refs") == refs)
        add(checks, f"ES4-{fid}-FIELD-PROV", candidate.get("field_provenance_record_refs") == field_map)
        add(checks, f"ES4-{fid}-SIG", candidate.get("canonical_semantic_signature") == semantic_signature(candidate))
        add(checks, f"ES4-{fid}-PROTOCOL", candidate.get("generation_protocol_id") == PROTOCOL_ID and candidate.get("generation_protocol_version") == PROTOCOL_VERSION)
        target_ids = sorted(identity_map[target]["explanation_unit_id"] for target in annotation["relation_target_fixture_ids"])
        add(checks, f"ES4-{fid}-TARGETS", candidate.get("relation_targets") == target_ids)

    by_fixture = {row["fixture_id"]:row for row in incomplete}
    add(checks, "ES4-F3", by_fixture.get("F3", {}).get("status") == "INCOMPLETE_FAIL_CLOSED" and "slot_kind" in by_fixture.get("F3", {}).get("missing_required_fields", []))
    add(checks, "ES4-F4", by_fixture.get("F4", {}).get("reason_code") == "SILENT_DEFAULT_ATTEMPT_REFUSED")
    add(checks, "ES4-F5", by_fixture.get("F5", {}).get("reason_code") == "NONPUBLIC_OR_UNSEALED_SOURCE_POINTER")

    unit_by_id = {row["explanation_unit_id"]:row for row in units}
    for candidate in candidates:
        unit = unit_by_id.get(candidate["explanation_unit_id"])
        add(checks, f"ES4-UNIT-{candidate['fixture_id']}", unit is not None and all(unit.get(field) == candidate.get(field) for field in unit))
    expected_set_rows, expected_relation_rows = expected_sets(units)
    add(checks, "ES4-SETS", sets == expected_set_rows, sets)
    add(checks, "ES4-RELATIONS", relations == expected_relation_rows, relations)
    add(checks, "ES4-SET-PURITY", len(sets) == 1 and sets[0].get("n_members") == 2)

    add(checks, "ES4-PROV-REPORT", provenance_report.get("status") == "MATCH" and provenance_report.get("n_mismatch") == 0 and provenance_report.get("n_rows") == 51)
    add(checks, "ES4-HIDDEN-CAND", hidden.get("HIDDEN_CANDIDATE_DROPS") == 0)
    add(checks, "ES4-HIDDEN-REL", hidden.get("HIDDEN_RELATION_DROPS") == 0)
    add(checks, "ES4-HIDDEN-SET", hidden.get("HIDDEN_SET_DROPS") == 0)
    add(checks, "ES4-DEFAULTS", defaults.get("SILENT_DEFAULTS") == 0 and defaults.get("silent_default_attempts_refused") == 1)
    add(checks, "ES4-U4-N", legacy.get("n_legacy_inputs") == 11 and legacy.get("n_incomplete_fail_closed") == 11 and legacy.get("n_complete_units") == 0)
    add(checks, "ES4-U4-NODROP", legacy.get("hidden_drops") == 0)
    add(checks, "ES4-U4-NORETROFIT", legacy.get("retrofit_refused") is True and legacy.get("u4_candidate_relabel_performed") is False)
    add(checks, "ES4-U4-ROWS", all(row.get("status") == "INCOMPLETE_FAIL_CLOSED" and row.get("u4_candidate_relabel_performed") is False for row in legacy.get("rows", [])))

    add(checks, "ES4-GATE", gate.get("SDS3_ES4_GATE") == "PASS_READY_FOR_ES_AWARE_STACK_FREEZE")
    add(checks, "ES4-AUTH-STACK", gate.get("STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT") is False)
    add(checks, "ES4-AUTH-U5", gate.get("U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT") is False)
    add(checks, "ES4-AUTH-AUTHORITY", gate.get("AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT") is False)
    add(checks, "ES4-NATURAL", gate.get("NATURAL_EFFECT_AUTHORIZED_BY_THIS_RESULT") is False)
    n_failed = sum(row["status"] == "FAIL" for row in checks)
    return {
        "schema_version":"vesta.sds3.es4.independent-verifier-report.v0.1",
        "status":"PASS" if n_failed == 0 else "FAIL",
        "generator_module_imported":False,
        "n_checks":len(checks), "n_passed":len(checks)-n_failed, "n_failed":n_failed,
        "checks":checks,
    }


def write_report(path: Path, report: dict[str, Any]) -> None:
    path.write_bytes(canonical_bytes(report))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--results", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.results.resolve() if args.results else root / RESULT_REL
    report = audit(root, output)
    if args.write:
        write_report(output / "verifier_report.json", report)
    print(json.dumps({key:report[key] for key in ["status","n_checks","n_passed","n_failed","generator_module_imported"]}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
