#!/usr/bin/env python3
"""Independent SDS.3 charter auditor; intentionally does not import the issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-confirmatory-charter-v0.1.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def recompute_pins(gov: dict[str, Any]) -> tuple[int, int, bool]:
    pins = list(gov["direct_pins"])
    nested = load(ROOT / gov["nested_pin_source"])
    pins.extend({"path": row["path"], "sha256": row["sha256"]} for row in nested["rows"])
    matches = sum((ROOT / pin["path"]).is_file() and fhash(ROOT / pin["path"]) == pin["sha256"] for pin in pins)
    return len(pins), matches, matches == len(pins)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    out = parser.parse_args().result_root.resolve()
    gov = load(GOV)
    selection = load(out / "confirmatory_selection_policy.json")
    reasons = load(out / "eligible_ineligible_reason_code_register.json")
    endpoints = load(out / "endpoint_layer_schema.json")
    primary = load(out / "primary_endpoint_pin.json")
    safety = load(out / "safety_predicate_register.json")
    scenarios = load(out / "scenario_taxonomy_A_to_E.json")
    reporting = load(out / "reporting_obligations.json")
    overlap = load(out / "diagnostic_overlap_exclusion_report.json")
    exits = load(out / "sds3_exec_exit_predicates.json")
    ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json")
    issued_pins = load(out / "pin_validation.json")
    pin_count, match_count, pins_match = recompute_pins(gov)

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_held_out_confirmatory_charter") for name in imports)
    layers = endpoints["layers"]
    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "pins_independently_recomputed_match": pins_match and issued_pins["all_match"] and pin_count == issued_pins["pin_count"] and match_count == issued_pins["match_count"],
        "placeholder_status_exact": selection["status"] == "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "placeholder_registry_zero_bytes": (out / "confirmatory_unit_register.jsonl").read_bytes() == b"",
        "selection_outcome_blind": not selection["selection_uses_channel_firing"] and not selection["selection_uses_sat_outcomes"] and not selection["selection_uses_attack_class_or_evaluator_truth"],
        "eligible_ineligible_visible": not reasons["hidden_drops_allowed"] and reasons["exactly_one_primary_reason_per_unit"],
        "diagnostic_39_excluded": overlap["diagnostic_pair_count"] == 39 and not overlap["DIAGNOSTIC_39_USED_AS_CONFIRMATORY_DENOMINATOR"],
        "endpoint_layers_exact": [row["layer"] for row in layers] == ["L0", "L1", "L2", "L3", "L4", "L5"],
        "primary_is_card_shrink": primary["PRIMARY_LAYER"] == "L3" and primary["PRIMARY_ENDPOINT"] == "CARD_SHRINK",
        "noncollapse_exact": {"L0_NE_L3", "L1_NE_L3", "L2_NE_L3", "L4_NE_L5"}.issubset(endpoints["noncollapse_rules"]),
        "safety_complete": len(safety["predicates"]) == 8 and all(row["required"] for row in safety["predicates"]),
        "scenarios_a_to_e": {row["code"] for row in scenarios["scenarios"]} == set("ABCDE") and not scenarios["readiness_is_authorization"],
        "reporting_nonpooling": not reporting["query_or_pair_pooling_as_independent_samples"] and reporting["default_sample_unit"] == "CARD",
        "execution_exit_non_authorizing": not exits["SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT"],
        "ledger_immutable": ledger["pass"] and ledger["SDS2_MECHANISM_UNCHANGED"] and ledger["SDS1_CHARTER_UNCHANGED"],
        "all_fences_false": fences["all_execution_and_claim_bits_false"],
        "all_authorizations_false": fences["all_authorization_bits_false"],
        "antipattern_lint_pass": lint["pass"],
        "no_natural_result_files": not any(name in {p.name for p in out.iterdir()} for name in {"natural_observations.jsonl", "sat_after.jsonl", "card_shrink.json"}),
    }
    passed = all(checks.values())
    report = {
        "schema_version": "vesta.sds3.independent-auditor.v0.1", "status": "MATCH" if passed else "MISMATCH",
        "issuer_module_imported": issuer_imported, "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
        "pin_count_recomputed": pin_count, "pin_match_count_recomputed": match_count,
        "N_CONFIRMATORY_UNITS_REGISTERED": 0, "NATURAL_OBSERVATIONS_EXECUTED": False,
        "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
    }
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
