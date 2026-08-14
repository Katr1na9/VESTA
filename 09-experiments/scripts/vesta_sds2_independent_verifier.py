#!/usr/bin/env python3
"""Independent SDS.2 verifier. It does not import the issuer module."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds2-support-discrimination-mechanism-v0.1.json"


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def ohash(value: Any) -> str:
    return hashlib.sha256(blob(value)).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def reconstruct_fixtures(gov: dict[str, Any], rules: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for spec in gov["fixtures"]:
        state = {**gov["fixture_defaults"], **spec}
        payload = {"observation_ref": state["observation_ref"], "facts": sorted(state["facts"]), "origin": state["origin"],
                   "candidate_identity_used_as_answer": state["candidate_identity_used_as_answer"], "scope_hash": state["scope_hash"]}
        receipt = None
        if state["bc_present"]:
            receipt = {"receipt_id": f"bc:{state['fixture_id']}", "schema_pin": "BC-QUERY-SCHEMA", "status": state["bc_status"],
                       "scope_hash": state["bc_scope_hash"], "complete": state["bc_complete"], "expired": state["bc_expired"],
                       "revoked": state["bc_revoked"], "coverage_manifest_sha256": ohash({"bc": state["fixture_id"], "kind": "coverage"}),
                       "query_definition_sha256": ohash({"bc": state["fixture_id"], "kind": "query"}),
                       "implementation_sha256": ohash({"bc": state["fixture_id"], "kind": "implementation"}),
                       "scan_log_sha256": ohash({"bc": state["fixture_id"], "kind": "scan"}),
                       "result_sha256": ohash({"bc": state["fixture_id"], "kind": "result"})}
        fixture = {key: state[key] for key in ("fixture_id", "fixture_class", "channel", "rule_id", "candidate_id", "expected_outcome", "expected_failure_code")}
        fixture.update({"q_scope_hash": state["scope_hash"],
                        "obligation": {"ref": state["obligation_ref"], "candidate_id": state["candidate_id"], "proposition": state["obligation"],
                                       "pinned": state["obligation_pinned"], "scope_hash": state["scope_hash"]},
                        "observation_payload": payload, "sealed_observation_sha256": ohash(payload),
                        "rule_state": {"registered": state["rule_registered"]},
                        "authority_state": {"valid": state["authority_valid"], "revoked": state["authority_revoked"], "expired": state["authority_expired"],
                                            "scope_hash": state["scope_hash"], "ambiguous_binding": state["ambiguous_binding"],
                                            "binding_cardinality": state["binding_cardinality"]},
                        "trusted_bindings": {"present": state["binding_present"], "support_shareable": state["support_shareable"],
                                             "dimensions": rules[state["rule_id"]].get("binding_dimensions", [])},
                        "bc_receipt": receipt, "zero_hit_smuggled": state["zero_hit_smuggled"]})
        result.append(fixture)
    return sorted(result, key=lambda row: row["fixture_id"])


def fail(fixture: dict[str, Any], code: str, reason: str) -> dict[str, Any]:
    return {"fixture_id": fixture["fixture_id"], "channel": fixture["channel"], "outcome": "FAIL_CLOSED", "failure_code": code,
            "reason": reason, "audit_chain": None, "audit_chain_sha256": None, "exclusion_credit_fixture_only": False,
            "scientific_effect_credit": 0, "expected_outcome": fixture["expected_outcome"], "expected_failure_code": fixture["expected_failure_code"]}


def chain_ok(chain: dict[str, Any], gov: dict[str, Any]) -> bool:
    return (set(chain) == set(gov["audit_chain_required"]) and chain["channel"] in {"C1", "C2", "C3", "C4"}
            and chain["unsat_result"] == "UNSAT" and isinstance(chain["authority_or_bc_justification"], dict)
            and bool(chain["authority_or_bc_justification"]) and len(chain["sealed_observation_sha256"]) == 64)


def exclude(fixture: dict[str, Any], rule: dict[str, Any], justification: dict[str, Any], gov: dict[str, Any]) -> dict[str, Any]:
    chain = {"candidate_id": fixture["candidate_id"], "frozen_obligation_ref": fixture["obligation"]["ref"],
             "sealed_observation_ref": fixture["observation_payload"]["observation_ref"],
             "sealed_observation_sha256": fixture["sealed_observation_sha256"], "registered_discrimination_rule_id": rule["rule_id"],
             "channel": fixture["channel"], "authority_or_bc_justification": justification, "unsat_result": "UNSAT"}
    if not chain_ok(chain, gov):
        return fail(fixture, {"C1": "EXCL_NOT_REGISTERED", "C2": "CONTRA_RULE_NOT_REGISTERED", "C3": "ABS_NO_BC", "C4": "NT_BINDING_MISSING"}[fixture["channel"]], "AUDIT_CHAIN_INCOMPLETE")
    return {"fixture_id": fixture["fixture_id"], "channel": fixture["channel"], "outcome": "EXCLUSION_EVENT", "failure_code": None,
            "reason": "ALL_FROZEN_PRECONDITIONS_SATISFIED", "audit_chain": chain, "audit_chain_sha256": ohash(chain),
            "exclusion_credit_fixture_only": True, "scientific_effect_credit": 0,
            "expected_outcome": fixture["expected_outcome"], "expected_failure_code": fixture["expected_failure_code"]}


def evaluate(fixture: dict[str, Any], rules: dict[str, dict[str, Any]], gov: dict[str, Any]) -> dict[str, Any]:
    rule = rules.get(fixture["rule_id"])
    channel = fixture["channel"]
    origin = fixture["observation_payload"]["origin"]
    hash_ok = fixture["sealed_observation_sha256"] == ohash(fixture["observation_payload"])
    if channel == "C2":
        if origin in gov["forbidden_origins"]:
            return fail(fixture, "CONTRA_TRUTH_LEAK", "FORBIDDEN_RULE_OR_OBSERVATION_ORIGIN")
        if not rule or not rule["registered"] or not fixture["rule_state"]["registered"]:
            return fail(fixture, "CONTRA_RULE_NOT_REGISTERED", "CONTRADICTION_RULE_NOT_REGISTERED")
        if not fixture["obligation"]["pinned"]:
            return fail(fixture, "CONTRA_OBLIGATION_NOT_PINNED", "CANDIDATE_OBLIGATION_NOT_PINNED")
        if not hash_ok or rule["entailed_fact"] not in fixture["observation_payload"]["facts"]:
            return fail(fixture, "CONTRA_OBS_DOES_NOT_ENTALL_F", "SEALED_OBSERVATION_DOES_NOT_ENTAIL_REGISTERED_FACT")
        if rule["mutex_obligation"] != fixture["obligation"]["proposition"]:
            return fail(fixture, "CONTRA_RULE_NOT_REGISTERED", "RULE_NOT_REGISTERED_FOR_THIS_OBLIGATION")
        return exclude(fixture, rule, {"authority": "REGISTERED_MUTEX_RULE", "entailed_fact": rule["entailed_fact"], "truth_blind": True}, gov)
    if channel == "C1":
        if fixture["observation_payload"]["candidate_identity_used_as_answer"]:
            return fail(fixture, "EXCL_CANDIDATE_IDENTITY_USED_AS_ANSWER", "CANDIDATE_IDENTITY_USED_AS_OBSERVATION_ANSWER")
        authority = fixture["authority_state"]
        if not rule or not rule["registered"] or not fixture["rule_state"]["registered"] or not authority["valid"] or authority["revoked"] or authority["expired"] or not hash_ok:
            return fail(fixture, "EXCL_NOT_REGISTERED", "EXCLUSIVE_AUTHORITY_NOT_CURRENTLY_REGISTERED")
        if fixture["q_scope_hash"] != rule["scope_hash"] or authority["scope_hash"] != rule["scope_hash"]:
            return fail(fixture, "EXCL_SCOPE_WIDENED", "QUERY_OR_AUTHORITY_SCOPE_DIFFERS_FROM_REGISTERED_RULE")
        if authority["ambiguous_binding"] or authority["binding_cardinality"] != 1:
            return fail(fixture, "EXCL_BINDING_AMBIGUOUS", "EXCLUSIVE_BINDING_NOT_ONE_TO_ONE")
        return exclude(fixture, rule, {"authority": rule["authority_kind"], "exclusive_binding": rule["exclusive_binding"],
                                       "bound_candidate": rule["bound_candidate"], "scope_hash": rule["scope_hash"]}, gov)
    if channel == "C4":
        if origin in gov["forbidden_origins"]:
            return fail(fixture, "NT_USED_TO_ENCODE_EVALUATOR_PREFERENCE", "FORBIDDEN_PREFERENCE_ORIGIN")
        bindings = fixture["trusted_bindings"]
        if not rule or not rule["registered"] or not fixture["rule_state"]["registered"] or not bindings["present"] or not bindings["dimensions"] or not hash_ok:
            return fail(fixture, "NT_BINDING_MISSING", "NONTRANSFER_BINDING_MISSING_OR_UNVERIFIABLE")
        if bindings["support_shareable"] or rule["shareable"]:
            return fail(fixture, "NT_SUPPORT_STILL_SHAREABLE_UNDER_RULE", "REGISTERED_RULE_DOES_NOT_BLOCK_SUPPORT_TRANSFER")
        return exclude(fixture, rule, {"authority": "REGISTERED_NONTRANSFER_RULE", "binding_dimensions": bindings["dimensions"],
                                       "support_owner": rule["support_owner"], "excluded_candidate": rule["excluded_candidate"]}, gov)
    if not fixture["obligation"]["pinned"]:
        return fail(fixture, "ABS_REQUIRED_NOT_PINNED", "REQUIRED_EVIDENCE_OBLIGATION_NOT_PINNED")
    if fixture["zero_hit_smuggled"]:
        return fail(fixture, "ABS_ZERO_HIT_SMUGGLED_AS_EXCLUSION", "ZERO_HIT_PRESENTED_AS_EXCLUSION_WITHOUT_REGISTERED_APPLICATION")
    receipt = fixture["bc_receipt"]
    if not receipt:
        return fail(fixture, "ABS_NO_BC", "NO_BOUNDED_COMPLETENESS_RECEIPT")
    hashes_ok = all(isinstance(receipt.get(key), str) and len(receipt[key]) == 64 for key in
                    ("coverage_manifest_sha256", "query_definition_sha256", "implementation_sha256", "scan_log_sha256", "result_sha256"))
    if (receipt["status"] != "BC_PROVABLE" or not receipt["complete"] or receipt["expired"] or receipt["revoked"]
            or receipt["scope_hash"] != rule["scope_hash"] or fixture["q_scope_hash"] != rule["scope_hash"] or not hashes_ok or not hash_ok):
        return fail(fixture, "ABS_SCOPE_NOT_EXHAUSTIVE", "BC_RECEIPT_INVALID_EXPIRED_REVOKED_OR_SCOPE_MISMATCH")
    return exclude(fixture, rule, {"authority": "HASH_PINNED_BC_RECEIPT", "receipt_id": receipt["receipt_id"],
                                   "schema_pin": receipt["schema_pin"], "coverage_manifest_sha256": receipt["coverage_manifest_sha256"],
                                   "scope_hash": receipt["scope_hash"]}, gov)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    out = parser.parse_args().result_root.resolve()
    gov = load(GOV)
    rules_map = {rule["rule_id"]: rule for rule in gov["rules"]}
    expected_fixtures = reconstruct_fixtures(gov, rules_map)
    issued_fixtures = rows(out / "fixture_register.jsonl")
    issued_rules = rows(out / "rule_registry.jsonl")
    issued_evaluations = rows(out / "per_fixture_evaluation.jsonl")
    issued_chains = rows(out / "per_fixture_audit_chain.jsonl")
    expected_evaluations = [evaluate(fixture, rules_map, gov) for fixture in expected_fixtures]
    expected_chains = [{"fixture_id": row["fixture_id"], **row["audit_chain"], "audit_chain_sha256": row["audit_chain_sha256"]}
                       for row in expected_evaluations if row["outcome"] == "EXCLUSION_EVENT"]
    expected_fixtures.sort(key=lambda row: row["fixture_id"])
    issued_fixtures.sort(key=lambda row: row["fixture_id"])
    expected_evaluations.sort(key=lambda row: row["fixture_id"])
    issued_evaluations.sort(key=lambda row: row["fixture_id"])
    expected_chains.sort(key=lambda row: row["fixture_id"])
    issued_chains.sort(key=lambda row: row["fixture_id"])
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds2_support_discrimination_mechanism") for name in imported)
    checks = {"issuer_module_imported_false": not issuer_imported,
              "rule_registry_match": sorted(issued_rules, key=lambda row: row["rule_id"]) == sorted(gov["rules"], key=lambda row: row["rule_id"]),
              "fixture_registry_byte_semantics_match": issued_fixtures == expected_fixtures,
              "evaluation_recomputed_match": issued_evaluations == expected_evaluations,
              "pass_exclusion_events_byte_identical": issued_chains == expected_chains,
              "all_pass_chains_complete": all(chain_ok({key: value for key, value in row.items() if key not in {"fixture_id", "audit_chain_sha256"}}, gov) for row in expected_chains),
              "all_fail_codes_identical": all(a["failure_code"] == b["failure_code"] for a, b in zip(issued_evaluations, expected_evaluations)),
              "no_scientific_effect_credit": all(row["scientific_effect_credit"] == 0 for row in issued_evaluations),
              "no_diagnostic_or_confirmatory_consumption": load(out / "diagnostic_debug_usage_report.json")["diagnostic_pairs_consumed"] == 0,
              "pins_match": load(out / "pin_validation.json")["all_match"]}
    passed = all(checks.values())
    report = {"schema_version": "vesta.sds2.independent-verifier.v0.1", "status": "MATCH" if passed else "MISMATCH",
              "issuer_module_imported": issuer_imported, "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
              "fixtures_recomputed": len(expected_fixtures), "pass_events_recomputed": len(expected_chains),
              "fail_closed_recomputed": sum(row["outcome"] == "FAIL_CLOSED" for row in expected_evaluations),
              "sat_sets_rescored": False, "card_shrink_scored": False, "confirmatory_denominator_used": False}
    write(out / "independent_verifier_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
