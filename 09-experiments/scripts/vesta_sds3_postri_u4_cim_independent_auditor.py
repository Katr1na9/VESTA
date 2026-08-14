#!/usr/bin/env python3
"""Independent POSTRI-CIM auditor; does not import the issuer, RI2 compiler, or SDS engine."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV_PATH = ROOT / "09-experiments/governance/gate2-vesta-sds3-postri-u4-candidate-and-rule-instance-materialization-v0.1.json"
ISSUER_PATH = ROOT / "09-experiments/scripts/vesta_sds3_postri_u4_candidate_and_rule_instance_materialization.py"
RI2_COMPILER = ROOT / "09-experiments/scripts/vesta_sds3_ri2_natural_rule_instance_compiler.py"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha_obj(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def fhash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def expected_domain(gov: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    raw = (ROOT / gov["u4_identity"]["raw_path"]).read_bytes()
    rows = [json.loads(line.decode("utf-8")) for line in raw.splitlines() if line.strip()]
    rows.sort(key=lambda row: row["event_ordinal"])
    buckets: dict[str, dict[str, Any]] = {}
    for row in rows:
        semantic = {"event_family": row["event_family"], "attributes": row["attributes"], "observed_at_ns": row["observed_at_ns"]}
        signature = sha_obj(semantic)
        pointer = {"raw_sha256": gov["u4_identity"]["raw_sha256"], "event_ordinal": row["event_ordinal"]}
        buckets.setdefault(signature, {"semantic": semantic, "pointers": []})["pointers"].append(pointer)
    candidates = []
    for signature, item in buckets.items():
        pointers = sorted(item["pointers"], key=lambda p: (p["raw_sha256"], p["event_ordinal"]))
        candidate_id = "qctrl-" + sha_obj({"canonical_semantic_content": item["semantic"], "source_pointers": pointers})[:24]
        predicate_id = "pred-" + sha_obj({"signature": signature})[:24]
        obligation_id = "obl-" + sha_obj({"candidate_id": candidate_id, "predicate_id": predicate_id})[:24]
        candidates.append({
            "candidate_id": candidate_id, "canonical_semantic_signature": signature,
            "candidate_predicates": [{"predicate_id": predicate_id, "relation": "OBSERVED_EVENT", **item["semantic"], "attributes_sha256": sha_obj(item["semantic"]["attributes"])}],
            "candidate_obligations": [{"obligation_id": obligation_id, "predicate_id": predicate_id, "requirement": "REQUIRE_REGISTERED_OBSERVATION"}],
            "candidate_source_pointers": pointers,
            "finite_domain_boundary": {"max_candidates": 64, "max_predicates_per_candidate": 128, "max_source_pointers_per_candidate": 256},
            "candidate_generation_protocol_id": gov["candidate_generation"]["protocol_id"],
            "candidate_generation_protocol_version": gov["candidate_generation"]["version"],
            "coverage_mode": gov["candidate_generation"]["coverage_mode"],
        })
    candidates.sort(key=lambda row: (row["canonical_semantic_signature"], canonical_bytes(row["candidate_source_pointers"]), row["candidate_id"]))
    candidates = candidates[: gov["candidate_generation"]["capacity"]]
    domain_hash = sha_obj(candidates) if candidates else None
    for row in candidates:
        row["domain_hash"] = domain_hash
    obligations = []
    for candidate in candidates:
        predicate = candidate["candidate_predicates"][0]
        obligation = candidate["candidate_obligations"][0]
        obligations.append({
            "schema_version": "vesta.sds3.postri-cim.candidate-obligation.v0.1",
            "candidate_id": candidate["candidate_id"], "obligation_id": obligation["obligation_id"],
            "predicate_id": predicate["predicate_id"], "requirement": obligation["requirement"],
            "obligation_vocabulary": {"subject": "sealed_u4_event", "relation": predicate["relation"], "object": predicate["event_family"], "time_scope": predicate["observed_at_ns"]},
            "source_pointers": candidate["candidate_source_pointers"], "outcome_status": "NOT_SCORED",
        })
    domain = {
        "schema_version": "vesta.sds3.postri-cim.natural-candidate-domain.v0.1",
        "qualification_subject": gov["qualification_subject"], "natural_scope_id": gov["natural_scope_id"],
        "protocol_id": gov["candidate_generation"]["protocol_id"], "protocol_version": gov["candidate_generation"]["version"],
        "coverage_mode": gov["candidate_generation"]["coverage_mode"],
        "finite_boundary": {"minimum_candidates": 2, "maximum_candidates": 64, "truncation_rule": gov["candidate_generation"]["truncation_rule"]},
        "n_materialized_candidates": len(candidates), "domain_hash": domain_hash,
        "reality_exhaustive": False, "candidates": candidates,
    }
    return domain, obligations


def expected_instances(gov: dict[str, Any], result_root: Path) -> list[dict[str, Any]]:
    domain = load(result_root / "natural_candidate_domain.json")
    obligations = load_rows(result_root / "candidate_obligation_registry.jsonl")
    bindings = load(result_root / "natural_rule_bindings.json")["bindings"]
    legal = set(gov["binding_schema"]["legal_instance_channels"])
    candidates = {row["candidate_id"]: row for row in domain["candidates"]}
    registered = {
        (candidate["candidate_id"], obligation["obligation_id"]): obligation
        for candidate in domain["candidates"] for obligation in candidate["candidate_obligations"]
    }
    expected = []
    for binding in bindings:
        if binding["channel"] not in legal or not binding["SCHEMA_BINDING_VALID"] or binding["scope_compatibility_result"] != "MATCH":
            continue
        bound = set(binding["observation_binding"]["bound_predicate_ids"])
        for obligation in obligations:
            candidate = candidates.get(obligation["candidate_id"])
            candidate_obligation = registered.get((obligation["candidate_id"], obligation["obligation_id"]))
            if candidate is None or candidate_obligation is None:
                continue
            if candidate_obligation["predicate_id"] != obligation["predicate_id"] or obligation["predicate_id"] not in bound:
                continue
            obs = {
                "mapping_version": binding["obligation_vocabulary_mapping"]["mapping_version"],
                "binding_id": binding["binding_id"], "candidate_id": obligation["candidate_id"],
                "obligation_id": obligation["obligation_id"], "predicate_id": obligation["predicate_id"],
                "obligation_vocabulary": obligation["obligation_vocabulary"], "source_pointers": obligation["source_pointers"],
            }
            authority = {
                "binding_id": binding["binding_id"], "authority_source": binding["authority_source"],
                "authority_discharged": binding["authority_discharged"], "evaluation_status": "NOT_INSPECTED",
                "rule_schema_version": binding["rule_schema_version"],
            }
            row = {
                "channel_id": binding["channel"], "natural_scope_id": binding["natural_scope_id"],
                "binding_hash": binding["binding_hash"], "candidate_obligation_refs": [obligation["obligation_id"]],
                "observation_vocabulary_binding": obs, "authority_source_schema": authority,
                "MATERIALIZED": True, "APPLICABILITY_NOT_INSPECTED": True, "RULE_NOT_FIRED": True,
                "result_class": "POST_RI_CONFIRMATORY_INPUT_MATERIALIZATION", "confirmatory_claim": False,
                "historical_unit_status": "POST_RI_U4_ISOLATED_DENOMINATOR_INPUT_ONLY",
                "post_ri_confirmatory_denominator_allowed": False,
            }
            preimage = {key: row[key] for key in (
                "channel_id", "natural_scope_id", "binding_hash", "candidate_obligation_refs",
                "observation_vocabulary_binding", "authority_source_schema", "result_class", "confirmatory_claim",
            )}
            row["instance_id"] = "ri2-" + sha_obj(preimage)[:24]
            row["determinism_key"] = [
                gov["ri2_adapter"]["channel_priority"][row["channel_id"]], row["natural_scope_id"], row["binding_hash"],
                "|".join(row["candidate_obligation_refs"]), sha_obj(obs), sha_obj(authority), row["instance_id"],
            ]
            row["instance_hash"] = sha_obj({key: value for key, value in row.items() if key != "instance_hash"})
            expected.append(row)
    expected.sort(key=lambda row: row["determinism_key"])
    return expected


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV_PATH)
    raw_path = ROOT / gov["u4_identity"]["raw_path"]
    raw = raw_path.read_bytes()
    domain = load(result_root / "natural_candidate_domain.json")
    obligations = load_rows(result_root / "candidate_obligation_registry.jsonl")
    expected_dom, expected_obligations = expected_domain(gov)
    bindings = load(result_root / "natural_rule_bindings.json")
    instances = load_rows(result_root / "natural_rule_instances.jsonl")
    expected = expected_instances(gov, result_root)
    manifest = load(result_root / "instance_manifest.json")
    manifest_hash = load(result_root / "instance_manifest_hash.json")
    receipt = load(result_root / "enumeration_completeness_receipt.json")
    hidden = load(result_root / "hidden_drop_census.json")
    c3 = load(result_root / "c3_instance_census.json")
    fences = load(result_root / "parallel_fence_report.json")
    gate = load(result_root / "sds3_postri_cim_gate_decision.json")
    adapter = load(result_root / "ri2_adapter_receipt.json")
    separation = load(result_root / "historical_separation_and_u3_rejection_report.json")
    stack = load(result_root / "stack_immutability_report.json")
    ceiling = load(result_root / "naturalness_ceiling_report.json")
    issuer_imports = imports(ISSUER_PATH)
    auditor_imports = imports(Path(__file__).resolve())
    forbidden_auditor_import = any(
        fragment in name for name in auditor_imports
        for fragment in ("postri_u4_candidate", "ri2_natural_rule_instance_compiler", "vesta_sds2")
    )
    pin_rows = []
    for pin in gov["entry_pins"]:
        actual = fhash(ROOT / pin["path"])
        pin_rows.append(actual == pin["sha256"])
    fence_values = [value for key, value in fences.items() if key != "schema_version"]
    checks = {
        "all_32_entry_pins_match": len(pin_rows) == 32 and all(pin_rows),
        "raw_sha_match": hashlib.sha256(raw).hexdigest() == gov["u4_identity"]["raw_sha256"],
        "raw_bytes_match": len(raw) == gov["u4_identity"]["byte_count"],
        "raw_event_count_match": len([line for line in raw.splitlines() if line.strip()]) == gov["u4_identity"]["event_count"],
        "candidate_domain_independently_reconstructed": domain == expected_dom,
        "candidate_obligations_independently_reconstructed": obligations == expected_obligations,
        "domain_hash_present": domain["domain_hash"] is not None,
        "candidate_ids_unique": len({row["candidate_id"] for row in domain["candidates"]}) == len(domain["candidates"]),
        "candidate_total_order": domain["candidates"] == sorted(domain["candidates"], key=lambda row: (row["canonical_semantic_signature"], canonical_bytes(row["candidate_source_pointers"]), row["candidate_id"])),
        "bindings_fixed_order": [row["channel"] for row in bindings["bindings"]] == ["C2", "C1", "C4", "C3"],
        "bindings_schema_only": all(row["CHANNEL_APPLICABILITY_NOT_INSPECTED"] and row["RULE_NOT_FIRED"] for row in bindings["bindings"]),
        "no_fifth_channel": {row["channel"] for row in bindings["bindings"]} == {"C1", "C2", "C3", "C4"},
        "instances_independently_reconstructed": instances == expected,
        "instances_total_order": instances == sorted(instances, key=lambda row: row["determinism_key"]),
        "instance_ids_unique": len({row["instance_id"] for row in instances}) == len(instances),
        "instance_hashes_unique": len({row["instance_hash"] for row in instances}) == len(instances),
        "result_class_exact": all(row["result_class"] == "POST_RI_CONFIRMATORY_INPUT_MATERIALIZATION" for row in instances),
        "no_confirmatory_claim": all(not row["confirmatory_claim"] for row in instances),
        "applicability_uninspected": all(row["APPLICABILITY_NOT_INSPECTED"] for row in instances),
        "rules_unfired": all(row["RULE_NOT_FIRED"] for row in instances),
        "no_c3_instances": not any(row["channel_id"] == "C3" for row in instances) and c3["N_C3_INSTANCES"] == 0,
        "enumeration_complete": receipt["complete"] and receipt["expected_count"] == receipt["emitted_count"] == len(instances),
        "hidden_drops_zero": hidden["HIDDEN_INSTANCE_DROPS"] == 0 and not hidden["hidden_drop_keys"],
        "manifest_count_match": manifest["n_instances"] == len(instances),
        "manifest_ids_match": manifest["ordered_instance_ids"] == [row["instance_id"] for row in instances],
        "manifest_hashes_match": manifest["ordered_instance_hashes"] == [row["instance_hash"] for row in instances],
        "instance_jsonl_hash_match": manifest["natural_rule_instances_sha256"] == fhash(result_root / "natural_rule_instances.jsonl"),
        "manifest_hash_present_exact": manifest_hash["present"] and manifest_hash["sha256"] == fhash(result_root / "instance_manifest.json"),
        "frozen_ri2_compiler_hash_match": fhash(RI2_COMPILER) == gov["entry_pins"][22]["sha256"] and adapter["compiler_sha256_match"],
        "issuer_imports_ri2_core_not_sds": "importlib.util" in issuer_imports and not any("vesta_sds2" in name for name in issuer_imports),
        "auditor_independent_no_issuer_ri2_sds_import": not forbidden_auditor_import,
        "all_fences_false_or_zero": all(value is False or value == 0 for value in fence_values),
        "historical_u3_separation": separation["pass"],
        "stack_immutable": stack["pass"] and stack["expected_manifest_hash"] == stack["actual_manifest_hash"],
        "naturalness_ceiling_closed": ceiling["pass"] and not ceiling["NATURAL_EFFECT_CLAIMED"] and not ceiling["CARD_SHRINK_CLAIMED"],
        "gate_only_ready_for_review": gate["SDS3_POSTRI_CIM_GATE"] == "PASS_READY_FOR_QUALIFICATION_REVIEW" and gate["QUALIFICATION_REVIEW_REQUESTED"] and not gate["QUALIFICATION_REVIEW_AUTO_PASSED"],
        "no_exec_authority": not gate["EXEC_AUTHORIZED_BY_THIS_RESULT"] and not gate["R13_AUTHORIZED_BY_THIS_RESULT"] and not gate["R30_AUTHORIZED_BY_THIS_RESULT"],
    }
    failures = [name for name, passed in checks.items() if not passed]
    return {
        "schema_version": "vesta.sds3.postri-cim.independent-auditor.v0.1",
        "status": "MATCH" if not failures else "MISMATCH", "n_checks": len(checks),
        "n_pass": sum(checks.values()), "checks": checks, "failures": failures,
        "issuer_module_imported": False, "ri2_compiler_module_imported": False,
        "sds_engine_or_verifier_imported": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit(args.result_root)
    if args.output:
        write(args.output, report)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
