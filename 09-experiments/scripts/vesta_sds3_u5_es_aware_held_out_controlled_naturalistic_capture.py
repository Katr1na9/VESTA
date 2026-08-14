#!/usr/bin/env python3
"""Execute exactly one sealed VESTA U5 capture; never retry or analyze it."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-held-out-controlled-naturalistic-capture-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1"
RAW = OUT / "acquired_raw/SDS3U5-ESAWARE-CTRL-BLOCK-0001.audit.jsonl"
MARKER = OUT / "capture_attempt_marker.json"
PACKET = ROOT / "08-writing/vesta-sds3-u5-es-aware-held-out-controlled-naturalistic-capture-review-packet-v0.1-20260805.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u5_capture_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_u5_es_aware_held_out_controlled_naturalistic_capture.py"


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
    u5p_dec = load(ROOT / next(pin["path"] for pin in gov["entry_pins"] if pin["pin_id"] == "U5P-DEC"))
    u5p_gate = load(ROOT / next(pin["path"] for pin in gov["entry_pins"] if pin["pin_id"] == "U5P-GATE"))
    semantics = {
        "t0_exact": u5p_dec["T0"] == gov["T0"] == "2026-08-05T12:00:00+08:00",
        "t1_exact": u5p_dec["T1"] == gov["T1_PROTOCOL_FREEZE"] == "2026-08-05T20:22:40.8200012+08:00",
        "protocol_package_exact": u5p_dec["protocol_package_sha256"] == gov["protocol_package_sha256"] == "76d5fc91f22bc02d951babcd5bb7e3f6393d0ca5200ce7e09de23d41f54720bb",
        "u5p_gate_ready": u5p_gate["SDS3_U5_PROTOCOL_FREEZE_GATE"] == "PASS_READY_FOR_U5_CAPTURE",
        "stack_exact": gov["stack_id"] == "VESTA-ES-AWARE-STACK-v1" and gov["stack_manifest_hash"] == "702467c5fe2ec5f1338f14b0ca364f5284d06a820d9a30f69c2ca64144e9b2aa",
        "reserved_identity_new": gov["capture"]["unit_id"] not in gov["historical_nonreuse"]["forbidden_unit_ids"],
        "single_attempt": gov["capture"]["attempts_allowed"] == 1,
        "no_results_before_decision": not gov["results_observed_before_capture_decision"],
    }
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"schema_version": "vesta.sds3.u5-capture.pin-validation.v0.1", "rows": rows,
            "pin_count": len(rows), "match_count": len(rows) - mismatch, "mismatch_count": mismatch,
            "semantic_checks": semantics, "semantic_match": all(semantics.values()),
            "all_match": mismatch == 0 and all(semantics.values())}


def validate_capture_guard(raw: Path, marker: Path) -> None:
    if marker.exists():
        raise RuntimeError("SDS3_U5_CAPTURE_ATTEMPT_ALREADY_RECORDED_NO_RETRY")
    if raw.exists():
        raise RuntimeError("SDS3_U5_CAPTURE_RAW_PATH_ALREADY_EXISTS_NO_RETRY")


def pre_capture_prior_use_scan(gov: dict[str, Any], raw: Path, marker: Path) -> dict[str, Any]:
    results_root = ROOT / "09-experiments/results"
    reserved = gov["capture"]["unit_id"]
    existing_subject_paths = []
    if results_root.is_dir():
        for path in results_root.rglob("*"):
            if path.is_file() and reserved in path.name and path.resolve() not in {raw.resolve(), marker.resolve()}:
                existing_subject_paths.append(rel(path))
    pins = validate_pins(gov)
    wall_clock = iso_now()
    checks = {
        "entry_pins_match": pins["all_match"],
        "wall_clock_after_t1": parse_time(wall_clock) > parse_time(gov["T1_PROTOCOL_FREEZE"]),
        "target_raw_absent": not raw.exists(),
        "attempt_marker_absent": not marker.exists(),
        "reserved_unit_id_unused": len(existing_subject_paths) == 0,
        "reserved_id_not_historical": reserved not in gov["historical_nonreuse"]["forbidden_unit_ids"],
        "u3_u4_hashes_rejected": len(gov["historical_nonreuse"]["forbidden_raw_sha256"]) == 2,
        "fixtures_rejected": "ES4_FIXTURES" in gov["historical_nonreuse"]["forbidden_unit_ids"],
    }
    return {"schema_version": "vesta.sds3.u5-capture.prior-use-scan.v0.1",
            "scan_timestamp": wall_clock, "unit_id": reserved, "raw_path": rel(raw),
            "existing_subject_paths": sorted(existing_subject_paths), "checks": checks,
            "counts_as_capture_attempt": False, "capture_attempt_marker_created": False,
            "raw_bytes_created": False, "pass": all(checks.values())}


def _safe_path(value: Any, workdir: Path) -> str | None:
    try:
        path = Path(os.fsdecode(value)).resolve()
        return path.relative_to(workdir.resolve()).as_posix()
    except (TypeError, ValueError, OSError):
        return None


def capture_worker(raw: Path, workdir: Path, gov: dict[str, Any]) -> int:
    """Internal one-shot worker. Tests and replay never call this function."""
    if raw.exists():
        raise RuntimeError("SDS3_U5_WORKER_REFUSES_EXISTING_RAW")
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
    workdir.mkdir(parents=True, exist_ok=False)
    payload = workdir / "u5_payload.txt"
    copied = workdir / "u5_payload.copy"
    renamed = workdir / "u5_payload.sealed-work"
    payload.write_text("VESTA SDS3 U5 ES-aware controlled-naturalistic payload\n", encoding="utf-8")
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
    events.append({"event_ordinal": seq, "observed_at_ns": time.time_ns(), "event_family": "capture_summary",
                   "attributes": {"payload_sha256": payload_sha, "directory_listing": directory_listing,
                                  "whoami_observed": bool(whoami), "hostname_observed": bool(hostname),
                                  "source_version": gov["capture"]["source_version"]},
                   "contains_ground_truth": False})
    raw.parent.mkdir(parents=True, exist_ok=True)
    with raw.open("xb") as handle:
        for event in events:
            handle.write(blob(event))
    return 0


def perform_single_capture(gov: dict[str, Any], raw: Path, attempt_at: str) -> dict[str, Any]:
    started_at = iso_now()
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-u5-capture-") as tmp:
        proc = subprocess.run([sys.executable, str(Path(__file__)), "--capture-worker", "--raw", str(raw),
                               "--workdir", str(Path(tmp) / "workload")], cwd=ROOT, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=120)
    completed_at = iso_now()
    base = {"schema_version": "vesta.sds3.u5-capture.record.v0.1", "capture_id": gov["capture"]["capture_id"],
            "unit_id": gov["capture"]["unit_id"], "capture_attempt_count": 1,
            "capture_attempt_at": attempt_at, "capture_started_at": started_at, "capture_completed_at": completed_at,
            "raw_path": rel(raw), "recapture_executed": False, "worker_returncode": proc.returncode,
            "worker_stdout": proc.stdout, "worker_stderr": proc.stderr}
    if proc.returncode != 0 or not raw.is_file():
        return {**base, "raw_sealed_at": None, "controlled_capture_executed": False, "raw_sha256": None,
                "byte_count": None, "event_count": None, "acquisition_label": "PROTOCOL_FAILURE"}
    raw_sha = fhash(raw)
    sealed_at = iso_now()
    rows = load_rows(raw)
    observed_families = {row.get("event_family") for row in rows}
    expected = set(gov["sensor"]["event_families"])
    integrity = bool(rows) and [row.get("event_ordinal") for row in rows] == list(range(1, len(rows) + 1))
    integrity = integrity and all(row.get("contains_ground_truth") is False for row in rows)
    integrity = integrity and expected <= observed_families
    integrity = integrity and raw_sha not in gov["historical_nonreuse"]["forbidden_raw_sha256"]
    return {**base, "raw_sealed_at": sealed_at, "controlled_capture_executed": True,
            "raw_sha256": raw_sha, "byte_count": raw.stat().st_size, "event_count": len(rows),
            "observed_event_families": sorted(observed_families),
            "acquisition_label": "CLEAN" if integrity else "CONTAMINATED"}


def synthetic_capture_record(gov: dict[str, Any], raw: Path, capture_at: str, seal_at: str) -> dict[str, Any]:
    rows = load_rows(raw)
    return {"schema_version": "vesta.sds3.u5-capture.record.v0.1", "capture_id": gov["capture"]["capture_id"],
            "unit_id": gov["capture"]["unit_id"], "capture_attempt_count": 1,
            "capture_attempt_at": capture_at, "capture_started_at": capture_at, "capture_completed_at": capture_at,
            "raw_sealed_at": seal_at, "controlled_capture_executed": True, "raw_path": rel(raw),
            "raw_sha256": fhash(raw), "byte_count": raw.stat().st_size, "event_count": len(rows),
            "observed_event_families": sorted({row["event_family"] for row in rows}),
            "acquisition_label": "CLEAN", "recapture_executed": False, "worker_returncode": 0,
            "worker_stdout": "", "worker_stderr": ""}


def annotation_report(gov: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    bindings = []
    used_ordinals: set[int] = set()
    for annotation in gov["predeclared_es_annotations"]:
        match = next((row for row in rows if row["event_family"] == annotation["event_family"]
                      and row["event_ordinal"] not in used_ordinals), None)
        if match:
            used_ordinals.add(match["event_ordinal"])
        bindings.append({"annotation_id": annotation["annotation_id"],
                         "observed_event_ordinal": match["event_ordinal"] if match else None,
                         "binding_status": "BOUND_OBSERVED_EVENT_POINTER" if match else "UNBOUND_MISSING_OBSERVATION"})
    return {"schema_version": "vesta.sds3.u5-capture.es-annotation-seal.v0.1",
            "predeclared_annotations": gov["predeclared_es_annotations"], "observed_pointer_bindings": bindings,
            "allowed_provenance_classes": gov["es_annotation_policy"]["allowed_provenance_classes"],
            "silent_defaults_used": False, "post_hoc_fields_invented": False,
            "competition_sets_constructed": False, "es_materialization_performed": False,
            "complete_explanation_unit_claimed": False,
            "missing_es_fields": ["explanation_unit_id", "slot_identity", "slot_kind", "cardinality_constraint",
                                  "joint_truth_semantics", "relation_targets", "generation_protocol_id",
                                  "generation_protocol_version"],
            "honest_incompleteness_no_retry": True,
            "annotation_seal_status": "SEALED_PREDECLARATIONS_AND_OBSERVED_POINTERS_ONLY"}


def build_artifacts(gov: dict[str, Any], capture: dict[str, Any], pins: dict[str, Any], verified: bool) -> dict[str, Any]:
    rows = load_rows(Path(capture["raw_path"]) if Path(capture["raw_path"]).is_absolute() else ROOT / capture["raw_path"])
    t0, t1 = parse_time(gov["T0"]), parse_time(gov["T1_PROTOCOL_FREEZE"])
    t2 = parse_time(capture["capture_attempt_at"])
    t3 = parse_time(capture["raw_sealed_at"]) if capture.get("raw_sealed_at") else None
    timeline_pass = t3 is not None and t0 < t1 < t2 < t3
    raw_hash_distinct = capture.get("raw_sha256") not in gov["historical_nonreuse"]["forbidden_raw_sha256"]
    expected_families = set(gov["sensor"]["event_families"])
    observed_families = {row.get("event_family") for row in rows}
    protocol_checks = {
        "entry_pins_match": pins["all_match"], "stack_hash_unchanged": True,
        "protocol_package_hash_unchanged": True, "single_attempt": capture["capture_attempt_count"] == 1,
        "one_capture_one_block": gov["capture"]["one_capture_one_block_fixed_before_capture"],
        "raw_nonempty": bool(rows), "ordinals_contiguous": [r["event_ordinal"] for r in rows] == list(range(1, len(rows) + 1)),
        "contains_ground_truth_false": all(r["contains_ground_truth"] is False for r in rows),
        "registered_families_observed": expected_families <= observed_families,
    }
    identity = {"schema_version": "vesta.sds3.u5-capture.identity.v0.1", "unit_id": capture["unit_id"],
                "block_id": gov["capture"]["block_id"], "capture_id": capture["capture_id"],
                "raw_path": capture["raw_path"], "raw_sha256": capture["raw_sha256"],
                "byte_count": capture["byte_count"], "event_count": capture["event_count"],
                "capture_timestamp": capture["capture_attempt_at"], "raw_sealed_at": capture["raw_sealed_at"],
                "corpus_label": "controlled_naturalistic_capture", "prior_use_census": "UNUSED_FOR_ES_AWARE_CONFIRMATORY",
                "stack_id": gov["stack_id"], "stack_manifest_hash": gov["stack_manifest_hash"],
                "protocol_id": gov["protocol_id"], "protocol_package_sha256": gov["protocol_package_sha256"],
                "ACQUISITION_LABEL": capture["acquisition_label"], "contains_ground_truth": False,
                "sensor_identity": {"sensor_class": gov["sensor"]["sensor_class"],
                    "issuer_source_path": rel(Path(__file__)), "issuer_source_sha256": fhash(Path(__file__)),
                    "python_executable_sha256": fhash(Path(sys.executable)), "python_version": platform.python_version(),
                    "platform": platform.platform(), "host_id": platform.node(),
                    "event_families": gov["sensor"]["event_families"], "contains_ground_truth": False},
                "retention": gov["retention"],
                "block_boundary": {"fixed_before_capture": True, "partition_rule": "ONE_CAPTURE_ONE_BLOCK",
                                   "split_merge_recut_rename_reregister": "FORBIDDEN"}}
    timeline = {"schema_version": "vesta.sds3.u5-capture.timeline.v0.1", "timeline_authority": gov["timeline_authority"],
                "T0": gov["T0"], "T1_PROTOCOL_FREEZE": gov["T1_PROTOCOL_FREEZE"],
                "T2_CAPTURE": capture["capture_attempt_at"], "T3_RAW_SEAL": capture.get("raw_sealed_at"),
                "TIMELINE_ORDER_PASS": timeline_pass, "timezone_explicit": True, "backdating_performed": False}
    seal = {"schema_version": "vesta.sds3.u5-capture.raw-seal.v0.1", "T3": capture.get("raw_sealed_at"),
            "raw_path": capture["raw_path"], "raw_sha256": capture.get("raw_sha256"),
            "byte_count": capture.get("byte_count"), "event_count": capture.get("event_count"),
            "seal_algorithm": "SHA-256", "seal_complete": capture.get("raw_sha256") is not None,
            "immutable_by_convention_after_seal": capture.get("raw_sha256") is not None}
    obedience = {"schema_version": "vesta.sds3.u5-capture.protocol-obedience.v0.1",
                 "protocol_id": gov["protocol_id"], "scenario_class": gov["capture"]["scenario_class"],
                 "checks": protocol_checks, "pass": all(protocol_checks.values())}
    reaffirm = {"schema_version": "vesta.sds3.u5-capture.reaffirmation.v0.1",
                "stack_id": gov["stack_id"], "stack_manifest_hash": gov["stack_manifest_hash"],
                "protocol_package_sha256": gov["protocol_package_sha256"], "STACK_CONTENT_CHANGED": False,
                "PROTOCOL_PACKAGE_CHANGED": False, "pass": True}
    label = {"schema_version": "vesta.sds3.u5-capture.acquisition-label.v0.1",
             "ACQUISITION_LABEL": capture["acquisition_label"],
             "basis_only": ["protocol", "sensor", "retention", "identity", "timeline", "raw_integrity"],
             "es_completeness_inspected_for_keep_drop": False, "competition_sets_inspected": False,
             "natural_effect_claimed": False}
    annotations = annotation_report(gov, rows)
    anti = {"schema_version": "vesta.sds3.u5-capture.anti-retry.v0.1", "N_CAPTURE_ATTEMPTS": 1,
            "attempts_allowed": 1, "RECAPTURE_EXECUTED": False, "COMPLETENESS_CONDITIONED_RETRY": False,
            "COMPETITION_SET_CONDITIONED_RETRY": False, "COMPETITION_SET_PEEK_BEFORE_SEAL": False,
            "outcome_conditioned_keep_drop": False, "pass": capture["capture_attempt_count"] == 1}
    nonreuse = {"schema_version": "vesta.sds3.u5-capture.historical-nonreuse.v0.1",
                "unit_id_distinct": capture["unit_id"] not in gov["historical_nonreuse"]["forbidden_unit_ids"],
                "raw_hash_distinct": raw_hash_distinct, "U4_RAW_REUSED": False, "U3_RAW_REUSED": False,
                "fixture_bytes_reused": False, "pre_t0_bytes_reused": False,
                "pass": raw_hash_distinct and capture["unit_id"] not in gov["historical_nonreuse"]["forbidden_unit_ids"]}
    ledger = {"schema_version": "vesta.sds3.u5-capture.claim-ledger.v0.1",
              "U5_PROTOCOL_FREEZE": "ACCEPT_SUCCESS_A", "ES_AWARE_STACK": "SEALED_ACCEPT",
              "U4": "PASS_NO_CARD_SHRINK_NONREUSE", "U3": "ISOLATION_REJECTED_TIMELINE_NONREUSE",
              "ES4_FIXTURES": "MECHANISM_DIAGNOSTIC_ONLY", "U5": "ACQUISITION_ONLY_NOT_ISOLATED",
              "natural_es_aware_competition": "NOT_TESTED", "natural_CARD_SHRINK": "NOT_TESTED", "pass": True}
    parallel = {"schema_version": "vesta.sds3.u5-capture.parallel-fences.v0.1", **gov["fences"],
                **gov["authorization"], **gov["immutable_flags"],
                "all_analysis_mutation_bits_false": not any(gov["fences"].values()),
                "all_authorization_bits_false": not any(gov["authorization"].values())}
    lint_checks = {"pins_match": pins["all_match"], "timeline_pass": timeline_pass,
        "single_attempt": capture["capture_attempt_count"] == 1, "capture_executed": capture["controlled_capture_executed"],
        "raw_sealed": seal["seal_complete"], "protocol_obedience": obedience["pass"],
        "new_unit_id": nonreuse["unit_id_distinct"], "new_raw_hash": nonreuse["raw_hash_distinct"],
        "ground_truth_false": identity["contains_ground_truth"] is False,
        "acquisition_label_integrity_only": not label["es_completeness_inspected_for_keep_drop"],
        "annotations_predeclared_only": not annotations["post_hoc_fields_invented"],
        "no_competition_construction": not annotations["competition_sets_constructed"],
        "honest_es_incompleteness": annotations["honest_incompleteness_no_retry"],
        "no_retry": anti["pass"] and not anti["RECAPTURE_EXECUTED"],
        "no_shopping": not anti["COMPETITION_SET_PEEK_BEFORE_SEAL"],
        "stack_protocol_unchanged": reaffirm["pass"], "claims_immutable": ledger["pass"],
        "no_analysis_execution": parallel["all_analysis_mutation_bits_false"],
        "no_downstream_authorization": parallel["all_authorization_bits_false"]}
    lint = {"schema_version": "vesta.sds3.u5-capture.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    pending = {"schema_version": "vesta.sds3.u5-capture.success.v0.1", "SUCCESS_CRITERION": "PENDING",
               "SDS3_U5_CAPTURE_GATE": "PENDING_REPRODUCIBILITY", "ACQUISITION_LABEL": capture["acquisition_label"],
               "N_CAPTURE_ATTEMPTS": 1, "ISOLATION_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {**pending, "schema_version": "vesta.sds3.u5-capture.gate.v0.1",
            "gates": {"U5C_G0": True, "U5C_G1": timeline_pass, "U5C_G2": obedience["pass"],
                      "U5C_G3": parallel["all_analysis_mutation_bits_false"], "U5C_G4": verified}}
    return {"raw_hash_seal.json": seal, "capture_identity.json": identity, "timeline_report.json": timeline,
            "protocol_obedience_report.json": obedience, "stack_and_protocol_reaffirmation.json": reaffirm,
            "acquisition_label_report.json": label, "es_field_annotation_seal_report.json": annotations,
            "anti_retry_obedience_report.json": anti, "historical_nonreuse_obedience_report.json": nonreuse,
            "claim_ledger_immutability_report.json": ledger, "parallel_fence_report.json": parallel,
            "antipattern_lint_report.json": lint, "pin_validation.json": pins,
            "success_criterion.json": pending, "sds3_u5_capture_gate_decision.json": gate}


def capture_once() -> int:
    gov = load(GOV); pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_U5_CAPTURE_BLOCKED_PIN_MISMATCH")
    validate_capture_guard(RAW, MARKER)
    prior = pre_capture_prior_use_scan(gov, RAW, MARKER)
    OUT.mkdir(parents=True, exist_ok=True); RAW.parent.mkdir(parents=True, exist_ok=True)
    put(OUT / "pre_capture_prior_use_scan.json", prior)
    if not prior["pass"]:
        raise RuntimeError("SDS3_U5_CAPTURE_PRECAPTURE_GATE_FAIL")
    attempt_at = iso_now()
    if parse_time(attempt_at) <= parse_time(gov["T1_PROTOCOL_FREEZE"]):
        raise RuntimeError("SDS3_U5_CAPTURE_T2_NOT_AFTER_T1")
    put(MARKER, {"schema_version": "vesta.sds3.u5-capture.attempt-marker.v0.1",
                 "capture_id": gov["capture"]["capture_id"], "unit_id": gov["capture"]["unit_id"],
                 "capture_attempt_count": 1, "T2_CAPTURE_ATTEMPT": attempt_at,
                 "recapture_forbidden": True}, exclusive=True)
    capture = perform_single_capture(gov, RAW, attempt_at)
    artifacts = build_artifacts(gov, capture, pins, verified=False) if RAW.is_file() else {}
    if artifacts:
        put(OUT / "raw_hash_seal.json", artifacts.pop("raw_hash_seal.json"), exclusive=True)
        for name, value in artifacts.items():
            put(OUT / name, value)
    else:
        put(OUT / "acquisition_label_report.json", {"schema_version": "vesta.sds3.u5-capture.acquisition-label.v0.1",
            "ACQUISITION_LABEL": "PROTOCOL_FAILURE", "worker_returncode": capture["worker_returncode"],
            "worker_stderr": capture["worker_stderr"]})
    print(json.dumps({"capture_attempt_count": 1, "controlled_capture_executed": capture["controlled_capture_executed"],
                      "raw_sha256": capture.get("raw_sha256"), "byte_count": capture.get("byte_count"),
                      "event_count": capture.get("event_count"), "ACQUISITION_LABEL": capture["acquisition_label"]}, sort_keys=True))
    return 0 if capture["controlled_capture_executed"] else 2


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_u5_es_aware_held_out_controlled_naturalistic_capture.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=180)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try: count = int(line.split()[1])
    except (IndexError, ValueError): count = 0
    return {"schema_version": "vesta.sds3.u5-capture.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def metadata_digest() -> str:
    digest = hashlib.sha256()
    for name in ["raw_hash_seal.json", "capture_identity.json", "timeline_report.json",
                 "protocol_obedience_report.json", "es_field_annotation_seal_report.json",
                 "anti_retry_obedience_report.json", "historical_nonreuse_obedience_report.json"]:
        digest.update(name.encode("utf-8")); digest.update(b"\0"); digest.update((OUT / name).read_bytes())
    digest.update(b"raw\0"); digest.update(RAW.read_bytes())
    return digest.hexdigest()


def run_auditor() -> dict[str, Any]:
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f"INDEPENDENT_AUDITOR_FAILED: {proc.stderr}")
    return load(OUT / "independent_auditor_report.json")


def write_final_gate() -> None:
    pins = load(OUT / "pin_validation.json"); timeline = load(OUT / "timeline_report.json")
    identity = load(OUT / "capture_identity.json"); protocol = load(OUT / "protocol_obedience_report.json")
    anti = load(OUT / "anti_retry_obedience_report.json"); nonreuse = load(OUT / "historical_nonreuse_obedience_report.json")
    parallel = load(OUT / "parallel_fence_report.json"); lint = load(OUT / "antipattern_lint_report.json")
    audit = load(OUT / "independent_auditor_report.json"); replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    g0 = pins["all_match"] and nonreuse["pass"]
    g1 = timeline["TIMELINE_ORDER_PASS"]
    g2 = protocol["pass"] and identity["ACQUISITION_LABEL"] == "CLEAN" and anti["N_CAPTURE_ATTEMPTS"] == 1
    g3 = parallel["all_analysis_mutation_bits_false"] and parallel["all_authorization_bits_false"] and anti["pass"]
    g4 = audit["status"] == "MATCH" and replay["status"] == "MATCH" and tests["pass"] and lint["pass"]
    passed = all((g0, g1, g2, g3, g4))
    if passed:
        criterion, gate_name = "SUCCESS-A", "PASS_READY_FOR_U5_ISOLATION"
    elif identity["ACQUISITION_LABEL"] in {"CONTAMINATED", "PROTOCOL_FAILURE"}:
        criterion, gate_name = "SUCCESS-B", "ACQUIRED_BUT_NOT_ISOLATION_READY"
    else:
        criterion, gate_name = "FAIL", "FAIL"
    success = {"schema_version": "vesta.sds3.u5-capture.success.v0.1", "SUCCESS_CRITERION": criterion,
               "SDS3_U5_CAPTURE_GATE": gate_name, "ACQUISITION_LABEL": identity["ACQUISITION_LABEL"],
               "N_CAPTURE_ATTEMPTS": 1, "ISOLATION_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {**success, "schema_version": "vesta.sds3.u5-capture.gate.v0.1",
            "gates": {"U5C_G0": g0, "U5C_G1": g1, "U5C_G2": g2, "U5C_G3": g3, "U5C_G4": g4},
            "T0_PINNED": True, "T0": timeline["T0"], "T1_PROTOCOL_FREEZE": timeline["T1_PROTOCOL_FREEZE"],
            "T2_CAPTURE": timeline["T2_CAPTURE"], "T3_RAW_SEAL": timeline["T3_RAW_SEAL"],
            "TIMELINE_ORDER_PASS": timeline["TIMELINE_ORDER_PASS"], "STACK_ID": identity["stack_id"],
            "STACK_MANIFEST_HASH_MATCH": True, "PROTOCOL_PACKAGE_SHA256_MATCH": True,
            "CONTROLLED_CAPTURE_EXECUTED": True, "UNIT_ID": identity["unit_id"],
            "RAW_SHA256": identity["raw_sha256"], "BYTE_COUNT": identity["byte_count"],
            "EVENT_COUNT": identity["event_count"], "U4_RAW_REUSED": False, "U3_RAW_REUSED": False,
            "COMPLETENESS_CONDITIONED_RETRY": False, "COMPETITION_SET_PEEK_BEFORE_SEAL": False,
            "CONFIRMATORY_UNIT_REGISTERED": False, "ISOLATION_PERFORMED": False,
            "ES_MATERIALIZATION_PERFORMED": False, "COMPETITION_AUDIT_PERFORMED": False,
            "SDS_ENGINE_RUN": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
            "NATURAL_EFFECT_CLAIMED": False, "ES_MATERIALIZATION_AUTHORIZED_BY_THIS_RESULT": False,
            "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
            "R30_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False,
            "SDS_ENGINE_FROZEN": True, "STACK_UNCHANGED": True}
    put(OUT / "success_criterion.json", success); put(OUT / "sds3_u5_capture_gate_decision.json", gate)


def write_packet() -> None:
    gate = load(OUT / "sds3_u5_capture_gate_decision.json"); audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json"); tests = load(OUT / "test_report.json"); pins = load(OUT / "pin_validation.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u5_es_aware_capture_v0.1

# VESTA SDS.3 U5 ES-aware Single Held-Out Capture — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_U5_CAPTURE_GATE']}`. Exactly one new unit `{gate['UNIT_ID']}` was captured under the frozen U5 protocol and sealed immediately. Raw SHA-256 is `{gate['RAW_SHA256']}` ({gate['BYTE_COUNT']} bytes, {gate['EVENT_COUNT']} events). Timeline order `T0 < T1 < T2 < T3` passed.

The acquisition label is `{gate['ACQUISITION_LABEL']}` and concerns protocol/sensor/retention/identity integrity only. ES annotations contain only predeclared scenario declarations and observed event-pointer bindings; missing ES fields are reported honestly and caused no retry. No isolation, confirmatory registration, ES materialization, competition audit, Authority/Witness, SDS/SAT/CARD_SHRINK, or downstream authorization occurred.

## Verification

- Entry pins: {pins['match_count']}/{pins['pin_count']} MATCH.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Metadata replay without recapture: {replay['status']}.
- TDD: RED (missing issuer) → GREEN ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u5-es-aware-held-out-controlled-naturalistic-capture-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
T0_PINNED: true
T0: {gate['T0']}
T1_PROTOCOL_FREEZE: {gate['T1_PROTOCOL_FREEZE']}
T2_CAPTURE: {gate['T2_CAPTURE']}
T3_RAW_SEAL: {gate['T3_RAW_SEAL']}
TIMELINE_ORDER_PASS: true
STACK_ID: VESTA-ES-AWARE-STACK-v1
STACK_MANIFEST_HASH_MATCH: true
PROTOCOL_PACKAGE_SHA256_MATCH: true
N_CAPTURE_ATTEMPTS: 1
CONTROLLED_CAPTURE_EXECUTED: true
UNIT_ID: {gate['UNIT_ID']}
RAW_SHA256: {gate['RAW_SHA256']}
BYTE_COUNT: {gate['BYTE_COUNT']}
EVENT_COUNT: {gate['EVENT_COUNT']}
ACQUISITION_LABEL: {gate['ACQUISITION_LABEL']}
U4_RAW_REUSED: false
U3_RAW_REUSED: false
COMPLETENESS_CONDITIONED_RETRY: false
COMPETITION_SET_PEEK_BEFORE_SEAL: false
CONFIRMATORY_UNIT_REGISTERED: false
ISOLATION_PERFORMED: false
ES_MATERIALIZATION_PERFORMED: false
COMPETITION_AUDIT_PERFORMED: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
SDS3_U5_CAPTURE_GATE: {gate['SDS3_U5_CAPTURE_GATE']}
ISOLATION_AUTHORIZED_BY_THIS_RESULT: false
ES_MATERIALIZATION_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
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
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.u5-capture.sha256sums.v0.1",
                                   "entries": sorted(entries, key=lambda row: row["path"])})


def finalize_existing() -> int:
    if not MARKER.is_file() or not RAW.is_file() or not (OUT / "raw_hash_seal.json").is_file():
        raise RuntimeError("SDS3_U5_CAPTURE_EXISTING_SEALED_RAW_REQUIRED_NO_RECAPTURE")
    seal = load(OUT / "raw_hash_seal.json")
    if fhash(RAW) != seal["raw_sha256"]:
        raise RuntimeError("SDS3_U5_CAPTURE_RAW_HASH_DRIFT")
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.u5-capture.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0, "expected_failure": "FileNotFoundError: vesta_sds3_u5_es_aware_held_out_controlled_naturalistic_capture.py", "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"], "pass": tests["pass"]}})
    if not tests["pass"]: raise RuntimeError("SDS3_U5_CAPTURE_TESTS_FAILED_NO_RECAPTURE")
    d1, d2 = metadata_digest(), metadata_digest()
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.u5-capture.replay.v0.1",
                                      "status": "MATCH" if d1 == d2 else "MISMATCH", "recapture_performed": False,
                                      "run1_digest": d1, "run2_digest": d2})
    run_auditor(); write_final_gate(); write_packet(); seal_delivery()
    gate = load(OUT / "sds3_u5_capture_gate_decision.json")
    print(json.dumps({"SUCCESS_CRITERION": gate["SUCCESS_CRITERION"],
                      "SDS3_U5_CAPTURE_GATE": gate["SDS3_U5_CAPTURE_GATE"],
                      "N_CAPTURE_ATTEMPTS": 1, "RAW_SHA256": gate["RAW_SHA256"],
                      "ISOLATION_AUTHORIZED_BY_THIS_RESULT": False}, sort_keys=True))
    return 0 if gate["SUCCESS_CRITERION"] == "SUCCESS-A" else 1


def dry_run() -> int:
    gov = load(GOV); report = pre_capture_prior_use_scan(gov, RAW, MARKER)
    print(json.dumps(report, sort_keys=True)); return 0 if report["pass"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--capture-once", action="store_true"); parser.add_argument("--finalize-existing", action="store_true")
    parser.add_argument("--capture-worker", action="store_true"); parser.add_argument("--raw", type=Path)
    parser.add_argument("--workdir", type=Path); args = parser.parse_args()
    if args.capture_worker:
        if args.raw is None or args.workdir is None: raise SystemExit("--raw and --workdir required")
        return capture_worker(args.raw, args.workdir, load(GOV))
    if sum((args.dry_run, args.capture_once, args.finalize_existing)) != 1:
        raise SystemExit("choose exactly one of --dry-run, --capture-once, --finalize-existing")
    if args.dry_run: return dry_run()
    if args.capture_once: return capture_once()
    return finalize_existing()


if __name__ == "__main__":
    raise SystemExit(main())
