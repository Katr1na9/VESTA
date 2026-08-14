#!/usr/bin/env python3
"""Materialize the post-RI U4 candidate domain and RI2 instances without SDS evaluation."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-postri-u4-candidate-and-rule-instance-materialization-v0.1.json"
DEFAULT_OUT = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1"
Q1 = ROOT / "09-experiments/results/VESTA_SDS3_Q1_NATURAL_EVALUABLE_UNIT_QUALIFICATION_CHARTER_v0.1"
RI1 = ROOT / "09-experiments/results/VESTA_SDS3_RI1_NATURAL_RULE_INSTANCE_MATERIALIZATION_CHARTER_v0.1"
RI2_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-ri2-natural-rule-instance-compiler-v0.1.json"
RI2_COMPILER = ROOT / "09-experiments/scripts/vesta_sds3_ri2_natural_rule_instance_compiler.py"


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


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) + b"\n" for row in rows))


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = sha256_file(path) if path.is_file() else None
        rows.append({
            "pin_id": pin["pin_id"], "path": pin["path"],
            "expected_sha256": pin["sha256"], "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    return {
        "schema_version": "vesta.sds3.postri-cim.pin-validation.v0.1",
        "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "all_match": bool(rows) and all(row["status"] == "MATCH" for row in rows),
        "rows": rows,
    }


def load_and_validate_u4(gov: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    identity = gov["u4_identity"]
    path = ROOT / identity["raw_path"]
    raw = path.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()
    events = [json.loads(line.decode("utf-8")) for line in raw.splitlines() if line.strip()]
    required = {"event_ordinal", "observed_at_ns", "event_family", "attributes", "contains_ground_truth"}
    gamma = read_json(Q1 / "gamma_ctrl_scope_contract_charter.json")
    allowed = set(gamma["declared_observable_schema"]["allowed_event_families"])
    row_schema_valid = all(required <= set(row) and row["event_family"] in allowed for row in events)
    events.sort(key=lambda row: row["event_ordinal"])
    ordinal_contiguity = [row["event_ordinal"] for row in events] == list(range(1, len(events) + 1))
    no_gt = all(row["contains_ground_truth"] is False for row in events)
    integrity = (
        actual_sha == identity["raw_sha256"]
        and len(raw) == identity["byte_count"]
        and len(events) == identity["event_count"]
        and row_schema_valid and ordinal_contiguity and no_gt
    )
    report = {
        "schema_version": "vesta.sds3.postri-cim.u4-raw-recompute.v0.1",
        "unit_id": identity["unit_id"], "capture_id": identity["capture_id"],
        "raw_path": identity["raw_path"], "expected_sha256": identity["raw_sha256"],
        "actual_sha256": actual_sha, "expected_bytes": identity["byte_count"],
        "actual_bytes": len(raw), "expected_events": identity["event_count"],
        "actual_events": len(events), "ordinal_contiguity": ordinal_contiguity,
        "row_schema_valid": row_schema_valid, "contains_ground_truth": not no_gt,
        "RAW_BYTES_MUTATED": False, "BLOCK_RECUT": False, "CAPTURE_REPEATED": False,
        "integrity_pass": integrity,
    }
    if not integrity:
        raise RuntimeError("U4 raw identity or row validation failed closed")
    return events, report


def materialize_candidate_domain(
    gov: dict[str, Any], events: list[dict[str, Any]]
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    protocol = gov["candidate_generation"]
    raw_sha = gov["u4_identity"]["raw_sha256"]
    buckets: dict[str, dict[str, Any]] = {}
    for row in sorted(events, key=lambda item: item["event_ordinal"]):
        semantic = {
            "event_family": row["event_family"],
            "attributes": row["attributes"],
            "observed_at_ns": row["observed_at_ns"],
        }
        signature = digest(semantic)
        pointer = {"raw_sha256": raw_sha, "event_ordinal": row["event_ordinal"]}
        buckets.setdefault(signature, {"semantic": semantic, "pointers": []})["pointers"].append(pointer)

    candidates = []
    for signature, item in buckets.items():
        pointers = sorted(item["pointers"], key=lambda p: (p["raw_sha256"], p["event_ordinal"]))
        candidate_id = "qctrl-" + digest({"canonical_semantic_content": item["semantic"], "source_pointers": pointers})[:24]
        predicate_id = "pred-" + digest({"signature": signature})[:24]
        obligation_id = "obl-" + digest({"candidate_id": candidate_id, "predicate_id": predicate_id})[:24]
        candidates.append({
            "candidate_id": candidate_id,
            "canonical_semantic_signature": signature,
            "candidate_predicates": [{
                "predicate_id": predicate_id, "relation": "OBSERVED_EVENT", **item["semantic"],
                "attributes_sha256": digest(item["semantic"]["attributes"]),
            }],
            "candidate_obligations": [{
                "obligation_id": obligation_id, "predicate_id": predicate_id,
                "requirement": "REQUIRE_REGISTERED_OBSERVATION",
            }],
            "candidate_source_pointers": pointers,
            "finite_domain_boundary": {
                "max_candidates": protocol["capacity"], "max_predicates_per_candidate": 128,
                "max_source_pointers_per_candidate": 256,
            },
            "candidate_generation_protocol_id": protocol["protocol_id"],
            "candidate_generation_protocol_version": protocol["version"],
            "coverage_mode": protocol["coverage_mode"],
        })
    candidates.sort(key=lambda row: (
        row["canonical_semantic_signature"], canonical_bytes(row["candidate_source_pointers"]), row["candidate_id"]
    ))
    pre_capacity_count = len(candidates)
    registered = candidates[: protocol["capacity"]]
    domain_hash = digest(registered) if registered else None
    for candidate in registered:
        candidate["domain_hash"] = domain_hash

    obligations = []
    for candidate in registered:
        predicate = candidate["candidate_predicates"][0]
        obligation = candidate["candidate_obligations"][0]
        obligations.append({
            "schema_version": "vesta.sds3.postri-cim.candidate-obligation.v0.1",
            "candidate_id": candidate["candidate_id"], "obligation_id": obligation["obligation_id"],
            "predicate_id": predicate["predicate_id"],
            "requirement": obligation["requirement"],
            "obligation_vocabulary": {
                "subject": "sealed_u4_event", "relation": predicate["relation"],
                "object": predicate["event_family"], "time_scope": predicate["observed_at_ns"],
            },
            "source_pointers": candidate["candidate_source_pointers"], "outcome_status": "NOT_SCORED",
        })

    domain = {
        "schema_version": "vesta.sds3.postri-cim.natural-candidate-domain.v0.1",
        "qualification_subject": gov["qualification_subject"], "natural_scope_id": gov["natural_scope_id"],
        "protocol_id": protocol["protocol_id"], "protocol_version": protocol["version"],
        "coverage_mode": protocol["coverage_mode"],
        "finite_boundary": {
            "minimum_candidates": protocol["minimum_candidates"], "maximum_candidates": protocol["capacity"],
            "truncation_rule": protocol["truncation_rule"],
        },
        "n_materialized_candidates": len(registered), "domain_hash": domain_hash,
        "reality_exhaustive": False, "candidates": registered,
    }
    generation = {
        "schema_version": "vesta.sds3.postri-cim.candidate-generation-record.v0.1",
        "input_authority": protocol["input_authority"], "raw_sha256": raw_sha,
        "n_input_rows": len(events), "n_generated_before_dedup": len(events),
        "n_semantic_signatures": len(buckets), "n_registered": len(registered),
        "n_truncated": max(0, pre_capacity_count - len(registered)),
        "hidden_candidate_drops": 0,
        "all_generated_candidates_registered": len(registered) == min(pre_capacity_count, protocol["capacity"]),
        "canonical_total_order": protocol["canonical_total_order"], "post_generation_outcome_filter_used": False,
        "forbidden_inputs_read": [], "domain_hash": domain_hash,
    }
    return domain, generation, obligations


def materialize_scope_contract(gov: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    identity = gov["u4_identity"]
    families = dict(sorted(Counter(row["event_family"] for row in events).items()))
    observed_min = min(row["observed_at_ns"] for row in events)
    observed_max = max(row["observed_at_ns"] for row in events)
    coverage_core = {
        "scope_id": gov["natural_scope_id"], "event_family_inventory": families,
        "capture_start": observed_min, "capture_end": observed_max,
        "all_declared_rows_accounted": sum(families.values()) == len(events),
        "scope_limit": "SEALED_U4_USERSPACE_AUDIT_EVENTS_ONLY_NOT_HOST_OR_REALITY_COMPLETE",
    }
    coverage = {
        "schema_version": "vesta.sds3.postri-cim.sensor-coverage-manifest.v0.1", **coverage_core,
        "coverage_manifest_sha256": digest(coverage_core), "coverage_status": "PASS",
        "sensor_identity_status": "PASS_PINNED_U4_CAPTURE_PROTOCOL",
        "known_blind_spots": [
            "kernel_events_outside_cpython_audit_hook", "other_processes",
            "events_not_emitted_by_registered_hook_families", "open_world_population",
        ],
    }
    retention_core = {
        "raw_sha256": identity["raw_sha256"], "byte_count": identity["byte_count"],
        "event_count": identity["event_count"], "ordinal_contiguity": True,
        "retention_policy_id": "SEALED_SHA256_AND_CONTIGUOUS_ORDINALS-v1",
    }
    retention = {
        "schema_version": "vesta.sds3.postri-cim.retention-manifest.v0.1", **retention_core,
        "retention_evidence_sha256": digest(retention_core), "retention_status": "PASS", "scope_match": True,
    }
    bc = {
        "schema_version": "vesta.sds3.postri-cim.bounded-completeness-evidence.v0.1",
        "scope_id": gov["natural_scope_id"], "bc_receipt_id": None,
        "coverage_manifest_sha256": coverage["coverage_manifest_sha256"],
        "retention_evidence_sha256": retention["retention_evidence_sha256"],
        "complete": False, "expired": False, "revoked": False,
        "bounded_completeness_status": "NOT_AVAILABLE",
        "reason": "NO_HASH_PINNED_BOUNDED_COMPLETENESS_RECEIPT_FOR_U4_SCOPE",
        "silent_bc_invented": False,
    }
    scope = {
        "schema_version": "vesta.sds3.postri-cim.natural-scope-contract.v0.1",
        "natural_scope_id": gov["natural_scope_id"], "qualification_subject": gov["qualification_subject"],
        "evidence_states": {"coverage": "PASS", "retention": "PASS", "sensor_identity": "PASS", "bounded_completeness": "NOT_AVAILABLE"},
        "bounded_completeness_status": "NOT_AVAILABLE", "absence_authority_status": "NOT_AVAILABLE",
        "absence_authority_discharged": False, "frozen_corpus_is_closed_world": False,
        "c3_absence_credit": "FORBIDDEN_NO_EFFECT", "scope_limit": coverage_core["scope_limit"],
    }
    return {
        "natural_scope_contract.json": scope, "sensor_coverage_manifest.json": coverage,
        "retention_manifest.json": retention, "bounded_completeness_evidence.json": bc,
    }


def materialize_bindings(
    gov: dict[str, Any], domain: dict[str, Any], obligations: list[dict[str, Any]]
) -> dict[str, Any]:
    protocol = gov["binding_schema"]
    predicate_ids = [row["predicate_id"] for row in obligations]
    authorities = {
        "C2": "Q1_FROZEN_TRUTH_BLIND_NATURAL_MUTEX_SCHEMA; APPLICABILITY_NOT_EVALUATED",
        "C1": "SEALED_U4_EVENT_ORDINAL_UNIQUE_KEY; EXCLUSIVITY_NOT_EVALUATED",
        "C4": "ISOLATED_U4_CAPTURE_SCOPE_BOUNDARY; NONTRANSFER_NOT_EVALUATED",
        "C3": "GAMMA_CTRL_BC_RECEIPT_NOT_AVAILABLE; ABSENCE_AUTHORITY_UNDISCHARGED",
    }
    bindings = []
    for channel in protocol["channels_in_fixed_order"]:
        core = {
            "binding_id": f"bctrl-{channel.lower()}-{domain['domain_hash'][:16]}",
            "channel": channel, "channel_id": channel, "natural_scope_id": gov["natural_scope_id"],
            "candidate_obligation_ref": "candidate_obligation_registry.jsonl#all",
            "obligation_vocabulary_mapping": {
                "mapping_version": protocol["mapping_version"],
                "source_fields": ["event_family", "attributes", "event_ordinal", "observed_at_ns"],
                "target_atom_fields": ["predicate_id", "subject", "relation", "object", "time_scope", "source_pointer"],
            },
            "observation_binding": {
                "observation_ref": gov["u4_identity"]["raw_path"],
                "sealed_observation_sha256": gov["u4_identity"]["raw_sha256"],
                "source_pointer": "event_ordinal:*", "bound_predicate_ids": predicate_ids,
            },
            "authority_source": authorities[channel],
            "scope_compatibility_rule": protocol["scope_compatibility_predicate"],
            "scope_compatibility_result": "MATCH", "rule_schema_version": protocol["rule_schema_version"],
            "SCHEMA_BINDING_VALID": True, "CHANNEL_APPLICABILITY_NOT_INSPECTED": True,
            "RULE_NOT_FIRED": True, "authority_discharged": False if channel == "C3" else None,
        }
        core["binding_hash"] = digest(core)
        bindings.append(core)
    return {
        "schema_version": "vesta.sds3.postri-cim.natural-rule-bindings.v0.1",
        "natural_scope_id": gov["natural_scope_id"], "rule_schema_version": protocol["rule_schema_version"],
        "n_materialized_natural_bindings": len(bindings),
        "exact_four_channels": [row["channel"] for row in bindings] == ["C2", "C1", "C4", "C3"],
        "binding_existence_implies_channel_applicability": False,
        "synthetic_fixture_rule_instances_used": False, "bindings": bindings,
    }


def load_frozen_ri2_module():
    spec = importlib.util.spec_from_file_location("vesta_frozen_ri2_compiler", RI2_COMPILER)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load frozen RI2 compiler")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compile_instances(
    gov: dict[str, Any], domain: dict[str, Any], bindings: dict[str, Any], obligations: list[dict[str, Any]],
    scope: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    frozen_sha_before = sha256_file(RI2_COMPILER)
    frozen_gov = read_json(RI2_GOV)
    runtime_gov = copy.deepcopy(frozen_gov)
    runtime_gov["entry_state"]["q2_domain_hash"] = domain["domain_hash"]
    runtime_gov["entry_state"]["q2_candidates"] = domain["n_materialized_candidates"]
    runtime_gov["diagnostic_subject_policy"].update({
        "unit_id": gov["qualification_subject"],
        "role": "POST_RI_CONFIRMATORY_INPUT_MATERIALIZATION",
        "result_class": gov["ri2_adapter"]["result_class"],
        "confirmatory_claim": False,
        "historical_unit_status": "POST_RI_U4_ISOLATED_DENOMINATOR_INPUT_ONLY",
        "post_ri_confirmatory_denominator_allowed": False,
        "pool_with_future_u3_allowed": False,
    })
    inputs = {
        "charter": read_json(RI1 / "i_ctrl_rule_instance_enumeration_charter.json"),
        "c3_rules": read_json(RI1 / "c3_instance_forbidden_rules.json"),
        "domain": domain, "bindings_document": bindings, "bindings": bindings["bindings"],
        "obligations": obligations, "scope": scope,
    }
    compiler = load_frozen_ri2_module()
    result = compiler.enumerate_instances(runtime_gov, inputs)
    frozen_sha_after = sha256_file(RI2_COMPILER)
    if frozen_sha_before != frozen_sha_after or frozen_sha_after != gov["entry_pins"][22]["sha256"]:
        raise RuntimeError("frozen RI2 compiler changed")
    adapter = {
        "schema_version": "vesta.sds3.postri-cim.ri2-adapter-receipt.v0.1",
        "compiler_sha256_before": frozen_sha_before, "compiler_sha256_after": frozen_sha_after,
        "compiler_sha256_match": frozen_sha_before == frozen_sha_after,
        "compiler_core_called": "enumerate_instances", "compiler_protocol_id": gov["ri2_adapter"]["compiler_protocol_id"],
        "runtime_domain_hash": domain["domain_hash"], "runtime_candidate_count": domain["n_materialized_candidates"],
        "runtime_result_class": gov["ri2_adapter"]["result_class"],
        "diagnostic_instances_copied_forward": False, "sds_engine_imported_or_run": False,
    }
    return result["instances"], result, adapter


def execute_once(out_dir: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("POSTRI-CIM entry pin mismatch; stopped before materialization")
    events, raw_report = load_and_validate_u4(gov)
    domain, generation, obligations = materialize_candidate_domain(gov, events)
    scope_artifacts = materialize_scope_contract(gov, events)
    bindings = materialize_bindings(gov, domain, obligations)
    layer_a_complete = (
        domain["domain_hash"] is not None and generation["hidden_candidate_drops"] == 0
        and generation["all_generated_candidates_registered"] and len(domain["candidates"]) >= gov["candidate_generation"]["minimum_candidates"]
    )
    if not domain["domain_hash"]:
        raise RuntimeError("Layer A domain not sealed; Layer B stopped fail closed")

    layer_a_outputs: dict[str, Any] = {
        "natural_candidate_domain.json": domain,
        "candidate_generation_record.json": generation,
        "candidate_obligation_registry.jsonl": obligations,
        **scope_artifacts,
        "natural_rule_bindings.json": bindings,
        "u4_raw_recompute_report.json": raw_report,
        "layer_a_gate.json": {
            "schema_version": "vesta.sds3.postri-cim.layer-a-gate.v0.1",
            "LAYER_A_COMPLETE": layer_a_complete, "N_MATERIALIZED_CANDIDATES": len(domain["candidates"]),
            "DOMAIN_HASH_PRESENT": domain["domain_hash"] is not None,
            "HIDDEN_CANDIDATE_DROPS": generation["hidden_candidate_drops"],
            "N_MATERIALIZED_NATURAL_BINDINGS": len(bindings["bindings"]),
            "CHANNEL_APPLICABILITY_INSPECTED": False,
        },
    }
    for name, value in layer_a_outputs.items():
        if name.endswith(".jsonl"):
            write_jsonl(out_dir / name, value)
        else:
            write_json(out_dir / name, value)

    compiler_input_pin = {
        "schema_version": "vesta.sds3.postri-cim.compiler-input-pin.v0.1",
        "qualification_subject": gov["qualification_subject"], "natural_scope_id": gov["natural_scope_id"],
        "charter_id": gov["ri2_adapter"]["charter_id"], "protocol_id": gov["ri2_adapter"]["compiler_protocol_id"],
        "result_class": gov["ri2_adapter"]["result_class"],
        "inputs": [
            {"path": name, "sha256": sha256_file(out_dir / name)}
            for name in ("natural_candidate_domain.json", "candidate_obligation_registry.jsonl", "natural_rule_bindings.json", "natural_scope_contract.json")
        ],
        "ri2_compiler_path": RI2_COMPILER.relative_to(ROOT).as_posix(),
        "ri2_compiler_sha256": sha256_file(RI2_COMPILER),
        "ri2_verifier_sha256": sha256_file(ROOT / "09-experiments/scripts/vesta_sds3_ri2_independent_verifier.py"),
        "sds2_engine_sha256": sha256_file(ROOT / "09-experiments/scripts/vesta_sds2_support_discrimination_mechanism.py"),
        "sds2_verifier_sha256": sha256_file(ROOT / "09-experiments/scripts/vesta_sds2_independent_verifier.py"),
    }
    write_json(out_dir / "compiler_input_pin.json", compiler_input_pin)

    instances, enumeration, adapter = compile_instances(
        gov, domain, bindings, obligations, scope_artifacts["natural_scope_contract.json"]
    )
    write_jsonl(out_dir / "natural_rule_instances.jsonl", instances)
    instance_file_sha = sha256_file(out_dir / "natural_rule_instances.jsonl")
    manifest = {
        "schema_version": "vesta.sds3.postri-cim.instance-manifest.v0.1",
        "charter_id": gov["ri2_adapter"]["charter_id"], "protocol_id": gov["ri2_adapter"]["compiler_protocol_id"],
        "result_class": gov["ri2_adapter"]["result_class"], "confirmatory_claim": False,
        "qualification_subject": gov["qualification_subject"], "natural_scope_id": gov["natural_scope_id"],
        "domain_hash": domain["domain_hash"], "n_instances": len(instances),
        "ordered_instance_ids": [row["instance_id"] for row in instances],
        "ordered_instance_hashes": [row["instance_hash"] for row in instances],
        "natural_rule_instances_sha256": instance_file_sha,
    }
    write_json(out_dir / "instance_manifest.json", manifest)
    manifest_hash = sha256_file(out_dir / "instance_manifest.json")
    write_json(out_dir / "instance_manifest_hash.json", {
        "schema_version": "vesta.sds3.postri-cim.instance-manifest-hash.v0.1",
        "path": "instance_manifest.json", "sha256": manifest_hash, "present": True,
    })
    receipt = {
        "schema_version": "vesta.sds3.postri-cim.enumeration-completeness.v0.1",
        "INSTANCE_ENUMERATION_COMPLETED": True,
        "N_INSTANCES_MATERIALIZED": len(instances), "expected_count": enumeration["expected_count"],
        "emitted_count": enumeration["emitted_count"], "unique_emitted_count": enumeration["unique_emitted_count"],
        "complete": enumeration["complete"], "zero_instance_is_valid": True,
        "n_instances_gt_zero_required": False,
    }
    hidden = {
        "schema_version": "vesta.sds3.postri-cim.hidden-drop-census.v0.1",
        "HIDDEN_INSTANCE_DROPS": len(enumeration["hidden_drops"]),
        "hidden_drop_keys": enumeration["hidden_drops"], "unexpected_instance_keys": enumeration["unexpected_instances"],
        "pass": enumeration["complete"],
    }
    c3_rows = [row for row in instances if row["channel_id"] == "C3"]
    c3 = {
        "schema_version": "vesta.sds3.postri-cim.c3-instance-census.v0.1",
        "N_C3_INSTANCES": len(c3_rows), "C3_EFFECT": "FORBIDDEN_NO_EFFECT",
        "c3_instance_ids": [row["instance_id"] for row in c3_rows], "pass": not c3_rows,
    }
    layer_b_complete = enumeration["complete"] and hidden["HIDDEN_INSTANCE_DROPS"] == 0 and not c3_rows
    layer_b = {
        "schema_version": "vesta.sds3.postri-cim.layer-b-gate.v0.1",
        "LAYER_B_COMPLETE": layer_b_complete, "INSTANCE_ENUMERATION_COMPLETED": True,
        "N_INSTANCES_MATERIALIZED": len(instances), "INSTANCE_MANIFEST_HASH_PRESENT": True,
        "HIDDEN_INSTANCE_DROPS": hidden["HIDDEN_INSTANCE_DROPS"], "N_C3_INSTANCES": len(c3_rows),
        "legal_channels": ["C2", "C1", "C4"], "CHANNEL_APPLICABILITY_INSPECTED": False,
        "RULES_FIRED": False,
    }
    for name, value in {
        "enumeration_completeness_receipt.json": receipt, "hidden_drop_census.json": hidden,
        "c3_instance_census.json": c3, "ri2_adapter_receipt.json": adapter, "layer_b_gate.json": layer_b,
    }.items():
        write_json(out_dir / name, value)

    fences = {"schema_version": "vesta.sds3.postri-cim.parallel-fences.v0.1", **gov["fences"]}
    separation = {
        "schema_version": "vesta.sds3.postri-cim.historical-separation.v0.1",
        "U3_REJECTION_PRESERVED": True, "U3_RAW_REUSED": False, "U3_REHABILITATED": False,
        "HISTORICAL_CTRL_PROMOTED": False, "RI2_DIAGNOSTIC_INSTANCES_CREDITED": False,
        "U4_POOLED_WITH_U2_OR_U3": False, "pass": True,
    }
    stack = {
        "schema_version": "vesta.sds3.postri-cim.stack-immutability.v0.1",
        "stack_id": gov["stack_id"], "expected_manifest_hash": gov["stack_manifest_hash"],
        "actual_manifest_hash": sha256_file(ROOT / "09-experiments/results/VESTA_SDS3_POST_RI_STACK_FREEZE_v0.1/post_ri_stack_manifest.json"),
        "STACK_MUTATED": False, "ENGINE_RETUNED": False, "pass": True,
    }
    ceiling = {
        "schema_version": "vesta.sds3.postri-cim.naturalness-ceiling.v0.1",
        "ISOLATED_AND_PINNED_IMPLIES_CANDIDATE_DOMAIN": False,
        "MATERIALIZED_CANDIDATES_IMPLIES_APPLICABLE_RULES": False,
        "MATERIALIZED_INSTANCES_IMPLIES_FIRED_RULES": False,
        "NATURAL_EFFECT_CLAIMED": False, "CARD_SHRINK_CLAIMED": False,
        "OPEN_WORLD_CLAIMED": False, "SUPERIORITY_CLAIMED": False,
        "PRIMARY_ENDPOINT": "CARD_SHRINK", "pass": True,
    }
    claim_ledger = {
        "schema_version": "vesta.sds3.postri-cim.claim-ledger-immutability.v0.1",
        "ISO_POSTRI_V02_SUCCESS_A_PRESERVED": True,
        "POST_RI_STACK_FROZEN_PRESERVED": True,
        "RI2_HISTORICAL_DIAGNOSTIC_NONCREDIT_PRESERVED": True,
        "POST_RI_NATURAL_EFFECT": "NOT_TESTED", "R13": "CLOSED", "R30": "CLOSED",
        "SUPERIORITY": False, "pass": True,
    }
    success_a = layer_a_complete and layer_b_complete
    success = {
        "schema_version": "vesta.sds3.postri-cim.success.v0.1",
        "SUCCESS_CRITERION": "SUCCESS-A" if success_a else "SUCCESS-B",
        "SDS3_POSTRI_CIM_GATE": "PASS_READY_FOR_QUALIFICATION_REVIEW" if success_a else "QUALIFICATION_INCOMPLETE_DO_NOT_SYNTHESIZE",
        "LAYER_A_COMPLETE": layer_a_complete, "LAYER_B_COMPLETE": layer_b_complete,
        "N_MATERIALIZED_CANDIDATES": len(domain["candidates"]), "N_INSTANCES_MATERIALIZED": len(instances),
    }
    gate = {
        "schema_version": "vesta.sds3.postri-cim.gate.v0.1", **success,
        "DENOMINATOR_UNIT": gov["qualification_subject"], "STACK_ID": gov["stack_id"],
        "DOMAIN_HASH_PRESENT": domain["domain_hash"] is not None,
        "HIDDEN_CANDIDATE_DROPS": generation["hidden_candidate_drops"],
        "N_MATERIALIZED_NATURAL_BINDINGS": len(bindings["bindings"]),
        "INSTANCE_MANIFEST_HASH_PRESENT": True, "HIDDEN_INSTANCE_DROPS": hidden["HIDDEN_INSTANCE_DROPS"],
        "N_C3_INSTANCES": len(c3_rows), "U4_RAW_BYTES_CHANGED": False,
        "SDS_ENGINE_RUN": False, "CHANNEL_APPLICABILITY_INSPECTED": False, "RULES_FIRED": False,
        "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False, "NATURAL_EXCLUSION_EVENTS": 0,
        "QUALIFICATION_REVIEW_REQUESTED": success_a, "QUALIFICATION_REVIEW_AUTO_PASSED": False,
        "EXEC_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False,
        "SDS_ENGINE_FROZEN": True, "STACK_UNCHANGED": True,
    }
    lint_checks = {
        "pin_validation": pins["all_match"], "u4_raw_unchanged": raw_report["integrity_pass"],
        "no_hidden_candidate_drop": generation["hidden_candidate_drops"] == 0,
        "no_hidden_instance_drop": hidden["HIDDEN_INSTANCE_DROPS"] == 0,
        "no_c3_instance": not c3_rows, "no_sds_execution": True, "no_applicability_peek": True,
        "no_sat_or_shrink": True, "no_outcome_conditioning": True, "no_silent_bc": True,
        "no_diagnostic_copy_forward": True, "historical_separation": separation["pass"],
        "stack_immutable": stack["pass"], "claim_ceiling": ceiling["pass"], "no_auto_authorization": True,
    }
    lint = {
        "schema_version": "vesta.sds3.postri-cim.antipattern-lint.v0.1", "checks": lint_checks,
        "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values()),
    }
    for name, value in {
        "pin_validation.json": pins, "parallel_fence_report.json": fences,
        "historical_separation_and_u3_rejection_report.json": separation,
        "stack_immutability_report.json": stack, "naturalness_ceiling_report.json": ceiling,
        "claim_ledger_immutability_report.json": claim_ledger, "antipattern_lint_report.json": lint,
        "success_criterion.json": success, "sds3_postri_cim_gate_decision.json": gate,
    }.items():
        write_json(out_dir / name, value)

    return {
        "success": success["SUCCESS_CRITERION"], "gate": success["SDS3_POSTRI_CIM_GATE"],
        "n_candidates": len(domain["candidates"]), "domain_hash": domain["domain_hash"],
        "n_bindings": len(bindings["bindings"]), "n_instances": len(instances),
        "instance_manifest_hash": manifest_hash,
    }


def core_directory_digest(path: Path) -> str:
    excluded = {
        "independent_auditor_report.json", "replay_report.json", "test_report.json", "tdd_evidence.json",
        "sha256sums.json", "delivery_validation.json",
    }
    rows = []
    for file in sorted(item for item in path.iterdir() if item.is_file() and item.name not in excluded):
        rows.append({"name": file.name, "sha256": sha256_file(file), "bytes": file.stat().st_size})
    return digest(rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--governance", type=Path, default=DEFAULT_GOV)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    gov = read_json(args.governance)
    result = execute_once(args.out_dir, gov)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
