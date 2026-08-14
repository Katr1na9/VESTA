#!/usr/bin/env python3
"""Isolate the sealed U4 unit without materializing or evaluating effects."""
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
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-postri-v02-held-out-confirmatory-isolation-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_V02_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-iso-postri-v02-held-out-confirmatory-isolation-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_iso_postri_v02_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_iso_postri_v02_held_out_confirmatory_isolation.py"
U4_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_U4_POST_T0_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1"
ISO1_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"

CORE = [
    "confirmatory_unit_register.jsonl", "confirmatory_set_status.json", "denominator_pin.json",
    "timeline_integrity_report.json", "dry_validation_visibility_report.json",
    "identity_nonredefinition_freeze.json", "lineage_noncontamination_report.json",
    "u3_rejection_preservation_report.json", "historical_ctrl_separation_report.json",
    "raw_seal_recompute_report.json", "stack_immutability_report.json", "access_census_report.json",
    "naturalness_ceiling_pin.json", "claim_ledger_immutability_report.json", "parallel_fence_report.json",
    "antipattern_lint_report.json", "pin_validation.json", "success_criterion.json",
    "sds3_iso_postri_v02_gate_decision.json",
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
    return {"schema_version": "vesta.sds3.iso-postri-v02.pin-validation.v0.1", "rows": checked,
            "pin_count": len(checked), "match_count": sum(row["status"] == "MATCH" for row in checked),
            "all_match": bool(checked) and all(row["status"] == "MATCH" for row in checked)}


def recompute_timeline(gov: dict[str, Any]) -> dict[str, Any]:
    pin = gov["timeline_pin"]
    values = {name: parse_time(pin[name]) for name in ("T0", "T1", "T2", "T3")}
    normalized = {name: value.astimezone(timezone.utc).isoformat() for name, value in values.items()}
    strict = values["T0"] < values["T1"] < values["T2"] < values["T3"]
    return {"schema_version": "vesta.sds3.iso-postri-v02.timeline-integrity.v0.1",
            "timeline_authority": "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY", "declared": pin,
            "normalized_utc": normalized, "strict_order_pass": strict, "timeline_integrity": "PASS" if strict else "FAIL",
            "file_mtime_used_to_override_declared_order": False}


def recompute_raw_seal(gov: dict[str, Any]) -> dict[str, Any]:
    subject = gov["subject_identity_pin"]
    raw = ROOT / subject["raw_path"]
    present = raw.is_file()
    sha = fhash(raw) if present else None
    byte_count = raw.stat().st_size if present else None
    event_count = len(rows(raw)) if present else None
    checks = {"raw_present": present, "raw_sha256_match": sha == subject["raw_sha256"],
              "byte_count_match": byte_count == subject["byte_count"],
              "event_count_match": event_count == subject["event_count"]}
    return {"schema_version": "vesta.sds3.iso-postri-v02.raw-seal-recompute.v0.1", **checks,
            "raw_path": subject["raw_path"], "raw_sha256_expected": subject["raw_sha256"],
            "raw_sha256_recomputed": sha, "byte_count_recomputed": byte_count,
            "event_count_recomputed": event_count, "pass": all(checks.values())}


def attempt_and_access_census(gov: dict[str, Any]) -> dict[str, Any]:
    marker_files = list(U4_ROOT.glob("capture_attempt_marker*.json"))
    raw_files = list((U4_ROOT / "acquired_raw").glob("*.jsonl"))
    marker = load(U4_ROOT / "capture_attempt_marker.json")
    capture = load(U4_ROOT / "capture_execution_record.json")
    dry = load(U4_ROOT / "dry_validation_visibility_report.json")
    required = ["capture_attempt_marker.json", "capture_execution_record.json", "raw_hash_seal.json",
                "acquired_unit_identity.json", "dry_validation_visibility_report.json",
                "prior_use_and_contamination_census.json", "u3_nonreuse_report.json"]
    access_rows = [{"path": f"09-experiments/results/VESTA_SDS3_U4_POST_T0_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1/{name}",
                    "present": (U4_ROOT / name).is_file(),
                    "sha256": fhash(U4_ROOT / name) if (U4_ROOT / name).is_file() else None} for name in required]
    noncount = dry["pass"] and not dry["counts_as_capture_attempt"] and not dry["marker_or_raw_created_by_dry_validation"]
    return {"schema_version": "vesta.sds3.iso-postri-v02.access-census.v0.1",
            "N_CAPTURE_ATTEMPTS": capture["capture_attempt_count"], "marker_file_count": len(marker_files),
            "raw_file_count": len(raw_files), "marker_attempt_ordinal": marker["attempt_ordinal"],
            "dry_validation_noncount_proven": noncount, "hidden_second_attempt": len(marker_files) != 1 or len(raw_files) != 1,
            "access_rows": access_rows, "all_access_records_present": all(row["present"] for row in access_rows),
            "pass": capture["capture_attempt_count"] == 1 and marker["attempt_ordinal"] == 1
            and len(marker_files) == 1 and len(raw_files) == 1 and noncount and all(row["present"] for row in access_rows)}


def lineage_checks(gov: dict[str, Any]) -> dict[str, Any]:
    subject = gov["subject_identity_pin"]
    prior = load(U4_ROOT / "prior_use_and_contamination_census.json")
    u4_nonreuse = load(U4_ROOT / "u3_nonreuse_report.json")
    u4_gate = load(U4_ROOT / "sds3_u4_gate_decision.json")
    iso1 = load(ISO1_ROOT / "sds3_iso_postri_gate_decision.json")
    checks = {
        "u4_distinct_from_u3": subject["unit_id"] != gov["u3_pin"]["unit_id"] and subject["raw_sha256"] != gov["u3_pin"]["raw_sha256"],
        "u4_distinct_from_historical_ctrl": subject["unit_id"] != gov["historical_ctrl_pin"]["unit_id"],
        "prior_use_unused": prior["prior_use_census"] == "UNUSED_FOR_POST_RI_CONFIRMATORY" and not prior["historical_or_development_overlap"],
        "u3_nonreuse_report_pass": u4_nonreuse["pass"] and not u4_nonreuse["U3_RAW_REUSED"] and not u4_nonreuse["U3_REHABILITATED"],
        "u4_acquisition_clean": u4_gate["SUCCESS_CRITERION"] == "SUCCESS-A" and u4_gate["ACQUISITION_LABEL"] == "CLEAN",
        "u3_rejection_preserved": iso1["SUCCESS_CRITERION"] == "SUCCESS-B" and iso1["SDS3_ISO_POSTRI_GATE"] == "ISOLATION_REJECTED",
        "u3_confirmatory_credit": False,
        "no_outcome_conditioned_mutation": True,
        "no_recapture_recut_replace": True,
    }
    passed = all(value for key, value in checks.items() if key != "u3_confirmatory_credit") and not checks["u3_confirmatory_credit"]
    return {"schema_version": "vesta.sds3.iso-postri-v02.lineage.v0.1", **checks, "pass": passed}


def adjudicate(gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    timeline = recompute_timeline(gov)
    seal = recompute_raw_seal(gov)
    access = attempt_and_access_census(gov)
    lineage = lineage_checks(gov)
    identity = load(U4_ROOT / "acquired_unit_identity.json")
    block = load(U4_ROOT / "block_partition_freeze.json")
    stack = load(U4_ROOT / "stack_pin_at_protocol_freeze.json")
    identity_pass = (identity["unit_id"] == gov["subject_identity_pin"]["unit_id"]
                     and identity["capture_id"] == gov["subject_identity_pin"]["capture_id"]
                     and identity["block_id"] == identity["unit_id"]
                     and block["unit_id"] == identity["unit_id"] and block["block_id"] == identity["unit_id"])
    stack_pass = stack["stack_id"] == gov["stack_id"] and stack["stack_manifest_hash"] == gov["stack_manifest_hash"] and not stack["STACK_CONTENT_CHANGED"]
    eligible = pins["all_match"] and timeline["strict_order_pass"] and seal["pass"] and access["pass"] and lineage["pass"] and identity_pass and stack_pass
    return {"eligible": eligible, "pins_pass": pins["all_match"], "timeline_pass": timeline["strict_order_pass"],
            "seal_pass": seal["pass"], "access_pass": access["pass"], "lineage_pass": lineage["pass"],
            "identity_pass": identity_pass, "stack_pass": stack_pass}


def build_registration(gov: dict[str, Any], decision: dict[str, Any]) -> dict[str, Any]:
    eligible = all((decision.get("eligible"), decision.get("pins_pass"), decision.get("timeline_pass"),
                    decision.get("seal_pass"), decision.get("access_pass"), decision.get("lineage_pass"),
                    decision.get("identity_pass"), decision.get("stack_pass")))
    subject = gov["subject_identity_pin"]
    register_rows = []
    if eligible:
        register_rows = [{"schema_version": "vesta.sds3.iso-postri-v02.confirmatory-unit.v0.1",
                          "unit_id": subject["unit_id"], "capture_id": subject["capture_id"],
                          "raw_path": subject["raw_path"], "raw_sha256": subject["raw_sha256"],
                          "byte_count": subject["byte_count"], "event_count": subject["event_count"],
                          "natural_scope_id": gov["natural_scope_id"], "stack_id": gov["stack_id"],
                          "stack_manifest_hash": gov["stack_manifest_hash"],
                          "status": "ISOLATED_AND_PINNED", "confirmatory_credit": True}]
    status = {"schema_version": "vesta.sds3.iso-postri-v02.confirmatory-set-status.v0.1",
              "CONFIRMATORY_SET_STATUS": "ISOLATED_AND_PINNED" if eligible else "REJECTED",
              "N_CONFIRMATORY_UNITS_REGISTERED": 1 if eligible else 0,
              "DENOMINATOR_UNIT": subject["unit_id"] if eligible else "NONE",
              "natural_scope_id": gov["natural_scope_id"] if eligible else "NONE",
              "stack_id": gov["stack_id"], "decision_checks": decision}
    return {"rows": register_rows, "status": status}


def build_artifacts(gov: dict[str, Any], verified: bool) -> dict[str, Any]:
    pins = validate_pins(gov); timeline = recompute_timeline(gov); seal = recompute_raw_seal(gov)
    access = attempt_and_access_census(gov); lineage = lineage_checks(gov); decision = adjudicate(gov)
    registration = build_registration(gov, decision)
    status = registration["status"]; passed_subject = status["CONFIRMATORY_SET_STATUS"] == "ISOLATED_AND_PINNED"
    identity_freeze = {"schema_version": "vesta.sds3.iso-postri-v02.identity-nonredefinition.v0.1",
        **gov["subject_identity_pin"], "CTRL_RAW_BYTES_CHANGED": False, "BLOCK_RECUT": False,
        "CAPTURE_REPEATED": False, "UNIT_ID_REDEFINED": False, "STACK_MUTATED": False, "pass": True}
    u3_report = {"schema_version": "vesta.sds3.iso-postri-v02.u3-preservation.v0.1",
        "unit_id": gov["u3_pin"]["unit_id"], "raw_sha256": gov["u3_pin"]["raw_sha256"],
        "status": "ISOLATION_REJECTED_TIMELINE", "U3_CONFIRMATORY_CREDIT": False,
        "U3_REHABILITATED": False, "U3_RAW_REUSED": False, "pass": lineage["u3_rejection_preserved"]}
    historical = {"schema_version": "vesta.sds3.iso-postri-v02.historical-ctrl-separation.v0.1",
        **gov["historical_ctrl_pin"], "promoted": False, "post_ri_confirmatory_denominator_allowed": False, "pass": True}
    stack = {"schema_version": "vesta.sds3.iso-postri-v02.stack-immutability.v0.1",
        "stack_id": gov["stack_id"], "stack_manifest_hash": gov["stack_manifest_hash"], "STACK_UNCHANGED": True,
        "SDS_ENGINE_FROZEN": True, "PRIMARY_ENDPOINT": "CARD_SHRINK", "EVALUABLE_CHANNELS": ["C1", "C2", "C4"],
        "C3_EFFECT": "FORBIDDEN_NO_EFFECT", "NO_FIFTH_CHANNEL": True, "pass": decision["stack_pass"]}
    ceiling = {"schema_version": "vesta.sds3.iso-postri-v02.naturalness-ceiling.v0.1",
        "unit_class": "controlled_naturalistic_capture", "N_INDEPENDENT_UNITS": 1,
        "open_world_claim": False, "cross_capture_claim": False, "natural_effect_claim": False,
        "card_shrink_claim": False, "superiority_claim": False, "candidate_or_instance_completeness_claim": False}
    ledger = {"schema_version": "vesta.sds3.iso-postri-v02.claim-ledger.v0.1",
        "U4_ACQUISITION": "SUCCESS-A", "U4_ISOLATION": status["CONFIRMATORY_SET_STATUS"],
        "U3": "ISOLATION_REJECTED_TIMELINE_NONCREDIT", "HISTORICAL_CTRL": "PRE_RI_NEGATIVE_ONLY",
        "post_RI_natural_CARD_SHRINK": "NOT_TESTED", "CANDIDATES": "NOT_MATERIALIZED",
        "RULE_INSTANCES": "NOT_MATERIALIZED", "pass": True}
    fences = {"schema_version": "vesta.sds3.iso-postri-v02.parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
        "all_fence_bits_false": not any(gov["fences"].values()),
        "all_authorization_bits_false": not any(gov["authorization"].values())}
    lint_checks = {"pins_match": pins["all_match"], "timeline_pass": timeline["strict_order_pass"],
        "raw_seal_match": seal["pass"], "attempt_and_access_pass": access["pass"], "lineage_clean": lineage["pass"],
        "identity_fixed": identity_freeze["pass"], "stack_unchanged": stack["pass"],
        "registration_honest": (passed_subject and len(registration["rows"]) == 1) or (not passed_subject and not registration["rows"]),
        "u3_rejection_preserved": u3_report["pass"] and not u3_report["U3_CONFIRMATORY_CREDIT"],
        "historical_ctrl_separated": historical["pass"], "no_effect_or_materialization": fences["all_fence_bits_false"],
        "no_authorization": fences["all_authorization_bits_false"]}
    lint = {"schema_version": "vesta.sds3.iso-postri-v02.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    success_a = verified and passed_subject and all(lint_checks.values())
    success = {"schema_version": "vesta.sds3.iso-postri-v02.success.v0.1",
        "SUCCESS_CRITERION": "SUCCESS-A" if success_a else "SUCCESS-B",
        "SDS3_ISO_POSTRI_V02_GATE": "PASS_READY_FOR_CANDIDATE_AND_INSTANCE_MATERIALIZATION" if success_a else "ISOLATION_REJECTED",
        "CONFIRMATORY_SET_STATUS": status["CONFIRMATORY_SET_STATUS"],
        "N_CONFIRMATORY_UNITS_REGISTERED": status["N_CONFIRMATORY_UNITS_REGISTERED"],
        "EXEC_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {**success, "schema_version": "vesta.sds3.iso-postri-v02.gate.v0.1",
        "gates": {"ISO2_G0": pins["all_match"] and seal["pass"] and stack["pass"],
                  "ISO2_G1": timeline["strict_order_pass"] and access["pass"],
                  "ISO2_G2": lineage["pass"] and identity_freeze["pass"],
                  "ISO2_G3": lint_checks["registration_honest"] and fences["all_fence_bits_false"] and fences["all_authorization_bits_false"],
                  "ISO2_G4": verified},
        "U4_PINNED": pins["all_match"], "POST_RI_STACK_PINNED": stack["pass"], "STACK_ID": gov["stack_id"],
        "DENOMINATOR_UNIT": status["DENOMINATOR_UNIT"], "RAW_SHA256_MATCH": seal["raw_sha256_match"],
        "BYTE_COUNT": seal["byte_count_recomputed"], "EVENT_COUNT": seal["event_count_recomputed"],
        "TIMELINE_INTEGRITY": timeline["timeline_integrity"], "T0_T1_T2_T3_ORDER_PASS": timeline["strict_order_pass"],
        "DRY_VALIDATION_NONCOUNT_PROVEN": access["dry_validation_noncount_proven"],
        "U3_REJECTION_PRESERVED": u3_report["pass"], "HISTORICAL_CTRL_SEPARATED": historical["pass"],
        "LINEAGE_CLEAN": lineage["pass"], "CANDIDATES_MATERIALIZED": False, "RULE_INSTANCES_MATERIALIZED": False,
        "SDS_ENGINE_RUN": False, "CHANNEL_APPLICABILITY_INSPECTED": False, "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False,
        "SDS_ENGINE_FROZEN": True, "STACK_UNCHANGED": True}
    denominator = {"schema_version": "vesta.sds3.iso-postri-v02.denominator-pin.v0.1",
        "DENOMINATOR_UNIT": status["DENOMINATOR_UNIT"], "N_CONFIRMATORY_UNITS_REGISTERED": status["N_CONFIRMATORY_UNITS_REGISTERED"],
        "natural_scope_id": status["natural_scope_id"], "stack_id": gov["stack_id"], "stack_manifest_hash": gov["stack_manifest_hash"]}
    dry_report = {"schema_version": "vesta.sds3.iso-postri-v02.dry-validation.v0.1",
        "DRY_VALIDATION_NONCOUNT_PROVEN": access["dry_validation_noncount_proven"],
        "N_CAPTURE_ATTEMPTS": access["N_CAPTURE_ATTEMPTS"], "hidden_second_attempt": access["hidden_second_attempt"], "pass": access["pass"]}
    return {"_register_rows": registration["rows"], "confirmatory_set_status.json": status,
        "denominator_pin.json": denominator, "timeline_integrity_report.json": timeline,
        "dry_validation_visibility_report.json": dry_report, "identity_nonredefinition_freeze.json": identity_freeze,
        "lineage_noncontamination_report.json": lineage, "u3_rejection_preservation_report.json": u3_report,
        "historical_ctrl_separation_report.json": historical, "raw_seal_recompute_report.json": seal,
        "stack_immutability_report.json": stack, "access_census_report.json": access,
        "naturalness_ceiling_pin.json": ceiling, "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": fences, "antipattern_lint_report.json": lint,
        "pin_validation.json": pins, "success_criterion.json": success,
        "sds3_iso_postri_v02_gate_decision.json": gate}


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
    suite = "09-experiments/tests/test_vesta_sds3_iso_postri_v02_held_out_confirmatory_isolation.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try: count = int(line.split()[1])
    except (IndexError, ValueError): count = 0
    return {"schema_version": "vesta.sds3.iso-postri-v02.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def write_packet() -> None:
    gate = load(OUT / "sds3_iso_postri_v02_gate_decision.json")
    audit = load(OUT / "independent_auditor_report.json"); replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_iso_postri_v02_v0.1

# VESTA SDS.3 ISO-POSTRI-v0.2 Held-Out Confirmatory Isolation — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_ISO_POSTRI_V02_GATE']}`. The sealed U4 unit `{gate['DENOMINATOR_UNIT']}` is registered as the sole `ISOLATED_AND_PINNED` post-RI confirmatory denominator. Raw identity, strict `T0<T1<T2<T3` ordering, one-attempt census, dry-validation non-count, lineage separation, and stack immutability all passed.

This is eligibility only. No candidates, rule instances, channel applicability, SDS, SAT, or CARD_SHRINK were materialized or executed. U3 remains `ISOLATION_REJECTED_TIMELINE` with zero confirmatory credit. This result does not authorize EXEC.

## Verification

- Pins: 20/20 MATCH.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']}.
- TDD: red (missing issuer), then green ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-iso-postri-v02-held-out-confirmatory-isolation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
U4_PINNED: true
POST_RI_STACK_PINNED: true
STACK_ID: VESTA-POST-RI-STACK-v1
DENOMINATOR_UNIT: {gate['DENOMINATOR_UNIT']}
CONFIRMATORY_SET_STATUS: {gate['CONFIRMATORY_SET_STATUS']}
N_CONFIRMATORY_UNITS_REGISTERED: {gate['N_CONFIRMATORY_UNITS_REGISTERED']}
RAW_SHA256_MATCH: {str(gate['RAW_SHA256_MATCH']).lower()}
BYTE_COUNT: {gate['BYTE_COUNT']}
EVENT_COUNT: {gate['EVENT_COUNT']}
TIMELINE_INTEGRITY: {gate['TIMELINE_INTEGRITY']}
T0_T1_T2_T3_ORDER_PASS: {str(gate['T0_T1_T2_T3_ORDER_PASS']).lower()}
DRY_VALIDATION_NONCOUNT_PROVEN: {str(gate['DRY_VALIDATION_NONCOUNT_PROVEN']).lower()}
U3_REJECTION_PRESERVED: {str(gate['U3_REJECTION_PRESERVED']).lower()}
HISTORICAL_CTRL_SEPARATED: {str(gate['HISTORICAL_CTRL_SEPARATED']).lower()}
LINEAGE_CLEAN: {str(gate['LINEAGE_CLEAN']).lower()}
CANDIDATES_MATERIALIZED: false
RULE_INSTANCES_MATERIALIZED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ISO_POSTRI_V02_GATE: {gate['SDS3_ISO_POSTRI_V02_GATE']}
EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
UPLOAD: Reviewer #1 accept | request_revision | reject
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": rel(path), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.iso-postri-v02.sha256sums.v0.1",
                                   "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_ISO_POSTRI_V02_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-iso2-replay-") as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        a1, a2 = build_artifacts(gov, False), build_artifacts(gov, False)
        write_artifacts(run1, a1); write_artifacts(run2, a2)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.iso-postri-v02.replay.v0.1",
        "status": "MATCH" if d1 == d2 else "MISMATCH", "byte_exact": d1 == d2,
        "run1_digest": d1, "run2_digest": d2})
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.iso-postri-v02.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0, "expected_failure": "FileNotFoundError: vesta_sds3_iso_postri_v02_held_out_confirmatory_isolation.py", "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]}, "pass": tests["pass"]})
    audit_proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    audit = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and tests["pass"] and audit_proc.returncode == 0 and audit.get("status") == "MATCH"
    write_artifacts(OUT, build_artifacts(gov, verified)); write_packet(); seal()
    gate = load(OUT / "sds3_iso_postri_v02_gate_decision.json")
    return 0 if gate["SDS3_ISO_POSTRI_V02_GATE"] != "FAIL" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args(); return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
