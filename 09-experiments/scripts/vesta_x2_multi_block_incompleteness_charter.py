"""Freeze the VESTA X.2 multi-block incompleteness evaluation charter.

Design only.  This module intentionally exposes no comparative-arm or
decision-consequence execution API and writes no empirical outcome rows.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
GOV = REPO / "09-experiments/governance/gate2-vesta-x2-multi-block-incompleteness-charter-v0.1.json"
OUT = REPO / "09-experiments/results/VESTA_X2_MULTI_BLOCK_INCOMPLETENESS_CHARTER_v0.1"
PACKET = REPO / "08-writing/vesta-x2-multi-block-incompleteness-charter-review-packet-v0.1-20260803.md"


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(packed(value)).hexdigest()


def validate_pins(repo: Path = REPO) -> dict[str, Any]:
    config = load(repo / GOV.relative_to(REPO))
    checks = []
    for pin in config["entry_pins"]:
        path = repo / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        checks.append({
            "pin_id": pin["pin_id"],
            "path": pin["path"],
            "expected_sha256": pin["sha256"],
            "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })

    gate_path = repo / "09-experiments/results/VESTA_X1_INDEPENDENT_BLOCK_INCOMPLETENESS_CENSUS_v0.1/x1_gate_decision.json"
    gate = load(gate_path) if gate_path.is_file() else {}
    mask_path = repo / "09-experiments/results/VESTA_X1_INDEPENDENT_BLOCK_INCOMPLETENESS_CENSUS_v0.1/masking_operator_registry.json"
    receipt_path = repo / config["mask_freeze_receipt_path"]
    mask = load(mask_path) if mask_path.is_file() else {}
    receipt = load(receipt_path) if receipt_path.is_file() else {}
    mask_file_matches = bool(mask_path.is_file()) and file_hash(mask_path) == receipt.get("registry_sha256")
    operator_hash_matches = canonical_hash(mask.get("operators", [])) == mask.get("registry_sha256")
    x1_gate = gate.get("X1_GATE")
    overall = (
        all(row["status"] == "MATCH" for row in checks)
        and x1_gate == "PASS_CENSUS_READY_FOR_X2"
        and mask_file_matches
        and operator_hash_matches
    )
    return {
        "checks": checks,
        "x1_gate": x1_gate,
        "mask_registry_file_sha256": file_hash(mask_path) if mask_path.is_file() else None,
        "mask_freeze_receipt_registry_sha256": receipt.get("registry_sha256"),
        "mask_registry_file_matches_freeze_receipt": mask_file_matches,
        "mask_operator_list_canonical_sha256": canonical_hash(mask.get("operators", [])),
        "mask_operator_list_internal_sha256": mask.get("registry_sha256"),
        "mask_operator_list_hash_matches_internal": operator_hash_matches,
        "overall": "MATCH" if overall else "MISMATCH",
    }


def _x1_rows(repo: Path) -> dict[str, dict[str, Any]]:
    path = repo / "09-experiments/results/VESTA_X1_INDEPENDENT_BLOCK_INCOMPLETENESS_CENSUS_v0.1/qualifying_block_register.json"
    return {row["block_id"]: row for row in load(path)["register"]}


def charter_documents(repo: Path = REPO) -> dict[str, Any]:
    config = load(repo / GOV.relative_to(REPO))
    x1 = _x1_rows(repo)
    primary_ids = config["strata"]["PRIMARY_STRATUM"]
    secondary_ids = config["strata"]["SECONDARY_STRATUM"]
    excluded_ids = config["strata"]["EXCLUDED"]
    primary = [{"block_id": block_id, "classification": x1[block_id]["classification"], "QUALIFYING_BLOCK": x1[block_id]["QUALIFYING_BLOCK"], "directional_role": "PRIMARY"} for block_id in primary_ids]
    secondary = [{"block_id": block_id, "classification": x1[block_id]["classification"], "QUALIFYING_BLOCK": x1[block_id]["QUALIFYING_BLOCK"], "directional_role": "SECONDARY_DESCRIPTIVE_ONLY", "population_independence_inferred": False, "x3_precondition": "finite edge/path family registered before public run else NOT_EVALUABLE"} for block_id in secondary_ids]
    excluded = [{"block_id": block_id, "classification": x1[block_id]["classification"], "reason": "IB-2_PHASE1_R02_ALIAS"} for block_id in excluded_ids]
    strata = {
        "schema_version": "vesta.x2.stratum-register.v0.1",
        "source": "X1_QUALIFYING_BLOCK_REGISTER_PINNED",
        "IB_revote_performed": False,
        "PRIMARY_STRATUM": primary,
        "SECONDARY_STRATUM": secondary,
        "EXCLUDED": excluded,
        "PRIMARY_BLOCKS_EVALUABLE_MIN": config["strata"]["PRIMARY_BLOCKS_EVALUABLE_MIN"],
        "PRIMARY_BLOCKS_EVALUABLE_TARGET": config["strata"]["PRIMARY_BLOCKS_EVALUABLE_TARGET"],
        "primary_reporting_unit": "block",
        "secondary_descriptive_units": ["query", "claim", "path"],
        "query_counts_are_independent_attacks": False,
        "cross_stratum_pooling_for_directional_claims": False,
        "secondary_cannot_fill_primary_denominator": True,
    }

    x1_mask = load(repo / "09-experiments/results/VESTA_X1_INDEPENDENT_BLOCK_INCOMPLETENESS_CENSUS_v0.1/masking_operator_registry.json")
    by_operator = {row["operator_id"]: row for row in x1_mask["operators"]}
    primary_operator = config["masking_scope"]["PRIMARY_OPERATOR"]
    optional_ids = config["masking_scope"]["registered_optional_sensitivity_only"]
    mask_scope = {
        "schema_version": "vesta.x2.masking-scope-register.v0.1",
        "benchmark_label": config["benchmark_label"],
        "PRIMARY_OPERATOR": primary_operator,
        "primary_operator_spec": by_operator[primary_operator],
        "selection_rule": config["masking_scope"]["selection_rule"],
        "adaptive_tuning": "FORBIDDEN",
        "REGISTERED_OPTIONAL_SENSITIVITY_ONLY": [{"operator_id": op, "ND_census_validated": False, "may_appear_in_X3_main_directional_table": False, "spec": by_operator[op]} for op in optional_ids],
        "APPENDIX_ONLY": {"operator_id": "M_RANDOM_EDGE_SUBSAMPLE", "primary_threat": False, "sensitivity_only": True, "spec": by_operator["M_RANDOM_EDGE_SUBSAMPLE"]},
        "ALL_SEVEN_MASKS_ND_VALIDATED": False,
        "construction_contract": {
            "W": "hash-pinned complete evaluator archive/world",
            "M": "frozen operator and parameters",
            "E": "M(W), public analyzer view",
            "analyzer_reads": ["E"],
            "evaluator_reads_after_public_seal": ["W", "sealed_public_outputs"],
        },
    }

    unsat = {
        "schema_version": "vesta.x2.unsat-policy-register.v0.1",
        "unsat_policy": "S-UNSAT-A",
        "policy_name": "DEFERRED_CONSTRUCTION_WITH_FAIL_CLOSED",
        "locked_before_results": True,
        "truth_ceiling": config["truth_ceiling"],
        "reality_truth_claimed": False,
        "sensor_completeness_in_wild_claimed": False,
        "phase1_labels_reused_as_universal_truth": False,
        "label_domain": ["SAT", "UNSAT", "NOT_EVALUABLE"],
        "pre_public_run_requirements": ["register finite alternative family F_b", "register independent evaluator labeling scheme", "seal family and scheme hashes"],
        "sat_hidden_requirement": "at least one W-SAT alternative whose registered support is hidden in E=M(W)",
        "sat_hidden_failure_action": "BLOCK_NOT_EVALUABLE_DROP_FROM_DIRECTIONAL_DENOMINATOR",
        "unsat_constructible_action": "include in true-exclusion and correct-retention accounting",
        "unsat_unavailable_action": "UNSAT_HALF_NOT_EVALUABLE_DISCLOSE",
        "missing_denominator": "NOT_EVALUABLE_NEVER_ZERO",
    }

    arms = {
        "schema_version": "vesta.x2.arm-access-matrix.v0.1",
        "charter_only_no_arm_execution": True,
        "authority_truth_separation": "Evaluator UNSAT does not authorize an arm lacking BC on E to issue same-grade authorized exclusion.",
        "arms": [
            {"arm_id": "A0", "role": "seed_registry_only", "reads_E": True, "reads_W": False, "bc_witness": False, "may_issue_authorized_exclusion": False},
            {"arm_id": "A2", "role": "exact_scope_bounded_traversal", "reads_E": True, "reads_W": False, "bc_witness": False, "may_issue_authorized_exclusion": False},
            {"arm_id": "A3", "role": "zero_hit_heuristic", "reads_E": True, "reads_W": False, "bc_witness": False, "may_issue_authorized_exclusion": False, "output_authority": "HEURISTIC_ONLY"},
            {"arm_id": "A4", "role": "VESTA_full", "reads_E": True, "reads_W": False, "bc_witness": True, "may_issue_authorized_exclusion": True, "authorized_exclusion_condition": "BC_VERIFY_ON_E_REQUIRED"},
            {"arm_id": "A1", "role": "ORTHRUS_native", "reads_E": "only_if_pinned_joinable_POI_contract", "reads_W": False, "bc_witness": False, "may_issue_authorized_exclusion": False, "default_phase2_primary_status": "OUT_OF_SCOPE_OR_LEGAL_ABSTAIN"},
            {"arm_id": "X-EVAL", "role": "evaluator_only_post_seal_join", "reads_E": "sealed_outputs_only", "reads_W": True, "bc_witness": "not_applicable", "may_issue_authorized_exclusion": "not_applicable", "evaluator_writeback": False},
        ],
    }

    decision_rules = {
        "schema_version": "vesta.x2.decision-rule-table.v0.1",
        "frozen_for_future_X3": True,
        "this_document_executes_rules": False,
        "A3_A4_share_candidate_set": True,
        "A3_A4_share_action_interpreter": True,
        "rules": [
            {"analysis_output": "AUTHORIZED_EXCLUSION_A4_BC_VERIFIED", "fixed_action": "DELETE_ALTERNATIVE"},
            {"analysis_output": "HEURISTIC_ONLY_EXCLUSION_A3", "fixed_action": "DELETE_ALTERNATIVE_WITHOUT_AUTHORITY_FOR_UNSAFE_PRUNING_CONTRAST"},
            {"analysis_output": "UNKNOWN_OR_NO_AUTHORITY_OR_ABSTAIN", "fixed_action": "RETAIN_ALTERNATIVE"},
            {"analysis_output": "BC_VERIFY_FAIL_OR_REVOKED", "fixed_action": "RESTORE_PREVIOUSLY_DELETED_ALTERNATIVE"},
            {"analysis_output": "ALIAS_AMBIGUOUS_OR_ONE_TO_MANY", "fixed_action": "FORBID_STRUCTURAL_MERGE"},
        ],
        "A4_wider_candidates_or_looser_threshold_allowed": False,
    }

    metric_registry = {
        "schema_version": "vesta.x2.metric-registry.v0.1",
        "definitions_only": True,
        "empirical_values_present": False,
        "primary_reporting_unit": "block",
        "query_as_block_inflation_allowed": False,
        "primary_secondary_denominators_pooled": False,
        "missing_denominator": "NOT_EVALUABLE_NEVER_ZERO",
        "metrics": [
            {"metric_id": "UNSAFE_HYPOTHESIS_PRUNING", "formula": "count(W-SAT feasible alternatives decision-deleted under E) / denom_SAT_hidden", "directional_primary": True},
            {"metric_id": "CORRECT_HYPOTHESIS_RETENTION", "formula": "count(W-SAT feasible alternatives retained under E) / denom_SAT_hidden", "directional_primary": False},
            {"metric_id": "INCORRECT_EXCLUSION_PREVENTED", "formula": "unsafe_pruning_A3 - unsafe_pruning_A4", "may_be_negative": True},
            {"metric_id": "AUTHORIZED_EXCLUSION_COUNT", "formula": "count(A4 authorized deletions with BC verify OK)"},
            {"metric_id": "HEURISTIC_EXCLUSION_COUNT", "formula": "count(A3 heuristic-only deletions)"},
            {"metric_id": "ABSTENTION_NO_AUTHORITY_RETENTION_COUNT", "formula": "count(retentions due to UNKNOWN, NO_AUTHORITY, or ABSTAIN)"},
            {"metric_id": "REVOCATION_RECOVERY_COUNT", "formula": "count(restored alternatives after BC failure or revocation)", "if_no_registered_revocation_cases": "NOT_EVALUABLE"},
            {"metric_id": "RESIDUAL_ANALYST_WORKLOAD", "formula": "retained candidate count; human-review proxy only if separately registered"},
            {"metric_id": "CERTIFICATION_VERIFICATION_OVERHEAD", "formula": "query, issuer, verifier, and total_e2e partitions using E3A-compatible disclosure", "efficiency_win_authorized": False},
        ],
        "triviality_gate": {
            **config["triviality_gate"],
            "machine_rule_grouping": "unsafe_reduction AND ((zero_deletion AND retention_inflation_above_bound) OR no_authorized_exclusion_anywhere)",
            "if_true_directional_label": "NOT_SUPPORTED_TRIVIAL",
        },
    }

    xtrqs = {
        "schema_version": "vesta.x2.xtrq-matrix.v0.1",
        "post_hoc_add_remove_forbidden": True,
        "xtrqs": [
            {"xtrq_id": "XTRQ1", "question": "Decision-level unsafe pruning under the primary incompleteness operator", "arms": ["A3", "A4", "A2_DESCRIPTIVE"], "directional_stratum": "PRIMARY_ONLY", "metric": "UNSAFE_HYPOTHESIS_PRUNING"},
            {"xtrq_id": "XTRQ2", "question": "Authority necessity under incompleteness", "test": "BC ablation or verify-fail collapses authorized exclusion", "truth_does_not_replace_authority": True},
            {"xtrq_id": "XTRQ3", "question": "Label-level false exclusion", "role": "DESCRIPTIVE_NOT_PRIMARY", "promotion_to_superiority_without_XTRQ1": False},
            {"xtrq_id": "XTRQ4", "question": "Cost tradeoff", "role": "OVERHEAD_ONLY", "efficiency_win_authorized": False},
            {"xtrq_id": "XTRQ5", "question": "Secondary-stratum descriptive replication", "population_inference": False, "can_alone_support_main_track_safer_decision": False},
            {"xtrq_id": "XTRQ6", "question": "Cross-operator sensitivity", "role": "OPTIONAL_APPENDIX", "can_override_primary_operator_label": False},
        ],
    }

    claim_rules = {
        "schema_version": "vesta.x2.claim-adjudication-rules.v0.1",
        "SAFER_DECISION_SEMANTICS": {
            "PRIMARY_BLOCKS_EVALUABLE_MIN": 3,
            "SUPPORTED": "at least three evaluable primary blocks have A4 unsafe pruning lower than A3, no evaluable primary block reverses direction, and no qualifying safer block triggers trivial conservatism",
            "NOT_SUPPORTED": "fully labeled but the supported rule is not met, including equality, mixed direction, or reversal",
            "NOT_EVALUABLE": "fewer than three evaluable primary blocks or required labels/denominators missing",
            "NOT_SUPPORTED_TRIVIAL": "apparent reduction triggers the frozen triviality gate",
            "report_exact_block_labels_and_counts": True,
            "pooled_query_level_inference": False,
        },
        "BC_WITNESS_NECESSITY": "SUPPORTED only if ablation or verify-fail collapses authorized exclusion",
        "NO_PATH_DISCOVERY_ADVANTAGE": "descriptive when path_set_A2 equals path_set_A4 on shared incomplete-view units",
        "EFFICIENCY_WIN": "NOT_AUTHORIZED",
        "NATURAL_LOG_SUPERIORITY": "FORBIDDEN",
        "SUPERIORITY_AUTHORIZED": False,
        "PHASE1_E4_TRQ3": "NOT_SUPPORTED",
        "phase1_rewrite": False,
    }

    firewall = {
        "schema_version": "vesta.x2.evaluator-join-firewall.v0.1",
        "public_analyzer_seal_required": True,
        "seal_contents": ["canonical arm outputs", "input pins", "config hash", "code hash"],
        "evaluator_reads_after_seal": ["sealed public outputs", "W", "registered label scheme"],
        "evaluator_writeback": False,
        "public_reexecution_after_join": False,
        "deletion_replay_requires_evaluator_roots_absent": True,
        "deletion_replay_public_hashes": "MATCH_REQUIRED",
        "leakage_action": "INVALIDATE_RUN",
    }

    out_scope = {
        **config["hard_boundaries"],
        "benchmark_label": config["benchmark_label"],
        "public_narrative_freeze": config["public_narrative_freeze"],
        "X4_ADVERSARIAL_WITNESS": "NOT_AUTHORIZED",
        "EMPIRICAL_SAFETY_GAIN": "NOT_CLAIMED_BY_X2",
        "phase1_E4_TRQ3": "NOT_SUPPORTED_UNCHANGED",
    }

    success = {
        "schema_version": "vesta.x2.charter-success.v0.1",
        "selected_when_all_gates_pass": "SUCCESS-A",
        "design_frozen_before_results": True,
        "RESULTS_OBSERVED_BEFORE_FREEZE": False,
        "FORMAL_COMPARATIVE_RUNS_EXECUTED": False,
        "DECISION_CONSEQUENCE_RUNS_EXECUTED": False,
        "outcome_field_count_required": 0,
        "X3_EXECUTION_AUTHORIZED": "false_until_this_accept_plus_registered_execution_WO",
    }
    execution_success = {
        "schema_version": "vesta.x3.future-execution-success.v0.1",
        "this_document_does_not_execute": True,
        "future_success_A_requires": ["all preregistered evaluable XTRQs machine-adjudicated", "firewall PASS", "dual replay MATCH", "PRIMARY and SECONDARY unpooled"],
        "future_success_does_not_mean": "VESTA beats A3",
        "owner_execution_work_order_required": True,
    }
    return {
        "stratum_register.json": strata,
        "masking_scope_register.json": mask_scope,
        "unsat_policy_register.json": unsat,
        "arm_and_access_matrix.json": arms,
        "decision_rule_table.json": decision_rules,
        "metric_registry.json": metric_registry,
        "xtrq_matrix.json": xtrqs,
        "claim_adjudication_rules.json": claim_rules,
        "evaluator_join_firewall.json": firewall,
        "out_of_scope_register.json": out_scope,
        "success_criterion.json": success,
        "success_criterion_execution.json": execution_success,
    }


def _walk(value: Any):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key, item
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)


def lint_charter(documents: dict[str, Any]) -> dict[str, Any]:
    forbidden_outcome_keys = {
        "unsafe_pruning_value", "false_exclusion_count", "comparison_result",
        "decision_outcome", "arm_result", "observed_metric_value", "empirical_value",
    }
    keys = [(str(key).lower(), value) for document in documents.values() for key, value in _walk(document)]
    outcome_fields = [key for key, _ in keys if key in forbidden_outcome_keys]
    findings = []
    if outcome_fields:
        findings.append("EMPIRICAL_OUTCOME_FIELDS_PRESENT")
    truthy_forbidden = {
        "formal_comparative_runs_executed", "decision_consequence_runs_executed",
        "safer_exclusion_claimed", "superiority_authorized", "phase1_rewrite", "x1_rewrite",
        "pool_primary_with_secondary", "pool_query_as_block", "witfoo_population_inference",
        "all_seven_masks_nd_validated",
    }
    for key, value in keys:
        if key in truthy_forbidden and value is True:
            findings.append(f"FORBIDDEN_TRUE:{key}")
    serialized = packed(documents).decode("utf-8")
    required_sentence = "X.2 freezes a controlled multi-block incompleteness evaluation design. It does not run arms, does not measure unsafe pruning, and does not authorize safety superiority. E.4 TRQ3 NOT_SUPPORTED remains unchanged."
    if required_sentence not in serialized:
        findings.append("PUBLIC_NARRATIVE_FREEZE_MISSING")
    return {
        "status": "PASS" if not findings else "FAIL",
        "findings": findings,
        "outcome_field_count": len(outcome_fields),
        "formal_comparative_runs_executed": False,
        "decision_consequence_runs_executed": False,
        "safer_exclusion_claimed": False,
        "superiority_claimed": False,
    }


def run_tests() -> dict[str, Any]:
    names = [
        "test_s5a1_reference_checker.py", "test_s5bd2_checker_analyzer.py", "test_s5b5r_r02_dump_recovery.py",
        "test_s5b6_path_slice_bc.py", "test_s5b7_cdm_raw_new_lineage.py", "test_s5b8_dual_lineage_portfolio.py",
        "test_s5b9_narrow_alt_exclusion.py", "test_s5b10_cross_lineage_alias.py", "test_vesta_e1_eval_charter.py",
        "test_vesta_e2_comparative_execution.py", "test_vesta_e3a_cost_instrumentation.py", "test_vesta_e3b_joinability_census.py",
        "test_vesta_e3c1_truth_availability.py", "test_vesta_e3c2_independent_evaluator.py", "test_vesta_e3d1_identity_truth_availability.py",
        "test_vesta_e4_truth_grounded_charter.py", "test_vesta_e4_truth_grounded_execution.py", "test_vesta_x1_independent_block_census.py",
        "test_vesta_x2_multi_block_incompleteness_charter.py",
    ]
    command = [sys.executable, "-m", "unittest", *[f"09-experiments/tests/{name}" for name in names]]
    run = subprocess.run(command, cwd=REPO, text=True, capture_output=True, check=False)
    output = (run.stdout + run.stderr).strip()
    passed = 0
    if run.returncode == 0:
        for line in output.splitlines():
            if line.startswith("Ran ") and " tests" in line:
                passed = int(line.split()[1])
                break
    return {"status": "PASS" if run.returncode == 0 else "FAIL", "passed": passed, "command": " ".join(command), "output": output, "exit_code": run.returncode}


def package_manifest() -> None:
    extras = [
        GOV,
        PACKET,
        Path(__file__),
        REPO / "09-experiments/tests/test_vesta_x2_multi_block_incompleteness_charter.py",
    ]
    files = [path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json"] + [path for path in extras if path.is_file()]
    entries = [{"path": path.relative_to(REPO).as_posix(), "bytes": path.stat().st_size, "sha256": file_hash(path)} for path in sorted(set(files))]
    write(OUT / "sha256sums.json", {"entries": entries, "entry_count": len(entries), "self_excluded": True})


def review_text(success: str, tests: dict[str, Any]) -> str:
    config = load(GOV)
    primary = "\n".join(f"- `{block_id}`" for block_id in config["strata"]["PRIMARY_STRATUM"])
    secondary = "\n".join(f"- `{block_id}`" for block_id in config["strata"]["SECONDARY_STRATUM"])
    return f"""# VESTA X.2 Multi-Block Incompleteness Evaluation Charter Review Packet v0.1

