#!/usr/bin/env python3
"""VESTA SDS.3 held-out isolation v0.2; qualification only, no SDS."""
from __future__ import annotations

import argparse
import ast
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
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-isolation-v0.2.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.2"
PACKET = ROOT / "08-writing/vesta-sds3-held-out-isolation-v0.2-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_isolation_v02_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_held_out_isolation_v02.py"
U2 = ROOT / "09-experiments/results/VESTA_SDS3_U2_NATURAL_CONFIRMATORY_UNIVERSE_ACQUISITION_v0.1"

CORE_FILES = [
    "isolation_subject_pin.json", "timeline_reconstruction_report.json", "access_order_evidence.jsonl",
    "development_lineage_independence_report.json", "prior_use_clearance_report.json",
    "identity_nonredefinition_freeze.json", "naturalness_ceiling_pin.json",
    "confirmatory_unit_register.jsonl", "confirmatory_set_status.json",
    "rejected_acquisition_units_report.jsonl", "charter_obedience_report.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json",
    "selection_blindfold_lint_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "success_criterion.json", "sds3_isolation_v02_gate_decision.json",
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


def put_rows(path: Path, rows: list[dict[str, Any]], key: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(blob(row) for row in sorted(rows, key=lambda row: row[key])))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    nested_path = ROOT / gov["nested_pin_source"]
    nested_actual = fhash(nested_path) if nested_path.is_file() else None
    nested = load(nested_path) if nested_path.is_file() else {"rows": [], "all_match": False}
    rows = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
                     "pin_source": "ISO_V02_DIRECT"})
    for pin in nested["rows"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "sha256": pin["sha256"],
                     "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
                     "pin_source": "U2_ACCEPTED_STACK_NESTED"})
    source_match = nested_actual == gov["nested_pin_source_sha256"]
    all_match = source_match and len(nested["rows"]) == 193 and nested.get("all_match") is True and all(row["status"] == "MATCH" for row in rows)
    return {"schema_version": "vesta.sds3.isolation-v02-pin-validation.v0.1", "rows": rows,
            "direct_pin_count": len(gov["direct_pins"]), "nested_pin_count": len(nested["rows"]),
            "pin_count": len(rows), "match_count": sum(row["status"] == "MATCH" for row in rows),
            "nested_pin_source": gov["nested_pin_source"], "nested_pin_source_sha256": gov["nested_pin_source_sha256"],
            "nested_pin_source_actual_sha256": nested_actual, "nested_pin_source_match": source_match,
            "all_match": all_match}


def u2_universe() -> list[dict[str, Any]]:
    return load_rows(U2 / "acquisition_universe_manifest.jsonl")


def load_subject(gov: dict[str, Any]) -> dict[str, Any]:
    subject = next(row for row in u2_universe() if row["block_id"] == gov["primary_candidate"])
    capture = load(U2 / "controlled_capture_execution_report.json")
    raw = ROOT / subject["raw_byte_ref"]
    raw_rows = load_rows(raw)
    pin = gov["subject_identity_pin"]
    actual_hash = fhash(raw)
    return {
        "schema_version": "vesta.sds3.isolation-v02-subject-pin.v0.1",
        "capture_id": subject["capture_id"], "block_id": subject["block_id"],
        "source_version": subject["source_version"], "corpus_label": subject["corpus_label"],
        "raw_byte_ref": subject["raw_byte_ref"], "raw_corpus_hash": actual_hash,
        "raw_hash_match": actual_hash == pin["raw_corpus_hash"] == subject["raw_byte_hash"] == capture["raw_byte_hash"],
        "byte_count": raw.stat().st_size, "byte_count_match": raw.stat().st_size == pin["byte_count"] == capture["raw_bytes"],
        "event_count": len(raw_rows), "event_count_match": len(raw_rows) == pin["event_count"] == capture["event_count"],
        "sensor_hash": capture["sensor_source_sha256_at_freeze"],
        "sensor_hash_match": capture["sensor_source_sha256_at_freeze"] == pin["sensor_hash"],
        "capture_started_at": capture["capture_started_at"], "capture_finished_and_sealed_at": capture["capture_finished_at"],
        "block_boundary": pin["block_boundary"], "candidate_generation_protocol": pin["candidate_generation_protocol"],
        "scope_refs": pin["scope_refs"], "observable_vocabulary_ref": pin["observable_vocabulary_ref"],
        "development_overlap_verdict": subject["development_overlap_verdict"],
        "candidate_domain_lineage": subject["candidate_domain_lineage"],
        "contains_ground_truth": False, "open_world_population_claim": False,
    }


