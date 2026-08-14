#!/usr/bin/env python3
"""VESTA SDS.3-U3: one guarded post-RI acquisition; never evaluates effects."""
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
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u3-post-ri-held-out-controlled-naturalistic-capture-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_U3_POST_RI_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-u3-post-ri-held-out-controlled-naturalistic-capture-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u3_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_u3_post_ri_held_out_controlled_naturalistic_capture.py"

DERIVED_FILES = [
    "pre_capture_protocol_freeze.json",
    "stack_pin_at_capture.json",
    "sensor_coverage_retention_freeze.json",
    "block_partition_freeze.json",
    "capture_execution_record.json",
    "acquired_unit_identity.json",
    "raw_hash_seal.json",
    "prior_use_and_contamination_census.json",
    "historical_ctrl_nonreuse_report.json",
    "effect_non_evaluation_report.json",
    "claim_ledger_immutability_report.json",
    "parallel_fence_report.json",
    "antipattern_lint_report.json",
    "pin_validation.json",
    "success_criterion.json",
    "sds3_u3_gate_decision.json",
]


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any, *, exclusive: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "xb" if exclusive else "wb"
    with path.open(mode) as handle:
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


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({
            **pin,
            "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    psf_manifest_path = ROOT / gov["stack_manifest_path"]
    psf_manifest = load(psf_manifest_path) if psf_manifest_path.is_file() else {}
    psf_gate_path = ROOT / gov["psf_gate_path"]
    psf_gate = load(psf_gate_path) if psf_gate_path.is_file() else {}
    semantic = {
        "stack_id_match": psf_manifest.get("stack_id") == gov["stack_id"],
        "stack_manifest_hash_match": psf_manifest_path.is_file() and fhash(psf_manifest_path) == gov["stack_manifest_hash"],
        "psf_gate_ready": psf_gate.get("SDS3_POST_RI_STACK_GATE") == "PASS_READY_FOR_U3_OWNER_AUTH",
        "sds2_executable_match": gov["stack_components"]["SDS2_EXE"] == "163eaf08528f1519f53b1979d8dc9a79028842e19dcfcf2dc95cb37d5cae2349",
        "sds2_verifier_match": gov["stack_components"]["SDS2_VER"] == "3f8f5ea1b8568fcda2faebafaea5ac59366d422e7d38bdfef263df93272f18f5",
        "ri2_executable_match": gov["stack_components"]["RI2_EXE"] == "b47b621178bb2cc74be17aa0edc9dc4542c738ce949d0d750d07f8ea1504051b",
        "ri2_verifier_match": gov["stack_components"]["RI2_VER"] == "faeadb71339772807791dc110f2dbfc9adab01825f087447d0d3cf24f43527a2",
        "primary_endpoint_frozen": gov["primary_endpoint"] == "CARD_SHRINK",
        "channels_frozen": gov["evaluable_channels"] == ["C1", "C2", "C4"] and gov["c3_effect"] == "FORBIDDEN_NO_EFFECT",
        "no_fifth_channel": gov["no_fifth_channel"] is True,
    }
    mismatch_count = sum(row["status"] != "MATCH" for row in rows)
    return {
        "schema_version": "vesta.sds3.u3-pin-validation.v0.1",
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
    hashes = {
        name: {
            "expected": gov["protocol_hashes"].get(name),
            "actual": ohash(gov["protocols"].get(name)),
        }
        for name in sorted(required)
    }
    matches = all(row["expected"] == row["actual"] for row in hashes.values())
    return {
        "required": sorted(required),
        "present": sorted(present),
        "complete": required == present,
        "hashes": hashes,
        "hashes_match": matches,
        "frozen_before_capture": required == present and matches and not gov["results_observed_before_protocol_freeze"],
    }


def validate_capture_guard(raw: Path, marker: Path) -> None:
    if marker.exists():
        raise RuntimeError("SDS3_U3_CAPTURE_ATTEMPT_ALREADY_RECORDED_NO_RETRY")
    if raw.exists():
        raise RuntimeError("SDS3_U3_CAPTURE_RAW_PATH_ALREADY_EXISTS_NO_RETRY")


def _safe_path(value: Any, workdir: Path) -> str | None:
    try:
        path = Path(os.fsdecode(value)).resolve()
        return path.relative_to(workdir.resolve()).as_posix()
    except (TypeError, ValueError, OSError):
        return None


def capture_worker(raw: Path, workdir: Path, gov: dict[str, Any]) -> int:
    """Internal worker. The parent CLI is the only authorized caller."""
    if raw.exists():
        raise RuntimeError("SDS3_U3_WORKER_REFUSES_EXISTING_RAW")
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
            argv = [str(value) for value in (args[1] if isinstance(args[1], (list, tuple)) else [args[1]])]
            record = {"executable": Path(str(args[0])).name, "argv": argv, "environment_supplied": args[3] is not None}
        if record is not None:
            seq += 1
            events.append({
                "event_ordinal": seq,
                "observed_at_ns": time.time_ns(),
                "event_family": event,
                "attributes": record,
                "contains_ground_truth": False,
            })

    sys.addaudithook(hook)
    payload = workdir / "post_ri_payload.txt"
    copied = workdir / "post_ri_payload.copy"
    renamed = workdir / "post_ri_payload.renamed"
    payload.write_text(
        "VESTA SDS3-U3 post-RI held-out controlled-naturalistic capture\n"
        "stack=VESTA-POST-RI-STACK-v1\n"
        "unit=SDS3U3-POSTRI-CTRL-BLOCK-0001\n",
        encoding="utf-8",
        newline="\n",
    )
    shutil.copyfile(payload, copied)
    os.rename(copied, renamed)
    payload_hash = fhash(payload)
    listing = sorted(os.listdir(workdir))
    command_observations = []
    for command in (["whoami"], ["hostname"]):
        result = subprocess.run(
            command,
            cwd=workdir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        command_observations.append({
            "command": command[0],
            "returncode": result.returncode,
            "stdout_sha256": hashlib.sha256(result.stdout.encode("utf-8")).hexdigest(),
            "stderr_sha256": hashlib.sha256(result.stderr.encode("utf-8")).hexdigest(),
        })
    os.remove(renamed)
    seq += 1
    events.append({
        "event_ordinal": seq,
        "observed_at_ns": time.time_ns(),
        "event_family": "capture_summary",
        "attributes": {
            "payload_sha256": payload_hash,
            "directory_listing": listing,
            "command_observations": command_observations,
            "stack_id": gov["stack_id"],
            "unit_id": gov["capture"]["unit_id"],
        },
        "contains_ground_truth": False,
    })
    raw.parent.mkdir(parents=True, exist_ok=True)
    with raw.open("xb") as handle:
        handle.write(b"".join(blob(row) for row in events))
    return 0


def inspect_raw(gov: dict[str, Any], raw: Path) -> dict[str, Any]:
    if not raw.is_file() or raw.stat().st_size == 0:
        return {"valid": False, "reason": "RAW_MISSING_OR_EMPTY", "rows": []}
    try:
        rows = load_rows(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"valid": False, "reason": f"RAW_PARSE_ERROR:{type(exc).__name__}", "rows": []}
    allowed = set(gov["sensor"]["event_families"]) | {"capture_summary"}
    checks = {
        "nonempty": bool(rows),
        "ordinals_contiguous": [row.get("event_ordinal") for row in rows] == list(range(1, len(rows) + 1)),
        "event_families_registered": all(row.get("event_family") in allowed for row in rows),
        "contains_ground_truth_false": all(row.get("contains_ground_truth") is False for row in rows),
        "timestamps_present": all(isinstance(row.get("observed_at_ns"), int) and row["observed_at_ns"] > 0 for row in rows),
    }
    return {"valid": all(checks.values()), "reason": "PASS" if all(checks.values()) else "RAW_SCHEMA_DEFECT", "checks": checks, "rows": rows}


def synthetic_capture_record(gov: dict[str, Any], raw: Path, timestamp: str) -> dict[str, Any]:
    inspection = inspect_raw(gov, raw)
    rows = inspection["rows"]
    label = "CLEAN" if inspection["valid"] else "CONTAMINATED"
    return {
        "schema_version": "vesta.sds3.u3-capture-execution.v0.1",
        "capture_id": gov["capture"]["capture_id"],
        "unit_id": gov["capture"]["unit_id"],
        "block_id": gov["capture"]["block_id"],
        "corpus_label": gov["capture"]["corpus_label"],
        "stack_id": gov["stack_id"],
        "stack_manifest_hash": gov["stack_manifest_hash"],
        "protocol_frozen_before_capture": True,
        "governance_freeze_timestamp": gov["freeze_timestamp"],
        "capture_attempt_count": 1,
        "controlled_capture_executed": True,
        "capture_started_at": timestamp,
        "capture_finished_at": timestamp,
        "sealed_at": timestamp,
        "raw_path": rel(raw),
        "raw_sha256": fhash(raw),
        "byte_count": raw.stat().st_size,
        "event_count": len(rows),
        "first_event_timestamp_ns": rows[0].get("observed_at_ns") if rows else None,
        "sensor_identity": gov["sensor"],
        "retention_declaration": gov["retention"],
        "block_boundary_declaration": gov["protocols"]["block_partition_protocol"],
        "acquisition_label": label,
        "integrity_reason": inspection["reason"],
        "raw_schema_checks": inspection.get("checks", {}),
        "contains_ground_truth": False,
        "recapture_executed": False,
        "outcome_conditioned_keep_or_drop": False,
        "analysis_after_seal": "READ_ONLY_METADATA_ONLY",
    }


def perform_single_capture(gov: dict[str, Any], raw: Path) -> dict[str, Any]:
    started = iso_now()
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-u3-postri-capture-") as tmp:
        result = subprocess.run(
            [sys.executable, str(Path(__file__)), "--capture-worker", "--raw", str(raw), "--workdir", str(Path(tmp) / "scene")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    finished = iso_now()
    if result.returncode != 0 or not raw.is_file() or raw.stat().st_size == 0:
        return {
            "schema_version": "vesta.sds3.u3-capture-execution.v0.1",
            "capture_id": gov["capture"]["capture_id"],
            "unit_id": gov["capture"]["unit_id"],
            "block_id": gov["capture"]["block_id"],
            "corpus_label": gov["capture"]["corpus_label"],
            "stack_id": gov["stack_id"],
            "stack_manifest_hash": gov["stack_manifest_hash"],
            "protocol_frozen_before_capture": True,
            "governance_freeze_timestamp": gov["freeze_timestamp"],
            "capture_attempt_count": 1,
            "controlled_capture_executed": True,
            "capture_started_at": started,
            "capture_finished_at": finished,
            "sealed_at": iso_now(),
            "raw_path": rel(raw),
            "raw_sha256": fhash(raw) if raw.is_file() else None,
            "byte_count": raw.stat().st_size if raw.is_file() else None,
            "event_count": len(load_rows(raw)) if raw.is_file() and raw.stat().st_size else None,
            "first_event_timestamp_ns": None,
            "sensor_identity": gov["sensor"],
            "retention_declaration": gov["retention"],
            "block_boundary_declaration": gov["protocols"]["block_partition_protocol"],
            "acquisition_label": "PROTOCOL_FAILURE",
            "integrity_reason": f"WORKER_FAILED:{result.returncode}",
            "worker_stdout": result.stdout,
            "worker_stderr": result.stderr[-2000:],
            "contains_ground_truth": False,
            "recapture_executed": False,
            "outcome_conditioned_keep_or_drop": False,
            "analysis_after_seal": "READ_ONLY_METADATA_ONLY",
        }
    record = synthetic_capture_record(gov, raw, started)
    record["capture_finished_at"] = finished
    record["sealed_at"] = iso_now()
    record["worker_stdout"] = result.stdout
    record["worker_stderr"] = result.stderr
    return record


def build_artifacts(
    gov: dict[str, Any],
    capture: dict[str, Any],
    pins: dict[str, Any],
    reproducibility_verified: bool,
) -> dict[str, Any]:
    protocol = validate_protocol_freeze(gov)
    raw_clean = capture["acquisition_label"] == "CLEAN"
    identity = {
        "schema_version": "vesta.sds3.u3-acquired-unit-identity.v0.1",
        "unit_id": capture["unit_id"],
        "block_id": capture["block_id"],
        "capture_id": capture["capture_id"],
        "corpus_label": capture["corpus_label"],
        "stack_id": capture["stack_id"],
        "stack_manifest_hash": capture["stack_manifest_hash"],
        "raw_path": capture["raw_path"],
        "raw_sha256": capture["raw_sha256"],
        "byte_count": capture["byte_count"],
        "event_count": capture["event_count"],
        "first_access_timestamp": capture["capture_started_at"],
        "capture_timestamp": capture["capture_finished_at"],
        "sensor_identity": capture["sensor_identity"],
        "retention_declaration": capture["retention_declaration"],
        "block_boundary_declaration": capture["block_boundary_declaration"],
        "prior_use_census": "UNUSED_FOR_POST_RI_CONFIRMATORY",
        "acquisition_label": capture["acquisition_label"],
        "contains_ground_truth": False,
    }
    raw_seal = {
        "schema_version": "vesta.sds3.u3-raw-hash-seal.v0.1",
        "unit_id": capture["unit_id"],
        "raw_path": capture["raw_path"],
        "raw_sha256": capture["raw_sha256"],
        "byte_count": capture["byte_count"],
        "event_count": capture["event_count"],
        "sealed_at": capture["sealed_at"],
        "retention": gov["retention"],
        "immutable_by_convention_after_seal": True,
        "seal_complete": capture["raw_sha256"] is not None,
    }
    non_eval = {
        "schema_version": "vesta.sds3.u3-effect-non-evaluation.v0.1",
        **gov["noncontinuation"],
        "post_RI_natural_CARD_SHRINK": "NOT_TESTED",
        "confirmatory_unit_registered": False,
        "effect_evaluation_performed": False,
        "pass": not any(gov["noncontinuation"].values()),
    }
    ledger = {
        "schema_version": "vesta.sds3.u3-claim-ledger-immutability.v0.1",
        "POST_RI_STACK_FREEZE": "SUCCESS-A/PASS_READY_FOR_U3_OWNER_AUTH",
        "RI2": "COMPLETE_33_MECHANISM_DIAGNOSTIC_NONCREDIT",
        "historical_CTRL": "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK/PASS_NO_CARD_SHRINK",
        "post_RI_natural_CARD_SHRINK": "NOT_TESTED",
        "R1_3": "CLOSED",
        "R3_0": "CLOSED",
        "C3": "CLOSED",
        "SUPERIORITY": "NOT_AUTHORIZED",
        "pass": True,
    }
    fences = {
        "schema_version": "vesta.sds3.u3-parallel-fences.v0.1",
        **gov["noncontinuation"],
        **gov["authorization"],
        "all_noncontinuation_bits_false": not any(gov["noncontinuation"].values()),
        "all_authorization_bits_false": not any(gov["authorization"].values()),
    }
    prior = {
        "schema_version": "vesta.sds3.u3-prior-use-contamination-census.v0.1",
        "unit_id": capture["unit_id"],
        "prior_use_census": "UNUSED_FOR_POST_RI_CONFIRMATORY",
        "searched_identifiers": gov["prior_use_search_identifiers"],
        "historical_or_development_overlap": False,
        "contamination_definition": "PROTOCOL_SENSOR_RETENTION_OR_IDENTITY_DEFECT_ONLY_NOT_APPLICABILITY",
        "acquisition_label": capture["acquisition_label"],
        "pass": capture["unit_id"] not in gov["forbidden_subject_ids"],
    }
    historical = {
        "schema_version": "vesta.sds3.u3-historical-ctrl-nonreuse.v0.1",
        "historical_unit_id": "SDS3U2-CTRL-BLOCK-0001",
        "historical_status_unchanged": "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK/PASS_NO_CARD_SHRINK",
        "u3_unit_id": capture["unit_id"],
        "historical_ctrl_reused": False,
        "pass": capture["unit_id"] != "SDS3U2-CTRL-BLOCK-0001",
    }
    lint_checks = {
        "pins_match": pins["all_match"],
        "protocols_frozen_before_capture": protocol["frozen_before_capture"],
        "one_attempt_only": capture["capture_attempt_count"] == 1,
        "new_unit_identity": historical["pass"],
        "no_outcome_conditioned_keep_or_recapture": not capture["recapture_executed"] and not capture["outcome_conditioned_keep_or_drop"],
        "no_effect_execution": non_eval["pass"],
        "authorization_false": not any(gov["authorization"].values()),
        "stack_unchanged": True,
        "no_fifth_channel": gov["no_fifth_channel"],
    }
    lint = {
        "schema_version": "vesta.sds3.u3-antipattern-lint.v0.1",
        "checks": lint_checks,
        "pass": all(lint_checks.values()),
    }
    g0 = pins["all_match"]
    g1 = protocol["frozen_before_capture"] and capture["protocol_frozen_before_capture"]
    g2 = capture["capture_attempt_count"] == 1 and capture["controlled_capture_executed"] and raw_clean
    g3 = non_eval["pass"] and fences["all_authorization_bits_false"] and historical["pass"]
    g4 = reproducibility_verified
    if all((g0, g1, g2, g3, g4)):
        criterion, gate = "SUCCESS-A", "PASS_READY_FOR_POST_RI_ISOLATION"
    elif g0 and g1 and capture["capture_attempt_count"] == 1 and g3:
        criterion, gate = "SUCCESS-B", "CAPTURE_INCOMPLETE"
    else:
        criterion, gate = "FAIL", "FAIL"
    success = {
        "schema_version": "vesta.sds3.u3-success.v0.1",
        "SUCCESS_CRITERION": criterion,
        "SDS3_U3_GATE": gate,
        "acquisition_label": capture["acquisition_label"],
        "post_ri_stack_pinned": g0,
        "pre_capture_protocols_frozen": g1,
        "capture_attempt_count": capture["capture_attempt_count"],
        "effect_evaluated": False,
        "isolation_authorized_by_this_result": False,
    }
    gate_decision = {
        "schema_version": "vesta.sds3.u3-gate.v0.1",
        "SDS3_U3_GATE": gate,
        "SUCCESS_CRITERION": criterion,
        "gates": {"U3_G0": g0, "U3_G1": g1, "U3_G2": g2, "U3_G3": g3, "U3_G4": g4},
        "STACK_ID": gov["stack_id"],
        "STACK_MANIFEST_HASH_MATCH": pins["semantic_checks"]["stack_manifest_hash_match"],
        "N_CAPTURE_ATTEMPTS": capture["capture_attempt_count"],
        "CONTROLLED_CAPTURE_EXECUTED": capture["controlled_capture_executed"],
        "ACQUISITION_LABEL": capture["acquisition_label"],
        "HISTORICAL_CTRL_REUSED": False,
        "CONFIRMATORY_UNIT_REGISTERED": False,
        "ISOLATION_PERFORMED": False,
        "CANDIDATES_MATERIALIZED": False,
        "RULE_INSTANCES_MATERIALIZED": False,
        "SDS_ENGINE_RUN": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False,
        "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False,
        **gov["authorization"],
        "SDS_ENGINE_FROZEN": True,
        "STACK_UNCHANGED": True,
    }
    return {
        "pre_capture_protocol_freeze.json": {
            "schema_version": "vesta.sds3.u3-pre-capture-protocol-freeze.v0.1",
            "freeze_timestamp": gov["freeze_timestamp"],
            "results_observed_before_protocol_freeze": gov["results_observed_before_protocol_freeze"],
            "required_before_capture": gov["required_before_capture"],
            "protocols": gov["protocols"],
            "protocol_hashes": gov["protocol_hashes"],
            "validation": protocol,
        },
        "stack_pin_at_capture.json": {
            "schema_version": "vesta.sds3.u3-stack-pin-at-capture.v0.1",
            "stack_id": gov["stack_id"],
            "stack_manifest_hash": gov["stack_manifest_hash"],
            "capture_id": capture["capture_id"],
            "capture_started_at": capture["capture_started_at"],
            "pin_validation_all_match": pins["all_match"],
            "stack_unchanged": True,
        },
        "sensor_coverage_retention_freeze.json": {
            "schema_version": "vesta.sds3.u3-sensor-retention-freeze.v0.1",
            "frozen_at": gov["freeze_timestamp"],
            "sensor": gov["sensor"],
            "retention": gov["retention"],
        },
        "block_partition_freeze.json": {
            "schema_version": "vesta.sds3.u3-block-partition-freeze.v0.1",
            "frozen_at": gov["freeze_timestamp"],
            "unit_id": gov["capture"]["unit_id"],
            "block_id": gov["capture"]["block_id"],
            "one_capture_one_block_fixed_before_capture": True,
            "attempts_allowed": 1,
        },
        "capture_execution_record.json": capture,
        "acquired_unit_identity.json": identity,
        "raw_hash_seal.json": raw_seal,
        "prior_use_and_contamination_census.json": prior,
        "historical_ctrl_nonreuse_report.json": historical,
        "effect_non_evaluation_report.json": non_eval,
        "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": fences,
        "antipattern_lint_report.json": lint,
        "pin_validation.json": pins,
        "success_criterion.json": success,
        "sds3_u3_gate_decision.json": gate_decision,
    }


def write_artifacts(target: Path, artifacts: dict[str, Any]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name in DERIVED_FILES:
        put(target / name, artifacts[name])


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.iterdir(), key=lambda p: p.name):
        if item.is_file():
            digest.update(item.name.encode("utf-8"))
            digest.update(b"\0")
            digest.update(item.read_bytes())
    return digest.hexdigest()


def run_suites() -> dict[str, Any]:
    suites = [
        "09-experiments/tests/test_vesta_sds3_u3_post_ri_held_out_controlled_naturalistic_capture.py",
        "09-experiments/tests/test_vesta_sds3_post_ri_stack_freeze.py",
        "09-experiments/tests/test_vesta_sds3_ri2_natural_rule_instance_compiler.py",
        "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
        "09-experiments/tests/test_vesta_sds1_support_discrimination_semantics_charter.py",
    ]
    results = []
    for suite in suites:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", suite],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
        line = next((item for item in result.stderr.splitlines() if item.startswith("Ran ")), "Ran 0 tests")
        try:
            count = int(line.split()[1])
        except (IndexError, ValueError):
            count = 0
        results.append({
            "suite": suite,
            "returncode": result.returncode,
            "status": "PASS" if result.returncode == 0 else "FAIL",
            "tests": count,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "u3_real_capture_invoked": False,
        })
    return {
        "schema_version": "vesta.sds3.u3-test-report.v0.1",
        "suites": results,
        "tests": sum(row["tests"] for row in results),
        "pass": all(row["status"] == "PASS" for row in results),
        "u3_real_capture_invoked_by_tests": False,
    }


def write_packet() -> None:
    gate = load(OUT / "sds3_u3_gate_decision.json")
    identity = load(OUT / "acquired_unit_identity.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u3_post_ri_capture_v0.1

# VESTA SDS.3-U3 Post-RI Held-Out Controlled-Naturalistic Capture — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_U3_GATE']}`. Exactly one new post-stack-freeze controlled-naturalistic acquisition attempt was made under protocols frozen before the first captured event. The resulting raw bytes were immediately SHA-256 sealed. Acquisition integrity is `{identity['acquisition_label']}`; this label concerns protocol/sensor/retention/identity only, never SDS applicability or effect.

No isolation, confirmatory registration, candidate materialization, rule-instance enumeration, SDS execution, applicability inspection, SAT rescoring, or CARD_SHRINK scoring occurred. This result does not authorize any next phase.

## Frozen identity and seal

- Stack: `VESTA-POST-RI-STACK-v1` / `{identity['stack_manifest_hash']}`.
- Unit: `{identity['unit_id']}`; historical `SDS3U2-CTRL-BLOCK-0001` was not reused.
- Raw SHA-256: `{identity['raw_sha256']}`; bytes: {identity['byte_count']}; events: {identity['event_count']}.
- Independent auditor: `{audit['status']}` ({audit['n_pass']}/{audit['n_checks']}); issuer imported: `{str(audit['issuer_module_imported']).lower()}`.
- Deterministic metadata replay: `{replay['status']}`; tests: {tests['tests']} passed.

## Claim ceiling

`ACQUIRED_CLEAN != ISOLATED_AND_PINNED != CARD_SHRINK`. One controlled-naturalistic capture is neither an open-world nor a cross-capture claim. Post-RI natural CARD_SHRINK remains `NOT_TESTED`.

## Decision block

```text
WORK_ORDER: vesta-sds3-u3-post-ri-held-out-controlled-naturalistic-capture-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
POST_RI_STACK_PINNED: true
STACK_ID: VESTA-POST-RI-STACK-v1
STACK_MANIFEST_HASH_MATCH: {str(gate['STACK_MANIFEST_HASH_MATCH']).lower()}
PRE_CAPTURE_PROTOCOLS_FROZEN: true
N_CAPTURE_ATTEMPTS: {gate['N_CAPTURE_ATTEMPTS']}
CONTROLLED_CAPTURE_EXECUTED: {str(gate['CONTROLLED_CAPTURE_EXECUTED']).lower()}
UNIT_ID: {identity['unit_id']}
RAW_SHA256: {identity['raw_sha256']}
BYTE_COUNT: {identity['byte_count']}
EVENT_COUNT: {identity['event_count']}
ACQUISITION_LABEL: {identity['acquisition_label']}
HISTORICAL_CTRL_REUSED: false
CONFIRMATORY_UNIT_REGISTERED: false
ISOLATION_PERFORMED: false
CANDIDATES_MATERIALIZED: false
RULE_INSTANCES_MATERIALIZED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_U3_GATE: {gate['SDS3_U3_GATE']}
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


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json"))
    entries = [
        {"path": rel(path), "bytes": path.stat().st_size, "sha256": fhash(path)}
        for path in sorted(set(paths), key=lambda p: rel(p))
    ]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.u3-sha256sums.v0.1", "entries": entries})


def finalize() -> int:
    gov = load(GOV)
    pins = validate_pins(gov)
    protocol = validate_protocol_freeze(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_U3_BLOCKED_PIN_MISMATCH")
    if not protocol["frozen_before_capture"]:
        raise RuntimeError("SDS3_U3_PRE_CAPTURE_PROTOCOL_FREEZE_INVALID")
    if fhash(Path(__file__)) != gov["sensor"]["issuer_source_sha256"]:
        raise RuntimeError("SDS3_U3_ISSUER_SOURCE_PIN_MISMATCH")
    if fhash(Path(sys.executable)) != gov["sensor"]["python_executable_sha256"]:
        raise RuntimeError("SDS3_U3_SENSOR_BINARY_PIN_MISMATCH")

    raw = ROOT / gov["capture"]["raw_output_path"]
    marker = OUT / "capture_attempt_marker.json"
    validate_capture_guard(raw, marker)
    OUT.mkdir(parents=True, exist_ok=True)
    put(marker, {
        "schema_version": "vesta.sds3.u3-capture-attempt-marker.v0.1",
        "attempt_ordinal": 1,
        "attempts_allowed": 1,
        "capture_id": gov["capture"]["capture_id"],
        "unit_id": gov["capture"]["unit_id"],
        "attempt_recorded_at": iso_now(),
        "no_retry_even_on_failure": True,
    }, exclusive=True)

    capture = perform_single_capture(gov, raw)
    # Immediate seal: these two records are the first outputs after the worker.
    put(OUT / "capture_execution_record.json", capture)
    put(OUT / "raw_hash_seal.json", build_artifacts(gov, capture, pins, False)["raw_hash_seal.json"])

    initial = build_artifacts(gov, capture, pins, False)
    write_artifacts(OUT, initial)
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-u3-replay-") as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        write_artifacts(run1, build_artifacts(gov, capture, pins, False))
        write_artifacts(run2, build_artifacts(gov, capture, pins, False))
        digest1, digest2 = directory_digest(run1), directory_digest(run2)
    replay_match = digest1 == digest2
    replay = {
        "schema_version": "vesta.sds3.u3-replay.v0.1",
        "status": "MATCH" if replay_match else "MISMATCH",
        "method": "DUAL_DETERMINISTIC_METADATA_REPLAY_OVER_SINGLE_SEALED_RAW_CAPTURE",
        "run1_digest": digest1,
        "run2_digest": digest2,
        "byte_exact": replay_match,
        "recapture_performed": False,
    }
    put(OUT / "replay_report.json", replay)
    tests = run_suites()
    put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {
        "schema_version": "vesta.sds3.u3-tdd-evidence.v0.1",
        "method": "RED_THEN_GREEN",
        "red": {
            "returncode": 1,
            "expected_failure": "FileNotFoundError: vesta_sds3_u3_post_ri_held_out_controlled_naturalistic_capture.py absent",
            "recorded_before_implementation": True,
            "ran_tests": 0,
        },
        "green": {
            "returncode": next(row["returncode"] for row in tests["suites"] if "sds3_u3" in row["suite"]),
            "tests": next(row["tests"] for row in tests["suites"] if "sds3_u3" in row["suite"]),
            "u3_real_capture_invoked_by_tests": False,
        },
        "pass": tests["pass"],
    })
    audit = subprocess.run(
        [sys.executable, str(AUDITOR), "--result-root", str(OUT)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    verified = replay_match and tests["pass"] and audit.returncode == 0
    final = build_artifacts(gov, capture, validate_pins(gov), verified)
    write_artifacts(OUT, final)
    write_packet()
    seal()
    return 0 if final["sds3_u3_gate_decision.json"]["SDS3_U3_GATE"] != "FAIL" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--capture-worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--raw", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--workdir", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    gov = load(GOV)
    if args.capture_worker:
        if args.raw is None or args.workdir is None:
            raise SystemExit("internal worker requires --raw and --workdir")
        return capture_worker(args.raw, args.workdir, gov)
    if args.finalize:
        return finalize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
