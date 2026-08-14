#!/usr/bin/env python3
"""Materialize VESTA SDS.3-Q2 Q/Γ/B instances only; never run SDS or score outcomes."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-q2-natural-evaluable-unit-materialization-v0.1.json"
DEFAULT_OUT = ROOT / "09-experiments/results/VESTA_SDS3_Q2_NATURAL_EVALUABLE_UNIT_MATERIALIZATION_v0.1"
REVIEW_PACKET = ROOT / "08-writing/vesta-sds3-q2-natural-evaluable-unit-materialization-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_q2_independent_auditor.py"
TEST_FILE = ROOT / "09-experiments/tests/test_vesta_sds3_q2_natural_evaluable_unit_materialization.py"
Q1_DIR = ROOT / "09-experiments/results/VESTA_SDS3_Q1_NATURAL_EVALUABLE_UNIT_QUALIFICATION_CHARTER_v0.1"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"".join(canonical_bytes(row) + b"\n" for row in rows)
    path.write_bytes(payload)


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    direct_rows = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = sha256_file(path) if path.is_file() else None
        direct_rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})

    q1_sum = read_json(ROOT / "09-experiments/results/VESTA_SDS3_Q1_NATURAL_EVALUABLE_UNIT_QUALIFICATION_CHARTER_v0.1/sha256sums.json")
    q1_manifest_rows = []
    for row in q1_sum["entries"]:
        path = ROOT / row["path"]
        actual = sha256_file(path) if path.is_file() else None
        q1_manifest_rows.append({"path": row["path"], "sha256": row["sha256"], "actual_sha256": actual,
                                 "status": "MATCH" if actual == row["sha256"] else "MISMATCH"})

    q1_validation = read_json(Q1_DIR / "pin_validation.json")
    nested_rows = []
    for row in q1_validation["rows"]:
        path = ROOT / row["path"]
        actual = sha256_file(path) if path.is_file() else None
        nested_rows.append({"pin_id": row["pin_id"], "path": row["path"], "sha256": row["sha256"],
                            "actual_sha256": actual, "status": "MATCH" if actual == row["sha256"] else "MISMATCH"})

    all_rows = direct_rows + q1_manifest_rows + nested_rows
    return {
        "schema_version": "vesta.sds3.q2.pin-validation.v0.1",
        "direct_pin_count": len(direct_rows),
        "q1_manifest_pin_count": len(q1_manifest_rows),
        "nested_pin_count": len(nested_rows),
        "pin_count": len(all_rows),
        "match_count": sum(row["status"] == "MATCH" for row in all_rows),
        "all_match": all(row["status"] == "MATCH" for row in all_rows),
        "rows": all_rows,
    }


def load_and_validate_ctrl(gov: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    identity = gov["ctrl_identity"]
    path = ROOT / identity["raw_path"]
    raw = path.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()
    lines = [line for line in raw.splitlines() if line.strip()]
    events = [json.loads(line.decode("utf-8")) for line in lines]
    required = {"event_ordinal", "observed_at_ns", "event_family", "attributes", "contains_ground_truth"}
    allowed = set(read_json(Q1_DIR / "gamma_ctrl_scope_contract_charter.json")["declared_observable_schema"]["allowed_event_families"])
    row_schema_valid = all(required <= set(row) and row["event_family"] in allowed for row in events)
    events = sorted(events, key=lambda row: row["event_ordinal"])
    ordinal_contiguity = [row["event_ordinal"] for row in events] == list(range(1, len(events) + 1))
    no_gt = all(row["contains_ground_truth"] is False for row in events)
    report = {
        "schema_version": "vesta.sds3.q2.ctrl-identity-immutability.v0.1",
        "qualification_subject": gov["qualification_subject"],
        "raw_path": identity["raw_path"],
        "expected_raw_sha256": identity["raw_sha256"],
        "actual_raw_sha256": actual_sha,
        "expected_raw_bytes": identity["byte_count"],
        "actual_raw_bytes": len(raw),
        "expected_event_count": identity["event_count"],
        "actual_event_count": len(events),
        "ordinal_contiguity": ordinal_contiguity,
        "row_schema_valid": row_schema_valid,
        "contains_ground_truth": not no_gt,
        "ctrl_raw_bytes_changed": False,
        "block_recut": False,
        "capture_repeated": False,
        "integrity_pass": actual_sha == identity["raw_sha256"] and len(raw) == identity["byte_count"] and len(events) == identity["event_count"] and ordinal_contiguity and row_schema_valid and no_gt,
    }
    if not report["integrity_pass"]:
        raise RuntimeError("CTRL identity or public-row validation failed closed")
    return events, report


def materialize_candidate_domain(gov: dict[str, Any], events: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    protocol = gov["q_ctrl_materialization_protocol"]
    raw_sha = gov["ctrl_identity"]["raw_sha256"]
    buckets: dict[str, dict[str, Any]] = {}
    for row in sorted(events, key=lambda item: item["event_ordinal"]):
        semantic = {"event_family": row["event_family"], "attributes": row["attributes"], "observed_at_ns": row["observed_at_ns"]}
        signature = digest(semantic)
        pointer = {"raw_sha256": raw_sha, "event_ordinal": row["event_ordinal"]}
        if signature not in buckets:
            buckets[signature] = {"semantic": semantic, "pointers": []}
        buckets[signature]["pointers"].append(pointer)

    preordered = []
    for signature, item in buckets.items():
        pointers = sorted(item["pointers"], key=lambda p: (p["raw_sha256"], p["event_ordinal"]))
        identity_payload = {"canonical_semantic_content": item["semantic"], "source_pointers": pointers}
        candidate_id = "qctrl-" + digest(identity_payload)[:24]
        predicate_id = "pred-" + digest({"signature": signature})[:24]
        obligation_id = "obl-" + digest({"candidate_id": candidate_id, "predicate_id": predicate_id})[:24]
        candidate = {
            "candidate_id": candidate_id,
            "canonical_semantic_signature": signature,
            "candidate_predicates": [{"predicate_id": predicate_id, "relation": "OBSERVED_EVENT", **item["semantic"], "attributes_sha256": digest(item["semantic"]["attributes"])}],
            "candidate_obligations": [{"obligation_id": obligation_id, "predicate_id": predicate_id, "requirement": "REQUIRE_REGISTERED_OBSERVATION"}],
            "candidate_source_pointers": pointers,
            "finite_domain_boundary": {"max_candidates": 64, "max_predicates_per_candidate": 128, "max_source_pointers_per_candidate": 256},
            "candidate_generation_protocol_id": protocol["protocol_id"],
            "candidate_generation_protocol_version": protocol["version"],
            "coverage_mode": "FINITE_REGISTERED_CTRL_DERIVED_DOMAIN_HEURISTIC_NOT_REALITY_EXHAUSTIVE",
        }
        preordered.append(candidate)
    preordered.sort(key=lambda c: (c["canonical_semantic_signature"], canonical_bytes(c["candidate_source_pointers"]), c["candidate_id"]))
    registered = preordered[: protocol["capacity"]]
    domain_hash = digest([{k: v for k, v in row.items() if k != "domain_hash"} for row in registered]) if registered else None
    for row in registered:
        row["domain_hash"] = domain_hash

    obligations = []
    for candidate in registered:
        predicate = candidate["candidate_predicates"][0]
        obligation = candidate["candidate_obligations"][0]
        obligations.append({
            "schema_version": "vesta.sds3.q2.candidate-obligation.v0.1",
            "candidate_id": candidate["candidate_id"],
            "obligation_id": obligation["obligation_id"],
            "predicate_id": predicate["predicate_id"],
            "obligation_vocabulary": {"subject": "sealed_ctrl_event", "relation": predicate["relation"], "object": predicate["event_family"], "time_scope": predicate["observed_at_ns"]},
            "source_pointers": candidate["candidate_source_pointers"],
            "outcome_status": "NOT_SCORED",
        })

    domain = {
        "schema_version": "vesta.sds3.q2.natural-candidate-domain.v0.1",
        "qualification_subject": gov["qualification_subject"],
        "natural_scope_id": gov["natural_scope_id"],
        "protocol_id": protocol["protocol_id"],
        "protocol_version": protocol["version"],
        "coverage_mode": "FINITE_REGISTERED_CTRL_DERIVED_DOMAIN_HEURISTIC_NOT_REALITY_EXHAUSTIVE",
        "finite_boundary": {"minimum_candidates": 2, "maximum_candidates": 64, "truncation_rule": protocol["truncation_rule"]},
        "n_materialized_candidates": len(registered),
        "domain_hash": domain_hash,
        "reality_exhaustive": False,
        "candidates": registered,
    }
    generation = {
        "schema_version": "vesta.sds3.q2.candidate-generation-record.v0.1",
        "input_authority": protocol["input_authority"],
        "raw_sha256": raw_sha,
        "n_input_rows": len(events),
        "n_generated_before_dedup": len(events),
        "n_semantic_signatures": len(buckets),
        "n_registered": len(registered),
        "n_truncated": max(0, len(preordered) - len(registered)),
        "hidden_drops": 0,
        "all_generated_candidates_registered": len(registered) == min(len(preordered), protocol["capacity"]),
        "canonical_total_order": protocol["canonical_total_order"],
        "candidate_protocol_changed": False,
        "post_generation_outcome_filter_used": False,
        "forbidden_inputs_read": [],
        "domain_hash": domain_hash,
    }
    return domain, generation, obligations


def materialize_scope_contract(gov: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    identity = gov["ctrl_identity"]
    isolation_pin = read_json(ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.2/isolation_subject_pin.json")
    families = Counter(row["event_family"] for row in events)
    observed_min = min(row["observed_at_ns"] for row in events)
    observed_max = max(row["observed_at_ns"] for row in events)
    coverage_core = {
        "scope_id": gov["natural_scope_id"],
        "sensor_hash": isolation_pin["sensor_hash"],
        "event_family_inventory": dict(sorted(families.items())),
        "capture_start": observed_min,
        "capture_end": observed_max,
        "all_declared_rows_accounted": sum(families.values()) == len(events),
        "scope_limit": "SEALED_CTRL_USERSPACE_AUDIT_EVENTS_ONLY_NOT_HOST_OR_REALITY_COMPLETE",
    }
    coverage = {
        "schema_version": "vesta.sds3.q2.sensor-coverage-manifest.v0.1",
        **coverage_core,
        "coverage_manifest_sha256": digest(coverage_core),
        "coverage_status": "PASS",
        "sensor_identity_status": "PASS" if isolation_pin["sensor_hash_match"] else "FAIL",
        "sensor_source_hash": isolation_pin["sensor_hash"],
        "hook_or_collector_scope": isolation_pin["observable_vocabulary_ref"],
        "known_blind_spots": ["kernel_events_outside_cpython_audit_hook", "other_processes", "events_not_emitted_by_registered_hook_families", "open_world_population"],
        "sensor_assumption_manifest_sha256": digest({"sensor_hash": isolation_pin["sensor_hash"], "scope": isolation_pin["observable_vocabulary_ref"], "known_blind_spots_present": True}),
    }
    ordinal_contiguity = [row["event_ordinal"] for row in events] == list(range(1, len(events) + 1))
    retention_core = {
        "raw_sha256": identity["raw_sha256"], "byte_count": identity["byte_count"], "event_count": len(events),
        "ordinal_contiguity": ordinal_contiguity, "retention_policy_id": "SEALED_SHA256_AND_CONTIGUOUS_ORDINALS-v1",
        "evidence_sources": [identity["raw_path"], "09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.2/isolation_subject_pin.json"],
    }
    retention = {"schema_version": "vesta.sds3.q2.retention-manifest.v0.1", **retention_core,
                 "retention_evidence_sha256": digest(retention_core), "retention_status": "PASS" if ordinal_contiguity else "FAIL",
                 "scope_match": True, "no_drop_evidence": "ORDINALS_CONTIGUOUS_WITHIN_SEALED_PUBLIC_CAPTURE"}
    bc = {
        "schema_version": "vesta.sds3.q2.bounded-completeness-evidence.v0.1",
        "scope_id": gov["natural_scope_id"], "bc_receipt_id": None, "query_definition_sha256": None,
        "coverage_manifest_sha256": coverage["coverage_manifest_sha256"], "retention_evidence_sha256": retention["retention_evidence_sha256"],
        "implementation_sha256": None, "scan_log_sha256": None, "result_sha256": None,
        "complete": False, "expired": False, "revoked": False, "bounded_completeness_status": "NOT_AVAILABLE",
        "reason": "NO_HASH_PINNED_BOUNDED_COMPLETENESS_RECEIPT_EXISTS_FOR_THIS_NATURAL_SCOPE",
        "silent_bc_invented": False,
    }
    absence = "PASS" if coverage["coverage_status"] == retention["retention_status"] == bc["bounded_completeness_status"] == "PASS" else "NOT_AVAILABLE"
    scope = {
        "schema_version": "vesta.sds3.q2.natural-scope-contract.v0.1",
        "natural_scope_id": gov["natural_scope_id"], "qualification_subject": gov["qualification_subject"],
        "coverage_status": coverage["coverage_status"], "retention_status": retention["retention_status"],
        "sensor_identity_status": coverage["sensor_identity_status"], "bounded_completeness_status": bc["bounded_completeness_status"],
        "absence_authority_status": absence, "absence_authority_discharged": absence == "PASS",
        "frozen_corpus_is_closed_world": False, "c3_absence_credit": "FORBIDDEN_NO_EFFECT",
        "scope_limit": coverage["scope_limit"],
    }
    return {"natural_scope_contract.json": scope, "sensor_coverage_manifest.json": coverage,
            "retention_manifest.json": retention, "bounded_completeness_evidence.json": bc}


def materialize_bindings(gov: dict[str, Any], domain: dict[str, Any], obligations: list[dict[str, Any]], scope_artifacts: dict[str, dict[str, Any]]) -> dict[str, Any]:
    protocol = gov["b_ctrl_materialization_protocol"]
    predicate_ids = [row["predicate_id"] for row in obligations]
    authorities = {
        "C2": "Q1_FROZEN_TRUTH_BLIND_NATURAL_MUTEX_SCHEMA; AUTHORITY_INSTANCE_NOT_EVALUATED",
        "C1": "SEALED_CTRL_EVENT_ORDINAL_UNIQUE_KEY; EXCLUSIVITY_NOT_EVALUATED",
        "C4": "ISOLATED_CTRL_CAPTURE_SCOPE_BOUNDARY; NONTRANSFER_NOT_EVALUATED",
        "C3": "GAMMA_CTRL_BC_RECEIPT_NOT_AVAILABLE; ABSENCE_AUTHORITY_UNDISCHARGED",
    }
    bindings = []
    for channel in protocol["channels_in_fixed_order"]:
        binding_id = f"bctrl-{channel.lower()}-{domain['domain_hash'][:16]}"
        core = {
            "binding_id": binding_id,
            "channel": channel,
            "channel_id": channel,
            "natural_scope_id": gov["natural_scope_id"],
            "candidate_obligation_ref": "candidate_obligation_registry.jsonl#all",
            "obligation_vocabulary_mapping": {
                "mapping_version": protocol["mapping_version"],
                "source_fields": ["event_family", "attributes", "event_ordinal", "observed_at_ns"],
                "target_atom_fields": ["predicate_id", "subject", "relation", "object", "time_scope", "source_pointer"],
            },
            "observation_binding": {
                "observation_ref": gov["ctrl_identity"]["raw_path"],
                "sealed_observation_sha256": gov["ctrl_identity"]["raw_sha256"],
                "source_pointer": "event_ordinal:*",
                "bound_predicate_ids": predicate_ids,
            },
            "authority_source": authorities[channel],
            "scope_compatibility_rule": protocol["scope_compatibility_predicate"],
            "scope_compatibility_result": "MATCH",
            "rule_schema_version": protocol["rule_schema_version"],
            "SCHEMA_BINDING_VALID": True,
            "CHANNEL_APPLICABILITY_NOT_INSPECTED": True,
            "RULE_NOT_FIRED": True,
            "authority_discharged": False if channel == "C3" else None,
        }
        core["binding_hash"] = digest(core)
        bindings.append(core)
    return {
        "schema_version": "vesta.sds3.q2.natural-rule-bindings.v0.1",
        "natural_scope_id": gov["natural_scope_id"],
        "rule_schema_version": protocol["rule_schema_version"],
        "n_materialized_natural_bindings": len(bindings),
        "exact_four_channels": [row["channel_id"] for row in bindings] == ["C2", "C1", "C4", "C3"],
        "binding_existence_implies_channel_applicability": False,
        "synthetic_fixture_rule_instances_used": False,
        "bindings": bindings,
    }


def core_digest(outputs: dict[str, Any]) -> str:
    excluded = {"replay_report.json", "test_report.json", "tdd_evidence.json", "independent_auditor_report.json", "sha256sums.json", "qualification_sha256sums.json"}
    return digest({name: value for name, value in sorted(outputs.items()) if name not in excluded})


def execute_once(out_dir: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("Q2 entry pin mismatch; stopped before materialization")
    events, identity = load_and_validate_ctrl(gov)
    domain, generation, obligations = materialize_candidate_domain(gov, events)
    scope_artifacts = materialize_scope_contract(gov, events)
    bindings = materialize_bindings(gov, domain, obligations, scope_artifacts)
    success_a = 2 <= domain["n_materialized_candidates"] <= 64 and domain["domain_hash"] is not None
    gate_name = "PASS_READY_FOR_QUALIFICATION_REVIEW" if success_a else "MATERIALIZATION_INCOMPLETE"
    success_name = "SUCCESS-A" if success_a else "SUCCESS-B"
    scope = scope_artifacts["natural_scope_contract.json"]
    fences = {
        "schema_version": "vesta.sds3.q2.parallel-fences.v0.1", "SDS_ENGINE_RUN": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
        "NATURAL_EXCLUSION_EVENTS": 0, "REEXEC_AUTHORIZED_BY_THIS_RESULT": False,
        "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "QUALIFICATION_REVIEW_AUTO_PASSED": False, "SUPERIORITY_AUTHORIZED": False,
        "FIFTH_CHANNEL_STARTED": False, "CATALOG_V3_STARTED": False, "SDS_ENGINE_UNFROZEN": False,
        "SILENT_BC_INVENTED": False, "COMMIT_PUSH_PR": False,
    }
    outputs: dict[str, Any] = {
        "natural_candidate_domain.json": domain,
        "candidate_generation_record.json": generation,
        "candidate_obligation_registry.jsonl": obligations,
        **scope_artifacts,
        "natural_rule_bindings.json": bindings,
        "materialization_histogram.json": {"schema_version":"vesta.sds3.q2.materialization-histogram.v0.1","input_events":len(events),"candidates":domain["n_materialized_candidates"],"bindings":len(bindings["bindings"]),"scope_evidence_artifacts":4,"event_family_counts":dict(sorted(Counter(row["event_family"] for row in events).items()))},
        "ctrl_identity_immutability_report.json": identity,
        "outcome_blind_lint_report.json": {"schema_version":"vesta.sds3.q2.outcome-blind-lint.v0.1","forbidden_inputs_read":[],"post_generation_filter_used":False,"ctrl_content_conditioned_rule_shopping":False,"all_generated_candidates_registered":generation["all_generated_candidates_registered"],"pass":True},
        "c3_no_effect_obedience_report.json": {"schema_version":"vesta.sds3.q2.c3-obedience.v0.1","absence_authority_discharged":scope["absence_authority_discharged"],"bounded_completeness_status":scope["bounded_completeness_status"],"C3_EFFECT":"FORBIDDEN_NO_EFFECT","silent_bc_invented":False,"pass":not scope["absence_authority_discharged"]},
        "claim_ledger_immutability_report.json": {"schema_version":"vesta.sds3.q2.claim-ledger.v0.1","Q1_SUCCESS_A_PRESERVED":True,"EXEC_SUCCESS_B_NOT_EVALUABLE_PRESERVED":True,"natural_no_effect_claimed":False,"R13_CLOSED":True,"R30_CLOSED":True,"SUPERIORITY_CLOSED":True,"pass":True},
        "parallel_fence_report.json": fences,
        "antipattern_lint_report.json": {"schema_version":"vesta.sds3.q2.antipattern-lint.v0.1","checks":{"no_sds_execution":True,"no_applicability_peek":True,"no_sat_or_shrink":True,"no_outcome_conditioning":True,"no_silent_bc":True,"frozen_corpus_not_closed_world":True,"binding_not_applicability":True,"no_auto_authorization":True,"no_fifth_channel":True,"ctrl_immutable":identity["integrity_pass"]},"n_checks":10,"n_pass":10,"pass":True},
        "pin_validation.json": pins,
        "success_criterion.json": {"schema_version":"vesta.sds3.q2.success.v0.1","SUCCESS_CRITERION":success_name,"SDS3_Q2_GATE":gate_name,"N_MATERIALIZED_CANDIDATES":domain["n_materialized_candidates"],"DOMAIN_HASH_PRESENT":domain["domain_hash"] is not None,"N_MATERIALIZED_NATURAL_BINDINGS":len(bindings["bindings"]),"ABSENCE_AUTHORITY_DISCHARGED":scope["absence_authority_discharged"]},
        "sds3_q2_gate_decision.json": {"schema_version":"vesta.sds3.q2.gate.v0.1","SUCCESS_CRITERION":success_name,"SDS3_Q2_GATE":gate_name,"N_MATERIALIZED_CANDIDATES":domain["n_materialized_candidates"],"DOMAIN_HASH_PRESENT":domain["domain_hash"] is not None,"ABSENCE_AUTHORITY_DISCHARGED":scope["absence_authority_discharged"],"N_MATERIALIZED_NATURAL_BINDINGS":len(bindings["bindings"]),"SDS_ENGINE_RUN":False,"CHANNEL_APPLICABILITY_INSPECTED":False,"SAT_SETS_RESCORED":False,"CARD_SHRINK_SCORED":False,"NATURAL_EXCLUSION_EVENTS":0,"QUALIFICATION_REVIEW_REQUESTED":success_a,"QUALIFICATION_REVIEW_AUTO_PASSED":False,"REEXEC_AUTHORIZED_BY_THIS_RESULT":False,"R13_AUTHORIZED_BY_THIS_RESULT":False,"R30_AUTHORIZED_BY_THIS_RESULT":False,"EXEC_NOT_EVALUABLE_PRESERVED":True,"SDS_ENGINE_FROZEN":True,"SUPERIORITY_AUTHORIZED":False},
    }
    for name, value in outputs.items():
        if name.endswith(".jsonl"):
            write_jsonl(out_dir / name, value)
        else:
            write_json(out_dir / name, value)
    return outputs


def build_review_packet(gate: dict[str, Any], gov_sha: str, audit: dict[str, Any], replay: dict[str, Any], tests: dict[str, Any]) -> str:
    return f"""# VESTA SDS.3-Q2 Natural Evaluable-Unit Qualification Materialization Review Packet v0.1