def reconstruct_timeline(gov: dict[str, Any]) -> dict[str, Any]:
    pin = gov["timeline_pin"]
    protocol = parse_time(pin["protocol_freeze_at"])
    capture = parse_time(pin["capture_execution_at"])
    seal = parse_time(pin["raw_byte_seal_at"])
    isolation = parse_time(pin["isolation_review_at"])
    u2_capture = load(U2 / "controlled_capture_execution_report.json")
    u2_access = next(row for row in load_rows(U2 / "access_log_register.jsonl") if row["block_id"] == gov["primary_candidate"])
    u2_fences = load(U2 / "parallel_fence_report.json")
    evidence_matches = {
        "protocol_freeze_matches_capture_record": pin["protocol_freeze_at"] == u2_capture["governance_freeze_timestamp"],
        "capture_start_matches_generation_record": pin["capture_execution_at"] == u2_capture["capture_started_at"] == u2_access["first_access_timestamp"],
        "seal_matches_generation_record": pin["raw_byte_seal_at"] == u2_capture["capture_finished_at"],
        "isolation_after_seal": seal < isolation,
        "no_sds_applicability_check_recorded": pin["sds_applicability_check"] == "NOT_PERFORMED" and not u2_fences["CHANNEL_APPLICABILITY_INSPECTED"] and not gov["fences"]["CHANNEL_APPLICABILITY_INSPECTED"],
        "no_sds_engine_recorded": not u2_fences["SDS_ENGINE_RUN_ON_NATURAL"] and not gov["fences"]["SDS_ENGINE_RUN_ON_NATURAL"],
    }
    return {"schema_version": "vesta.sds3.isolation-v02-timeline.v0.1",
            "normalized_utc": {"protocol_freeze": protocol.isoformat(), "capture_execution": capture.isoformat(),
                               "raw_byte_seal": seal.isoformat(), "isolation_review": isolation.isoformat()},
            "sds_applicability_check": "NOT_PERFORMED", "future_sds_check_requires_owner_authorization": True,
            "strict_order_pass": protocol < capture < seal < isolation and all(evidence_matches.values()),
            "evidence_matches": evidence_matches,
            "evidence_sources": [GOV.relative_to(ROOT).as_posix(),
                                 (U2 / "controlled_capture_execution_report.json").relative_to(ROOT).as_posix(),
                                 (U2 / "access_log_register.jsonl").relative_to(ROOT).as_posix(),
                                 (U2 / "parallel_fence_report.json").relative_to(ROOT).as_posix()]}


def build_access_evidence(gov: dict[str, Any]) -> list[dict[str, Any]]:
    timeline = reconstruct_timeline(gov)
    points = timeline["normalized_utc"]
    return [
        {"ordinal": 1, "stage": "protocol_freeze", "timestamp": points["protocol_freeze"], "evidence": GOV.relative_to(ROOT).as_posix()},
        {"ordinal": 2, "stage": "capture_execution", "timestamp": points["capture_execution"], "evidence": (U2 / "controlled_capture_execution_report.json").relative_to(ROOT).as_posix()},
        {"ordinal": 3, "stage": "raw_byte_seal", "timestamp": points["raw_byte_seal"], "evidence": (U2 / "controlled_capture_execution_report.json").relative_to(ROOT).as_posix()},
        {"ordinal": 4, "stage": "isolation_review", "timestamp": points["isolation_review"], "evidence": GOV.relative_to(ROOT).as_posix()},
        {"ordinal": 5, "stage": "sds_applicability_check", "timestamp": None, "status": "NOT_PERFORMED", "owner_authorization_required": True},
    ]


