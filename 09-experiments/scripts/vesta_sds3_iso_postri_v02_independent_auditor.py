#!/usr/bin/env python3
"""Independent ISO-POSTRI-v0.2 auditor; never imports issuer or engines."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-postri-v02-held-out-confirmatory-isolation-v0.1.json"
U4_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_U4_POST_T0_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1"
ISO1_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"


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


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("timezone-explicit timestamp required")
    return parsed


def put(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def audit(out: Path) -> dict[str, Any]:
    gov = load(GOV)
    register = rows(out / "confirmatory_unit_register.jsonl")
    status = load(out / "confirmatory_set_status.json")
    denominator = load(out / "denominator_pin.json")
    timeline = load(out / "timeline_integrity_report.json")
    dry = load(out / "dry_validation_visibility_report.json")
    identity = load(out / "identity_nonredefinition_freeze.json")
    lineage = load(out / "lineage_noncontamination_report.json")
    u3 = load(out / "u3_rejection_preservation_report.json")
    historical = load(out / "historical_ctrl_separation_report.json")
    seal = load(out / "raw_seal_recompute_report.json")
    stack = load(out / "stack_immutability_report.json")
    access = load(out / "access_census_report.json")
    ceiling = load(out / "naturalness_ceiling_pin.json")
    ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json")
    pins = load(out / "pin_validation.json")
    replay = load(out / "replay_report.json")
    tests = load(out / "test_report.json")

    independent_pins = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        independent_pins.append(actual == pin["sha256"])
    raw = ROOT / gov["subject_identity_pin"]["raw_path"]
    raw_hash = fhash(raw) if raw.is_file() else None
    raw_rows = rows(raw) if raw.is_file() else []
    times = {name: parse_time(gov["timeline_pin"][name]) for name in ("T0", "T1", "T2", "T3")}
    normalized = {name: value.astimezone(timezone.utc).isoformat() for name, value in times.items()}
    strict = times["T0"] < times["T1"] < times["T2"] < times["T3"]
    marker_files = list(U4_ROOT.glob("capture_attempt_marker*.json"))
    raw_files = list((U4_ROOT / "acquired_raw").glob("*.jsonl"))
    iso1 = load(ISO1_ROOT / "sds3_iso_postri_gate_decision.json")
    own_imports = imported_modules(Path(__file__))
    forbidden_imports = ("vesta_sds3_iso_postri_v02_held_out_confirmatory_isolation",
                         "vesta_sds2_support_discrimination_mechanism",
                         "vesta_sds3_ri2_natural_rule_instance_compiler", "finite_domain", "mindiff")
    forbidden_files = {"candidate_domain.jsonl", "rule_instances.jsonl", "channel_applicability.json",
                       "sds_engine_output.json", "sat_before.json", "sat_after.json", "card_shrink.json"}
    present_names = {path.name for path in out.rglob("*") if path.is_file()}
    checks = {
        "auditor_does_not_import_issuer_or_engines": not any(fragment in name for fragment in forbidden_imports for name in own_imports),
        "independent_pins_20_of_20": len(independent_pins) == 20 and all(independent_pins),
        "issuer_pin_report_20_of_20": pins["pin_count"] == 20 and pins["all_match"],
        "raw_hash_recomputed_match": raw_hash == gov["subject_identity_pin"]["raw_sha256"] == seal["raw_sha256_recomputed"],
        "raw_bytes_recomputed_match": raw.is_file() and raw.stat().st_size == 2378 == seal["byte_count_recomputed"],
        "raw_events_recomputed_match": len(raw_rows) == 11 == seal["event_count_recomputed"],
        "timeline_strict_recomputed": strict and timeline["strict_order_pass"],
        "timeline_normalization_match": normalized == timeline["normalized_utc"],
        "declared_primary_no_mtime_override": timeline["timeline_authority"] == "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY" and not timeline["file_mtime_used_to_override_declared_order"],
        "one_attempt_and_one_raw": len(marker_files) == 1 and len(raw_files) == 1 and access["N_CAPTURE_ATTEMPTS"] == 1,
        "dry_validation_noncount": dry["DRY_VALIDATION_NONCOUNT_PROVEN"] and not dry["hidden_second_attempt"],
        "identity_not_redefined": identity["pass"] and not identity["CTRL_RAW_BYTES_CHANGED"] and not identity["BLOCK_RECUT"] and not identity["CAPTURE_REPEATED"] and not identity["UNIT_ID_REDEFINED"],
        "lineage_clean": lineage["pass"] and lineage["u4_distinct_from_u3"] and lineage["prior_use_unused"],
        "u3_rejection_preserved": u3["pass"] and not u3["U3_CONFIRMATORY_CREDIT"] and not u3["U3_REHABILITATED"],
        "iso1_rejection_still_present": iso1["SUCCESS_CRITERION"] == "SUCCESS-B" and iso1["SDS3_ISO_POSTRI_GATE"] == "ISOLATION_REJECTED" and iso1["N_CONFIRMATORY_UNITS_REGISTERED"] == 0,
        "historical_ctrl_separated": historical["pass"] and not historical["promoted"],
        "stack_unchanged": stack["pass"] and stack["STACK_UNCHANGED"] and stack["stack_manifest_hash"] == gov["stack_manifest_hash"],
        "access_records_complete": access["pass"] and access["all_access_records_present"],
        "register_exactly_one_u4": len(register) == 1 and register[0]["unit_id"] == gov["subject_identity_pin"]["unit_id"] and register[0]["status"] == "ISOLATED_AND_PINNED",
        "status_exact": status["CONFIRMATORY_SET_STATUS"] == "ISOLATED_AND_PINNED" and status["N_CONFIRMATORY_UNITS_REGISTERED"] == 1,
        "denominator_exact": denominator["DENOMINATOR_UNIT"] == gov["subject_identity_pin"]["unit_id"] and denominator["N_CONFIRMATORY_UNITS_REGISTERED"] == 1,
        "naturalness_ceiling_closed": not ceiling["open_world_claim"] and not ceiling["cross_capture_claim"] and not ceiling["natural_effect_claim"],
        "claim_ledger_preserved": ledger["pass"] and ledger["post_RI_natural_CARD_SHRINK"] == "NOT_TESTED",
        "all_fence_bits_false": fences["all_fence_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "antipattern_lint_pass": lint["pass"],
        "dual_replay_match": replay["status"] == "MATCH" and replay["byte_exact"],
        "tests_green": tests["pass"],
        "no_forbidden_materialization_or_effect_files": not forbidden_files & present_names,
    }
    return {"schema_version": "vesta.sds3.iso-postri-v02.independent-auditor.v0.1",
            "status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "issuer_module_imported": False,
            "sds_engine_imported": False, "ri2_compiler_imported": False,
            "raw_hash_recomputed": raw_hash, "event_count_recomputed": len(raw_rows),
            "normalized_timeline_recomputed": normalized, "N_CONFIRMATORY_UNITS_REGISTERED": len(register)}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args(); report = audit(args.result_root.resolve())
    put(args.result_root / "independent_auditor_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
