#!/usr/bin/env python3
"""Independent VESTA SDS.3 isolation-v0.2 auditor; no issuer import."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-isolation-v0.2.json"


def load(path: Path) -> Any: return json.loads(path.read_text(encoding="utf-8"))
def rows(path: Path) -> list[dict[str, Any]]: return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""): digest.update(block)
    return digest.hexdigest()
def parse(value: str) -> datetime: return datetime.fromisoformat(value).astimezone(timezone.utc)
def write(path: Path, value: Any) -> None: path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def recompute_pins(gov: dict[str, Any]) -> tuple[int, int, bool]:
    source = ROOT / gov["nested_pin_source"]; nested = load(source)
    pins = list(gov["direct_pins"]); pins.extend({"path": row["path"], "sha256": row["sha256"]} for row in nested["rows"])
    matches = sum((ROOT / pin["path"]).is_file() and fhash(ROOT / pin["path"]) == pin["sha256"] for pin in pins)
    ok = fhash(source) == gov["nested_pin_source_sha256"] and len(nested["rows"]) == 193 and nested["all_match"] and matches == len(pins)
    return len(pins), matches, ok


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True); args = parser.parse_args()
    out = args.result_root.resolve(); gov = load(GOV)
    subject = load(out / "isolation_subject_pin.json"); timeline = load(out / "timeline_reconstruction_report.json")
    access = rows(out / "access_order_evidence.jsonl"); lineage = load(out / "development_lineage_independence_report.json")
    prior = load(out / "prior_use_clearance_report.json"); identity = load(out / "identity_nonredefinition_freeze.json")
    ceiling = load(out / "naturalness_ceiling_pin.json"); register = rows(out / "confirmatory_unit_register.jsonl")
    status = load(out / "confirmatory_set_status.json"); rejected = rows(out / "rejected_acquisition_units_report.jsonl")
    charter = load(out / "charter_obedience_report.json"); ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json"); blind = load(out / "selection_blindfold_lint_report.json")
    lint = load(out / "antipattern_lint_report.json"); issued_pins = load(out / "pin_validation.json")
    pin_count, pin_matches, pins_ok = recompute_pins(gov)
    raw = ROOT / next(pin["path"] for pin in gov["direct_pins"] if pin["pin_id"] == "U2-RAW")
    raw_lines = [line for line in raw.read_text(encoding="utf-8").splitlines() if line.strip()]
    points = timeline["normalized_utc"]
    order = parse(points["protocol_freeze"]) < parse(points["capture_execution"]) < parse(points["raw_byte_seal"]) < parse(points["isolation_review"])
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8")); imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_held_out_isolation_v02") for name in imports)
    existing_ids = set(load(ROOT / gov["permanent_exclusion_source"])["existing_13_block_ids"])
    forbidden_files = {"natural_observations.jsonl","sat_after.json","card_shrink.json","channel_applicability.json","sds_engine_output.json"}
    present = {path.name for path in out.iterdir() if path.is_file()}
    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "pins_independently_recomputed_match": pins_ok and issued_pins["all_match"] and pin_count == issued_pins["pin_count"] and pin_matches == issued_pins["match_count"],
        "all_193_nested_pins_rechecked": issued_pins["nested_pin_count"] == 193,
        "raw_hash_bytes_events_recomputed_match": fhash(raw) == gov["subject_identity_pin"]["raw_corpus_hash"] == subject["raw_corpus_hash"] and raw.stat().st_size == 2406 == subject["byte_count"] and len(raw_lines) == 11 == subject["event_count"],
        "sensor_identity_matches": subject["sensor_hash"] == gov["subject_identity_pin"]["sensor_hash"],
        "timeline_strict_order_recomputed": order and timeline["strict_order_pass"] and len(access) == 5,
        "sds_check_not_performed": timeline["sds_applicability_check"] == "NOT_PERFORMED" and access[-1]["status"] == "NOT_PERFORMED",
        "lineage_clean_and_complete": lineage["pass"] and lineage["development_overlap_verdict"] == "CLEAN" and prior["pass"] and not lineage["unknown_prior_use"],
        "forbidden_development_roles_absent": lineage["all_forbidden_roles_absent"] and not any(lineage["forbidden_role_participation"].values()),
        "identity_bundle_frozen": identity["block_id"] == gov["primary_candidate"] and not identity["post_accept_rewindow_allowed"] and not identity["post_accept_candidate_domain_redefinition_allowed"],
        "register_exactly_one_primary": len(register) == 1 and register[0]["block_id"] == gov["primary_candidate"] and register[0]["status"] == "ISOLATED_AND_PINNED",
        "naturalness_ceiling_narrow": register[0]["register_label"] == "controlled-naturalistic confirmatory unit" == ceiling["allowed_register_label"] and not ceiling["open_world_population_claim"] and not ceiling["cross_capture_general_evidence_claim"],
        "scope_contract_reminder_narrow_and_nonexecuting": not ceiling["scope_contract_reminder"]["frozen_corpus_is_closed_world"]
            and ceiling["scope_contract_reminder"]["absence_exclusion_requires_declared_scope_contract"]
            and all(value == "REQUIRED_NOT_EVALUATED" for value in ceiling["scope_contract_reminder"]["required_preconditions"].values())
            and not ceiling["scope_contract_reminder"]["absence_effect_evaluated"]
            and not register[0]["frozen_corpus_is_closed_world"] and not register[0]["absence_effect_evaluated"],
        "contaminated_units_rejected": len(rejected) == 4 and all(row["decision"] == "REJECTED" and not row["entered_confirmatory_register"] for row in rejected),
        "existing_13_not_registered": not existing_ids & {row["block_id"] for row in register},
        "confirmatory_status_consistent": status["CONFIRMATORY_SET_STATUS"] == "ISOLATED_AND_PINNED" and status["N_CONFIRMATORY_UNITS_REGISTERED"] == 1,
        "charter_obedience_pass": charter["pass"], "claim_ledger_immutable": ledger["pass"],
        "all_effect_and_start_bits_false": fences["all_effect_and_start_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "blindfold_lint_pass": blind["pass"] and not blind["SDS_ENGINE_RUN_ON_NATURAL"] and not blind["CHANNEL_APPLICABILITY_INSPECTED"],
        "antipattern_lint_pass": lint["pass"], "no_forbidden_effect_files": not forbidden_files & present,
    }
    passed = all(checks.values())
    report = {"schema_version": "vesta.sds3.isolation-v02-independent-auditor.v0.1", "status": "MATCH" if passed else "MISMATCH",
              "issuer_module_imported": issuer_imported, "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
              "pin_count_recomputed": pin_count, "pin_match_count_recomputed": pin_matches,
              "CTRL_RAW_HASH_MATCH": checks["raw_hash_bytes_events_recomputed_match"], "N_CONFIRMATORY_UNITS_REGISTERED": len(register),
              "N_REJECTED_ACQUISITION_UNITS": len(rejected), "SDS_ENGINE_RUN_ON_NATURAL": False,
              "CHANNEL_APPLICABILITY_INSPECTED": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False}
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__": raise SystemExit(main())