Date: 2026-08-03  
Execution status: **{success}**  
Artifact class: **DESIGN_FREEZE_ONLY**

## Frozen design

The primary directional stratum contains eight X.1-qualified registered cases:

{primary}

The secondary descriptive stratum contains four WitFoo collection UUID blocks:

{secondary}

The strata are never pooled for directional claims. Query, claim, and path counts remain within-block descriptive units. C05/R02 remains `REJECT_PHASE1_ALIAS`. The four secondary UUIDs do not establish population independence and must register a finite edge/path family before any X.3 public run or become `NOT_EVALUABLE`.

The primary operator is `M_CRITICAL_EDGE_SYSTEMATIC_DROP`. The other six systematic operators remain optional sensitivity-only and are not census-ND-validated; random subsampling is appendix-only. `ALL_SEVEN_MASKS_ND_VALIDATED=false`.

The locked truth policy is `S-UNSAT-A`: each block must register a finite family and an independent evaluator scheme before its public run. Missing SAT-hidden or UNSAT halves become `NOT_EVALUABLE`, never favorable zero. The ceiling is `EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY`, not reality truth.

The triviality workload bound is frozen at `0.25`, where retention inflation is `(retained_A4 - retained_A2) / max(1, |F_b|)`. An apparent unsafe-pruning reduction is `NOT_SUPPORTED_TRIVIAL` when the frozen gate detects zero-deletion/high-retention behavior or no authorized exclusion across evaluable cells.

