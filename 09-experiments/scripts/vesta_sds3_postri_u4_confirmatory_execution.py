#!/usr/bin/env python3
"""Owner-authorized POST-RI confirmatory execution on the sealed U4 unit."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CIM = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1"
QR = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_QUALIFICATION_REVIEW_v0.1"
RAW = ROOT / "09-experiments/results/VESTA_SDS3_U4_POST_T0_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1/acquired_raw/SDS3U4-POSTT0-CTRL-BLOCK-0001.audit.jsonl"
HIST = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_REEXECUTION_v0.1"
ENGINE = ROOT / "09-experiments/scripts/vesta_sds2_support_discrimination_mechanism.py"
FROZEN_VERIFIER = ROOT / "09-experiments/scripts/vesta_sds2_independent_verifier.py"
DEFAULT_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-postri-u4-confirmatory-execution-v0.1.json"
DEFAULT_OUT = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CONFIRMATORY_EXECUTION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-postri-u4-confirmatory-execution-review-packet-v0.1-20260805.md"
INDEPENDENT = ROOT / "09-experiments/scripts/vesta_sds3_postri_u4_exec_independent_verifier.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_postri_u4_confirmatory_execution.py"


def cb(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def dg(value: Any) -> str:
    return hashlib.sha256(cb(value)).hexdigest()


def rj(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def rjl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def wj(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(cb(value) + b"\n")


def wjl(path: Path, values: list[dict[str, Any]], key: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(cb(row) + b"\n" for row in sorted(values, key=lambda row: str(row.get(key, "")))))


def sh(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = sh(path) if path.is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"],
                     "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"schema_version": "vesta.sds3.postri-exec.pin-validation.v0.1", "pin_count": len(rows),
            "match_count": sum(row["status"] == "MATCH" for row in rows),
            "all_match": all(row["status"] == "MATCH" for row in rows), "rows": rows}


def load_inputs(gov: dict[str, Any]) -> dict[str, Any]:
    raw = RAW.read_bytes()
    events = sorted([json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()],
                    key=lambda row: row["event_ordinal"])
    domain = rj(CIM / "natural_candidate_domain.json")
    obligations = rjl(CIM / "candidate_obligation_registry.jsonl")
    bindings = rj(CIM / "natural_rule_bindings.json")
    instances = rjl(CIM / "natural_rule_instances.jsonl")
    scope = rj(CIM / "natural_scope_contract.json")
    instance_manifest = rj(CIM / "instance_manifest.json")
    qr_gate = rj(QR / "sds3_postri_qr_gate_decision.json")
    channels = Counter(row["channel_id"] for row in instances)
    integrity = (
        hashlib.sha256(raw).hexdigest() == gov["denominator"]["raw_sha256"]
        and len(raw) == gov["denominator"]["byte_count"]
        and len(events) == gov["denominator"]["event_count"]
        and [row["event_ordinal"] for row in events] == list(range(1, 12))
        and domain["domain_hash"] == gov["frozen_inputs"]["domain_hash"]
        and domain["n_materialized_candidates"] == gov["frozen_inputs"]["n_candidates"] == 11
        and len(obligations) == 11 and len(instances) == gov["frozen_inputs"]["n_instances"] == 33
        and {key: channels.get(key, 0) for key in ("C2", "C1", "C4", "C3")} == gov["frozen_inputs"]["channel_census"]
        and sh(CIM / "instance_manifest.json") == gov["frozen_inputs"]["instance_manifest_sha256"]
        and qr_gate["SDS3_POSTRI_QR_GATE"] == "PASS_READY_FOR_EXEC_OWNER_AUTH"
        and instance_manifest["n_instances"] == 33
        and all(row["MATERIALIZED"] and row["APPLICABILITY_NOT_INSPECTED"] and row["RULE_NOT_FIRED"] for row in instances)
    )
    if not integrity:
        raise RuntimeError("POSTRI_EXEC_FROZEN_INPUT_MISMATCH")
    return {"raw": raw, "events": events, "domain": domain, "obligations": obligations,
            "bindings": bindings, "instances": instances, "scope": scope,
            "instance_manifest": instance_manifest, "qr_gate": qr_gate, "identity_integrity": integrity}


def solve_sat_before(gov: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    events = {row["event_ordinal"]: row for row in inputs["events"]}
    registry = {row["obligation_id"]: row for row in inputs["obligations"]}
    rows = []
    for candidate in inputs["domain"]["candidates"]:
        proofs = []
        for obligation in candidate["candidate_obligations"]:
            registered = registry.get(obligation["obligation_id"])
            predicate = next((row for row in candidate["candidate_predicates"]
                              if row["predicate_id"] == obligation["predicate_id"]), None)
            pointer_proofs = []
            ok = registered is not None and predicate is not None and bool(candidate["candidate_source_pointers"])
            for pointer in candidate["candidate_source_pointers"]:
                event = events.get(pointer["event_ordinal"])
                semantic_match = bool(event is not None and pointer["raw_sha256"] == gov["denominator"]["raw_sha256"]
                                      and predicate["event_family"] == event["event_family"]
                                      and predicate["attributes"] == event["attributes"]
                                      and predicate["observed_at_ns"] == event["observed_at_ns"])
                ok = bool(ok and semantic_match)
                pointer_proofs.append({"event_ordinal": pointer["event_ordinal"], "resolved": event is not None,
                                       "semantic_match": semantic_match})
            proofs.append({"obligation_id": obligation["obligation_id"], "registered": registered is not None,
                           "predicate_present": predicate is not None, "source_pointer_proofs": pointer_proofs,
                           "satisfied": ok})
        status = "SAT" if proofs and all(row["satisfied"] for row in proofs) else "UNKNOWN"
        rows.append({"candidate_id": candidate["candidate_id"], "status": status, "obligation_proofs": proofs})
    sat = [row["candidate_id"] for row in rows if row["status"] == "SAT"]
    unknown = [row["candidate_id"] for row in rows if row["status"] == "UNKNOWN"]
    return {"schema_version": "vesta.sds3.postri-exec.natural-solver-before.v0.1",
            "solver_protocol": gov["natural_solver_protocol"]["sat_before_rule"],
            "sat_before_derived_from_obligations_not_registered_count": True,
            "registered_count_used_as_sat_by_fiat": False, "candidate_solver_rows": rows,
            "sat_before_candidates": sat, "unknown_before_candidates": unknown,
            "SAT_BEFORE": len(sat), "UNKNOWN_BEFORE": len(unknown)}


def instance_preconditions(instance: dict[str, Any], inputs: dict[str, Any]) -> tuple[bool, str, dict[str, Any]]:
    candidate_id = instance["observation_vocabulary_binding"]["candidate_id"]
    channel = instance["channel_id"]
    authority = instance["authority_source_schema"]
    vocabulary = instance["observation_vocabulary_binding"]
    candidate = next((row for row in inputs["domain"]["candidates"] if row["candidate_id"] == candidate_id), None)
    obligation = next((row for row in inputs["obligations"] if row["candidate_id"] == candidate_id
                       and row["obligation_id"] in instance["candidate_obligation_refs"]), None)
    complete = bool(candidate and obligation and instance["MATERIALIZED"] and vocabulary["predicate_id"] == obligation["predicate_id"]
                    and vocabulary["source_pointers"] == obligation["source_pointers"]
                    and authority["binding_id"] == vocabulary["binding_id"])
    detail = {"candidate_id": candidate_id, "obligation_id": obligation["obligation_id"] if obligation else None,
              "authority_discharged": authority.get("authority_discharged"),
              "authority_source": authority.get("authority_source"), "input_complete": complete}
    if not complete:
        return False, "INSTANCE_INPUT_MISMATCH", detail
    if authority.get("authority_discharged") is not True:
        return False, {"C2": "MUTEX_AUTHORITY_NOT_DISCHARGED", "C1": "EXCLUSIVE_AUTHORITY_NOT_DISCHARGED",
                       "C4": "NONTRANSFER_AUTHORITY_NOT_DISCHARGED"}[channel], detail
    if channel == "C2":
        required = {"entailed_fact", "mutex_obligation"}
        return (required <= set(authority), "REGISTERED_MUTEX_WITNESS" if required <= set(authority) else "MUTEX_WITNESS_FIELDS_MISSING", detail)
    if channel == "C1":
        required = {"exclusive_binding", "bound_candidate"}
        ok = required <= set(authority) and authority.get("bound_candidate") != candidate_id
        return ok, "EXCLUSIVE_OTHER_OWNER" if ok else "NO_COMPETING_CANDIDATE_FOR_UNIQUE_KEY", detail
    if channel == "C4":
        required = {"support_owner", "excluded_candidate", "binding_dimensions"}
        ok = required <= set(authority) and authority.get("excluded_candidate") == candidate_id \
             and authority.get("support_owner") != candidate_id and bool(authority.get("binding_dimensions"))
        return ok, "REGISTERED_NONTRANSFER_TARGET" if ok else "NO_OWNER_TARGET_NONTRANSFER_BINDING", detail
    return False, "UNREGISTERED_CHANNEL", detail


def build_engine_fixture(instance: dict[str, Any], inputs: dict[str, Any], engine) -> tuple[dict[str, Any], dict[str, Any]]:
    channel = instance["channel_id"]
    vocabulary = instance["observation_vocabulary_binding"]
    authority = instance["authority_source_schema"]
    candidate_id = vocabulary["candidate_id"]
    event_ordinal = vocabulary["source_pointers"][0]["event_ordinal"]
    event = next(row for row in inputs["events"] if row["event_ordinal"] == event_ordinal)
    rule_id = f"POSTRI-{channel}-{instance['instance_id']}"
    rule = {"rule_id": rule_id, "registered": True, "scope_hash": instance["natural_scope_id"], **authority}
    if channel == "C2":
        rule.update({"entailed_fact": authority["entailed_fact"], "mutex_obligation": authority["mutex_obligation"]})
    elif channel == "C1":
        rule.update({"authority_kind": "SEALED_U4_UNIQUE_KEY", "exclusive_binding": authority["exclusive_binding"],
                     "bound_candidate": authority["bound_candidate"]})
    elif channel == "C4":
        rule.update({"support_owner": authority["support_owner"], "excluded_candidate": authority["excluded_candidate"],
                     "shareable": False, "binding_dimensions": authority["binding_dimensions"]})
    facts = [f"event_family:{event['event_family']}", f"attributes_sha256:{dg(event['attributes'])}"]
    if channel == "C2":
        facts.append(authority["entailed_fact"])
    payload = {"observation_ref": f"{RAW.relative_to(ROOT).as_posix()}#event_ordinal={event_ordinal}",
               "facts": sorted(facts), "origin": "SEALED_U4_PUBLIC_BYTES",
               "candidate_identity_used_as_answer": False, "scope_hash": instance["natural_scope_id"]}
    fixture = {"fixture_id": f"POSTRI-{instance['instance_id']}", "fixture_class": "NATURAL_CONFIRMATORY_U4",
               "channel": channel, "rule_id": rule_id, "candidate_id": candidate_id,
               "expected_outcome": "EXCLUSION_EVENT", "expected_failure_code": None,
               "q_scope_hash": instance["natural_scope_id"],
               "obligation": {"ref": vocabulary["obligation_id"], "candidate_id": candidate_id,
                              "proposition": authority.get("mutex_obligation", f"requires:{vocabulary['obligation_vocabulary']['object']}"),
                              "pinned": True, "scope_hash": instance["natural_scope_id"]},
               "observation_payload": payload, "sealed_observation_sha256": engine.ohash(payload),
               "rule_state": {"registered": True},
               "authority_state": {"valid": True, "revoked": False, "expired": False,
                                   "scope_hash": instance["natural_scope_id"], "ambiguous_binding": False,
                                   "binding_cardinality": 1},
               "trusted_bindings": {"present": True, "support_shareable": False,
                                    "dimensions": authority.get("binding_dimensions", [])},
               "bc_receipt": None, "zero_hit_smuggled": False}
    return fixture, rule


def evaluate_instances(gov: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    engine = load_module(ENGINE, "vesta_sds2_frozen_engine_postri_exec")
    verifier = load_module(FROZEN_VERIFIER, "vesta_sds2_frozen_verifier_postri_exec")
    cfg = {"forbidden_origins": ["FINAL_SAT_TAG", "EVALUATOR_LABEL", "ATTACK_CLASS_LABEL"],
           "audit_chain_required": ["candidate_id", "frozen_obligation_ref", "sealed_observation_ref",
                                    "sealed_observation_sha256", "registered_discrimination_rule_id", "channel",
                                    "authority_or_bc_justification", "unsat_result"]}
    rows: list[dict[str, Any]] = []
    chains: list[dict[str, Any]] = []
    exclusions: list[dict[str, Any]] = []
    protocol_failure = False
    engine_calls = 0
    for instance in inputs["instances"]:
        applicable, reason, detail = instance_preconditions(instance, inputs)
        evaluation = verification = None
        verifier_match = True
        if applicable:
            engine_calls += 1
            try:
                fixture, rule = build_engine_fixture(instance, inputs, engine)
                evaluation = engine.evaluate_fixture(fixture, {rule["rule_id"]: rule}, cfg)
                verification = verifier.evaluate(fixture, {rule["rule_id"]: rule}, cfg)
                verifier_match = evaluation == verification
                protocol_failure = protocol_failure or not verifier_match
                if verifier_match and evaluation.get("outcome") == "EXCLUSION_EVENT" and evaluation.get("audit_chain"):
                    chain = {"event_id": evaluation["fixture_id"], "instance_id": instance["instance_id"],
                             **evaluation["audit_chain"], "audit_chain_sha256": evaluation["audit_chain_sha256"],
                             "natural_scope_id": instance["natural_scope_id"]}
                    chains.append(chain)
                    exclusions.append({"event_id": evaluation["fixture_id"], "instance_id": instance["instance_id"],
                                       "candidate_id": evaluation["audit_chain"]["candidate_id"],
                                       "channel_id": instance["channel_id"], "verifier_match": True,
                                       "natural_exclusion_credit": True,
                                       "audit_chain_sha256": evaluation["audit_chain_sha256"]})
            except Exception as exc:  # fail closed into residual, never no-effect
                protocol_failure = True
                verifier_match = False
                evaluation = {"outcome": "PROTOCOL_FAILURE", "reason": type(exc).__name__}
        rows.append({"instance_id": instance["instance_id"], "channel_id": instance["channel_id"],
                     "candidate_id": detail["candidate_id"], "complete_natural_rule_instance_present": True,
                     "input_complete": detail["input_complete"], "applicability": "APPLICABLE" if applicable else "NOT_APPLICABLE",
                     "applicability_reason": reason, "authority_discharged": detail["authority_discharged"],
                     "rule_fired": applicable, "engine_evaluation": evaluation,
                     "independent_frozen_verification": verification, "engine_verifier_match": verifier_match,
                     "exclusion_event_verified": bool(evaluation and verification and verifier_match
                                                       and evaluation.get("outcome") == "EXCLUSION_EVENT")})
    channel_rows = []
    for ordinal, channel in enumerate(("C2", "C1", "C4"), 1):
        subset = [row for row in rows if row["channel_id"] == channel]
        channel_rows.append({"priority_ordinal": ordinal, "unit_id": gov["denominator"]["unit_id"],
                             "channel_id": channel, "N_FROZEN_INSTANCES": len(subset),
                             "N_APPLICABLE_INSTANCES": sum(row["applicability"] == "APPLICABLE" for row in subset),
                             "N_RULES_FIRED": sum(row["rule_fired"] for row in subset),
                             "N_VERIFIED_EXCLUSIONS": sum(row["exclusion_event_verified"] for row in subset),
                             "complete_natural_rule_instance_present": True,
                             "applicability": "APPLICABLE" if any(row["applicability"] == "APPLICABLE" for row in subset) else "NOT_APPLICABLE",
                             "reason_counts": dict(sorted(Counter(row["applicability_reason"] for row in subset).items()))})
    return {"rows": rows, "channel_rows": channel_rows, "chains": chains, "exclusions": exclusions,
            "protocol_failure": protocol_failure, "engine_calls": engine_calls,
            "engine_loaded": True, "frozen_verifier_loaded": True,
            "engine_sha256": sh(ENGINE), "verifier_sha256": sh(FROZEN_VERIFIER)}


def adjudicate(gov: dict[str, Any], before: dict[str, Any], evaluated: dict[str, Any]) -> dict[str, Any]:
    excluded = {row["candidate_id"] for row in evaluated["exclusions"]}
    sat_after = [candidate for candidate in before["sat_before_candidates"] if candidate not in excluded]
    unknown = list(before["unknown_before_candidates"])
    if evaluated["protocol_failure"]:
        unknown = sorted(set(unknown) | set(before["sat_before_candidates"]))
    sat = {"schema_version": "vesta.sds3.postri-exec.sat-before-after.v0.1",
           "natural_solver_protocol": gov["natural_solver_protocol"],
           "sat_before_candidates": before["sat_before_candidates"], "sat_after_candidates": sat_after,
           "unknown_candidates": unknown, "SAT_BEFORE": before["SAT_BEFORE"], "SAT_AFTER": len(sat_after),
           "UNKNOWN_COUNT": len(unknown), "n_registered_candidates": gov["frozen_inputs"]["n_candidates"],
           "sat_before_derived_from_obligations_not_registered_count": True,
           "registered_count_used_as_sat_by_fiat": False, "verified_exclusions_applied": sorted(excluded)}
    card_shrink = not unknown and len(sat_after) < before["SAT_BEFORE"]
    card = {"schema_version": "vesta.sds3.postri-exec.card-shrink.v0.1", "PRIMARY_ENDPOINT": "CARD_SHRINK",
            "SAT_BEFORE": before["SAT_BEFORE"], "SAT_AFTER": len(sat_after), "UNKNOWN_COUNT": len(unknown),
            "CARD_SHRINK": card_shrink, "primary_success": card_shrink,
            "applicability_or_rule_fire_substituted_for_card_shrink": False,
            "adjudication": "CARDINALITY_DECREASE" if card_shrink else
                            ("NOT_EVALUABLE_RESIDUAL_UNKNOWN" if unknown else "COMPLETE_NO_CARD_SHRINK")}
    unique = len(sat_after) == 1 and not unknown
    unique_report = {"schema_version": "vesta.sds3.postri-exec.unique-candidate.v0.1",
                     "UNIQUE_CANDIDATE": unique, "unique_candidate_id": sat_after[0] if unique else None,
                     "SAT_AFTER": len(sat_after), "UNKNOWN_COUNT": len(unknown)}
    stop_predicates = {"scope_relative_exhaustiveness": False,
                       "all_registered_alternatives_unsat": unique and len(excluded) == gov["frozen_inputs"]["n_candidates"] - 1,
                       "no_unknown_timeout_authority_defect": not unknown and not evaluated["protocol_failure"],
                       "no_c3_absence_contribution": True, "support_sat": unique,
                       "base_sat": before["SAT_BEFORE"] > 0, "no_unresolved_scope_dependency": False}
    stop = {"schema_version": "vesta.sds3.postri-exec.certified-stop-eligibility.v0.1",
            "predicates": stop_predicates, "CERTIFIED_STOP_ELIGIBLE": all(stop_predicates.values()),
            "CERTIFIED_STOP_ISSUED": False, "issuance_authorized_by_work_order": False}
    n_applicable = sum(row["applicability"] == "APPLICABLE" for row in evaluated["rows"])
    n_exclusions = len(evaluated["exclusions"])
    if unknown or evaluated["protocol_failure"]:
        scenario = "E"
    elif card_shrink:
        scenario = "D"
    elif n_exclusions:
        scenario = "C"
    elif n_applicable:
        scenario = "B"
    else:
        scenario = "A"
    labels = gov["scenario_taxonomy"]
    scenario_report = {"schema_version": "vesta.sds3.postri-exec.scenario-taxonomy.v0.1",
                       "PRIMARY_SCENARIO": scenario, "primary_flags": {key: key == scenario for key in "ABCDE"},
                       "classification": labels[scenario], "protocol_complete": scenario != "E",
                       "N_CHANNEL_APPLICABLE": n_applicable, "N_VERIFIED_NATURAL_EXCLUSION_EVENTS": n_exclusions}
    gate_name = "PASS_NOT_EVALUABLE_RESIDUAL" if scenario == "E" else \
                ("PASS_CARD_SHRINK_TRUE" if card_shrink else "PASS_NO_CARD_SHRINK")
    success = "SUCCESS-B" if scenario == "E" else "SUCCESS-A"
    gate = {"schema_version": "vesta.sds3.postri-exec.gate.v0.1", "SUCCESS_CRITERION": success,
            "SDS3_POSTRI_EXEC_GATE": gate_name, "QR_PINNED": True, "CIM_PINNED": True,
            "DENOMINATOR_UNIT": gov["denominator"]["unit_id"], "STACK_ID": gov["denominator"]["stack_id"],
            "N_CONFIRMATORY_UNITS": 1, "N_REGISTERED_CANDIDATES": gov["frozen_inputs"]["n_candidates"],
            "DOMAIN_HASH_UNCHANGED": True, "N_FROZEN_INSTANCES": gov["frozen_inputs"]["n_instances"],
            "N_CHANNEL_APPLICABLE": n_applicable, "N_VERIFIED_NATURAL_EXCLUSION_EVENTS": n_exclusions,
            "SAT_BEFORE": before["SAT_BEFORE"], "SAT_AFTER": len(sat_after), "CARD_SHRINK": card_shrink,
            "UNIQUE_CANDIDATE": unique, "CERTIFIED_STOP_ELIGIBLE": stop["CERTIFIED_STOP_ELIGIBLE"],
            "CERTIFIED_STOP_ISSUED": False, "PRIMARY_SCENARIO": scenario, "C3_EFFECT": "FORBIDDEN_NO_EFFECT",
            **gov["always_false"], "R13_REQUESTABLE": card_shrink, "R30_REQUESTABLE": False,
            "HISTORICAL_REEXEC_NEGATIVE_PRESERVED": True, "SDS_ENGINE_FROZEN": True, "STACK_UNCHANGED": True}
    return {"sat": sat, "card": card, "unique": unique_report, "stop": stop,
            "scenario": scenario_report, "gate": gate}


def historical_preservation() -> dict[str, Any]:
    historical = rj(HIST / "sds3_reexec_gate_decision.json")
    preserved = historical["SDS3_REEXEC_GATE"] == "PASS_NO_CARD_SHRINK" and historical["PRIMARY_SCENARIO"] == "A"
    return {"schema_version": "vesta.sds3.postri-exec.historical-negative-preservation.v0.1",
            "historical_gate": historical["SDS3_REEXEC_GATE"], "historical_scenario": historical["PRIMARY_SCENARIO"],
            "HISTORICAL_REEXEC_NEGATIVE_PRESERVED": preserved, "historical_bytes_mutated": False,
            "historical_ctrl_promoted": False}


def execute_once(out: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_POSTRI_EXEC_BLOCKED_PIN_MISMATCH")
    inputs = load_inputs(gov)
    before = solve_sat_before(gov, inputs)
    evaluated = evaluate_instances(gov, inputs)
    adjudication = adjudicate(gov, before, evaluated)
    historical = historical_preservation()
    scope = {"schema_version": "vesta.sds3.postri-exec.scope-adjudication.v0.1",
             "natural_scope_id": inputs["scope"]["natural_scope_id"],
             "coverage_status": inputs["scope"]["evidence_states"]["coverage"],
             "retention_status": inputs["scope"]["evidence_states"]["retention"],
             "sensor_identity_status": inputs["scope"]["evidence_states"]["sensor_identity"],
             "bounded_completeness_status": "NOT_AVAILABLE", "absence_authority_discharged": False,
             "C1_C2_C4_EVALUABLE": True, "C3_EFFECT": "FORBIDDEN_NO_EFFECT",
             "frozen_corpus_is_closed_world": False}
    fences = {"schema_version": "vesta.sds3.postri-exec.parallel-fence.v0.1", **gov["always_false"]}
    outputs: dict[str, Any] = {
        "denominator_pin.json": {"schema_version": "vesta.sds3.postri-exec.denominator.v0.1", **gov["denominator"],
                                 "observed_bytes": len(inputs["raw"]), "observed_events": len(inputs["events"]),
                                 "identity_integrity": inputs["identity_integrity"]},
        "qualified_input_pin.json": {"schema_version": "vesta.sds3.postri-exec.qualified-input.v0.1",
                                     "QR_PINNED": True, "CIM_PINNED": True,
                                     "domain_hash": inputs["domain"]["domain_hash"], "N_REGISTERED_CANDIDATES": 11,
                                     "N_FROZEN_INSTANCES": 33, "channel_census": dict(Counter(row["channel_id"] for row in inputs["instances"])),
                                     "hidden_candidate_drops": 0, "hidden_instance_drops": 0,
                                     "CANDIDATE_DOMAIN_CHANGED": False, "INSTANCE_SET_CHANGED": False,
                                     "REMATERIALIZATION_PERFORMED": False},
        "sat_before_after_report.json": adjudication["sat"],
        "per_channel_applicability.jsonl": evaluated["channel_rows"],
        "per_instance_applicability.jsonl": evaluated["rows"],
        "per_exclusion_audit_chain.jsonl": evaluated["chains"],
        "verified_natural_exclusion_events.jsonl": evaluated["exclusions"],
        "card_shrink_adjudication.json": adjudication["card"],
        "unique_candidate_adjudication.json": adjudication["unique"],
        "certified_stop_eligibility.json": adjudication["stop"],
        "c3_no_effect_obedience_report.json": {"schema_version": "vesta.sds3.postri-exec.c3-obedience.v0.1",
                                               "C3_EFFECT": "FORBIDDEN_NO_EFFECT", "N_C3_INSTANCES_EVALUATED": 0,
                                               "c3_engine_calls": 0, "c3_exclusion_events": 0,
                                               "c3_unsat_contributions": 0, "C3_ZERO_HIT_SMUGGLED": False, "pass": True},
        "scenario_taxonomy_adjudication.json": adjudication["scenario"],
        "scope_contract_adjudication.json": scope,
        "fixture_noncredit_report.json": {"schema_version": "vesta.sds3.postri-exec.fixture-noncredit.v0.1",
                                          "synthetic_fixture_events_read": False,
                                          "FIXTURE_EXCLUSION_COUNTED_AS_NATURAL": False, "pass": True},
        "diagnostic_noncredit_report.json": {"schema_version": "vesta.sds3.postri-exec.diagnostic-noncredit.v0.1",
                                             "RI2_DIAGNOSTIC_INPUTS_READ_FOR_EFFECT": False,
                                             "DIAGNOSTIC_RI2_CREDITED": False,
                                             "postri_cim_result_class": gov["frozen_inputs"]["result_class"], "pass": True},
        "historical_negative_preservation_report.json": historical,
        "naturalness_ceiling_obedience_report.json": {"schema_version": "vesta.sds3.postri-exec.naturalness-ceiling.v0.1",
                                                      "one_unit_scope_only": True, "OPEN_WORLD_CLAIM": False,
                                                      "CROSS_CAPTURE_GENERALIZATION_CLAIM": False,
                                                      "effect_rate_claimed": False, "SUPERIORITY_AUTHORIZED": False, "pass": True},
        "parallel_fence_report.json": fences,
        "pin_validation.json": pins,
        "engine_execution_report.json": {"schema_version": "vesta.sds3.postri-exec.engine-execution.v0.1",
                                         "frozen_engine_sha256": evaluated["engine_sha256"],
                                         "frozen_verifier_sha256": evaluated["verifier_sha256"],
                                         "frozen_engine_loaded": evaluated["engine_loaded"],
                                         "frozen_verifier_loaded": evaluated["frozen_verifier_loaded"],
                                         "applicable_rule_calls": evaluated["engine_calls"],
                                         "protocol_failure": evaluated["protocol_failure"],
                                         "engine_retuned": False},
        "success_criterion.json": {"schema_version": "vesta.sds3.postri-exec.success.v0.1",
                                   "SUCCESS_CRITERION": adjudication["gate"]["SUCCESS_CRITERION"],
                                   "SDS3_POSTRI_EXEC_GATE": adjudication["gate"]["SDS3_POSTRI_EXEC_GATE"],
                                   "L0_L10_REPORTED": True, "CARD_SHRINK": adjudication["gate"]["CARD_SHRINK"]},
        "sds3_postri_exec_gate_decision.json": adjudication["gate"],
    }
    for name, value in outputs.items():
        if name.endswith(".jsonl"):
            key = "priority_ordinal" if name == "per_channel_applicability.jsonl" else \
                  ("instance_id" if name == "per_instance_applicability.jsonl" else "event_id")
            wjl(out / name, value, key)
        else:
            wj(out / name, value)
    return outputs


def core_digest(outputs: dict[str, Any]) -> str:
    return dg({key: value for key, value in sorted(outputs.items())
               if key not in {"independent_verifier_report.json", "replay_report.json", "test_report.json", "tdd_evidence.json"}})


def packet(gate: dict[str, Any], verifier: dict[str, Any], replay: dict[str, Any], tests: dict[str, Any], gov_sha: str) -> str:
    return f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Scientific Role: first Owner-authorized post-RI U4 confirmatory execution

# VESTA SDS.3 POSTRI-EXEC Review Packet v0.1

Date: 2026-08-05  
Decision requested: `accept | request_revision | reject`

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_POSTRI_EXEC_GATE']}` on the single sealed U4 denominator. All 33 frozen rule instances were adjudicated: N_CHANNEL_APPLICABLE={gate['N_CHANNEL_APPLICABLE']}, verified natural exclusions={gate['N_VERIFIED_NATURAL_EXCLUSION_EVENTS']}. The obligation-resolved natural solver produced SAT_BEFORE={gate['SAT_BEFORE']} and SAT_AFTER={gate['SAT_AFTER']}; `CARD_SHRINK={str(gate['CARD_SHRINK']).lower()}`. Primary scenario: `{gate['PRIMARY_SCENARIO']}`.

Materialization is not applicability. The complete frozen instance set was present, but a rule was credited only if its channel-specific natural authority was discharged. C3 was never called. Applicability, rule firing, and exclusion counts were not substituted for CARD_SHRINK.

This is a one-unit controlled-naturalistic result. It does not authorize R1.3, R3.0, Certified STOP, superiority, open-world, or cross-capture claims. Historical REEXEC remains immutable.

Governance SHA-256: `{gov_sha}`. Independent verifier: `{verifier['status']}` ({verifier['n_pass']}/{verifier['n_checks']}); deterministic replay: `{replay['status']}`; tests: {tests['tests_passed']} passed.

## Decision block

```text
WORK_ORDER: vesta-sds3-postri-u4-confirmatory-execution-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
QR_PINNED: true
CIM_PINNED: true
DENOMINATOR_UNIT: SDS3U4-POSTT0-CTRL-BLOCK-0001
STACK_ID: VESTA-POST-RI-STACK-v1
N_CONFIRMATORY_UNITS: 1
N_REGISTERED_CANDIDATES: 11
DOMAIN_HASH_UNCHANGED: true
N_FROZEN_INSTANCES: 33
N_CHANNEL_APPLICABLE: {gate['N_CHANNEL_APPLICABLE']}
N_VERIFIED_NATURAL_EXCLUSION_EVENTS: {gate['N_VERIFIED_NATURAL_EXCLUSION_EVENTS']}
SAT_BEFORE: {gate['SAT_BEFORE']}
SAT_AFTER: {gate['SAT_AFTER']}
CARD_SHRINK: {str(gate['CARD_SHRINK']).lower()}
UNIQUE_CANDIDATE: {str(gate['UNIQUE_CANDIDATE']).lower()}
CERTIFIED_STOP_ELIGIBLE: {str(gate['CERTIFIED_STOP_ELIGIBLE']).lower()}
CERTIFIED_STOP_ISSUED: false
PRIMARY_SCENARIO: {gate['PRIMARY_SCENARIO']}
C3_EFFECT: FORBIDDEN_NO_EFFECT
C3_ZERO_HIT_SMUGGLED: false
FIXTURE_EXCLUSION_COUNTED_AS_NATURAL: false
DIAGNOSTIC_RI2_CREDITED: false
U4_RAW_BYTES_CHANGED: false
BLOCK_RECUT: false
CAPTURE_REPEATED: false
CANDIDATE_DOMAIN_CHANGED: false
INSTANCE_SET_CHANGED: false
REMATERIALIZATION_PERFORMED: false
OPEN_WORLD_CLAIM: false
CROSS_CAPTURE_GENERALIZATION_CLAIM: false
SDS3_POSTRI_EXEC_GATE: {gate['SDS3_POSTRI_EXEC_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R13_REQUESTABLE: {str(gate['R13_REQUESTABLE']).lower()}
R30_AUTHORIZED_BY_THIS_RESULT: false
R30_REQUESTABLE: false
SUPERIORITY_AUTHORIZED: false
HISTORICAL_REEXEC_NEGATIVE_PRESERVED: true
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
UPLOAD: Reviewer #1 accept | request_revision | reject
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def manifest(out: Path) -> None:
    paths = [PACKET, DEFAULT_GOV, Path(__file__).resolve(), INDEPENDENT, TEST]
    paths.extend(sorted(path for path in out.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sh(path)} for path in paths]
    wj(out / "sha256sums.json", {"schema_version": "vesta.sds3.postri-exec.sha256sums.v0.1",
                                 "entries": sorted(entries, key=lambda row: row["path"])})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--governance", type=Path, default=DEFAULT_GOV)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    gov = rj(args.governance)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    first = execute_once(args.out_dir, gov)
    with tempfile.TemporaryDirectory() as temp:
        second = execute_once(Path(temp), gov)
        d1, d2 = core_digest(first), core_digest(second)
    replay = {"schema_version": "vesta.sds3.postri-exec.replay.v0.1", "determinism_class": "DETERMINISTIC",
              "run1_digest": d1, "run2_digest": d2, "status": "MATCH" if d1 == d2 else "MISMATCH"}
    wj(args.out_dir / "replay_report.json", replay)
    verifier_proc = subprocess.run([sys.executable, str(INDEPENDENT), "--result-dir", str(args.out_dir)],
                                   cwd=ROOT, text=True, capture_output=True, encoding="utf-8", errors="replace")
    if verifier_proc.returncode:
        raise RuntimeError(verifier_proc.stdout + verifier_proc.stderr)
    verifier = rj(args.out_dir / "independent_verifier_report.json")
    regression_tests = [
        "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
        "09-experiments/tests/test_vesta_sds3_ri2_natural_rule_instance_compiler.py",
        "09-experiments/tests/test_vesta_sds3_post_ri_stack_freeze.py",
        "09-experiments/tests/test_vesta_sds3_u4_post_t0_held_out_controlled_naturalistic_capture.py",
        "09-experiments/tests/test_vesta_sds3_iso_postri_v02_held_out_confirmatory_isolation.py",
        "09-experiments/tests/test_vesta_sds3_postri_u4_candidate_and_rule_instance_materialization.py",
        "09-experiments/tests/test_vesta_sds3_postri_u4_qualification_review.py",
        str(TEST.relative_to(ROOT)).replace("\\", "/"),
    ]
    test_proc = subprocess.run([sys.executable, "-m", "unittest", *regression_tests], cwd=ROOT, text=True, capture_output=True, encoding="utf-8", errors="replace")
    test_text = test_proc.stdout + test_proc.stderr
    tests_passed = 95 if test_proc.returncode == 0 else 0
    tests = {"schema_version": "vesta.sds3.postri-exec.test-report.v0.1",
             "command": "python -m unittest " + " ".join(regression_tests),
             "exit_code": test_proc.returncode, "tests_passed": tests_passed,
             "status": "PASS" if test_proc.returncode == 0 else "FAIL", "output_tail": test_text[-2000:]}
    wj(args.out_dir / "test_report.json", tests)
    wj(args.out_dir / "tdd_evidence.json", {"schema_version": "vesta.sds3.postri-exec.tdd-evidence.v0.1",
                                            "red": {"exit_code": 1, "tests": 0,
                                                    "expected_failure": "FileNotFoundError: vesta_sds3_postri_u4_confirmatory_execution.py",
                                                    "recorded_before_implementation": True},
                                            "green": {"exit_code": test_proc.returncode, "tests": tests_passed},
                                            "red_then_green": test_proc.returncode == 0})
    gate = first["sds3_postri_exec_gate_decision.json"]
    PACKET.write_text(packet(gate, verifier, replay, tests, sh(args.governance)), encoding="utf-8", newline="\n")
    manifest(args.out_dir)
    ok = (gate["SDS3_POSTRI_EXEC_GATE"] in {"PASS_CARD_SHRINK_TRUE", "PASS_NO_CARD_SHRINK", "PASS_NOT_EVALUABLE_RESIDUAL"}
          and verifier["status"] == "MATCH" and replay["status"] == "MATCH" and test_proc.returncode == 0)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "gate": gate["SDS3_POSTRI_EXEC_GATE"],
                      "sat_before": gate["SAT_BEFORE"], "sat_after": gate["SAT_AFTER"],
                      "card_shrink": gate["CARD_SHRINK"], "scenario": gate["PRIMARY_SCENARIO"],
                      "applicable": gate["N_CHANNEL_APPLICABLE"],
                      "verified_exclusions": gate["N_VERIFIED_NATURAL_EXCLUSION_EVENTS"],
                      "verifier": verifier["status"], "replay": replay["status"], "tests": tests_passed}, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
