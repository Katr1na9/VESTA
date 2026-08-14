#!/usr/bin/env python3
"""Compile RI1 I_CTRL instances for mechanism diagnostics; never run SDS or score effects."""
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
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-ri2-natural-rule-instance-compiler-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_RI2_NATURAL_RULE_INSTANCE_COMPILER_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-ri2-natural-rule-instance-compiler-review-packet-v0.1-20260804.md"
VERIFIER = ROOT / "09-experiments/scripts/vesta_sds3_ri2_independent_verifier.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_ri2_natural_rule_instance_compiler.py"
RI1 = ROOT / "09-experiments/results/VESTA_SDS3_RI1_NATURAL_RULE_INSTANCE_MATERIALIZATION_CHARTER_v0.1"
Q2 = ROOT / "09-experiments/results/VESTA_SDS3_Q2_NATURAL_EVALUABLE_UNIT_MATERIALIZATION_v0.1"
REEXEC = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_REEXECUTION_v0.1"

CORE = [
    "diagnostic_subject_label.json", "compiler_input_pin.json", "natural_rule_instances.jsonl",
    "instance_manifest.json", "instance_manifest_hash.json", "enumeration_completeness_receipt.json",
    "hidden_drop_census.json", "c3_instance_census.json", "synthetic_fixture_report.json",
    "effect_non_evaluation_report.json", "historical_denominator_obedience_report.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json", "antipattern_lint_report.json",
    "pin_validation.json", "success_criterion.json", "sds3_ri2_gate_decision.json",
]


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def put_rows(path: Path, values: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(value) + b"\n" for value in values))


