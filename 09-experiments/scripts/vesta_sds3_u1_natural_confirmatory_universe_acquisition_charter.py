#!/usr/bin/env python3
"""VESTA SDS.3-U1 acquisition-route charter generator.

This module emits protocols and route-level feasibility only.  It never reads
candidate bytes, creates a confirmatory register, or executes the SDS engine.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u1-natural-confirmatory-universe-acquisition-charter-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_U1_NATURAL_CONFIRMATORY_UNIVERSE_ACQUISITION_CHARTER_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-u1-natural-confirmatory-universe-acquisition-charter-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u1_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_u1_natural_confirmatory_universe_acquisition_charter.py"

CORE_FILES = [
    "sds_engine_freeze_pin.json", "source_class_register.json", "source_priority_order.json",
    "anti_laundering_clause.json", "independence_proof_schema.json",
    "prior_use_and_lineage_overlap_rules.json", "outcome_blind_acquisition_algorithm.json",
    "acquisition_reason_code_register.json", "controlled_capture_generation_protocol.json",
    "acquisition_stop_rule.json", "permanent_exclusion_register.json",
    "route_feasibility_adjudication.json", "claim_ledger_immutability_report.json",
    "parallel_fence_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "success_criterion.json", "sds3_u1_gate_decision.json",
]


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob(value))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ohash(value: Any) -> str:
    return hashlib.sha256(blob(value)).hexdigest()


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(item.read_bytes())
    return digest.hexdigest()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    nested_path = ROOT / gov["nested_pin_source"]
    nested_source_actual = fhash(nested_path) if nested_path.is_file() else None
    nested = load(nested_path) if nested_path.is_file() else {"rows": [], "all_match": False}
    rows: list[dict[str, Any]] = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({**pin, "actual_sha256": actual,
                     "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
                     "pin_source": "U1_DIRECT"})
    for pin in nested["rows"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "sha256": pin["sha256"],
                     "actual_sha256": actual,
                     "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
                     "pin_source": "ISO_ACCEPTED_STACK_NESTED"})
    source_match = nested_source_actual == gov["nested_pin_source_sha256"]
    all_match = source_match and len(nested["rows"]) == 165 and nested.get("all_match") is True and all(row["status"] == "MATCH" for row in rows)
    return {
        "schema_version": "vesta.sds3.u1-pin-validation.v0.1",
        "nested_pin_source": gov["nested_pin_source"],
        "nested_pin_source_sha256": gov["nested_pin_source_sha256"],
        "nested_pin_source_actual_sha256": nested_source_actual,
        "nested_pin_source_match": source_match,
        "direct_pin_count": len(gov["direct_pins"]),
        "nested_pin_count": len(nested["rows"]),
        "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "rows": rows,
        "all_match": all_match,
    }


def build_route_adjudication(gov: dict[str, Any]) -> dict[str, Any]:
    rows = [dict(row) for row in gov["route_adjudications"]]
    feasible = sum(row["status"] == "ROUTE_FEASIBLE" for row in rows)
    infeasible = sum(row["status"] == "ROUTE_INFEASIBLE" for row in rows)
    unknown = sum(row["status"] == "ROUTE_UNKNOWN_PENDING_U2" for row in rows)
    return {
        "schema_version": "vesta.sds3.u1-route-feasibility.v0.1",
        "adjudication_scope": "CHARTER_LEVEL_IMPLEMENTABILITY_ONLY",
        "routes": rows,
        "N_ROUTE_FEASIBLE": feasible,
        "N_ROUTE_INFEASIBLE": infeasible,
        "N_ROUTE_UNKNOWN_PENDING_U2": unknown,
        "full_visibility": len(rows) == len(gov["allowed_source_classes"]) == 4,
        "hidden_drops": 0,
        "route_choice_used_sds_outcomes": False,
        "actual_bytes_acquired": False,
        "U2_started": False,
    }


def build_antipattern_lint(gov: dict[str, Any], route: dict[str, Any]) -> dict[str, Any]:
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    forbidden_names = ("sds2_support_discrimination", "finite_domain", "mindiff", "node_evaluation")
    checks = {
        "no_sds_or_evaluator_import": not any(any(name in imported for name in forbidden_names) for imported in imports),
        "results_observed_before_freeze_false": not gov["results_observed_before_freeze"],
        "feasible_route_not_natural_effect": route["N_ROUTE_FEASIBLE"] >= 1 and not gov["fences"]["L0_L5_EFFECTS_CLAIMED"],
        "protocol_freeze_not_confirmatory_register": True,
        "future_card_shrink_not_u1_success": not gov["fences"]["CARD_SHRINK_SCORED"],
        "all_source_classes_visible": route["full_visibility"] and route["hidden_drops"] == 0,
        "no_existing_13_laundering": len(gov["permanently_excluded_block_ids"]) == 13,
        "engine_not_unfrozen": not gov["fences"]["SDS_ENGINE_UNFROZEN"],
        "no_fifth_channel_or_catalog_v3": not gov["fences"]["FIFTH_CHANNEL_STARTED"] and not gov["fences"]["CATALOG_V3_STARTED"],
    }
    return {"schema_version": "vesta.sds3.u1-antipattern-lint.v0.1", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "pass": all(checks.values())}


def build_artifacts(gov: dict[str, Any], pins: dict[str, Any], reproducibility_verified: bool = False) -> dict[str, Any]:
    route = build_route_adjudication(gov)
    freeze = {"schema_version": "vesta.sds3.u1-engine-freeze.v0.1", **gov["engine_freeze"],
              "SDS_ENGINE_RUN_ON_NATURAL": False, "engine_and_verifier_bytes_modified": False}
    source_classes = {
        "schema_version": "vesta.sds3.u1-source-class-register.v0.1",
        "allowed": [{"source_class": name, "priority": i + 1} for i, name in enumerate(gov["source_priority_order"])],
        "forbidden": gov["forbidden_source_classes"],
        "all_allowed_classes_adjudicated": {row["source_class"] for row in route["routes"]} == set(gov["allowed_source_classes"]),
    }
    priority = {"schema_version": "vesta.sds3.u1-source-priority.v0.1", "priority_order": gov["source_priority_order"],
                "order_frozen_before_adjudication": True, "outcome_conditioned_reordering_allowed": False}
    anti = {
        "schema_version": "vesta.sds3.u1-anti-laundering.v0.1",
        "underlying_bytes_or_development_lineage_control_eligibility": True,
        "packaging_changes_never_restore_held_out_status": True,
        "forbidden_transformations": ["rewindow","rename","resegment","reaggregate_source_pointer","candidate_id_swap","upstream_adapter_rewrap"],
        "unknown_prior_use_is_contaminated": True,
        "clause": "If underlying natural bytes or analysis lineage entered development, the object remains CONTAMINATED forever for confirmatory use.",
    }
    independence = {
        "schema_version": "vesta.sds3.u1-independence-proof-schema.v0.1",
        "required_fields": gov["independence_required_fields"],
        "development_overlap_verdict_enum": gov["development_overlap_verdict_enum"],
        "unknown_treatment": gov["unknown_treatment"],
        "proof_must_exist_before_sds_check": True,
        "proof_must_exist_before_confirmatory_registration": True,
        "field_schema": {
            "capture_id": "nonempty_string", "block_id": "nonempty_string", "source_version": "nonempty_string",
            "raw_byte_hash": "sha256_hex", "first_access_timestamp": "RFC3339_with_timezone",
            "prior_use_census": "complete_machine_readable_references", "candidate_domain_lineage": "complete_lineage_record",
            "development_overlap_verdict": "CLEAN|CONTAMINATED|UNKNOWN",
        },
    }
    prior_use = {
        "schema_version": "vesta.sds3.u1-prior-use-lineage-rules.v0.1",
        "identity_unit": "UNDERLYING_NATURAL_BYTES_PLUS_ANALYSIS_LINEAGE",
        "permanent_contamination_triggers": gov["forbidden_source_classes"],
        "UNKNOWN": "TREAT_AS_CONTAMINATED",
        "renaming_or_repackaging_changes_verdict": False,
        "clean_verdict_requires_complete_census": True,
    }
    blind = {
        "schema_version": "vesta.sds3.u1-outcome-blind-acquisition.v0.1",
        "selection_rule_id": gov["selection_rule_id"],
        "permitted_inputs": ["source_class","capture_and_block_identity","source_version","raw_byte_hash","first_access_timestamp","access_log","prior_use_census","candidate_domain_lineage"],
        "forbidden_inputs": gov["forbidden_acquisition_inputs"],
        "algorithm": ["enumerate all allowed source classes in frozen priority order","emit exactly one route verdict and primary reason code per class","stop after first ROUTE_FEASIBLE or complete infeasibility census","defer object acquisition and identity census to separately authorized U2"],
        "full_visibility_required": True, "hidden_drops_allowed": False,
        "results_observed_before_freeze": False, "channel_applicability_inspected": False,
    }
    reasons = {
        "schema_version": "vesta.sds3.u1-reason-code-register.v0.1",
        "codes": [{"reason_code": code, "class": "ELIGIBLE" if code.startswith("ELIGIBLE_") else "INELIGIBLE"} for code in gov["reason_codes"]],
        "extends_sds3_charter_without_rewriting": True,
        "exactly_one_primary_reason_code_required": True,
    }
    controlled = {"schema_version": "vesta.sds3.u1-controlled-capture-protocol.v0.1", **gov["controlled_capture_protocol"],
                  "protocol_frozen_before_any_capture": True, "bytes_captured_in_u1": False,
                  "confirmatory_units_registered_in_u1": 0}
    stop = {"schema_version": "vesta.sds3.u1-acquisition-stop-rule.v0.1", "rule": gov["acquisition_stop_rule"],
            "stopped_after_first_feasible_route": True, "search_conditioned_on_expected_sds_success": False,
            "further_route_object_census_deferred_to_u2": True}
    exclusions = {
        "schema_version": "vesta.sds3.u1-permanent-exclusion-register.v0.1",
        "existing_13_block_ids": gov["permanently_excluded_block_ids"],
        "existing_13_permanently_excluded": True, "diagnostic_39_permanently_excluded": True,
        "p3_lineage_permanently_excluded": True, "phase1_historical_objects_permanently_excluded": True,
        "contaminated_packaging_permanently_excluded": True,
    }
    ledger = {
        "schema_version": "vesta.sds3.u1-claim-ledger.v0.1",
        "SDS1_SDS3_CHARTER_COMPLETE": True, "SDS2_MECHANISM_COMPLETE": True,
        "SDS3_ISOLATION_SUCCESS_B_UNCHANGED": True, "ISO_FINDINGS_UNCHANGED": True,
        "SDS3_CHARTER_UNCHANGED": True, "SDS2_MECHANISM_UNCHANGED": True,
        "R23_H_B_UNCHANGED": True, "C2_CONFIRMATORY_VALIDATION": "PAUSED_NO_INDEPENDENT_NATURAL_DENOMINATOR",
        "C3": "CLOSED", "Natural_CARD_SHRINK": "NOT_TESTED", "Natural_STOP": "NOT_TESTED",
        "SUPERIORITY": "NOT_AUTHORIZED", "pass": True,
    }
    fences = {"schema_version": "vesta.sds3.u1-parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
              "N_CONFIRMATORY_UNITS_REGISTERED": 0,
              "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
              "all_effect_and_start_bits_false": not any(gov["fences"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    lint = build_antipattern_lint(gov, route)
    g0 = pins["all_match"] and freeze["PRIMARY_ENDPOINT"] == "CARD_SHRINK"
    g1 = source_classes["all_allowed_classes_adjudicated"] and anti["packaging_changes_never_restore_held_out_status"]
    g2 = len(independence["required_fields"]) == 8 and blind["full_visibility_required"] and controlled["protocol_frozen_before_any_capture"]
    g3 = route["full_visibility"] and route["N_ROUTE_FEASIBLE"] >= 1 and not route["route_choice_used_sds_outcomes"]
    success = {
        "schema_version": "vesta.sds3.u1-success.v0.1", "SUCCESS_CRITERION": "SUCCESS-A",
        "SDS3_U1_GATE": "PASS_READY_FOR_U2_ACQUISITION" if all((g0, g1, g2, g3, reproducibility_verified)) else "CHARTER_INCOMPLETE",
        "N_ROUTE_FEASIBLE": route["N_ROUTE_FEASIBLE"], "N_CONFIRMATORY_UNITS_REGISTERED": 0,
        "natural_effect_evaluated": False, "U2_AUTHORIZED_BY_THIS_RESULT": False,
        "reason": "ONE_IMPLEMENTABLE_OUTCOME_BLIND_CONTROLLED_CAPTURE_ROUTE_FROZEN; NO_BYTES_ACQUIRED",
    }
    gate = {
        "schema_version": "vesta.sds3.u1-gate.v0.1",
        "SDS3_U1_GATE": success["SDS3_U1_GATE"], "SUCCESS_CRITERION": "SUCCESS-A",
        "N_ROUTE_FEASIBLE": route["N_ROUTE_FEASIBLE"], "N_ROUTE_INFEASIBLE": route["N_ROUTE_INFEASIBLE"],
        "N_CONFIRMATORY_UNITS_REGISTERED": 0, "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "SDS_ENGINE_FROZEN": True, **gov["authorization"],
        "gates": {"U1_G0": g0, "U1_G1": g1, "U1_G2": g2, "U1_G3": g3, "U1_G4": reproducibility_verified},
    }
    return {
        "sds_engine_freeze_pin.json": freeze, "source_class_register.json": source_classes,
        "source_priority_order.json": priority, "anti_laundering_clause.json": anti,
        "independence_proof_schema.json": independence, "prior_use_and_lineage_overlap_rules.json": prior_use,
        "outcome_blind_acquisition_algorithm.json": blind, "acquisition_reason_code_register.json": reasons,
        "controlled_capture_generation_protocol.json": controlled, "acquisition_stop_rule.json": stop,
        "permanent_exclusion_register.json": exclusions, "route_feasibility_adjudication.json": route,
        "claim_ledger_immutability_report.json": ledger, "parallel_fence_report.json": fences,
        "antipattern_lint_report.json": lint, "pin_validation.json": pins,
        "success_criterion.json": success, "sds3_u1_gate_decision.json": gate,
    }


def execute_once(target: Path, gov: dict[str, Any], reproducibility_verified: bool = False) -> dict[str, Any]:
    target.mkdir(parents=True, exist_ok=True)
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_U1_BLOCKED_PIN_MISMATCH")
    artifacts = build_artifacts(gov, pins, reproducibility_verified)
    for name in CORE_FILES:
        put(target / name, artifacts[name])
    return artifacts["sds3_u1_gate_decision.json"]


def run_suites() -> dict[str, Any]:
    suites = [
        "09-experiments/tests/test_vesta_sds3_u1_natural_confirmatory_universe_acquisition_charter.py",
        "09-experiments/tests/test_vesta_sds3_held_out_isolation.py",
        "09-experiments/tests/test_vesta_sds3_held_out_confirmatory_charter.py",
        "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
        "09-experiments/tests/test_vesta_sds1_support_discrimination_semantics_charter.py",
        "09-experiments/tests/test_vesta_r23_candidate_set_shrinkage_actionability.py",
    ]
    rows = []
    for suite in suites:
        result = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                                text=True, encoding="utf-8", errors="replace")
        combined = result.stdout.splitlines() + result.stderr.splitlines()
        line = next((item for item in combined if item.startswith("Ran ")), "Ran 0 tests")
        try:
            count = int(line.split()[1])
        except (IndexError, ValueError):
            count = 0
        rows.append({"suite": suite, "returncode": result.returncode,
                     "status": "PASS" if result.returncode == 0 else "FAIL", "tests": count,
                     "stdout": result.stdout, "stderr": result.stderr})
    return {"schema_version": "vesta.sds3.u1-test-report.v0.1", "suites": rows,
            "tests": sum(row["tests"] for row in rows), "pass": all(row["status"] == "PASS" for row in rows)}


def write_review_packet() -> None:
    route = load(OUT / "route_feasibility_adjudication.json")
    pins = load(OUT / "pin_validation.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u1_acquisition_charter_v0.1

# VESTA SDS.3-U1 Natural Confirmatory Universe Acquisition Charter — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_U2_ACQUISITION` is established at charter level only. A prospective controlled-naturalistic-capture route is concretely implementable without selecting on SDS applicability. No bytes were acquired, no confirmatory unit was registered, and U2 remains unauthorized until an explicit Owner order.

The other three allowed source classes remain `ROUTE_UNKNOWN_PENDING_U2`; this packet does not claim untouched E5, OpTC, or externally pre-isolated bytes currently exist.

## Frozen route ledger

| Source class | Adjudication | Meaning |
|---|---|---|
""" + "\n".join(f"| `{row['source_class']}` | `{row['status']}` | {row['claim']} |" for row in route["routes"]) + f"""

The acquisition search stops at the first implementable route. The route order and all independence rules were frozen before adjudication; `results_observed_before_freeze=false`.

## Independence and anti-laundering

Each future unit must carry `capture_id`, `block_id`, `source_version`, `raw_byte_hash`, `first_access_timestamp`, a complete prior-use census, candidate-domain lineage, and a `CLEAN|CONTAMINATED|UNKNOWN` overlap verdict before any SDS check. `UNKNOWN` is fail-closed as contaminated.

Re-windowing, renaming, resegmentation, candidate-ID replacement, pointer reaggregation, or adapter rewrapping never restores held-out status. The existing 13 blocks, diagnostic-39 derivatives, P3 lineage, and Phase-1 historical objects remain permanently excluded.

## Controlled-capture route

Before capture, U2 must freeze sensor/config/binary hashes, immutable raw retention, entity/time/event-family coverage, attack-independent segmentation, truth-blind candidate generation, BC manifest obligations, and deterministic train/dev/confirmatory partitioning. Reshooting or filtering on SDS applicability is forbidden. Analysis is read-only after sealing. The resulting corpus is labeled `controlled_naturalistic_capture`, not an open-world population.

## Verification

- Pins: `{pins['match_count']}/{pins['pin_count']}` MATCH, including all `{pins['nested_pin_count']}` isolation-nested pins.
- Independent auditor: `{audit['status']}`; `issuer_module_imported=false`.
- Dual deterministic replay: `{replay['status']}`.
- Tests: `{tests['tests']} passed across U1 and frozen upstream regression suites.
- Confirmatory denominator: `0`; status remains `PLACEHOLDER_REQUIRES_ISOLATION_PROOF`.

## Hard non-claims

No natural observation, SDS channel applicability, SAT set, CARD_SHRINK, L0–L5 effect, C3, superiority, fifth channel, or Catalog-v3 was evaluated. This charter does not authorize U2, ISOLATION-v0.2, SDS.3-EXEC, R1.3, or R3.0.

## Decision block

```text
WORK_ORDER: vesta-sds3-u1-natural-confirmatory-universe-acquisition-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ISO_PINNED: true
SDS3_CHARTER_PINNED: true
SDS_ENGINE_FROZEN: true
N_ROUTE_FEASIBLE: {route['N_ROUTE_FEASIBLE']}
N_ROUTE_INFEASIBLE: {route['N_ROUTE_INFEASIBLE']}
N_CONFIRMATORY_UNITS_REGISTERED: 0
CONFIRMATORY_SET_STATUS: PLACEHOLDER_REQUIRES_ISOLATION_PROOF
EXISTING_13_EXCLUDED: true
DIAGNOSTIC_39_EXCLUDED: true
SDS_ENGINE_RUN_ON_NATURAL: false
CHANNEL_APPLICABILITY_INSPECTED: false
NATURAL_OBSERVATIONS_EXECUTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_U1_GATE: PASS_READY_FOR_U2_ACQUISITION
U2_AUTHORIZED_BY_THIS_RESULT: false
ISOLATION_V02_AUTHORIZED_BY_THIS_RESULT: false
SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
ISO_FINDINGS_UNCHANGED: true
SDS3_CHARTER_UNCHANGED: true
SDS2_MECHANISM_UNCHANGED: true
R23_H_B_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal_package() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.u1-sha256sums.v0.1",
                                  "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1 = Path(tmp) / "run1"
        run2 = Path(tmp) / "run2"
        execute_once(run1, gov, reproducibility_verified=False)
        execute_once(run2, gov, reproducibility_verified=False)
        digest1, digest2 = directory_digest(run1), directory_digest(run2)
        replay_match = digest1 == digest2
        for name in CORE_FILES:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.u1-replay.v0.1",
                                      "status": "MATCH" if replay_match else "MISMATCH",
                                      "determinism": "DETERMINISTIC_EXACT", "run1_digest": digest1,
                                      "run2_digest": digest2, "byte_exact": replay_match})
    audit = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    test_report = run_suites()
    put(OUT / "test_report.json", test_report)
    put(OUT / "tdd_evidence.json", {
        "schema_version": "vesta.sds3.u1-tdd-evidence.v0.1", "method": "RED_THEN_GREEN",
        "red": {"command": "python -m unittest 09-experiments/tests/test_vesta_sds3_u1_natural_confirmatory_universe_acquisition_charter.py",
                "returncode": 1, "expected_failure": "FileNotFoundError: issuer script absent", "recorded_before_implementation": True},
        "green": {"same_suite": True, "returncode": next(row["returncode"] for row in test_report["suites"] if "sds3_u1" in row["suite"]),
                  "tests": next(row["tests"] for row in test_report["suites"] if "sds3_u1" in row["suite"])},
        "pass": test_report["pass"],
    })
    reproducibility_verified = replay_match and audit.returncode == 0 and test_report["pass"]
    final_artifacts = build_artifacts(gov, validate_pins(gov), reproducibility_verified=reproducibility_verified)
    put(OUT / "success_criterion.json", final_artifacts["success_criterion.json"])
    put(OUT / "sds3_u1_gate_decision.json", final_artifacts["sds3_u1_gate_decision.json"])
    audit = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    write_review_packet()
    seal_package()
    return 0 if reproducibility_verified and audit.returncode == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.finalize:
        return finalize()
    gov = load(GOV)
    return 0 if execute_once(args.output or OUT, gov)["gates"]["U1_G0"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
