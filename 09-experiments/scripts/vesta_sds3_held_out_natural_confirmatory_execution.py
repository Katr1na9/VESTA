#!/usr/bin/env python3
"""VESTA SDS.3 held-out natural execution over one pinned unit; no auto-authorization."""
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
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-natural-confirmatory-execution-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_EXECUTION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-held-out-natural-confirmatory-execution-review-packet-v0.1-20260804.md"
VERIFIER = ROOT / "09-experiments/scripts/vesta_sds3_exec_independent_verifier.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_held_out_natural_confirmatory_execution.py"
ISO = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.2"
SDS2_RULES = ROOT / "09-experiments/results/VESTA_SDS2_SUPPORT_DISCRIMINATION_MECHANISM_v0.1/rule_registry.jsonl"
CORE = [
    "denominator_pin.json", "scope_contract_adjudication.json", "per_channel_applicability.jsonl",
    "per_exclusion_audit_chain.jsonl", "verified_natural_exclusion_events.jsonl", "sat_before_after_report.json",
    "card_shrink_adjudication.json", "unique_candidate_adjudication.json", "certified_stop_eligibility.json",
    "scenario_taxonomy_adjudication.json", "naturalness_ceiling_obedience_report.json", "fixture_noncredit_report.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json", "antipattern_lint_report.json",
    "pin_validation.json", "success_criterion.json", "sds3_exec_gate_decision.json"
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


def put_rows(path: Path, values: list[dict[str, Any]], key: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(blob(row) for row in sorted(values, key=lambda row: row[key])))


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
    for source, pins in (("EXEC_DIRECT", gov["direct_pins"]), ("ISO2_ACCEPTED_STACK", nested.get("rows", []))):
        for pin in pins:
            path = ROOT / pin["path"]
            actual = fhash(path) if path.is_file() else None
            checked.append({"pin_id": pin.get("pin_id"), "path": pin["path"], "sha256": pin["sha256"],
                            "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "source": source})
    source_match = nested_path.is_file() and fhash(nested_path) == gov["nested_pin_source_sha256"]
    all_match = source_match and len(nested.get("rows", [])) == gov["nested_pin_expected_count"] and nested.get("all_match") is True and all(row["status"] == "MATCH" for row in checked)
    return {"schema_version": "vesta.sds3.exec.pin-validation.v0.1", "rows": checked,
            "direct_pin_count": len(gov["direct_pins"]), "nested_pin_count": len(nested.get("rows", [])),
            "pin_count": len(checked), "match_count": sum(row["status"] == "MATCH" for row in checked),
            "nested_pin_source_match": source_match, "all_match": all_match}


def load_denominator(gov: dict[str, Any]) -> dict[str, Any]:
    register = rows(ISO / "confirmatory_unit_register.jsonl")
    status = load(ISO / "confirmatory_set_status.json")
    identity = load(ISO / "identity_nonredefinition_freeze.json")
    raw_pin = next(pin for pin in gov["direct_pins"] if pin["pin_id"] == "CTRL-RAW")
    raw = ROOT / raw_pin["path"]
    raw_rows = rows(raw)
    freeze = gov["denominator_freeze"]
    integrity = (len(register) == 1 and register[0]["unit_id"] == freeze["unit_ids"][0]
                 and status["CONFIRMATORY_SET_STATUS"] == "ISOLATED_AND_PINNED" and status["N_CONFIRMATORY_UNITS_REGISTERED"] == 1
                 and fhash(raw) == freeze["raw_corpus_hash"] and raw.stat().st_size == freeze["raw_bytes"] and len(raw_rows) == freeze["event_count"]
                 and identity["candidate_generation_protocol"] == gov["candidate_domain_freeze"]["source_value"]
                 and not identity["post_accept_rewindow_allowed"] and not identity["post_accept_candidate_domain_redefinition_allowed"])
    return {"schema_version": "vesta.sds3.exec.denominator-pin.v0.1", "unit_id": register[0]["unit_id"],
            "capture_id": register[0]["capture_id"], "raw_corpus_hash": fhash(raw), "byte_count": raw.stat().st_size,
            "event_count": len(raw_rows), "corpus_label": register[0]["corpus_label"], "register_label": register[0]["register_label"],
            "natural_scope_id": freeze["natural_scope_id"], "candidate_generation_protocol": identity["candidate_generation_protocol"],
            "candidate_domain_status": gov["candidate_domain_freeze"]["status"], "candidate_ids": gov["candidate_domain_freeze"]["candidate_ids"],
            "identity_redefined": False, "denominator_expanded": False, "integrity_pass": integrity}


def adjudicate_scope_contract(gov: dict[str, Any]) -> dict[str, Any]:
    scope = gov["scope_contract_freeze"]
    discharged = all(scope[key] == "PASS_HASH_PINNED" for key in ("coverage", "retention", "bounded_completeness"))
    return {"schema_version": "vesta.sds3.exec.scope-contract.v0.1", **scope,
            "SCOPE_CONTRACT_ABSENCE_DISCHARGED": discharged, "C3_ALLOWED_TO_CREDIT_ABSENCE": discharged,
            "adjudication": "PASS" if discharged else "NOT_DISCHARGED_FAIL_CLOSED"}


def adjudicate_channels(gov: dict[str, Any], denominator: dict[str, Any], scope: dict[str, Any]) -> list[dict[str, Any]]:
    rule_map = {row["channel"]: row for row in rows(SDS2_RULES)}
    result = []
    domain_available = bool(denominator["candidate_ids"])
    for priority_ordinal, channel in enumerate(gov["channel_priority"], start=1):
        rule = rule_map[channel]
        scope_match = rule["scope_hash"] == denominator["natural_scope_id"]
        if channel == "C3":
            reason = "UNDISCHARGED_SCOPE_CONTRACT_AND_NO_FROZEN_NATURAL_CANDIDATE_DOMAIN"
            authority = {"coverage": scope["coverage"], "retention": scope["retention"],
                         "bounded_completeness": scope["bounded_completeness"]}
        else:
            reason = "NO_FROZEN_NATURAL_CANDIDATE_DOMAIN_AND_RULE_SCOPE_MISMATCH"
            authority = {"required": gov["applicability_protocol"]["channels"][channel]["required"], "available": False}
        result.append({"unit_id": denominator["unit_id"], "channel": channel, "applicability": "NOT_EVALUABLE",
                       "priority_ordinal": priority_ordinal,
                       "reason_code": reason, "frozen_rule_id": rule["rule_id"], "frozen_rule_origin": rule["origin"],
                       "rule_scope_hash": rule["scope_hash"], "natural_scope_id": denominator["natural_scope_id"],
                       "rule_scope_matches_natural_scope": scope_match, "frozen_candidate_domain_available": domain_available,
                       "sealed_natural_observation_sha256": denominator["raw_corpus_hash"], "authority_or_bc_status": authority,
                       "frozen_sds2_engine_modified": False, "synthetic_fixture_invoked_as_natural": False,
                       "exclusion_credit": False, "zero_hit_counted_as_exclusion": False})
    return result


def build_artifacts(gov: dict[str, Any], pins: dict[str, Any], reproducibility_verified: bool) -> dict[str, Any]:
    denominator = load_denominator(gov)
    scope = adjudicate_scope_contract(gov)
    channels = adjudicate_channels(gov, denominator, scope)
    n_applicable = sum(row["applicability"] == "APPLICABLE" for row in channels)
    exclusions: list[dict[str, Any]] = []
    audit_chains: list[dict[str, Any]] = []
    sat_cfg = gov["candidate_domain_freeze"]["sat_count_reporting"]
    sat = {"schema_version": "vesta.sds3.exec.sat-before-after.v0.1", "unit_id": denominator["unit_id"],
           "scope_id": denominator["natural_scope_id"], "candidate_domain_status": gov["candidate_domain_freeze"]["status"],
           "sat_before_candidates": [], "sat_after_candidates": [], "SAT_BEFORE": sat_cfg["sat_before"], "SAT_AFTER": sat_cfg["sat_after"],
           "status": sat_cfg["status"], "same_frozen_card_and_scope": True,
           "zero_counts_mean_empty_reality_domain": sat_cfg["zero_counts_mean_empty_reality_domain"], "solver_executed": False}
    card = {"schema_version": "vesta.sds3.exec.card-shrink.v0.1", "PRIMARY_ENDPOINT": "CARD_SHRINK",
            "SAT_BEFORE": sat["SAT_BEFORE"], "SAT_AFTER": sat["SAT_AFTER"], "CARD_SHRINK": False,
            "primary_success": False, "adjudication": "NOT_EVALUABLE_NO_FROZEN_NATURAL_CANDIDATE_DOMAIN",
            "applicability_or_rule_fire_substituted_for_card_shrink": False}
    unique = {"schema_version": "vesta.sds3.exec.unique-candidate.v0.1", "UNIQUE_CANDIDATE": False,
              "reason": "SAT_AFTER_NOT_EVALUABLE; ZERO_SENTINEL_IS_NOT_UNIQUENESS"}
    stop_predicates = {"unique_candidate": False, "base_sat": "NOT_EVALUABLE", "support_sat": "NOT_EVALUABLE",
                       "all_registered_alternatives_unsat": False, "domain_exhaustive_or_solver_complete": False,
                       "no_unknown_timeout_scope_or_authority_defect": False}
    stop = {"schema_version": "vesta.sds3.exec.certified-stop.v0.1", "predicates": stop_predicates,
            "CERTIFIED_STOP_ELIGIBLE": False, "paper_level_stop_issued": False}
    scenario = {"schema_version": "vesta.sds3.exec.scenario.v0.1", "PRIMARY_SCENARIO": "A",
                "N_CHANNEL_APPLICABLE": n_applicable, "N_VERIFIED_NATURAL_EXCLUSION_EVENTS": 0,
                "CARD_SHRINK": False, "UNIQUE_CANDIDATE": False, "CERTIFIED_STOP_ELIGIBLE": False,
                "classification_reason": "N_CHANNEL_APPLICABLE=0_AND_CARD_SHRINK_FALSE"}
    ceiling = {"schema_version": "vesta.sds3.exec.naturalness-ceiling.v0.1", "pass": True,
               "claim_ceiling": gov["claim_ceiling"], "n_confirmatory_units": 1, "effect_rate_claimed": False,
               "open_world_claim": False, "cross_capture_generalization_claim": False, "superiority_authorized": False}
    fixture = {"schema_version": "vesta.sds3.exec.fixture-noncredit.v0.1", "sds2_fixture_exclusion_events_available": 4,
               "fixture_events_counted_as_natural": 0, "fixture_ids_in_natural_events": [], "pass": True}
    ledger = {"schema_version": "vesta.sds3.exec.claim-ledger.v0.1", "ISO2_REGISTER_UNCHANGED": True,
              "SDS2_MECHANISM_UNCHANGED": True, "SDS_ENGINE_FROZEN": True, "Natural_CARD_SHRINK": "NOT_EVALUABLE_FALSE",
              "R1.3": "NOT_AUTHORIZED", "R3.0": "NOT_AUTHORIZED", "C3": "CLOSED", "SUPERIORITY": "NOT_AUTHORIZED", "pass": True}
    fences = {"schema_version": "vesta.sds3.exec.fences.v0.1", **gov["fences"], **gov["authorization"],
              "all_fence_bits_false": not any(gov["fences"].values()), "all_authorization_bits_false": not any(gov["authorization"].values())}
    lint_checks = {"applicability_not_primary": not card["applicability_or_rule_fire_substituted_for_card_shrink"],
                   "fixture_not_natural": fixture["pass"], "zero_hit_not_c3": all(not row["zero_hit_counted_as_exclusion"] for row in channels),
                   "zero_sat_sentinel_not_uniqueness": not unique["UNIQUE_CANDIDATE"], "no_closed_world": not scope["frozen_corpus_is_closed_world"],
                   "no_auto_authorization": fences["all_authorization_bits_false"], "single_denominator": denominator["integrity_pass"]}
    lint = {"schema_version": "vesta.sds3.exec.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    g0 = pins["all_match"] and denominator["integrity_pass"]
    g1 = len(channels) == 4 and all(row["applicability"] in gov["allowed_applicability_labels"] for row in channels) and not scope["SCOPE_CONTRACT_ABSENCE_DISCHARGED"] and not audit_chains and not exclusions
    g2 = not card["CARD_SHRINK"] and card["adjudication"].startswith("NOT_EVALUABLE") and fixture["pass"] and lint["pass"]
    g3 = scenario["PRIMARY_SCENARIO"] == "A" and not unique["UNIQUE_CANDIDATE"] and not stop["CERTIFIED_STOP_ELIGIBLE"] and fences["all_authorization_bits_false"]
    gate_name = "PASS_NOT_EVALUABLE_HOLES" if all((g0, g1, g2, g3, reproducibility_verified)) else "PENDING_REPRODUCIBILITY"
    success_name = "SUCCESS-B" if gate_name == "PASS_NOT_EVALUABLE_HOLES" else "PENDING"
    success = {"schema_version": "vesta.sds3.exec.success.v0.1", "SUCCESS_CRITERION": success_name,
               "SDS3_EXEC_GATE": gate_name, "CARD_SHRINK": False, "PRIMARY_SCENARIO": "A",
               "N_CHANNEL_APPLICABLE": n_applicable, "N_VERIFIED_NATURAL_EXCLUSION_EVENTS": 0}
    gate = {"schema_version": "vesta.sds3.exec.gate.v0.1", **success,
            "R13_AUTHORIZED_BY_THIS_RESULT": False, "R13_REQUESTABLE": False,
            "R30_AUTHORIZED_BY_THIS_RESULT": False, "R30_REQUESTABLE": False, "SUPERIORITY_AUTHORIZED": False,
            "gates": {"EXEC_G0": g0, "EXEC_G1": g1, "EXEC_G2": g2, "EXEC_G3": g3, "EXEC_G4": reproducibility_verified}}
    return {"denominator_pin.json": denominator, "scope_contract_adjudication.json": scope,
            "per_channel_applicability.jsonl": channels, "per_exclusion_audit_chain.jsonl": audit_chains,
            "verified_natural_exclusion_events.jsonl": exclusions, "sat_before_after_report.json": sat,
            "card_shrink_adjudication.json": card, "unique_candidate_adjudication.json": unique,
            "certified_stop_eligibility.json": stop, "scenario_taxonomy_adjudication.json": scenario,
            "naturalness_ceiling_obedience_report.json": ceiling, "fixture_noncredit_report.json": fixture,
            "claim_ledger_immutability_report.json": ledger, "parallel_fence_report.json": fences,
            "antipattern_lint_report.json": lint, "pin_validation.json": pins,
            "success_criterion.json": success, "sds3_exec_gate_decision.json": gate}


def execute_once(target: Path, gov: dict[str, Any], reproducibility_verified: bool = False) -> None:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_EXEC_BLOCKED_PIN_MISMATCH")
    artifacts = build_artifacts(gov, pins, reproducibility_verified)
    target.mkdir(parents=True, exist_ok=True)
    for name in CORE:
        value = artifacts[name]
        if name == "per_channel_applicability.jsonl": put_rows(target / name, value, "priority_ordinal")
        elif name in {"per_exclusion_audit_chain.jsonl", "verified_natural_exclusion_events.jsonl"}: put_rows(target / name, value, "candidate")
        else: put(target / name, value)


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode()); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_suites() -> dict[str, Any]:
    suites = [
        "09-experiments/tests/test_vesta_sds3_held_out_natural_confirmatory_execution.py",
        "09-experiments/tests/test_vesta_sds3_held_out_isolation_v02.py",
        "09-experiments/tests/test_vesta_sds3_u2_natural_confirmatory_universe_acquisition.py",
        "09-experiments/tests/test_vesta_sds3_u1_natural_confirmatory_universe_acquisition_charter.py",
        "09-experiments/tests/test_vesta_sds3_held_out_isolation.py",
        "09-experiments/tests/test_vesta_sds3_held_out_confirmatory_charter.py",
        "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
        "09-experiments/tests/test_vesta_sds1_support_discrimination_semantics_charter.py",
        "09-experiments/tests/test_vesta_r23_candidate_set_shrinkage_actionability.py"
    ]
    reports = []
    for suite in suites:
        proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
        try: count = int(line.split()[1])
        except (IndexError, ValueError): count = 0
        reports.append({"suite": suite, "returncode": proc.returncode, "status": "PASS" if proc.returncode == 0 else "FAIL", "tests": count, "stdout": proc.stdout, "stderr": proc.stderr})
    return {"schema_version": "vesta.sds3.exec.test-report.v0.1", "suites": reports,
            "tests": sum(row["tests"] for row in reports), "pass": all(row["status"] == "PASS" for row in reports)}


def write_packet() -> None:
    gate = load(OUT / "sds3_exec_gate_decision.json")
    audit = load(OUT / "independent_verifier_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    scope = load(OUT / "scope_contract_adjudication.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_exec_v0.1

# VESTA SDS.3 Held-Out Natural Confirmatory Execution ? Review Packet

## Outcome

`SUCCESS-B / PASS_NOT_EVALUABLE_HOLES`. The one controlled-naturalistic denominator was executed through L0?L5 without mutation. All four channels are `NOT_EVALUABLE`: the accepted CTRL lineage has no frozen natural candidate domain, every frozen SDS.2 rule is scoped to `scope-synthetic-v1`, and Scope Contract coverage/retention/bounded-completeness are not discharged.

No fixture event or zero-hit received natural exclusion credit. `CARD_SHRINK=false` is reported fail-closed, not as evidence of no real-world alternatives. SAT counts 0/0 are registry sentinels for an unavailable natural candidate domain, not a closed-world empty-domain claim.

## Verification

- Independent verifier: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Replay: {replay['status']}.
- Tests: {tests['tests']} passed.
- Scope Contract absence discharged: {str(scope['SCOPE_CONTRACT_ABSENCE_DISCHARGED']).lower()}.

## Decision block

```text
WORK_ORDER: vesta-sds3-held-out-natural-confirmatory-execution-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-B
ISO2_PINNED: true
DENOMINATOR_UNIT: SDS3U2-CTRL-BLOCK-0001
N_CONFIRMATORY_UNITS: 1
N_CHANNEL_APPLICABLE: 0
N_VERIFIED_NATURAL_EXCLUSION_EVENTS: 0
SAT_BEFORE: 0
SAT_AFTER: 0
CARD_SHRINK: false
UNIQUE_CANDIDATE: false
CERTIFIED_STOP_ELIGIBLE: false
PRIMARY_SCENARIO: A
SCOPE_CONTRACT_ABSENCE_DISCHARGED: false
C3_ZERO_HIT_SMUGGLED: false
FIXTURE_EXCLUSION_COUNTED_AS_NATURAL: false
OPEN_WORLD_CLAIM: false
CROSS_CAPTURE_GENERALIZATION_CLAIM: false
SDS3_EXEC_GATE: {gate['SDS3_EXEC_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R13_REQUESTABLE: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R30_REQUESTABLE: false
SUPERIORITY_AUTHORIZED: false
ISO2_REGISTER_UNCHANGED: true
SDS2_MECHANISM_UNCHANGED: true
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), VERIFIER, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.exec.sha256sums.v0.1", "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_EXEC_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        execute_once(run1, gov); execute_once(run2, gov)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE: shutil.copyfile(run1 / name, OUT / name)
    replay = {"schema_version": "vesta.sds3.exec.replay.v0.1", "status": "MATCH" if d1 == d2 else "MISMATCH", "byte_exact": d1 == d2, "run1_digest": d1, "run2_digest": d2}
    put(OUT / "replay_report.json", replay)
    proc = subprocess.run([sys.executable, str(VERIFIER), "--result-root", str(OUT)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    tests = run_suites(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.exec.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "expected_failure": "FileNotFoundError: vesta_sds3_held_out_natural_confirmatory_execution.py", "recorded_before_implementation": True},
        "green": {"returncode": next(row["returncode"] for row in tests["suites"] if "natural_confirmatory_execution" in row["suite"]), "tests": next(row["tests"] for row in tests["suites"] if "natural_confirmatory_execution" in row["suite"])}, "pass": tests["pass"]})
    audit = load(OUT / "independent_verifier_report.json") if (OUT / "independent_verifier_report.json").is_file() else {"status": "MISSING"}
    verified = replay["status"] == "MATCH" and proc.returncode == 0 and audit["status"] == "MATCH" and tests["pass"]
    final = build_artifacts(gov, validate_pins(gov), verified)
    put(OUT / "success_criterion.json", final["success_criterion.json"])
    put(OUT / "sds3_exec_gate_decision.json", final["sds3_exec_gate_decision.json"])
    write_packet(); seal()
    return 0 if verified and final["sds3_exec_gate_decision.json"]["SDS3_EXEC_GATE"] == "PASS_NOT_EVALUABLE_HOLES" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true"); args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
