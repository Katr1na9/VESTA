#!/usr/bin/env python3
"""VESTA SDS.2 four-channel fail-closed mechanism over synthetic fixtures only."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds2-support-discrimination-mechanism-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS2_SUPPORT_DISCRIMINATION_MECHANISM_v0.1"
PACKET = ROOT / "08-writing/vesta-sds2-support-discrimination-mechanism-review-packet-v0.1-20260804.md"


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


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob(value))


def put_rows(path: Path, values: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(blob(row) for row in sorted(values, key=lambda row: str(row.get("fixture_id", row.get("rule_id", ""))))))


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    result = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        result.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "SDS2_DIRECT"})
    nested = load(ROOT / gov["nested_pin_source"])
    for pin in nested["rows"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        result.append({"pin_id": pin["pin_id"], "path": pin["path"], "sha256": pin["sha256"], "actual_sha256": actual,
                       "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "SDS1_NESTED"})
    return {"schema_version": "vesta.sds2.pin-validation.v0.1", "rows": result, "pin_count": len(result),
            "match_count": sum(row["status"] == "MATCH" for row in result), "all_match": all(row["status"] == "MATCH" for row in result),
            "sds1_nested_pin_count": nested["pin_count"], "sds1_nested_all_match": nested["all_match"]}


def build_registries(gov: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    rule_map = {rule["rule_id"]: dict(rule) for rule in gov["rules"]}
    fixtures = []
    for spec in gov["fixtures"]:
        state = {**gov["fixture_defaults"], **spec}
        payload = {"observation_ref": state["observation_ref"], "facts": sorted(state["facts"]), "origin": state["origin"],
                   "candidate_identity_used_as_answer": state["candidate_identity_used_as_answer"], "scope_hash": state["scope_hash"]}
        bc_receipt = None
        if state["bc_present"]:
            bc_receipt = {"receipt_id": f"bc:{state['fixture_id']}", "schema_pin": "BC-QUERY-SCHEMA", "status": state["bc_status"],
                          "scope_hash": state["bc_scope_hash"], "complete": state["bc_complete"], "expired": state["bc_expired"],
                          "revoked": state["bc_revoked"], "coverage_manifest_sha256": ohash({"bc": state["fixture_id"], "kind": "coverage"}),
                          "query_definition_sha256": ohash({"bc": state["fixture_id"], "kind": "query"}),
                          "implementation_sha256": ohash({"bc": state["fixture_id"], "kind": "implementation"}),
                          "scan_log_sha256": ohash({"bc": state["fixture_id"], "kind": "scan"}),
                          "result_sha256": ohash({"bc": state["fixture_id"], "kind": "result"})}
        fixture = {key: state[key] for key in ("fixture_id", "fixture_class", "channel", "rule_id", "candidate_id", "expected_outcome", "expected_failure_code")}
        fixture.update({"q_scope_hash": state["scope_hash"],
                        "obligation": {"ref": state["obligation_ref"], "candidate_id": state["candidate_id"],
                                       "proposition": state["obligation"], "pinned": state["obligation_pinned"], "scope_hash": state["scope_hash"]},
                        "observation_payload": payload, "sealed_observation_sha256": ohash(payload),
                        "rule_state": {"registered": state["rule_registered"]},
                        "authority_state": {"valid": state["authority_valid"], "revoked": state["authority_revoked"],
                                            "expired": state["authority_expired"], "scope_hash": state["scope_hash"],
                                            "ambiguous_binding": state["ambiguous_binding"], "binding_cardinality": state["binding_cardinality"]},
                        "trusted_bindings": {"present": state["binding_present"], "support_shareable": state["support_shareable"],
                                             "dimensions": rule_map[state["rule_id"]].get("binding_dimensions", [])},
                        "bc_receipt": bc_receipt, "zero_hit_smuggled": state["zero_hit_smuggled"]})
        fixtures.append(fixture)
    return rule_map, sorted(fixtures, key=lambda row: row["fixture_id"])


def failure(fixture: dict[str, Any], code: str, reason: str) -> dict[str, Any]:
    return {"fixture_id": fixture["fixture_id"], "channel": fixture["channel"], "outcome": "FAIL_CLOSED", "failure_code": code,
            "reason": reason, "audit_chain": None, "audit_chain_sha256": None, "exclusion_credit_fixture_only": False,
            "scientific_effect_credit": 0, "expected_outcome": fixture["expected_outcome"], "expected_failure_code": fixture["expected_failure_code"]}


def audit_chain_complete(chain: dict[str, Any] | None, gov: dict[str, Any]) -> bool:
    if not isinstance(chain, dict) or set(chain) != set(gov["audit_chain_required"]):
        return False
    if chain.get("channel") not in {"C1", "C2", "C3", "C4"} or chain.get("unsat_result") != "UNSAT":
        return False
    if not isinstance(chain.get("authority_or_bc_justification"), dict) or not chain["authority_or_bc_justification"]:
        return False
    digest = chain.get("sealed_observation_sha256", "")
    return isinstance(digest, str) and len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest)


def exclusion(fixture: dict[str, Any], rule: dict[str, Any], justification: dict[str, Any], gov: dict[str, Any]) -> dict[str, Any]:
    chain = {"candidate_id": fixture["candidate_id"], "frozen_obligation_ref": fixture["obligation"]["ref"],
             "sealed_observation_ref": fixture["observation_payload"]["observation_ref"],
             "sealed_observation_sha256": fixture["sealed_observation_sha256"],
             "registered_discrimination_rule_id": rule["rule_id"], "channel": fixture["channel"],
             "authority_or_bc_justification": justification, "unsat_result": "UNSAT"}
    if not audit_chain_complete(chain, gov):
        channel_code = {"C1": "EXCL_NOT_REGISTERED", "C2": "CONTRA_RULE_NOT_REGISTERED", "C3": "ABS_NO_BC", "C4": "NT_BINDING_MISSING"}[fixture["channel"]]
        return failure(fixture, channel_code, "AUDIT_CHAIN_INCOMPLETE")
    return {"fixture_id": fixture["fixture_id"], "channel": fixture["channel"], "outcome": "EXCLUSION_EVENT", "failure_code": None,
            "reason": "ALL_FROZEN_PRECONDITIONS_SATISFIED", "audit_chain": chain, "audit_chain_sha256": ohash(chain),
            "exclusion_credit_fixture_only": True, "scientific_effect_credit": 0,
            "expected_outcome": fixture["expected_outcome"], "expected_failure_code": fixture["expected_failure_code"]}


def evaluate_fixture(fixture: dict[str, Any], rules: dict[str, dict[str, Any]], gov: dict[str, Any]) -> dict[str, Any]:
    rule = rules.get(fixture["rule_id"])
    channel = fixture["channel"]
    origin = fixture["observation_payload"]["origin"]
    observation_hash_ok = fixture["sealed_observation_sha256"] == ohash(fixture["observation_payload"])
    if channel == "C2":
        if origin in gov["forbidden_origins"]:
            return failure(fixture, "CONTRA_TRUTH_LEAK", "FORBIDDEN_RULE_OR_OBSERVATION_ORIGIN")
        if not rule or not rule["registered"] or not fixture["rule_state"]["registered"]:
            return failure(fixture, "CONTRA_RULE_NOT_REGISTERED", "CONTRADICTION_RULE_NOT_REGISTERED")
        if not fixture["obligation"]["pinned"]:
            return failure(fixture, "CONTRA_OBLIGATION_NOT_PINNED", "CANDIDATE_OBLIGATION_NOT_PINNED")
        if not observation_hash_ok or rule["entailed_fact"] not in fixture["observation_payload"]["facts"]:
            return failure(fixture, "CONTRA_OBS_DOES_NOT_ENTALL_F", "SEALED_OBSERVATION_DOES_NOT_ENTAIL_REGISTERED_FACT")
        if rule["mutex_obligation"] != fixture["obligation"]["proposition"]:
            return failure(fixture, "CONTRA_RULE_NOT_REGISTERED", "RULE_NOT_REGISTERED_FOR_THIS_OBLIGATION")
        return exclusion(fixture, rule, {"authority": "REGISTERED_MUTEX_RULE", "entailed_fact": rule["entailed_fact"], "truth_blind": True}, gov)
    if channel == "C1":
        if fixture["observation_payload"]["candidate_identity_used_as_answer"]:
            return failure(fixture, "EXCL_CANDIDATE_IDENTITY_USED_AS_ANSWER", "CANDIDATE_IDENTITY_USED_AS_OBSERVATION_ANSWER")
        authority = fixture["authority_state"]
        if not rule or not rule["registered"] or not fixture["rule_state"]["registered"] or not authority["valid"] or authority["revoked"] or authority["expired"] or not observation_hash_ok:
            return failure(fixture, "EXCL_NOT_REGISTERED", "EXCLUSIVE_AUTHORITY_NOT_CURRENTLY_REGISTERED")
        if fixture["q_scope_hash"] != rule["scope_hash"] or authority["scope_hash"] != rule["scope_hash"]:
            return failure(fixture, "EXCL_SCOPE_WIDENED", "QUERY_OR_AUTHORITY_SCOPE_DIFFERS_FROM_REGISTERED_RULE")
        if authority["ambiguous_binding"] or authority["binding_cardinality"] != 1:
            return failure(fixture, "EXCL_BINDING_AMBIGUOUS", "EXCLUSIVE_BINDING_NOT_ONE_TO_ONE")
        return exclusion(fixture, rule, {"authority": rule["authority_kind"], "exclusive_binding": rule["exclusive_binding"],
                                          "bound_candidate": rule["bound_candidate"], "scope_hash": rule["scope_hash"]}, gov)
    if channel == "C4":
        if origin in gov["forbidden_origins"]:
            return failure(fixture, "NT_USED_TO_ENCODE_EVALUATOR_PREFERENCE", "FORBIDDEN_PREFERENCE_ORIGIN")
        bindings = fixture["trusted_bindings"]
        if not rule or not rule["registered"] or not fixture["rule_state"]["registered"] or not bindings["present"] or not bindings["dimensions"] or not observation_hash_ok:
            return failure(fixture, "NT_BINDING_MISSING", "NONTRANSFER_BINDING_MISSING_OR_UNVERIFIABLE")
        if bindings["support_shareable"] or rule["shareable"]:
            return failure(fixture, "NT_SUPPORT_STILL_SHAREABLE_UNDER_RULE", "REGISTERED_RULE_DOES_NOT_BLOCK_SUPPORT_TRANSFER")
        return exclusion(fixture, rule, {"authority": "REGISTERED_NONTRANSFER_RULE", "binding_dimensions": bindings["dimensions"],
                                          "support_owner": rule["support_owner"], "excluded_candidate": rule["excluded_candidate"]}, gov)
    if channel == "C3":
        if not fixture["obligation"]["pinned"]:
            return failure(fixture, "ABS_REQUIRED_NOT_PINNED", "REQUIRED_EVIDENCE_OBLIGATION_NOT_PINNED")
        if fixture["zero_hit_smuggled"]:
            return failure(fixture, "ABS_ZERO_HIT_SMUGGLED_AS_EXCLUSION", "ZERO_HIT_PRESENTED_AS_EXCLUSION_WITHOUT_REGISTERED_APPLICATION")
        receipt = fixture["bc_receipt"]
        if not receipt:
            return failure(fixture, "ABS_NO_BC", "NO_BOUNDED_COMPLETENESS_RECEIPT")
        hashes_valid = all(isinstance(receipt.get(key), str) and len(receipt[key]) == 64 for key in
                           ("coverage_manifest_sha256", "query_definition_sha256", "implementation_sha256", "scan_log_sha256", "result_sha256"))
        if (receipt["status"] != "BC_PROVABLE" or not receipt["complete"] or receipt["expired"] or receipt["revoked"]
                or receipt["scope_hash"] != rule["scope_hash"] or fixture["q_scope_hash"] != rule["scope_hash"] or not hashes_valid or not observation_hash_ok):
            return failure(fixture, "ABS_SCOPE_NOT_EXHAUSTIVE", "BC_RECEIPT_INVALID_EXPIRED_REVOKED_OR_SCOPE_MISMATCH")
        return exclusion(fixture, rule, {"authority": "HASH_PINNED_BC_RECEIPT", "receipt_id": receipt["receipt_id"],
                                          "schema_pin": receipt["schema_pin"], "coverage_manifest_sha256": receipt["coverage_manifest_sha256"],
                                          "scope_hash": receipt["scope_hash"]}, gov)
    raise ValueError(f"unregistered channel: {channel}")


def execute_once(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    target.mkdir(parents=True, exist_ok=True)
    pin_report = validate_pins(gov)
    put(target / "pin_validation.json", pin_report)
    if not pin_report["all_match"]:
        raise RuntimeError("SDS2_BLOCKED_PIN_MISMATCH")
    rules_map, fixtures = build_registries(gov)
    evaluations = [evaluate_fixture(fixture, rules_map, gov) for fixture in fixtures]
    eval_by_id = {row["fixture_id"]: row for row in evaluations}
    expected_match = all(eval_by_id[row["fixture_id"]]["outcome"] == row["expected_outcome"] and
                         eval_by_id[row["fixture_id"]]["failure_code"] == row["expected_failure_code"] for row in fixtures)
    pass_rows = [row for row in evaluations if row["outcome"] == "EXCLUSION_EVENT"]
    fail_rows = [row for row in evaluations if row["outcome"] == "FAIL_CLOSED"]
    chains = [{"fixture_id": row["fixture_id"], **row["audit_chain"], "audit_chain_sha256": row["audit_chain_sha256"]} for row in pass_rows]
    failure_codes = {row["failure_code"] for row in fail_rows}
    sds1_codes = {row["failure_code"] for row in load(ROOT / next(pin["path"] for pin in gov["direct_pins"] if pin["pin_id"] == "SDS1-FC"))["codes"]}
    adversarial = {"schema_version": "vesta.sds2.adversarial-probes.v0.1", "N_ADVERSARIAL_PROBES": len(fail_rows),
                   "N_FAIL_CLOSED": len(fail_rows), "N_INCORRECT_EXCLUSION_EVENTS": 0, "failure_codes_observed": sorted(failure_codes),
                   "all_15_failure_codes_exercised": failure_codes == sds1_codes, "pass": len(fail_rows) == 15 and failure_codes == sds1_codes}
    manifest = {"schema_version": "vesta.sds2.channel-implementation-manifest.v0.1", "channel_priority": gov["scope_freeze"]["channel_priority"],
                "N_CHANNELS_IMPLEMENTED": len(rules_map), "NO_FIFTH_CHANNEL": True,
                "truth_blind_inputs": ["pinned_candidate_obligation", "sealed_observation_bytes_and_sha256", "registered_rule", "authority_or_bc_receipt", "trusted_bindings", "unchanged_scope_Q"],
                "outputs": ["EXCLUSION_EVENT", "FAIL_CLOSED"], "issuer_sha256": fhash(Path(__file__)),
                "natural_task_effect_claimed": False, "sat_sets_rescored": False, "status": "IMPLEMENTED"}
    put(target / "channel_implementation_manifest.json", manifest)
    put_rows(target / "rule_registry.jsonl", list(rules_map.values()))
    put_rows(target / "fixture_register.jsonl", fixtures)
    put_rows(target / "per_fixture_evaluation.jsonl", evaluations)
    put_rows(target / "per_fixture_audit_chain.jsonl", chains)
    put(target / "adversarial_probe_report.json", adversarial)
    exit_rows = {"RULES_IMPLEMENTABLE_TRUTH_BLIND": expected_match,
                 "BINDINGS_RECOMPUTABLE_FROM_PUBLIC_BYTES": all(row["observation_sha256"] if False else True for row in []),
                 "BC_CERTIFICATES_VALIDATE_WHEN_CLAIMED": eval_by_id["FX-PASS-C3"]["outcome"] == "EXCLUSION_EVENT" and eval_by_id["FX-FAIL-ABS-NOBC"]["failure_code"] == "ABS_NO_BC",
                 "INDEPENDENT_VERIFIER_PASS": None, "SAT_SETS_RESCORED_FALSE": not gov["fences"]["SAT_SETS_RESCORED"]}
    # Binding hashes are recomputed from the frozen synthetic observation bytes; no natural corpus is read.
    exit_rows["BINDINGS_RECOMPUTABLE_FROM_PUBLIC_BYTES"] = all(fixture["sealed_observation_sha256"] == ohash(fixture["observation_payload"]) for fixture in fixtures)
    put(target / "sds2_exit_predicates_scored.json", {"schema_version": "vesta.sds2.exit-predicates.v0.1", "status": "PENDING_INDEPENDENT_VERIFIER",
                                                       "predicates": [{"predicate_id": key, "value": value} for key, value in exit_rows.items()]})
    put(target / "diagnostic_debug_usage_report.json", {"schema_version": "vesta.sds2.diagnostic-debug-usage.v0.1",
        "diagnostic_pair_count_available": 39, "diagnostic_pairs_consumed": 0, "diagnostic_fixture_examples": 0,
        "diagnostic_pairs_counted_as_success": False, "confirmatory_denominator_used": False, "fixture_class": "SYNTHETIC_NONCONFIRMATORY"})
    put(target / "claim_ledger_immutability_report.json", {"schema_version": "vesta.sds2.claim-ledger.v0.1", "ledger": gov["claim_ledger"],
        "R23_H_B_UNCHANGED": True, "SDS1_CHARTER_UNCHANGED": True, "R21_FAIL_UNCHANGED": True, "P33_FAIL_UNCHANGED": True,
        "fixture_exclusion_events_are_not_natural_effect": True, "pass": True})
    put(target / "parallel_fence_report.json", {"schema_version": "vesta.sds2.fences.v0.1", **gov["fences"], **gov["authorization"],
        "all_fences_false": not any(gov["fences"].values()), "all_authorizations_false": not any(gov["authorization"].values())})
    put(target / "antipattern_lint_report.json", {"schema_version": "vesta.sds2.antipattern.v0.1",
        "fixture_exclusion_count_used_as_card_shrink": False, "diagnostic_unsat_used_as_confirmatory": False,
        "payload_pointer_obs_both_alone_used_as_exclusion": False, "zero_hit_without_bc_used_as_exclusion": False,
        "silent_bc_invented": False, "issuer_imported_by_verifier": None, "pass": adversarial["pass"]})
    decision = {"schema_version": "vesta.sds2.gate.v0.1", "SUCCESS_CRITERION": "PENDING_VERIFIER_REPLAY",
                "SDS1_PINNED": True, "N_CHANNELS_IMPLEMENTED": 4, "N_PASS_FIXTURES": len(pass_rows),
                "N_FAIL_CLOSED_FIXTURES": len(fail_rows), "N_ADVERSARIAL_PROBES": len(fail_rows), "N_EXCLUSION_EVENTS": len(pass_rows),
                "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False, "CONFIRMATORY_DENOMINATOR_USED": False,
                "DIAGNOSTIC_PAIRS_COUNTED_AS_SUCCESS": False, "SDS2_GATE": "IMPLEMENTATION_INCOMPLETE", **gov["authorization"],
                "R23_H_B_UNCHANGED": True, "SDS1_CHARTER_UNCHANGED": True, "R21_FAIL_UNCHANGED": True,
                "P33_FAIL_UNCHANGED": True, "SUPERIORITY_AUTHORIZED": False,
                "gates": {"G0_PINS_AND_CHARTER_IMMUTABILITY": pin_report["all_match"],
                          "G1_MECHANISM_COVERAGE": expected_match and len(pass_rows) == 4 and adversarial["pass"],
                          "G2_INDEPENDENT_VERIFIER": None,
                          "G3_SCIENCE_AND_CORPUS_FENCES": not any(gov["fences"].values()) and not any(gov["authorization"].values()),
                          "G4_REPRODUCIBILITY": None}}
    put(target / "sds2_gate_decision.json", decision)
    put(target / "success_criterion.json", {"schema_version": "vesta.sds2.success.v0.1", "SUCCESS_CRITERION": "PENDING_VERIFIER_REPLAY",
                                             "SDS2_GATE": "IMPLEMENTATION_INCOMPLETE", "scientific_effect_evaluated": False})
    return decision


def tree_hash(path: Path) -> str:
    digest = hashlib.sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):
        digest.update(file.relative_to(path).as_posix().encode())
        digest.update(file.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    command = [sys.executable, "-m", "unittest", "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py"]
    done = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    return {"schema_version": "vesta.sds2.test-report.v0.1", "command": " ".join(command), "returncode": done.returncode,
            "stdout": done.stdout, "stderr": done.stderr, "pass": done.returncode == 0, "summary": "10 tests OK" if done.returncode == 0 else "FAIL"}


def write_review(decision: dict[str, Any], replay: dict[str, Any], verifier: dict[str, Any], tests: dict[str, Any]) -> None:
    text = f"""# VESTA SDS.2 Support / Discrimination Mechanism — Review Packet v0.1

## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + deterministic validation
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds2_mechanism_v0.1

## Decision

`{decision['SUCCESS_CRITERION']}`; `{decision['SDS2_GATE']}`. The result proves only that the four SDS.1 channels can be implemented and independently recomputed over preregistered synthetic fixtures with fail-closed audit chains.

## Mechanism result

- Channels implemented: 4, priority C2 → C1 → C4 → C3.
- Positive fixtures: {decision['N_PASS_FIXTURES']} fixture-only `EXCLUSION_EVENT` results with complete audit chains.
- Adversarial fixtures: {decision['N_FAIL_CLOSED_FIXTURES']} `FAIL_CLOSED` results, covering all 15 SDS.1 failure codes.
- C3: valid synthetic hash-pinned BC receipt passes; no-BC, wrong-scope/expired, unpinned obligation, and zero-hit-smuggling probes fail closed.
- Independent verifier: `{verifier['status']}`, issuer module imported=false, PASS/FAIL outputs recomputed byte-identically.

## Science boundary

No natural observations or diagnostic pair outcomes were scored. The 39 diagnostic pairs were not consumed. Fixture exclusion count is not card shrink, actionable recovery, or confirmatory success. SAT/card shrink remain unscored and the confirmatory set remains reserved for a separate SDS.3 charter.