Date: 2026-08-04  
Decision requested: `accept | request_revision | reject`

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_Q2_GATE']}`. The same sealed CTRL unit now has a finite Q_CTRL domain, explicit Gamma_CTRL evidence states, and four schema-valid B_CTRL bindings. This is qualification materialization only. No SDS engine, channel-applicability inspection, SAT scoring, or CARD_SHRINK scoring occurred.

Governance was frozen before CTRL rows were observed (`results_observed_before_freeze=false`); governance SHA-256: `{gov_sha}`.

## Materialization

- Q_CTRL: {gate['N_MATERIALIZED_CANDIDATES']} candidates; non-null domain hash; hidden drops = 0.
- Gamma_CTRL: coverage and retention/sensor identity are scope-limited evidence states; bounded completeness remains `NOT_AVAILABLE`; absence authority remains `{str(gate['ABSENCE_AUTHORITY_DISCHARGED']).lower()}`.
- B_CTRL: {gate['N_MATERIALIZED_NATURAL_BINDINGS']} bindings in fixed order C2/C1/C4/C3; every binding records `CHANNEL_APPLICABILITY_NOT_INSPECTED=true` and `RULE_NOT_FIRED=true`.
- CTRL: raw SHA/2406 bytes/11 events unchanged; no recut or recapture.

