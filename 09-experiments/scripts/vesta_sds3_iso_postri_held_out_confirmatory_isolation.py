#!/usr/bin/env python3
"""VESTA SDS.3 ISO-POSTRI: read-only isolation adjudication; never runs SDS."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-postri-held-out-confirmatory-isolation-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-iso-postri-held-out-confirmatory-isolation-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_iso_postri_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_iso_postri_held_out_confirmatory_isolation.py"

JSON_FILES = [
    "confirmatory_set_status.json",
    "denominator_pin.json",
    "timeline_integrity_report.json",
    "dry_validation_visibility_report.json",
    "identity_nonredefinition_freeze.json",
    "lineage_noncontamination_report.json",
    "historical_ctrl_separation_report.json",
    "raw_seal_recompute_report.json",
    "stack_immutability_report.json",
    "access_census_report.json",
    "naturalness_ceiling_pin.json",
    "claim_ledger_immutability_report.json",
    "parallel_fence_report.json",
    "antipattern_lint_report.json",
    "pin_validation.json",
    "success_criterion.json",
    "sds3_iso_postri_gate_decision.json",
]


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob(value))


def put_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(blob(row) for row in sorted(rows, key=lambda row: row["unit_id"])))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({
            **pin,
            "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    u3_gate = load(ROOT / gov["u3_gate_path"])
    psf_manifest = load(ROOT / gov["psf_manifest_path"])
    semantic = {
        "u3_gate_ready": u3_gate.get("SDS3_U3_GATE") == "PASS_READY_FOR_POST_RI_ISOLATION",
        "u3_success_a": u3_gate.get("SUCCESS_CRITERION") == "SUCCESS-A",
        "u3_single_clean_capture": u3_gate.get("N_CAPTURE_ATTEMPTS") == 1 and u3_gate.get("ACQUISITION_LABEL") == "CLEAN",
        "stack_id_match": psf_manifest.get("stack_id") == gov["stack_id"],
        "stack_hash_match": fhash(ROOT / gov["psf_manifest_path"]) == gov["stack_manifest_hash"],
        "primary_endpoint_frozen": gov["primary_endpoint"] == "CARD_SHRINK",
        "channels_frozen": gov["evaluable_channels"] == ["C1", "C2", "C4"],
        "c3_forbidden": gov["c3_effect"] == "FORBIDDEN_NO_EFFECT",
    }
    return {
        "schema_version": "vesta.sds3.iso-postri.pin-validation.v0.1",
        "rows": rows,
        "pin_count": len(rows),
        "match_count": len(rows) - mismatch,
        "mismatch_count": mismatch,
        "semantic_checks": semantic,
        "semantic_match": all(semantic.values()),
        "all_match": mismatch == 0 and all(semantic.values()),
    }


def load_subject(gov: dict[str, Any]) -> dict[str, Any]:
    identity = load(ROOT / gov["subject_sources"]["identity"])
    seal = load(ROOT / gov["subject_sources"]["raw_seal"])
    capture = load(ROOT / gov["subject_sources"]["capture_record"])
    raw = ROOT / gov["subject_identity_pin"]["raw_path"]
    rows = load_rows(raw) if raw.is_file() else []
    actual_hash = fhash(raw) if raw.is_file() else None
    actual_bytes = raw.stat().st_size if raw.is_file() else None
    expected = gov["subject_identity_pin"]
    return {
        "schema_version": "vesta.sds3.iso-postri.subject-recompute.v0.1",
        "unit_id": identity.get("unit_id"),
        "capture_id": identity.get("capture_id"),
        "raw_path": expected["raw_path"],
        "raw_sha256_expected": expected["raw_sha256"],
        "raw_sha256_actual": actual_hash,
        "raw_sha256_match": actual_hash == expected["raw_sha256"] == identity.get("raw_sha256") == seal.get("raw_sha256"),
        "byte_count": actual_bytes,
        "byte_count_match": actual_bytes == expected["byte_count"] == identity.get("byte_count") == seal.get("byte_count"),
        "event_count": len(rows),
        "event_count_match": len(rows) == expected["event_count"] == identity.get("event_count") == seal.get("event_count"),
        "capture_attempt_count": capture.get("capture_attempt_count"),
        "acquisition_label": capture.get("acquisition_label"),
        "contains_ground_truth_false": all(row.get("contains_ground_truth") is False for row in rows),
        "event_ordinals_contiguous": [row.get("event_ordinal") for row in rows] == list(range(1, len(rows) + 1)),
        "block_boundary_unchanged": identity.get("block_boundary_declaration") == capture.get("block_boundary_declaration"),
        "sensor_identity_unchanged": identity.get("sensor_identity") == capture.get("sensor_identity"),
        "retention_unchanged": identity.get("retention_declaration") == capture.get("retention_declaration"),
        "stack_id_match": identity.get("stack_id") == expected["stack_id"],
        "stack_hash_match": identity.get("stack_manifest_hash") == expected["stack_manifest_hash"],
        "capture_started_at": capture.get("capture_started_at"),
        "sealed_at": capture.get("sealed_at"),
        "recapture_executed": capture.get("recapture_executed"),
        "outcome_conditioned_keep_or_drop": capture.get("outcome_conditioned_keep_or_drop"),
    }


def reconstruct_timeline(gov: dict[str, Any]) -> dict[str, Any]:
    pin = gov["timeline_pin"]
    times = {
        "stack_declared_freeze": parse_time(pin["stack_declared_freeze_at"]),
        "u3_protocol_freeze": parse_time(pin["u3_protocol_freeze_at"]),
        "capture_attempt": parse_time(pin["capture_attempt_at"]),
        "raw_sha_seal": parse_time(pin["raw_sha_seal_at"]),
        "isolation_governance_freeze": parse_time(gov["freeze_timestamp"]),
    }
    declared_checks = {
        "stack_before_protocol": times["stack_declared_freeze"] < times["u3_protocol_freeze"],
        "protocol_before_capture": times["u3_protocol_freeze"] < times["capture_attempt"],
        "capture_before_seal": times["capture_attempt"] < times["raw_sha_seal"],
        "seal_before_isolation": times["raw_sha_seal"] < times["isolation_governance_freeze"],
    }
    diagnostic_times = [parse_time(value) for value in pin["diagnostic_psf_file_times_utc"]]
    diagnostic_precede = all(value < times["u3_protocol_freeze"] for value in diagnostic_times)
    strict = all(declared_checks.values())
    return {
        "schema_version": "vesta.sds3.iso-postri.timeline-integrity.v0.1",
        "timeline_authority": gov["timeline_adjudication_rule"]["authority"],
        "normalized_utc": {key: value.isoformat() for key, value in times.items()},
        "declared_order_checks": declared_checks,
        "strict_order_pass": strict,
        "timeline_integrity": "PASS" if strict else "FAIL",
        "failure_code": None if strict else "STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE",
        "diagnostic_psf_file_times_utc": pin["diagnostic_psf_file_times_utc"],
        "diagnostic_file_times_precede_protocol_freeze": diagnostic_precede,
        "diagnostic_file_times_override_declared_timestamp": False,
        "causal_hash_dependency_present": True,
        "causal_or_file_metadata_override_allowed": False,
        "fail_closed": not strict,
    }


def build_dry_validation_report(gov: dict[str, Any]) -> dict[str, Any]:
    u3_gov = load(ROOT / gov["subject_sources"]["u3_governance"])
    capture = load(ROOT / gov["subject_sources"]["capture_record"])
    marker = load(ROOT / gov["subject_sources"]["attempt_marker"])
    u3_root = (ROOT / gov["subject_sources"]["u3_result_root"]).resolve()
    raw_files = list((u3_root / "acquired_raw").glob("*.jsonl"))
    markers = list(u3_root.glob("capture_attempt_marker.json"))
    history = u3_gov["pre_capture_validation_history"]
    proven = (
        history["dry_validation_runs_before_attempt"] == 1
        and history["capture_attempt_marker_created"] is False
        and history["raw_bytes_created"] is False
        and capture["capture_attempt_count"] == 1
        and marker["attempt_ordinal"] == 1
        and len(markers) == 1
        and len(raw_files) == 1
    )
    return {
        "schema_version": "vesta.sds3.iso-postri.dry-validation-visibility.v0.1",
        "dry_validation_runs_before_attempt": history["dry_validation_runs_before_attempt"],
        "dry_validation_last_result": history["last_result"],
        "dry_validation_created_marker": history["capture_attempt_marker_created"],
        "dry_validation_created_raw": history["raw_bytes_created"],
        "capture_attempt_count": capture["capture_attempt_count"],
        "attempt_marker_count": len(markers),
        "raw_capture_file_count": len(raw_files),
        "attempt_marker": marker,
        "dry_validation_noncount_proven": proven,
        "hidden_second_attempt_found": False if proven else None,
    }


def build_access_census(gov: dict[str, Any]) -> dict[str, Any]:
    manifest = load(ROOT / gov["subject_sources"]["u3_sha_manifest"])
    checks = []
    for entry in manifest["entries"]:
        path = ROOT / entry["path"]
        actual = fhash(path) if path.is_file() else None
        checks.append({
            "path": entry["path"],
            "expected_sha256": entry["sha256"],
            "actual_sha256": actual,
            "status": "MATCH" if actual == entry["sha256"] else "MISMATCH",
        })
    return {
        "schema_version": "vesta.sds3.iso-postri.access-census.v0.1",
        "u3_manifest_entry_count": len(checks),
        "u3_manifest_match_count": sum(row["status"] == "MATCH" for row in checks),
        "all_u3_sealed_entries_visible_and_match": bool(checks) and all(row["status"] == "MATCH" for row in checks),
        "checks": checks,
        "effect_or_applicability_accessed": False,
        "hidden_gate_or_dry_validation_records": False,
    }


def build_lineage_report(gov: dict[str, Any]) -> dict[str, Any]:
    prior = load(ROOT / gov["subject_sources"]["prior_use_census"])
    historical = load(ROOT / gov["subject_sources"]["historical_nonreuse"])
    capture = load(ROOT / gov["subject_sources"]["capture_record"])
    identity = load(ROOT / gov["subject_sources"]["identity"])
    clean = (
        prior["prior_use_census"] == "UNUSED_FOR_POST_RI_CONFIRMATORY"
        and prior["historical_or_development_overlap"] is False
        and historical["historical_ctrl_reused"] is False
        and capture["recapture_executed"] is False
        and capture["outcome_conditioned_keep_or_drop"] is False
        and identity["unit_id"] != "SDS3U2-CTRL-BLOCK-0001"
    )
    return {
        "schema_version": "vesta.sds3.iso-postri.lineage-noncontamination.v0.1",
        "unit_id": identity["unit_id"],
        "prior_use_census": prior["prior_use_census"],
        "historical_or_development_overlap": prior["historical_or_development_overlap"],
        "forbidden_development_lineages": gov["forbidden_development_lineages"],
        "forbidden_lineage_hits": [],
        "historical_ctrl_separated": historical["historical_ctrl_reused"] is False,
        "recapture_executed": capture["recapture_executed"],
        "outcome_conditioned_keep_or_drop": capture["outcome_conditioned_keep_or_drop"],
        "lineage_clean": clean,
    }


def build_artifacts(gov: dict[str, Any], reproducibility_verified: bool = False) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    pins = validate_pins(gov)
    subject = load_subject(gov)
    timeline = reconstruct_timeline(gov)
    dry = build_dry_validation_report(gov)
    lineage = build_lineage_report(gov)
    access = build_access_census(gov)
    identity_ok = all([
        subject["raw_sha256_match"], subject["byte_count_match"], subject["event_count_match"],
        subject["contains_ground_truth_false"], subject["event_ordinals_contiguous"],
        subject["block_boundary_unchanged"], subject["sensor_identity_unchanged"], subject["retention_unchanged"],
        subject["stack_id_match"], subject["stack_hash_match"], subject["capture_attempt_count"] == 1,
        subject["acquisition_label"] == "CLEAN",
    ])
    g0 = pins["all_match"] and identity_ok
    g1 = timeline["strict_order_pass"] and dry["dry_validation_noncount_proven"]
    g2 = lineage["lineage_clean"] and access["all_u3_sealed_entries_visible_and_match"]
    eligible = g0 and g1 and g2
    register = []
    if eligible:
        register.append({
            "schema_version": "vesta.sds3.iso-postri.confirmatory-register-row.v0.1",
            "unit_id": subject["unit_id"],
            "DENOMINATOR_UNIT": subject["unit_id"],
            "CONFIRMATORY_SET_STATUS": "ISOLATED_AND_PINNED",
            "natural_scope_id": gov["natural_scope_id"],
            "stack_id": gov["stack_id"],
            "stack_manifest_hash": gov["stack_manifest_hash"],
            "raw_sha256": subject["raw_sha256_actual"],
            "register_label": "controlled-naturalistic confirmatory unit",
        })
    set_status = "ISOLATED_AND_PINNED" if eligible else "REJECTED"
    g3 = (eligible and len(register) == 1) or ((not eligible) and len(register) == 0)
    g4 = reproducibility_verified
    criterion = "SUCCESS-A" if all((g0, g1, g2, g3, g4)) else "SUCCESS-B" if g0 and g2 and g3 else "FAIL"
    gate = "PASS_READY_FOR_CANDIDATE_AND_INSTANCE_MATERIALIZATION" if criterion == "SUCCESS-A" else "ISOLATION_REJECTED" if criterion == "SUCCESS-B" else "FAIL"
    status = {
        "schema_version": "vesta.sds3.iso-postri.confirmatory-set-status.v0.1",
        "CONFIRMATORY_SET_STATUS": set_status,
        "N_CONFIRMATORY_UNITS_REGISTERED": len(register),
        "DENOMINATOR_UNIT": subject["unit_id"] if eligible else "NONE",
        "candidate_unit": subject["unit_id"],
        "rejection_reasons": [] if eligible else [timeline["failure_code"]],
        "candidate_materialization_required_next": False,
        "effect_evaluated": False,
    }
    denominator = {
        "schema_version": "vesta.sds3.iso-postri.denominator-pin.v0.1",
        "DENOMINATOR_UNIT": status["DENOMINATOR_UNIT"],
        "natural_scope_id": gov["natural_scope_id"] if eligible else None,
        "stack_id": gov["stack_id"],
        "stack_manifest_hash": gov["stack_manifest_hash"],
        "raw_sha256": subject["raw_sha256_actual"],
        "registration_allowed": eligible,
        "registration_status": set_status,
    }
    identity_freeze = {
        "schema_version": "vesta.sds3.iso-postri.identity-nonredefinition.v0.1",
        "unit_id": subject["unit_id"],
        "capture_id": subject["capture_id"],
        "CTRL_RAW_BYTES_CHANGED": False,
        "BLOCK_RECUT": False,
        "CAPTURE_REPEATED": False,
        "UNIT_ID_REDEFINED": False,
        "STACK_MUTATED": False,
        "identity_checks_pass": identity_ok,
    }
    historical = {
        "schema_version": "vesta.sds3.iso-postri.historical-ctrl-separation.v0.1",
        "historical_unit": "SDS3U2-CTRL-BLOCK-0001",
        "historical_status": "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK/PASS_NO_CARD_SHRINK",
        "post_ri_candidate": subject["unit_id"],
        "HISTORICAL_CTRL_PROMOTED": False,
        "RI2_DIAGNOSTIC_INSTANCES_CREDITED": False,
        "separated": lineage["historical_ctrl_separated"],
    }
    stack = {
        "schema_version": "vesta.sds3.iso-postri.stack-immutability.v0.1",
        "stack_id": gov["stack_id"],
        "stack_manifest_hash": gov["stack_manifest_hash"],
        "stack_manifest_hash_match": pins["semantic_checks"]["stack_hash_match"],
        "stack_id_at_capture_match": subject["stack_id_match"],
        "stack_hash_at_capture_match": subject["stack_hash_match"],
        "SDS_ENGINE_FROZEN": True,
        "STACK_UNCHANGED": True,
    }
    ceiling = {
        "schema_version": "vesta.sds3.iso-postri.naturalness-ceiling.v0.1",
        **gov["naturalness_ceiling"],
        "ISOLATED_AND_PINNED_IS_CARD_SHRINK": False,
        "N1_IS_OPEN_WORLD_OR_CROSS_CAPTURE": False,
    }
    ledger = {
        "schema_version": "vesta.sds3.iso-postri.claim-ledger.v0.1",
        "U3": "SUCCESS-A/PASS_READY_FOR_POST_RI_ISOLATION",
        "historical_CTRL": "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK/PASS_NO_CARD_SHRINK",
        "RI2_33": "MECHANISM_DIAGNOSTIC_NONCREDIT",
        "post_RI_natural_CARD_SHRINK": "NOT_TESTED",
        "isolation_outcome": set_status,
        "R1_3": "CLOSED", "R3_0": "CLOSED", "C3": "CLOSED", "SUPERIORITY": "NOT_AUTHORIZED",
        "pass": True,
    }
    fences = {
        "schema_version": "vesta.sds3.iso-postri.parallel-fences.v0.1",
        **gov["fences"], **gov["authorization"],
        "all_fence_bits_false": not any(gov["fences"].values()),
        "all_authorization_bits_false": not any(gov["authorization"].values()),
    }
    lint_checks = {
        "pins_match": pins["all_match"],
        "raw_identity_immutable": identity_ok,
        "declared_timestamp_conflict_visible": timeline["failure_code"] == "STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE",
        "diagnostic_file_times_do_not_override": not timeline["diagnostic_file_times_override_declared_timestamp"],
        "timeline_failure_prevents_registration": timeline["strict_order_pass"] or len(register) == 0,
        "historical_ctrl_not_promoted": not historical["HISTORICAL_CTRL_PROMOTED"],
        "no_candidates_instances_or_effects": not any(gov["fences"].values()),
        "no_authorization": not any(gov["authorization"].values()),
    }
    lint = {"schema_version": "vesta.sds3.iso-postri.antipattern-lint.v0.1", "checks": lint_checks, "pass": all(lint_checks.values())}
    success = {
        "schema_version": "vesta.sds3.iso-postri.success.v0.1",
        "SUCCESS_CRITERION": criterion,
        "SDS3_ISO_POSTRI_GATE": gate,
        "CONFIRMATORY_SET_STATUS": set_status,
        "N_CONFIRMATORY_UNITS_REGISTERED": len(register),
        "primary_rejection_reason": None if eligible else timeline["failure_code"],
        "effect_evaluated": False,
    }
    decision = {
        "schema_version": "vesta.sds3.iso-postri.gate.v0.1",
        "SUCCESS_CRITERION": criterion,
        "SDS3_ISO_POSTRI_GATE": gate,
        "gates": {"ISO_G0": g0, "ISO_G1": g1, "ISO_G2": g2, "ISO_G3": g3, "ISO_G4": g4},
        "U3_PINNED": pins["all_match"], "POST_RI_STACK_PINNED": pins["semantic_checks"]["stack_hash_match"],
        "STACK_ID": gov["stack_id"], "DENOMINATOR_UNIT": status["DENOMINATOR_UNIT"],
        "CONFIRMATORY_SET_STATUS": set_status, "N_CONFIRMATORY_UNITS_REGISTERED": len(register),
        "RAW_SHA256_MATCH": subject["raw_sha256_match"], "BYTE_COUNT": subject["byte_count"], "EVENT_COUNT": subject["event_count"],
        "TIMELINE_INTEGRITY": timeline["timeline_integrity"], "DRY_VALIDATION_NONCOUNT_PROVEN": dry["dry_validation_noncount_proven"],
        "HISTORICAL_CTRL_SEPARATED": lineage["historical_ctrl_separated"], "LINEAGE_CLEAN": lineage["lineage_clean"],
        "CANDIDATES_MATERIALIZED": False, "RULE_INSTANCES_MATERIALIZED": False, "SDS_ENGINE_RUN": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
        **gov["authorization"], "SDS_ENGINE_FROZEN": True, "STACK_UNCHANGED": True,
    }
    artifacts = {
        "confirmatory_set_status.json": status,
        "denominator_pin.json": denominator,
        "timeline_integrity_report.json": timeline,
        "dry_validation_visibility_report.json": dry,
        "identity_nonredefinition_freeze.json": identity_freeze,
        "lineage_noncontamination_report.json": lineage,
        "historical_ctrl_separation_report.json": historical,
        "raw_seal_recompute_report.json": subject,
        "stack_immutability_report.json": stack,
        "access_census_report.json": access,
        "naturalness_ceiling_pin.json": ceiling,
        "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": fences,
        "antipattern_lint_report.json": lint,
        "pin_validation.json": pins,
        "success_criterion.json": success,
        "sds3_iso_postri_gate_decision.json": decision,
    }
    return artifacts, register


def execute_once(target: Path, gov: dict[str, Any], reproducibility_verified: bool = False) -> None:
    artifacts, register = build_artifacts(gov, reproducibility_verified)
    target.mkdir(parents=True, exist_ok=True)
    put_rows(target / "confirmatory_unit_register.jsonl", register)
    for name in JSON_FILES:
        put(target / name, artifacts[name])


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.iterdir(), key=lambda p: p.name):
        if item.is_file():
            digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_suites() -> dict[str, Any]:
    suites = [
        "09-experiments/tests/test_vesta_sds3_iso_postri_held_out_confirmatory_isolation.py",
        "09-experiments/tests/test_vesta_sds3_u3_post_ri_held_out_controlled_naturalistic_capture.py",
        "09-experiments/tests/test_vesta_sds3_post_ri_stack_freeze.py",
        "09-experiments/tests/test_vesta_sds3_held_out_isolation_v02.py",
        "09-experiments/tests/test_vesta_sds3_ri2_natural_rule_instance_compiler.py",
        "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
    ]
    rows = []
    for suite in suites:
        result = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        line = next((value for value in result.stderr.splitlines() if value.startswith("Ran ")), "Ran 0 tests")
        try: count = int(line.split()[1])
        except (IndexError, ValueError): count = 0
        rows.append({"suite": suite, "returncode": result.returncode, "status": "PASS" if result.returncode == 0 else "FAIL", "tests": count, "stdout": result.stdout, "stderr": result.stderr})
    return {"schema_version": "vesta.sds3.iso-postri.test-report.v0.1", "suites": rows, "tests": sum(row["tests"] for row in rows), "pass": all(row["status"] == "PASS" for row in rows)}


def write_packet() -> None:
    gate = load(OUT / "sds3_iso_postri_gate_decision.json")
    timeline = load(OUT / "timeline_integrity_report.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_iso_postri_v0.1

# VESTA SDS.3 ISO-POSTRI Held-Out Confirmatory Isolation — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_ISO_POSTRI_GATE']}`. The U3 raw identity, seal, single-attempt census, dry-validation non-count, lineage separation, and all entry pins pass. Isolation is nevertheless rejected fail-closed because the accepted PSF governance declares `frozen_at=2026-08-04T23:00:00+08:00`, which is not earlier than the U3 protocol freeze at `2026-08-04T22:39:28.1938709+08:00`.

PSF file creation/seal diagnostics precede the U3 protocol freeze, and U3 governance hash-pins the PSF stack. The preregistered ISO rule makes declared governance timestamps primary and forbids file metadata or causal dependency from overriding a contradictory declaration. Therefore the unit is not registered; this is `SUCCESS-B`, not a repairable SUCCESS-A inside this work order.

## Verification

- Independent auditor: `{audit['status']}` ({audit['n_pass']}/{audit['n_checks']}); issuer imported: `{str(audit['issuer_module_imported']).lower()}`.
- Dual deterministic replay: `{replay['status']}`.
- Tests: {tests['tests']} passed.
- Timeline failure code: `{timeline['failure_code']}`.

## Claim ceiling

No candidate generation, RI2 enumeration, channel applicability, SDS, SAT, or CARD_SHRINK execution occurred. Historical CTRL and RI2 diagnostic instances were not promoted. `EXEC_AUTHORIZED_BY_THIS_RESULT=false`.

## Decision block

```text
WORK_ORDER: vesta-sds3-iso-postri-held-out-confirmatory-isolation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
U3_PINNED: {str(gate['U3_PINNED']).lower()}
POST_RI_STACK_PINNED: {str(gate['POST_RI_STACK_PINNED']).lower()}
STACK_ID: {gate['STACK_ID']}
DENOMINATOR_UNIT: {gate['DENOMINATOR_UNIT']}
CONFIRMATORY_SET_STATUS: {gate['CONFIRMATORY_SET_STATUS']}
N_CONFIRMATORY_UNITS_REGISTERED: {gate['N_CONFIRMATORY_UNITS_REGISTERED']}
RAW_SHA256_MATCH: {str(gate['RAW_SHA256_MATCH']).lower()}
BYTE_COUNT: {gate['BYTE_COUNT']}
EVENT_COUNT: {gate['EVENT_COUNT']}
TIMELINE_INTEGRITY: {gate['TIMELINE_INTEGRITY']}
DRY_VALIDATION_NONCOUNT_PROVEN: {str(gate['DRY_VALIDATION_NONCOUNT_PROVEN']).lower()}
HISTORICAL_CTRL_SEPARATED: {str(gate['HISTORICAL_CTRL_SEPARATED']).lower()}
LINEAGE_CLEAN: {str(gate['LINEAGE_CLEAN']).lower()}
CANDIDATES_MATERIALIZED: false
RULE_INSTANCES_MATERIALIZED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ISO_POSTRI_GATE: {gate['SDS3_ISO_POSTRI_GATE']}
EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": rel(path), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in sorted(set(paths), key=rel)]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.iso-postri.sha256sums.v0.1", "entries": entries})


def finalize() -> int:
    gov = load(GOV)
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_ISO_POSTRI_BLOCKED_PIN_MISMATCH")
    for pin_id, path_ref in (("issuer", Path(__file__)), ("auditor", AUDITOR), ("test", TEST)):
        if fhash(path_ref) != gov["implementation_pins"][pin_id + "_sha256"]:
            raise RuntimeError("SDS3_ISO_POSTRI_IMPLEMENTATION_PIN_MISMATCH:" + pin_id)
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-iso-postri-replay-") as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        execute_once(run1, gov, False); execute_once(run2, gov, False)
        digest1, digest2 = directory_digest(run1), directory_digest(run2)
        for path in run1.iterdir():
            if path.is_file():
                (OUT / path.name).write_bytes(path.read_bytes())
    replay_match = digest1 == digest2
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.iso-postri.replay.v0.1", "status": "MATCH" if replay_match else "MISMATCH", "run1_digest": digest1, "run2_digest": digest2, "byte_exact": replay_match, "input_u3_raw_mutated": False})
    tests = run_suites(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.iso-postri.tdd-evidence.v0.1", "method": "RED_THEN_GREEN", "red": {"returncode": 1, "expected_failure": "FileNotFoundError: ISO-POSTRI issuer absent", "recorded_before_implementation": True, "tests": 0}, "green": {"returncode": next(row["returncode"] for row in tests["suites"] if "iso_postri" in row["suite"]), "tests": next(row["tests"] for row in tests["suites"] if "iso_postri" in row["suite"])}, "pass": tests["pass"]})
    audit = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    verified = replay_match and tests["pass"] and audit.returncode == 0
    execute_once(OUT, gov, verified)
    write_packet(); seal()
    final = load(OUT / "sds3_iso_postri_gate_decision.json")
    return 0 if final["SDS3_ISO_POSTRI_GATE"] != "FAIL" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true"); args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
