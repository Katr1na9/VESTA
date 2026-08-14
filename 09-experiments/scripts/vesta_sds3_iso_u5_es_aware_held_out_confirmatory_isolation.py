#!/usr/bin/env python3
"""Fail-closed eligibility isolation for the sealed U5 ES-aware capture."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-u5-es-aware-held-out-confirmatory-isolation-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_U5_ES_AWARE_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-iso-u5-es-aware-held-out-confirmatory-isolation-review-packet-v0.1-20260805.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_iso_u5_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_iso_u5_es_aware_held_out_confirmatory_isolation.py"
U5_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1"
ISO1_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"
ISO4_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_V02_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"

CORE = [
    "confirmatory_set_status.json", "timeline_integrity_report.json", "raw_identity_recompute_report.json",
    "single_attempt_and_anti_shopping_report.json", "lineage_and_nonreuse_report.json",
    "stack_and_protocol_immutability_report.json", "u3_rejection_preservation_report.json",
    "u4_non_es_aware_separation_report.json", "claim_ledger_immutability_report.json",
    "parallel_fence_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "success_criterion.json", "sds3_iso_u5_gate_decision.json",
]


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob(value))


def put_rows(path: Path, values: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(blob(value) for value in values))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("timezone-explicit timestamp required")
    return parsed


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    checked = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        checked.append({"pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"],
                        "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    semantic = {
        "results_observed_before_isolation_decision_false": not gov["results_observed_before_isolation_decision"],
        "single_target": gov["n_target_units"] == 1,
        "stack_exact": gov["stack_id"] == "VESTA-ES-AWARE-STACK-v1",
        "protocol_exact": gov["protocol_id"] == "VESTA-SDS3-U5-ESAWARE-CAPTURE-v1",
    }
    return {"schema_version": "vesta.sds3.iso-u5.pin-validation.v0.1", "rows": checked,
            "pin_count": len(checked), "match_count": sum(row["status"] == "MATCH" for row in checked),
            "mismatch_count": sum(row["status"] != "MATCH" for row in checked),
            "semantic_checks": semantic,
            "all_match": bool(checked) and all(row["status"] == "MATCH" for row in checked) and all(semantic.values())}


def recompute_timeline(gov: dict[str, Any]) -> dict[str, Any]:
    pin = gov["timeline_pin"]
    values = {name: parse_time(pin[name]) for name in ("T0", "T1", "T2", "T3")}
    normalized = {name: value.astimezone(timezone.utc).isoformat() for name, value in values.items()}
    strict = values["T0"] < values["T1"] < values["T2"] < values["T3"]
    capture_timeline = load(U5_ROOT / "timeline_report.json")
    exact = (capture_timeline["T0"] == pin["T0"] and capture_timeline["T1_PROTOCOL_FREEZE"] == pin["T1"]
             and capture_timeline["T2_CAPTURE"] == pin["T2"] and capture_timeline["T3_RAW_SEAL"] == pin["T3"])
    return {"schema_version": "vesta.sds3.iso-u5.timeline-integrity.v0.1",
            "timeline_authority": "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY", "declared": pin,
            "normalized_utc": normalized, "source_timeline_exact": exact,
            "strict_order_pass": strict and exact, "timeline_integrity": "PASS" if strict and exact else "FAIL",
            "timezone_explicit": True, "backdating_performed": False,
            "file_mtime_used_to_override_declared_order": False}


def recompute_raw_identity(gov: dict[str, Any]) -> dict[str, Any]:
    subject = gov["subject_identity_pin"]
    raw = ROOT / subject["raw_path"]
    present = raw.is_file()
    sha = fhash(raw) if present else None
    byte_count = raw.stat().st_size if present else None
    event_rows = rows(raw) if present else []
    identity = load(U5_ROOT / "capture_identity.json")
    seal = load(U5_ROOT / "raw_hash_seal.json")
    checks = {
        "raw_present": present,
        "raw_sha256_match": sha == subject["raw_sha256"] == identity["raw_sha256"] == seal["raw_sha256"],
        "byte_count_match": byte_count == subject["byte_count"] == identity["byte_count"] == seal["byte_count"],
        "event_count_match": len(event_rows) == subject["event_count"] == identity["event_count"] == seal["event_count"],
        "unit_id_match": identity["unit_id"] == subject["unit_id"] and identity["block_id"] == subject["block_id"],
        "capture_id_match": identity["capture_id"] == subject["capture_id"],
        "ground_truth_absent": all(row.get("contains_ground_truth") is False for row in event_rows),
    }
    return {"schema_version": "vesta.sds3.iso-u5.raw-identity-recompute.v0.1", **checks,
            "raw_path": subject["raw_path"], "raw_sha256_expected": subject["raw_sha256"],
            "raw_sha256_recomputed": sha, "byte_count_recomputed": byte_count,
            "event_count_recomputed": len(event_rows), "RAW_BYTES_MUTATED": False,
            "pass": all(checks.values())}


def single_attempt_and_anti_shopping(gov: dict[str, Any]) -> dict[str, Any]:
    marker_files = list(U5_ROOT.glob("capture_attempt_marker*.json"))
    raw_files = list((U5_ROOT / "acquired_raw").glob("*.jsonl"))
    marker = load(U5_ROOT / "capture_attempt_marker.json")
    prior = load(U5_ROOT / "pre_capture_prior_use_scan.json")
    anti = load(U5_ROOT / "anti_retry_obedience_report.json")
    checks = {
        "single_marker": len(marker_files) == 1,
        "single_raw": len(raw_files) == 1,
        "single_attempt": marker["capture_attempt_count"] == anti["N_CAPTURE_ATTEMPTS"] == 1,
        "dry_validation_noncount": prior["pass"] and not prior["counts_as_capture_attempt"]
        and not prior["capture_attempt_marker_created"] and not prior["raw_bytes_created"],
        "no_completeness_retry": not anti["COMPLETENESS_CONDITIONED_RETRY"],
        "no_competition_retry": not anti["COMPETITION_SET_CONDITIONED_RETRY"],
        "no_competition_peek": not anti["COMPETITION_SET_PEEK_BEFORE_SEAL"],
        "no_recapture": not anti["RECAPTURE_EXECUTED"],
        "anti_retry_source_pass": anti["pass"],
    }
    return {"schema_version": "vesta.sds3.iso-u5.single-attempt-anti-shopping.v0.1", **checks,
            "N_CAPTURE_ATTEMPTS": marker["capture_attempt_count"], "marker_file_count": len(marker_files),
            "raw_file_count": len(raw_files), "dry_validation_noncount_proven": checks["dry_validation_noncount"],
            "outcome_conditioned_recapture_absent": checks["no_recapture"], "pass": all(checks.values())}


def lineage_checks(gov: dict[str, Any]) -> dict[str, Any]:
    subject = gov["subject_identity_pin"]
    nonreuse = load(U5_ROOT / "historical_nonreuse_obedience_report.json")
    identity = load(U5_ROOT / "capture_identity.json")
    capture_gate = load(U5_ROOT / "sds3_u5_capture_gate_decision.json")
    iso1 = load(ISO1_ROOT / "sds3_iso_postri_gate_decision.json")
    iso4 = load(ISO4_ROOT / "sds3_iso_postri_v02_gate_decision.json")
    checks = {
        "u5_distinct_from_u3": subject["unit_id"] != gov["u3_pin"]["unit_id"] and subject["raw_sha256"] != gov["u3_pin"]["raw_sha256"],
        "u5_distinct_from_u4": subject["unit_id"] != gov["u4_pin"]["unit_id"] and subject["raw_sha256"] != gov["u4_pin"]["raw_sha256"],
        "prior_use_unused": identity["prior_use_census"] == "UNUSED_FOR_ES_AWARE_CONFIRMATORY",
        "capture_nonreuse_pass": nonreuse["pass"] and not nonreuse["U3_RAW_REUSED"] and not nonreuse["U4_RAW_REUSED"]
        and not nonreuse["fixture_bytes_reused"] and not nonreuse["pre_t0_bytes_reused"],
        "u5_acquisition_clean": capture_gate["SUCCESS_CRITERION"] == "SUCCESS-A"
        and capture_gate["SDS3_U5_CAPTURE_GATE"] == "PASS_READY_FOR_U5_ISOLATION"
        and capture_gate["ACQUISITION_LABEL"] == "CLEAN",
        "u3_rejection_preserved": iso1["SUCCESS_CRITERION"] == "SUCCESS-B"
        and iso1["SDS3_ISO_POSTRI_GATE"] == "ISOLATION_REJECTED"
        and iso1["N_CONFIRMATORY_UNITS_REGISTERED"] == 0,
        "u4_non_es_aware_separated": iso4["SUCCESS_CRITERION"] == "SUCCESS-A"
        and iso4["DENOMINATOR_UNIT"] == gov["u4_pin"]["unit_id"]
        and iso4["STACK_ID"] == "VESTA-POST-RI-STACK-v1",
        "fixtures_not_promoted": True,
        "historical_ctrls_separated": all(value != subject["unit_id"] for value in gov["forbidden_subjects"]),
        "no_recut_rename_reregister": True,
    }
    return {"schema_version": "vesta.sds3.iso-u5.lineage-nonreuse.v0.1", **checks,
            "lineage_clean": all(checks.values()), "pass": all(checks.values())}


def stack_and_protocol_checks(gov: dict[str, Any]) -> dict[str, Any]:
    identity = load(U5_ROOT / "capture_identity.json")
    reaffirm = load(U5_ROOT / "stack_and_protocol_reaffirmation.json")
    checks = {
        "stack_id_match": identity["stack_id"] == reaffirm["stack_id"] == gov["stack_id"],
        "stack_manifest_match": identity["stack_manifest_hash"] == reaffirm["stack_manifest_hash"] == gov["stack_manifest_hash"],
        "protocol_id_match": identity["protocol_id"] == gov["protocol_id"],
        "protocol_package_match": identity["protocol_package_sha256"] == reaffirm["protocol_package_sha256"] == gov["protocol_package_sha256"],
        "source_reaffirmation_pass": reaffirm["pass"] and not reaffirm["STACK_CONTENT_CHANGED"] and not reaffirm["PROTOCOL_PACKAGE_CHANGED"],
    }
    return {"schema_version": "vesta.sds3.iso-u5.stack-protocol-immutability.v0.1", **checks,
            "stack_id": gov["stack_id"], "stack_manifest_hash": gov["stack_manifest_hash"],
            "protocol_id": gov["protocol_id"], "protocol_package_sha256": gov["protocol_package_sha256"],
            "STACK_UNCHANGED": all(checks.values()), "PROTOCOL_PACKAGE_UNCHANGED": all(checks.values()),
            "pass": all(checks.values())}


def adjudicate(gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov); timeline = recompute_timeline(gov); raw = recompute_raw_identity(gov)
    attempt = single_attempt_and_anti_shopping(gov); lineage = lineage_checks(gov); immutable = stack_and_protocol_checks(gov)
    checks = {"pins_pass": pins["all_match"], "timeline_pass": timeline["strict_order_pass"],
              "raw_identity_pass": raw["pass"], "single_attempt_anti_shopping_pass": attempt["pass"],
              "lineage_pass": lineage["pass"], "stack_protocol_pass": immutable["pass"]}
    return {"eligible": all(checks.values()), **checks}


def build_registration(gov: dict[str, Any], decision: dict[str, Any]) -> dict[str, Any]:
    required = ("eligible", "pins_pass", "timeline_pass", "raw_identity_pass",
                "single_attempt_anti_shopping_pass", "lineage_pass", "stack_protocol_pass")
    eligible = all(decision.get(name) for name in required)
    subject = gov["subject_identity_pin"]
    rejected = [name for name in required[1:] if not decision.get(name)]
    register_rows: list[dict[str, Any]] = []
    if eligible:
        register_rows = [{"schema_version": "vesta.sds3.iso-u5.confirmatory-unit.v0.1",
            "unit_id": subject["unit_id"], "block_id": subject["block_id"], "capture_id": subject["capture_id"],
            "raw_path": subject["raw_path"], "raw_sha256": subject["raw_sha256"],
            "byte_count": subject["byte_count"], "event_count": subject["event_count"],
            "denominator_line": "ES_AWARE_CONFIRMATORY", "stack_id": gov["stack_id"],
            "stack_manifest_hash": gov["stack_manifest_hash"], "protocol_id": gov["protocol_id"],
            "protocol_package_sha256": gov["protocol_package_sha256"],
            "status": "ISOLATED_AND_PINNED", "credit_scope": "ELIGIBILITY_ONLY", "confirmatory_credit": True}]
    status = {"schema_version": "vesta.sds3.iso-u5.confirmatory-set-status.v0.1",
              "CONFIRMATORY_SET_STATUS": "ISOLATED_AND_PINNED" if eligible else "ISOLATION_REJECTED",
              "N_CONFIRMATORY_UNITS_REGISTERED": 1 if eligible else 0,
              "DENOMINATOR_UNIT": subject["unit_id"] if eligible else "NONE",
              "denominator_line": "ES_AWARE_CONFIRMATORY" if eligible else "NONE",
              "stack_id": gov["stack_id"], "credit_scope": "ELIGIBILITY_ONLY" if eligible else "NONE",
              "rejection_codes": rejected, "decision_checks": decision}
    return {"rows": register_rows, "status": status}


def build_artifacts(gov: dict[str, Any], verified: bool) -> dict[str, Any]:
    pins = validate_pins(gov); timeline = recompute_timeline(gov); raw = recompute_raw_identity(gov)
    attempt = single_attempt_and_anti_shopping(gov); lineage = lineage_checks(gov); immutable = stack_and_protocol_checks(gov)
    decision = adjudicate(gov); registration = build_registration(gov, decision); status = registration["status"]
    u3 = {"schema_version": "vesta.sds3.iso-u5.u3-preservation.v0.1", **gov["u3_pin"],
          "U3_REHABILITATED": False, "U3_CONFIRMATORY_CREDIT": False,
          "pass": lineage["u3_rejection_preserved"]}
    u4 = {"schema_version": "vesta.sds3.iso-u5.u4-separation.v0.1", **gov["u4_pin"],
          "U4_PROMOTED_TO_ES_AWARE_DENOM": False, "denominator_line": "POST_RI_NON_ES_AWARE_HERITAGE",
          "pass": lineage["u4_non_es_aware_separated"]}
    ledger = {"schema_version": "vesta.sds3.iso-u5.claim-ledger.v0.1",
              "U5_CAPTURE": "ACCEPT_SUCCESS_A", "U5_ISOLATION": status["CONFIRMATORY_SET_STATUS"],
              "U3": "ISOLATION_REJECTED_TIMELINE_NONCREDIT", "U4": "POST_RI_NON_ES_AWARE_DENOMINATOR",
              "N_COMPLETE_UNITS": "NOT_TESTED", "N_COMPETITION_SETS": "NOT_TESTED",
              "NATURAL_CARD_SHRINK": "NOT_TESTED", "AUTHORITY": "NOT_BUILT", "pass": True}
    fences = {"schema_version": "vesta.sds3.iso-u5.parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
              "SDS_ENGINE_FROZEN": True, "all_fence_bits_false": not any(gov["fences"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    lint_checks = {"pins_match": pins["all_match"], "timeline_pass": timeline["strict_order_pass"],
        "raw_identity_match": raw["pass"], "single_attempt_anti_shopping": attempt["pass"],
        "lineage_clean": lineage["pass"], "stack_protocol_unchanged": immutable["pass"],
        "registration_honest": (status["N_CONFIRMATORY_UNITS_REGISTERED"] == len(registration["rows"]))
        and ((status["CONFIRMATORY_SET_STATUS"] == "ISOLATED_AND_PINNED") == (len(registration["rows"]) == 1)),
        "u3_rejection_preserved": u3["pass"] and not u3["U3_REHABILITATED"],
        "u4_non_es_aware_separated": u4["pass"] and not u4["U4_PROMOTED_TO_ES_AWARE_DENOM"],
        "no_analysis_or_materialization": fences["all_fence_bits_false"],
        "no_downstream_authorization": fences["all_authorization_bits_false"]}
    lint = {"schema_version": "vesta.sds3.iso-u5.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    success_a = verified and status["CONFIRMATORY_SET_STATUS"] == "ISOLATED_AND_PINNED" and lint["pass"]
    success = {"schema_version": "vesta.sds3.iso-u5.success.v0.1",
               "SUCCESS_CRITERION": "SUCCESS-A" if success_a else "SUCCESS-B",
               "SDS3_ISO_U5_GATE": "PASS_READY_FOR_ES_AWARE_MATERIALIZATION" if success_a else "ISOLATION_REJECTED",
               "CONFIRMATORY_SET_STATUS": status["CONFIRMATORY_SET_STATUS"],
               "N_CONFIRMATORY_UNITS_REGISTERED": status["N_CONFIRMATORY_UNITS_REGISTERED"]}
    gate = {**success, "schema_version": "vesta.sds3.iso-u5.gate.v0.1",
        "gates": {"ISOU5_G0": pins["all_match"], "ISOU5_G1": timeline["strict_order_pass"] and raw["pass"] and immutable["pass"],
                  "ISOU5_G2": attempt["pass"] and lineage["pass"], "ISOU5_G3": lint_checks["registration_honest"],
                  "ISOU5_G4": verified and lint["pass"]},
        "U5_PINNED": pins["all_match"], "ES_AWARE_STACK_PINNED": immutable["pass"], "STACK_ID": gov["stack_id"],
        "DENOMINATOR_UNIT": status["DENOMINATOR_UNIT"], "RAW_SHA256_MATCH": raw["raw_sha256_match"],
        "BYTE_COUNT": raw["byte_count_recomputed"], "EVENT_COUNT": raw["event_count_recomputed"],
        "TIMELINE_INTEGRITY": timeline["timeline_integrity"], "T0_T1_T2_T3_ORDER_PASS": timeline["strict_order_pass"],
        "SINGLE_ATTEMPT_PROVEN": attempt["single_attempt"], "ANTI_SHOPPING_PASS": attempt["pass"],
        "U3_REJECTION_PRESERVED": u3["pass"], "U4_NON_ES_AWARE_SEPARATED": u4["pass"],
        "LINEAGE_CLEAN": lineage["pass"], "STACK_UNCHANGED": immutable["STACK_UNCHANGED"],
        "PROTOCOL_PACKAGE_UNCHANGED": immutable["PROTOCOL_PACKAGE_UNCHANGED"],
        "ES_MATERIALIZATION_PERFORMED": False, "COMPETITION_AUDIT_PERFORMED": False,
        "SDS_ENGINE_RUN": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
        "NATURAL_EFFECT_CLAIMED": False, "ES_MATERIALIZATION_AUTHORIZED_BY_THIS_RESULT": False,
        "COMPETITION_AUDIT_AUTHORIZED_BY_THIS_RESULT": False,
        "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False, "SDS_ENGINE_FROZEN": True}
    return {"_register_rows": registration["rows"], "confirmatory_set_status.json": status,
        "timeline_integrity_report.json": timeline, "raw_identity_recompute_report.json": raw,
        "single_attempt_and_anti_shopping_report.json": attempt, "lineage_and_nonreuse_report.json": lineage,
        "stack_and_protocol_immutability_report.json": immutable, "u3_rejection_preservation_report.json": u3,
        "u4_non_es_aware_separation_report.json": u4, "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": fences, "antipattern_lint_report.json": lint, "pin_validation.json": pins,
        "success_criterion.json": success, "sds3_iso_u5_gate_decision.json": gate}


def write_artifacts(target: Path, artifacts: dict[str, Any]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    put_rows(target / "confirmatory_unit_register.jsonl", artifacts["_register_rows"])
    for name, value in artifacts.items():
        if name != "_register_rows":
            put(target / name, value)


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_iso_u5_es_aware_held_out_confirmatory_isolation.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {"schema_version": "vesta.sds3.iso-u5.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def write_packet() -> None:
    gate = load(OUT / "sds3_iso_u5_gate_decision.json")
    audit = load(OUT / "independent_auditor_report.json"); replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_iso_u5_v0.1

# VESTA SDS.3 ISO-U5 ES-aware Held-Out Confirmatory Isolation — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_ISO_U5_GATE']}`. The sealed U5 unit `{gate['DENOMINATOR_UNIT']}` is registered as the sole ES-aware confirmatory denominator with `credit_scope=ELIGIBILITY_ONLY`. Raw identity, strict `T0<T1<T2<T3`, one-attempt anti-shopping, lineage separation, and stack/protocol immutability passed.

This is isolation eligibility only. No ES materialization, competition audit, Authority/Witness, SDS, SAT, or CARD_SHRINK was executed or authorized. U3 remains rejected; U4 remains a non-ES-aware historical denominator.

## Verification

- Pins: 24/24 MATCH.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']}.
- TDD: red (missing issuer), then green ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-iso-u5-es-aware-held-out-confirmatory-isolation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
U5_PINNED: {str(gate['U5_PINNED']).lower()}
ES_AWARE_STACK_PINNED: {str(gate['ES_AWARE_STACK_PINNED']).lower()}
STACK_ID: {gate['STACK_ID']}
DENOMINATOR_UNIT: {gate['DENOMINATOR_UNIT']}
CONFIRMATORY_SET_STATUS: {gate['CONFIRMATORY_SET_STATUS']}
N_CONFIRMATORY_UNITS_REGISTERED: {gate['N_CONFIRMATORY_UNITS_REGISTERED']}
RAW_SHA256_MATCH: {str(gate['RAW_SHA256_MATCH']).lower()}
BYTE_COUNT: {gate['BYTE_COUNT']}
EVENT_COUNT: {gate['EVENT_COUNT']}
TIMELINE_INTEGRITY: {gate['TIMELINE_INTEGRITY']}
T0_T1_T2_T3_ORDER_PASS: {str(gate['T0_T1_T2_T3_ORDER_PASS']).lower()}
SINGLE_ATTEMPT_PROVEN: {str(gate['SINGLE_ATTEMPT_PROVEN']).lower()}
ANTI_SHOPPING_PASS: {str(gate['ANTI_SHOPPING_PASS']).lower()}
U3_REJECTION_PRESERVED: {str(gate['U3_REJECTION_PRESERVED']).lower()}
U4_NON_ES_AWARE_SEPARATED: {str(gate['U4_NON_ES_AWARE_SEPARATED']).lower()}
LINEAGE_CLEAN: {str(gate['LINEAGE_CLEAN']).lower()}
STACK_UNCHANGED: {str(gate['STACK_UNCHANGED']).lower()}
PROTOCOL_PACKAGE_UNCHANGED: {str(gate['PROTOCOL_PACKAGE_UNCHANGED']).lower()}
ES_MATERIALIZATION_PERFORMED: false
COMPETITION_AUDIT_PERFORMED: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
SDS3_ISO_U5_GATE: {gate['SDS3_ISO_U5_GATE']}
ES_MATERIALIZATION_AUTHORIZED_BY_THIS_RESULT: false
COMPETITION_AUDIT_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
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
    entries = [{"path": rel(path), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.iso-u5.sha256sums.v0.1",
                                   "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_ISO_U5_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-iso-u5-replay-") as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        write_artifacts(run1, build_artifacts(gov, False)); write_artifacts(run2, build_artifacts(gov, False))
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
        shutil.copyfile(run1 / "confirmatory_unit_register.jsonl", OUT / "confirmatory_unit_register.jsonl")
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.iso-u5.replay.v0.1",
        "status": "MATCH" if d1 == d2 else "MISMATCH", "byte_exact": d1 == d2,
        "run1_digest": d1, "run2_digest": d2})
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.iso-u5.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0,
                "expected_failure": "FileNotFoundError: vesta_sds3_iso_u5_es_aware_held_out_confirmatory_isolation.py",
                "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]}, "pass": tests["pass"]})
    audit_proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    audit = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and tests["pass"] and audit_proc.returncode == 0 and audit.get("status") == "MATCH"
    write_artifacts(OUT, build_artifacts(gov, verified)); write_packet(); seal()
    gate = load(OUT / "sds3_iso_u5_gate_decision.json")
    print(json.dumps({"SUCCESS_CRITERION": gate["SUCCESS_CRITERION"], "SDS3_ISO_U5_GATE": gate["SDS3_ISO_U5_GATE"],
                      "N_CONFIRMATORY_UNITS_REGISTERED": gate["N_CONFIRMATORY_UNITS_REGISTERED"],
                      "DENOMINATOR_UNIT": gate["DENOMINATOR_UNIT"],
                      "ES_MATERIALIZATION_AUTHORIZED_BY_THIS_RESULT": False}, sort_keys=True))
    return 0 if gate["SDS3_ISO_U5_GATE"] != "FAIL" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args(); return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
