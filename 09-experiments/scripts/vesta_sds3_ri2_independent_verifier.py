#!/usr/bin/env python3
"""Independent RI2 verifier; does not import the compiler, REEXEC, or SDS engine."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-ri2-natural-rule-instance-compiler-v0.1.json"
COMPILER = ROOT / "09-experiments/scripts/vesta_sds3_ri2_natural_rule_instance_compiler.py"
Q2 = ROOT / "09-experiments/results/VESTA_SDS3_Q2_NATURAL_EVALUABLE_UNIT_MATERIALIZATION_v0.1"
RI1 = ROOT / "09-experiments/results/VESTA_SDS3_RI1_NATURAL_RULE_INSTANCE_MATERIALIZATION_CHARTER_v0.1"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha_obj(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def put(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value) + b"\n")


def imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append(node.module)
    return found


def independent_pin_match(gov: dict[str, Any]) -> tuple[int, bool]:
    pins = gov["direct_pins"] + gov["compiler_input_pins"]
    matches = []
    for pin in pins:
        path = ROOT / pin["path"]
        matches.append(path.is_file() and fhash(path) == pin["sha256"])
    return len(matches), bool(matches) and all(matches)


def expected_instances(gov: dict[str, Any]) -> list[dict[str, Any]]:
    domain = load(Q2 / "natural_candidate_domain.json")
    bindings = load(Q2 / "natural_rule_bindings.json")["bindings"]
    obligations = load_rows(Q2 / "candidate_obligation_registry.jsonl")
    scope = load(Q2 / "natural_scope_contract.json")
    legal = set(gov["enumeration_protocol"]["legal_channels"])
    candidates = {row["candidate_id"]: row for row in domain["candidates"]}
    candidate_obligations = {(candidate["candidate_id"], obligation["obligation_id"]): obligation
                             for candidate in domain["candidates"] for obligation in candidate["candidate_obligations"]}
    result = []
    for binding in bindings:
        if binding["channel"] not in legal:
            continue
        if not binding["SCHEMA_BINDING_VALID"] or binding["scope_compatibility_result"] != "MATCH":
            continue
        if binding["natural_scope_id"] != scope["natural_scope_id"] or binding["natural_scope_id"] != domain["natural_scope_id"]:
            continue
        bound = set(binding["observation_binding"]["bound_predicate_ids"])
        for obligation in obligations:
            candidate = candidates.get(obligation["candidate_id"])
            registered = candidate_obligations.get((obligation["candidate_id"], obligation["obligation_id"]))
            if candidate is None or registered is None or registered["predicate_id"] != obligation["predicate_id"]:
                continue
            if obligation["predicate_id"] not in bound:
                continue
            obs = {"mapping_version": binding["obligation_vocabulary_mapping"]["mapping_version"],
                   "binding_id": binding["binding_id"], "candidate_id": obligation["candidate_id"],
                   "obligation_id": obligation["obligation_id"], "predicate_id": obligation["predicate_id"],
                   "obligation_vocabulary": obligation["obligation_vocabulary"], "source_pointers": obligation["source_pointers"]}
            authority = {"binding_id": binding["binding_id"], "authority_source": binding["authority_source"],
                         "authority_discharged": binding["authority_discharged"], "evaluation_status": "NOT_INSPECTED",
                         "rule_schema_version": binding["rule_schema_version"]}
            row: dict[str, Any] = {"channel_id": binding["channel"], "natural_scope_id": binding["natural_scope_id"],
                                   "binding_hash": binding["binding_hash"], "candidate_obligation_refs": [obligation["obligation_id"]],
                                   "observation_vocabulary_binding": obs, "authority_source_schema": authority,
                                   "MATERIALIZED": True, "APPLICABILITY_NOT_INSPECTED": True, "RULE_NOT_FIRED": True,
                                   "result_class": "MECHANISM_DIAGNOSTIC", "confirmatory_claim": False,
                                   "historical_unit_status": "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK",
                                   "post_ri_confirmatory_denominator_allowed": False}
            preimage = {key: row[key] for key in ("channel_id", "natural_scope_id", "binding_hash",
                        "candidate_obligation_refs", "observation_vocabulary_binding", "authority_source_schema",
                        "result_class", "confirmatory_claim")}
            row["instance_id"] = "ri2-" + sha_obj(preimage)[:24]
            row["determinism_key"] = [gov["enumeration_protocol"]["channel_priority"][row["channel_id"]],
                                      row["natural_scope_id"], row["binding_hash"], "|".join(row["candidate_obligation_refs"]),
                                      sha_obj(obs), sha_obj(authority), row["instance_id"]]
            row["instance_hash"] = sha_obj({key: value for key, value in row.items() if key != "instance_hash"})
            result.append(row)
    return sorted(result, key=lambda row: row["determinism_key"])


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV)
    actual = load_rows(result_root / "natural_rule_instances.jsonl")
    expected = expected_instances(gov)
    manifest = load(result_root / "instance_manifest.json")
    manifest_hash = load(result_root / "instance_manifest_hash.json")
    receipt = load(result_root / "enumeration_completeness_receipt.json")
    hidden = load(result_root / "hidden_drop_census.json")
    c3 = load(result_root / "c3_instance_census.json")
    subject = load(result_root / "diagnostic_subject_label.json")
    effect = load(result_root / "effect_non_evaluation_report.json")
    denominator = load(result_root / "historical_denominator_obedience_report.json")
    fences = load(result_root / "parallel_fence_report.json")
    pin_count, pins_match = independent_pin_match(gov)
    verifier_imports = imports(Path(__file__))
    compiler_imports = imports(COMPILER)
    forbidden_import_fragments = ("vesta_sds3_ri2_natural_rule_instance_compiler",
                                  "vesta_sds2_support_discrimination_mechanism",
                                  "vesta_sds3_held_out_natural_confirmatory_reexecution")
    actual_keys = {(row["channel_id"], row["binding_hash"], row["candidate_obligation_refs"][0]) for row in actual}
    expected_keys = {(row["channel_id"], row["binding_hash"], row["candidate_obligation_refs"][0]) for row in expected}
    checks = {
        "governance_frozen_before_results": gov["results_observed_before_freeze"] is False,
        "independent_pins_21_of_21": pin_count == 21 and pins_match,
        "ri1_charter_unchanged": load(RI1 / "i_ctrl_rule_instance_enumeration_charter.json")["charter_id"] == "VESTA-I-CTRL-v1",
        "expected_count_33": len(expected) == gov["enumeration_protocol"]["expected_legal_combination_count"] == 33,
        "actual_count_33": len(actual) == 33,
        "exact_row_recomputation_match": actual == expected,
        "legal_combination_keys_complete": actual_keys == expected_keys,
        "no_duplicate_combination_keys": len(actual_keys) == len(actual),
        "hidden_drops_zero": expected_keys - actual_keys == set() and hidden["HIDDEN_INSTANCE_DROPS"] == 0,
        "unexpected_instances_zero": actual_keys - expected_keys == set() and hidden["unexpected_instance_keys"] == [],
        "channels_exact_c2_c1_c4": {row["channel_id"] for row in actual} == {"C2", "C1", "C4"},
        "c3_instances_zero": not any(row["channel_id"] == "C3" for row in actual) and c3["N_C3_INSTANCES"] == 0,
        "materialized_true": all(row["MATERIALIZED"] is True for row in actual),
        "applicability_not_inspected": all(row["APPLICABILITY_NOT_INSPECTED"] is True for row in actual),
        "rules_not_fired": all(row["RULE_NOT_FIRED"] is True for row in actual),
        "diagnostic_labels_present": all(row["result_class"] == "MECHANISM_DIAGNOSTIC" for row in actual),
        "confirmatory_claims_false": all(row["confirmatory_claim"] is False for row in actual),
        "historical_status_preserved": all(row["historical_unit_status"] == "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK" for row in actual),
        "denominator_forbidden": all(row["post_ri_confirmatory_denominator_allowed"] is False for row in actual),
        "instance_ids_unique": len({row["instance_id"] for row in actual}) == len(actual),
        "instance_hashes_unique": len({row["instance_hash"] for row in actual}) == len(actual),
        "deterministic_total_order": [row["determinism_key"] for row in actual] == sorted(row["determinism_key"] for row in actual),
        "manifest_instance_count_match": manifest["n_instances"] == len(actual),
        "manifest_ids_match": manifest["ordered_instance_ids"] == [row["instance_id"] for row in actual],
        "manifest_hashes_match": manifest["ordered_instance_hashes"] == [row["instance_hash"] for row in actual],
        "instance_jsonl_hash_match": manifest["natural_rule_instances_sha256"] == fhash(result_root / "natural_rule_instances.jsonl"),
        "manifest_file_hash_match": manifest_hash["present"] and manifest_hash["sha256"] == fhash(result_root / "instance_manifest.json"),
        "completeness_receipt_true": receipt["INSTANCE_ENUMERATION_COMPLETED"] and receipt["INSTANCE_MANIFEST_HASH_PRESENT"] and receipt["complete"],
        "zero_instance_honesty_preserved": receipt["zero_instance_would_be_valid"] and not receipt["n_instances_gt_zero_required"],
        "subject_is_mechanism_diagnostic": subject["result_class"] == "MECHANISM_DIAGNOSTIC" and not subject["confirmatory_claim"],
        "effect_evaluation_false": effect["EFFECT_EVALUATION"] is False,
        "sds_engine_not_run": effect["SDS_ENGINE_RUN"] is False,
        "sat_and_shrink_not_scored": effect["SAT_SETS_RESCORED"] is False and effect["CARD_SHRINK_SCORED"] is False,
        "natural_exclusion_events_zero": effect["NATURAL_EXCLUSION_EVENTS"] == 0,
        "historical_denominator_obeyed": denominator["pass"] and not denominator["post_ri_confirmatory_claim"],
        "all_effect_fences_false": fences["all_effect_mutation_bits_false"],
        "all_authorizations_false": fences["all_authorization_bits_false"],
        "verifier_does_not_import_compiler_or_engines": not any(fragment in name for name in verifier_imports for fragment in forbidden_import_fragments),
        "compiler_does_not_import_sds_or_reexec": not any("vesta_sds2_support_discrimination_mechanism" in name or "vesta_sds3_held_out_natural_confirmatory_reexecution" in name for name in compiler_imports),
    }
    return {"schema_version": "vesta.sds3.ri2.independent-verifier.v0.1",
            "status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()),
            "compiler_module_imported": False, "sds_engine_imported": False, "reexec_issuer_imported": False,
            "expected_instance_count_recomputed": len(expected), "actual_instance_count": len(actual),
            "hidden_drops_recomputed": len(expected_keys - actual_keys), "c3_instances_recomputed": sum(row["channel_id"] == "C3" for row in actual)}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.result_root)
    put(args.result_root / "independent_verifier_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
