#!/usr/bin/env python3
"""Independent SDS.3 isolation auditor; does not import the isolation issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-isolation-v0.1.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def source_path(gov: dict[str, Any], source_id: str) -> Path:
    return ROOT / next(row["path"] for row in gov["identity_source_pins"] if row["source_id"] == source_id)


def recompute_pins(gov: dict[str, Any]) -> tuple[int, int, bool]:
    pins = list(gov["direct_pins"])
    nested = load(ROOT / gov["nested_pin_source"])
    pins.extend({"path": row["path"], "sha256": row["sha256"]} for row in nested["rows"])
    pins.extend({"path": row["path"], "sha256": row["sha256"]} for row in gov["identity_source_pins"])
    matches = sum((ROOT / pin["path"]).is_file() and fhash(ROOT / pin["path"]) == pin["sha256"] for pin in pins)
    return len(pins), matches, matches == len(pins)


def recompute_identities(gov: dict[str, Any]) -> dict[str, list[str]]:
    x1 = load(source_path(gov, "X1-BLOCK-INVENTORY"))["candidate_blocks"]
    diagnostic = load(source_path(gov, "R2A1-DIAGNOSTIC-PAIR-IDENTITIES"))["pairs"]
    p31 = load(source_path(gov, "P31-DEVELOPMENT-BLOCK-IDENTITIES"))
    fixtures = rows(source_path(gov, "SDS2-SYNTHETIC-FIXTURE-IDENTITIES"))
    return {
        "candidate": sorted(row["block_id"] for row in x1),
        "pairs": sorted(row["pair_id"] for row in diagnostic),
        "cards": sorted({row["candidate_id"].removeprefix("R11-C-") for row in diagnostic}),
        "p3": sorted(p31["primary"] + p31["secondary"]),
        "fixtures": sorted(row["fixture_id"] for row in fixtures),
    }


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True); args = parser.parse_args()
    out = args.result_root.resolve(); gov = load(GOV)
    manifest = load(out / "universe_manifest.json")
    census = rows(out / "isolation_candidate_census.jsonl")
    histogram = load(out / "eligibility_histogram.json")
    diagnostic = load(out / "diagnostic_39_exclusion_report.json")
    development = load(out / "development_lineage_overlap_report.json")
    pooling = load(out / "pooling_forbidden_report.json")
    blindfold = load(out / "selection_blindfold_lint_report.json")
    status = load(out / "confirmatory_set_status.json")
    ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    antipattern = load(out / "antipattern_lint_report.json")
    issued_pins = load(out / "pin_validation.json")
    pin_count, match_count, pins_match = recompute_pins(gov)
    ids = recompute_identities(gov)

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_held_out_isolation") for name in imports)
    candidate_ids = sorted(row["unit_id"] for row in census)
    census_by_id = {row["unit_id"]: row for row in census}
    diagnostic_ids = set(gov["diagnostic_card_ids"])
    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "pins_independently_recomputed_match": pins_match and issued_pins["all_match"] and pin_count == issued_pins["pin_count"] and match_count == issued_pins["match_count"],
        "charter_selection_rule_unchanged": gov["selection_rule_id"] == "SDS3C-OUTCOME-BLIND-HELDOUT-v1",
        "identity_candidate_set_match": ids["candidate"] == sorted(gov["candidate_block_ids"]) == candidate_ids,
        "identity_diagnostic_pair_set_match": ids["pairs"] == sorted(gov["diagnostic_pair_ids"]),
        "identity_diagnostic_card_set_match": ids["cards"] == sorted(gov["diagnostic_card_ids"]),
        "identity_p3_set_match": ids["p3"] == sorted(gov["p3_development_block_ids"]),
        "identity_fixture_set_match": ids["fixtures"] == sorted(gov["sds2_fixture_ids"]),
        "candidate_census_complete_once": len(census) == 13 and len(census_by_id) == 13 and development["hidden_drops"] == 0,
        "all_candidates_ineligible": all(row["eligibility"] == "INELIGIBLE" for row in census),
        "all_diagnostic_overlaps_ineligible": all(census_by_id[unit]["eligibility"] == "INELIGIBLE" for unit in diagnostic_ids),
        "diagnostic_overlap_counts_match": diagnostic["diagnostic_pair_count"] == 39 and diagnostic["candidate_overlap_count"] == 8 and diagnostic["eligible_overlap_count"] == 0,
        "sds2_fixtures_excluded": not set(gov["sds2_fixture_ids"]) & set(candidate_ids),
        "confirmatory_register_empty_for_success_b": (out / "confirmatory_unit_register.jsonl").read_bytes() == b"",
        "placeholder_not_mislabeled_isolated": manifest["status"] == "NO_ELIGIBLE_HELD_OUT_UNIVERSE" and status["CONFIRMATORY_SET_STATUS"] == "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "no_eligible_units": histogram["N_ELIGIBLE"] == 0 and status["N_ELIGIBLE"] == 0,
        "blindfold_lint_pass": blindfold["pass"] and not blindfold["SDS_ENGINE_RUN_ON_NATURAL"] and not blindfold["CHANNEL_APPLICABILITY_INSPECTED"],
        "raw_objects_not_read": not manifest["raw_objects_read"] and all(not row["raw_object_read"] for row in census),
        "pooling_forbidden": not pooling["PAIR_OR_QUERY_POOLING_AS_INDEPENDENT_SAMPLES"] and not pooling["QUERY_EQUIVALENCE_PAIRS_INDEPENDENT"],
        "all_effect_bits_false": fences["all_effect_and_start_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "claim_ledger_immutable": ledger["pass"] and ledger["SDS3_CHARTER_UNCHANGED"] and ledger["SDS2_MECHANISM_UNCHANGED"],
        "antipattern_lint_pass": antipattern["pass"],
        "no_effect_result_files": not any(name in {p.name for p in out.iterdir()} for name in {"natural_observations.jsonl", "sat_before.json", "sat_after.json", "card_shrink.json", "channel_applicability.json"}),
    }
    passed = all(checks.values())
    report = {
        "schema_version": "vesta.sds3.isolation-independent-auditor.v0.1", "status": "MATCH" if passed else "MISMATCH",
        "issuer_module_imported": issuer_imported, "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
        "pin_count_recomputed": pin_count, "pin_match_count_recomputed": match_count,
        "N_UNIVERSE_CANDIDATES_AUDITED": len(census), "N_CONFIRMATORY_UNITS_REGISTERED": 0,
        "N_ELIGIBLE": 0, "SDS_ENGINE_RUN_ON_NATURAL": False, "CHANNEL_APPLICABILITY_INSPECTED": False,
        "NATURAL_OBSERVATIONS_EXECUTED": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
    }
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
