"""Generate the preregistered VESTA-E.1 comparative evaluation charter.

This program freezes design metadata only.  It does not execute a comparison.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e1-comparative-evaluation-charter-v0.1.json"
PACKET = REPO / "08-writing/vesta-e1-comparative-evaluation-charter-review-packet-v0.1-20260803.md"
DATE = "2026-08-03"

PINS = [
    ("08-writing/project05-gate2-s5b9-narrow-alt-exclusion-review-packet-v0.1-20260803.md", "f4abf552b65117ff1c636ab11c0ada73a0c26b07899bbd718dd3efec77c87333"),
    ("09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/sha256sums.json", "8203ed890e3ae0a1cf218c43f2d931933d68b1ca51c4f9bc18f6d2ffa5ac3dea"),
    ("08-writing/project05-gate2-s5b10-cross-lineage-alias-review-packet-v0.1-20260803.md", "db4360e8bda070be07b6112e84eb8920aa151b21e71e4e3488ab54376440bc2e"),
    ("09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/sha256sums.json", "12cfa255d6d5f3a6f3e95408f94d288bf4bcce9e5f8f329bc45a44a45a4e687e"),
    ("08-writing/project05-gate2-s5b8-dual-lineage-portfolio-review-packet-v0.1-20260803.md", "2a7ceda9030bf1cdc61d48760c038bda4fe00b170ec7fefaed5596920bd2f763"),
    ("09-experiments/results/S5B8_DUAL_LINEAGE_PORTFOLIO_v0.1/sha256sums.json", "ba22ad319e48e24f265f2417a36eba3f67e185bc7948cdd8be692e5db9cd6feb"),
    ("08-writing/project05-gate2-s5b7-cdm-raw-new-lineage-review-packet-v0.1-20260803.md", "24ada290b81e6e0f2df72161a8e3ed2e259532a1ffc9d5b83810239bf7776d1a"),
    ("09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/sha256sums.json", "388f44ff3ba5edf294a5b822c43cfec80d5aabe2fcc95eb170e1eda93ba79e9d"),
    ("09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl", "22a0aa708c49c8cccb2d261f4dedbfd125a8b49c9261b64c798d1d1d871d5a26"),
    ("09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/edge_uuid_sidecar.jsonl", "9afc1785325d22064bb67d1d2080691496e97e04be7564039930ab624fe261b8"),
    ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
]


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pin_validation() -> dict[str, Any]:
    checks = []
    for relative, expected in PINS:
        path = REPO / relative
        actual = file_hash(path) if path.is_file() else None
        checks.append({"path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    return {"schema_version": "vesta.e1.pin-validation.v0.1", "checks": checks, "overall": "MATCH" if all(x["status"] == "MATCH" for x in checks) else "MISMATCH", "results_observed_before_freeze": False}


def documents() -> dict[str, Any]:
    naming = {
        "schema_version": "vesta.naming-freeze.v0.1",
        "public_system_name": "VESTA",
        "expanded_name": "Verifiable Evidence-Scoped Trace Analysis",
        "engineering_repository_name_may_remain": "Project05",
        "authorized_descriptions": ["evidence-scoped attack-trace analysis", "verifiable bounded alternative checking", "fail-closed evidence authority control"],
        "forbidden_descriptions": ["detection PIDS", "dump recovery system", "globally complete attack reconstruction"],
        "applies_to": ["papers", "patents", "review_packets", "future_work_orders"],
        "results_observed_before_freeze": False,
    }
    bibliography = {
        "schema_version": "vesta.e1.external-authority-bibliography.v0.1",
        "entries": [
            {"key": "Bilott2025Simpler", "title": "Sometimes Simpler is Better", "local_note": "02-literature-notes/2025-Bilot-Sometimes-Simpler-is-Better.md", "authority_role": "simple-baseline and evaluation-discipline motivation", "not_authority_for": ["VESTA comparative outcome", "VESTA superiority"]},
            {"key": "Jiang2025ORTHRUS", "title": "ORTHRUS", "local_note": "02-literature-notes/2025-Jiang-ORTHRUS.md", "authority_role": "public upstream seed and tracing baseline definition", "not_authority_for": ["VESTA alternative exclusion", "cross-lineage completeness"]},
            {"key": "Cheng2024KAIROS", "title": "KAIROS", "local_note": "02-literature-notes/2024-Cheng-KAIROS.md", "authority_role": "provenance tracing and reconstruction comparator context", "not_authority_for": ["registered alternative UNSAT", "VESTA certificate authority"]},
        ],
        "bibliography_is_design_context_not_result_evidence": True,
    }
    rqs = {
        "schema_version": "vesta.e1.research-question-matrix.v0.1",
        "questions": [
            {"rq_id": "RQ1", "question": "Can upstream seed-only or ordinary tracing legally produce alternative exclusion?", "primary_arms": ["A0", "A1"], "evaluation_object": "authority-bearing alternative exclusion"},
            {"rq_id": "RQ2", "question": "Under identical scope and BFS/DFS access, does VESTA reduce false exclusion while making authority explicit?", "primary_arms": ["A2", "A4", "A5"], "evaluation_object": "false exclusion and authority declaration"},
            {"rq_id": "RQ3", "question": "Is a completeness witness necessary for the B.9 exclusion power?", "primary_arms": ["A3", "A4"], "evaluation_object": "witness necessity under registered family scope"},
            {"rq_id": "RQ4", "question": "What is the coverage-versus-false-comparable tradeoff among exact, heuristic, and fail-closed aliasing?", "primary_arms": ["M0", "M1", "M2", "M3"], "evaluation_object": "alias comparability"},
            {"rq_id": "RQ5", "question": "What are the time, memory, scan, and certificate costs?", "primary_arms": ["A0", "A1", "A2", "A3", "A4", "M0", "M1", "M2", "M3"], "evaluation_object": "resource cost"},
            {"rq_id": "RQ6", "question": "Do strong claims correctly revoke under scope, partition, lineage, or pin drift?", "primary_arms": ["A4", "M3"], "evaluation_object": "revocation correctness"},
        ],
        "post_hoc_add_remove_forbidden": True,
        "results_observed_before_freeze": False,
    }
    b9_arms = {
        "schema_version": "vesta.e1.comparison-arms-b9.v0.1",
        "common_scope": "same preregistered B.9 seed-terminal units, partition, window, direction, event family, maximum depth, and candidate family",
        "arms": [
            {"arm_id": "A0", "name": "Seed-only", "method": "upstream public seed without graph expansion", "may_issue_exclusion": False, "evaluator_only": False},
            {"arm_id": "A1", "name": "ORTHRUS original tracing", "method": "public upstream tracing at its native output authority", "may_issue_exclusion": False, "evaluator_only": False},
            {"arm_id": "A2", "name": "Exact-scope bounded BFS/DFS", "method": "deterministic bounded traversal over the identical registered public scope", "may_issue_exclusion": False, "evaluator_only": False},
            {"arm_id": "A3", "name": "Zero-hit heuristic", "method": "absence-as-heuristic without completeness authority", "may_issue_exclusion": False, "evaluator_only": False},
            {"arm_id": "A4", "name": "VESTA full", "method": "registered alternative family plus scope-matched completeness and falsifier witnesses with revocation", "may_issue_exclusion": True, "evaluator_only": False},
            {"arm_id": "A5", "name": "GT-only oracle", "method": "evaluation ceiling; never planner or public checker input", "may_issue_exclusion": False, "evaluator_only": True},
        ],
        "all_units_failures_and_abstentions_retained": True,
        "results_observed_before_freeze": False,
    }
    b10_arms = {
        "schema_version": "vesta.e1.comparison-arms-b10.v0.1",
        "entity_class": "the single B.10 accepted process-instance schema",
        "arms": [
            {"arm_id": "M0", "name": "Exact event UUID", "matching_rule": "identical event_uuid only", "certificate_eligible": True},
            {"arm_id": "M1", "name": "Exact canonical key", "matching_rule": "equality on all frozen canonical fields", "certificate_eligible": True},
            {"arm_id": "M2", "name": "Heuristic candidate matching", "matching_rule": "registered non-authoritative similarity candidate", "certificate_eligible": False},
            {"arm_id": "M3", "name": "VESTA fail-closed alias", "matching_rule": "EXACT_ONE_TO_ONE only; ONE_TO_MANY, AMBIGUOUS, and UNMAPPED abstain", "certificate_eligible": True},
        ],
        "p_cross_up_remains_blocked": True,
        "results_observed_before_freeze": False,
    }
    access_rows = []
    b9_access = {
        "A0": ["public_seed"], "A1": ["public_seed", "native_public_trace"], "A2": ["public_seed", "pinned_public_adjacency"],
        "A3": ["public_seed", "pinned_public_adjacency"], "A4": ["public_seed", "pinned_public_adjacency", "registered_completeness_witness", "registered_falsifier_witness"],
        "A5": ["ground_truth", "public_outputs_read_only"],
    }
    for arm, sources in b9_access.items():
        access_rows.append({"arm_id": arm, "track": "B9", "execution_surface": "EVALUATOR_ONLY" if arm == "A5" else "PUBLIC_SYSTEM", "allowed_sources": sources, "ground_truth_access": arm == "A5", "same_scope_required": arm in {"A0", "A1", "A2", "A3", "A4"}})
    for arm in ["M0", "M1", "M2", "M3"]:
        access_rows.append({"arm_id": arm, "track": "B10", "execution_surface": "PUBLIC_SYSTEM", "allowed_sources": ["P_SIDECAR", "P_CDM_RAW", "frozen_alias_policy"], "ground_truth_access": False, "same_scope_required": True})
    access = {"schema_version": "vesta.e1.information-access-matrix.v0.1", "rows": access_rows, "undeclared_access_is_fail_closed": True, "evaluator_outputs_cannot_flow_back": True}
    ab_b9 = {"schema_version": "vesta.e1.ablation-register-b9.v0.1", "ablations": [
        {"ablation_id": "B9-ABL-COMP", "removed_component": "scope-matched completeness witness", "comparison_parent": "A4", "authority_effect_expected": "exclusion must downgrade"},
        {"ablation_id": "B9-ABL-FALS", "removed_component": "independent falsifier witness", "comparison_parent": "A4", "authority_effect_expected": "registered alternative cannot be declared UNSAT"},
        {"ablation_id": "B9-ABL-REV", "removed_component": "pin/scope revocation gate", "comparison_parent": "A4", "authority_effect_expected": "unsafe strong claim persistence is detectable"},
        {"ablation_id": "B9-ABL-AUTH", "removed_component": "authority labels", "comparison_parent": "A4", "authority_effect_expected": "operational output cannot be interpreted as certificate"},
        {"ablation_id": "B9-ABL-FAM", "removed_component": "frozen finite alternative family", "comparison_parent": "A4", "authority_effect_expected": "family-scoped P-ALT-UNSAT unavailable"},
    ], "one_factor_at_a_time": True, "results_observed_before_freeze": False}
    ab_b10 = {"schema_version": "vesta.e1.ablation-register-b10.v0.1", "ablations": [
        {"ablation_id": "B10-ABL-AMB", "removed_component": "ambiguity fail-closed rule", "comparison_parent": "M3", "authority_effect_expected": "false-comparable risk becomes measurable only in evaluator"},
        {"ablation_id": "B10-ABL-EXACT", "removed_component": "EXACT_ONE_TO_ONE certificate gate", "comparison_parent": "M3", "authority_effect_expected": "heuristic mappings must remain certificate-ineligible"},
        {"ablation_id": "B10-ABL-SCOPE", "removed_component": "capture and lifetime scope equality", "comparison_parent": "M3", "authority_effect_expected": "mapping must downgrade to NOT_COMPARABLE"},
        {"ablation_id": "B10-ABL-PIN", "removed_component": "lineage pin validation", "comparison_parent": "M3", "authority_effect_expected": "structure comparison must revoke"},
    ], "one_factor_at_a_time": True, "results_observed_before_freeze": False}
    metrics = {
        "schema_version": "vesta.e1.metric-registry-layered.v0.1",
        "layers": {
            "scientific_unit": [
                {"metric_id": "registered_alternative_exclusion_rate", "denominator": "all preregistered seed-terminal query units", "abstention_is_failure": False},
                {"metric_id": "partial_exclusion_rate", "denominator": "all preregistered seed-terminal query units", "abstention_is_failure": False},
                {"metric_id": "abstention_rate", "denominator": "all preregistered units", "abstention_is_failure": False},
                {"metric_id": "benchmark_detectable_false_exclusion", "computed_on": "A5 evaluator-only", "truth_inconclusive_is_separate": True},
                {"metric_id": "alias_coverage", "denominator": "all registered alias objects", "certificate_only": False},
                {"metric_id": "false_comparable_rate", "computed_on": "evaluator-only accepted-comparable decisions", "ambiguity_counted_as_abstention": True},
            ],
            "independence_block": [
                {"metric_id": "capture_block_summary", "unit": "capture_or_attack_block", "within_capture_queries_not_independent": True},
                {"metric_id": "block_bootstrap_interval", "minimum_blocks": 2, "when_insufficient": "NOT_ESTIMABLE"},
            ],
            "authority": [
                {"metric_id": "authority_overclaim_count", "target": 0},
                {"metric_id": "revocation_correctness", "denominator": "all registered drift mutations"},
                {"metric_id": "certified_operational_stop_confusion", "target": 0},
            ],
            "resource_cost": [
                {"metric_id": "wall_clock_seconds"}, {"metric_id": "cpu_seconds"}, {"metric_id": "peak_rss_bytes"},
                {"metric_id": "input_bytes_scanned"}, {"metric_id": "events_scanned"}, {"metric_id": "certificate_bytes"},
            ],
        },
        "multiple_queries_in_one_capture_are_not_multiple_attacks": True,
        "missing_denominator_rule": "report NOT_ESTIMABLE; never coerce to zero",
    }
    tuning = {
        "schema_version": "vesta.e1.tuning-and-seed-protocol.v0.1",
        "tuning_budget_rule": "EQUAL_PER_ARM",
        "maximum_configuration_trials_per_tunable_arm": 20,
        "tuning_data_partition": "development blocks only; evaluation blocks sealed",
        "fixed_random_seeds": [0, 1, 2, 3, 4],
        "retain_all_random_seeds": True,
        "retain_failures_timeouts_and_abstentions": True,
        "non_tunable_arm_rule": "run all applicable fixed seeds without reallocating unused tuning trials",
        "selection_rule": "frozen lexicographic development objective: authority violations ASC, false exclusions ASC, abstentions ASC, cost ASC",
        "no_test_set_retuning": True,
        "results_observed_before_freeze": False,
    }
    firewall = {
        "schema_version": "vesta.e1.gt-oracle-firewall.v0.1",
        "oracle_arm": "A5",
        "physically_separate_evaluator_only_surface": True,
        "public_run_survives_evaluator_only_deletion": True,
        "forbidden_public_fields": ["ground_truth", "y_true", "malicious", "benign", "attack_label", "truth_label"],
        "no_evaluator_feedback_to_seed_terminal_candidate_ranking_or_checker": True,
        "oracle_may_score_but_never_select_or_certify": True,
        "benchmark_truth_incomplete_state": "TRUTH_INCONCLUSIVE",
    }
    cost = {
        "schema_version": "vesta.e1.cost-measurement-protocol.v0.1",
        "measurement_boundary": "arm process start through artifact flush and verifier completion",
        "cost_dimensions": ["wall_clock_seconds", "cpu_seconds", "peak_rss_bytes", "input_bytes_scanned", "events_scanned", "edges_expanded", "queries_issued", "certificate_bytes", "verifier_wall_clock_seconds"],
        "sampling": {"memory_interval_ms": 100, "clock": "monotonic", "cold_and_warm_runs": "reported separately"},
        "normalization": ["per preregistered query unit", "per capture block", "per non-abstaining decision"],
        "failed_run_cost_retained": True,
        "llm_token_cost": "NOT_APPLICABLE_LLM_NOT_AUTHORIZED",
        "gpu_cost": "NOT_APPLICABLE_UNLESS_FUTURE_REGISTERED_ARM_REQUIRES_GPU",
    }
    retention = {
        "schema_version": "vesta.e1.negative-result-retention-rules.v0.1",
        "retain_all_units": True,
        "retain_all_random_seeds": True,
        "retain_failures": True,
        "retain_timeouts": True,
        "retain_abstentions": True,
        "retain_unknown_and_scope_mismatch": True,
        "retain_zero_event_and_zero_candidate_units": True,
        "prohibited_filters": ["drop failed seed", "drop abstention", "drop unit with no alternative", "select only favorable capture", "merge UNKNOWN into UNSAT"],
        "reporting_rule": "flow diagram and denominator ledger must reconcile every registered unit",
    }
    thesis = {
        "schema_version": "vesta.e1.expected-comparison-thesis.v0.1",
        "status": "PREREGISTERED_HYPOTHESES_NOT_FINDINGS",
        "hypotheses": [
            {"hypothesis_id": "E1-H-RQ1", "statement": "Seed-only and ordinary tracing are expected to lack legal authority for registered alternative exclusion even when they produce useful trace candidates."},
            {"hypothesis_id": "E1-H-RQ2", "statement": "The evaluation will test whether explicit scope and witness authority changes false-exclusion behavior relative to identical-scope traversal."},
            {"hypothesis_id": "E1-H-RQ3", "statement": "Removing completeness or falsifier witnesses is expected to force downgrade rather than preserve exclusion authority."},
            {"hypothesis_id": "E1-H-RQ4", "statement": "The evaluation will quantify rather than assume the coverage and false-comparable tradeoff."},
            {"hypothesis_id": "E1-H-RQ5", "statement": "Resource costs will be reported without treating lower cost as scientific validity."},
            {"hypothesis_id": "E1-H-RQ6", "statement": "Registered drift mutations are expected to revoke strong scoped conclusions."},
        ],
        "no_directional_superiority_claim_authorized": True,
    }
    ceiling = {
        "schema_version": "vesta.e1.claim-ceiling.v0.1",
        "comparative_claims_authorized": False,
        "authorization_condition": "Reviewer acceptance of this charter plus completion of separately registered runs",
        "currently_authorized": ["evaluation design is preregistered", "VESTA naming is frozen"],
        "forbidden": ["VESTA superiority", "C1/C2/C3 established by this charter", "eight B.9 units are eight independent attacks", "global P-ALT-UNSAT", "cross-upstream independent authority"],
        "holds": {"H1_FULL": "STILL_FAIL_OPEN", "C3": "NOT_AUTHORIZED", "P_CROSS_UP": "BLOCKED", "GLOBAL_P_ALT_UNSAT": "UNKNOWN", "EMPIRICAL_LEVEL": "HOLD"},
    }
    success = {
        "schema_version": "vesta.e1.success-criterion.v0.1",
        "selected": "SUCCESS-A",
        "conditions": ["all entry pins match", "RQ1-RQ6 frozen", "B9 and B10 arms frozen", "access metrics ablations cost and retention frozen", "results_observed_before_freeze=false", "independent lint passes", "no comparative result fields"],
        "formal_comparative_runs_executed": False,
    }
    return {
        "naming_freeze.json": naming,
        "external_authority_bibliography.json": bibliography,
        "research_question_matrix.json": rqs,
        "information_access_matrix.json": access,
        "comparison_arms_b9.json": b9_arms,
        "comparison_arms_b10.json": b10_arms,
        "ablation_register_b9.json": ab_b9,
        "ablation_register_b10.json": ab_b10,
        "metric_registry_layered.json": metrics,
        "tuning_and_seed_protocol.json": tuning,
        "gt_oracle_firewall.json": firewall,
        "cost_measurement_protocol.json": cost,
        "negative_result_retention_rules.json": retention,
        "expected_comparison_thesis.json": thesis,
        "claim_ceiling_for_evaluation_claims.json": ceiling,
        "success_criterion.json": success,
    }


def harden_documents(docs: dict[str, Any]) -> dict[str, Any]:
    """Apply the exact work-order matrices and registers before serialization."""
    docs["external_authority_bibliography.json"]["authority_layers"] = [
        {"layer": "L0", "role": "evaluation protocol", "authorities": ["Sometimes Simpler is Better", "PIDSMaker discipline"]},
        {"layer": "L1", "role": "upstream task and input", "authorities": ["DARPA provenance", "KAIROS", "ORTHRUS"], "velox_status": "not included unless separately pinned"},
        {"layer": "L2", "role": "simple and domain baselines", "authorities": ["seed-only", "ORTHRUS tracing", "bounded BFS/DFS", "zero-hit", "exact UUID", "exact key", "heuristic alias"]},
        {"layer": "L3", "role": "VESTA increment", "authorities": ["query-scoped certificates", "registered alternative exclusion", "non-transfer witnesses", "fail-closed alias", "independent verifier"]},
    ]
    exact_questions = [
        "Can upstream seed-only or ordinary dependency tracing produce lawful alternative exclusion?",
        "Relative to identical-scope bounded exhaustive search, does VESTA reduce false exclusions and clarify exclusion authority rather than merely returning the same paths?",
        "Is a completeness witness necessary for the B.9 exclusion power?",
        "Relative to exact matching and heuristic matching, how does fail-closed alias trade coverage against false-comparable risk?",
        "What time, memory, scan, and certificate cost does VESTA's extra safety semantics require?",
        "Which strong conclusions correctly revoke under scope, partition, lineage, or pin drift?",
    ]
    for row, question in zip(docs["research_question_matrix.json"]["questions"], exact_questions):
        row["question"] = question
    for row in docs["comparison_arms_b9.json"]["arms"]:
        if row["arm_id"] == "A1":
            row["method"] = "original pinned public forward/backward tracing semantics without reinterpretation"
        if row["arm_id"] == "A3":
            row["method"] = "zero-hit heuristic: empty result is treated heuristically as alternative absent, without certificate authority"
    rows = []
    b9 = {
        "A0": (["public_seed"], True, False, False, False, False),
        "A1": (["public_seed", "native_public_trace"], True, True, False, False, False),
        "A2": (["public_seed", "pinned_public_adjacency"], True, True, False, False, False),
        "A3": (["public_seed", "pinned_public_adjacency"], True, True, False, False, False),
        "A4": (["public_seed", "pinned_public_adjacency", "registered_completeness_witness", "registered_falsifier_witness"], True, True, True, False, False),
        "A5": (["ground_truth", "public_outputs_read_only"], "EVAL_ONLY", "EVAL_ONLY", "EVAL_ONLY", "EVAL_ONLY", "EVAL_ONLY"),
    }
    for arm, (sources, seed_score, graph, bc, alias, gt) in b9.items():
        rows.append({"arm_id": arm, "track": "B9", "execution_surface": "EVALUATOR_ONLY" if arm == "A5" else "PUBLIC_SYSTEM", "allowed_sources": sources, "seed_score": seed_score, "frozen_graph": graph, "bc_witness": bc, "alias_registry": alias, "gt": gt, "ground_truth_access": arm == "A5", "same_scope_required": arm != "A5"})
    for arm in ["M0", "M1", "M2", "M3"]:
        rows.append({"arm_id": arm, "track": "B10", "execution_surface": "PUBLIC_SYSTEM", "allowed_sources": ["P_SIDECAR", "P_CDM_RAW", "frozen_alias_policy"], "seed_score": False, "frozen_graph": True, "bc_witness": False, "alias_registry": arm == "M3", "gt": False, "ground_truth_access": False, "same_scope_required": True})
    docs["information_access_matrix.json"]["rows"] = rows
    docs["information_access_matrix.json"]["column_contract"] = ["seed_score", "frozen_graph", "bc_witness", "alias_registry", "gt"]
    docs["ablation_register_b9.json"]["ablations"] = [
        {"ablation_id": "B9-ABL-COMP", "removed_component": "scope-matched completeness witness", "comparison_parent": "A4", "authority_effect_expected": "exclusion must downgrade"},
        {"ablation_id": "B9-ABL-FAM", "removed_component": "frozen finite alternative family", "comparison_parent": "A4", "authority_effect_expected": "family-scoped P-ALT-UNSAT unavailable"},
        {"ablation_id": "B9-ABL-HEUR", "removed_component": "frozen domain; replace with heuristic candidate set", "comparison_parent": "A4", "authority_effect_expected": "level authority remains unavailable"},
        {"ablation_id": "B9-ABL-SCOPE", "removed_component": "depth/family/window scope checker", "comparison_parent": "A4", "authority_effect_expected": "drift rejection can no longer be issued lawfully"},
        {"ablation_id": "B9-ABL-VER", "removed_component": "independent verifier with tamper injections", "comparison_parent": "A4", "authority_effect_expected": "issuer claims remain unverified"},
        {"ablation_id": "B9-ABL-XFER", "removed_component": "non-transfer gate; allow cross-lineage witness transfer", "comparison_parent": "A4", "authority_effect_expected": "transferred witness must be rejected as unauthorized"},
    ]
    docs["ablation_register_b10.json"]["ablations"] = [
        {"ablation_id": "B10-ABL-HOST", "removed_component": "host/capture scope", "comparison_parent": "M3", "authority_effect_expected": "mapping must downgrade to NOT_COMPARABLE"},
        {"ablation_id": "B10-ABL-LIFE", "removed_component": "lifetime/instance interval constraints", "comparison_parent": "M3", "authority_effect_expected": "cross-instance collision risk is evaluator-measured"},
        {"ablation_id": "B10-ABL-ANCHOR", "removed_component": "stable anchor", "comparison_parent": "M3", "authority_effect_expected": "exact structural authority becomes unavailable"},
        {"ablation_id": "B10-ABL-MANY", "removed_component": "ONE_TO_MANY fail-closed class; force one-to-one", "comparison_parent": "M3", "authority_effect_expected": "forced-comparable errors are evaluator-measured"},
        {"ablation_id": "B10-ABL-AMB", "removed_component": "AMBIGUOUS class; force best candidate", "comparison_parent": "M3", "authority_effect_expected": "false-comparable risk becomes evaluator-measurable"},
        {"ablation_id": "B10-ABL-HEUR", "removed_component": "heuristic certificate prohibition", "comparison_parent": "M3", "authority_effect_expected": "heuristic mappings remain certificate-ineligible despite candidate coverage"},
        {"ablation_id": "B10-ABL-VER", "removed_component": "independent alias verifier", "comparison_parent": "M3", "authority_effect_expected": "structure labels remain unverified"},
    ]
    required_metrics = [
        {"metric_id": "full_family_exclusion_count", "report": "raw count and denominator"},
        {"metric_id": "partial_exclusion_count", "report": "raw count and denominator"},
        {"metric_id": "no_exclusion_count", "report": "raw count and denominator"},
        {"metric_id": "false_exclusion_count", "report": "raw count on A5 evaluator-only with truth-inconclusive separate"},
        {"metric_id": "correct_abstention_count", "report": "raw count and evaluator truth-inconclusive split"},
        {"metric_id": "scope_drift_rejection_count", "report": "raw count over registered mutations"},
        {"metric_id": "witness_revocation_success_count", "report": "raw count over registered witness mutations"},
        {"metric_id": "candidate_status_breakdown", "categories": ["legal", "heuristic", "unresolved", "false"], "report": "|U_0| and |U_f| raw counts"},
        {"metric_id": "accepted_alias_count", "report": "raw count"},
        {"metric_id": "candidate_coverage", "denominator": "all registered alias objects"},
        {"metric_id": "exact_one_to_one_coverage", "denominator": "all registered alias objects"},
        {"metric_id": "ambiguity_rejection_rate", "denominator": "all ambiguous alias objects"},
        {"metric_id": "structural_audit_yield", "denominator": "certificate-eligible exact aliases"},
        {"metric_id": "structure_label_counts", "categories": ["STABLE", "REFINED", "CONTRADICTED", "NOT_COMPARABLE"], "report": "raw counts"},
    ]
    metrics = docs["metric_registry_layered.json"]["layers"]["scientific_unit"]
    existing = {row["metric_id"] for row in metrics}
    docs["metric_registry_layered.json"]["layers"]["scientific_unit"] = required_metrics + [row for row in metrics if row["metric_id"] not in {x["metric_id"] for x in required_metrics}]
    thesis = docs["expected_comparison_thesis.json"]
    thesis["primary_thesis"] = "The expected advantage under test is lower false exclusion, correct abstention, auditable authority boundaries, and automatic downgrade on drift—not more exclusions or more paths."
    thesis["path_tie_rule"] = "If A2 and VESTA return equal path sets, explicitly report no path-discovery advantage; this is not by itself a VESTA failure."
    docs["claim_ceiling_for_evaluation_claims.json"]["post_accept_draft_skeleton_only"] = [
        "D1 evidence-scoped certification mechanism",
        "D2 dual-lineage completeness ladder",
        "D3 natural conclusion-bearing partial alternative exclusion",
        "D4 fail-closed cross-lineage structural identity and ambiguity rejection",
        "D5 lawful exclusion versus false exclusion versus not-comparable",
    ]
    docs["claim_ceiling_for_evaluation_claims.json"]["nomenclature"] = {
        "design_contribution_ids": "D1-D5",
        "finding_ids_reserved_for_e2_outcomes": "F1-F5",
        "track_c_ids": "Track C1/C2/C3 remain planning-track identifiers only",
        "forbidden_collision": "Do not reuse C1-C5 as paper contribution numbers",
    }
    docs["claim_ceiling_for_evaluation_claims.json"]["forbidden"] = [
        "VESTA superiority",
        "Track C1/C2/C3 established by this charter",
        "eight B.9 units are eight independent attacks",
        "global P-ALT-UNSAT",
        "cross-upstream independent authority",
    ]
    docs["tuning_and_seed_protocol.json"]["simple_arm_non_drop_rule"] = "Never drop A3 or M2 because raw counts may appear favorable."
    docs["negative_result_retention_rules.json"]["independence_statement"] = "one natural capture block plus eight related preregistered units; not eight independent attacks"
    docs["cost_measurement_protocol.json"]["cost_dimensions"] = [
        "wall_clock_seconds", "cpu_seconds", "peak_rss_bytes", "input_bytes_scanned", "events_scanned",
        "edges_expanded", "rebuilt_paths", "queries_issued", "issuer_wall_clock_seconds", "certificate_bytes",
        "verifier_wall_clock_seconds",
    ]
    return docs

def main() -> int:
    pins = pin_validation()
    if pins["overall"] != "MATCH":
        raise SystemExit("VESTA_E1_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    docs = harden_documents(documents())
    for name, value in docs.items():
        write(OUT / name, value)
    write(OUT / "pin_validation.json", pins)
    charter = {
        "schema_version": "vesta.e1.comparative-evaluation-charter.v0.1",
        "work_order": "vesta-e1-comparative-evaluation-charter-v0.1",
        "system_name": "VESTA",
        "expanded_name": "Verifiable Evidence-Scoped Trace Analysis",
        "date_frozen": DATE,
        "results_observed_before_freeze": False,
        "formal_comparative_runs_authorized": False,
        "registered_research_questions": [f"RQ{i}" for i in range(1, 7)],
        "b9_arms": [f"A{i}" for i in range(6)],
        "b10_arms": [f"M{i}" for i in range(4)],
        "design_documents": sorted(docs),
        "result_directory": "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1",
        "claim_ceiling": "false_until_this_accept_plus_registered_runs",
    }
    write(GOV, charter)
    write(OUT / "gate_report.json", {"schema_version": "vesta.e1.gate-report.v0.1", "entry_pins": "MATCH", "freeze_complete": True, "formal_comparative_runs_executed": False, "status": "CHARTER_READY_FOR_LINT"})
    write(OUT / "harness_report.json", {"schema_version": "vesta.e1.harness-report.v0.1", "checks": ["E1-PIN-1", "E1-NAME-1", "E1-RQ-1", "E1-ACCESS-1", "E1-GT-1", "E1-ARM-1", "E1-METRIC-1", "E1-ABL-1", "E1-COST-1", "E1-NEG-1", "E1-NORESULT-1", "E1-NOUPLIFT-1"], "status": "READY_FOR_INDEPENDENT_LINT"})
    write(OUT / "test_report.json", {"schema_version": "vesta.e1.test-report.v0.1", "tdd": "RED_RECORDED_GREEN_PENDING", "red_command": "python -m unittest 09-experiments/tests/test_vesta_e1_eval_charter.py", "red_summary": "FAILED failures=1 errors=7 because charter artifacts and independent lint did not exist", "green_command": "python -m unittest 09-experiments/tests/test_vesta_e1_eval_charter.py", "status": "PENDING"})
    print("VESTA_E1_CHARTER_GENERATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
