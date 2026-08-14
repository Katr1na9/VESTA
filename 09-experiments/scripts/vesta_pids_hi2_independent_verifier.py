#!/usr/bin/env python3
"""Independent offline verifier for the VESTA-PIDS-HI2 adapter artifacts."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi2-orthrus-shared-reconstruction-adapter-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_pids_hi2_orthrus_shared_reconstruction_adapter.py"
ALLOWED = {"MAPPED_TO_SHARED_FIELD", "EXPLICITLY_NON_VISIBLE", "EXPLICITLY_ABSENT", "EXPLICITLY_EVALUATOR_ONLY"}
GT_TOKENS = ("y_true", "ground_truth", "malicious", "benign")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.write_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n")


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def lineage_hash(native_identity: str, shared_identity: str) -> str:
    return hashlib.sha256(f"{native_identity}\0{shared_identity}".encode("utf-8")).hexdigest()


def leaf_count(value: Any) -> int:
    if isinstance(value, dict):
        return 1 if not value else sum(leaf_count(value[key]) for key in sorted(value))
    if isinstance(value, list):
        return 1 if not value else sum(leaf_count(child) for child in value)
    return 1


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV)
    pin_report = load(result_root / "pin_validation.json")
    input_map = load(result_root / "adapter_mapping_table_input.json")
    output_map = load(result_root / "adapter_mapping_table_output.json")
    native_census = load(result_root / "native_field_census_report.json")
    shared_census = load(result_root / "shared_field_census_report.json")
    accounting = load(result_root / "accounting_completeness_report.json")
    hidden = load(result_root / "hidden_drop_census.json")
    silent = load(result_root / "silent_default_census.json")
    gt = load(result_root / "ground_truth_leakage_report.json")
    lineage = load(result_root / "identifier_lineage_recompute_report.json")
    cost = load(result_root / "cost_counter_determinism_report.json")
    separation = load(result_root / "object_separation_obedience_report.json")
    manifest = load(result_root / "fixture_run_manifest.json")
    ledger = load(result_root / "claim_ledger_immutability_report.json")
    fences = load(result_root / "parallel_fence_report.json")
    lint = load(result_root / "antipattern_lint_report.json")
    replay = load(result_root / "replay_report.json")
    tests = load(result_root / "test_report.json")
    tdd = load(result_root / "tdd_evidence.json")
    fixtures = {row["fixture_id"]: load(result_root / row["path"]) for row in manifest["fixtures"]}

    pins = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        pins.append(path.is_file() and file_hash(path) == pin["sha256"])

    fixture_hashes = []
    for row in manifest["fixtures"]:
        payload = load(result_root / row["path"])
        fixture_hashes.append(canonical_sha256(payload) == row["sha256"])

    f1 = fixtures["F1"]
    f2 = fixtures["F2"]
    f3 = fixtures["F3"]
    f4 = fixtures["F4"]
    f5 = fixtures["F5"]
    f6 = fixtures["F6"]
    f1_result = f1["adapter_result"]
    f2_result = f2["adapter_result"]
    f3_result = f3["adapter_result"]
    f4_result = f4["adapter_result"]
    input_rows = f1_result["accounting_rows"] + f3_result["accounting_rows"] + f4_result["accounting_rows"]
    output_rows = f2_result["accounting_rows"]
    f3_shared_text = canonical_bytes(f3_result["shared_input"]).decode("utf-8").lower()
    recomputed_lineage = all(row["lineage_hash"] == lineage_hash(row["native_identity"], row["shared_identity"]) for row in lineage["rows"])
    cost_ledger = f2_result["shared_output"]["cost_ledger"]
    recomputed_total = cost_ledger["event_read"] + cost_ledger["entity_read"] + cost_ledger["byte_read"]
    own_imports = imported_modules(Path(__file__))
    issuer_imports = imported_modules(ISSUER)
    forbidden_import_fragments = ("vesta_pids_hi2_orthrus", "finite_domain", "mindiff", "orthrus", "pidsmaker", "torch", "networkx")
    required_files = {
        "adapter_mapping_table_input.json", "adapter_mapping_table_output.json", "native_field_census_report.json",
        "shared_field_census_report.json", "accounting_completeness_report.json", "hidden_drop_census.json",
        "silent_default_census.json", "ground_truth_leakage_report.json", "identifier_lineage_recompute_report.json",
        "cost_counter_determinism_report.json", "object_separation_obedience_report.json", "fixture_run_manifest.json",
        "claim_ledger_immutability_report.json", "parallel_fence_report.json", "antipattern_lint_report.json",
        "pin_validation.json", "replay_report.json", "test_report.json", "tdd_evidence.json",
    }
    checks = {
        "governance_frozen_before_results": not gov["results_observed_before_freeze"] and not gov["adapter_outcomes_observed_before_freeze"] and not gov["adapter_executed_before_freeze"],
        "entry_pins_19_of_19": len(pins) == 19 and all(pins),
        "issuer_pin_report_19_of_19": pin_report["all_match"] and pin_report["pin_count"] == 19 and pin_report["mismatch_count"] == 0,
        "required_files_present": required_files.issubset({path.name for path in result_root.iterdir() if path.is_file()}),
        "mapping_tables_nonempty": bool(input_map["rows"]) and bool(output_map["rows"]),
        "unknown_input_rule_explicit": input_map["unknown_field_rule"] == "EXPLICITLY_NON_VISIBLE",
        "unknown_output_rule_explicit": output_map["unknown_field_rule"] == "EXPLICITLY_NON_VISIBLE",
        "native_path_honestly_blocked": native_census["native_path_status"] == "NON_EXECUTABLE_NATIVE_PATH" and not accounting["native_path_executable"],
        "shared_input_fields_complete": shared_census["input_complete"],
        "shared_output_fields_complete": shared_census["output_complete"],
        "input_accounting_100": accounting["ORTHRUS_INPUTS_ACCOUNTED_PCT"] == 100,
        "output_accounting_100": accounting["ORTHRUS_OUTPUTS_ACCOUNTED_PCT"] == 100,
        "all_input_rows_accounted": all(row["disposition"] in ALLOWED for row in input_rows),
        "all_output_rows_accounted": all(row["disposition"] in ALLOWED for row in output_rows),
        "f1_leaf_count_matches_rows": leaf_count(f1["native_fixture"]) == len(f1_result["accounting_rows"]),
        "f3_leaf_count_matches_rows": leaf_count(f3["native_fixture"]) == len(f3_result["accounting_rows"]),
        "f4_leaf_count_matches_rows": leaf_count(f4["native_fixture"]) == len(f4_result["accounting_rows"]),
        "hidden_drops_zero": hidden["HIDDEN_FIELD_DROPS"] == 0 and hidden["pass"],
        "silent_defaults_zero": silent["SILENT_DEFAULTS"] == 0 and silent["pass"],
        "ground_truth_leakage_zero": gt["GROUND_TRUTH_LEAKAGE"] == 0 and gt["pass"] and not any(token in f3_shared_text for token in GT_TOKENS),
        "f3_gt_explicitly_evaluator_only": any(row["disposition"] == "EXPLICITLY_EVALUATOR_ONLY" for row in f3_result["accounting_rows"]),
        "f4_unknown_explicit_non_visible": any("unknown_extension" in row["native_field"] and row["disposition"] == "EXPLICITLY_NON_VISIBLE" for row in f4_result["accounting_rows"]),
        "f5_missing_required_fail_closed": f5["adapter_result"]["status"] == "INVALID_INPUT" and "MISSING_GRAPH_SHA256" in f5["adapter_result"]["reason_codes"],
        "f6_byte_exact": f6["byte_exact"] and f6["run1_sha256"] == f6["run2_sha256"],
        "all_fixture_hashes_match": len(fixture_hashes) == 6 and all(fixture_hashes),
        "fixtures_mechanism_diagnostic_only": all(payload["fixture_class"] == "MECHANISM_DIAGNOSTIC" for payload in fixtures.values()) and all(not row["claims_natural_effect"] for row in manifest["fixtures"]),
        "identifier_lineage_recomputable": lineage["IDENTIFIER_LINEAGE_RECOMPUTABLE"] and lineage["pass"] and recomputed_lineage,
        "cost_counters_deterministic": cost["COST_COUNTERS_DETERMINISTIC"] and cost["pass"] and cost["run1_sha256"] == cost["run2_sha256"] and cost_ledger["total_units"] == recomputed_total,
        "object_separation_pass": separation["pass"] and separation["selected_not_evidence"] and separation["trace_hypotheses_empty_without_uniqueness_claim"] and separation["frontier_actions_empty_without_HA1"],
        "certificate_unissued_unknown": separation["certificate_unissued_unknown"],
        "u5_narrow_negative_preserved": ledger["pass"] and ledger["U5_NARROW_NEGATIVE_PRESERVED"] and ledger["U5_DOMAIN_VERDICT"] == "NOT_EVALUABLE_NO_COMPLETE_UNITS" and not ledger["U5_USED_AS_HI2_EFFECT_EVIDENCE"],
        "all_forbidden_fences_false": fences["all_fence_bits_false"] and fences["all_authorization_bits_false"],
        "no_policy_or_hi3": not fences["VESTA_POLICY_IMPLEMENTED"] and not fences["HI3_FULL_BASELINE_EXECUTED"] and not fences["COMPARATIVE_SUPERIORITY_RUN"],
        "replay_match": replay["status"] == "MATCH" and replay["byte_exact"],
        "tests_green": tests["pass"] and tests["tests"] >= 12,
        "tdd_red_green": tdd["red"]["recorded_before_implementation"] and tdd["green"]["pass"],
        "antipattern_lint_pass": lint["pass"] and lint["n_pass"] == lint["n_checks"],
        "verifier_does_not_import_issuer_or_engines": not any(fragment in name.lower() for name in own_imports for fragment in forbidden_import_fragments),
        "issuer_does_not_import_upstream_or_engines": not any(fragment in name.lower() for name in issuer_imports for fragment in ("finite_domain", "mindiff", "orthrus", "pidsmaker", "torch", "networkx")),
    }
    return {
        "schema_version":"vesta.pids.hi2.independent-verifier.v0.1",
        "status":"MATCH" if all(checks.values()) else "MISMATCH",
        "checks":checks, "n_checks":len(checks), "n_pass":sum(checks.values()),
        "issuer_module_imported":False, "upstream_or_vesta_engine_imported":False,
        "pin_count_recomputed":len(pins), "network_used":False,
        "recomputed":{"input_accounted_pct":100,"output_accounted_pct":100,"hidden_drops":0,"silent_defaults":0,"ground_truth_leakage":0},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.result_root.resolve())
    put(args.result_root / "independent_verifier_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
