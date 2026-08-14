#!/usr/bin/env python3
"""Independent ISO-POSTRI auditor; never imports the isolation issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-postri-held-out-confirmatory-isolation-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_iso_postri_held_out_confirmatory_isolation.py"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True); args = parser.parse_args()
    out = args.result_root.resolve(); gov = load(GOV)
    register = rows(out / "confirmatory_unit_register.jsonl")
    status = load(out / "confirmatory_set_status.json")
    denominator = load(out / "denominator_pin.json")
    timeline = load(out / "timeline_integrity_report.json")
    dry = load(out / "dry_validation_visibility_report.json")
    identity = load(out / "identity_nonredefinition_freeze.json")
    lineage = load(out / "lineage_noncontamination_report.json")
    historical = load(out / "historical_ctrl_separation_report.json")
    raw_report = load(out / "raw_seal_recompute_report.json")
    stack = load(out / "stack_immutability_report.json")
    access = load(out / "access_census_report.json")
    ceiling = load(out / "naturalness_ceiling_pin.json")
    ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json")
    issued_pins = load(out / "pin_validation.json")
    replay = load(out / "replay_report.json")
    tests = load(out / "test_report.json")
    success = load(out / "success_criterion.json")
    gate = load(out / "sds3_iso_postri_gate_decision.json")

    pin_checks = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        pin_checks.append({"pin_id": pin["pin_id"], "expected": pin["sha256"], "actual": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})

    raw = ROOT / gov["subject_identity_pin"]["raw_path"]
    raw_rows = rows(raw) if raw.is_file() else []
    raw_actual = fhash(raw) if raw.is_file() else None
    u3_manifest = load(ROOT / gov["subject_sources"]["u3_sha_manifest"])
    u3_checks = []
    for entry in u3_manifest["entries"]:
        path = ROOT / entry["path"]
        actual = fhash(path) if path.is_file() else None
        u3_checks.append(actual == entry["sha256"])

    t = gov["timeline_pin"]
    declared = {
        "stack_before_protocol": parse(t["stack_declared_freeze_at"]) < parse(t["u3_protocol_freeze_at"]),
        "protocol_before_capture": parse(t["u3_protocol_freeze_at"]) < parse(t["capture_attempt_at"]),
        "capture_before_seal": parse(t["capture_attempt_at"]) < parse(t["raw_sha_seal_at"]),
        "seal_before_isolation": parse(t["raw_sha_seal_at"]) < parse(gov["freeze_timestamp"]),
    }
    diagnostic_precede = all(parse(value) < parse(t["u3_protocol_freeze_at"]) for value in t["diagnostic_psf_file_times_utc"])

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8")); imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_iso_postri_held_out_confirmatory_isolation") for name in imports)
    forbidden = {"candidate_domain.jsonl", "rule_instances.jsonl", "channel_applicability.json", "sds_engine_output.json", "sat_before.json", "sat_after.json", "card_shrink.json"}
    present = {path.name for path in out.rglob("*") if path.is_file()}

    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "all_18_entry_pins_match": len(pin_checks) == 18 and all(row["status"] == "MATCH" for row in pin_checks),
        "issued_pin_report_matches": issued_pins["all_match"] and issued_pins["pin_count"] == 18 and issued_pins["mismatch_count"] == 0,
        "issuer_source_pin_match": fhash(ISSUER) == gov["implementation_pins"]["issuer_sha256"],
        "raw_sha_match": raw_actual == gov["subject_identity_pin"]["raw_sha256"] == raw_report["raw_sha256_actual"],
        "raw_bytes_match": raw.is_file() and raw.stat().st_size == 2572 == raw_report["byte_count"],
        "raw_events_match": len(raw_rows) == 11 == raw_report["event_count"],
        "raw_no_ground_truth": bool(raw_rows) and all(row.get("contains_ground_truth") is False for row in raw_rows),
        "all_u3_manifest_entries_still_match": bool(u3_checks) and all(u3_checks) and access["all_u3_sealed_entries_visible_and_match"],
        "declared_timeline_violation_recomputed": declared == timeline["declared_order_checks"] and not declared["stack_before_protocol"] and not timeline["strict_order_pass"],
        "timeline_fail_closed": timeline["timeline_integrity"] == "FAIL" and timeline["failure_code"] == "STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE",
        "diagnostic_file_times_visible_but_nonoverriding": diagnostic_precede and timeline["diagnostic_file_times_precede_protocol_freeze"] and not timeline["diagnostic_file_times_override_declared_timestamp"],
        "dry_validation_noncount": dry["dry_validation_noncount_proven"] and dry["capture_attempt_count"] == 1 and not dry["dry_validation_created_marker"] and not dry["dry_validation_created_raw"],
        "identity_not_redefined": identity["identity_checks_pass"] and not any(identity[key] for key in ("CTRL_RAW_BYTES_CHANGED", "BLOCK_RECUT", "CAPTURE_REPEATED", "UNIT_ID_REDEFINED", "STACK_MUTATED")),
        "lineage_clean": lineage["lineage_clean"] and lineage["prior_use_census"] == "UNUSED_FOR_POST_RI_CONFIRMATORY",
        "historical_ctrl_separated": historical["separated"] and not historical["HISTORICAL_CTRL_PROMOTED"] and not historical["RI2_DIAGNOSTIC_INSTANCES_CREDITED"],
        "stack_immutable": stack["STACK_UNCHANGED"] and stack["stack_manifest_hash_match"] and stack["stack_hash_at_capture_match"],
        "registration_rejected": register == [] and status["CONFIRMATORY_SET_STATUS"] == "REJECTED" and status["N_CONFIRMATORY_UNITS_REGISTERED"] == 0,
        "denominator_none": denominator["DENOMINATOR_UNIT"] == "NONE" and not denominator["registration_allowed"],
        "success_b_honest": success["SUCCESS_CRITERION"] == "SUCCESS-B" and gate["SDS3_ISO_POSTRI_GATE"] == "ISOLATION_REJECTED",
        "naturalness_ceiling_held": not ceiling["open_world_population_claim"] and not ceiling["cross_capture_general_evidence_claim"] and not ceiling["ISOLATED_AND_PINNED_IS_CARD_SHRINK"],
        "claim_ledger_immutable": ledger["pass"] and ledger["post_RI_natural_CARD_SHRINK"] == "NOT_TESTED",
        "all_fences_false": fences["all_fence_bits_false"],
        "all_authorizations_false": fences["all_authorization_bits_false"],
        "antipattern_lint_pass": lint["pass"],
        "dual_replay_match": replay["status"] == "MATCH" and replay["byte_exact"] and not replay["input_u3_raw_mutated"],
        "tests_pass": tests["pass"],
        "no_forbidden_effect_artifacts": not forbidden & present,
    }
    passed = all(checks.values())
    report = {
        "schema_version": "vesta.sds3.iso-postri.independent-auditor.v0.1",
        "status": "MATCH" if passed else "MISMATCH",
        "issuer_module_imported": issuer_imported,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(checks.values()),
        "pin_checks": pin_checks,
        "raw_sha256_recomputed": raw_actual,
        "event_count_recomputed": len(raw_rows),
        "declared_timeline_checks_recomputed": declared,
        "diagnostic_file_times_precede_protocol_freeze": diagnostic_precede,
        "CONFIRMATORY_SET_STATUS": "REJECTED",
        "N_CONFIRMATORY_UNITS_REGISTERED": 0,
        "CANDIDATES_MATERIALIZED": False,
        "RULE_INSTANCES_MATERIALIZED": False,
        "SDS_ENGINE_RUN": False,
        "CARD_SHRINK_SCORED": False,
    }
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
