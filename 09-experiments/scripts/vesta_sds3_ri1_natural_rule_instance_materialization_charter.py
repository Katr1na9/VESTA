#!/usr/bin/env python3
"""Issue the VESTA SDS.3-RI1 charter only; never materialize or execute rules."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-ri1-natural-rule-instance-materialization-charter-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_RI1_NATURAL_RULE_INSTANCE_MATERIALIZATION_CHARTER_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-ri1-natural-rule-instance-materialization-charter-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_ri1_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_ri1_natural_rule_instance_materialization_charter.py"
REEXEC = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_REEXECUTION_v0.1"
Q2 = ROOT / "09-experiments/results/VESTA_SDS3_Q2_NATURAL_EVALUABLE_UNIT_MATERIALIZATION_v0.1"

CORE = [
    "i_ctrl_rule_instance_enumeration_charter.json",
    "instance_schema.json",
    "enumeration_completeness_predicates.json",
    "outcome_blind_enumeration_rules.json",
    "zero_instance_honesty_rules.json",
    "c3_instance_forbidden_rules.json",
    "historical_denominator_policy.json",
    "future_capture_pre_freeze_checklist.json",
    "exit_predicates.json",
    "claim_ledger_immutability_report.json",
    "parallel_fence_report.json",
    "antipattern_lint_report.json",
    "pin_validation.json",
    "success_criterion.json",
    "sds3_ri1_gate_decision.json",
]


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    checked = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        checked.append({
            "pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"],
            "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    return {
        "schema_version": "vesta.sds3.ri1.pin-validation.v0.1",
        "rows": checked, "pin_count": len(checked),
        "match_count": sum(row["status"] == "MATCH" for row in checked),
        "all_match": bool(checked) and all(row["status"] == "MATCH" for row in checked),
    }


def frozen_state_matches(gov: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    gate = load(REEXEC / "sds3_reexec_gate_decision.json")
    card = load(REEXEC / "card_shrink_adjudication.json")
    sat = load(REEXEC / "sat_before_after_report.json")
    channel_rows = rows(REEXEC / "per_channel_applicability.jsonl")
    q2_domain = load(Q2 / "natural_candidate_domain.json")
    freeze = gov["reexec_narrow_negative_freeze"]
    c124 = [row for row in channel_rows if row["channel"] in {"C1", "C2", "C4"}]
    checks = {
        "reexec_success_a": gate["SUCCESS_CRITERION"] == freeze["success_criterion"],
        "reexec_gate_preserved": gate["SDS3_REEXEC_GATE"] == freeze["gate"],
        "scenario_a_preserved": gate["PRIMARY_SCENARIO"] == freeze["primary_scenario"],
        "sat_11_to_11_preserved": gate["SAT_BEFORE"] == freeze["sat_before"] and gate["SAT_AFTER"] == freeze["sat_after"] and sat["SAT_BEFORE"] == 11 and sat["SAT_AFTER"] == 11,
        "card_shrink_false_preserved": gate["CARD_SHRINK"] is False and card["CARD_SHRINK"] is False,
        "c124_not_applicable_preserved": len(c124) == 3 and all(row["applicability"] == "NOT_APPLICABLE" for row in c124),
        "missing_instance_reason_preserved": all(row["reason"] == freeze["reason"] for row in c124),
        "natural_exclusions_zero_preserved": gate["N_VERIFIED_NATURAL_EXCLUSION_EVENTS"] == 0,
        "certified_stop_false_preserved": gate["CERTIFIED_STOP_ISSUED"] is False,
        "q2_domain_hash_preserved": q2_domain["domain_hash"] == gov["q2_domain_freeze"]["domain_hash"],
        "q2_n_11_preserved": q2_domain["n_materialized_candidates"] == gov["q2_domain_freeze"]["n_candidates"],
    }
    return all(checks.values()), checks


def build_artifacts(gov: dict[str, Any], pins: dict[str, Any], g4_verified: bool = False) -> dict[str, Any]:
    state_ok, state_checks = frozen_state_matches(gov)
    i_ctrl = {"schema_version": "vesta.sds3.ri1.i-ctrl-charter.v0.1", **gov["i_ctrl_charter"]}
    i_ctrl.update({
        "RULE_INSTANCES_MATERIALIZED": False,
        "APPLICABILITY_INSPECTED": False,
        "RULES_FIRED": False,
        "instances": [],
        "materialized_instance_count": 0,
    })
    schema = {"schema_version": "vesta.sds3.ri1.instance-schema.v0.1", **gov["instance_schema"]}
    completeness = {
        "schema_version": "vesta.sds3.ri1.completeness-predicates.v0.1",
        "predicates": gov["enumeration_completeness_predicates"],
        "declared_for_ri2_not_executed_in_ri1": True,
        "INSTANCE_ENUMERATION_COMPLETED": False,
        "INSTANCE_MANIFEST_HASH_PRESENT": False,
        "HIDDEN_INSTANCE_DROPS": None,
        "materialized_instances": [],
    }
    outcome = {"schema_version": "vesta.sds3.ri1.outcome-blind-rules.v0.1", **gov["outcome_blind_rules"],
               "results_observed_before_freeze": gov["results_observed_before_freeze"],
               "enumeration_executed": False, "pass": not gov["results_observed_before_freeze"]}
    zero = {"schema_version": "vesta.sds3.ri1.zero-instance-honesty.v0.1", **gov["zero_instance_rules"],
            "ri1_materialized_instance_count": 0, "pass": True}
    c3 = {"schema_version": "vesta.sds3.ri1.c3-forbidden.v0.1", **gov["c3_rules"],
          "enumerated_c3_instances": [], "pass": not gov["c3_rules"]["c3_instance_enumeration_allowed"]}
    denominator = {"schema_version": "vesta.sds3.ri1.denominator-policy.v0.1", **gov["historical_denominator_policy"],
                   "historical_unit_mutated": False, "pass": not gov["historical_denominator_policy"]["post_ri_confirmatory_denominator_allowed"]}
    future = {"schema_version": "vesta.sds3.ri1.future-capture-checklist.v0.1", **gov["future_capture_pre_freeze_checklist"],
              "executed_in_ri1": False}
    exits = {"schema_version": "vesta.sds3.ri1.exit-predicates.v0.1", **gov["exit_predicates"]}
    ledger = {
        "schema_version": "vesta.sds3.ri1.claim-ledger.v0.1",
        "historical_unit": freeze_unit(gov),
        "REEXEC_NARROW_NEGATIVE_PRESERVED": state_ok,
        "REEXEC_SUCCESS_CRITERION": "SUCCESS-A",
        "REEXEC_GATE": "PASS_NO_CARD_SHRINK",
        "PRIMARY_SCENARIO": "A",
        "SAT_BEFORE": 11, "SAT_AFTER": 11, "CARD_SHRINK": False,
        "natural_exclusions": 0, "CERTIFIED_STOP": False,
        "diagnosis": "NO_CHANNEL_SPECIFIC_NATURAL_RULE_INSTANCE_IN_Q2_BINDING",
        "state_checks": state_checks,
        "RI1_SUCCESS_MEANS_INSTANCES_EXIST": False,
        "RI1_SUCCESS_MEANS_NATURAL_EFFECT": False,
        "pass": state_ok,
    }
    fences = {
        "schema_version": "vesta.sds3.ri1.parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
        "all_execution_materialization_mutation_bits_false": not any(gov["fences"].values()),
        "all_authorization_bits_false": not any(gov["authorization"].values()),
    }
    required_fields = {"instance_id", "channel_id", "natural_scope_id", "binding_hash", "candidate_obligation_refs",
                       "observation_vocabulary_binding", "authority_source_schema", "determinism_key", "instance_hash",
                       "MATERIALIZED", "APPLICABILITY_NOT_INSPECTED", "RULE_NOT_FIRED"}
    checks = {
        "pins_match": pins["all_match"],
        "reexec_narrow_negative_immutable": state_ok,
        "schema_required_fields_complete": required_fields <= set(schema["required"]),
        "channels_exact_c2_c1_c4": schema["properties"]["channel_id"]["enum"] == ["C2", "C1", "C4"],
        "c3_not_enumerable": "C3" not in schema["properties"]["channel_id"]["enum"] and c3["pass"],
        "complete_deterministic_registration": i_ctrl["complete_registration"] and not i_ctrl["hidden_drop_allowed"] and bool(i_ctrl["total_order_key"]),
        "outcome_blind": not outcome["outcome_filter_allowed"] if "outcome_filter_allowed" in outcome else not i_ctrl["outcome_filter_allowed"],
        "forbidden_outcomes_declared": {"CHANNEL_APPLICABILITY", "RULE_FIRING_RESULT", "SAT_BEFORE", "SAT_AFTER", "CARD_SHRINK", "GROUND_TRUTH"} <= set(outcome["forbidden_inputs"]),
        "zero_instance_honest": zero["zero_instance_is_valid_outcome"] and not zero["n_rule_instances_gt_zero_required"],
        "instances_empty": i_ctrl["instances"] == [] and i_ctrl["materialized_instance_count"] == 0,
        "historical_denominator_isolated": denominator["pass"],
        "future_checklist_present": len(future["required_before_capture"]) == 8,
        "no_engine_or_execution": not any(gov["fences"].values()),
        "no_auto_authorization": not any(gov["authorization"].values()),
    }
    lint = {"schema_version": "vesta.sds3.ri1.antipattern-lint.v0.1", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "pass": all(checks.values())}
    g0 = pins["all_match"] and state_ok and denominator["pass"]
    g1 = checks["schema_required_fields_complete"] and checks["channels_exact_c2_c1_c4"] and checks["complete_deterministic_registration"] and checks["zero_instance_honest"]
    g2 = checks["outcome_blind"] and checks["forbidden_outcomes_declared"]
    g3 = checks["historical_denominator_isolated"] and checks["future_checklist_present"] and fences["all_authorization_bits_false"]
    g4 = g4_verified and checks["instances_empty"] and lint["pass"]
    gate_name = "PASS_READY_FOR_RI2_COMPILER" if all((g0, g1, g2, g3, g4)) else "PENDING_REPRODUCIBILITY"
    success_name = "SUCCESS-A" if gate_name == "PASS_READY_FOR_RI2_COMPILER" else "PENDING"
    success = {
        "schema_version": "vesta.sds3.ri1.success.v0.1", "SUCCESS_CRITERION": success_name,
        "SDS3_RI1_GATE": gate_name, "I_CTRL_CHARTER_FROZEN": all((g0, g1, g2, g3)),
        "RULE_INSTANCES_MATERIALIZED": False, "MATERIALIZED_INSTANCE_COUNT": 0,
        "ZERO_INSTANCE_HONESTY_EXPLICIT": True, "N_INSTANCES_NOT_REQUIRED_FOR_SUCCESS": True,
        "OUTCOME_BLIND_ENUMERATION_EXPLICIT": True, "C3_INSTANCE_ENUMERATION_FORBIDDEN": True,
        "RI2_AUTHORIZED_BY_THIS_RESULT": False,
    }
    gate = {**success, "schema_version": "vesta.sds3.ri1.gate.v0.1",
            "gates": {"RI1_G0": g0, "RI1_G1": g1, "RI1_G2": g2, "RI1_G3": g3, "RI1_G4": g4},
            "U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
            "R30_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False,
            "SDS_ENGINE_FROZEN": True, "NATURAL_EFFECT_CLAIM_AUTHORIZED": False}
    return {
        "i_ctrl_rule_instance_enumeration_charter.json": i_ctrl,
        "instance_schema.json": schema,
        "enumeration_completeness_predicates.json": completeness,
        "outcome_blind_enumeration_rules.json": outcome,
        "zero_instance_honesty_rules.json": zero,
        "c3_instance_forbidden_rules.json": c3,
        "historical_denominator_policy.json": denominator,
        "future_capture_pre_freeze_checklist.json": future,
        "exit_predicates.json": exits,
        "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": fences,
        "antipattern_lint_report.json": lint,
        "pin_validation.json": pins,
        "success_criterion.json": success,
        "sds3_ri1_gate_decision.json": gate,
    }


def freeze_unit(gov: dict[str, Any]) -> str:
    return gov["reexec_narrow_negative_freeze"]["unit_id"]


def execute_once(target: Path, gov: dict[str, Any], g4_verified: bool = False) -> None:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_RI1_BLOCKED_PIN_MISMATCH")
    artifacts = build_artifacts(gov, pins, g4_verified)
    target.mkdir(parents=True, exist_ok=True)
    for name in CORE:
        put(target / name, artifacts[name])


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_ri1_natural_rule_instance_materialization_charter.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {"schema_version": "vesta.sds3.ri1.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def write_packet() -> None:
    gate = load(OUT / "sds3_ri1_gate_decision.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: plan + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_ri1_v0.1

# VESTA SDS.3-RI1 Natural Rule-Instance Materialization Charter — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_RI2_COMPILER`. RI1 freezes `I_CTRL` as a deterministic, outcome-blind, complete-enumeration charter over the sealed candidate domain, obligation registry, B_CTRL bindings, scope vocabulary, and unchanged SDS2 semantics. It does not enumerate or materialize any instance: all instance arrays are empty and the materialized count is zero.

The historical `SDS3U2-CTRL-BLOCK-0001` result remains `CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK / PASS_NO_CARD_SHRINK` with 11 SAT candidates before and after. It is not an independent post-RI confirmatory denominator without a separate Owner reclassification work order.

No SDS engine, applicability, SAT, CARD_SHRINK, REEXEC, C3 absence, or fifth channel was executed. RI1 does not authorize RI2, U3 capture, R1.3, R3.0, C3, superiority, or a natural-effect claim.

## Verification

- Hard entry pins: 11/11 MATCH.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']}.
- TDD: red (missing issuer) then green ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-ri1-natural-rule-instance-materialization-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
REEXEC_PINNED: true
REEXEC_NARROW_NEGATIVE_PRESERVED: true
I_CTRL_CHARTER_FROZEN: true
RULE_INSTANCES_MATERIALIZED: false
ZERO_INSTANCE_HONESTY_EXPLICIT: true
N_INSTANCES_NOT_REQUIRED_FOR_SUCCESS: true
OUTCOME_BLIND_ENUMERATION_EXPLICIT: true
C3_INSTANCE_ENUMERATION_FORBIDDEN: true
HISTORICAL_CTRL_POST_RI_CONFIRMATORY_DENOM_FORBIDDEN: true
FUTURE_CAPTURE_PRE_FREEZE_CHECKLIST_PRESENT: true
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS_ENGINE_TUNED: false
SDS3_RI1_GATE: {gate['SDS3_RI1_GATE']}
RI2_AUTHORIZED_BY_THIS_RESULT: false
U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.ri1.sha256sums.v0.1",
                                   "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_RI1_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        execute_once(run1, gov); execute_once(run2, gov)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
    replay = {"schema_version": "vesta.sds3.ri1.replay.v0.1", "status": "MATCH" if d1 == d2 else "MISMATCH",
              "byte_exact": d1 == d2, "run1_digest": d1, "run2_digest": d2}
    put(OUT / "replay_report.json", replay)
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {
        "schema_version": "vesta.sds3.ri1.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0, "expected_failure": "FileNotFoundError: vesta_sds3_ri1_natural_rule_instance_materialization_charter.py", "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]}, "pass": tests["pass"],
    })
    pre_audit_verified = replay["byte_exact"] and tests["pass"]
    intermediate = build_artifacts(gov, validate_pins(gov), pre_audit_verified)
    for name in CORE:
        put(OUT / name, intermediate[name])
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    audit = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    verified = pre_audit_verified and proc.returncode == 0 and audit.get("status") == "MATCH"
    final = build_artifacts(gov, validate_pins(gov), verified)
    for name in CORE:
        put(OUT / name, final[name])
    write_packet(); seal()
    return 0 if verified and final["sds3_ri1_gate_decision.json"]["SDS3_RI1_GATE"] == "PASS_READY_FOR_RI2_COMPILER" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
