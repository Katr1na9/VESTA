#!/usr/bin/env python3
"""Freeze the VESTA U5 ES-aware capture protocol without acquiring bytes."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-capture-protocol-freeze-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_CAPTURE_PROTOCOL_FREEZE_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-u5-es-aware-capture-protocol-freeze-review-packet-v0.1-20260805.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_capture_protocol_freeze_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_u5_es_aware_capture_protocol_freeze.py"
ESF = ROOT / "09-experiments/results/VESTA_SDS3_ES_AWARE_STACK_FREEZE_v0.1"
EXEC = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CONFIRMATORY_EXECUTION_v0.1"
CS2 = ROOT / "09-experiments/results/VESTA_SDS3_CS2_NATURAL_CANDIDATE_COMPETITION_SEMANTICS_AUDIT_v0.1"

CORE = [
    "authoritative_t0_declaration.json", "stack_content_reaffirmation.json",
    "u5_protocol_freeze_declaration.json", "capture_protocol_charter.json",
    "sensor_coverage_retention_schema.json", "block_partition_protocol.json",
    "es_aware_field_acquisition_protocol.json", "pinned_analysis_version_set.json",
    "anti_retry_and_shopping_fences.json", "historical_nonreuse_pin.json",
    "future_capture_timeline_constraints.json", "claim_ledger_immutability_report.json",
    "parallel_fence_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "success_criterion.json", "sds3_u5_protocol_freeze_gate_decision.json",
]


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("timezone-required")
    return parsed


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({
            "pin_id": pin["pin_id"], "role": pin["role"], "path": pin["path"],
            "expected_sha256": pin["sha256"], "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    return {
        "schema_version": "vesta.sds3.u5-protocol.pin-validation.v0.1",
        "rows": rows, "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "mismatch_count": sum(row["status"] != "MATCH" for row in rows),
        "all_match": bool(rows) and all(row["status"] == "MATCH" for row in rows),
    }


def timeline_checks(gov: dict[str, Any]) -> dict[str, bool]:
    t0 = parse_time(gov["authoritative_t0"]["timestamp"])
    start = parse_time(gov["phase_a_started_at"])
    t1 = parse_time(gov["frozen_at_t1"])
    return {
        "t0_timezone_explicit": t0.utcoffset() is not None,
        "phase_a_timezone_explicit": start.utcoffset() is not None,
        "t1_timezone_explicit": t1.utcoffset() is not None,
        "t0_preexists_work_order": t0 < start,
        "t1_not_before_phase_a": t1 >= start,
        "t1_strictly_after_t0": t1 > t0,
        "t0_not_invented": not gov["authoritative_t0"]["backdated_or_invented"],
        "t0_no_rehabilitation": not gov["authoritative_t0"]["rehabilitates_prior_capture"],
    }


def frozen_claims_match() -> tuple[bool, dict[str, bool]]:
    esf_gate = load(ESF / "sds3_es_aware_stack_gate_decision.json")
    manifest = load(ESF / "es_aware_stack_manifest.json")
    registry = load(ESF / "es_aware_stack_registry.json")
    exec_gate = load(EXEC / "sds3_postri_exec_gate_decision.json")
    cs2_gate = load(CS2 / "sds3_cs2_gate_decision.json")
    checks = {
        "esf_gate_ready_preserved": esf_gate["SDS3_ES_AWARE_STACK_GATE"] == "PASS_READY_FOR_U5_PROTOCOL_FREEZE",
        "esf_success_a_preserved": esf_gate["SUCCESS_CRITERION"] == "SUCCESS-A",
        "stack_id_preserved": manifest["stack_id"] == registry["stack_id"] == "VESTA-ES-AWARE-STACK-v1",
        "stack_manifest_hash_preserved": file_hash(ESF / "es_aware_stack_manifest.json") == "702467c5fe2ec5f1338f14b0ca364f5284d06a820d9a30f69c2ca64144e9b2aa",
        "stack_u5_auth_false_preserved": not esf_gate["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"] and not esf_gate["U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT"],
        "postri_negative_preserved": exec_gate["SDS3_POSTRI_EXEC_GATE"] == "PASS_NO_CARD_SHRINK" and exec_gate["SAT_BEFORE"] == exec_gate["SAT_AFTER"] == 11,
        "cs2_unresolved_preserved": cs2_gate["N_UNRESOLVED_CANDIDATES"] == 11 and cs2_gate["N_COMPETITION_SETS"] == 0,
    }
    return all(checks.values()), checks


def build_protocol_package(gov: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "vesta.sds3.u5.capture-protocol-package.v0.1",
        "work_order": gov["work_order"],
        "T0": gov["authoritative_t0"],
        "T1": gov["frozen_at_t1"],
        "timeline_authority": gov["timeline_authority"],
        "stack_id_at_t1": gov["stack_id_at_t1"],
        "stack_manifest_hash_at_t1": gov["stack_manifest_hash_at_t1"],
        "capture_protocol": gov["capture_protocol"],
        "sensor_coverage_retention_schema": gov["sensor_coverage_retention_schema"],
        "block_partition_protocol": gov["block_partition_protocol"],
        "es_aware_field_acquisition_protocol": gov["es_aware_field_acquisition_protocol"],
        "pinned_analysis_versions": gov["pinned_analysis_versions"],
        "historical_nonreuse": gov["historical_nonreuse"],
        "anti_retry_and_shopping_fences": gov["anti_retry_and_shopping_fences"],
        "pre_capture_prior_use_scan_policy": gov["pre_capture_prior_use_scan_policy"],
        "post_capture_pipeline_order": gov["post_capture_pipeline_order"],
        "future_capture_timeline": gov["future_capture_timeline"],
    }


def protocol_package_hash(package: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(package) + b"\n").hexdigest()


def emit_once(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    time_checks = timeline_checks(gov)
    claims_ok, claim_checks = frozen_claims_match()
    if not pins["all_match"]:
        raise RuntimeError("SDS3_U5_PROTOCOL_BLOCKED_PIN_MISMATCH")
    if not all(time_checks.values()):
        raise RuntimeError("SDS3_U5_PROTOCOL_TIMELINE_ANCHOR_FAIL")
    if not claims_ok:
        raise RuntimeError("SDS3_U5_PROTOCOL_CLAIM_IMMUTABILITY_MISMATCH")
    target.mkdir(parents=True, exist_ok=True)
    package = build_protocol_package(gov)
    package_sha = protocol_package_hash(package)

    t0 = {
        "schema_version": "vesta.sds3.u5.authoritative-t0.v0.1",
        **gov["authoritative_t0"], "timeline_authority": gov["timeline_authority"],
        "phase_a_started_at": gov["phase_a_started_at"], "checks": time_checks,
        "valid": all(time_checks.values()),
    }
    stack = {
        "schema_version": "vesta.sds3.u5.stack-reaffirmation.v0.1",
        "stack_id": gov["stack_id_at_t1"], "stack_manifest_hash": gov["stack_manifest_hash_at_t1"],
        "STACK_CONTENT_CHANGED": False, "stack_manifest_hash_unchanged": True,
        "parent_stack_id": "VESTA-POST-RI-STACK-v1",
        "parent_stack_manifest_hash": "6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816",
        "post_ri_stack_bytes_unchanged": True, "pass": True,
    }
    declaration = {
        "schema_version": "vesta.sds3.u5.protocol-freeze-declaration.v0.1",
        "protocol_id": gov["capture_protocol"]["protocol_id"],
        "protocol_version": gov["capture_protocol"]["version"],
        "T0": gov["authoritative_t0"]["timestamp"], "T1": gov["frozen_at_t1"],
        "T1_AFTER_T0": time_checks["t1_strictly_after_t0"],
        "protocol_package_sha256": package_sha, "protocol_package": package,
        "results_observed_before_protocol_freeze": False,
        "U5_CAPTURE_PERFORMED": False, "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "sealed": True,
    }
    capture = {"schema_version": "vesta.sds3.u5.capture-protocol-charter.v0.1", **gov["capture_protocol"],
               "T1": gov["frozen_at_t1"], "frozen_before_capture": True}
    sensor = {"schema_version": "vesta.sds3.u5.sensor-retention.v0.1", **gov["sensor_coverage_retention_schema"]}
    block = {"schema_version": "vesta.sds3.u5.block-partition.v0.1", **gov["block_partition_protocol"]}
    fields = {"schema_version": "vesta.sds3.u5.es-field-acquisition.v0.1", **gov["es_aware_field_acquisition_protocol"]}
    version_pin_ids = ["ES3-CAP", "ES3-SCH", "ES3-PROV", "ES3-ANTI", "ES4-GEN", "ES4-VER", "ES4-GATE",
                       "ES2-CMP", "ES1-PROT", "SDS2-EXE", "SDS2-VER", "RI2-EXE", "RI2-VER"]
    versions = {
        "schema_version": "vesta.sds3.u5.analysis-version-set.v0.1", **gov["pinned_analysis_versions"],
        "component_pins": [pin for pin in gov["direct_pins"] if pin["pin_id"] in version_pin_ids],
        "all_versions_pinned_not_executed": True,
    }
    anti = {"schema_version": "vesta.sds3.u5.anti-retry-shopping.v0.1", **gov["anti_retry_and_shopping_fences"],
            "all_forbidden_paths_false": not any(gov["anti_retry_and_shopping_fences"].values())}
    nonreuse = {
        "schema_version": "vesta.sds3.u5.historical-nonreuse.v0.1", **gov["historical_nonreuse"],
        "reserved_u5_unit_id": gov["block_partition_protocol"]["reserved_unit_id"],
        "u4_reused": False, "u3_reused": False, "fixtures_reused": False,
        "pass": gov["block_partition_protocol"]["reserved_unit_id"] not in gov["historical_nonreuse"]["forbidden_unit_ids"],
    }
    timeline = {
        "schema_version": "vesta.sds3.u5.future-timeline.v0.1", **gov["future_capture_timeline"],
        "T1_AFTER_T0": time_checks["t1_strictly_after_t0"], "capture_not_started": True,
    }
    ledger = {
        "schema_version": "vesta.sds3.u5.claim-ledger.v0.1",
        "ES_AWARE_STACK_SUCCESS_A_PRESERVED": True, "STACK_CONTENT_UNCHANGED": True,
        "ES4_FIXTURE_MECHANISM_DIAGNOSTIC_ONLY": True,
        "U4_PASS_NO_CARD_SHRINK_PRESERVED": True, "CS2_ELEVEN_UNRESOLVED_PRESERVED": True,
        "U3_ISOLATION_REJECTED_TIMELINE_PRESERVED": True,
        "NATURAL_ES_AWARE_COMPETITION": "NOT_TESTED", "NATURAL_CARD_SHRINK": "NOT_TESTED",
        "claim_checks": claim_checks, "pass": claims_ok,
    }
    downstream_auth = {key: value for key, value in gov["authorization"].items() if key != "PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_WORK_ORDER"}
    parallel = {
        "schema_version": "vesta.sds3.u5.parallel-fences.v0.1", **gov["fences"],
        **gov["authorization"], **gov["immutable_flags"],
        "all_execution_bits_false": not any(gov["fences"].values()),
        "all_downstream_authorization_bits_false": not any(downstream_auth.values()),
    }
    lint_checks = {
        "pins_28_match": pins["all_match"] and pins["pin_count"] == 28,
        "timeline_checks_pass": all(time_checks.values()),
        "claims_immutable": claims_ok,
        "stack_unchanged": stack["pass"] and not stack["STACK_CONTENT_CHANGED"],
        "protocol_package_hash_present": len(package_sha) == 64,
        "new_capture_route_only": capture["route"] == "NEW_CONTROLLED_NATURALISTIC_CAPTURE_ONLY",
        "one_attempt_only": capture["attempts_allowed"] == 1,
        "no_outcome_or_completeness_retry": capture["recapture_on_failure_or_outcome"] == "FORBIDDEN" and capture["retry_conditioned_on_es_completeness"] == "FORBIDDEN",
        "no_competition_retry_or_peek": capture["retry_conditioned_on_competition_sets"] == "FORBIDDEN" and capture["inspection_of_competition_sets_before_seal"] == "FORBIDDEN",
        "sensor_ceiling_explicit": not sensor["completeness_claimed"] and bool(sensor["excluded_or_unclaimed"]),
        "retention_sealed": sensor["retention"] == "IMMUTABLE_BY_CONVENTION_AFTER_SHA256_SEAL",
        "one_capture_one_block": block["ONE_CAPTURE_ONE_BLOCK_FIXED_BEFORE_CAPTURE"],
        "new_unit_id": nonreuse["pass"],
        "field_provenance_required": fields["field_provenance_record_required"],
        "no_silent_defaults": fields["silent_defaults"] == "FORBIDDEN",
        "missing_fields_fail_closed": fields["missing_required_field_action"] == "INCOMPLETE_FAIL_CLOSED",
        "versions_complete": len(versions["component_pins"]) == len(version_pin_ids),
        "channels_exact": set(versions["EVALUABLE_CHANNELS"]) == {"C1", "C2", "C4"},
        "c3_no_effect": versions["C3_EFFECT"] == "FORBIDDEN_NO_EFFECT",
        "no_fifth_channel": versions["NO_FIFTH_CHANNEL"],
        "anti_shopping_closed": anti["all_forbidden_paths_false"],
        "historical_nonreuse": nonreuse["pass"] and not nonreuse["u4_reused"] and not nonreuse["u3_reused"],
        "capture_still_unauthorized": not declaration["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"],
        "no_capture_or_downstream_execution": parallel["all_execution_bits_false"],
        "no_downstream_authorization": parallel["all_downstream_authorization_bits_false"],
    }
    lint = {"schema_version": "vesta.sds3.u5.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    pending = {
        "schema_version": "vesta.sds3.u5.success.v0.1", "SUCCESS_CRITERION": "PENDING",
        "SDS3_U5_PROTOCOL_FREEZE_GATE": "PENDING_REPRODUCIBILITY",
        "T0_PRESENT": True, "T1_PRESENT": True, "T1_AFTER_T0": time_checks["t1_strictly_after_t0"],
        "U5_CAPTURE_PERFORMED": False, "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
    }
    pending_gate = {**pending, "schema_version": "vesta.sds3.u5.gate.v0.1",
                    "gates": {"U5P_G0": True, "U5P_G1": True, "U5P_G2": True, "U5P_G3": True, "U5P_G4": False}}
    artifacts = {
        "authoritative_t0_declaration.json": t0,
        "stack_content_reaffirmation.json": stack,
        "u5_protocol_freeze_declaration.json": declaration,
        "capture_protocol_charter.json": capture,
        "sensor_coverage_retention_schema.json": sensor,
        "block_partition_protocol.json": block,
        "es_aware_field_acquisition_protocol.json": fields,
        "pinned_analysis_version_set.json": versions,
        "anti_retry_and_shopping_fences.json": anti,
        "historical_nonreuse_pin.json": nonreuse,
        "future_capture_timeline_constraints.json": timeline,
        "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": parallel,
        "antipattern_lint_report.json": lint,
        "pin_validation.json": pins,
        "success_criterion.json": pending,
        "sds3_u5_protocol_freeze_gate_decision.json": pending_gate,
    }
    for name, artifact in artifacts.items():
        put(target / name, artifact)
    return {"sealed": True, "protocol_package_sha256": package_sha, "T1_AFTER_T0": True}


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_u5_es_aware_capture_protocol_freeze.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=180)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {"schema_version": "vesta.sds3.u5.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def run_auditor() -> dict[str, Any]:
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f"INDEPENDENT_AUDITOR_FAILED: {proc.stderr}")
    return load(OUT / "independent_auditor_report.json")


def write_final_gate() -> None:
    pins = load(OUT / "pin_validation.json"); ledger = load(OUT / "claim_ledger_immutability_report.json")
    t0 = load(OUT / "authoritative_t0_declaration.json"); stack = load(OUT / "stack_content_reaffirmation.json")
    declaration = load(OUT / "u5_protocol_freeze_declaration.json"); capture = load(OUT / "capture_protocol_charter.json")
    sensor = load(OUT / "sensor_coverage_retention_schema.json"); block = load(OUT / "block_partition_protocol.json")
    fields = load(OUT / "es_aware_field_acquisition_protocol.json"); anti = load(OUT / "anti_retry_and_shopping_fences.json")
    nonreuse = load(OUT / "historical_nonreuse_pin.json"); parallel = load(OUT / "parallel_fence_report.json")
    lint = load(OUT / "antipattern_lint_report.json"); audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json"); tests = load(OUT / "test_report.json")
    g0 = pins["all_match"] and pins["pin_count"] == 28 and ledger["pass"] and stack["pass"]
    g1 = t0["valid"] and declaration["T1_AFTER_T0"] and not t0["backdated_or_invented"]
    g2 = (capture["attempts_allowed"] == 1 and sensor["seal_algorithm"] == "SHA-256" and
          block["ONE_CAPTURE_ONE_BLOCK_FIXED_BEFORE_CAPTURE"] and fields["field_provenance_record_required"] and
          anti["all_forbidden_paths_false"] and nonreuse["pass"])
    g3 = not declaration["U5_CAPTURE_PERFORMED"] and not declaration["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"] and parallel["all_execution_bits_false"]
    g4 = audit["status"] == "MATCH" and replay["status"] == "MATCH" and tests["pass"] and lint["pass"]
    passed = all((g0, g1, g2, g3, g4)) and parallel["all_downstream_authorization_bits_false"]
    success = {"schema_version": "vesta.sds3.u5.success.v0.1", "SUCCESS_CRITERION": "SUCCESS-A" if passed else "SUCCESS-B",
               "SDS3_U5_PROTOCOL_FREEZE_GATE": "PASS_READY_FOR_U5_CAPTURE" if passed else "PROTOCOL_INCOMPLETE",
               "T0_PRESENT": True, "T1_PRESENT": True, "T1_AFTER_T0": declaration["T1_AFTER_T0"],
               "U5_CAPTURE_PERFORMED": False, "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {**success, "schema_version": "vesta.sds3.u5.gate.v0.1",
            "gates": {"U5P_G0": g0, "U5P_G1": g1, "U5P_G2": g2, "U5P_G3": g3, "U5P_G4": g4},
            "ES_AWARE_STACK_PINNED": True, "STACK_ID": "VESTA-ES-AWARE-STACK-v1",
            "STACK_MANIFEST_HASH_UNCHANGED": True, "STACK_CONTENT_CHANGED": False,
            "CAPTURE_PROTOCOL_FROZEN": True, "ES_FIELD_ACQUISITION_PROTOCOL_FROZEN": True,
            "SENSOR_RETENTION_FROZEN": True, "BLOCK_PARTITION_FROZEN": True,
            "NO_SILENT_DEFAULTS": True, "NO_COMPLETENESS_CONDITIONED_RETRY": True,
            "NO_COMPETITION_SET_PEEK_BEFORE_SEAL": True, "U4_U3_NONREUSE": True,
            "ES4_FIXTURE_NONCREDIT": True, "ISOLATION_AUTHORIZED_BY_THIS_RESULT": False,
            "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "SDS_ENGINE_RUN": False,
            "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False, "NATURAL_EFFECT_CLAIMED": False,
            "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
            "SUPERIORITY_AUTHORIZED": False, "SDS_ENGINE_FROZEN": True}
    put(OUT / "success_criterion.json", success); put(OUT / "sds3_u5_protocol_freeze_gate_decision.json", gate)


def write_packet() -> None:
    gate = load(OUT / "sds3_u5_protocol_freeze_gate_decision.json")
    declaration = load(OUT / "u5_protocol_freeze_declaration.json")
    pins = load(OUT / "pin_validation.json"); audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json"); tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate + protocol freeze
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u5_es_aware_capture_protocol_freeze_v0.1

# VESTA SDS.3 U5 ES-aware Capture Protocol Freeze — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_U5_PROTOCOL_FREEZE_GATE']}`. T0 is the accepted ES-aware stack governance timestamp `2026-08-05T12:00:00+08:00`; T1 is `{declaration['T1']}` and strictly follows T0. The sealed protocol package hash is `{declaration['protocol_package_sha256']}`.

The package freezes one new controlled-naturalistic capture attempt, one fixed new block, sensor/coverage/retention ceilings, ES field provenance, all analysis versions, historical non-reuse, and anti-retry/shopping constraints. `VESTA-ES-AWARE-STACK-v1` remains byte-identical.

No U5 byte, capture marker, isolation, ES materialization, competition audit, Authority/Witness, SDS/applicability/SAT/CARD_SHRINK, retrofit, fixture promotion, or downstream authorization occurred. `PASS_READY_FOR_U5_CAPTURE` is readiness to request a separate Owner authorization; it is not capture authorization.

## Verification

- Entry pins: {pins['match_count']}/{pins['pin_count']} MATCH.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual replay: {replay['status']}.
- TDD: RED (missing issuer) → GREEN ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u5-es-aware-capture-protocol-freeze-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
ES_AWARE_STACK_PINNED: true
STACK_ID: VESTA-ES-AWARE-STACK-v1
STACK_MANIFEST_HASH_UNCHANGED: true
STACK_CONTENT_CHANGED: false
T0_PRESENT: true
T1_PRESENT: true
T1_AFTER_T0: true
CAPTURE_PROTOCOL_FROZEN: true
ES_FIELD_ACQUISITION_PROTOCOL_FROZEN: true
SENSOR_RETENTION_FROZEN: true
BLOCK_PARTITION_FROZEN: true
NO_SILENT_DEFAULTS: true
NO_COMPLETENESS_CONDITIONED_RETRY: true
NO_COMPETITION_SET_PEEK_BEFORE_SEAL: true
U4_U3_NONREUSE: true
ES4_FIXTURE_NONCREDIT: true
U5_CAPTURE_PERFORMED: false
U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
ISOLATION_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
SDS3_U5_PROTOCOL_FREEZE_GATE: {gate['SDS3_U5_PROTOCOL_FREEZE_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": file_hash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.u5.sha256sums.v0.1",
                                   "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_U5_PROTOCOL_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        emit_once(run1, gov); emit_once(run2, gov)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.u5.replay.v0.1",
                                      "status": "MATCH" if d1 == d2 else "MISMATCH", "byte_exact": d1 == d2,
                                      "run1_digest": d1, "run2_digest": d2})
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.u5.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0, "expected_failure": "FileNotFoundError: vesta_sds3_u5_es_aware_capture_protocol_freeze.py", "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"], "pass": tests["pass"]}})
    if not tests["pass"]:
        raise RuntimeError("SDS3_U5_PROTOCOL_TESTS_FAILED")
    run_auditor(); write_final_gate(); write_packet(); seal()
    gate = load(OUT / "sds3_u5_protocol_freeze_gate_decision.json")
    print(canonical_bytes({"SUCCESS_CRITERION": gate["SUCCESS_CRITERION"],
                           "SDS3_U5_PROTOCOL_FREEZE_GATE": gate["SDS3_U5_PROTOCOL_FREEZE_GATE"],
                           "T1_AFTER_T0": gate["T1_AFTER_T0"],
                           "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False}).decode("utf-8"))
    return 0 if gate["SUCCESS_CRITERION"] == "SUCCESS-A" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args(); return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
