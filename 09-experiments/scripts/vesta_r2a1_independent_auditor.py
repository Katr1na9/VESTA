from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


PRIMARY_LABEL = "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING"
SECONDARY_LABEL = "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY"
EXPECTED_PRIMARY = {
    "01b5ccb17e9b6641e661e694", "0545a955d4494a61402cf78e", "13addce52ff8758ce22a1bc2",
    "178329c37ad9667fa82c09f2", "27d0be8c61cdb15615db8de4", "2b7ea1208aaafe403d153925",
    "339261a50d5957253a29b45f", "3d82c5ba2942b4a8ae6a459e", "49b5f8698e8369500207f4e1",
    "4f8f2b09858c272de81387c5", "53552bbdd2ad3f41f1fb9894", "57104787185f251931c40ee2",
    "58cc0078d80cd466498d7962", "6a0701879f067aa13b63a03a", "6a58ad729f82f909b8047f77",
    "704e1e3e41394e941919bf12", "722ab2bc3bebc9e9e86f268a", "754c4350f03b98d51198db3e",
    "77b2bc56fe69caaf2b3dd535", "7b4e8e60ffa9af53c9f1379c", "7e60ba6b37ad429585027a6d",
    "834d0f43575cee0e15c349d7", "89567e6518c9ebeda0c2ccaf", "955841cee68ca8f61eaa4c68",
    "a540ab390198c4686b3eb7e2", "a5eb7d90422396070b06f36f", "bc3e413c73e28a4c5a0ae6fc",
    "bf83d2f39090d374b75281db", "c4847d583772e2f565dd850f", "cc82318738716d4d9d162640",
    "d6bef6cfe00b1eee09d4681e", "d87d2f5a6abc00fab1678e8c", "d9c8aa486d489c23d8116eae",
    "dcdf0e6e157fc7b821ebe385", "e4fa8462ce70b041dc425b75", "eb342b7b5a700e81695037fb",
    "f12c6be3e824ffbda4f9ca68", "f7999f05438b2001d0533497", "fce980901329d907e0b88517",
}
EXPECTED_SECONDARY = {
    "712c51456c64f99da6c03f1c": "R11-Q-B9-U01",
    "2824eb0853823da32c595ab6": "R11-Q-B9-U02",
    "8e9a71c48c65b8bc2aa54130": "R11-Q-B9-U03",
    "28636941041c3c0434a03021": "R11-Q-B9-U04",
    "3cb669d51da005997fd92f34": "R11-Q-B9-U05",
    "d3afed43f45df8d3bcecbe82": "R11-Q-B9-U06",
    "e582f4c0c1486acfcd851f2f": "R11-Q-B9-U07",
    "e72eaafc8480b33b765d3161": "R11-Q-B9-U08",
}
FALSE_FENCE_KEYS = {
    "EXECUTION_PERFORMED", "CATALOG_V2_ACTIONS_EXECUTED", "SAT_SETS_RESCORED",
    "OBSERVATIONS_MATERIALIZED_ON_CORPUS", "R23_STARTED", "R2A2_STARTED", "R30_STARTED",
    "R3_STARTED", "R13_STARTED", "R2E_STARTED", "U_LINE_STARTED", "QUERY_EQUIVALENCE_MERGED",
    "R21_GATE_REWRITTEN", "R22_GATE_REWRITTEN", "SUPERIORITY_AUTHORIZED", "COMMIT_PUSH_PR",
}
REQUIRED_OBSERVATION_FIELDS = {
    "hit_claim_ids", "hit_stages", "hit_source_pointers", "subject_object_bindings",
    "support_class", "zero_hit_legality",
}


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def independently_validate_pins(repo: Path, governance: dict[str, Any]) -> tuple[bool, int, int]:
    checks: list[bool] = []
    for pin in governance["r22_direct_pins"]:
        path = repo / pin["path"]
        checks.append(path.is_file() and file_hash(path) == pin["sha256"])
    inherited_rule = governance["inherited_pin_rule"]
    rows = load(repo / inherited_rule["source"])["rows"]
    overrides = inherited_rule["path_override_by_pin_id"]
    for pin in rows:
        path = repo / overrides.get(pin["pin_id"], pin["path"])
        checks.append(path.is_file() and file_hash(path) == pin["sha256"])
    expected = len(governance["r22_direct_pins"]) + inherited_rule["expected_rows"]
    return len(checks) == expected and all(checks), sum(checks), expected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--governance", required=True)
    parser.add_argument("--result-root", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    repo = Path(args.repo)
    governance = load(Path(args.governance))
    result = Path(args.result_root)
    r22_rows = load_jsonl(repo / "09-experiments/results/VESTA_R22_OBSERVATIONAL_DISTINGUISHABILITY_CATALOG_GAP_AUDIT_v0.1/per_pair_audit.jsonl")
    r22_primary = {row["pair_id"]: row for row in r22_rows if row["label"] == PRIMARY_LABEL}
    r22_secondary = {row["pair_id"]: row for row in r22_rows if row["label"] == SECONDARY_LABEL}

    primary = load(result / "primary_pair_register.json")
    secondary = load(result / "secondary_equivalence_register.json")
    action_schema = load(result / "catalog_v2_action_schema.json")
    observation_schema = load(result / "observation_canonicalization_v2.json")
    partition_schema = load(result / "outcome_partition_schema_v2.json")
    cost_model = load(result / "cost_model_v2.json")
    truth_rules = load(result / "truth_blind_generation_rules.json")
    control = load(result / "union_histogram_control_policy.json")
    contrast = load(result / "r21_catalog_contrast_register.json")
    recovery = load(result / "actionability_recovery_predicates.json")
    ledger = load(result / "claim_ledger_immutability_report.json")
    fences = load(result / "parallel_fence_report.json")
    freeze = load(result / "preregistration_freeze.json")
    lint = load(result / "antipattern_lint_report.json")
    gate = load(result / "r2a1_gate_decision.json")
    success = load(result / "success_criterion.json")
    vocab = {row["predicate_id"] for row in load(repo / "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1/observable_predicate_vocabulary.json")["predicates"]}

    pin_ok, pins_matched, pins_expected = independently_validate_pins(repo, governance)
    primary_rows = {row["pair_id"]: row for row in primary["pairs"]}
    primary_copy_ok = all(
        primary_rows[pair_id][field] == r22_primary[pair_id][field]
        for pair_id in EXPECTED_PRIMARY for field in ("candidate_id", "candidate_a", "candidate_b")
    )
    primary_ok = set(primary["pair_ids"]) == set(primary_rows) == set(r22_primary) == EXPECTED_PRIMARY and primary["pair_count"] == 39 and primary_copy_ok
    secondary_rows = {row["pair_id"]: row for row in secondary["pairs"]}
    secondary_map = {pair_id: row["candidate_id"] for pair_id, row in secondary_rows.items()}
    secondary_ok = set(r22_secondary) == set(EXPECTED_SECONDARY) and secondary_map == EXPECTED_SECONDARY and secondary["pair_count"] == 8
    secondary_fences_ok = all((secondary["NO_MERGE"], secondary["NO_R2A_SUCCESS_CREDIT"], secondary["NO_CATALOG_V2_TARGET"], secondary["R2E_NOT_AUTHORIZED"]))

    action_checks = []
    for action in action_schema["action_templates"]:
        predicates = set(action["predicate_family"])
        action_checks.append(all((
            action["applicable_readiness"] == ["COMPONENT_LEVEL_READY"],
            predicates.issubset(vocab), all(predicate.startswith("C.") for predicate in predicates),
            REQUIRED_OBSERVATION_FIELDS.issubset(action["observation_fields_required"]),
            action["read_only"], action["deterministic"], action["truth_blind"],
            action["candidate_keyed_observation"], "source_pointer_binding_rule" in action,
            "query_binding" in action, action["scope_binding"].get("q_scope_hash") == "required",
        )))
    action_schema_ok = len(action_checks) >= 4 and all(action_checks) and action_schema["candidate_identity_cannot_be_observation_answer"]
    observation_schema_ok = set(observation_schema["required_fields"]) == REQUIRED_OBSERVATION_FIELDS and observation_schema["candidate_key_preservation"]["claim_stage_source_association_retained"] and not observation_schema["observations_materialized_in_r2a1"]
    partition_ok = set(partition_schema["codomain"]) == {"QI_ONLY", "QJ_ONLY", "BOTH", "ZERO_HIT_LEGAL", "MALFORMED"} and partition_schema["malformed_is_protocol_failure"] and not partition_schema["malformed_scientific_success_credit"]
    costs_ok = all(isinstance(row["cost_units"], int) and row["cost_units"] > 0 for row in cost_model["costs"]) and not cost_model["llm_token_cost_used"] and not cost_model["post_outcome_retuning_allowed"]
    truth_blind_ok = truth_rules["truth_blind_lint_required"] and not truth_rules["actions_generated_in_r2a1"] and all(term in truth_rules["forbidden_inputs"] for term in ("ground truth", "sealed answer", "final SAT tag"))
    control_ok = control["card_level_union_histogram_allowed_as_CONTROL_ONLY"] and not control["card_level_union_histogram_allowed_as_SOLE_OUTCOME_CELL"] and control["using_control_as_primary_partition"] == "PROTOCOL_FAIL"
    contrast_ok = contrast["required_named_offenders_present"] and all(name in contrast["aggregation_offenders"] for name in ("event_family_index_enumeration", "registered_component_claim_partition_read"))
    recovery_ok = all(not row["evaluated"] and row["count"] is None for row in recovery["predicates"]) and not recovery["sat_sets_rescored"] and not recovery["observations_materialized"]
    ledger_ok = ledger["status"] == "PASS" and ledger["R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED"] and ledger["R22_DIAGNOSIS_UNCHANGED"] and ledger["P33_FAIL_UNCHANGED"] and not ledger["SUPERIORITY_AUTHORIZED"]
    fence_ok = FALSE_FENCE_KEYS.issubset(fences) and all(fences[key] is False for key in FALSE_FENCE_KEYS) and fences["status"] == "PASS"
    freeze_ok = not freeze["results_observed_before_freeze"] and not freeze["catalog_v2_actions_executed"] and all(file_hash(result / name) == digest for name, digest in freeze["schema_sha256s"].items())
    lint_ok = lint["status"] == "PASS" and not any(lint["antipatterns"].values())
    gate_ok = all((
        gate["R2A1_GATE"] == "PASS_READY_FOR_R2A2_IMPLEMENTATION_CHARTER_COMPLETE",
        gate["N_PRIMARY_PAIRS"] == 39, gate["N_SECONDARY_EQUIVALENCE_PAIRS"] == 8,
        not gate["EXECUTION_PERFORMED"], not gate["CATALOG_V2_ACTIONS_EXECUTED"],
        not gate["SAT_SETS_RESCORED"], not gate["OBSERVATIONS_MATERIALIZED_ON_CORPUS"],
        not gate["QUERY_EQUIVALENCE_MERGED"], not gate["R2A2_AUTHORIZED_BY_THIS_RESULT"],
        not gate["R23_AUTHORIZED_BY_THIS_RESULT"], not gate["R30_AUTHORIZED_BY_THIS_RESULT"],
        success["SUCCESS_CRITERION"] == "SUCCESS-A",
    ))
    forbidden_execution_files = [
        "action_observations.jsonl", "materialized_observations.jsonl", "sat_rescore.json",
        "per_pair_actionability.jsonl", "catalog_v2_execution.json",
    ]
    no_execution_artifacts = not any((result / name).exists() for name in forbidden_execution_files)

    checks = {
        "pins_match": pin_ok,
        "primary_exact_set_and_copied_fields": primary_ok,
        "secondary_exact_set": secondary_ok,
        "secondary_no_merge_no_credit_fences": secondary_fences_ok,
        "candidate_preserving_action_schema": action_schema_ok,
        "observation_canonicalization_schema": observation_schema_ok,
        "partition_schema": partition_ok,
        "numeric_frozen_costs": costs_ok,
        "truth_blind_generation": truth_blind_ok,
        "union_histogram_control_only": control_ok,
        "r21_contrast_named_offenders": contrast_ok,
        "future_predicates_unevaluated": recovery_ok,
        "claim_ledger_immutable": ledger_ok,
        "all_execution_and_authorization_fences_false": fence_ok,
        "freeze_hashes_match": freeze_ok,
        "antipattern_lint": lint_ok,
        "gate_non_authorizing": gate_ok,
        "no_execution_artifacts": no_execution_artifacts,
    }
    report = {
        "schema_version": "vesta.r2a1.independent-auditor-report.v0.1",
        "issuer_module_imported": False,
        "evaluator_or_ground_truth_read": False,
        "pins_matched": pins_matched,
        "pins_expected": pins_expected,
        "primary_pair_count": len(primary_rows),
        "secondary_pair_count": len(secondary_rows),
        "checks": checks,
        "status": "PASS" if all(checks.values()) else "FAIL",
    }
    write_json(Path(args.output), report)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