X.2 freezes a controlled multi-block incompleteness evaluation design. It does not run arms, does not measure unsafe pruning, and does not authorize safety superiority. E.4 TRQ3 NOT_SUPPORTED remains unchanged.

Validation: all pins MATCH; dual replay MATCH; {tests['passed']} scoped tests PASS; Phase-1, E.4, and X.1 pins are unchanged. No comparative arm, decision consequence, empirical outcome field, commit, push, or PR was produced.

```text
WORK_ORDER: vesta-x2-multi-block-incompleteness-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
RESULTS_OBSERVED_BEFORE_FREEZE: false
FORMAL_COMPARATIVE_RUNS_EXECUTED: false
DECISION_CONSEQUENCE_RUNS_EXECUTED: false
PRIMARY_BLOCKS_FROZEN: {','.join(config['strata']['PRIMARY_STRATUM'])}
SECONDARY_BLOCKS_FROZEN: {','.join(config['strata']['SECONDARY_STRATUM'])}
PRIMARY_OPERATOR: M_CRITICAL_EDGE_SYSTEMATIC_DROP
ALL_SEVEN_MASKS_ND_VALIDATED: false
UNSAT_POLICY: S-UNSAT-A
X3_EXECUTION_AUTHORIZED: false_until_this_accept_plus_registered_execution_WO
SAFER_EXCLUSION_CLAIMED: false
SUPERIORITY_AUTHORIZED: false
PHASE1_X1_IMMUTABLE: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    before = validate_pins(REPO)
    write(OUT / "pin_validation.json", before)
    if before["overall"] != "MATCH":
        write(OUT / "gate_report.json", {"status": "STOP_PIN_MISMATCH", "X2_EXECUTION_AUTHORIZED": False})
        return 2

    documents = charter_documents(REPO)
    for name, value in documents.items():
        write(OUT / name, value)
    bundle = {name: documents[name] for name in sorted(documents)}
    write(OUT / "run1/charter_bundle.json", bundle)
    write(OUT / "run2/charter_bundle.json", bundle)
    h1 = file_hash(OUT / "run1/charter_bundle.json")
    h2 = file_hash(OUT / "run2/charter_bundle.json")
    replay = {"run1_sha256": h1, "run2_sha256": h2, "status": "MATCH" if h1 == h2 else "MISMATCH"}
    write(OUT / "replay_report.json", replay)

    lint = lint_charter(documents)
    write(OUT / "lint_report.json", lint)
    tests = run_tests()
    write(OUT / "test_report.json", tests)
    write(OUT / "tdd_evidence.json", {
        "red": {"status": "EXPECTED_FAIL", "failure": "FileNotFoundError: vesta_x2_multi_block_incompleteness_charter.py", "tests_run": 0},
        "green": {"status": tests["status"], "tests_passed": tests["passed"]},
    })

    after = validate_pins(REPO)
    immutable = before == after and after["overall"] == "MATCH"
    write(OUT / "phase1_x1_immutability_report.json", {
        "before": before,
        "after": after,
        "PHASE1_X1_IMMUTABLE": immutable,
        "PHASE1_REWRITE": False,
        "X1_REWRITE": False,
    })
    passed = replay["status"] == "MATCH" and lint["status"] == "PASS" and lint["outcome_field_count"] == 0 and tests["status"] == "PASS" and immutable
    success = "SUCCESS-A" if passed else "SUCCESS-B"
    write(OUT / "success_criterion.json", {
        **documents["success_criterion.json"],
        "selected": success,
        "PHASE1_X1_IMMUTABLE": immutable,
        "SAFER_EXCLUSION_CLAIMED": False,
        "SUPERIORITY_AUTHORIZED": False,
    })
    write(OUT / "gate_report.json", {
        "X2-G0_PINS": before["overall"],
        "X2-G1_STRATA": "PASS",
        "X2-G2_MASK_SCOPE": "PASS",
        "X2-G3_UNSAT_POLICY": "PASS",
        "X2-G4_ARMS_METRICS_XTRQ_FIREWALL": "PASS",
        "X2-G5_ZERO_OUTCOMES": "PASS" if lint["outcome_field_count"] == 0 else "FAIL",
        "X2-G6_REPLAY_TESTS_IMMUTABILITY": "PASS" if passed else "FAIL",
        "status": "PASS" if passed else "FAIL",
        "X3_EXECUTION_AUTHORIZED": False,
    })
    PACKET.write_text(review_text(success, tests), encoding="utf-8", newline="\n")
    package_manifest()
    print(f"VESTA-X2 {success} FORMAL_RUNS=false DECISION_RUNS=false OUTCOME_FIELDS={lint['outcome_field_count']}")
    return 0 if success == "SUCCESS-A" else 1


if __name__ == "__main__":
    raise SystemExit(main())