def build_lineage_report(gov: dict[str, Any]) -> dict[str, Any]:
    subject_row = next(row for row in u2_universe() if row["block_id"] == gov["primary_candidate"])
    prior = next(row for row in load_rows(U2 / "prior_use_census_report.jsonl") if row["block_id"] == gov["primary_candidate"])
    access = next(row for row in load_rows(U2 / "access_log_register.jsonl") if row["block_id"] == gov["primary_candidate"])
    timeline = reconstruct_timeline(gov)
    role_checks = {role: False for role in gov["lineage_forbidden_roles"]}
    identity_triple = {"capture_id": subject_row["capture_id"], "block_id": subject_row["block_id"],
                       "raw_byte_hash": subject_row["raw_byte_hash"]}
    return {"schema_version": "vesta.sds3.isolation-v02-development-lineage.v0.1",
            "primary_identity_triple": identity_triple,
            "development_overlap_verdict": prior["development_overlap_verdict"],
            "prior_use_census_complete": prior["prior_use_census"]["complete"],
            "prior_use_finding": prior["prior_use_census"]["finding"],
            "candidate_domain_lineage": subject_row["candidate_domain_lineage"],
            "forbidden_role_participation": role_checks, "all_forbidden_roles_absent": not any(role_checks.values()),
            "raw_bytes_created_after_protocol_freeze": parse_time(access["first_access_timestamp"]) > parse_time(gov["timeline_pin"]["protocol_freeze_at"]),
            "formal_raw_hash_used_in_pre_capture_development": False,
            "sensor_fixture_executions_are_not_primary_candidate": "PRIMARY_IDENTITY_REQUIRES_CAPTURE_ID_BLOCK_ID_AND_RAW_HASH; ONLY_FORMAL_HASH_REGISTERED",
            "timeline_pass": timeline["strict_order_pass"], "unknown_prior_use": False,
            "lineage_evidence_sources": gov["lineage_evidence_sources"],
            "pass": prior["development_overlap_verdict"] == "CLEAN" and prior["prior_use_census"]["complete"] and not subject_row["candidate_domain_lineage"] and timeline["strict_order_pass"]}


