#!/usr/bin/env python3
"""Independent SDS.3-U2 auditor; never imports the U2 issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u2-natural-confirmatory-universe-acquisition-v0.1.json"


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


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def recompute_pins(gov: dict[str, Any]) -> tuple[int, int, bool]:
    source = ROOT / gov["nested_pin_source"]
    nested = load(source)
    pins = list(gov["direct_pins"])
    pins.extend({"path": row["path"], "sha256": row["sha256"]} for row in nested["rows"])
    matches = sum((ROOT / pin["path"]).is_file() and fhash(ROOT / pin["path"]) == pin["sha256"] for pin in pins)
    ok = fhash(source) == gov["nested_pin_source_sha256"] and len(nested["rows"]) == 180 and nested["all_match"] and matches == len(pins)
    return len(pins), matches, ok


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True); args = parser.parse_args()
    out = args.result_root.resolve(); gov = load(GOV)
    universe = rows(out / "acquisition_universe_manifest.jsonl")
    route = load(out / "route_census_report.json")
    hist = load(out / "acquired_unit_histogram.json")
    capture = load(out / "controlled_capture_execution_report.json")
    anti = load(out / "anti_laundering_compliance_report.json")
    exclusion = load(out / "permanent_exclusion_obedience_report.json")
    nonclaim = load(out / "confirmatory_nonclaim_report.json")
    ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    blind = load(out / "selection_blindfold_lint_report.json")
    lint = load(out / "antipattern_lint_report.json")
    issued_pins = load(out / "pin_validation.json")
    pin_count, pin_matches, pins_ok = recompute_pins(gov)
    hash_checks = []
    for row in universe:
        path = ROOT / row["raw_byte_ref"]
        actual = fhash(path) if path.is_file() else None
        hash_checks.append({"block_id": row["block_id"], "expected": row["raw_byte_hash"], "actual": actual,
                            "status": "MATCH" if actual == row["raw_byte_hash"] else "MISMATCH"})

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8")); imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_u2_natural_confirmatory_universe_acquisition") for name in imports)
    existing_ids = set(load(ROOT / gov["permanent_exclusion_source"])["existing_13_block_ids"])
    clean = [row for row in universe if row["acquisition_status"] == "ACQUIRED_CLEAN"]
    external_proof_hits = []
    external_roots_present = True
    for root_ref in gov["external_preisolated_discovery_roots"]:
        root = ROOT / root_ref
        external_roots_present = external_roots_present and root.is_dir()
        if root.is_dir():
            external_proof_hits.extend(path.relative_to(ROOT).as_posix() for path in root.rglob("pre_sds1_isolation_proof.json"))
    external_route = next(row for row in route["routes"] if row["source_class"] == "externally_preisolated_partition")
    forbidden_files = {"confirmatory_unit_register.jsonl", "natural_observations.jsonl", "sat_after.json", "card_shrink.json",
                       "channel_applicability.json", "sds_engine_output.json"}
    present = {path.name for path in out.iterdir() if path.is_file()}
    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "pins_independently_recomputed_match": pins_ok and issued_pins["all_match"] and pin_count == issued_pins["pin_count"] and pin_matches == issued_pins["match_count"],
        "all_180_nested_pins_rechecked": issued_pins["nested_pin_count"] == 180,
        "engine_hashes_frozen": gov["engine_freeze"]["SDS_ENGINE_HASH"] == "163eaf08528f1519f53b1979d8dc9a79028842e19dcfcf2dc95cb37d5cae2349" and gov["engine_freeze"]["SDS_VERIFIER_HASH"] == "3f8f5ea1b8568fcda2faebafaea5ac59366d422e7d38bdfef263df93272f18f5",
        "all_four_routes_visible": route["all_four_routes_visible"] and route["hidden_drops"] == 0 and [row["source_class"] for row in route["routes"]] == gov["route_census_order"],
        "external_preisolation_evidence_scan_complete": external_roots_present and not external_proof_hits and external_route["status"] == "UNAVAILABLE" and external_route["candidate_count"] == 0,
        "all_raw_hashes_match": all(row["status"] == "MATCH" for row in hash_checks),
        "required_identity_fields_complete": all(all(field in row and row[field] not in (None, "") for field in ("capture_id","block_id","source_version","raw_byte_hash","first_access_timestamp","prior_use_census","candidate_domain_lineage","development_overlap_verdict")) for row in universe),
        "prior_use_census_complete": all(row["prior_use_census"].get("complete") is True for row in universe),
        "unknown_fail_closed": all(row["development_overlap_verdict"] != "UNKNOWN" for row in universe),
        "existing_13_never_clean": not existing_ids & {row["block_id"] for row in clean},
        "only_controlled_capture_clean": len(clean) == 1 and clean[0]["source_class"] == "new_controlled_capture",
        "controlled_capture_one_attempt": capture["capture_attempt_count"] == 1 and capture["protocol_frozen_before_capture"],
        "controlled_capture_order_complete": capture["execution_order"] == ["freeze_scene_and_protocol_hashes","freeze_sensor_retention_partition","perform_capture","seal_raw_bytes_and_manifest","stop_before_isolation_or_sds"],
        "controlled_capture_raw_hash_match": fhash(ROOT / capture["raw_byte_ref"]) == capture["raw_byte_hash"],
        "anti_laundering_pass": anti["pass"] and not anti["rewindow_or_rename_used"],
        "permanent_exclusions_obeyed": exclusion["pass"] and exclusion["existing_13_excluded"] and exclusion["diagnostic_39_excluded"],
        "confirmatory_denominator_zero": nonclaim["N_CONFIRMATORY_UNITS_REGISTERED"] == 0 and nonclaim["CONFIRMATORY_SET_STATUS"] == "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "all_effect_and_start_bits_false": fences["all_effect_and_start_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "blindfold_lint_pass": blind["pass"] and not blind["SDS_ENGINE_RUN_ON_NATURAL"] and not blind["CHANNEL_APPLICABILITY_INSPECTED"],
        "antipattern_lint_pass": lint["pass"],
        "claim_ledger_immutable": ledger["pass"] and ledger["U1_CHARTER_UNCHANGED"] and ledger["SDS2_MECHANISM_UNCHANGED"],
        "histogram_matches_rows": hist["N_ACQUIRED_NATURAL_UNITS"] == sum(row["acquisition_status"].startswith("ACQUIRED_") for row in universe) and hist["N_ACQUIRED_CLEAN_UNITS"] == len(clean),
        "no_forbidden_effect_or_register_files": not forbidden_files & present,
    }
    passed = all(checks.values())
    report = {"schema_version": "vesta.sds3.u2-independent-auditor.v0.1", "status": "MATCH" if passed else "MISMATCH",
              "issuer_module_imported": issuer_imported, "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
              "pin_count_recomputed": pin_count, "pin_match_count_recomputed": pin_matches,
              "raw_hash_checks": hash_checks, "raw_hash_count": len(hash_checks),
              "raw_hash_match_count": sum(row["status"] == "MATCH" for row in hash_checks),
              "external_preisolation_scan": {"roots": gov["external_preisolated_discovery_roots"],
                                             "proof_filename": "pre_sds1_isolation_proof.json",
                                             "hits": sorted(external_proof_hits), "hit_count": len(external_proof_hits)},
              "N_ACQUIRED_NATURAL_UNITS": hist["N_ACQUIRED_NATURAL_UNITS"], "N_ACQUIRED_CLEAN_UNITS": len(clean),
              "N_CONFIRMATORY_UNITS_REGISTERED": 0, "SDS_ENGINE_RUN_ON_NATURAL": False,
              "CHANNEL_APPLICABILITY_INSPECTED": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False}
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
