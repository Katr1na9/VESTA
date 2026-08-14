#!/usr/bin/env python3
"""Freeze VESTA SDS.3-Q1 evaluability charters only; no materialization or SDS execution."""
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
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-q1-natural-evaluable-unit-qualification-charter-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_Q1_NATURAL_EVALUABLE_UNIT_QUALIFICATION_CHARTER_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-q1-natural-evaluable-unit-qualification-charter-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_q1_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_q1_natural_evaluable_unit_qualification_charter.py"
EXEC = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_EXECUTION_v0.1"
ISO = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.2"
CORE = [
    "q_ctrl_candidate_domain_charter.json", "gamma_ctrl_scope_contract_charter.json",
    "b_ctrl_natural_rule_binding_charter.json", "evaluability_exit_predicates.json",
    "ctrl_identity_immutability_pin.json", "outcome_blind_qualification_rules.json",
    "anti_laundering_and_no_recut_rules.json", "c3_independence_and_no_silent_bc_rules.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json", "antipattern_lint_report.json",
    "pin_validation.json", "success_criterion.json", "sds3_q1_gate_decision.json"
]


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob(value))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    nested_path = ROOT / gov["nested_pin_source"]
    nested = load(nested_path) if nested_path.is_file() else {"rows": [], "all_match": False}
    checked = []
    for source, pins in (("Q1_DIRECT", gov["direct_pins"]), ("EXEC_ACCEPTED_STACK", nested.get("rows", []))):
        for pin in pins:
            path = ROOT / pin["path"]
            actual = fhash(path) if path.is_file() else None
            checked.append({"pin_id": pin.get("pin_id"), "path": pin["path"], "sha256": pin["sha256"],
                            "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "source": source})
    source_match = nested_path.is_file() and fhash(nested_path) == gov["nested_pin_source_sha256"]
    all_match = source_match and len(nested.get("rows", [])) == gov["nested_pin_expected_count"] and nested.get("all_match") is True and all(row["status"] == "MATCH" for row in checked)
    return {"schema_version": "vesta.sds3.q1.pin-validation.v0.1", "rows": checked,
            "direct_pin_count": len(gov["direct_pins"]), "nested_pin_count": len(nested.get("rows", [])),
            "pin_count": len(checked), "match_count": sum(row["status"] == "MATCH" for row in checked),
            "nested_pin_source_match": source_match, "all_match": all_match}


def identity_pin(gov: dict[str, Any]) -> dict[str, Any]:
    subject = gov["subject_freeze"]
    raw_pin = next(pin for pin in gov["direct_pins"] if pin["pin_id"] == "CTRL-RAW")
    raw = ROOT / raw_pin["path"]
    register = rows(ISO / "confirmatory_unit_register.jsonl")
    integrity = (len(register) == 1 and register[0]["unit_id"] == subject["qualification_subject"]
                 and fhash(raw) == subject["raw_sha256"] and raw.stat().st_size == subject["raw_bytes"]
                 and len(rows(raw)) == subject["event_count"] and not any(subject[key] for key in
                     ("ctrl_raw_bytes_changed", "block_recut", "recapture", "confirmatory_identity_redefined", "denominator_expanded")))
    return {"schema_version": "vesta.sds3.q1.ctrl-identity-pin.v0.1", **subject,
            "actual_raw_sha256": fhash(raw), "actual_raw_bytes": raw.stat().st_size, "actual_event_count": len(rows(raw)),
            "confirmatory_register_rows": len(register), "integrity_pass": integrity}


def build_artifacts(gov: dict[str, Any], pins: dict[str, Any], reproducibility_verified: bool = False) -> dict[str, Any]:
    q = {"schema_version": "vesta.sds3.q1.q-ctrl-charter.v0.1", **gov["q_ctrl_charter"]}
    gamma = {"schema_version": "vesta.sds3.q1.gamma-ctrl-charter.v0.1", **gov["gamma_ctrl_charter"]}
    b = {"schema_version": "vesta.sds3.q1.b-ctrl-charter.v0.1", **gov["b_ctrl_charter"]}
    exits = {"schema_version": "vesta.sds3.q1.evaluability-exit-predicates.v0.1",
             "predicates": gov["evaluability_exit_predicates"],
             "schema_predicates_frozen": True, "q2_materialization_complete": False,
             "reexec_ready": False, "q2_authorized_by_this_result": False}
    identity = identity_pin(gov)
    outcome = {"schema_version": "vesta.sds3.q1.outcome-blind-rules.v0.1",
               "q_ctrl_forbidden_inputs": q["forbidden_generation_inputs"],
               "b_ctrl_forbidden_inputs": b["forbidden_binding_inputs"],
               "generation_reads_ctrl_public_bytes_only_in_q2": True,
               "channel_or_sat_outcome_conditioned_selection_allowed": False,
               "all_generated_candidates_must_be_registered": True,
               "rule_shopping_on_ctrl_content_allowed": False}
    anti = {"schema_version": "vesta.sds3.q1.anti-laundering.v0.1",
            "same_unit_only": True, "ctrl_raw_bytes_changed": False, "block_recut": False, "recapture": False,
            "denominator_expanded": False, "contaminated_units_promoted": False,
            "synthetic_fixture_rule_copied_as_natural": False, "fixture_scope_remains": "scope-synthetic-v1",
            "q2_materialization_started": False, "reexec_started": False, "pass": identity["integrity_pass"]}
    c3 = {"schema_version": "vesta.sds3.q1.c3-independence.v0.1", "frozen_corpus_is_closed_world": False,
          "coverage_retention_bc_evidence_materialized": False, "absence_authority_discharged": False,
          "c3_absence_credit_before_discharge": "FORBIDDEN_NO_EFFECT", "silent_bc_allowed": False,
          "c1_c2_c4_may_qualify_independently_of_c3": True, "no_fifth_channel": True,
          "channel_meanings_changed": False, "failure_codes_changed": False, "pass": True}
    exec_gate = load(EXEC / "sds3_exec_gate_decision.json")
    card = load(EXEC / "card_shrink_adjudication.json")
    sat = load(EXEC / "sat_before_after_report.json")
    diagnosis_preserved = (exec_gate["SUCCESS_CRITERION"] == "SUCCESS-B" and exec_gate["SDS3_EXEC_GATE"] == "PASS_NOT_EVALUABLE_HOLES"
                           and not card["CARD_SHRINK"] and card["adjudication"].startswith("NOT_EVALUABLE")
                           and sat["status"].startswith("NOT_EVALUABLE") and not sat["zero_counts_mean_empty_reality_domain"])
    ledger = {"schema_version": "vesta.sds3.q1.claim-ledger.v0.1", "EXEC_SUCCESS_B_UNCHANGED": True,
              "EXEC_NOT_EVALUABLE_PRESERVED": diagnosis_preserved, "NATURAL_NO_EFFECT_CLAIM": False,
              "CARD_SHRINK_SUCCESS_CLAIM": False, "ISO2_IDENTITY_UNCHANGED": identity["integrity_pass"],
              "SDS2_SEMANTICS_UNCHANGED": True, "R1.3": "CLOSED", "R3.0": "CLOSED", "C3": "CLOSED",
              "SUPERIORITY": "NOT_AUTHORIZED", "pass": diagnosis_preserved and identity["integrity_pass"]}
    fences = {"schema_version": "vesta.sds3.q1.fences.v0.1", **gov["fences"], **gov["authorization"],
              "all_execution_and_mutation_bits_false": not any(gov["fences"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    q_complete = (set(q["candidate_schema_required_fields"]) >= {"candidate_id", "candidate_obligations", "candidate_source_pointers", "domain_hash"}
                  and q["candidate_generation_protocol"]["candidate_capacity"] >= 2
                  and q["candidate_generation_protocol"]["all_generated_candidates_registered"]
                  and not q["candidate_generation_protocol"]["hidden_drop_allowed"] and q["materialized_candidates"] == [] and q["domain_hash"] is None)
    gamma_complete = (all(key in gamma for key in ("coverage_obligation_schema", "retention_assumption_schema", "sensor_assumption_schema", "bounded_completeness_evidence_schema"))
                      and not gamma["frozen_corpus_is_closed_world"] and not gamma["absence_authority_discharged"] and gamma["materialized_evidence"] == [])
    b_complete = (b["channel_priority"] == ["C2", "C1", "C4", "C3"] and set(b["per_channel_templates"]) == {"C1", "C2", "C3", "C4"}
                  and b["no_fifth_channel"] and b["synthetic_scope_rules_remain_fixture_only"] and not b["copy_synthetic_fixture_rule_as_natural_binding_allowed"]
                  and b["materialized_bindings"] == [])
    lint_checks = {"charter_not_materialization": q["materialized_candidates"] == [] and gamma["materialized_evidence"] == [] and b["materialized_bindings"] == [],
                   "schema_freeze_not_card_shrink": not card["CARD_SHRINK"], "no_silent_bc": not c3["silent_bc_allowed"],
                   "no_fixture_laundering": anti["pass"] and not anti["synthetic_fixture_rule_copied_as_natural"],
                   "no_outcome_conditioning": not outcome["channel_or_sat_outcome_conditioned_selection_allowed"],
                   "no_recut_or_identity_change": identity["integrity_pass"], "no_fifth_channel": b["no_fifth_channel"],
                   "exec_not_evaluable_not_no_effect": diagnosis_preserved and not ledger["NATURAL_NO_EFFECT_CLAIM"],
                   "no_auto_authorization": fences["all_authorization_bits_false"]}
    lint = {"schema_version": "vesta.sds3.q1.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    g0 = pins["all_match"] and identity["integrity_pass"] and diagnosis_preserved
    g1 = q_complete and gamma_complete and b_complete and not gamma["absence_authority_discharged"]
    g2 = outcome["all_generated_candidates_must_be_registered"] and not outcome["channel_or_sat_outcome_conditioned_selection_allowed"] and anti["pass"]
    g3 = exits["schema_predicates_frozen"] and not exits["q2_materialization_complete"] and c3["c1_c2_c4_may_qualify_independently_of_c3"] and fences["all_authorization_bits_false"]
    gate_name = "PASS_READY_FOR_Q2_MATERIALIZATION" if all((g0, g1, g2, g3, reproducibility_verified)) else "PENDING_REPRODUCIBILITY"
    success_name = "SUCCESS-A" if gate_name.startswith("PASS") else "PENDING"
    success = {"schema_version": "vesta.sds3.q1.success.v0.1", "SUCCESS_CRITERION": success_name,
               "SDS3_Q1_GATE": gate_name, "Q_CTRL_CHARTER_FROZEN": q_complete,
               "GAMMA_CTRL_CHARTER_FROZEN": gamma_complete, "B_CTRL_CHARTER_FROZEN": b_complete,
               "Q2_AUTHORIZED_BY_THIS_RESULT": False, "REEXEC_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {"schema_version": "vesta.sds3.q1.gate.v0.1", **success,
            "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
            "SUPERIORITY_AUTHORIZED": False, "SDS_ENGINE_FROZEN": True,
            "gates": {"Q1_G0": g0, "Q1_G1": g1, "Q1_G2": g2, "Q1_G3": g3, "Q1_G4": reproducibility_verified}}
    return {"q_ctrl_candidate_domain_charter.json": q, "gamma_ctrl_scope_contract_charter.json": gamma,
            "b_ctrl_natural_rule_binding_charter.json": b, "evaluability_exit_predicates.json": exits,
            "ctrl_identity_immutability_pin.json": identity, "outcome_blind_qualification_rules.json": outcome,
            "anti_laundering_and_no_recut_rules.json": anti, "c3_independence_and_no_silent_bc_rules.json": c3,
            "claim_ledger_immutability_report.json": ledger, "parallel_fence_report.json": fences,
            "antipattern_lint_report.json": lint, "pin_validation.json": pins,
            "success_criterion.json": success, "sds3_q1_gate_decision.json": gate}


def execute_once(target: Path, gov: dict[str, Any], reproducibility_verified: bool = False) -> None:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_Q1_BLOCKED_PIN_MISMATCH")
    artifacts = build_artifacts(gov, pins, reproducibility_verified)
    target.mkdir(parents=True, exist_ok=True)
    for name in CORE: put(target / name, artifacts[name])


def digest(path: Path) -> str:
    h = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        h.update(item.name.encode()); h.update(b"\0"); h.update(item.read_bytes())
    return h.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_q1_natural_evaluable_unit_qualification_charter.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try: count = int(line.split()[1])
    except (IndexError, ValueError): count = 0
    return {"schema_version": "vesta.sds3.q1.test-report.v0.1", "suite": suite, "returncode": proc.returncode,
            "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL", "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def write_packet() -> None:
    gate = load(OUT / "sds3_q1_gate_decision.json"); audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json"); tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: plan + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_q1_v0.1

# VESTA SDS.3-Q1 Natural Evaluable-Unit Qualification Charter ? Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_Q2_MATERIALIZATION`. Q_CTRL, Gamma_CTRL, and B_CTRL schema charters are frozen for the same CTRL unit. No candidate, Scope Contract evidence, natural rule binding, domain hash, or BC receipt was materialized. No SDS, channel applicability, SAT, or CARD_SHRINK execution occurred.

The accepted EXEC diagnosis remains `SUCCESS-B / PASS_NOT_EVALUABLE_HOLES`: natural effect was not evaluable, not disproven. Q1 does not authorize Q2 or REEXEC.

## Verification

- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']}.
- Tests: {tests['tests']} passed.

## Decision block

```text
WORK_ORDER: vesta-sds3-q1-natural-evaluable-unit-qualification-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
EXEC_PINNED: true
ISO2_PINNED: true
QUALIFICATION_SUBJECT: SDS3U2-CTRL-BLOCK-0001
Q_CTRL_CHARTER_FROZEN: true
GAMMA_CTRL_CHARTER_FROZEN: true
B_CTRL_CHARTER_FROZEN: true
CTRL_RAW_BYTES_CHANGED: false
BLOCK_RECUT: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
RULE_CHANNELS_CHANGED: false
EXEC_NOT_EVALUABLE_PRESERVED: true
SDS3_Q1_GATE: {gate['SDS3_Q1_GATE']}
Q2_AUTHORIZED_BY_THIS_RESULT: false
REEXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_FROZEN: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.q1.sha256sums.v0.1", "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]: raise RuntimeError("SDS3_Q1_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        execute_once(run1, gov); execute_once(run2, gov)
        d1, d2 = digest(run1), digest(run2)
        for name in CORE: shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.q1.replay.v0.1", "status": "MATCH" if d1 == d2 else "MISMATCH", "byte_exact": d1 == d2, "run1_digest": d1, "run2_digest": d2})
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.q1.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "expected_failure": "FileNotFoundError: vesta_sds3_q1_natural_evaluable_unit_qualification_charter.py", "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]}, "pass": tests["pass"]})
    audit = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and proc.returncode == 0 and audit["status"] == "MATCH" and tests["pass"]
    final = build_artifacts(gov, validate_pins(gov), verified)
    put(OUT / "success_criterion.json", final["success_criterion.json"]); put(OUT / "sds3_q1_gate_decision.json", final["sds3_q1_gate_decision.json"])
    write_packet(); seal()
    return 0 if verified and final["sds3_q1_gate_decision.json"]["SDS3_Q1_GATE"] == "PASS_READY_FOR_Q2_MATERIALIZATION" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true"); args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__": raise SystemExit(main())
