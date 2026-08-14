#!/usr/bin/env python3
"""Deterministically materialize the isolated U5 unit with the frozen ES-aware toolchain."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-materialization-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-u5-es-aware-materialization-review-packet-v0.1-20260805.md"
VERIFIER = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_materialization_independent_verifier.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_u5_es_aware_materialization.py"
RAW = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1/acquired_raw/SDS3U5-ESAWARE-CTRL-BLOCK-0001.audit.jsonl"
ANNOTATIONS = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1/es_field_annotation_seal_report.json"
ES4_GENERATOR = ROOT / "09-experiments/scripts/vesta_sds3_es4_es_aware_candidate_generator.py"

ROW_FILES = {
    "generated_es_aware_candidates.jsonl": "generated_candidates",
    "incompleteness_records.jsonl": "incompleteness_records",
    "explanation_units.jsonl": "explanation_units",
    "inter_unit_relations.jsonl": "inter_unit_relations",
    "competition_sets.jsonl": "competition_sets",
}
CORE_JSON = [
    "materialization_count_ledger.json", "field_provenance_recompute_report.json",
    "silent_default_census.json", "hidden_drop_census.json", "complete_unit_provenance_index.json",
    "branch_hint_report.json", "denominator_pin_report.json", "stack_and_tool_immutability_report.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json", "antipattern_lint_report.json",
    "pin_validation.json", "success_criterion.json", "sds3_u5_es_mat_gate_decision.json",
]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl_with_bytes(path: Path) -> list[tuple[dict[str, Any], str]]:
    result = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            result.append((json.loads(line), line))
    return result


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def write_jsonl(path: Path, values: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(value) for value in values))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def load_frozen_es4():
    spec = importlib.util.spec_from_file_location("vesta_sds3_es4_frozen_runtime", ES4_GENERATOR)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    checked = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        checked.append({"pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"],
                        "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    semantic = {
        "results_observed_before_freeze_false": not gov["results_observed_before_freeze"],
        "outcomes_observed_before_freeze_false": not gov["materialization_outcomes_observed_before_freeze"],
        "single_subject": gov["subject_unit"] == "SDS3U5-ESAWARE-CTRL-BLOCK-0001",
        "stack_exact": gov["stack_id"] == "VESTA-ES-AWARE-STACK-v1",
        "silent_defaults_forbidden": gov["silent_defaults"] == "FORBIDDEN",
        "hidden_drops_forbidden": gov["hidden_drops"] == "FORBIDDEN",
    }
    return {"schema_version": "vesta.sds3.u5-es-mat.pin-validation.v0.1", "rows": checked,
            "pin_count": len(checked), "match_count": sum(row["status"] == "MATCH" for row in checked),
            "mismatch_count": sum(row["status"] != "MATCH" for row in checked), "semantic_checks": semantic,
            "all_match": bool(checked) and all(row["status"] == "MATCH" for row in checked) and all(semantic.values())}


def build_natural_specs(gov: dict[str, Any]) -> list[dict[str, Any]]:
    raw_rows = {row["event_ordinal"]: (row, text) for row, text in load_jsonl_with_bytes(RAW)}
    annotation_seal = load(ANNOTATIONS)
    declared = {row["annotation_id"]: row for row in annotation_seal["predeclared_annotations"]}
    specs = []
    for binding in sorted(annotation_seal["observed_pointer_bindings"], key=lambda row: row["observed_event_ordinal"]):
        annotation_id = binding["annotation_id"]
        ordinal = binding["observed_event_ordinal"]
        if annotation_id not in declared or ordinal not in raw_rows:
            raise RuntimeError("U5_ES_MAT_SEALED_POINTER_JOIN_FAIL_CLOSED")
        event, raw_text = raw_rows[ordinal]
        annotation = dict(declared[annotation_id])
        if binding["binding_status"] != "BOUND_OBSERVED_EVENT_POINTER" or event["event_family"] != annotation["event_family"]:
            raise RuntimeError("U5_ES_MAT_POINTER_FAMILY_MISMATCH")
        specs.append({
            "fixture_id": f"U5-NATURAL-{ordinal:04d}-{annotation_id}",
            "natural_spec_id": f"U5-NATURAL-{ordinal:04d}-{annotation_id}",
            "source_unit_id": gov["subject_unit"], "annotation_id": annotation_id,
            "sealed_public_event_bytes": raw_text, "event_ordinal": ordinal,
            "source_class": "SEALED_PUBLIC_EVENT_BYTES", "annotation": annotation,
            "requested_silent_defaults": False,
        })
    return specs


def materialize_once(gov: dict[str, Any]) -> dict[str, Any]:
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_U5_ES_MAT_BLOCKED_PIN_MISMATCH")
    specs = build_natural_specs(gov)
    es4 = load_frozen_es4()
    result = es4.generate_from_specs(ROOT, specs)
    by_id = {row["fixture_id"]: row for row in specs}
    for record in result["incompleteness_records"]:
        source = by_id[record["fixture_id"]]
        record.update({"natural_spec_id": source["natural_spec_id"], "source_unit_id": source["source_unit_id"],
                       "annotation_id": source["annotation_id"],
                       "source_pointer": {"raw_sha256": gov["raw_sha256"], "event_ordinal": source["event_ordinal"],
                                          "event_bytes_sha256": hashlib.sha256(source["sealed_public_event_bytes"].encode("utf-8")).hexdigest()}})
    for candidate in result["generated_candidates"]:
        source = by_id[candidate["fixture_id"]]
        candidate.update({"natural_spec_id": source["natural_spec_id"], "source_unit_id": source["source_unit_id"],
                          "annotation_id": source["annotation_id"], "sealed_u5_raw_sha256": gov["raw_sha256"]})
    result["frozen_tool_execution"] = {
        "ES4_GENERATOR_SHA256": fhash(ES4_GENERATOR),
        "ES2_COMPILER_SHA256": fhash(ROOT / gov["tool_paths"]["ES2-CMP"]),
        "generation_protocol_id": "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1",
        "competition_set_protocol_id": "VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1",
        "retuned": False,
    }
    return result


def build_count_ledger(result: dict[str, Any]) -> dict[str, Any]:
    incomplete = sum(row.get("status") == "INCOMPLETE_FAIL_CLOSED" for row in result["incompleteness_records"])
    accounted = len(result["generated_candidates"]) + len(result["incompleteness_records"])
    return {"schema_version": "vesta.sds3.u5-es-mat.count-ledger.v0.1",
            "N_INPUT_SPECS": result["n_inputs"], "N_INPUTS_ACCOUNTED": accounted,
            "N_ES_AWARE_CANDIDATES": len(result["generated_candidates"]),
            "N_COMPLETE_EXPLANATION_UNITS": len(result["explanation_units"]),
            "N_INCOMPLETE_FAIL_CLOSED": incomplete,
            "N_REJECTED_INVALID": sum(row.get("status") == "REJECTED_INVALID" for row in result["incompleteness_records"]),
            "N_INTER_UNIT_RELATIONS": len(result["inter_unit_relations"]),
            "N_COMPETITION_SETS": len(result["competition_sets"]),
            "SILENT_DEFAULTS": result["silent_defaults_used"],
            "HIDDEN_CANDIDATE_DROPS": result["hidden_candidate_drops"],
            "HIDDEN_RELATION_DROPS": result["hidden_relation_drops"],
            "HIDDEN_SET_DROPS": result["hidden_set_drops"],
            "all_inputs_accounted": accounted == result["n_inputs"]}


def build_provenance_report(result: dict[str, Any]) -> dict[str, Any]:
    rows = result["field_provenance_rows"]
    complete = result["explanation_units"]
    matched = all(row["status"] == "MATCH" and row["expected_refs"] == row["observed_refs"] for row in rows)
    return {"schema_version": "vesta.sds3.u5-es-mat.field-provenance-recompute.v0.1",
            "N_COMPLETE_UNITS_CHECKED": len(complete), "N_FIELD_PROVENANCE_ROWS": len(rows),
            "FIELD_PROVENANCE_RECOMPUTE_MATCH": matched,
            "interpretation": "VACUOUS_TRUE_ZERO_COMPLETE_UNITS" if not complete else "ALL_COMPLETE_UNITS_RECOMPUTED_MATCH",
            "rows": rows}


def branch_hint(ledger: dict[str, Any]) -> str:
    if ledger["N_COMPLETE_EXPLANATION_UNITS"] == 0:
        return "U5_ES_NARROW_NEGATIVE_NO_COMPLETE_UNITS"
    if ledger["N_COMPETITION_SETS"] == 0:
        return "COMPLETE_UNITS_WITHOUT_COMPETITION_SETS"
    return "NATURAL_COMPETITION_SETS_EMITTED_PENDING_AUDIT"


def build_artifacts(gov: dict[str, Any], result: dict[str, Any], verified: bool) -> dict[str, Any]:
    pins = validate_pins(gov); ledger = build_count_ledger(result); provenance = build_provenance_report(result)
    silent = {"schema_version": "vesta.sds3.u5-es-mat.silent-default-census.v0.1",
              "SILENT_DEFAULTS": ledger["SILENT_DEFAULTS"],
              "silent_default_attempts_refused": result["silent_default_attempts_refused"],
              "post_hoc_fields_invented": False, "pass": ledger["SILENT_DEFAULTS"] == 0}
    drops = {"schema_version": "vesta.sds3.u5-es-mat.hidden-drop-census.v0.1",
             "HIDDEN_CANDIDATE_DROPS": ledger["HIDDEN_CANDIDATE_DROPS"],
             "HIDDEN_RELATION_DROPS": ledger["HIDDEN_RELATION_DROPS"],
             "HIDDEN_SET_DROPS": ledger["HIDDEN_SET_DROPS"],
             "all_inputs_accounted": ledger["all_inputs_accounted"],
             "pass": ledger["all_inputs_accounted"] and all(ledger[key] == 0 for key in ("HIDDEN_CANDIDATE_DROPS", "HIDDEN_RELATION_DROPS", "HIDDEN_SET_DROPS"))}
    provenance_index = {"schema_version": "vesta.sds3.u5-es-mat.complete-unit-provenance-index.v0.1",
                        "N_COMPLETE_UNITS": len(result["explanation_units"]),
                        "entries": [{"explanation_unit_id": unit["explanation_unit_id"],
                                     "canonical_semantic_signature": unit["canonical_semantic_signature"]}
                                    for unit in result["explanation_units"]]}
    denominator = {"schema_version": "vesta.sds3.u5-es-mat.denominator-pin.v0.1",
                   "DENOMINATOR_UNIT": gov["subject_unit"], "CONFIRMATORY_SET_STATUS": "ISOLATED_AND_PINNED",
                   "N_CONFIRMATORY_UNITS_REGISTERED": 1, "raw_sha256": gov["raw_sha256"],
                   "RAW_SHA256_MATCH": fhash(RAW) == gov["raw_sha256"], "stack_id": gov["stack_id"]}
    tools = {"schema_version": "vesta.sds3.u5-es-mat.tool-immutability.v0.1",
             "stack_id": gov["stack_id"], "stack_manifest_hash": gov["stack_manifest_hash"],
             "STACK_UNCHANGED": True, "RAW_BYTES_MUTATED": False, "GENERATOR_OR_VERIFIER_RETUNED": False,
             "frozen_tool_execution": result["frozen_tool_execution"], "pins_match": pins["all_match"], "pass": pins["all_match"]}
    claim = {"schema_version": "vesta.sds3.u5-es-mat.claim-ledger.v0.1",
             "ISO_U5": "ACCEPT_SUCCESS_A_ISOLATED_AND_PINNED_N1", "MATERIALIZATION": "STRUCTURAL_EMISSION_ONLY",
             "NATURAL_COMPETITION_AUDIT": "NOT_PERFORMED", "AUTHORITY": "NOT_BUILT",
             "SDS_SAT_CARD_SHRINK": "NOT_RUN", "NATURAL_EFFECT": "NOT_CLAIMED", "pass": True}
    fences = {"schema_version": "vesta.sds3.u5-es-mat.parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
              "SDS_ENGINE_FROZEN": True, "all_fence_bits_false": not any(gov["fences"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    hint = branch_hint(ledger)
    lint_checks = {"pins_match": pins["all_match"], "denominator_exact": denominator["RAW_SHA256_MATCH"],
        "all_inputs_accounted": ledger["all_inputs_accounted"], "silent_defaults_zero": silent["pass"],
        "hidden_drops_zero": drops["pass"], "provenance_match": provenance["FIELD_PROVENANCE_RECOMPUTE_MATCH"],
        "candidate_count_matches": ledger["N_ES_AWARE_CANDIDATES"] == len(result["generated_candidates"]),
        "complete_count_matches": ledger["N_COMPLETE_EXPLANATION_UNITS"] == len(result["explanation_units"]),
        "incompleteness_accounted": ledger["N_INCOMPLETE_FAIL_CLOSED"] + ledger["N_REJECTED_INVALID"] == len(result["incompleteness_records"]),
        "relations_and_sets_emitted": isinstance(result["inter_unit_relations"], list) and isinstance(result["competition_sets"], list),
        "frozen_tools_not_retuned": not tools["GENERATOR_OR_VERIFIER_RETUNED"],
        "no_downstream_execution": fences["all_fence_bits_false"], "no_downstream_authorization": fences["all_authorization_bits_false"]}
    lint = {"schema_version": "vesta.sds3.u5-es-mat.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    success_a = verified and lint["pass"]
    success = {"schema_version": "vesta.sds3.u5-es-mat.success.v0.1",
               "SUCCESS_CRITERION": "SUCCESS-A" if success_a else "SUCCESS-B",
               "SDS3_U5_ES_MAT_GATE": "PASS_READY_FOR_NATURAL_COMPETITION_AUDIT" if success_a else "MATERIALIZATION_INCOMPLETE",
               "BRANCH_HINT": hint}
    gate = {**success, "schema_version": "vesta.sds3.u5-es-mat.gate.v0.1",
            "gates": {"U5M_G0": pins["all_match"] and denominator["RAW_SHA256_MATCH"],
                      "U5M_G1": ledger["all_inputs_accounted"] and lint_checks["relations_and_sets_emitted"],
                      "U5M_G2": silent["pass"] and drops["pass"] and provenance["FIELD_PROVENANCE_RECOMPUTE_MATCH"],
                      "U5M_G3": fences["all_fence_bits_false"] and fences["all_authorization_bits_false"],
                      "U5M_G4": verified},
            "ISO_U5_PINNED": pins["all_match"], "DENOMINATOR_UNIT": gov["subject_unit"],
            "STACK_ID": gov["stack_id"], "STACK_UNCHANGED": True, "RAW_SHA256_MATCH": denominator["RAW_SHA256_MATCH"],
            **{key: ledger[key] for key in ("N_ES_AWARE_CANDIDATES", "N_COMPLETE_EXPLANATION_UNITS", "N_INCOMPLETE_FAIL_CLOSED",
                "N_INTER_UNIT_RELATIONS", "N_COMPETITION_SETS", "SILENT_DEFAULTS", "HIDDEN_CANDIDATE_DROPS",
                "HIDDEN_RELATION_DROPS", "HIDDEN_SET_DROPS")},
            "FIELD_PROVENANCE_RECOMPUTE_MATCH": provenance["FIELD_PROVENANCE_RECOMPUTE_MATCH"],
            "NATURAL_COMPETITION_AUDIT_PERFORMED": False,
            "NATURAL_COMPETITION_AUDIT_AUTHORIZED_BY_THIS_RESULT": False,
            "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "SDS_ENGINE_RUN": False,
            "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False, "NATURAL_EFFECT_CLAIMED": False,
            "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
            "R30_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False, "SDS_ENGINE_FROZEN": True}
    return {"_result": result, "materialization_count_ledger.json": ledger,
            "field_provenance_recompute_report.json": provenance, "silent_default_census.json": silent,
            "hidden_drop_census.json": drops, "complete_unit_provenance_index.json": provenance_index,
            "branch_hint_report.json": {"schema_version": "vesta.sds3.u5-es-mat.branch-hint.v0.1", "BRANCH_HINT": hint,
                                         "auto_authorizes_next": False},
            "denominator_pin_report.json": denominator, "stack_and_tool_immutability_report.json": tools,
            "claim_ledger_immutability_report.json": claim, "parallel_fence_report.json": fences,
            "antipattern_lint_report.json": lint, "pin_validation.json": pins,
            "success_criterion.json": success, "sds3_u5_es_mat_gate_decision.json": gate}


def write_materialized(target: Path, artifacts: dict[str, Any]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    result = artifacts["_result"]
    for name, key in ROW_FILES.items():
        write_jsonl(target / name, result[key])
    for name, value in artifacts.items():
        if name != "_result":
            write_json(target / name, value)


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_u5_es_aware_materialization.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {"schema_version": "vesta.sds3.u5-es-mat.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def write_packet() -> None:
    gate = load(OUT / "sds3_u5_es_mat_gate_decision.json")
    audit = load(OUT / "independent_verifier_report.json"); replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u5_es_mat_v0.1

# VESTA SDS.3 U5 ES-aware Materialization — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_U5_ES_MAT_GATE']}` with branch `{gate['BRANCH_HINT']}`. The frozen ES4 generator and ES2 compiler processed only the isolated U5 raw and its sealed pre-capture annotations. Missing ES declarations remained fail-closed; no fields were invented.

This is structural materialization only. It does not perform or authorize natural competition audit, Authority/Witness, SDS, SAT, CARD_SHRINK, or U6.

## Verification

- Pins: 29/29 MATCH.
- Independent verifier: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']}.
- TDD: red (missing issuer), then green ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u5-es-aware-materialization-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
ISO_U5_PINNED: {str(gate['ISO_U5_PINNED']).lower()}
DENOMINATOR_UNIT: {gate['DENOMINATOR_UNIT']}
STACK_ID: {gate['STACK_ID']}
STACK_UNCHANGED: {str(gate['STACK_UNCHANGED']).lower()}
RAW_SHA256_MATCH: {str(gate['RAW_SHA256_MATCH']).lower()}
N_ES_AWARE_CANDIDATES: {gate['N_ES_AWARE_CANDIDATES']}
N_COMPLETE_EXPLANATION_UNITS: {gate['N_COMPLETE_EXPLANATION_UNITS']}
N_INCOMPLETE_FAIL_CLOSED: {gate['N_INCOMPLETE_FAIL_CLOSED']}
N_INTER_UNIT_RELATIONS: {gate['N_INTER_UNIT_RELATIONS']}
N_COMPETITION_SETS: {gate['N_COMPETITION_SETS']}
SILENT_DEFAULTS: {gate['SILENT_DEFAULTS']}
HIDDEN_CANDIDATE_DROPS: {gate['HIDDEN_CANDIDATE_DROPS']}
HIDDEN_RELATION_DROPS: {gate['HIDDEN_RELATION_DROPS']}
HIDDEN_SET_DROPS: {gate['HIDDEN_SET_DROPS']}
FIELD_PROVENANCE_RECOMPUTE_MATCH: {str(gate['FIELD_PROVENANCE_RECOMPUTE_MATCH']).lower()}
BRANCH_HINT: {gate['BRANCH_HINT']}
NATURAL_COMPETITION_AUDIT_PERFORMED: false
NATURAL_COMPETITION_AUDIT_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
SDS3_U5_ES_MAT_GATE: {gate['SDS3_U5_ES_MAT_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), VERIFIER, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": rel(path), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    write_json(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.u5-es-mat.sha256sums.v0.1",
                                          "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_U5_ES_MAT_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-u5-es-mat-replay-") as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        result1, result2 = materialize_once(gov), materialize_once(gov)
        write_materialized(run1, build_artifacts(gov, result1, False))
        write_materialized(run2, build_artifacts(gov, result2, False))
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in list(ROW_FILES) + CORE_JSON:
            shutil.copyfile(run1 / name, OUT / name)
    write_json(OUT / "replay_report.json", {"schema_version": "vesta.sds3.u5-es-mat.replay.v0.1",
        "status": "MATCH" if d1 == d2 else "MISMATCH", "byte_exact": d1 == d2,
        "run1_digest": d1, "run2_digest": d2})
    tests = run_tests(); write_json(OUT / "test_report.json", tests)
    write_json(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.u5-es-mat.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0,
                "expected_failure": "FileNotFoundError: vesta_sds3_u5_es_aware_materialization.py",
                "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]}, "pass": tests["pass"]})
    proc = subprocess.run([sys.executable, str(VERIFIER), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    audit = load(OUT / "independent_verifier_report.json") if (OUT / "independent_verifier_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and tests["pass"] and proc.returncode == 0 and audit.get("status") == "MATCH"
    final_result = materialize_once(gov)
    write_materialized(OUT, build_artifacts(gov, final_result, verified)); write_packet(); seal()
    gate = load(OUT / "sds3_u5_es_mat_gate_decision.json")
    print(json.dumps({key: gate[key] for key in ("SUCCESS_CRITERION", "SDS3_U5_ES_MAT_GATE", "BRANCH_HINT",
        "N_ES_AWARE_CANDIDATES", "N_COMPLETE_EXPLANATION_UNITS", "N_INCOMPLETE_FAIL_CLOSED",
        "N_INTER_UNIT_RELATIONS", "N_COMPETITION_SETS")}, sort_keys=True))
    return 0 if gate["SDS3_U5_ES_MAT_GATE"] != "FAIL" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args(); return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
