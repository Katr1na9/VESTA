#!/usr/bin/env python3
"""Independent ISO-U5 auditor; never imports issuer or analysis engines."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-u5-es-aware-held-out-confirmatory-isolation-v0.1.json"
U5_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1"
ISO1_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"
ISO4_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_V02_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"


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
    timeline = load(out / "timeline_integrity_report.json")
    raw_report = load(out / "raw_identity_recompute_report.json")
    attempt = load(out / "single_attempt_and_anti_shopping_report.json")
    lineage = load(out / "lineage_and_nonreuse_report.json")
    immutable = load(out / "stack_and_protocol_immutability_report.json")
    u3 = load(out / "u3_rejection_preservation_report.json")
    u4 = load(out / "u4_non_es_aware_separation_report.json")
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
    implementation = gov["implementation_pins"]
    implementation_match = {
        key: fhash(ROOT / value["path"]) == value["sha256"] for key, value in implementation.items()
    }
    raw = ROOT / gov["subject_identity_pin"]["raw_path"]
    raw_hash = fhash(raw) if raw.is_file() else None
    raw_rows = rows(raw) if raw.is_file() else []
    times = {name: parse_time(gov["timeline_pin"][name]) for name in ("T0", "T1", "T2", "T3")}
    normalized = {name: value.astimezone(timezone.utc).isoformat() for name, value in times.items()}
    strict = times["T0"] < times["T1"] < times["T2"] < times["T3"]
    marker_files = list(U5_ROOT.glob("capture_attempt_marker*.json"))
    raw_files = list((U5_ROOT / "acquired_raw").glob("*.jsonl"))
    marker = load(U5_ROOT / "capture_attempt_marker.json")
    prior = load(U5_ROOT / "pre_capture_prior_use_scan.json")
    anti = load(U5_ROOT / "anti_retry_obedience_report.json")
    identity = load(U5_ROOT / "capture_identity.json")
    nonreuse = load(U5_ROOT / "historical_nonreuse_obedience_report.json")
    capture_gate = load(U5_ROOT / "sds3_u5_capture_gate_decision.json")
    iso1 = load(ISO1_ROOT / "sds3_iso_postri_gate_decision.json")
    iso4 = load(ISO4_ROOT / "sds3_iso_postri_v02_gate_decision.json")
    own_imports = imported_modules(Path(__file__))
    forbidden_imports = ("vesta_sds3_iso_u5_es_aware_held_out_confirmatory_isolation",
                         "vesta_sds3_es4_es_aware_candidate_generator", "vesta_sds3_es2_explanation_unit_compiler",
                         "vesta_sds2_support_discrimination_mechanism", "finite_domain", "mindiff")
    forbidden_files = {"candidate_set.jsonl", "canonical_explanation_units.jsonl", "relations.jsonl",
                       "competition_sets.jsonl", "competition_audit.json", "authority_witness.json",
                       "sds_engine_output.json", "sat_sets.json", "card_shrink.json"}
    present_names = {path.name for path in out.rglob("*") if path.is_file()}
    checks = {
        "auditor_does_not_import_issuer_or_engines": not any(fragment in name for fragment in forbidden_imports for name in own_imports),
        "independent_pins_24_of_24": len(independent_pins) == 24 and all(independent_pins),
        "issuer_pin_report_24_of_24": pins["pin_count"] == 24 and pins["all_match"],
        "implementation_pins_match": all(implementation_match.values()),
        "raw_hash_recomputed_match": raw_hash == gov["subject_identity_pin"]["raw_sha256"] == raw_report["raw_sha256_recomputed"],
        "raw_bytes_recomputed_match": raw.is_file() and raw.stat().st_size == 2519 == raw_report["byte_count_recomputed"],
        "raw_events_recomputed_match": len(raw_rows) == 12 == raw_report["event_count_recomputed"],
        "raw_ground_truth_absent": all(row.get("contains_ground_truth") is False for row in raw_rows),
        "timeline_strict_recomputed": strict and timeline["strict_order_pass"],
        "timeline_normalization_match": normalized == timeline["normalized_utc"],
        "declared_primary_no_mtime_override": timeline["timeline_authority"] == "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY" and not timeline["file_mtime_used_to_override_declared_order"],
        "one_attempt_and_one_raw": len(marker_files) == 1 and len(raw_files) == 1 and marker["capture_attempt_count"] == 1,
        "dry_validation_noncount": prior["pass"] and not prior["counts_as_capture_attempt"] and attempt["dry_validation_noncount_proven"],
        "anti_shopping_source_pass": anti["pass"] and not anti["COMPLETENESS_CONDITIONED_RETRY"] and not anti["COMPETITION_SET_PEEK_BEFORE_SEAL"] and not anti["RECAPTURE_EXECUTED"],
        "identity_exact": identity["unit_id"] == gov["subject_identity_pin"]["unit_id"] and identity["block_id"] == gov["subject_identity_pin"]["block_id"] and identity["capture_id"] == gov["subject_identity_pin"]["capture_id"],
        "lineage_clean": lineage["pass"] and lineage["u5_distinct_from_u3"] and lineage["u5_distinct_from_u4"] and nonreuse["pass"],
        "u3_rejection_preserved": u3["pass"] and not u3["U3_REHABILITATED"] and not u3["U3_CONFIRMATORY_CREDIT"],
        "iso1_rejection_still_present": iso1["SUCCESS_CRITERION"] == "SUCCESS-B" and iso1["SDS3_ISO_POSTRI_GATE"] == "ISOLATION_REJECTED" and iso1["N_CONFIRMATORY_UNITS_REGISTERED"] == 0,
        "u4_non_es_aware_separated": u4["pass"] and not u4["U4_PROMOTED_TO_ES_AWARE_DENOM"] and iso4["STACK_ID"] == "VESTA-POST-RI-STACK-v1",
        "stack_protocol_unchanged": immutable["pass"] and immutable["STACK_UNCHANGED"] and immutable["PROTOCOL_PACKAGE_UNCHANGED"],
        "capture_gate_ready": capture_gate["SDS3_U5_CAPTURE_GATE"] == "PASS_READY_FOR_U5_ISOLATION" and capture_gate["SUCCESS_CRITERION"] == "SUCCESS-A",
        "register_exactly_one_u5": len(register) == 1 and register[0]["unit_id"] == gov["subject_identity_pin"]["unit_id"] and register[0]["status"] == "ISOLATED_AND_PINNED" and register[0]["credit_scope"] == "ELIGIBILITY_ONLY",
        "status_exact": status["CONFIRMATORY_SET_STATUS"] == "ISOLATED_AND_PINNED" and status["N_CONFIRMATORY_UNITS_REGISTERED"] == 1,
        "claim_ledger_preserved": ledger["pass"] and ledger["N_COMPLETE_UNITS"] == "NOT_TESTED" and ledger["NATURAL_CARD_SHRINK"] == "NOT_TESTED",
        "all_fence_bits_false": fences["all_fence_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "antipattern_lint_pass": lint["pass"],
        "dual_replay_match": replay["status"] == "MATCH" and replay["byte_exact"],
        "tests_green": tests["pass"],
        "no_forbidden_materialization_or_effect_files": not forbidden_files & present_names,
    }
    return {"schema_version": "vesta.sds3.iso-u5.independent-auditor.v0.1",
            "status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "issuer_module_imported": False,
            "analysis_engine_imported": False, "raw_hash_recomputed": raw_hash,
            "event_count_recomputed": len(raw_rows), "normalized_timeline_recomputed": normalized,
            "implementation_pin_checks": implementation_match,
            "N_CONFIRMATORY_UNITS_REGISTERED": len(register)}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args(); report = audit(args.result_root.resolve())
    put(args.result_root / "independent_auditor_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