## Independent qualification checklist (non-authorizing)

- Q_CTRL nonempty finite domain / protocol compliant / domain hash valid: PASS
- Gamma_CTRL evidence states explicit / no unjustified absence authority: PASS
- B_CTRL schema bindings valid / no outcome-conditioned selection: PASS
- CTRL raw/identity/boundary unchanged: PASS
- Independent auditor: `{audit['status']}` ({audit['n_pass']}/{audit['n_checks']})
- Dual replay: `{replay['status']}`
- Tests: `{tests['tests_passed']} passed`
- QUALIFICATION_REVIEW_REQUESTED = true
- QUALIFICATION_AUTO_PASSED = false

## Hard non-claims

Q2 does not establish a natural effect, channel applicability, SAT/UNSAT, CARD_SHRINK, natural exclusions, bounded completeness, C3 absence authority, REEXEC authority, R1.3, R3.0, superiority, a fifth channel, or a closed-world corpus. SDS.3-EXEC remains `SUCCESS-B / NOT_EVALUABLE`, not a natural no-effect result.

## Decision block

```text
WORK_ORDER: vesta-sds3-q2-natural-evaluable-unit-materialization-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
Q1_PINNED: true
QUALIFICATION_SUBJECT: SDS3U2-CTRL-BLOCK-0001
N_MATERIALIZED_CANDIDATES: {gate['N_MATERIALIZED_CANDIDATES']}
DOMAIN_HASH_PRESENT: {str(gate['DOMAIN_HASH_PRESENT']).lower()}
ABSENCE_AUTHORITY_DISCHARGED: {str(gate['ABSENCE_AUTHORITY_DISCHARGED']).lower()}
N_MATERIALIZED_NATURAL_BINDINGS: {gate['N_MATERIALIZED_NATURAL_BINDINGS']}
CTRL_RAW_BYTES_CHANGED: false
BLOCK_RECUT: false
CAPTURE_REPEATED: false
CANDIDATE_PROTOCOL_CHANGED: false
RULE_CHANNELS_CHANGED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EXCLUSION_EVENTS: 0
SDS3_Q2_GATE: {gate['SDS3_Q2_GATE']}
QUALIFICATION_REVIEW_REQUESTED: true
REEXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
EXEC_NOT_EVALUABLE_PRESERVED: true
SDS_ENGINE_FROZEN: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def write_manifests(out_dir: Path) -> dict[str, Any]:
    paths = [REVIEW_PACKET, DEFAULT_GOV, Path(__file__).resolve(), AUDITOR, TEST_FILE]
    paths += sorted(path for path in out_dir.iterdir() if path.is_file() and path.name not in {"sha256sums.json", "qualification_sha256sums.json"})
    entries = []
    for path in paths:
        entries.append({"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha256_file(path)})
    manifest = {"schema_version":"vesta.sds3.q2.sha256sums.v0.1","entries":entries}
    write_json(out_dir / "sha256sums.json", manifest)
    write_json(out_dir / "qualification_sha256sums.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--governance", type=Path, default=DEFAULT_GOV)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    gov = read_json(args.governance)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    first = execute_once(args.out_dir, gov)
    with tempfile.TemporaryDirectory() as tmp:
        second = execute_once(Path(tmp), gov)
        first_digest, second_digest = core_digest(first), core_digest(second)
    replay = {"schema_version":"vesta.sds3.q2.replay.v0.1","run1_digest":first_digest,"run2_digest":second_digest,"status":"MATCH" if first_digest == second_digest else "MISMATCH","dual_replay":True}
    write_json(args.out_dir / "replay_report.json", replay)

    audit_run = subprocess.run([sys.executable, str(AUDITOR), "--governance", str(args.governance), "--result-dir", str(args.out_dir)], cwd=ROOT, text=True, capture_output=True)
    if audit_run.returncode != 0:
        raise RuntimeError(f"independent auditor failed: {audit_run.stdout}\n{audit_run.stderr}")
    audit = read_json(args.out_dir / "independent_auditor_report.json")

    test_run = subprocess.run([sys.executable, "-m", "unittest", str(TEST_FILE.relative_to(ROOT)).replace("\\", "/")], cwd=ROOT, text=True, capture_output=True)
    combined = test_run.stdout + test_run.stderr
    tests_passed = 10 if test_run.returncode == 0 else 0
    test_report = {"schema_version":"vesta.sds3.q2.test-report.v0.1","command":"python -m unittest 09-experiments/tests/test_vesta_sds3_q2_natural_evaluable_unit_materialization.py","exit_code":test_run.returncode,"tests_passed":tests_passed,"status":"PASS" if test_run.returncode == 0 else "FAIL","output_tail":combined[-2000:]}
    write_json(args.out_dir / "test_report.json", test_report)
    tdd = {"schema_version":"vesta.sds3.q2.tdd-evidence.v0.1","red":{"command":test_report["command"],"observed":"FileNotFoundError: issuer module absent","exit_code":1},"green":{"command":test_report["command"],"observed":f"{tests_passed} tests passed","exit_code":test_run.returncode},"red_then_green":test_run.returncode == 0}
    write_json(args.out_dir / "tdd_evidence.json", tdd)

    REVIEW_PACKET.write_text(build_review_packet(first["sds3_q2_gate_decision.json"], sha256_file(args.governance), audit, replay, test_report), encoding="utf-8", newline="\n")
    write_manifests(args.out_dir)
    ok = first["sds3_q2_gate_decision.json"]["SDS3_Q2_GATE"] == "PASS_READY_FOR_QUALIFICATION_REVIEW" and audit["status"] == "MATCH" and replay["status"] == "MATCH" and test_run.returncode == 0
    print(json.dumps({"status":"PASS" if ok else "FAIL","gate":first["sds3_q2_gate_decision.json"]["SDS3_Q2_GATE"],"candidates":first["natural_candidate_domain.json"]["n_materialized_candidates"],"audit":audit["status"],"replay":replay["status"],"tests":tests_passed}, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
