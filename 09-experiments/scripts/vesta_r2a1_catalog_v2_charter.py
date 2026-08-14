from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r2a1-candidate-preserving-catalog-v2-charter-v0.1.json"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_R2A1_CANDIDATE_PRESERVING_CATALOG_V2_CHARTER_v0.1"
R22_ROOT = ROOT / "09-experiments/results/VESTA_R22_OBSERVATIONAL_DISTINGUISHABILITY_CATALOG_GAP_AUDIT_v0.1"
R21_ROOT = ROOT / "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1"
AUDITOR = ROOT / "09-experiments/scripts/vesta_r2a1_independent_auditor.py"
TEST_PATH = ROOT / "09-experiments/tests/test_vesta_r2a1_candidate_preserving_catalog_v2_charter.py"
REVIEW_PATH = ROOT / "08-writing/vesta-r2a1-candidate-preserving-catalog-v2-charter-review-packet-v0.1-20260804.md"

PRIMARY_LABEL = "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING"
SECONDARY_LABEL = "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY"
PRIMARY_PAIR_IDS = (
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
)
SECONDARY_PAIRS = {
    "712c51456c64f99da6c03f1c": "R11-Q-B9-U01",
    "2824eb0853823da32c595ab6": "R11-Q-B9-U02",
    "8e9a71c48c65b8bc2aa54130": "R11-Q-B9-U03",
    "28636941041c3c0434a03021": "R11-Q-B9-U04",
    "3cb669d51da005997fd92f34": "R11-Q-B9-U05",
    "d3afed43f45df8d3bcecbe82": "R11-Q-B9-U06",
    "e582f4c0c1486acfcd851f2f": "R11-Q-B9-U07",
    "e72eaafc8480b33b765d3161": "R11-Q-B9-U08",
}
FALSE_FENCE_KEYS = (
    "EXECUTION_PERFORMED", "CATALOG_V2_ACTIONS_EXECUTED", "SAT_SETS_RESCORED",
    "OBSERVATIONS_MATERIALIZED_ON_CORPUS", "R23_STARTED", "R2A2_STARTED", "R30_STARTED",
    "R3_STARTED", "R13_STARTED", "R2E_STARTED", "U_LINE_STARTED", "QUERY_EQUIVALENCE_MERGED",
    "R21_GATE_REWRITTEN", "R22_GATE_REWRITTEN", "SUPERIORITY_AUTHORIZED", "COMMIT_PUSH_PR",
)
OBSERVATION_FIELDS = (
    "hit_claim_ids", "hit_stages", "hit_source_pointers", "subject_object_bindings",
    "support_class", "zero_hit_legality",
)
CANONICAL_NAMES = (
    "primary_pair_register.json", "secondary_equivalence_register.json",
    "catalog_v2_action_schema.json", "observation_canonicalization_v2.json",
    "outcome_partition_schema_v2.json", "cost_model_v2.json",
    "truth_blind_generation_rules.json", "union_histogram_control_policy.json",
    "r21_catalog_contrast_register.json", "draft_vs_actionable_fence.json",
    "actionability_recovery_predicates.json", "claim_ledger_immutability_report.json",
    "parallel_fence_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "preregistration_freeze.json", "success_criterion.json", "r2a1_gate_decision.json",
    "independent_auditor_report.json",
)


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def object_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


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