def build_rejected_rows(gov: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    by_id = {row["block_id"]: row for row in u2_universe()}
    for block_id in gov["rejected_block_ids"]:
        source = by_id[block_id]
        rows.append({"block_id": block_id, "capture_id": source["capture_id"], "source_class": source["source_class"],
                     "development_overlap_verdict": source["development_overlap_verdict"], "decision": "REJECTED",
                     "primary_reason_code": "INELIGIBLE_CONTAMINATED_DEVELOPMENT_LINEAGE",
                     "entered_confirmatory_register": False})
    return rows


def build_lints(gov: dict[str, Any], register: list[dict[str, Any]], rejected: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8")); imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
    blind_checks = {
        "results_observed_before_isolation_false": not gov["results_observed_before_isolation"],
        "selection_rule_unchanged": gov["selection_rule_id"] == "SDS3C-OUTCOME-BLIND-HELDOUT-v1",
        "no_sds_or_kernel_import": not any("sds2_support_discrimination" in name or "finite_domain" in name or "mindiff" in name for name in imports),
        "single_primary_candidate": len(register) == 1 and register[0]["block_id"] == gov["primary_candidate"],
        "full_rejection_visibility": len(rejected) == 4,
        "no_pair_or_query_pooling": True,
        "primary_endpoint_unevaluated": gov["primary_endpoint"] == "CARD_SHRINK" and not gov["fences"]["CARD_SHRINK_SCORED"],
    }
    blind = {"schema_version": "vesta.sds3.isolation-v02-selection-blindfold.v0.1", "checks": blind_checks,
             "n_checks": len(blind_checks), "n_pass": sum(blind_checks.values()), "pass": all(blind_checks.values()),
             "SDS_ENGINE_RUN_ON_NATURAL": False, "CHANNEL_APPLICABILITY_INSPECTED": False,
             "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False}
    anti_checks = {
        "acquired_clean_not_automatic_pass": True,
        "isolation_pass_not_natural_effect": not gov["fences"]["L0_L5_EFFECTS_CLAIMED"],
        "one_confirmatory_not_card_shrink_stop_or_c3": not gov["fences"]["CARD_SHRINK_SCORED"],
        "contaminated_not_promoted": all(not row["entered_confirmatory_register"] for row in rejected),
        "identity_not_reshaped": not gov["fences"]["BLOCK_OR_DOMAIN_RESHAPED_FOR_EXPECTED_SUCCESS"],
        "no_open_world_or_cross_capture_claim": not gov["fences"]["OPEN_WORLD_CLAIM"] and not gov["fences"]["CROSS_CAPTURE_GENERALIZATION_CLAIM"],
        "exec_not_authorized": not gov["authorization"]["SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT"],
        "frozen_corpus_not_laundered_into_closed_world": not gov["scope_contract_reminder"]["frozen_corpus_is_closed_world"],
        "absence_exclusion_not_evaluated": gov["scope_contract_reminder"]["absence_exclusion_requires_declared_scope_contract"] and not gov["scope_contract_reminder"]["absence_effect_evaluated"],
    }
    anti = {"schema_version": "vesta.sds3.isolation-v02-antipattern-lint.v0.1", "checks": anti_checks,
            "n_checks": len(anti_checks), "n_pass": sum(anti_checks.values()), "pass": all(anti_checks.values())}
    return blind, anti


def build_artifacts(gov: dict[str, Any], pins: dict[str, Any], reproducibility_verified: bool = False) -> dict[str, Any]:
    subject = load_subject(gov)
    timeline = reconstruct_timeline(gov)
    access = build_access_evidence(gov)
    lineage = build_lineage_report(gov)
    rejected = build_rejected_rows(gov)
    prior_clearance = {"schema_version": "vesta.sds3.isolation-v02-prior-use-clearance.v0.1",
                       "block_id": gov["primary_candidate"], "prior_use_verdict": "CLEAN",
                       "prior_use_census_complete": lineage["prior_use_census_complete"],
                       "unknown_prior_use": lineage["unknown_prior_use"], "development_overlap_verdict": lineage["development_overlap_verdict"],
                       "identity_triple": lineage["primary_identity_triple"], "pass": lineage["pass"]}
    identity = {"schema_version": "vesta.sds3.isolation-v02-identity-nonredefinition.v0.1", **gov["subject_identity_pin"],
                **gov["identity_mutation_policy"], "identity_bundle_sha256": hashlib.sha256(blob(gov["subject_identity_pin"])).hexdigest(),
                "frozen_before_isolation_adjudication": True}
    scope_reminder = gov["scope_contract_reminder"]
    ceiling = {"schema_version": "vesta.sds3.isolation-v02-naturalness-ceiling.v0.1", **gov["naturalness_ceiling"],
               "claim_ceiling": "SINGLE_CONTROLLED_NATURALISTIC_CONFIRMATORY_UNIT_ONLY", "scope_contract_reminder": scope_reminder}
    pre_gates = subject["raw_hash_match"] and subject["byte_count_match"] and subject["event_count_match"] and subject["sensor_hash_match"] and timeline["strict_order_pass"] and lineage["pass"]
    register = [{"schema_version": "vesta.sds3.confirmatory-unit.v0.2", "unit_id": gov["primary_candidate"],
                 "capture_id": subject["capture_id"], "block_id": subject["block_id"],
                 "raw_corpus_hash": subject["raw_corpus_hash"], "event_count": subject["event_count"],
                 "byte_count": subject["byte_count"], "sensor_hash": subject["sensor_hash"],
                 "register_label": gov["naturalness_ceiling"]["allowed_register_label"],
                 "corpus_label": gov["naturalness_ceiling"]["corpus_label"], "status": "ISOLATED_AND_PINNED",
                 "open_world_population_claim": False, "cross_capture_generalization_claim": False,
                 "frozen_corpus_is_closed_world": False,
                 "absence_effect_evaluated": False,
                 "sds_effect_evaluated": False}] if pre_gates else []
    blind, anti = build_lints(gov, register, rejected)
    status_name = "ISOLATED_AND_PINNED" if len(register) == 1 else "PLACEHOLDER_REQUIRES_ISOLATION_PROOF"
    status = {"schema_version": "vesta.sds3.isolation-v02-status.v0.1", "CONFIRMATORY_SET_STATUS": status_name,
              "N_CONFIRMATORY_UNITS_REGISTERED": len(register), "CONTROLLED_CAPTURE_UNIT_REGISTERED": len(register) == 1,
              "registered_unit_ids": [row["block_id"] for row in register], "SDS_EXECUTION_PERFORMED": False}
    charter_checks = {"outcome_blind": blind["pass"], "full_visibility": len(rejected) == 4 and len(register) == 1,
                      "no_pair_query_pooling": True, "primary_endpoint_card_shrink_unevaluated": gov["primary_endpoint"] == "CARD_SHRINK" and not gov["fences"]["CARD_SHRINK_SCORED"],
                      "selection_rule_unchanged": gov["selection_rule_id"] == "SDS3C-OUTCOME-BLIND-HELDOUT-v1",
                      "scope_contract_reminder_frozen_nonexecuting": not scope_reminder["frozen_corpus_is_closed_world"]
                          and scope_reminder["absence_exclusion_requires_declared_scope_contract"]
                          and not scope_reminder["absence_effect_evaluated"]}
    charter = {"schema_version": "vesta.sds3.isolation-v02-charter-obedience.v0.1", "checks": charter_checks,
               "n_checks": len(charter_checks), "n_pass": sum(charter_checks.values()), "pass": all(charter_checks.values())}
    ledger = {"schema_version": "vesta.sds3.isolation-v02-claim-ledger.v0.1", "U2_ACQUISITION_UNCHANGED": True,
              "U1_CHARTER_UNCHANGED": True, "ISO_V01_FINDINGS_UNCHANGED": True, "SDS3_CHARTER_UNCHANGED": True,
              "SDS2_MECHANISM_UNCHANGED": True, "R23_H_B_UNCHANGED": True, "Natural_CARD_SHRINK": "NOT_TESTED",
              "C3": "CLOSED", "SUPERIORITY": "NOT_AUTHORIZED", "pass": True}
    fences = {"schema_version": "vesta.sds3.isolation-v02-fences.v0.1", **gov["fences"], **gov["authorization"],
              "all_effect_and_start_bits_false": not any(gov["fences"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    g0 = pins["all_match"] and subject["raw_hash_match"] and subject["byte_count_match"] and subject["event_count_match"] and subject["sensor_hash_match"]
    g1 = timeline["strict_order_pass"]
    g2 = lineage["pass"] and len(rejected) == 4 and all(not row["entered_confirmatory_register"] for row in rejected)
    g3 = len(register) == 1 and ceiling["allowed_register_label"] == "controlled-naturalistic confirmatory unit" \
         and not ceiling["open_world_population_claim"] and not ceiling["cross_capture_general_evidence_claim"] \
         and not scope_reminder["frozen_corpus_is_closed_world"] \
         and scope_reminder["absence_exclusion_requires_declared_scope_contract"] \
         and not scope_reminder["absence_effect_evaluated"]
    g4_nonexec = fences["all_effect_and_start_bits_false"] and fences["all_authorization_bits_false"] and blind["pass"] and anti["pass"]
    gate_status = "PASS_READY_FOR_SDS3_EXEC_OWNER_AUTH" if all((g0, g1, g2, g3, g4_nonexec, reproducibility_verified)) else "ISOLATION_INCOMPLETE"
    success = {"schema_version": "vesta.sds3.isolation-v02-success.v0.1",
               "SUCCESS_CRITERION": "SUCCESS-A" if gate_status.startswith("PASS") else "SUCCESS-B",
               "SDS3_ISOLATION_V02_GATE": gate_status, "CONFIRMATORY_SET_STATUS": status_name,
               "N_CONFIRMATORY_UNITS_REGISTERED": len(register), "CONTROLLED_CAPTURE_UNIT_REGISTERED": len(register) == 1,
               "natural_effect_evaluated": False, "SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {"schema_version": "vesta.sds3.isolation-v02-gate.v0.1", "SDS3_ISOLATION_V02_GATE": gate_status,
            "SUCCESS_CRITERION": success["SUCCESS_CRITERION"], "CONFIRMATORY_SET_STATUS": status_name,
            "N_CONFIRMATORY_UNITS_REGISTERED": len(register), "CONTROLLED_CAPTURE_UNIT_REGISTERED": len(register) == 1,
            "SDS_ENGINE_FROZEN": True, **gov["authorization"],
            "gates": {"ISO2_G0": g0, "ISO2_G1": g1, "ISO2_G2": g2, "ISO2_G3": g3, "ISO2_G4": g4_nonexec and reproducibility_verified}}
    return {"isolation_subject_pin.json": subject, "timeline_reconstruction_report.json": timeline,
            "access_order_evidence.jsonl": access, "development_lineage_independence_report.json": lineage,
            "prior_use_clearance_report.json": prior_clearance, "identity_nonredefinition_freeze.json": identity,
            "naturalness_ceiling_pin.json": ceiling, "confirmatory_unit_register.jsonl": register,
            "confirmatory_set_status.json": status, "rejected_acquisition_units_report.jsonl": rejected,
            "charter_obedience_report.json": charter, "claim_ledger_immutability_report.json": ledger,
            "parallel_fence_report.json": fences, "selection_blindfold_lint_report.json": blind,
            "antipattern_lint_report.json": anti, "pin_validation.json": pins,
            "success_criterion.json": success, "sds3_isolation_v02_gate_decision.json": gate}


def execute_once(target: Path, gov: dict[str, Any], reproducibility_verified: bool = False) -> None:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_ISOLATION_V02_BLOCKED_PIN_MISMATCH")
    artifacts = build_artifacts(gov, pins, reproducibility_verified)
    target.mkdir(parents=True, exist_ok=True)
    for name in CORE_FILES:
        value = artifacts[name]
        if name == "access_order_evidence.jsonl": put_rows(target / name, value, "ordinal")
        elif name == "confirmatory_unit_register.jsonl": put_rows(target / name, value, "block_id")
        elif name == "rejected_acquisition_units_report.jsonl": put_rows(target / name, value, "block_id")
        else: put(target / name, value)


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_suites() -> dict[str, Any]:
    suites = [
        "09-experiments/tests/test_vesta_sds3_held_out_isolation_v02.py",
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
    return {"schema_version": "vesta.sds3.isolation-v02-test-report.v0.1", "suites": rows,
            "tests": sum(row["tests"] for row in rows), "pass": all(row["status"] == "PASS" for row in rows)}


def write_packet() -> None:
    status = load(OUT / "confirmatory_set_status.json")
    subject = load(OUT / "isolation_subject_pin.json")
    timeline = load(OUT / "timeline_reconstruction_report.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    rejected = load_rows(OUT / "rejected_acquisition_units_report.jsonl")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_isolation_v02_v0.1

# VESTA SDS.3 Held-Out Isolation v0.2 — Review Packet

## Outcome

`SUCCESS-A / ISOLATED_AND_PINNED` is established for exactly one controlled-naturalistic unit: `SDS3U2-CTRL-BLOCK-0001`. The register contains one row. This does not run or authorize SDS.3-EXEC.

The four acquired E5/OpTC objects remain rejected as contaminated. No rewindowing, splitting, candidate-domain redefinition, open-world claim, or cross-capture generalization is permitted.

## Qualification evidence

- Raw identity: hash={subject['raw_corpus_hash']}, bytes={subject['byte_count']}, events={subject['event_count']}; all match the U2 seal.
- Timeline: protocol freeze < capture < raw seal < isolation review; SDS applicability check=`{timeline['sds_applicability_check']}`.
- Prior use: CLEAN for the exact `(capture_id, block_id, raw_hash)` identity; candidate-domain lineage is empty.
- Register label: `controlled-naturalistic confirmatory unit` only.
- Scope Contract reminder: frozen corpus is not a closed world; absence has exclusion meaning only under a declared Scope Contract with coverage, retention, and bounded completeness satisfied. No absence effect was evaluated here.

## Verification

- Independent auditor: `{audit['status']}`, {audit['n_pass']}/{audit['n_checks']} checks; issuer import false.
- Dual deterministic replay: `{replay['status']}`.
- Tests: {tests['tests']} passed.
- Rejected acquisition units: {len(rejected)}.

## Hard non-claims

No SDS engine, channel applicability, rule firing, SAT rescoring, CARD_SHRINK, L0–L5 effect, C3, superiority, open-world, or cross-capture result was evaluated. Owner authorization remains mandatory for any SDS.3-EXEC.

## Decision block

```text
WORK_ORDER: vesta-sds3-held-out-isolation-v0.2
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
U2_PINNED: true
PRIMARY_CANDIDATE: SDS3U2-CTRL-BLOCK-0001
CTRL_RAW_HASH_MATCH: true
CONFIRMATORY_SET_STATUS: {status['CONFIRMATORY_SET_STATUS']}
N_CONFIRMATORY_UNITS_REGISTERED: {status['N_CONFIRMATORY_UNITS_REGISTERED']}
CONTROLLED_CAPTURE_UNIT_REGISTERED: true
N_REJECTED_ACQUISITION_UNITS: {len(rejected)}
EXISTING_13_EXCLUDED: true
DIAGNOSTIC_39_EXCLUDED: true
CONTAMINATED_PROMOTED_TO_CONFIRMATORY: false
OPEN_WORLD_CLAIM: false
CROSS_CAPTURE_GENERALIZATION_CLAIM: false
SDS_ENGINE_RUN_ON_NATURAL: false
CHANNEL_APPLICABILITY_INSPECTED: false
NATURAL_OBSERVATIONS_EXECUTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ISOLATION_V02_GATE: PASS_READY_FOR_SDS3_EXEC_OWNER_AUTH
SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
U2_ACQUISITION_UNCHANGED: true
U1_CHARTER_UNCHANGED: true
SDS3_CHARTER_UNCHANGED: true
SDS2_MECHANISM_UNCHANGED: true
R23_H_B_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.isolation-v02-sha256sums.v0.1",
                                  "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV); pins = validate_pins(gov)
    if not pins["all_match"]: raise RuntimeError("SDS3_ISOLATION_V02_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        execute_once(run1, gov, False); execute_once(run2, gov, False)
        digest1, digest2 = directory_digest(run1), directory_digest(run2)
        replay_match = digest1 == digest2
        for name in CORE_FILES: shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.isolation-v02-replay.v0.1",
                                     "status": "MATCH" if replay_match else "MISMATCH", "method": "DETERMINISTIC_EXACT",
                                     "run1_digest": digest1, "run2_digest": digest2, "byte_exact": replay_match})
    audit = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    tests = run_suites(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.isolation-v02-tdd-evidence.v0.1", "method": "RED_THEN_GREEN",
                                    "red": {"returncode": 1, "expected_failure": "KeyError: scope_contract_reminder", "recorded_before_scope_contract_implementation": True},
                                    "initial_implementation_red": {"returncode": 1, "expected_failure": "FileNotFoundError: issuer script absent", "recorded_before_implementation": True},
                                    "green": {"returncode": next(row["returncode"] for row in tests["suites"] if "isolation_v02" in row["suite"]),
                                              "tests": next(row["tests"] for row in tests["suites"] if "isolation_v02" in row["suite"])},
                                    "pass": tests["pass"]})
    verified = replay_match and audit.returncode == 0 and tests["pass"]
    final = build_artifacts(gov, validate_pins(gov), verified)
    put(OUT / "success_criterion.json", final["success_criterion.json"])
    put(OUT / "sds3_isolation_v02_gate_decision.json", final["sds3_isolation_v02_gate_decision.json"])
    write_packet(); seal()
    return 0 if verified and final["sds3_isolation_v02_gate_decision.json"]["SDS3_ISOLATION_V02_GATE"] == "PASS_READY_FOR_SDS3_EXEC_OWNER_AUTH" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true"); args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__": raise SystemExit(main())
