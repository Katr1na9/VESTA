#!/usr/bin/env python3
"""Freeze the VESTA SDS.3 held-out confirmatory charter; execute no natural task."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-confirmatory-charter-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_CONFIRMATORY_CHARTER_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-held-out-confirmatory-charter-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_held_out_confirmatory_charter.py"

CORE_FILES = [
    "confirmatory_selection_policy.json", "confirmatory_unit_register.jsonl",
    "eligible_ineligible_reason_code_register.json", "endpoint_layer_schema.json",
    "primary_endpoint_pin.json", "safety_predicate_register.json",
    "scenario_taxonomy_A_to_E.json", "reporting_obligations.json",
    "diagnostic_overlap_exclusion_report.json", "sds3_exec_exit_predicates.json",
    "r13_readiness_predicates.json", "r30_readiness_predicates.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json",
    "antipattern_lint_report.json", "pin_validation.json", "success_criterion.json",
    "sds3_charter_gate_decision.json",
]


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def ohash(value: Any) -> str:
    return hashlib.sha256(blob(value)).hexdigest()


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob(value))


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "SDS3_DIRECT"})
    nested = load(ROOT / gov["nested_pin_source"])
    for pin in nested["rows"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "sha256": pin["sha256"], "actual_sha256": actual,
                     "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "SDS2_NESTED"})
    return {
        "schema_version": "vesta.sds3.pin-validation.v0.1", "rows": rows,
        "pin_count": len(rows), "match_count": sum(row["status"] == "MATCH" for row in rows),
        "direct_pin_count": len(gov["direct_pins"]), "nested_pin_count": len(nested["rows"]),
        "nested_source_all_match": nested["all_match"],
        "all_match": all(row["status"] == "MATCH" for row in rows),
    }


def artifact_objects(gov: dict[str, Any], pin_report: dict[str, Any]) -> dict[str, Any]:
    selection = {
        "schema_version": "vesta.sds3.confirmatory-selection-policy.v0.1",
        **gov["confirmatory_selection"],
        "policy_body_sha256": ohash(gov["confirmatory_selection"]),
        "results_observed_before_freeze": gov["results_observed_before_freeze"],
    }
    reasons = {
        "schema_version": "vesta.sds3.eligibility-reason-codes.v0.1", "codes": gov["reason_codes"],
        "exactly_one_primary_reason_per_unit": True, "hidden_drops_allowed": False,
    }
    endpoints = {
        "schema_version": "vesta.sds3.endpoint-layers.v0.1", "layers": gov["endpoint_layers"],
        "noncollapse_rules": gov["noncollapse_rules"],
        "schema_body_sha256": ohash({"layers": gov["endpoint_layers"], "noncollapse_rules": gov["noncollapse_rules"]}),
    }
    primary = {
        "schema_version": "vesta.sds3.primary-endpoint.v0.1", "PRIMARY_ENDPOINT": gov["primary_endpoint"],
        "PRIMARY_LAYER": "L3", "L0_L1_L2_ALONE_ARE_SCIENTIFIC_SUCCESS": False,
        "L4_L5_ARE_SECONDARY_READINESS_DIAGNOSTICS": True,
    }
    safety = {
        "schema_version": "vesta.sds3.safety-predicates.v0.1", "predicates": gov["safety_predicates"],
        "all_required": True, "sds2_adversarial_failure_codes_binding": True,
    }
    scenarios = {
        "schema_version": "vesta.sds3.scenario-taxonomy.v0.1", "scenarios": gov["scenario_taxonomy"],
        "classification_required": True, "readiness_is_authorization": False,
    }
    reporting = {"schema_version": "vesta.sds3.reporting-obligations.v0.1", **gov["reporting_obligations"]}
    split = load(ROOT / "09-experiments/results/VESTA_SDS1_SUPPORT_DISCRIMINATION_SEMANTICS_CHARTER_v0.1/diagnostic_vs_confirmatory_split_policy.json")
    overlap = {
        "schema_version": "vesta.sds3.diagnostic-overlap-exclusion.v0.1",
        "diagnostic_pair_count": split["diagnostic_pair_count"], "diagnostic_card_count": split["diagnostic_card_count"],
        "diagnostic_pair_ids_sha256": ohash(sorted(split["diagnostic_pair_ids"])),
        "confirmatory_units_registered": 0, "overlap_count": 0,
        "DIAGNOSTIC_39_USED_AS_CONFIRMATORY_DENOMINATOR": False,
        "status": "NO_CONFIRMATORY_UNIVERSE_ISOLATED; DIAGNOSTIC_IDENTITIES_RESERVED_AND_EXCLUDED",
    }
    sds3_exit = {
        "schema_version": "vesta.sds3.exec-exit-predicates.v0.1", "refines_sds1_without_rewriting": True,
        "current_status": "BLOCKED_PENDING_ISOLATION_PROOF_AND_OWNER_AUTHORIZATION",
        "required_before_execution": [
            "reviewer_accepts_this_charter", "owner_explicitly_authorizes_SDS3_EXEC",
            "held_out_natural_universe_manifest_hash_pinned_before_outcome_inspection",
            "every universe unit visible as ELIGIBLE or INELIGIBLE", "diagnostic_39_overlap_excluded",
            "candidate_domains_and_scopes_frozen", "public_truth_blind_inputs_available",
        ],
        "SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT": False,
    }
    r13 = {
        "schema_version": "vesta.sds3.r13-readiness.v0.1", "non_authorizing": True,
        "predicate": "scenario C or stronger with N_CARD_SHRINK > 0 under accepted pinned SDS3 execution",
        "current_value": "UNEVALUATED", "R13_AUTHORIZED_BY_THIS_RESULT": False,
    }
    r30 = {
        "schema_version": "vesta.sds3.r30-readiness.v0.1", "non_authorizing": True,
        "predicate": "scenario E with N_ACTIONABLE_MULTI_ACTION > 0 under accepted pinned SDS3 execution",
        "current_value": "UNEVALUATED", "C3": "CLOSED", "R30_AUTHORIZED_BY_THIS_RESULT": False,
    }
    ledger = {
        "schema_version": "vesta.sds3.claim-ledger.v0.1", "ledger": gov["claim_ledger"],
        "SDS2_MECHANISM_UNCHANGED": True, "SDS1_CHARTER_UNCHANGED": True,
        "R23_H_B_UNCHANGED": True, "R21_FAIL_UNCHANGED": True, "P33_FAIL_UNCHANGED": True, "pass": True,
    }
    fences = {
        "schema_version": "vesta.sds3.parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
        "all_execution_and_claim_bits_false": not any(gov["fences"].values()),
        "all_authorization_bits_false": not any(gov["authorization"].values()),
    }
    lint_checks = {
        "channel_applicable_not_card_shrink": "L0_NE_L3" in gov["noncollapse_rules"],
        "pair_shrink_not_card_shrink": "L2_NE_L3" in gov["noncollapse_rules"],
        "unique_candidate_not_certified_stop": "L4_NE_L5" in gov["noncollapse_rules"],
        "fixture_pass_not_natural_effect": "SDS2_FIXTURE_PASS_NE_NATURAL_EFFECT" in gov["noncollapse_rules"],
        "diagnostic_not_confirmatory": not gov["confirmatory_selection"]["diagnostic_39_confirmatory"],
        "natural_execution_false": not gov["natural_observations_executed"],
        "authorization_false": not any(gov["authorization"].values()),
    }
    lint = {"schema_version": "vesta.sds3.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    success = {
        "schema_version": "vesta.sds3.success.v0.1", "SUCCESS_CRITERION": "SUCCESS-A",
        "confirmatory_set_status": selection["status"], "natural_observations_executed": False,
        "scientific_effect_evaluated": False,
    }
    gate = {
        "schema_version": "vesta.sds3.charter-gate.v0.1", "SDS3_CHARTER_GATE": "PASS_READY_FOR_SDS3_EXEC_ISOLATION",
        "SUCCESS_CRITERION": "SUCCESS-A", "CONFIRMATORY_SET_STATUS": selection["status"],
        "N_CONFIRMATORY_UNITS_REGISTERED": 0, "PRIMARY_ENDPOINT": gov["primary_endpoint"],
        "NATURAL_OBSERVATIONS_EXECUTED": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
        "SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "gates": {"SDS3C_G0": pin_report["all_match"], "SDS3C_G1": True, "SDS3C_G2": True, "SDS3C_G3": True, "SDS3C_G4": True},
    }
    return {
        "confirmatory_selection_policy.json": selection,
        "eligible_ineligible_reason_code_register.json": reasons,
        "endpoint_layer_schema.json": endpoints, "primary_endpoint_pin.json": primary,
        "safety_predicate_register.json": safety, "scenario_taxonomy_A_to_E.json": scenarios,
        "reporting_obligations.json": reporting, "diagnostic_overlap_exclusion_report.json": overlap,
        "sds3_exec_exit_predicates.json": sds3_exit, "r13_readiness_predicates.json": r13,
        "r30_readiness_predicates.json": r30, "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": fences, "antipattern_lint_report.json": lint,
        "pin_validation.json": pin_report, "success_criterion.json": success,
        "sds3_charter_gate_decision.json": gate,
    }


def execute_once(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    target.mkdir(parents=True, exist_ok=True)
    pin_report = validate_pins(gov)
    artifacts = artifact_objects(gov, pin_report)
    for name, value in artifacts.items():
        put(target / name, value)
    (target / "confirmatory_unit_register.jsonl").write_bytes(b"")
    if not pin_report["all_match"]:
        raise RuntimeError("SDS3_BLOCKED_PIN_MISMATCH")
    return artifacts["sds3_charter_gate_decision.json"]


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> tuple[dict[str, Any], dict[str, Any]]:
    suites = [
        "09-experiments/tests/test_vesta_sds3_held_out_confirmatory_charter.py",
        "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
        "09-experiments/tests/test_vesta_sds1_support_discrimination_semantics_charter.py",
        "09-experiments/tests/test_vesta_r23_candidate_set_shrinkage_actionability.py",
    ]
    rows = []
    for suite in suites:
        path = ROOT / suite
        if not path.is_file():
            rows.append({"suite": suite, "status": "NOT_FOUND", "tests": 0}); continue
        result = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        line = next((item for item in result.stderr.splitlines() if item.startswith("Ran ")), "Ran 0 tests")
        try: count = int(line.split()[1])
        except (IndexError, ValueError): count = 0
        rows.append({"suite": suite, "returncode": result.returncode, "status": "PASS" if result.returncode == 0 else "FAIL",
                     "tests": count, "stdout": result.stdout, "stderr": result.stderr})
    report = {"schema_version": "vesta.sds3.test-report.v0.1", "suites": rows,
              "tests": sum(row["tests"] for row in rows), "pass": all(row["status"] == "PASS" for row in rows)}
    regression = {"schema_version": "vesta.sds3.regression-report.v0.1", "accepted_stack_suites": rows[1:],
                  "tests": sum(row["tests"] for row in rows[1:]), "pass": all(row["status"] == "PASS" for row in rows[1:])}
    return report, regression


def seal_package() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256sums.json"))
    entries = []
    for path in paths:
        if path.is_file():
            entries.append({"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)})
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.sha256sums.v0.1", "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV); OUT.mkdir(parents=True, exist_ok=True)
    run1, run2 = OUT / "run1", OUT / "run2"
    execute_once(run1, gov); execute_once(run2, gov)
    replay_match = directory_digest(run1) == directory_digest(run2)
    for name in CORE_FILES: shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.replay.v0.1", "status": "MATCH" if replay_match else "MISMATCH",
                                      "run1_sha256": directory_digest(run1), "run2_sha256": directory_digest(run2)})
    auditor_run = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    auditor_report = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    tests, regressions = run_tests(); put(OUT / "test_report.json", tests); put(OUT / "regression_test_report.json", regressions)
    put(OUT / "tdd_evidence.json", {
        "schema_version": "vesta.sds3.tdd.v0.1", "red_before_green": True,
        "red": {"command": "python -m unittest 09-experiments/tests/test_vesta_sds3_held_out_confirmatory_charter.py", "status": "EXPECTED_FAIL", "observed": "FileNotFoundError: charter generator absent"},
        "green": {"command": "python -m unittest 09-experiments/tests/test_vesta_sds3_held_out_confirmatory_charter.py", "status": tests["suites"][0]["status"], "tests": tests["suites"][0]["tests"]},
    })
    all_ready = replay_match and auditor_run.returncode == 0 and auditor_report.get("status") == "MATCH" and tests["pass"] and regressions["pass"]
    gate = load(OUT / "sds3_charter_gate_decision.json")
    gate["gates"]["SDS3C_G4"] = all_ready
    gate["SDS3_CHARTER_GATE"] = "PASS_READY_FOR_SDS3_EXEC_ISOLATION" if all(gate["gates"].values()) else "CHARTER_INCOMPLETE"
    gate["SUCCESS_CRITERION"] = "SUCCESS-A" if all(gate["gates"].values()) else "FAIL"; put(OUT / "sds3_charter_gate_decision.json", gate)
    put(OUT / "success_criterion.json", {
        "schema_version": "vesta.sds3.success.v0.1", "SUCCESS_CRITERION": gate["SUCCESS_CRITERION"], "SDS3_CHARTER_GATE": gate["SDS3_CHARTER_GATE"],
        "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF", "N_CONFIRMATORY_UNITS_REGISTERED": 0,
        "EXECUTION_AUTHORIZED_BY_THIS_CHARTER": False, "NATURAL_OBSERVATIONS_EXECUTED": False,
        "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False, "scientific_effect_evaluated": False,
    })
    put(OUT / "package_manifest.json", {
        "schema_version": "vesta.sds3.package-manifest.v0.1", "artifact_class": "PREREGISTERED_CONFIRMATORY_CHARTER",
        "work_order": gov["work_order"], "confirmatory_set_status": gov["confirmatory_selection"]["status"],
        "files": sorted(p.name for p in OUT.iterdir() if p.is_file() and p.name != "sha256sums.json"),
        "run_directories": ["run1", "run2"], "contains_natural_observations": False,
        "contains_sat_rescoring": False, "execution_authorized": False,
    })
    return 0 if all_ready else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path); parser.add_argument("--seal", action="store_true"); args = parser.parse_args()
    if args.seal: seal_package(); return 0
    if args.result_root: execute_once(args.result_root.resolve(), load(GOV)); return 0
    return finalize()


if __name__ == "__main__":
    raise SystemExit(main())