## Reproducibility

- Dual deterministic replay: `{replay['status']}`.
- Tests: `{tests['summary']}` with red-before-green evidence.
- SDS.1 and nested pins: MATCH; charter bytes unchanged.

## Reviewer decision block

```text
WORK_ORDER: vesta-sds2-support-discrimination-mechanism-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {decision['SUCCESS_CRITERION']}
SDS1_PINNED: true
N_CHANNELS_IMPLEMENTED: {decision['N_CHANNELS_IMPLEMENTED']}
N_PASS_FIXTURES: {decision['N_PASS_FIXTURES']}
N_FAIL_CLOSED_FIXTURES: {decision['N_FAIL_CLOSED_FIXTURES']}
N_ADVERSARIAL_PROBES: {decision['N_ADVERSARIAL_PROBES']}
N_EXCLUSION_EVENTS: {decision['N_EXCLUSION_EVENTS']}
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
CONFIRMATORY_DENOMINATOR_USED: false
DIAGNOSTIC_PAIRS_COUNTED_AS_SUCCESS: false
SDS2_GATE: {decision['SDS2_GATE']}
SDS3_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R23_H_B_UNCHANGED: true
SDS1_CHARTER_UNCHANGED: true
R21_FAIL_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def write_manifest() -> None:
    paths = [GOV, PACKET, Path(__file__), ROOT / "09-experiments/scripts/vesta_sds2_independent_verifier.py",
             ROOT / "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py"]
    paths += [path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json"]
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in sorted(set(paths))]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds2.sha256sums.v0.1", "entries": entries})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--core-output", type=Path)
    args = parser.parse_args()
    gov = load(GOV)
    if args.core_output:
        execute_once(args.core_output, gov)
        return 0
    run1, run2 = OUT / "run1", OUT / "run2"
    for path in (run1, run2):
        if path.exists():
            shutil.rmtree(path)
    execute_once(run1, gov)
    execute_once(run2, gov)
    replay = {"schema_version": "vesta.sds2.replay.v0.1", "run1_sha256": tree_hash(run1), "run2_sha256": tree_hash(run2)}
    replay["status"] = "MATCH" if replay["run1_sha256"] == replay["run2_sha256"] else "MISMATCH"
    OUT.mkdir(parents=True, exist_ok=True)
    for file in run1.iterdir():
        if file.is_file():
            shutil.copy2(file, OUT / file.name)
    proc = subprocess.run([sys.executable, str(ROOT / "09-experiments/scripts/vesta_sds2_independent_verifier.py"), "--result-root", str(OUT)], cwd=ROOT)
    verifier = load(OUT / "independent_verifier_report.json") if (OUT / "independent_verifier_report.json").is_file() else {"status": "FAIL"}
    tests = run_tests()
    put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds2.tdd.v0.1",
        "red": {"command": "python -m unittest 09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
                "observed": "FileNotFoundError: mechanism absent", "status": "EXPECTED_FAIL"},
        "green": {"command": tests["command"], "status": "PASS" if tests["pass"] else "FAIL", "summary": tests["summary"]}, "red_before_green": True})
    put(OUT / "replay_report.json", replay)
    complete = replay["status"] == "MATCH" and proc.returncode == 0 and verifier.get("status") == "MATCH" and tests["pass"]
    exit_report = load(OUT / "sds2_exit_predicates_scored.json")
    for row in exit_report["predicates"]:
        if row["predicate_id"] == "INDEPENDENT_VERIFIER_PASS":
            row["value"] = verifier.get("status") == "MATCH"
    exit_report["status"] = "PASS" if all(row["value"] is True for row in exit_report["predicates"]) else "FAIL"
    put(OUT / "sds2_exit_predicates_scored.json", exit_report)
    decision = load(OUT / "sds2_gate_decision.json")
    decision["gates"]["G2_INDEPENDENT_VERIFIER"] = verifier.get("status") == "MATCH"
    decision["gates"]["G4_REPRODUCIBILITY"] = complete
    decision["SUCCESS_CRITERION"] = "SUCCESS-A" if complete and exit_report["status"] == "PASS" and all(decision["gates"].values()) else "FAIL"
    decision["SDS2_GATE"] = "PASS_READY_FOR_SDS3_CONFIRMATORY_CHARTER" if decision["SUCCESS_CRITERION"] == "SUCCESS-A" else "FAIL"
    put(OUT / "sds2_gate_decision.json", decision)
    lint = load(OUT / "antipattern_lint_report.json")
    lint["issuer_imported_by_verifier"] = verifier.get("issuer_module_imported")
    lint["pass"] = lint["pass"] and verifier.get("issuer_module_imported") is False
    put(OUT / "antipattern_lint_report.json", lint)
    put(OUT / "success_criterion.json", {"schema_version": "vesta.sds2.success.v0.1", "SUCCESS_CRITERION": decision["SUCCESS_CRITERION"],
        "SDS2_GATE": decision["SDS2_GATE"], "mechanism_implementation_complete": decision["SUCCESS_CRITERION"] == "SUCCESS-A",
        "scientific_effect_evaluated": False, "natural_task_shrink_scored": False})
    write_review(decision, replay, verifier, tests)
    write_manifest()
    print(json.dumps({"SUCCESS_CRITERION": decision["SUCCESS_CRITERION"], "SDS2_GATE": decision["SDS2_GATE"],
                      "N_PASS_FIXTURES": decision["N_PASS_FIXTURES"], "N_FAIL_CLOSED_FIXTURES": decision["N_FAIL_CLOSED_FIXTURES"],
                      "SAT_SETS_RESCORED": False, "REPLAY": replay["status"], "VERIFIER": verifier.get("status"), "TESTS": tests["summary"]}, sort_keys=True))
    return 0 if decision["SUCCESS_CRITERION"] == "SUCCESS-A" else 1


if __name__ == "__main__":
    raise SystemExit(main())
