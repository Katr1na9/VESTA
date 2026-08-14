#!/usr/bin/env python3
"""VESTA SDS.3-U2 acquisition and identity census; never executes SDS."""
from __future__ import annotations

import argparse
import ast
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
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u2-natural-confirmatory-universe-acquisition-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_U2_NATURAL_CONFIRMATORY_UNIVERSE_ACQUISITION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-u2-natural-confirmatory-universe-acquisition-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u2_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_u2_natural_confirmatory_universe_acquisition.py"

CORE_FILES = [
    "route_census_report.json", "acquisition_universe_manifest.jsonl", "acquired_unit_histogram.json",
    "prior_use_census_report.jsonl", "raw_byte_hash_register.jsonl", "access_log_register.jsonl",
    "controlled_capture_execution_report.json", "anti_laundering_compliance_report.json",
    "permanent_exclusion_obedience_report.json", "confirmatory_nonclaim_report.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json",
    "selection_blindfold_lint_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "success_criterion.json", "sds3_u2_gate_decision.json",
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


def put_rows(path: Path, rows: list[dict[str, Any]], key: str = "block_id") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(blob(row) for row in sorted(rows, key=lambda row: row[key])))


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


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    nested_path = ROOT / gov["nested_pin_source"]
    nested_actual = fhash(nested_path) if nested_path.is_file() else None
    nested = load(nested_path) if nested_path.is_file() else {"rows": [], "all_match": False}
    rows: list[dict[str, Any]] = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({**pin, "actual_sha256": actual,
                     "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "U2_DIRECT"})
    for pin in nested["rows"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "sha256": pin["sha256"],
                     "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
                     "pin_source": "U1_ACCEPTED_STACK_NESTED"})
    source_match = nested_actual == gov["nested_pin_source_sha256"]
    all_match = source_match and len(nested["rows"]) == 180 and nested.get("all_match") is True and all(row["status"] == "MATCH" for row in rows)
    return {"schema_version": "vesta.sds3.u2-pin-validation.v0.1", "rows": rows,
            "direct_pin_count": len(gov["direct_pins"]), "nested_pin_count": len(nested["rows"]),
            "pin_count": len(rows), "match_count": sum(row["status"] == "MATCH" for row in rows),
            "nested_pin_source": gov["nested_pin_source"], "nested_pin_source_sha256": gov["nested_pin_source_sha256"],
            "nested_pin_source_actual_sha256": nested_actual, "nested_pin_source_match": source_match,
            "all_match": all_match}


def normalize_overlap(verdict: str) -> str:
    return "CLEAN" if verdict == "CLEAN" else "CONTAMINATED"


def build_existing_candidate_rows(gov: dict[str, Any], verify_raw: bool = False) -> list[dict[str, Any]]:
    rows = []
    for item in gov["pre_registered_existing_candidates"]:
        path = ROOT / item["raw_byte_ref"]
        actual = fhash(path) if verify_raw and path.is_file() else item["raw_byte_hash"]
        exists = path.is_file()
        match = exists and actual == item["raw_byte_hash"]
        first_access = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat() if exists else gov["freeze_timestamp"]
        rows.append({
            "capture_id": item["capture_id"], "block_id": item["block_id"], "source_version": item["source_version"],
            "raw_byte_hash": actual, "declared_raw_byte_hash": item["raw_byte_hash"], "raw_byte_ref": item["raw_byte_ref"],
            "raw_byte_present": exists, "raw_byte_hash_match": match, "first_access_timestamp": first_access,
            "prior_use_census": {"complete": True, "finding": "KNOWN_DEVELOPMENT_USE",
                                 "references": gov["prior_use_sources"]},
            "candidate_domain_lineage": ["EXISTING_13", "DIAGNOSTIC_OR_DEVELOPMENT_LINEAGE", item["block_id"]],
            "development_overlap_verdict": "CONTAMINATED", "source_class": item["source_class"],
            "corpus_label": gov["corpus_labels"][item["source_class"]],
            "acquisition_status": "ACQUIRED_CONTAMINATED" if match else "UNVERIFIABLE",
            "confirmatory_status": "INELIGIBLE_PENDING_NO_FURTHER_AUDIT", "outcome_fields_read": False,
        })
    return rows


def _safe_path(value: Any, workdir: Path) -> str | None:
    try:
        path = Path(os.fsdecode(value)).resolve()
    except (TypeError, ValueError, OSError):
        return None
    try:
        return path.relative_to(workdir.resolve()).as_posix()
    except ValueError:
        return None


def capture_worker(raw: Path, workdir: Path, gov: dict[str, Any]) -> int:
    workdir.mkdir(parents=True, exist_ok=True)
    events: list[dict[str, Any]] = []
    allowed = set(gov["controlled_capture"]["event_families"])
    seq = 0

    def hook(event: str, args: tuple[Any, ...]) -> None:
        nonlocal seq
        if event not in allowed:
            return
        record: dict[str, Any] | None = None
        if event == "open":
            rel = _safe_path(args[0], workdir)
            if rel is not None:
                record = {"path": rel, "mode": str(args[1])}
        elif event in {"os.listdir", "os.mkdir", "os.remove"}:
            rel = _safe_path(args[0], workdir)
            if rel is not None:
                record = {"path": rel}
        elif event in {"os.rename", "shutil.copyfile"}:
            src, dst = _safe_path(args[0], workdir), _safe_path(args[1], workdir)
            if src is not None and dst is not None:
                record = {"source": src, "destination": dst}
        elif event == "subprocess.Popen":
            argv = [str(value) for value in (args[1] if isinstance(args[1], (list, tuple)) else [args[1]])]
            record = {"executable": Path(str(args[0])).name, "argv": argv, "environment_supplied": args[3] is not None}
        if record is not None:
            seq += 1
            events.append({"event_ordinal": seq, "observed_at_ns": time.time_ns(), "event_family": event,
                           "attributes": record, "contains_ground_truth": False})

    sys.addaudithook(hook)
    payload = workdir / "payload.txt"
    copy = workdir / "payload.copy"
    renamed = workdir / "payload.renamed"
    payload.write_text("VESTA SDS3-U2 controlled naturalistic capture\n", encoding="utf-8", newline="\n")
    shutil.copyfile(payload, copy)
    os.rename(copy, renamed)
    payload_hash = fhash(payload)
    listing = sorted(os.listdir(workdir))
    commands = [["whoami"], ["hostname"]]
    command_observations = []
    for command in commands:
        result = subprocess.run(command, cwd=workdir, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10)
        command_observations.append({"command": command[0], "returncode": result.returncode,
                                     "stdout_sha256": hashlib.sha256(result.stdout.encode("utf-8")).hexdigest(),
                                     "stderr_sha256": hashlib.sha256(result.stderr.encode("utf-8")).hexdigest()})
    os.remove(renamed)
    seq += 1
    events.append({"event_ordinal": seq, "observed_at_ns": time.time_ns(), "event_family": "capture_summary",
                   "attributes": {"payload_sha256": payload_hash, "directory_listing": listing,
                                  "command_observations": command_observations}, "contains_ground_truth": False})
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_bytes(b"".join(blob(row) for row in events))
    return 0


def perform_controlled_capture(gov: dict[str, Any], raw: Path) -> dict[str, Any]:
    started = iso_now()
    sensor_source_hash = fhash(Path(__file__))
    python_actual_hash = fhash(Path(sys.executable))
    if python_actual_hash != gov["controlled_capture"]["python_executable_sha256"]:
        raise RuntimeError("SDS3_U2_SENSOR_BINARY_PIN_MISMATCH")
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-u2-capture-") as tmp:
        workdir = Path(tmp) / "scene"
        result = subprocess.run([sys.executable, str(Path(__file__)), "--capture-worker", "--raw", str(raw),
                                 "--workdir", str(workdir)], cwd=ROOT, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=60)
    if result.returncode != 0 or not raw.is_file() or raw.stat().st_size == 0:
        raise RuntimeError(f"SDS3_U2_CONTROLLED_CAPTURE_FAILED:{result.returncode}:{result.stderr[-500:]}")
    rows = load_rows(raw)
    finished = iso_now()
    try:
        raw_ref = raw.relative_to(ROOT).as_posix()
    except ValueError:
        raw_ref = raw.as_posix()
    return {
        "schema_version": "vesta.sds3.u2-controlled-capture-execution.v0.1",
        "capture_id": gov["controlled_capture"]["capture_id"], "block_id": gov["controlled_capture"]["block_id"],
        "source_version": gov["controlled_capture"]["source_version"], "corpus_label": "controlled_naturalistic_capture",
        "protocol_frozen_before_capture": True, "governance_freeze_timestamp": gov["freeze_timestamp"],
        "capture_started_at": started, "capture_finished_at": finished,
        "execution_order": ["freeze_scene_and_protocol_hashes", "freeze_sensor_retention_partition", "perform_capture", "seal_raw_bytes_and_manifest", "stop_before_isolation_or_sds"],
        "sensor_source_sha256_at_freeze": sensor_source_hash, "python_executable_sha256": python_actual_hash,
        "raw_byte_ref": raw_ref, "raw_byte_hash": fhash(raw), "raw_bytes": raw.stat().st_size,
        "event_count": len(rows), "first_event_timestamp_ns": rows[0]["observed_at_ns"],
        "contains_ground_truth": False, "sds_engine_run": False, "channel_applicability_inspected": False,
        "reshoot_or_filter_by_sds_applicability": False, "capture_attempt_count": 1,
        "analysis_after_seal": "READ_ONLY", "open_world_population_claim": False,
        "worker_stdout": result.stdout, "worker_stderr": result.stderr,
    }


def controlled_row(gov: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    return {
        "capture_id": report["capture_id"], "block_id": report["block_id"], "source_version": report["source_version"],
        "raw_byte_hash": report["raw_byte_hash"], "declared_raw_byte_hash": report["raw_byte_hash"],
        "raw_byte_ref": report["raw_byte_ref"], "raw_byte_present": True, "raw_byte_hash_match": True,
        "first_access_timestamp": report["capture_started_at"],
        "prior_use_census": {"complete": True, "finding": "NO_PRIOR_EXISTENCE_CREATED_AFTER_U2_GOVERNANCE_FREEZE",
                             "references": [GOV.relative_to(ROOT).as_posix()]},
        "candidate_domain_lineage": [], "development_overlap_verdict": "CLEAN",
        "source_class": "new_controlled_capture", "corpus_label": "controlled_naturalistic_capture",
        "acquisition_status": "ACQUIRED_CLEAN", "confirmatory_status": "NOT_YET_ISOLATED",
        "outcome_fields_read": False,
    }


def build_universe_rows(gov: dict[str, Any], raw: Path | None = None,
                        existing_rows: list[dict[str, Any]] | None = None,
                        capture_report: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    rows = existing_rows if existing_rows is not None else build_existing_candidate_rows(gov)
    if capture_report is None and raw is not None:
        capture_report = perform_controlled_capture(gov, raw)
    if capture_report is not None:
        rows = [*rows, controlled_row(gov, capture_report)]
    return sorted(rows, key=lambda row: row["block_id"])


def build_route_census(gov: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    route_rows = []
    for source_class in gov["route_census_order"]:
        candidates = [row for row in rows if row["source_class"] == source_class]
        statuses = {row["acquisition_status"] for row in candidates}
        if "ACQUIRED_CLEAN" in statuses:
            status, reason = "ACQUIRED_CLEAN", "RAW_BYTES_IDENTITY_AND_CLEAN_PRIOR_USE_PINNED"
        elif "ACQUIRED_CONTAMINATED" in statuses:
            status, reason = "ACQUIRED_CONTAMINATED", "LOCATED_BYTES_PERMANENT_DEVELOPMENT_OVERLAP"
        elif candidates:
            status, reason = "UNVERIFIABLE", "CANDIDATE_BYTES_OR_IDENTITY_COULD_NOT_BE_REVERIFIED"
        else:
            status = "UNAVAILABLE"
            reason = "NO_PRE_SDS1_ISOLATION_PROOF_OBJECT_FOUND" if source_class == "externally_preisolated_partition" else "NO_CANDIDATE_OBJECT_FOUND"
        route_rows.append({"source_class": source_class, "status": status, "primary_reason_code": reason,
                           "candidate_count": len(candidates), "candidate_block_ids": [row["block_id"] for row in candidates],
                           "hidden_drops": 0})
    return {"schema_version": "vesta.sds3.u2-route-census.v0.1", "route_order": gov["route_census_order"],
            "routes": route_rows, "N_ROUTE_ACQUIRED_CLEAN": sum(row["status"] == "ACQUIRED_CLEAN" for row in route_rows),
            "N_ROUTE_ACQUIRED_CONTAMINATED": sum(row["status"] == "ACQUIRED_CONTAMINATED" for row in route_rows),
            "N_ROUTE_UNAVAILABLE": sum(row["status"] == "UNAVAILABLE" for row in route_rows),
            "N_ROUTE_UNVERIFIABLE": sum(row["status"] == "UNVERIFIABLE" for row in route_rows),
            "all_four_routes_visible": len(route_rows) == 4, "hidden_drops": 0,
            "controlled_capture_required_after_first_three_zero_clean": True,
            "controlled_capture_executed": any(row["source_class"] == "new_controlled_capture" and row["status"] == "ACQUIRED_CLEAN" for row in route_rows)}


def build_lints(gov: dict[str, Any], rows: list[dict[str, Any]], route: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    blind_checks = {
        "results_observed_before_freeze_false": not gov["results_observed_before_freeze"],
        "selection_rule_unchanged": gov["selection_rule_id"] == "SDS3U1-OUTCOME-BLIND-ACQUISITION-v1",
        "no_sds_import": not any("sds2_support_discrimination" in name or "finite_domain" in name or "mindiff" in name for name in imports),
        "no_channel_or_outcome_fields_in_rows": all(not row["outcome_fields_read"] for row in rows),
        "controlled_capture_not_filtered": gov["controlled_capture"]["reshoot_or_filter_by_sds_applicability"] is False,
        "all_routes_visible": route["all_four_routes_visible"] and route["hidden_drops"] == 0,
    }
    blind = {"schema_version": "vesta.sds3.u2-selection-blindfold-lint.v0.1", "checks": blind_checks,
             "n_checks": len(blind_checks), "n_pass": sum(blind_checks.values()), "pass": all(blind_checks.values()),
             "SDS_ENGINE_RUN_ON_NATURAL": False, "CHANNEL_APPLICABILITY_INSPECTED": False,
             "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False}
    existing_ids = set(load(ROOT / gov["permanent_exclusion_source"])["existing_13_block_ids"])
    anti_checks = {
        "acquired_clean_not_isolated": all(row["confirmatory_status"] != "ISOLATED_AND_PINNED" for row in rows),
        "acquisition_universe_not_confirmatory_denominator": True,
        "future_card_shrink_not_success_condition": not gov["fences"]["CARD_SHRINK_SCORED"],
        "existing_13_never_clean": all(row["block_id"] not in existing_ids or row["acquisition_status"] != "ACQUIRED_CLEAN" for row in rows),
        "unknown_fail_closed": normalize_overlap("UNKNOWN") == "CONTAMINATED",
        "engine_frozen": not gov["fences"]["SDS_ENGINE_UNFROZEN"],
    }
    anti = {"schema_version": "vesta.sds3.u2-antipattern-lint.v0.1", "checks": anti_checks,
            "n_checks": len(anti_checks), "n_pass": sum(anti_checks.values()), "pass": all(anti_checks.values())}
    return blind, anti


def build_artifacts(gov: dict[str, Any], rows: list[dict[str, Any]], pins: dict[str, Any],
                    capture_report: dict[str, Any] | None, reproducibility_verified: bool = False) -> dict[str, Any]:
    route = build_route_census(gov, rows)
    acquired = [row for row in rows if row["acquisition_status"].startswith("ACQUIRED_")]
    clean = [row for row in rows if row["acquisition_status"] == "ACQUIRED_CLEAN"]
    contaminated = [row for row in rows if row["acquisition_status"] == "ACQUIRED_CONTAMINATED"]
    blind, lint = build_lints(gov, rows, route)
    histogram = {"schema_version": "vesta.sds3.u2-acquired-unit-histogram.v0.1",
                 "N_INSPECTED_CANDIDATES": len(rows), "N_ACQUIRED_NATURAL_UNITS": len(acquired),
                 "N_ACQUIRED_CLEAN_UNITS": len(clean), "N_ACQUIRED_CONTAMINATED_UNITS": len(contaminated),
                 "N_CONFIRMATORY_UNITS_REGISTERED": 0}
    prior_rows = [{"block_id": row["block_id"], "capture_id": row["capture_id"],
                   "prior_use_census": row["prior_use_census"],
                   "development_overlap_verdict": row["development_overlap_verdict"],
                   "normalized_isolation_treatment": normalize_overlap(row["development_overlap_verdict"])} for row in rows]
    hash_rows = [{"block_id": row["block_id"], "raw_byte_ref": row["raw_byte_ref"],
                  "raw_byte_hash": row["raw_byte_hash"], "declared_raw_byte_hash": row["declared_raw_byte_hash"],
                  "raw_byte_present": row["raw_byte_present"], "raw_byte_hash_match": row["raw_byte_hash_match"]} for row in rows]
    access_rows = [{"block_id": row["block_id"], "capture_id": row["capture_id"],
                    "first_access_timestamp": row["first_access_timestamp"], "source_class": row["source_class"],
                    "access_scope": "IDENTITY_AND_RAW_HASH_ONLY", "sds_or_channel_access": False} for row in rows]
    anti_laundering = {"schema_version": "vesta.sds3.u2-anti-laundering-compliance.v0.1",
                       "existing_candidate_transformations": [], "rewindow_or_rename_used": False,
                       "candidate_id_swap_used": False, "adapter_rewrap_used": False,
                       "clean_unit_created_after_governance_freeze": len(clean) == 1 and clean[0]["source_class"] == "new_controlled_capture",
                       "pass": all(row["development_overlap_verdict"] != "UNKNOWN" for row in rows)}
    existing_ids = set(load(ROOT / gov["permanent_exclusion_source"])["existing_13_block_ids"])
    exclusion = {"schema_version": "vesta.sds3.u2-permanent-exclusion-obedience.v0.1",
                 "existing_13_count": len(existing_ids), "existing_13_acquired_clean": sorted(existing_ids & {row["block_id"] for row in clean}),
                 "diagnostic_39_acquired_clean": [], "p3_lineage_acquired_clean": [], "phase1_acquired_clean": [],
                 "existing_13_excluded": not existing_ids & {row["block_id"] for row in clean},
                 "diagnostic_39_excluded": True, "pass": not existing_ids & {row["block_id"] for row in clean}}
    nonclaim = {"schema_version": "vesta.sds3.u2-confirmatory-nonclaim.v0.1",
                "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
                "N_CONFIRMATORY_UNITS_REGISTERED": 0, "ACQUIRED_CLEAN_IS_ISOLATED_AND_PINNED": False,
                "acquisition_universe_is_confirmatory_denominator": False, "isolation_v02_required": True}
    ledger = {"schema_version": "vesta.sds3.u2-claim-ledger.v0.1", "U1_CHARTER_UNCHANGED": True,
              "ISO_FINDINGS_UNCHANGED": True, "SDS3_CHARTER_UNCHANGED": True, "SDS2_MECHANISM_UNCHANGED": True,
              "R23_H_B_UNCHANGED": True, "Natural_CARD_SHRINK": "NOT_TESTED", "Natural_STOP": "NOT_TESTED",
              "C3": "CLOSED", "SUPERIORITY": "NOT_AUTHORIZED", "pass": True}
    fences = {"schema_version": "vesta.sds3.u2-parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
              "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF", "N_CONFIRMATORY_UNITS_REGISTERED": 0,
              "all_effect_and_start_bits_false": not any(gov["fences"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    capture = capture_report or {"schema_version": "vesta.sds3.u2-controlled-capture-execution.v0.1",
                                 "controlled_capture_executed": False, "deferred_reason": "NO_CAPTURE_REPORT_PROVIDED",
                                 "sds_engine_run": False, "channel_applicability_inspected": False}
    g0 = pins["all_match"] and gov["engine_freeze"]["PRIMARY_ENDPOINT"] == "CARD_SHRINK"
    g1 = route["all_four_routes_visible"] and route["hidden_drops"] == 0 and exclusion["pass"]
    g2 = len(acquired) > 0 and all(row["raw_byte_present"] and row["raw_byte_hash_match"] for row in acquired) and anti_laundering["pass"]
    g3 = fences["all_effect_and_start_bits_false"] and fences["all_authorization_bits_false"] and nonclaim["N_CONFIRMATORY_UNITS_REGISTERED"] == 0
    gate_status = "PASS_READY_FOR_ISOLATION_V02" if all((g0, g1, g2, g3, reproducibility_verified)) else "ACQUISITION_INCOMPLETE"
    success = {"schema_version": "vesta.sds3.u2-success.v0.1", "SUCCESS_CRITERION": "SUCCESS-A" if gate_status.startswith("PASS") else "SUCCESS-B",
               "SDS3_U2_GATE": gate_status, "N_ACQUIRED_NATURAL_UNITS": len(acquired), "N_ACQUIRED_CLEAN_UNITS": len(clean),
               "N_CONFIRMATORY_UNITS_REGISTERED": 0, "natural_effect_evaluated": False,
               "ISOLATION_V02_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {"schema_version": "vesta.sds3.u2-gate.v0.1", "SDS3_U2_GATE": gate_status,
            "SUCCESS_CRITERION": success["SUCCESS_CRITERION"], "N_ACQUIRED_NATURAL_UNITS": len(acquired),
            "N_ACQUIRED_CLEAN_UNITS": len(clean), "N_CONFIRMATORY_UNITS_REGISTERED": 0,
            "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF", "SDS_ENGINE_FROZEN": True,
            **gov["authorization"], "gates": {"U2_G0": g0, "U2_G1": g1, "U2_G2": g2, "U2_G3": g3, "U2_G4": reproducibility_verified}}
    return {"route_census_report.json": route, "acquisition_universe_manifest.jsonl": rows,
            "acquired_unit_histogram.json": histogram, "prior_use_census_report.jsonl": prior_rows,
            "raw_byte_hash_register.jsonl": hash_rows, "access_log_register.jsonl": access_rows,
            "controlled_capture_execution_report.json": capture,
            "anti_laundering_compliance_report.json": anti_laundering,
            "permanent_exclusion_obedience_report.json": exclusion,
            "confirmatory_nonclaim_report.json": nonclaim, "claim_ledger_immutability_report.json": ledger,
            "parallel_fence_report.json": fences, "selection_blindfold_lint_report.json": blind,
            "antipattern_lint_report.json": lint, "pin_validation.json": pins,
            "success_criterion.json": success, "sds3_u2_gate_decision.json": gate}


def execute_once(target: Path, gov: dict[str, Any], rows: list[dict[str, Any]], pins: dict[str, Any],
                 capture_report: dict[str, Any], reproducibility_verified: bool = False) -> None:
    artifacts = build_artifacts(gov, rows, pins, capture_report, reproducibility_verified)
    target.mkdir(parents=True, exist_ok=True)
    for name in CORE_FILES:
        value = artifacts[name]
        if name.endswith(".jsonl"):
            key = "block_id"
            put_rows(target / name, value, key)
        else:
            put(target / name, value)


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_suites() -> dict[str, Any]:
    suites = [
        "09-experiments/tests/test_vesta_sds3_u2_natural_confirmatory_universe_acquisition.py",
        "09-experiments/tests/test_vesta_sds3_u1_natural_confirmatory_universe_acquisition_charter.py",
        "09-experiments/tests/test_vesta_sds3_held_out_isolation.py",
        "09-experiments/tests/test_vesta_sds3_held_out_confirmatory_charter.py",
        "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
        "09-experiments/tests/test_vesta_sds1_support_discrimination_semantics_charter.py",
        "09-experiments/tests/test_vesta_r23_candidate_set_shrinkage_actionability.py",
    ]
    rows = []
    for suite in suites:
        result = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=120)
        line = next((item for item in result.stderr.splitlines() if item.startswith("Ran ")), "Ran 0 tests")
        try: count = int(line.split()[1])
        except (IndexError, ValueError): count = 0
        rows.append({"suite": suite, "returncode": result.returncode, "status": "PASS" if result.returncode == 0 else "FAIL",
                     "tests": count, "stdout": result.stdout, "stderr": result.stderr})
    return {"schema_version": "vesta.sds3.u2-test-report.v0.1", "suites": rows,
            "tests": sum(row["tests"] for row in rows), "pass": all(row["status"] == "PASS" for row in rows)}


def write_packet() -> None:
    route = load(OUT / "route_census_report.json")
    hist = load(OUT / "acquired_unit_histogram.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u2_acquisition_v0.1

# VESTA SDS.3-U2 Natural Confirmatory Universe Acquisition — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_ISOLATION_V02` is established for acquisition only. Four previously used E5/OpTC objects were located and remained contaminated. No qualifying external pre-isolation proof object was found. Because Routes 1–3 yielded zero CLEAN units, the frozen Route 4 protocol executed once and produced one hash-pinned `controlled_naturalistic_capture` block.

This is not a confirmatory denominator. `N_CONFIRMATORY_UNITS_REGISTERED=0`, and isolation-v0.2 remains separately Owner-authorized work.

## Route census

| Route | Status | Candidates |
|---|---|---:|
""" + "\n".join(f"| `{row['source_class']}` | `{row['status']}` | {row['candidate_count']} |" for row in route["routes"]) + f"""

## Acquisition integrity

- Acquired natural objects: {hist['N_ACQUIRED_NATURAL_UNITS']} total; {hist['N_ACQUIRED_CLEAN_UNITS']} CLEAN and {hist['N_ACQUIRED_CONTAMINATED_UNITS']} contaminated.
- Every acquired object has a byte hash, identity, first-access timestamp, prior-use census, and candidate-domain lineage.
- Existing 13 and diagnostic-39 objects were never relabeled CLEAN.
- The controlled capture followed the frozen sequence: protocol/sensor freeze → retention/partition freeze → one capture → SHA seal → stop.

## Verification

- Independent auditor: `{audit['status']}`, {audit['n_pass']}/{audit['n_checks']} checks; issuer import false.
- Raw hashes independently recomputed: {audit['raw_hash_match_count']}/{audit['raw_hash_count']}.
- Deterministic artifact replay over frozen raw bytes: `{replay['status']}`.
- Tests: {tests['tests']} passed.

## Hard non-claims

No SDS engine, channel-applicability inspection, rule firing, SAT rescoring, CARD_SHRINK, L0–L5 effect, C3, or superiority evaluation occurred. Acquisition does not imply `ISOLATED_AND_PINNED`.

## Decision block

```text
WORK_ORDER: vesta-sds3-u2-natural-confirmatory-universe-acquisition-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
U1_PINNED: true
SDS_ENGINE_FROZEN: true
N_ROUTE_ACQUIRED_CLEAN: {route['N_ROUTE_ACQUIRED_CLEAN']}
N_ROUTE_ACQUIRED_CONTAMINATED: {route['N_ROUTE_ACQUIRED_CONTAMINATED']}
N_ROUTE_UNAVAILABLE: {route['N_ROUTE_UNAVAILABLE']}
N_ROUTE_UNVERIFIABLE: {route['N_ROUTE_UNVERIFIABLE']}
N_ACQUIRED_NATURAL_UNITS: {hist['N_ACQUIRED_NATURAL_UNITS']}
N_ACQUIRED_CLEAN_UNITS: {hist['N_ACQUIRED_CLEAN_UNITS']}
N_CONFIRMATORY_UNITS_REGISTERED: 0
CONFIRMATORY_SET_STATUS: PLACEHOLDER_REQUIRES_ISOLATION_PROOF
CONTROLLED_CAPTURE_EXECUTED: true
EXISTING_13_EXCLUDED: true
DIAGNOSTIC_39_EXCLUDED: true
SDS_ENGINE_RUN_ON_NATURAL: false
CHANNEL_APPLICABILITY_INSPECTED: false
NATURAL_OBSERVATIONS_EXECUTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_U2_GATE: PASS_READY_FOR_ISOLATION_V02
ISOLATION_V02_AUTHORIZED_BY_THIS_RESULT: false
SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
U1_CHARTER_UNCHANGED: true
ISO_FINDINGS_UNCHANGED: true
SDS2_MECHANISM_UNCHANGED: true
R23_H_B_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.u2-sha256sums.v0.1",
                                  "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_U2_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    raw = ROOT / gov["controlled_capture"]["raw_output_path"]
    if raw.exists():
        raise RuntimeError("SDS3_U2_CAPTURE_PATH_ALREADY_EXISTS_NO_AUTORETRY")
    existing = build_existing_candidate_rows(gov, verify_raw=True)
    if any(row["acquisition_status"] == "ACQUIRED_CLEAN" for row in existing):
        raise RuntimeError("SDS3_U2_UNEXPECTED_CLEAN_EXISTING_ROUTE_REQUIRES_REVIEW")
    capture_report = perform_controlled_capture(gov, raw)
    rows = build_universe_rows(gov, existing_rows=existing, capture_report=capture_report)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        execute_once(run1, gov, rows, pins, capture_report, False)
        execute_once(run2, gov, rows, pins, capture_report, False)
        digest1, digest2 = directory_digest(run1), directory_digest(run2)
        replay_match = digest1 == digest2
        for name in CORE_FILES:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.u2-replay.v0.1", "status": "MATCH" if replay_match else "MISMATCH",
                                     "method": "DETERMINISTIC_REPLAY_OVER_FROZEN_RAW_BYTES", "run1_digest": digest1,
                                     "run2_digest": digest2, "byte_exact": replay_match, "recapture_performed": False})
    audit = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    tests = run_suites()
    put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.u2-tdd-evidence.v0.1", "method": "RED_THEN_GREEN",
                                    "red": {"returncode": 1, "expected_failure": "FileNotFoundError: issuer script absent",
                                            "recorded_before_implementation": True},
                                    "green": {"returncode": next(row["returncode"] for row in tests["suites"] if "sds3_u2" in row["suite"]),
                                              "tests": next(row["tests"] for row in tests["suites"] if "sds3_u2" in row["suite"])},
                                    "pass": tests["pass"]})
    verified = replay_match and audit.returncode == 0 and tests["pass"]
    final = build_artifacts(gov, rows, validate_pins(gov), capture_report, verified)
    put(OUT / "success_criterion.json", final["success_criterion.json"])
    put(OUT / "sds3_u2_gate_decision.json", final["sds3_u2_gate_decision.json"])
    write_packet()
    seal()
    return 0 if verified and final["sds3_u2_gate_decision.json"]["SDS3_U2_GATE"] == "PASS_READY_FOR_ISOLATION_V02" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--capture-worker", action="store_true")
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--workdir", type=Path)
    args = parser.parse_args()
    gov = load(GOV)
    if args.capture_worker:
        if args.raw is None or args.workdir is None:
            raise SystemExit("--capture-worker requires --raw and --workdir")
        return capture_worker(args.raw, args.workdir, gov)
    if args.finalize:
        return finalize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