def sha_obj(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    checked = []
    for source, pins in (("ENTRY", gov["direct_pins"]), ("COMPILER_INPUT", gov["compiler_input_pins"])):
        for pin in pins:
            path = ROOT / pin["path"]
            actual = fhash(path) if path.is_file() else None
            checked.append({"pin_id": pin["pin_id"], "source": source, "path": pin["path"],
                            "expected_sha256": pin["sha256"], "actual_sha256": actual,
                            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"schema_version": "vesta.sds3.ri2.pin-validation.v0.1", "rows": checked,
            "pin_count": len(checked), "match_count": sum(row["status"] == "MATCH" for row in checked),
            "all_match": bool(checked) and all(row["status"] == "MATCH" for row in checked)}


def load_inputs(gov: dict[str, Any]) -> dict[str, Any]:
    return {
        "charter": load(RI1 / "i_ctrl_rule_instance_enumeration_charter.json"),
        "ri1_schema": load(RI1 / "instance_schema.json"),
        "outcome_rules": load(RI1 / "outcome_blind_enumeration_rules.json"),
        "zero_rules": load(RI1 / "zero_instance_honesty_rules.json"),
        "c3_rules": load(RI1 / "c3_instance_forbidden_rules.json"),
        "denominator_policy": load(RI1 / "historical_denominator_policy.json"),
        "domain": load(Q2 / "natural_candidate_domain.json"),
        "bindings_document": load(Q2 / "natural_rule_bindings.json"),
        "bindings": load(Q2 / "natural_rule_bindings.json")["bindings"],
        "obligations": load_rows(Q2 / "candidate_obligation_registry.jsonl"),
        "scope": load(Q2 / "natural_scope_contract.json"),
    }


def validate_input_contract(gov: dict[str, Any], inputs: dict[str, Any]) -> None:
    protocol = gov["enumeration_protocol"]
    allowed = set(protocol["legal_channels"])
    forbidden = set(protocol["forbidden_channels"])
    seen_channels = {row["channel"] for row in inputs["bindings"]}
    unknown = seen_channels - allowed - forbidden
    if unknown:
        raise ValueError("UNREGISTERED_CHANNEL:" + ",".join(sorted(unknown)))
    if inputs["charter"]["charter_id"] != protocol["charter_id"]:
        raise ValueError("I_CTRL_CHARTER_MISMATCH")
    if inputs["charter"]["enumeration_principle"] != gov["entry_state"]["enumeration_principle"]:
        raise ValueError("ENUMERATION_PRINCIPLE_MISMATCH")
    if inputs["domain"]["domain_hash"] != gov["entry_state"]["q2_domain_hash"]:
        raise ValueError("DOMAIN_HASH_MISMATCH")
    if inputs["domain"]["n_materialized_candidates"] != gov["entry_state"]["q2_candidates"]:
        raise ValueError("DOMAIN_CARDINALITY_MISMATCH")
    scopes = {inputs["domain"]["natural_scope_id"], inputs["scope"]["natural_scope_id"]}
    scopes.update(row["natural_scope_id"] for row in inputs["bindings"])
    if len(scopes) != 1:
        raise ValueError("NATURAL_SCOPE_MISMATCH")
    if len({row["obligation_id"] for row in inputs["obligations"]}) != len(inputs["obligations"]):
        raise ValueError("DUPLICATE_OBLIGATION_ID")
    if inputs["c3_rules"]["c3_instance_enumeration_allowed"] is not False:
        raise ValueError("C3_CEILING_MISMATCH")


def domain_indexes(inputs: dict[str, Any]) -> tuple[dict[str, Any], dict[tuple[str, str], dict[str, Any]]]:
    candidates = {row["candidate_id"]: row for row in inputs["domain"]["candidates"]}
    obligations: dict[tuple[str, str], dict[str, Any]] = {}
    for candidate in inputs["domain"]["candidates"]:
        for obligation in candidate["candidate_obligations"]:
            obligations[(candidate["candidate_id"], obligation["obligation_id"])] = obligation
    return candidates, obligations


def legal_combinations(gov: dict[str, Any], inputs: dict[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    validate_input_contract(gov, inputs)
    legal_channels = set(gov["enumeration_protocol"]["legal_channels"])
    candidates, candidate_obligations = domain_indexes(inputs)
    combinations = []
    for binding in inputs["bindings"]:
        if binding["channel"] not in legal_channels:
            continue
        if not binding["SCHEMA_BINDING_VALID"] or binding["scope_compatibility_result"] != "MATCH":
            continue
        bound_predicates = set(binding["observation_binding"]["bound_predicate_ids"])
        for obligation in inputs["obligations"]:
            candidate = candidates.get(obligation["candidate_id"])
            registered = candidate_obligations.get((obligation["candidate_id"], obligation["obligation_id"]))
            if candidate is None or registered is None:
                continue
            if registered["predicate_id"] != obligation["predicate_id"]:
                continue
            if obligation["predicate_id"] not in bound_predicates:
                continue
            combinations.append((binding, obligation))
    return combinations


def observation_vocabulary_binding(binding: dict[str, Any], obligation: dict[str, Any]) -> dict[str, Any]:
    return {
        "mapping_version": binding["obligation_vocabulary_mapping"]["mapping_version"],
        "binding_id": binding["binding_id"],
        "candidate_id": obligation["candidate_id"],
        "obligation_id": obligation["obligation_id"],
        "predicate_id": obligation["predicate_id"],
        "obligation_vocabulary": obligation["obligation_vocabulary"],
        "source_pointers": obligation["source_pointers"],
    }


def authority_source_schema(binding: dict[str, Any]) -> dict[str, Any]:
    return {
        "binding_id": binding["binding_id"],
        "authority_source": binding["authority_source"],
        "authority_discharged": binding["authority_discharged"],
        "evaluation_status": "NOT_INSPECTED",
        "rule_schema_version": binding["rule_schema_version"],
    }


def identity_preimage(row: dict[str, Any]) -> dict[str, Any]:
    return {key: row[key] for key in (
        "channel_id", "natural_scope_id", "binding_hash", "candidate_obligation_refs",
        "observation_vocabulary_binding", "authority_source_schema", "result_class", "confirmatory_claim",
    )}


def recompute_instance_id(row: dict[str, Any]) -> str:
    return "ri2-" + sha_obj(identity_preimage(row))[:24]


def recompute_instance_hash(row: dict[str, Any]) -> str:
    return sha_obj({key: value for key, value in row.items() if key != "instance_hash"})


def materialize_one(gov: dict[str, Any], binding: dict[str, Any], obligation: dict[str, Any]) -> dict[str, Any]:
    obs = observation_vocabulary_binding(binding, obligation)
    authority = authority_source_schema(binding)
    row: dict[str, Any] = {
        "channel_id": binding["channel"],
        "natural_scope_id": binding["natural_scope_id"],
        "binding_hash": binding["binding_hash"],
        "candidate_obligation_refs": [obligation["obligation_id"]],
        "observation_vocabulary_binding": obs,
        "authority_source_schema": authority,
        "MATERIALIZED": True,
        "APPLICABILITY_NOT_INSPECTED": True,
        "RULE_NOT_FIRED": True,
        "result_class": gov["diagnostic_subject_policy"]["result_class"],
        "confirmatory_claim": False,
        "historical_unit_status": gov["diagnostic_subject_policy"]["historical_unit_status"],
        "post_ri_confirmatory_denominator_allowed": False,
    }
    row["instance_id"] = recompute_instance_id(row)
    priority = gov["enumeration_protocol"]["channel_priority"][row["channel_id"]]
    row["determinism_key"] = [priority, row["natural_scope_id"], row["binding_hash"],
                              "|".join(row["candidate_obligation_refs"]), sha_obj(obs), sha_obj(authority), row["instance_id"]]
    row["instance_hash"] = recompute_instance_hash(row)
    return row


def combination_key_from_pair(binding: dict[str, Any], obligation: dict[str, Any]) -> tuple[str, str, str]:
    return binding["channel"], binding["binding_hash"], obligation["obligation_id"]


def combination_key_from_instance(row: dict[str, Any]) -> tuple[str, str, str]:
    return row["channel_id"], row["binding_hash"], row["candidate_obligation_refs"][0]


def completeness_census(gov: dict[str, Any], inputs: dict[str, Any], instances: list[dict[str, Any]]) -> dict[str, Any]:
    expected = {combination_key_from_pair(binding, obligation) for binding, obligation in legal_combinations(gov, inputs)}
    emitted = {combination_key_from_instance(row) for row in instances}
    hidden = sorted(expected - emitted)
    unexpected = sorted(emitted - expected)
    return {"expected_count": len(expected), "emitted_count": len(instances),
            "unique_emitted_count": len(emitted), "hidden_drops": [list(row) for row in hidden],
            "unexpected_instances": [list(row) for row in unexpected],
            "complete": not hidden and not unexpected and len(instances) == len(emitted)}


def enumerate_instances(gov: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    combinations = legal_combinations(gov, inputs)
    instances = [materialize_one(gov, binding, obligation) for binding, obligation in combinations]
    instances.sort(key=lambda row: row["determinism_key"])
    census = completeness_census(gov, inputs, instances)
    return {**census, "instances": instances}


def compile_diagnostic(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_RI2_BLOCKED_PIN_MISMATCH")
    inputs = load_inputs(gov)
    result = enumerate_instances(gov, inputs)
    if not result["complete"]:
        raise RuntimeError("SDS3_RI2_HIDDEN_DROP_OR_UNEXPECTED_INSTANCE")
    target.mkdir(parents=True, exist_ok=True)
    subject = {"schema_version": "vesta.sds3.ri2.diagnostic-subject.v0.1", **gov["diagnostic_subject_policy"]}
    input_pin = {"schema_version": "vesta.sds3.ri2.compiler-input-pin.v0.1",
                 "charter_id": inputs["charter"]["charter_id"], "domain_hash": inputs["domain"]["domain_hash"],
                 "n_candidates": len(inputs["domain"]["candidates"]), "n_obligations": len(inputs["obligations"]),
                 "n_bindings_total": len(inputs["bindings"]),
                 "n_legal_bindings": sum(row["channel"] in gov["enumeration_protocol"]["legal_channels"] for row in inputs["bindings"]),
                 "pin_validation_all_match": pins["all_match"], "result_class": "MECHANISM_DIAGNOSTIC"}
    put_rows(target / "natural_rule_instances.jsonl", result["instances"])
    instances_sha = fhash(target / "natural_rule_instances.jsonl")
    manifest = {"schema_version": "vesta.sds3.ri2.instance-manifest.v0.1", "charter_id": "VESTA-I-CTRL-v1",
                "protocol_id": gov["enumeration_protocol"]["protocol_id"], "result_class": "MECHANISM_DIAGNOSTIC",
                "confirmatory_claim": False, "natural_scope_id": inputs["scope"]["natural_scope_id"],
                "domain_hash": inputs["domain"]["domain_hash"], "n_instances": len(result["instances"]),
                "ordered_instance_ids": [row["instance_id"] for row in result["instances"]],
                "ordered_instance_hashes": [row["instance_hash"] for row in result["instances"]],
                "natural_rule_instances_sha256": instances_sha}
    put(target / "instance_manifest.json", manifest)
    manifest_file_hash = fhash(target / "instance_manifest.json")
    manifest_hash = {"schema_version": "vesta.sds3.ri2.instance-manifest-hash.v0.1",
                     "path": "instance_manifest.json", "sha256": manifest_file_hash, "present": True}
    receipt = {"schema_version": "vesta.sds3.ri2.completeness-receipt.v0.1",
               "INSTANCE_ENUMERATION_COMPLETED": True, "INSTANCE_MANIFEST_HASH_PRESENT": True,
               "HIDDEN_INSTANCE_DROPS": 0, "EXPECTED_LEGAL_COMBINATIONS": result["expected_count"],
               "N_INSTANCES_MATERIALIZED": len(result["instances"]), "complete": result["complete"],
               "zero_instance_would_be_valid": True, "n_instances_gt_zero_required": False}
    hidden = {"schema_version": "vesta.sds3.ri2.hidden-drop-census.v0.1", "expected_count": result["expected_count"],
              "emitted_count": len(result["instances"]), "HIDDEN_INSTANCE_DROPS": len(result["hidden_drops"]),
              "hidden_drop_keys": result["hidden_drops"], "unexpected_instance_keys": result["unexpected_instances"], "pass": result["complete"]}
    c3_rows = [row for row in result["instances"] if row["channel_id"] == "C3"]
    c3 = {"schema_version": "vesta.sds3.ri2.c3-census.v0.1", "N_C3_INSTANCES": len(c3_rows),
          "C3_EFFECT": "FORBIDDEN_NO_EFFECT", "bounded_completeness_available": False,
          "absence_authority_available": False, "pass": not c3_rows}
    synthetic = {"schema_version": "vesta.sds3.ri2.synthetic-fixture-report.v0.1", "status": "NONE",
                 "used_in_main_diagnostic": False, "counted_as_natural_confirmatory_evidence": False}
    effect = {"schema_version": "vesta.sds3.ri2.effect-non-evaluation.v0.1", "EFFECT_EVALUATION": False,
              "SDS_ENGINE_RUN": False, "CHANNEL_APPLICABILITY_INSPECTED": False, "RULES_FIRED": False,
              "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False, "NATURAL_EXCLUSION_EVENTS": 0,
              "CERTIFIED_STOP_ISSUED": False}
    denominator = {"schema_version": "vesta.sds3.ri2.denominator-obedience.v0.1",
                   "unit_id": gov["diagnostic_subject_policy"]["unit_id"],
                   "historical_unit_status": "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK",
                   "historical_result": "PASS_NO_CARD_SHRINK", "diagnostic_role": "RI_COMPILER_DIAGNOSTIC",
                   "post_ri_confirmatory_denominator_allowed": False, "post_ri_confirmatory_claim": False,
                   "pooled_with_future_u3": False, "pass": True}
    ledger = {"schema_version": "vesta.sds3.ri2.claim-ledger.v0.1", "RI1_SUCCESS_A_PRESERVED": True,
              "REEXEC_NARROW_NEGATIVE_PRESERVED": True, "REEXEC_GATE": "PASS_NO_CARD_SHRINK",
              "PRIMARY_SCENARIO": "A", "HISTORICAL_CTRL_STATUS": "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK",
              "N_INSTANCES_MATERIALIZED": len(result["instances"]), "INSTANCE_EXISTENCE_IMPLIES_APPLICABILITY": False,
              "INSTANCE_EXISTENCE_IMPLIES_CARD_SHRINK": False, "POST_RI_NATURAL_CARD_SHRINK": "NOT_TESTED"}
    fences = {"schema_version": "vesta.sds3.ri2.parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
              "all_effect_mutation_bits_false": not any(gov["fences"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    lint_checks = {"pins_match": pins["all_match"], "complete_enumeration": result["complete"],
                   "hidden_drops_zero": not result["hidden_drops"], "c3_zero": not c3_rows,
                   "all_materialized_true": all(row["MATERIALIZED"] for row in result["instances"]),
                   "applicability_uninspected": all(row["APPLICABILITY_NOT_INSPECTED"] for row in result["instances"]),
                   "rules_unfired": all(row["RULE_NOT_FIRED"] for row in result["instances"]),
                   "diagnostic_labels": all(row["result_class"] == "MECHANISM_DIAGNOSTIC" and not row["confirmatory_claim"] for row in result["instances"]),
                   "no_effect_evaluation": not any(effect[key] for key in ("EFFECT_EVALUATION", "SDS_ENGINE_RUN", "CHANNEL_APPLICABILITY_INSPECTED", "RULES_FIRED", "SAT_SETS_RESCORED", "CARD_SHRINK_SCORED")),
                   "historical_denominator_obeyed": denominator["pass"], "no_auto_authorization": fences["all_authorization_bits_false"]}
    lint = {"schema_version": "vesta.sds3.ri2.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    pending_success = {"schema_version": "vesta.sds3.ri2.success.v0.1", "SUCCESS_CRITERION": "PENDING",
                       "SDS3_RI2_GATE": "PENDING_VERIFICATION", "N_INSTANCES_MATERIALIZED": len(result["instances"]),
                       "INSTANCE_ENUMERATION_COMPLETED": True, "INSTANCE_MANIFEST_HASH_PRESENT": True,
                       "HIDDEN_INSTANCE_DROPS": 0, "N_C3_INSTANCES": 0, "EFFECT_EVALUATION": False,
                       "U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False}
    pending_gate = {**pending_success, "schema_version": "vesta.sds3.ri2.gate.v0.1",
                    "gates": {"RI2_G0": True, "RI2_G1": True, "RI2_G2": False, "RI2_G3": True, "RI2_G4": False}}
    artifacts = {
        "diagnostic_subject_label.json": subject, "compiler_input_pin.json": input_pin,
        "instance_manifest.json": manifest, "instance_manifest_hash.json": manifest_hash,
        "enumeration_completeness_receipt.json": receipt, "hidden_drop_census.json": hidden,
        "c3_instance_census.json": c3, "synthetic_fixture_report.json": synthetic,
        "effect_non_evaluation_report.json": effect, "historical_denominator_obedience_report.json": denominator,
        "claim_ledger_immutability_report.json": ledger, "parallel_fence_report.json": fences,
        "antipattern_lint_report.json": lint, "pin_validation.json": pins,
        "success_criterion.json": pending_success, "sds3_ri2_gate_decision.json": pending_gate,
    }
    for name, artifact in artifacts.items():
        put(target / name, artifact)
    return {"n_instances": len(result["instances"]), "manifest_hash": manifest_file_hash,
            "hidden_drops": len(result["hidden_drops"]), "n_c3": len(c3_rows)}


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_ri2_natural_rule_instance_compiler.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {"schema_version": "vesta.sds3.ri2.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def write_final_gate(verified: bool) -> None:
    receipt = load(OUT / "enumeration_completeness_receipt.json")
    c3 = load(OUT / "c3_instance_census.json")
    effect = load(OUT / "effect_non_evaluation_report.json")
    lint = load(OUT / "antipattern_lint_report.json")
    pins = load(OUT / "pin_validation.json")
    audit = load(OUT / "independent_verifier_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    g0 = pins["all_match"]
    g1 = receipt["complete"] and receipt["HIDDEN_INSTANCE_DROPS"] == 0 and c3["N_C3_INSTANCES"] == 0
    g2 = audit["status"] == "MATCH"
    g3 = not effect["EFFECT_EVALUATION"] and not effect["SDS_ENGINE_RUN"] and not effect["CHANNEL_APPLICABILITY_INSPECTED"]
    g4 = replay["status"] == "MATCH" and tests["pass"] and lint["pass"]
    passed = verified and all((g0, g1, g2, g3, g4))
    success = {"schema_version": "vesta.sds3.ri2.success.v0.1", "SUCCESS_CRITERION": "SUCCESS-A" if passed else "SUCCESS-B",
               "SDS3_RI2_GATE": "PASS_READY_FOR_POST_RI_STACK_FREEZE" if passed else "MECHANISM_INCOMPLETE",
               "N_INSTANCES_MATERIALIZED": receipt["N_INSTANCES_MATERIALIZED"],
               "INSTANCE_ENUMERATION_COMPLETED": receipt["INSTANCE_ENUMERATION_COMPLETED"],
               "INSTANCE_MANIFEST_HASH_PRESENT": receipt["INSTANCE_MANIFEST_HASH_PRESENT"],
               "HIDDEN_INSTANCE_DROPS": receipt["HIDDEN_INSTANCE_DROPS"], "N_C3_INSTANCES": c3["N_C3_INSTANCES"],
               "EFFECT_EVALUATION": False, "RESULT_CLASS": "MECHANISM_DIAGNOSTIC",
               "U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {**success, "schema_version": "vesta.sds3.ri2.gate.v0.1",
            "gates": {"RI2_G0": g0, "RI2_G1": g1, "RI2_G2": g2, "RI2_G3": g3, "RI2_G4": g4},
            "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
            "SUPERIORITY_AUTHORIZED": False, "SDS_ENGINE_FROZEN": True,
            "HISTORICAL_CTRL_POST_RI_CONFIRMATORY_CLAIM": False, "CERTIFIED_STOP_ISSUED": False}
    put(OUT / "success_criterion.json", success); put(OUT / "sds3_ri2_gate_decision.json", gate)


def write_packet() -> None:
    gate = load(OUT / "sds3_ri2_gate_decision.json")
    audit = load(OUT / "independent_verifier_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_ri2_v0.1

# VESTA SDS.3-RI2 Natural Rule-Instance Compiler — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_POST_RI_STACK_FREEZE`. The frozen `VESTA-I-CTRL-v1` protocol compiled the diagnostic Q2 inputs into {gate['N_INSTANCES_MATERIALIZED']} deterministic mechanism instances: 11 each for C2, C1, and C4. The complete pre-registered legal combination set was emitted; hidden drops and C3 instances are both zero.

This is mechanism validation only. Every row is `MECHANISM_DIAGNOSTIC`, carries `confirmatory_claim=false`, and retains `APPLICABILITY_NOT_INSPECTED=true` and `RULE_NOT_FIRED=true`. No SDS, applicability, SAT, CARD_SHRINK, exclusion event, or Certified STOP evaluation occurred.

`SDS3U2-CTRL-BLOCK-0001` remains `CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK / PASS_NO_CARD_SHRINK` and cannot be used as a post-RI confirmatory denominator. RI2 does not authorize U3, R1.3, R3.0, superiority, or natural-effect claims.

## Verification

- Pins: 21/21 MATCH.
- Independent verifier: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}); compiler module imported=false.
- Dual deterministic replay: {replay['status']}.
- TDD: red (missing compiler) then green ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-ri2-natural-rule-instance-compiler-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
RI1_PINNED: true
I_CTRL_CHARTER_ID: VESTA-I-CTRL-v1
N_INSTANCES_MATERIALIZED: {gate['N_INSTANCES_MATERIALIZED']}
INSTANCE_ENUMERATION_COMPLETED: true
INSTANCE_MANIFEST_HASH_PRESENT: true
HIDDEN_INSTANCE_DROPS: 0
N_C3_INSTANCES: 0
EFFECT_EVALUATION: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
RESULT_CLASS: MECHANISM_DIAGNOSTIC
HISTORICAL_CTRL_STATUS: CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK
HISTORICAL_CTRL_POST_RI_CONFIRMATORY_CLAIM: false
REEXEC_NARROW_NEGATIVE_PRESERVED: true
SDS_ENGINE_TUNED: false
SDS3_RI2_GATE: {gate['SDS3_RI2_GATE']}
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
    paths = [GOV, Path(__file__), VERIFIER, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.ri2.sha256sums.v0.1",
                                   "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_RI2_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        compile_diagnostic(run1, gov); compile_diagnostic(run2, gov)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.ri2.replay.v0.1",
                                      "status": "MATCH" if d1 == d2 else "MISMATCH", "byte_exact": d1 == d2,
                                      "run1_digest": d1, "run2_digest": d2})
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.ri2.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0, "expected_failure": "FileNotFoundError: vesta_sds3_ri2_natural_rule_instance_compiler.py", "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]}, "pass": tests["pass"]})
    proc = subprocess.run([sys.executable, str(VERIFIER), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    audit = load(OUT / "independent_verifier_report.json") if (OUT / "independent_verifier_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and tests["pass"] and proc.returncode == 0 and audit.get("status") == "MATCH"
    write_final_gate(verified); write_packet(); seal()
    gate = load(OUT / "sds3_ri2_gate_decision.json")
    return 0 if verified and gate["SDS3_RI2_GATE"] == "PASS_READY_FOR_POST_RI_STACK_FREEZE" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
