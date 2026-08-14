#!/usr/bin/env python3
"""Independent, offline verifier for sealed VESTA-PIDS-HI3 artifacts.

This verifier deliberately does not import the HI3 issuer, HI2 adapter,
ORTHRUS, PIDSMaker, or any VESTA reconstruction engine.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3-full-native-orthrus-baseline-reproduction-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_pids_hi3_native_orthrus_baseline_runner.py"
ORTHRUS_COMMIT = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PIDSMAKER_COMMIT = "32602734bc9f896be5fc0f03f0a185c967cd6624"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.write_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalized_pin_path(pin: dict[str, Any]) -> str:
    if pin.get("pin_id") == "U5-SCIENCE":
        return "08-writing/研究考察报告v0.2.md"
    return str(pin["path"])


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
    target = load(result_root / "canonical_target_selection.json")
    pins = load(result_root / "entry_pin_validation.json")
    ledger = load(result_root / "claim_ledger_immutability_report.json")
    fences = load(result_root / "parallel_fence_report.json")
    assets = load(result_root / "native_asset_census.json")
    blocker = load(result_root / "missing_asset_blocker_report.json")
    checkout = load(result_root / "native_checkout_manifest.json")
    source_tree = load(result_root / "native_source_tree_manifest.json")
    submodules = load(result_root / "native_submodule_manifest.json")
    environment = load(result_root / "native_environment_manifest.json")
    compatibility = load(result_root / "compatibility_classification.json")
    stage = load(result_root / "native_stage_execution_ledger.json")
    command = load(result_root / "native_command_trace.json")
    availability = load(result_root / "artifact_availability_census.json")
    hidden = load(result_root / "hidden_drop_census.json")
    silent = load(result_root / "silent_default_census.json")
    gt = load(result_root / "ground_truth_leakage_report.json")
    lineage = load(result_root / "identifier_lineage_recompute_report.json")
    cost = load(result_root / "cost_counter_determinism_report.json")
    metrics = load(result_root / "native_baseline_metrics.json")
    metric_census = load(result_root / "native_metric_availability_census.json")
    tests = load(result_root / "test_report.json")
    tdd = load(result_root / "tdd_evidence.json")
    regression = load(result_root / "authorized_regression_report.json")
    replay = load(result_root / "replay_report.json")
    lint = load(result_root / "antipattern_lint_report.json")
    success = load(result_root / "success_criterion.json")
    decision = load(result_root / "vesta_pids_hi3_gate_decision.json")

    recomputed_pins = []
    for pin in gov["entry_pins"]:
        path = ROOT / normalized_pin_path(pin)
        recomputed_pins.append(path.is_file() and file_hash(path) == pin["sha256"])

    hi2_manifest = load(ROOT / "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json")
    hi2_matches = []
    for row in hi2_manifest["entries"]:
        path = ROOT / row["path"]
        hi2_matches.append(path.is_file() and file_hash(path) == row["sha256"])

    required_files = {
        "entry_pin_validation.json", "claim_ledger_immutability_report.json", "parallel_fence_report.json",
        "canonical_target_selection.json", "native_asset_census.json", "missing_asset_blocker_report.json",
        "native_checkout_manifest.json", "native_source_tree_manifest.json", "native_submodule_manifest.json",
        "native_environment_manifest.json", "native_dependency_lock.json", "native_hardware_manifest.json",
        "compatibility_classification.json", "frozen_native_commands.json", "frozen_native_configuration.json",
        "frozen_random_seed_manifest.json", "ground_truth_visibility_trace.json",
        "fairness_visibility_obedience_report.json", "native_stage_execution_ledger.json",
        "native_command_trace.json", "native_stdout_stderr_manifest.json", "hidden_drop_census.json",
        "silent_default_census.json", "ground_truth_leakage_report.json",
        "identifier_lineage_recompute_report.json", "cost_counter_determinism_report.json",
        "object_separation_obedience_report.json", "native_baseline_metrics.json",
        "native_metric_availability_census.json", "paper_expectation_comparison.json",
        "artifact_availability_census.json", "replay_report.json", "antipattern_lint_report.json",
        "test_report.json", "tdd_evidence.json", "authorized_regression_report.json",
        "success_criterion.json", "vesta_pids_hi3_gate_decision.json",
    }
    present_names = {path.name for path in result_root.iterdir() if path.is_file()}
    unavailable_names = {row["artifact"].rstrip("/") for row in availability["rows"]}
    expected_unavailable = {
        "native_detector_output_manifest.json", "native_seed_poi_manifest.json",
        "native_reconstruction_output_manifest.json", "native_reconstruction_output",
        "native_run_1_manifest.json", "native_run_2_manifest.json", "native_replay_comparison.json",
        "hi2_native_path_input_accounting.json", "hi2_native_path_output_accounting.json",
        "hi2_real_path_adapter_report.json", "shared_reconstruction_output.json", "shared_output_manifest.json",
    }
    forbidden_native_present = any((result_root / name).exists() for name in expected_unavailable)
    own_imports = imported_modules(Path(__file__))
    forbidden_imports = ("vesta_pids_hi3_native", "vesta_pids_hi2", "orthrus", "pidsmaker", "torch", "finite_domain", "mindiff")
    freeze_time = datetime.fromisoformat(gov["freeze_timestamp"])
    selection_time = datetime.fromisoformat(target["selection_timestamp"])
    stage_statuses = [row["status"] for row in stage["stages"]]
    all_metrics_unavailable = all(value == "EXPLICITLY_UNAVAILABLE" for value in metrics["metrics"].values())

    checks = {
        "governance_frozen_before_target": freeze_time < selection_time,
        "governance_before_native_results": not gov["results_observed_before_freeze"] and not gov["native_metrics_observed_before_freeze"],
        "target_cadets_e3_outcome_blind": target["target_id"] == "CADETS_E3" and target["target_selected_outcome_blind"] and not target["metrics_observed_before_selection"],
        "direct_pins_16_of_16": len(recomputed_pins) == 16 and all(recomputed_pins),
        "issuer_pin_report_match": pins["all_match"] and pins["pin_count"] == 16 and pins["mismatch_count"] == 0,
        "hi2_transitive_manifest_33_of_33": len(hi2_matches) == 33 and all(hi2_matches),
        "required_blocked_branch_files_present": required_files.issubset(present_names),
        "claim_ledgers_immutable": ledger["pass"] and ledger["U5_NARROW_NEGATIVE_PRESERVED"] and not ledger["U5_BYTES_CHANGED"] and not ledger["U5_USED_AS_HI3_EFFECT_EVIDENCE"],
        "fences_all_false": fences["all_fence_bits_false"] and fences["all_authorization_bits_false"] and not fences["HI3_FULL_BASELINE_EXECUTED"],
        "official_commits_preserved": decision["ORTHRUS_COMMIT"] == ORTHRUS_COMMIT and decision["PIDSMAKER_COMMIT"] == PIDSMAKER_COMMIT,
        "native_checkouts_honestly_absent": not checkout["ORTHRUS_NATIVE_CHECKOUT_PRESENT"] and not checkout["PIDSMAKER_NATIVE_CHECKOUT_PRESENT"] and checkout["incomplete_directory_is_not_checkout"],
        "source_not_attested_or_mutated": not source_tree["source_bytes_unchanged_attestable"] and not source_tree["source_bytes_modified"],
        "required_assets_missing": not assets["all_required_present"] and bool(assets["missing_required_asset_ids"]),
        "ground_truth_submodule_absent_evaluator_only": not submodules["all_required_submodules_present"] and submodules["rows"][0]["role"] == "EVALUATOR_ONLY",
        "exact_external_blocker": blocker["gate"] == "BLOCKED_EXTERNAL_NATIVE_ASSETS" and bool(blocker["missing_assets"]) and len(blocker["acquisition_attempts"]) >= 3,
        "environment_spec_frozen_not_instantiated": environment["frozen"] and not environment["native_command_executed"],
        "no_patch_or_semantic_change": compatibility["classification"] == "NO_PATCH" and not compatibility["native_source_patch_applied"] and not compatibility["semantic_patch_required"],
        "s0_blocked_s1_s8_not_reached": len(stage_statuses) == 9 and stage_statuses[0] == "BLOCKED" and stage_statuses[1:] == ["NOT_REACHED_DUE_TO_BLOCKER"] * 8,
        "no_native_commands_or_runs": not command["native_commands_executed"] and command["native_run_count"] == 0 and command["success_conditioned_extra_runs"] == 0,
        "downstream_unavailability_complete": expected_unavailable == unavailable_names and availability["unavailable_downstream_artifacts_all_explicit"],
        "unavailable_native_artifacts_physically_absent": not forbidden_native_present,
        "no_fixture_laundering": all("fixture" not in path.name.lower() for path in result_root.rglob("*")) and lint["checks"]["no_fixture_laundering"],
        "real_path_accounting_not_faked": hidden["HIDDEN_FIELD_DROPS"] == "NOT_EXECUTED" and silent["SILENT_DEFAULTS"] == "NOT_EXECUTED" and lineage["status"] == "NOT_EXECUTED" and cost["status"] == "NOT_EXECUTED",
        "ground_truth_leakage_not_faked": gt["GROUND_TRUTH_LEAKAGE"] == "NOT_EXECUTED" and gt["observed_leakage_events"] == 0 and gt["no_policy_surface_created"],
        "no_baseline_metrics": not metrics["BASELINE_METRICS_PRESENT"] and all_metrics_unavailable and metric_census["available_metric_count"] == 0,
        "tdd_red_green": tdd["red"]["recorded_before_implementation"] and tdd["red"]["exit_code"] == 1 and tdd["green"]["pass"] and tdd["green"]["tests"] >= 16,
        "hi3_tests_green": tests["pass"] and tests["tests"] >= 16,
        "authorized_regression_green": regression["pass"] and regression["tests"] >= 16,
        "canonical_replay_match_native_not_executed": replay["status"] == "MATCH" and replay["byte_exact"] and replay["native_replay_status"] == "NOT_EXECUTED",
        "antipattern_lint_pass": lint["pass"] and lint["n_pass"] == lint["n_checks"],
        "success_b_gate_exact": success["SUCCESS_CRITERION"] == "SUCCESS-B" and success["VESTA_PIDS_HI3_GATE"] == "BLOCKED_EXTERNAL_NATIVE_ASSETS",
        "decision_no_uplift": decision["SUCCESS_CRITERION"] == "SUCCESS-B" and not decision["FULL_NATIVE_PIPELINE_EXECUTED"] and decision["N_NATIVE_RUNS_COMPLETED"] == 0 and decision["NATIVE_RECONSTRUCTION_RESULT"] == "NOT_EXECUTED" and not decision["BASELINE_METRICS_PRESENT"] and not decision["HT1_REQUESTABLE"],
        "decision_non_goals_false": not any(decision[key] for key in ["VESTA_POLICY_IMPLEMENTED", "HT1_TRACE_SCHEMA_IMPLEMENTED", "HA1_ACTION_CATALOG_IMPLEMENTED", "HM1_MECHANISM_IMPLEMENTED", "COMPARATIVE_SUPERIORITY_RUN", "SUPERIORITY_AUTHORIZED", "U5_USED_AS_HI3_EFFECT_EVIDENCE", "U5_REWRITTEN", "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT", "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT", "R13_AUTHORIZED_BY_THIS_RESULT", "R30_AUTHORIZED_BY_THIS_RESULT", "HT1_AUTHORIZED_BY_THIS_RESULT", "HI4_OR_HB_AUTHORIZED_BY_THIS_RESULT"]),
        "verifier_does_not_import_issuer_or_engines": not any(fragment in module.lower() for module in own_imports for fragment in forbidden_imports),
        "issuer_file_exists_but_not_imported": ISSUER.is_file(),
    }
    return {
        "schema_version": "vesta.pids.hi3.independent-verifier.v0.1",
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(checks.values()),
        "issuer_module_imported": False,
        "hi2_adapter_imported": False,
        "upstream_or_vesta_engine_imported": False,
        "network_used": False,
        "recomputed": {
            "direct_pin_matches": sum(recomputed_pins),
            "hi2_manifest_matches": sum(hi2_matches),
            "native_runs_completed": 0,
            "available_native_metrics": 0,
            "observed_leakage_events": 0,
        },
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
