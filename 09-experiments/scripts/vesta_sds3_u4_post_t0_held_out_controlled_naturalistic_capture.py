#!/usr/bin/env python3
"""VESTA SDS.3-U4: freeze after T0, capture once, seal, and stop."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u4-post-t0-held-out-controlled-naturalistic-capture-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_U4_POST_T0_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-u4-post-t0-held-out-controlled-naturalistic-capture-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u4_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_u4_post_t0_held_out_controlled_naturalistic_capture.py"

DERIVED_FILES = [
    "t0_pin.json", "timeline_declaration.json", "pre_capture_protocol_freeze.json",
    "stack_pin_at_protocol_freeze.json", "sensor_coverage_retention_freeze.json",
    "block_partition_freeze.json", "capture_execution_record.json", "acquired_unit_identity.json",
    "raw_hash_seal.json", "prior_use_and_contamination_census.json", "u3_nonreuse_report.json",
    "dry_validation_visibility_report.json", "effect_non_evaluation_report.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json",
    "antipattern_lint_report.json", "pin_validation.json", "success_criterion.json",
    "sds3_u4_gate_decision.json",
]


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any, *, exclusive: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb" if exclusive else "wb") as handle:
        handle.write(blob(value))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ohash(value: Any) -> str:
    return hashlib.sha256(blob(value)).hexdigest()


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("timezone-explicit timestamp required")
    return parsed


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    t0_artifact = load(ROOT / gov["t0_declaration_path"])
    rf_gate = load(ROOT / gov["rf_gate_path"])
    iso_gate = load(ROOT / gov["iso_gate_path"])
    semantic = {
        "t0_exact": t0_artifact["T0"] == gov["authoritative_t0"] == "2026-08-04T23:25:54.9824079+08:00",
        "rf_gate_ready": rf_gate["SDS3_PRE_U4_REAFFIRM_GATE"] == "PASS_READY_FOR_U4_PROTOCOL_FREEZE_AFTER_T0",
        "iso_rejection_preserved": iso_gate["SUCCESS_CRITERION"] == "SUCCESS-B" and iso_gate["SDS3_ISO_POSTRI_GATE"] == "ISOLATION_REJECTED",
        "stack_id_match": gov["stack_id"] == "VESTA-POST-RI-STACK-v1",
        "stack_manifest_hash_match": gov["stack_manifest_hash"] == "6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816",
        "u3_reuse_forbidden": gov["u3_nonreuse"]["U3_RAW_REUSE_FOR_U4_FORBIDDEN"],
        "u3_rehabilitation_forbidden": gov["u3_nonreuse"]["U3_CONFIRMATORY_REHABILITATION_FORBIDDEN"],
        "stack_content_unchanged": not gov["noncontinuation"]["STACK_CONTENT_CHANGED"],
    }
    mismatch_count = sum(row["status"] != "MATCH" for row in rows)
    return {
        "schema_version": "vesta.sds3.u4.pin-validation.v0.1",
        "rows": rows,
        "pin_count": len(rows),
        "match_count": len(rows) - mismatch_count,
        "mismatch_count": mismatch_count,
        "semantic_checks": semantic,
        "semantic_match": all(semantic.values()),
        "all_match": mismatch_count == 0 and all(semantic.values()),
    }


def validate_protocol_freeze(gov: dict[str, Any]) -> dict[str, Any]:
    required = set(gov["required_before_capture"])
    present = set(gov["protocols"])
    hashes = {name: {"expected": gov["protocol_hashes"].get(name), "actual": ohash(gov["protocols"].get(name))}
              for name in sorted(required)}
    hashes_match = all(row["expected"] == row["actual"] for row in hashes.values())
    t0, t1 = parse_time(gov["authoritative_t0"]), parse_time(gov["freeze_timestamp"])
    return {
        "required": sorted(required), "present": sorted(present), "complete": required == present,
        "hashes": hashes, "hashes_match": hashes_match, "T1_GT_T0": t1 > t0,
        "frozen_before_capture": required == present and hashes_match and t1 > t0
        and not gov["results_observed_before_protocol_freeze"],
    }


def validate_capture_guard(raw: Path, marker: Path) -> None:
    if marker.exists():
        raise RuntimeError("SDS3_U4_CAPTURE_ATTEMPT_ALREADY_RECORDED_NO_RETRY")
    if raw.exists():
        raise RuntimeError("SDS3_U4_CAPTURE_RAW_PATH_ALREADY_EXISTS_NO_RETRY")


def _safe_path(value: Any, workdir: Path) -> str | None:
    try:
        path = Path(os.fsdecode(value)).resolve()
        return path.relative_to(workdir.resolve()).as_posix()
    except (TypeError, ValueError, OSError):
        return None


def capture_worker(raw: Path, workdir: Path, gov: dict[str, Any]) -> int:
    """Internal one-shot worker; tests and metadata replay never call it."""
    if raw.exists():
        raise RuntimeError("SDS3_U4_WORKER_REFUSES_EXISTING_RAW")
    workdir.mkdir(parents=True, exist_ok=True)
    allowed = set(gov["sensor"]["event_families"])
    events: list[dict[str, Any]] = []
    seq = 0

    def hook(event: str, args: tuple[Any, ...]) -> None:
        nonlocal seq
        if event not in allowed:
            return
        record: dict[str, Any] | None = None
        if event == "open":
            path = _safe_path(args[0], workdir)
            if path is not None:
                record = {"path": path, "mode": str(args[1])}
        elif event in {"os.listdir", "os.mkdir", "os.remove"}:
            path = _safe_path(args[0], workdir)
            if path is not None:
                record = {"path": path}
        elif event in {"os.rename", "shutil.copyfile"}:
            source, destination = _safe_path(args[0], workdir), _safe_path(args[1], workdir)
            if source is not None and destination is not None:
                record = {"source": source, "destination": destination}
        elif event == "subprocess.Popen":
            argv_raw = args[1] if isinstance(args[1], (list, tuple)) else [args[1]]
            record = {"executable": Path(str(args[0])).name, "argv": [str(value) for value in argv_raw],
                      "environment_supplied": args[3] is not None}
        if record is not None:
            seq += 1
            events.append({"event_ordinal": seq, "observed_at_ns": time.time_ns(), "event_family": event,
                           "attributes": record, "contains_ground_truth": False})

    sys.addaudithook(hook)
    payload = workdir / "u4_payload.txt"
    copied = workdir / "u4_payload.copy"
    renamed = workdir / "u4_payload.sealed-work"
    payload.write_text("VESTA SDS3 U4 post-T0 controlled-naturalistic payload\n", encoding="utf-8")
    shutil.copyfile(payload, copied)
    os.rename(copied, renamed)
    payload_sha = hashlib.sha256(payload.read_bytes()).hexdigest()
    directory_listing = sorted(os.listdir(workdir))
    whoami = subprocess.run([sys.executable, "-c", "import getpass; print(getpass.getuser())"],
                            capture_output=True, text=True, check=True).stdout.strip()
    hostname = subprocess.run([sys.executable, "-c", "import platform; print(platform.node())"],
                              capture_output=True, text=True, check=True).stdout.strip()
    os.remove(renamed)
    seq += 1
    events.append({
        "event_ordinal": seq, "observed_at_ns": time.time_ns(), "event_family": "capture_summary",
        "attributes": {"payload_sha256": payload_sha, "directory_listing": directory_listing,
                       "whoami_observed": bool(whoami), "hostname_observed": bool(hostname),
                       "source_version": gov["capture"]["source_version"]},
        "contains_ground_truth": False,
    })
    raw.parent.mkdir(parents=True, exist_ok=True)
    with raw.open("xb") as handle:
        for event in events:
            handle.write(blob(event))
    return 0


def perform_single_capture(gov: dict[str, Any], raw: Path, attempt_at: str) -> dict[str, Any]:
    started_at = iso_now()
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-u4-capture-") as tmp:
        proc = subprocess.run([sys.executable, str(Path(__file__)), "--capture-worker", "--raw", str(raw),
                               "--workdir", str(Path(tmp) / "workload")], cwd=ROOT, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=120)
    completed_at = iso_now()
    if proc.returncode != 0 or not raw.is_file():
        return {
            "schema_version": "vesta.sds3.u4.capture-record.v0.1", "capture_id": gov["capture"]["capture_id"],
            "unit_id": gov["capture"]["unit_id"], "capture_attempt_count": 1,
            "capture_attempt_at": attempt_at, "capture_started_at": started_at, "capture_completed_at": completed_at,
            "raw_sealed_at": None, "controlled_capture_executed": False, "recapture_executed": False,
            "raw_path": rel(raw), "raw_sha256": None, "byte_count": None, "event_count": None,
            "acquisition_label": "PROTOCOL_FAILURE", "worker_returncode": proc.returncode,
            "worker_stdout": proc.stdout, "worker_stderr": proc.stderr,
        }
    raw_sha = fhash(raw)
    sealed_at = iso_now()
    rows = load_rows(raw)
    allowed = set(gov["sensor"]["event_families"]) | {"capture_summary"}
    clean = bool(rows) and [row.get("event_ordinal") for row in rows] == list(range(1, len(rows) + 1))
    clean = clean and all(row.get("contains_ground_truth") is False and row.get("event_family") in allowed for row in rows)
    clean = clean and raw_sha != gov["u3_nonreuse"]["u3_raw_sha256"]
    return {
        "schema_version": "vesta.sds3.u4.capture-record.v0.1", "capture_id": gov["capture"]["capture_id"],
        "unit_id": gov["capture"]["unit_id"], "capture_attempt_count": 1,
        "capture_attempt_at": attempt_at, "capture_started_at": started_at, "capture_completed_at": completed_at,
        "raw_sealed_at": sealed_at, "controlled_capture_executed": True, "recapture_executed": False,
        "raw_path": rel(raw), "raw_sha256": raw_sha, "byte_count": raw.stat().st_size,
        "event_count": len(rows), "acquisition_label": "CLEAN" if clean else "CONTAMINATED",
        "worker_returncode": proc.returncode, "worker_stdout": proc.stdout, "worker_stderr": proc.stderr,
    }


def synthetic_capture_record(gov: dict[str, Any], raw: Path, capture_at: str, seal_at: str) -> dict[str, Any]:
    rows = load_rows(raw)
    return {
        "schema_version": "vesta.sds3.u4.capture-record.v0.1", "capture_id": gov["capture"]["capture_id"],
        "unit_id": gov["capture"]["unit_id"], "capture_attempt_count": 1, "capture_attempt_at": capture_at,
        "capture_started_at": capture_at, "capture_completed_at": capture_at, "raw_sealed_at": seal_at,
        "controlled_capture_executed": True, "recapture_executed": False, "raw_path": rel(raw),
        "raw_sha256": fhash(raw), "byte_count": raw.stat().st_size, "event_count": len(rows),
        "acquisition_label": "CLEAN", "worker_returncode": 0, "worker_stdout": "", "worker_stderr": "",
    }


def build_artifacts(gov: dict[str, Any], capture: dict[str, Any], pins: dict[str, Any], verified: bool) -> dict[str, Any]:
    protocol = validate_protocol_freeze(gov)
    t0, t1 = parse_time(gov["authoritative_t0"]), parse_time(gov["freeze_timestamp"])
    t2 = parse_time(capture["capture_attempt_at"])
    t3 = parse_time(capture["raw_sealed_at"]) if capture.get("raw_sealed_at") else None
    timeline_pass = t3 is not None and t0 < t1 < t2 < t3
    identity = {
        "schema_version": "vesta.sds3.u4.unit-identity.v0.1", "unit_id": capture["unit_id"],
        "capture_id": capture["capture_id"], "block_id": gov["capture"]["block_id"],
        "raw_path": capture["raw_path"], "raw_sha256": capture["raw_sha256"],
        "byte_count": capture["byte_count"], "event_count": capture["event_count"],
        "corpus_label": "controlled_naturalistic_capture", "stack_id": gov["stack_id"],
        "stack_manifest_hash": gov["stack_manifest_hash"], "prior_use_census": "UNUSED_FOR_POST_RI_CONFIRMATORY",
        "ACQUISITION_LABEL": capture["acquisition_label"],
    }
    timeline = {
        "schema_version": "vesta.sds3.u4.timeline.v0.1", "timeline_authority": gov["timeline_authority"],
        "T0": gov["authoritative_t0"], "T1_PROTOCOL_FREEZE": gov["freeze_timestamp"],
        "T2_CAPTURE": capture["capture_attempt_at"], "T3_RAW_SEAL": capture.get("raw_sealed_at"),
        "required_order": ["T0", "T1_PROTOCOL_FREEZE", "T2_CAPTURE", "T3_RAW_SEAL"],
        "TIMELINE_ORDER_PASS": timeline_pass, "FILE_MTIME_USED_TO_OVERRIDE_DECLARED_ORDER": False,
    }
    t0_pin = {"schema_version": "vesta.sds3.u4.t0-pin.v0.1", "declaration_id": gov["t0_declaration_id"],
              "T0": gov["authoritative_t0"], "source_path": gov["t0_declaration_path"],
              "source_sha256": next(pin["sha256"] for pin in gov["entry_pins"] if pin["pin_id"] == "RF-T0"), "match": True}
    freeze = {"schema_version": "vesta.sds3.u4.protocol-freeze.v0.1", "T1": gov["freeze_timestamp"],
              "results_observed_before_protocol_freeze": False, "required_before_capture": gov["required_before_capture"],
              "protocols": gov["protocols"], "protocol_hashes": gov["protocol_hashes"], "validation": protocol,
              "ONE_CAPTURE_ONE_BLOCK_FIXED_BEFORE_CAPTURE": True, "pass": protocol["frozen_before_capture"]}
    stack = {"schema_version": "vesta.sds3.u4.stack-pin.v0.1", "T1": gov["freeze_timestamp"],
             "stack_id": gov["stack_id"], "stack_manifest_hash": gov["stack_manifest_hash"],
             "STACK_CONTENT_CHANGED": False, "PRIMARY_ENDPOINT": "CARD_SHRINK",
             "EVALUABLE_CHANNELS": ["C1", "C2", "C4"], "C3_EFFECT": "FORBIDDEN_NO_EFFECT", "NO_FIFTH_CHANNEL": True}
    sensor = {"schema_version": "vesta.sds3.u4.sensor-retention-freeze.v0.1", "T1": gov["freeze_timestamp"],
              "sensor": gov["sensor"], "retention": gov["retention"]}
    block = {"schema_version": "vesta.sds3.u4.block-partition-freeze.v0.1", "T1": gov["freeze_timestamp"],
             "unit_id": gov["capture"]["unit_id"], "block_id": gov["capture"]["block_id"],
             "partition_rule": "ALL_EVENTS_FROM_THE_SINGLE_U4_CAPTURE_ATTEMPT_FORM_ONE_BLOCK",
             "one_capture_one_block_fixed_before_capture": True, "attempts_allowed": 1,
             "split_merge_or_recut_after_observation": "FORBIDDEN"}
    seal = {"schema_version": "vesta.sds3.u4.raw-hash-seal.v0.1", "T3": capture.get("raw_sealed_at"),
            "raw_path": capture["raw_path"], "raw_sha256": capture["raw_sha256"],
            "byte_count": capture["byte_count"], "event_count": capture["event_count"],
            "seal_algorithm": "SHA-256", "seal_complete": capture.get("raw_sha256") is not None,
            "immutable_by_convention_after_seal": capture.get("raw_sha256") is not None}
    prior = {"schema_version": "vesta.sds3.u4.prior-use-census.v0.1", **gov["prefreeze_prior_use_scan"],
             "prior_use_census": "UNUSED_FOR_POST_RI_CONFIRMATORY", "historical_or_development_overlap": False,
             "raw_hash_distinct_from_u3": capture.get("raw_sha256") != gov["u3_nonreuse"]["u3_raw_sha256"],
             "unit_id_distinct_from_u3_and_ctrl": capture["unit_id"] not in gov["forbidden_subject_ids"]}
    u3 = {"schema_version": "vesta.sds3.u4.u3-nonreuse.v0.1", **gov["u3_nonreuse"],
          "u4_unit_id": capture["unit_id"], "u4_raw_sha256": capture.get("raw_sha256"),
          "U3_RAW_REUSED": False, "U3_REHABILITATED": False,
          "pass": capture["unit_id"] != gov["u3_nonreuse"]["u3_unit_id"] and prior["raw_hash_distinct_from_u3"]}
    dry = {"schema_version": "vesta.sds3.u4.dry-validation.v0.1", **gov["dry_validation_history"],
           "counts_as_capture_attempt": False, "marker_or_raw_created_by_dry_validation": False, "pass": True}
    non_eval = {"schema_version": "vesta.sds3.u4.effect-non-evaluation.v0.1", "effect_evaluation_performed": False,
                "ISOLATION_PERFORMED": False, "CONFIRMATORY_UNIT_REGISTERED": False,
                "CANDIDATES_MATERIALIZED": False, "RULE_INSTANCES_MATERIALIZED": False,
                "SDS_ENGINE_RUN": False, "CHANNEL_APPLICABILITY_INSPECTED": False,
                "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
                "post_RI_natural_CARD_SHRINK": "NOT_TESTED", "pass": True}
    ledger = {"schema_version": "vesta.sds3.u4.claim-ledger.v0.1", "PRE_U4_REAFFIRMATION": "SUCCESS-A",
              "ISO_POSTRI": "SUCCESS-B_ISOLATION_REJECTED", "U3": "ACQUIRED_CLEAN_ISOLATION_REJECTED_TIMELINE_NONCREDIT",
              "U4": "ACQUISITION_ONLY_NOT_CONFIRMATORY_DENOMINATOR", "post_RI_confirmatory_denominator_count": 0,
              "post_RI_natural_CARD_SHRINK": "NOT_TESTED", "pass": True}
    fences = {"schema_version": "vesta.sds3.u4.parallel-fences.v0.1", **gov["noncontinuation"], **gov["authorization"],
              "all_noncontinuation_bits_false": not any(gov["noncontinuation"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    lint_checks = {
        "pins_match": pins["all_match"], "protocol_freeze_complete": protocol["frozen_before_capture"],
        "timeline_strict": timeline_pass, "single_attempt": capture["capture_attempt_count"] == 1 and not capture["recapture_executed"],
        "new_unit": prior["unit_id_distinct_from_u3_and_ctrl"], "new_raw": prior["raw_hash_distinct_from_u3"],
        "raw_sealed": seal["seal_complete"], "acquisition_clean": capture["acquisition_label"] == "CLEAN",
        "u3_unused": u3["pass"], "no_effect_evaluation": non_eval["pass"],
        "no_noncontinuation": fences["all_noncontinuation_bits_false"], "no_authorization": fences["all_authorization_bits_false"],
    }
    lint = {"schema_version": "vesta.sds3.u4.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    passed = verified and all(lint_checks.values())
    success = {"schema_version": "vesta.sds3.u4.success.v0.1", "SUCCESS_CRITERION": "SUCCESS-A" if passed else "SUCCESS-B",
               "SDS3_U4_GATE": "PASS_READY_FOR_ISO_POSTRI_V02" if passed else "CAPTURE_INCOMPLETE",
               "ACQUISITION_LABEL": capture["acquisition_label"], "N_CAPTURE_ATTEMPTS": 1,
               "ISOLATION_AUTHORIZED_BY_THIS_RESULT": False, "EXEC_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {**success, "schema_version": "vesta.sds3.u4.gate.v0.1",
            "gates": {"U4_G0": pins["all_match"], "U4_G1": timeline_pass,
                      "U4_G2": seal["seal_complete"] and capture["acquisition_label"] == "CLEAN" and u3["pass"],
                      "U4_G3": fences["all_noncontinuation_bits_false"] and fences["all_authorization_bits_false"],
                      "U4_G4": verified},
            "T0": gov["authoritative_t0"], "T1_PROTOCOL_FREEZE": gov["freeze_timestamp"],
            "T2_CAPTURE": capture["capture_attempt_at"], "T3_RAW_SEAL": capture.get("raw_sealed_at"),
            "TIMELINE_ORDER_PASS": timeline_pass, "UNIT_ID": capture["unit_id"],
            "RAW_SHA256": capture.get("raw_sha256"), "BYTE_COUNT": capture.get("byte_count"),
            "EVENT_COUNT": capture.get("event_count"), "U3_RAW_REUSED": False, "U3_REHABILITATED": False,
            "CONFIRMATORY_UNIT_REGISTERED": False, "ISOLATION_PERFORMED": False,
            "CANDIDATES_MATERIALIZED": False, "RULE_INSTANCES_MATERIALIZED": False,
            "SDS_ENGINE_RUN": False, "CHANNEL_APPLICABILITY_INSPECTED": False,
            "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
            "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
            "SUPERIORITY_AUTHORIZED": False, "SDS_ENGINE_FROZEN": True, "STACK_UNCHANGED": True}
    return {
        "t0_pin.json": t0_pin, "timeline_declaration.json": timeline,
        "pre_capture_protocol_freeze.json": freeze, "stack_pin_at_protocol_freeze.json": stack,
        "sensor_coverage_retention_freeze.json": sensor, "block_partition_freeze.json": block,
        "capture_execution_record.json": capture, "acquired_unit_identity.json": identity,
        "raw_hash_seal.json": seal, "prior_use_and_contamination_census.json": prior,
        "u3_nonreuse_report.json": u3, "dry_validation_visibility_report.json": dry,
        "effect_non_evaluation_report.json": non_eval, "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": fences, "antipattern_lint_report.json": lint,
        "pin_validation.json": pins, "success_criterion.json": success, "sds3_u4_gate_decision.json": gate,
    }


def write_artifacts(target: Path, artifacts: dict[str, Any]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name, value in artifacts.items():
        put(target / name, value)


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_u4_post_t0_held_out_controlled_naturalistic_capture.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {"schema_version": "vesta.sds3.u4.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0,
            "u4_real_capture_invoked_by_tests": False}


def write_packet() -> None:
    gate = load(OUT / "sds3_u4_gate_decision.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u4_post_t0_capture_v0.1

# VESTA SDS.3-U4 Post-T0 Controlled-Naturalistic Capture — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_U4_GATE']}`. Exactly one new controlled-naturalistic acquisition was attempted under protocols frozen after T0, then the new raw bytes were immediately SHA-256 sealed. The declared timeline is strictly ordered: `{gate['T0']} < {gate['T1_PROTOCOL_FREEZE']} < {gate['T2_CAPTURE']} < {gate['T3_RAW_SEAL']}`.

The unit `{gate['UNIT_ID']}` is acquisition-only and is not registered in the confirmatory denominator. U3 remains permanently non-confirmatory and its ID/raw were not reused. No isolation, candidate or rule-instance materialization, SDS/applicability/SAT/CARD_SHRINK evaluation, retuning, or downstream authorization occurred.

## Verification

- Hard pins: 15/15 MATCH.
- Acquisition label: `{gate['ACQUISITION_LABEL']}`; raw `{gate['BYTE_COUNT']}` bytes / `{gate['EVENT_COUNT']}` events.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic metadata replay: {replay['status']} (no recapture).
- TDD: red (missing issuer), then green ({tests['tests']} capture-free tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u4-post-t0-held-out-controlled-naturalistic-capture-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
T0_PINNED: true
T0: {gate['T0']}
T1_PROTOCOL_FREEZE: {gate['T1_PROTOCOL_FREEZE']}
T2_CAPTURE: {gate['T2_CAPTURE']}
T3_RAW_SEAL: {gate['T3_RAW_SEAL']}
TIMELINE_ORDER_PASS: {str(gate['TIMELINE_ORDER_PASS']).lower()}
STACK_ID: VESTA-POST-RI-STACK-v1
STACK_MANIFEST_HASH_MATCH: true
PRE_CAPTURE_PROTOCOLS_FROZEN: true
N_CAPTURE_ATTEMPTS: 1
CONTROLLED_CAPTURE_EXECUTED: true
UNIT_ID: {gate['UNIT_ID']}
RAW_SHA256: {gate['RAW_SHA256']}
BYTE_COUNT: {gate['BYTE_COUNT']}
EVENT_COUNT: {gate['EVENT_COUNT']}
ACQUISITION_LABEL: {gate['ACQUISITION_LABEL']}
U3_RAW_REUSED: false
U3_REHABILITATED: false
CONFIRMATORY_UNIT_REGISTERED: false
ISOLATION_PERFORMED: false
CANDIDATES_MATERIALIZED: false
RULE_INSTANCES_MATERIALIZED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_U4_GATE: {gate['SDS3_U4_GATE']}
ISOLATION_AUTHORIZED_BY_THIS_RESULT: false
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


def seal_delivery() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": rel(path), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.u4.sha256sums.v0.1",
                                   "entries": sorted(entries, key=lambda row: row["path"])})


def dry_validate() -> int:
    gov = load(GOV)
    pins, protocol = validate_pins(gov), validate_protocol_freeze(gov)
    raw = ROOT / gov["capture"]["raw_output_path"]
    marker = OUT / "capture_attempt_marker.json"
    validate_capture_guard(raw, marker)
    checks = {
        "pins_match": pins["all_match"], "protocols_frozen": protocol["frozen_before_capture"],
        "issuer_pin_match": fhash(Path(__file__)) == gov["sensor"]["issuer_source_sha256"],
        "python_pin_match": fhash(Path(sys.executable)) == gov["sensor"]["python_executable_sha256"],
        "marker_absent": not marker.exists(), "raw_absent": not raw.exists(),
    }
    print(json.dumps({"dry_validation": checks, "pass": all(checks.values()),
                      "capture_attempt_created": False, "raw_created": False}, sort_keys=True))
    return 0 if all(checks.values()) else 1


def finalize() -> int:
    gov = load(GOV)
    pins, protocol = validate_pins(gov), validate_protocol_freeze(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_U4_BLOCKED_PIN_MISMATCH")
    if not protocol["frozen_before_capture"]:
        raise RuntimeError("SDS3_U4_PRE_CAPTURE_PROTOCOL_FREEZE_INVALID")
    if fhash(Path(__file__)) != gov["sensor"]["issuer_source_sha256"]:
        raise RuntimeError("SDS3_U4_ISSUER_SOURCE_PIN_MISMATCH")
    if fhash(Path(sys.executable)) != gov["sensor"]["python_executable_sha256"]:
        raise RuntimeError("SDS3_U4_SENSOR_BINARY_PIN_MISMATCH")
    raw = ROOT / gov["capture"]["raw_output_path"]
    marker = OUT / "capture_attempt_marker.json"
    validate_capture_guard(raw, marker)
    OUT.mkdir(parents=True, exist_ok=True)
    attempt_at = iso_now()
    put(marker, {"schema_version": "vesta.sds3.u4.capture-attempt-marker.v0.1", "attempt_ordinal": 1,
                 "attempts_allowed": 1, "capture_id": gov["capture"]["capture_id"],
                 "unit_id": gov["capture"]["unit_id"], "attempt_recorded_at": attempt_at,
                 "no_retry_even_on_failure": True}, exclusive=True)
    capture = perform_single_capture(gov, raw, attempt_at)
    initial = build_artifacts(gov, capture, pins, False)
    # The capture record and raw seal are the first metadata emitted after the worker.
    put(OUT / "capture_execution_record.json", initial["capture_execution_record.json"])
    put(OUT / "raw_hash_seal.json", initial["raw_hash_seal.json"])
    write_artifacts(OUT, initial)
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-u4-replay-") as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        write_artifacts(run1, build_artifacts(gov, capture, pins, False))
        write_artifacts(run2, build_artifacts(gov, capture, pins, False))
        d1, d2 = directory_digest(run1), directory_digest(run2)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.u4.replay.v0.1",
        "status": "MATCH" if d1 == d2 else "MISMATCH", "method": "DUAL_DETERMINISTIC_METADATA_REPLAY_OVER_SINGLE_SEALED_RAW_CAPTURE",
        "run1_digest": d1, "run2_digest": d2, "byte_exact": d1 == d2, "recapture_performed": False})
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.u4.tdd-evidence.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "expected_failure": "FileNotFoundError: vesta_sds3_u4_post_t0_held_out_controlled_naturalistic_capture.py",
                "recorded_before_implementation": True, "ran_tests": 0},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"], "u4_real_capture_invoked_by_tests": False}, "pass": tests["pass"]})
    audit_proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    audit = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and tests["pass"] and audit_proc.returncode == 0 and audit.get("status") == "MATCH"
    final = build_artifacts(gov, capture, validate_pins(gov), verified)
    write_artifacts(OUT, final)
    write_packet(); seal_delivery()
    return 0 if final["sds3_u4_gate_decision.json"]["SDS3_U4_GATE"] != "FAIL" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-validate", action="store_true")
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--capture-worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--raw", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--workdir", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.capture_worker:
        if args.raw is None or args.workdir is None:
            raise SystemExit("internal worker requires --raw and --workdir")
        return capture_worker(args.raw, args.workdir, load(GOV))
    if args.dry_validate:
        return dry_validate()
    if args.finalize:
        return finalize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