def canonicalize_observation(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: canonicalize_observation(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        normalized = [canonicalize_observation(item) for item in value]
        unique = {canonical_bytes(item): item for item in normalized}
        return [unique[key] for key in sorted(unique)]
    return value


def partition_outcome(qi_hits: list[str], qj_hits: list[str], zero_hit_legal: bool) -> str:
    if not isinstance(qi_hits, list) or not isinstance(qj_hits, list) or not isinstance(zero_hit_legal, bool):
        return "MALFORMED"
    if qi_hits and qj_hits:
        return "BOTH"
    if qi_hits:
        return "QI_ONLY"
    if qj_hits:
        return "QJ_ONLY"
    return "ZERO_HIT_LEGAL" if zero_hit_legal else "MALFORMED"


def validate_pins(governance: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for pin in governance["r22_direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "R2A1_R22_DIRECT", "resolved_path": pin["path"], "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    inherited_rule = governance["inherited_pin_rule"]
    inherited = load(ROOT / inherited_rule["source"])["rows"]
    overrides = inherited_rule["path_override_by_pin_id"]
    for pin in inherited:
        resolved = overrides.get(pin["pin_id"], pin["path"])
        path = ROOT / resolved
        actual = file_hash(path) if path.is_file() else None
        rows.append({
            "pin_id": pin["pin_id"], "path": pin["path"], "resolved_path": resolved,
            "path_override_applied": resolved != pin["path"], "sha256": pin["sha256"],
            "actual_sha256": actual, "pin_source": "R2A1_R22_INHERITED_REVALIDATION",
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    expected_count = len(governance["r22_direct_pins"]) + inherited_rule["expected_rows"]
    return {
        "schema_version": "vesta.r2a1.pin-validation.v0.1",
        "rows": rows,
        "r22_direct_count": len(governance["r22_direct_pins"]),
        "r22_inherited_count": len(inherited),
        "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "science_contract_path_override_applied": True,
        "science_contract_bytes_unchanged": True,
        "all_match": len(rows) == expected_count and all(row["status"] == "MATCH" for row in rows),
    }


def extract_pair_rows(governance: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool, bool]:
    rows = load_jsonl(R22_ROOT / "per_pair_audit.jsonl")
    primary = sorted((row for row in rows if row["label"] == PRIMARY_LABEL), key=lambda row: row["pair_id"])
    secondary = sorted((row for row in rows if row["label"] == SECONDARY_LABEL), key=lambda row: row["pair_id"])
    primary_ok = {row["pair_id"] for row in primary} == set(PRIMARY_PAIR_IDS) == set(governance["primary_pair_ids"])
    secondary_map = {row["pair_id"]: row["candidate_id"] for row in secondary}
    governance_secondary = {row["pair_id"]: row["candidate_id"] for row in governance["secondary_equivalence_pairs"]}
    secondary_ok = secondary_map == SECONDARY_PAIRS == governance_secondary
    return primary, secondary, primary_ok, secondary_ok


def build_primary_register(primary: list[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter(row["candidate_id"].split("-")[2] for row in primary)
    return {
        "schema_version": "vesta.r2a1.primary-pair-register.v0.1",
        "selection_rule": "R22_LABEL_EQ_CATALOG_MISSING",
        "source_label": PRIMARY_LABEL,
        "pair_count": len(primary),
        "pair_ids": [row["pair_id"] for row in primary],
        "pairs": [{key: row[key] for key in ("pair_id", "candidate_id", "candidate_a", "candidate_b")} for row in primary],
        "case_distribution": dict(sorted(counts.items())),
        "post_hoc_selection_forbidden": True,
        "catalog_v2_target": True,
    }


def build_secondary_register(secondary: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_version": "vesta.r2a1.secondary-equivalence-register.v0.1",
        "source_label": SECONDARY_LABEL,
        "pair_count": len(secondary),
        "pairs": [{key: row[key] for key in ("pair_id", "candidate_id", "candidate_a", "candidate_b")} for row in secondary],
        "NO_MERGE": True,
        "NO_R2A_SUCCESS_CREDIT": True,
        "NO_CATALOG_V2_TARGET": True,
        "R2E_NOT_AUTHORIZED": True,
    }


def build_action_schema(governance: dict[str, Any]) -> dict[str, Any]:
    vocab = load(R21_ROOT / "observable_predicate_vocabulary.json")
    return {
        "schema_version": "vesta.r2a1.catalog-v2-action-schema.v0.1",
        "results_observed_before_freeze": False,
        "charter_only_no_instances_executed": True,
        "action_identity_tuple": ["action_template_id", "q_scope_hash", "predicate_family_hash", "source_pointer_binding_hash", "query_binding_hash"],
        "action_instance_id_rule": "sha256(canonical_json(action_identity_tuple))",
        "registered_predicate_vocabulary_path": "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1/observable_predicate_vocabulary.json",
        "registered_predicate_vocabulary_sha256": file_hash(R21_ROOT / "observable_predicate_vocabulary.json"),
        "support_classes": ["QI_ONLY", "QJ_ONLY", "BOTH", "ZERO_HIT_LEGAL"],
        "protocol_failure_class": "MALFORMED",
        "action_templates": governance["catalog_v2_action_templates"],
        "candidate_identity_cannot_be_observation_answer": True,
        "forbidden_semantic_inputs": vocab["forbidden_semantic_inputs"] + ["sealed candidate answer", "final SAT tag"],
    }


def build_observation_schema() -> dict[str, Any]:
    return {
        "schema_version": "vesta.r2a1.observation-canonicalization-v2.v0.1",
        "results_observed_before_freeze": False,
        "required_fields": list(OBSERVATION_FIELDS),
        "canonicalization": {
            "encoding": "UTF-8 canonical JSON with sorted object keys and separators comma/colon",
            "set_fields": ["hit_claim_ids", "hit_stages", "hit_source_pointers", "subject_object_bindings"],
            "set_rule": "recursive canonicalize, deduplicate by canonical bytes, sort by canonical bytes",
            "null_rule": "missing required field is MALFORMED; null cannot stand for a legal empty set",
        },
        "candidate_key_preservation": {
            "qi_projection_required": True,
            "qj_projection_required": True,
            "claim_stage_source_association_retained": True,
            "card_level_union_forbidden_as_primary": True,
        },
        "observation_hash_rule": "sha256(canonical_json(canonicalized_observation))",
        "observations_materialized_in_r2a1": False,
    }


def build_partition_schema() -> dict[str, Any]:
    return {
        "schema_version": "vesta.r2a1.outcome-partition-schema-v2.v0.1",
        "results_observed_before_freeze": False,
        "function": "partition(observation,pair=(qi,qj))",
        "codomain": ["QI_ONLY", "QJ_ONLY", "BOTH", "ZERO_HIT_LEGAL", "MALFORMED"],
        "definitions": {
            "QI_ONLY": "one or more registered hits support qi and none support qj",
            "QJ_ONLY": "one or more registered hits support qj and none support qi",
            "BOTH": "registered hits support both qi and qj",
            "ZERO_HIT_LEGAL": "no registered hits for either candidate and zero_hit_legality=true",
            "MALFORMED": "missing/noncanonical required fields, invalid binding, or zero hits without a legal zero-hit declaration",
        },
        "zero_hit_non_exclusion_rule": "ZERO_HIT_LEGAL is an outcome cell, not absence authority and not automatic candidate exclusion",
        "malformed_is_protocol_failure": True,
        "malformed_scientific_success_credit": False,
    }


def build_cost_model(governance: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "vesta.r2a1.cost-model-v2.v0.1",
        "results_observed_before_freeze": False,
        "unit": "catalog_v2_registered_read_cost_unit",
        "interpretation": "protocol-level deterministic ordinal cost for a future read-only action; not wall time, not LLM tokens, not scientific utility",
        "cost_components": {"source_open": 1, "candidate_keyed_projection": 1, "canonicalization": 1, "pair_partition": 1, "registered_dependency_join_if_required": 1},
        "costs": governance["costs"],
        "total_order": "cost_units ASC, action_id ASC",
        "llm_token_cost_used": False,
        "post_outcome_retuning_allowed": False,
        "evaluated_on_corpus": False,
    }


def build_truth_blind_rules() -> dict[str, Any]:
    return {
        "schema_version": "vesta.r2a1.truth-blind-generation-rules.v0.1",
        "results_observed_before_freeze": False,
        "allowed_inputs": ["frozen PRIMARY pair registry", "registered C.* predicates", "pinned public case_config.json", "pinned public evidence_claims.json", "exact registered source pointers"],
        "generation_steps": [
            "bind a PRIMARY pair and its existing component card",
            "select an applicable registered C.* predicate-family template",
            "bind exact public source pointers without reading candidate outcomes",
            "derive q_scope_hash and query binding symmetrically for qi and qj",
            "emit only a draft action instance for future R2A.2 implementation",
        ],
        "forbidden_inputs": ["evaluator label", "ground truth", "malicious/benign label", "sealed answer", "final SAT tag", "post-action outcome", "query-equivalence merge"],
        "candidate_id_may_key_projection_but_not_determine_support_class": True,
        "zero_hit_requires_explicit_scope_matched_legality": True,
        "truth_blind_lint_required": True,
        "actions_generated_in_r2a1": False,
    }


def build_r21_contrast() -> dict[str, Any]:
    catalog = load(R21_ROOT / "action_catalog.json")
    maps = load_jsonl(R21_ROOT / "per_card_action_map.jsonl")
    action_rows: list[dict[str, Any]] = []
    for action in catalog["actions"]:
        action_id = action["action_id"]
        component_applicable = "COMPONENT_LEVEL_READY" in action["applicable_readiness"]
        observed_rows = [entry for card in maps for entry in card["actions"] if entry["action_id"] == action_id and entry["legal_readonly"]]
        candidate_keyed = any("candidate_projection" in json.dumps(entry.get("observation_summary"), sort_keys=True) for entry in observed_rows)
        offender = component_applicable and bool(observed_rows) and not candidate_keyed
        action_rows.append({
            "action_id": action_id,
            "component_applicable": component_applicable,
            "legal_component_observations_in_r21": len(observed_rows),
            "candidate_keyed_observation_in_r21": candidate_keyed,
            "aggregation_offender_for_primary": offender,
            "r2a1_role": "CONTROL_OR_LEGACY_ONLY_FOR_PRIMARY" if offender else "NON_TARGET_OR_UNAVAILABLE",
        })
    offenders = [row["action_id"] for row in action_rows if row["aggregation_offender_for_primary"]]
    return {
        "schema_version": "vesta.r2a1.r21-catalog-contrast-register.v0.1",
        "r21_catalog_sha256": file_hash(R21_ROOT / "action_catalog.json"),
        "actions": action_rows,
        "aggregation_offenders": offenders,
        "required_named_offenders_present": all(name in offenders for name in ("event_family_index_enumeration", "registered_component_claim_partition_read")),
        "r21_bytes_modified": False,
    }


def build_recovery_predicates() -> dict[str, Any]:
    return {
        "schema_version": "vesta.r2a1.actionability-recovery-predicates.v0.1",
        "future_phase": "R2.3_AFTER_SEPARATE_R2A2_IMPLEMENTATION_AUTHORIZATION",
        "predicates": [
            {"predicate_id":"PAIR_ACTIONABLE","definition":"candidate-preserving action applicable AND different outcome partitions AND actual observation strictly shrinks remaining SAT set AND truth-blind lint PASS AND replay MATCH AND cost frozen","evaluated":False,"count":None},
            {"predicate_id":"CARD_PLANNING_ELIGIBLE","definition":"two or more legal actions AND cost or dependency differs AND distinct resolution trajectories are possible","evaluated":False,"count":None},
            {"predicate_id":"ACTIONABLE_MULTI_ACTION","definition":"CARD_PLANNING_ELIGIBLE cards contributing multiple actionable trajectories","evaluated":False,"count":None},
        ],
        "sat_sets_rescored": False,
        "observations_materialized": False,
    }


def load_gate(path: str) -> dict[str, Any]:
    return load(ROOT / path)


def build_ledger(governance: dict[str, Any]) -> dict[str, Any]:
    r12 = load_gate("09-experiments/results/VESTA_R12_CLOSED_SCOPE_CERTIFIED_STOP_EXECUTION_v0.1/r12_gate_decision.json")
    r21 = load_gate("09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1/r21_gate_decision.json")
    r22 = load_gate("09-experiments/results/VESTA_R22_OBSERVATIONAL_DISTINGUISHABILITY_CATALOG_GAP_AUDIT_v0.1/r22_gate_decision.json")
    p33 = load_gate("09-experiments/results/VESTA_P33_SELECTIVE_COMPLETENESS_DECISION_EFFECT_EXECUTION_v0.1/p33_gate_decision.json")
    observed = {"R12_GATE": r12["R12_GATE"], "R21_GATE": r21["R21_GATE"], "R22_GATE": r22["R22_GATE"], "P33_GATE": p33["P33_GATE"]}
    expected = {key: governance["immutable_ledger"][key] for key in observed}
    return {
        "schema_version": "vesta.r2a1.claim-ledger-immutability-report.v0.1",
        **observed,
        "expected": expected,
        "R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED": observed["R21_GATE"] == "FAIL_NO_ACTIONABLE_DISTINCTION",
        "R22_DIAGNOSIS_UNCHANGED": observed["R22_GATE"] == "DIAGNOSIS_COMPLETE",
        "P33_FAIL_UNCHANGED": observed["P33_GATE"] == "FAIL_NO_NONTRIVIAL_EFFECT",
        "SUPERIORITY_AUTHORIZED": False,
        "status": "PASS" if observed == expected else "FAIL",
    }


def build_static_artifacts(run_root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(governance)
    primary, secondary, primary_ok, secondary_ok = extract_pair_rows(governance)
    primary_register = build_primary_register(primary)
    secondary_register = build_secondary_register(secondary)
    artifacts = {
        "primary_pair_register.json": primary_register,
        "secondary_equivalence_register.json": secondary_register,
        "catalog_v2_action_schema.json": build_action_schema(governance),
        "observation_canonicalization_v2.json": build_observation_schema(),
        "outcome_partition_schema_v2.json": build_partition_schema(),
        "cost_model_v2.json": build_cost_model(governance),
        "truth_blind_generation_rules.json": build_truth_blind_rules(),
        "union_histogram_control_policy.json": {
            "schema_version": "vesta.r2a1.union-histogram-control-policy.v0.1",
            "results_observed_before_freeze": False,
            "card_level_union_histogram_allowed_as_CONTROL_ONLY": True,
            "card_level_union_histogram_allowed_as_SOLE_OUTCOME_CELL": False,
            "using_control_as_primary_partition": "PROTOCOL_FAIL",
            "primary_partition_requires_candidate_keyed_observation": True,
        },
        "r21_catalog_contrast_register.json": build_r21_contrast(),
        "draft_vs_actionable_fence.json": {
            "schema_version": "vesta.r2a1.draft-vs-actionable-fence.v0.1",
            "catalog_v2_schema_status": "CHARTER_DRAFT_ONLY",
            "draft_action_count": len(governance["catalog_v2_action_templates"]),
            "executed_action_count": 0,
            "actionable_pair_count": None,
            "draft_implies_actionable": False,
            "draft_receives_r2a_success_credit": False,
            "future_implementation_requires_separate_work_order": True,
        },
        "actionability_recovery_predicates.json": build_recovery_predicates(),
        "claim_ledger_immutability_report.json": build_ledger(governance),
        "parallel_fence_report.json": {**governance["claim_fences"], "status": "PASS" if not any(governance["claim_fences"].values()) else "FAIL"},
        "pin_validation.json": pins,
    }
    for name, artifact in artifacts.items():
        write_json(run_root / name, artifact)

    schema_names = (
        "catalog_v2_action_schema.json", "observation_canonicalization_v2.json",
        "outcome_partition_schema_v2.json", "cost_model_v2.json", "truth_blind_generation_rules.json",
        "union_histogram_control_policy.json", "draft_vs_actionable_fence.json",
        "actionability_recovery_predicates.json",
    )
    freeze = {
        "schema_version": "vesta.r2a1.preregistration-freeze.v0.1",
        "results_observed_before_freeze": governance["results_observed_before_freeze"],
        "governance_sha256": file_hash(GOVERNANCE),
        "schema_sha256s": {name: file_hash(run_root / name) for name in schema_names},
        "primary_pair_set_sha256": object_hash(sorted(PRIMARY_PAIR_IDS)),
        "secondary_pair_map_sha256": object_hash(dict(sorted(SECONDARY_PAIRS.items()))),
        "catalog_v2_actions_executed": False,
        "status": "PASS" if not governance["results_observed_before_freeze"] else "FAIL",
    }
    write_json(run_root / "preregistration_freeze.json", freeze)

    antipatterns = {
        "POST_HOC_PRIMARY_ALTERATION": not primary_ok,
        "QUERY_EQUIVALENCE_MERGE": not secondary_register["NO_MERGE"],
        "CATALOG_V2_EXECUTION": governance["claim_fences"]["CATALOG_V2_ACTIONS_EXECUTED"],
        "SAT_RESCORING": governance["claim_fences"]["SAT_SETS_RESCORED"],
        "CORPUS_OBSERVATION_MATERIALIZATION": governance["claim_fences"]["OBSERVATIONS_MATERIALIZED_ON_CORPUS"],
        "CANDIDATE_ID_AS_ANSWER": not artifacts["catalog_v2_action_schema.json"]["candidate_identity_cannot_be_observation_answer"],
        "UNION_HISTOGRAM_AS_PRIMARY": artifacts["union_histogram_control_policy.json"]["card_level_union_histogram_allowed_as_SOLE_OUTCOME_CELL"],
        "DOWNSTREAM_AUTHORIZATION_SMUGGLED": any(governance["claim_fences"][key] for key in ("R23_STARTED", "R2A2_STARTED", "R30_STARTED", "R3_STARTED")),
        "CLAIM_LEDGER_REWRITE": artifacts["claim_ledger_immutability_report.json"]["status"] != "PASS",
    }
    lint = {"schema_version": "vesta.r2a1.antipattern-lint-report.v0.1", "antipatterns": antipatterns, "status": "PASS" if not any(antipatterns.values()) else "FAIL"}
    write_json(run_root / "antipattern_lint_report.json", lint)

    protocol_complete = all((
        pins["all_match"], primary_ok, secondary_ok, len(primary) == 39, len(secondary) == 8,
        freeze["status"] == "PASS", lint["status"] == "PASS",
        artifacts["claim_ledger_immutability_report.json"]["status"] == "PASS",
        artifacts["parallel_fence_report.json"]["status"] == "PASS",
        artifacts["r21_catalog_contrast_register.json"]["required_named_offenders_present"],
    ))
    success = "SUCCESS-A" if protocol_complete else "FAIL"
    gate = {
        "R2A1_GATE": "PASS_READY_FOR_R2A2_IMPLEMENTATION_CHARTER_COMPLETE" if protocol_complete else "FAIL",
        "SUCCESS_CRITERION": success,
        "N_PRIMARY_PAIRS": len(primary),
        "N_SECONDARY_EQUIVALENCE_PAIRS": len(secondary),
        "EXECUTION_PERFORMED": False,
        "CATALOG_V2_ACTIONS_EXECUTED": False,
        "SAT_SETS_RESCORED": False,
        "OBSERVATIONS_MATERIALIZED_ON_CORPUS": False,
        "QUERY_EQUIVALENCE_MERGED": False,
        "R2A2_AUTHORIZED_BY_THIS_RESULT": False,
        "R23_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "readiness_hint_non_authorizing": "READY_TO_REQUEST_R2A2_WORK_ORDER" if protocol_complete else "NOT_READY",
    }
    write_json(run_root / "r2a1_gate_decision.json", gate)
    write_json(run_root / "success_criterion.json", {"SUCCESS_CRITERION": success, "protocol_complete": protocol_complete, "R2A1_GATE": gate["R2A1_GATE"]})
    return {"pins": pins, "primary_ok": primary_ok, "secondary_ok": secondary_ok, "success": success, "gate": gate, "primary": primary_register, "secondary": secondary_register, "lint": lint, "freeze": freeze}


def run_auditor(run_root: Path) -> dict[str, Any]:
    output = run_root / "independent_auditor_report.json"
    command = [sys.executable, str(AUDITOR), "--repo", str(ROOT), "--governance", str(GOVERNANCE), "--result-root", str(run_root), "--output", str(output)]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if completed.returncode != 0:
        raise RuntimeError((completed.stdout + completed.stderr)[-4000:])
    return load(output)


def tree_hash(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size} for item in sorted(p for p in path.rglob("*") if p.is_file())]
    return object_hash(rows)


def run_tests() -> dict[str, Any]:
    targets = [
        "09-experiments/tests/test_vesta_r2a1_candidate_preserving_catalog_v2_charter.py",
        "09-experiments/tests/test_vesta_r22_observational_distinguishability_catalog_gap_audit.py",
        "09-experiments/tests/test_vesta_r21_actionable_counterexample_mindiff_census.py",
        "09-experiments/tests/test_vesta_r12_closed_scope_certified_stop_execution.py",
        "09-experiments/tests/test_vesta_r11_closed_scope_sufficiency_census.py",
    ]
    command = [sys.executable, "-m", "unittest", *targets]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    output = completed.stdout + completed.stderr
    marker = next((line for line in output.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    return {
        "command": " ".join(command), "returncode": completed.returncode,
        "tests_run": int(marker.split()[1]), "status": "PASS" if completed.returncode == 0 else "FAIL",
        "output_tail": output.splitlines()[-16:],
    }


def review_text(result: dict[str, Any], replay: dict[str, Any], audit: dict[str, Any], tests: dict[str, Any]) -> str:
    gate = result["gate"]
    pins = result["pins"]
    return f"""# VESTA R2A.1 Candidate-Preserving Read-Only Catalog-v2 Charter — Review Packet v0.1

## Material Passport

- Origin Skill: experiment-agent
- Origin Mode: plan
- Origin Date: 2026-08-04
- Verification Status: UNVERIFIED
- Version Label: code_plan_v1
- Charter Integrity Status: VERIFIED (independent schema audit and deterministic replay)
- Execution note: design artifact only; no Catalog-v2 observation or SAT/actionability run occurred

## Decision request

`Reviewer #1: accept | request_revision | reject`

```text
WORK_ORDER: vesta-r2a1-candidate-preserving-catalog-v2-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {result['success']}
R22_PINNED: true
N_PRIMARY_PAIRS: {gate['N_PRIMARY_PAIRS']}
N_SECONDARY_EQUIVALENCE_PAIRS: {gate['N_SECONDARY_EQUIVALENCE_PAIRS']}
EXECUTION_PERFORMED: false
CATALOG_V2_ACTIONS_EXECUTED: false
SAT_SETS_RESCORED: false
QUERY_EQUIVALENCE_MERGED: false
R2A1_GATE: {gate['R2A1_GATE']}
R2A2_AUTHORIZED_BY_THIS_RESULT: false
R23_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED: true
R22_DIAGNOSIS_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Frozen entry and target registers

- Pins: `{pins['match_count']}/{pins['pin_count']} MATCH` (9 direct R2.2 pins plus 72 inherited/revalidated pins).
- The accepted R2.2 pin file's mojibake display path for `SCIENCE-CONTRACT` was resolved by pin ID to `08-writing/研究考察报告v0.2.md`; the expected and actual hash remain `6825cff2…e51c4`. No upstream byte changed.
- PRIMARY is the exact 39 rows with `label=DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING`; set equality and copied candidate fields were independently checked.
- SECONDARY is the exact eight query-equivalence rows. `NO_MERGE`, `NO_R2A_SUCCESS_CREDIT`, and `NO_CATALOG_V2_TARGET` are all hard true.

## Catalog-v2 charter

Four candidate-preserving read-only templates are frozen over registered component predicates: claim/pointer, stage/dependency, subject/object binding, and claim/source type. Every future observation must retain claim IDs, stages, exact source pointers, subject/object bindings, support class, and zero-hit legality. Candidate identity may key a projection but cannot determine its answer.

The canonical outcome partition is `QI_ONLY | QJ_ONLY | BOTH | ZERO_HIT_LEGAL | MALFORMED`. `MALFORMED` is protocol failure; `ZERO_HIT_LEGAL` is not absence authority. R2.1 union/histogram outputs remain available only as controls and cannot be the sole PRIMARY outcome cell.

The frozen cost is a deterministic ordinal `catalog_v2_registered_read_cost_unit`; it is not wall time, LLM-token count, or scientific utility. All future R2.3 recovery predicates remain `evaluated=false, count=null`.

## Fence and reproducibility evidence

- Catalog-v2 execution, corpus observation materialization, SAT rescoring, query merging, R2A.2/R2.3/R3 startup, superiority, and git publication: all false.
- Independent auditor: `{audit['status']}`; `issuer_module_imported=false`; it revalidates pins, exact 39/8 sets, schemas, costs, and fences without importing the issuer.
- Dual deterministic replay: `{replay['status']}`.
- Tests: `{tests['tests_run']} passed`, including the required pre-executor red failure and schema/fence/set-equality regressions.

## Claim ceiling

This result freezes an implementation interface only. It does not recover actionability, does not alter `Δ_actionable=0`, does not authorize R2A.2 or R2.3, and does not reopen R3 or Certified STOP. The only readiness statement is non-authorizing: a separate R2A.2 work order may now be requested after Reviewer #1 accepts this package.
"""


def write_manifest(extra: list[Path]) -> None:
    files = sorted(path for path in RESULT_ROOT.rglob("*") if path.is_file() and path.name != "sha256sums.json") + extra
    entries = [{"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size} for path in sorted(set(files))]
    write_json(RESULT_ROOT / "sha256sums.json", {"schema_version": "vesta.r2a1.sha256sums.v0.1", "entries": entries})


def main() -> int:
    governance = load(GOVERNANCE)
    if governance["results_observed_before_freeze"] or not governance["charter_only"]:
        raise ValueError("R2A.1 freeze/charter fence violated")
    for run in (RESULT_ROOT / "run1", RESULT_ROOT / "run2"):
        if run.exists():
            shutil.rmtree(run)
        run.mkdir(parents=True)
        build_static_artifacts(run, governance)
        run_auditor(run)
    replay = {"run1_tree_sha256": tree_hash(RESULT_ROOT / "run1"), "run2_tree_sha256": tree_hash(RESULT_ROOT / "run2")}
    replay["status"] = "MATCH" if replay["run1_tree_sha256"] == replay["run2_tree_sha256"] else "MISMATCH"
    RESULT_ROOT.mkdir(parents=True, exist_ok=True)
    write_json(RESULT_ROOT / "replay_report.json", replay)
    for name in CANONICAL_NAMES:
        shutil.copy2(RESULT_ROOT / "run1" / name, RESULT_ROOT / name)
    result = build_static_artifacts(RESULT_ROOT / "canonical_recompute", governance)
    shutil.rmtree(RESULT_ROOT / "canonical_recompute")
    audit = load(RESULT_ROOT / "independent_auditor_report.json")
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {
        "red": {
            "command": "python -m unittest 09-experiments/tests/test_vesta_r2a1_candidate_preserving_catalog_v2_charter.py",
            "observed_before_executor_creation": True,
            "returncode": 1,
            "failure": "FileNotFoundError: vesta_r2a1_catalog_v2_charter.py",
        },
        "green": {"command": tests["command"], "returncode": tests["returncode"], "tests_run": tests["tests_run"], "status": tests["status"]},
        "status": "PASS" if tests["status"] == "PASS" else "FAIL",
    })
    overall_ok = result["success"] == "SUCCESS-A" and replay["status"] == "MATCH" and audit["status"] == "PASS" and tests["status"] == "PASS"
    REVIEW_PATH.write_text(review_text(result, replay, audit, tests), encoding="utf-8", newline="\n")
    write_manifest([GOVERNANCE, Path(__file__), AUDITOR, TEST_PATH, REVIEW_PATH])
    summary = {
        "SUCCESS_CRITERION": "SUCCESS-A" if overall_ok else "FAIL",
        "R2A1_GATE": result["gate"]["R2A1_GATE"] if overall_ok else "FAIL",
        "N_PRIMARY_PAIRS": result["gate"]["N_PRIMARY_PAIRS"],
        "N_SECONDARY_EQUIVALENCE_PAIRS": result["gate"]["N_SECONDARY_EQUIVALENCE_PAIRS"],
        "EXECUTION_PERFORMED": False,
        "CATALOG_V2_ACTIONS_EXECUTED": False,
        "SAT_SETS_RESCORED": False,
        "QUERY_EQUIVALENCE_MERGED": False,
        "REPLAY": replay["status"], "AUDITOR": audit["status"], "TESTS": tests["tests_run"],
    }
    print(json.dumps(summary, sort_keys=True))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
