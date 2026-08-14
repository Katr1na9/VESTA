#!/usr/bin/env python3
"""Independent SDS.3-U1 auditor; deliberately does not import the issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u1-natural-confirmatory-universe-acquisition-charter-v0.1.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def recompute_pins(gov: dict[str, Any]) -> tuple[int, int, bool]:
    source = ROOT / gov["nested_pin_source"]
    nested = load(source)
    pins = list(gov["direct_pins"])
    pins.extend({"path": row["path"], "sha256": row["sha256"]} for row in nested["rows"])
    matches = sum((ROOT / pin["path"]).is_file() and fhash(ROOT / pin["path"]) == pin["sha256"] for pin in pins)
    valid = (fhash(source) == gov["nested_pin_source_sha256"] and len(nested["rows"]) == 165
             and nested["all_match"] is True and matches == len(pins))
    return len(pins), matches, valid


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    out = args.result_root.resolve()
    gov = load(GOV)
    freeze = load(out / "sds_engine_freeze_pin.json")
    sources = load(out / "source_class_register.json")
    priority = load(out / "source_priority_order.json")
    anti = load(out / "anti_laundering_clause.json")
    independence = load(out / "independence_proof_schema.json")
    blind = load(out / "outcome_blind_acquisition_algorithm.json")
    reasons = load(out / "acquisition_reason_code_register.json")
    controlled = load(out / "controlled_capture_generation_protocol.json")
    stop = load(out / "acquisition_stop_rule.json")
    exclusions = load(out / "permanent_exclusion_register.json")
    routes = load(out / "route_feasibility_adjudication.json")
    ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json")
    issued_pins = load(out / "pin_validation.json")
    pin_count, match_count, pins_match = recompute_pins(gov)

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_u1_natural_confirmatory_universe_acquisition_charter") for name in imports)
    route_by_class = {row["source_class"]: row for row in routes["routes"]}
    forbidden_artifacts = {"confirmatory_unit_register.jsonl", "natural_observations.jsonl", "sat_before.json",
                           "sat_after.json", "card_shrink.json", "channel_applicability.json", "sds_engine_output.json"}
    present = {path.name for path in out.iterdir() if path.is_file()}
    required_codes = set(gov["reason_codes"])
    observed_codes = {row["reason_code"] for row in reasons["codes"]}
    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "pins_independently_recomputed_match": pins_match and issued_pins["all_match"] and pin_count == issued_pins["pin_count"] and match_count == issued_pins["match_count"],
        "all_165_nested_pins_rechecked": issued_pins["nested_pin_count"] == 165,
        "upstream_selection_rule_unchanged": gov["upstream_selection_rule_id"] == "SDS3C-OUTCOME-BLIND-HELDOUT-v1",
        "engine_hash_frozen": freeze["SDS_ENGINE_HASH"] == gov["engine_freeze"]["SDS_ENGINE_HASH"] and freeze["SDS_VERIFIER_HASH"] == gov["engine_freeze"]["SDS_VERIFIER_HASH"],
        "primary_endpoint_card_shrink": freeze["PRIMARY_ENDPOINT"] == "CARD_SHRINK",
        "source_class_full_visibility": routes["full_visibility"] and routes["hidden_drops"] == 0 and set(route_by_class) == set(gov["allowed_source_classes"]),
        "source_priority_frozen": priority["priority_order"] == gov["source_priority_order"] and not priority["outcome_conditioned_reordering_allowed"],
        "one_feasible_route_is_controlled_capture": routes["N_ROUTE_FEASIBLE"] == 1 and route_by_class["new_controlled_capture"]["status"] == "ROUTE_FEASIBLE",
        "other_routes_not_fabricated_feasible": all(route_by_class[name]["status"] == "ROUTE_UNKNOWN_PENDING_U2" for name in ("untouched_E5", "untouched_OpTC", "externally_preisolated_partition")),
        "anti_laundering_fail_closed": anti["packaging_changes_never_restore_held_out_status"] and anti["unknown_prior_use_is_contaminated"],
        "independence_schema_complete": independence["required_fields"] == gov["independence_required_fields"] and independence["unknown_treatment"] == "CONTAMINATED_FOR_CONFIRMATORY_ELIGIBILITY",
        "blind_acquisition_no_outcome_inputs": blind["forbidden_inputs"] == gov["forbidden_acquisition_inputs"] and not blind["results_observed_before_freeze"] and not blind["channel_applicability_inspected"],
        "reason_codes_complete": observed_codes == required_codes and reasons["exactly_one_primary_reason_code_required"],
        "controlled_capture_protocol_only": controlled["protocol_frozen_before_any_capture"] and not controlled["bytes_captured_in_u1"] and controlled["confirmatory_units_registered_in_u1"] == 0,
        "capture_analysis_read_only": controlled["analysis_after_seal"] == "READ_ONLY" and not controlled["reshoot_or_filter_by_sds_applicability"],
        "stop_rule_not_conditioned_on_sds_success": stop["stopped_after_first_feasible_route"] and not stop["search_conditioned_on_expected_sds_success"],
        "existing_13_permanently_excluded": exclusions["existing_13_permanently_excluded"] and len(exclusions["existing_13_block_ids"]) == 13,
        "diagnostic_39_permanently_excluded": exclusions["diagnostic_39_permanently_excluded"],
        "claim_ledger_immutable": ledger["pass"] and ledger["ISO_FINDINGS_UNCHANGED"] and ledger["SDS3_CHARTER_UNCHANGED"] and ledger["SDS2_MECHANISM_UNCHANGED"],
        "denominator_remains_zero": fences["N_CONFIRMATORY_UNITS_REGISTERED"] == 0 and fences["CONFIRMATORY_SET_STATUS"] == "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "all_effect_and_start_bits_false": fences["all_effect_and_start_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "antipattern_lint_pass": lint["pass"],
        "no_effect_or_register_artifacts": not (forbidden_artifacts & present),
        "source_register_matches_governance": [row["source_class"] for row in sources["allowed"]] == gov["source_priority_order"],
    }
    passed = all(checks.values())
    report = {
        "schema_version": "vesta.sds3.u1-independent-auditor.v0.1", "status": "MATCH" if passed else "MISMATCH",
        "issuer_module_imported": issuer_imported, "checks": checks, "n_checks": len(checks),
        "n_pass": sum(checks.values()), "pin_count_recomputed": pin_count,
        "pin_match_count_recomputed": match_count, "N_ROUTE_FEASIBLE": routes["N_ROUTE_FEASIBLE"],
        "N_CONFIRMATORY_UNITS_REGISTERED": 0, "SDS_ENGINE_RUN_ON_NATURAL": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False, "NATURAL_OBSERVATIONS_EXECUTED": False,
        "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
    }
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
