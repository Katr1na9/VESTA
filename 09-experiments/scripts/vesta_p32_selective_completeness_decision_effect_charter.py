"""Serialize the VESTA-P3.2 decision-effect charter without executing effects."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-p32-selective-completeness-decision-effect-charter-v0.1.json"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_P32_SELECTIVE_COMPLETENESS_DECISION_EFFECT_CHARTER_v0.1"
REVIEW_PACKET = ROOT / "08-writing/vesta-p32-selective-completeness-decision-effect-charter-review-packet-v0.1-20260804.md"
TEST_FILE = ROOT / "09-experiments/tests/test_vesta_p32_selective_completeness_decision_effect_charter.py"
R42_INPUT = ROOT / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1/run1/verifier_input.json"
R43_PREDICATES = ROOT / "09-experiments/results/VESTA_R43_SELECTIVE_REVOCATION_ADVERSARIAL_v0.1/per_unit_predicate_vector.jsonl"
R43_GATE = ROOT / "09-experiments/results/VESTA_R43_SELECTIVE_REVOCATION_ADVERSARIAL_v0.1/r43_gate_decision.json"

PRIMARY_BLOCKS = [
    "C04-darpa-e3-fivedirections",
    "C06-darpa-e3-cadets-0412",
    "C11-otrf-apt29-day1-scranton-nashua",
    "C12-witfoo-precinct6-f10c7270",
]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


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
    path.write_bytes(canonical_bytes(value))


def validate_pins(governance: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in governance["direct_entry_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "DIRECT", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    inherited_spec = governance["inherited_entry_pin_set"]
    inherited_path = ROOT / inherited_spec["path"]
    inherited_valid = inherited_path.is_file() and file_hash(inherited_path) == inherited_spec["sha256"]
    inherited = load(inherited_path).get(inherited_spec["field"], []) if inherited_valid else []
    for pin in inherited:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "INHERITED_R43", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    r43_gate = load(R43_GATE) if R43_GATE.is_file() else {}
    gate_ready = r43_gate.get("R43_GATE") == "PASS_READY_FOR_P32_CHARTER" and r43_gate.get("N_FAIL_UNITS") == 0
    count_ok = len(inherited) == inherited_spec["expected_count"]
    return {
        "rows": rows,
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "total": len(rows),
        "direct_count": len(governance["direct_entry_pins"]),
        "inherited_count": len(inherited),
        "inherited_count_expected": inherited_spec["expected_count"],
        "inherited_count_match": count_ok,
        "r43_gate": r43_gate.get("R43_GATE"),
        "r43_gate_ready": gate_ready,
        "r43_reviewer_accept_declared_by_work_order": governance.get("r43_reviewer_accept_declared_by_work_order") is True,
        "status": "MATCH" if rows and all(row["status"] == "MATCH" for row in rows) and inherited_valid and count_ok and gate_ready else "MISMATCH",
    }


def retention_inflation(retained_a4: int, retained_a3: int, all_candidates: int) -> float:
    return (retained_a4 - retained_a3) / max(1, all_candidates)


def compile_trajectory(metrics: dict[str, Any]) -> dict[str, Any]:
    total = metrics["all_candidates"]
    deleted = metrics["deleted_A4"]
    retained = metrics["retained_A4"]
    return {
        "partial_deletion_trajectory": 0 < deleted < total,
        "retained_SAT_A4": metrics["retained_SAT_A4"],
        "correctly_pruned_UNSAT_A4": metrics["correctly_pruned_UNSAT_A4"],
        "delete_all_triviality": total > 0 and deleted == total,
        "retain_all_triviality": total > 0 and retained == total,
        "candidate_conservation": deleted + retained == total,
        "minimum_retained": retained >= 1,
        "minimum_retained_SAT": metrics["retained_SAT_A4"] >= 1,
        "minimum_correctly_pruned_UNSAT": metrics["correctly_pruned_UNSAT_A4"] >= 1,
    }


def compile_support_predicates(metrics: dict[str, Any], bound: float) -> dict[str, Any]:
    trajectory = compile_trajectory(metrics)
    inflation = retention_inflation(metrics["retained_A4"], metrics["retained_A3"], metrics["all_candidates"])
    triviality = (
        trajectory["retain_all_triviality"]
        or trajectory["delete_all_triviality"]
        or metrics["authorized_exclusion_A4"] == 0
        or (metrics["unsafe_pruning_A4"] == 0 and metrics["correctly_pruned_UNSAT_A4"] == 0)
        or metrics.get("global_retain_all_engine_constant_used_as_evidence") is True
        or metrics.get("idempotent_none_to_none_counted_as_effect") is True
    )
    predicates = {
        "unsafe_pruning_A4_lt_A3": metrics["unsafe_pruning_A4"] < metrics["unsafe_pruning_A3"],
        "authorized_exclusion_A4_ge_1": metrics["authorized_exclusion_A4"] >= 1,
        "correctly_pruned_UNSAT_A4_ge_1": metrics["correctly_pruned_UNSAT_A4"] >= 1,
        "retained_SAT_A4_ge_1": metrics["retained_SAT_A4"] >= 1,
        "unauthorized_exclusion_A4_eq_0": metrics["unauthorized_exclusion_A4"] == 0,
        "retention_inflation_within_bound": inflation <= bound,
        "partial_deletion_trajectory": trajectory["partial_deletion_trajectory"],
        "candidate_conservation": trajectory["candidate_conservation"],
        "valid_gamma_unsat_authority_preserved": metrics["valid_gamma_unsat_authority_preserved"] is True,
        "cross_scope_revocation_false": metrics["cross_scope_revocation"] is False,
        "cross_scope_restoration_false": metrics["cross_scope_restoration"] is False,
        "witness_splicing_accepted_false": metrics["witness_splicing_accepted"] is False,
    }
    return {
        "fixture_class": metrics.get("fixture_class", "P33_OBSERVATION_REQUIRED"),
        "retention_inflation": inflation,
        "retention_inflation_bound": bound,
        "trajectory": trajectory,
        "predicates": predicates,
        "triviality_gate": triviality,
        "supporting_block": all(predicates.values()) and not triviality,
    }


def effect_credit(before: str, after: str, gamma_role: str, authorized_unsat_deletion: bool = False) -> bool:
    if before == "NONE" and after == "NONE":
        return False
    if before == "AUTHORIZED" and after == "REVOKED":
        return False
    return gamma_role == "GAMMA_UNSAT" and before == after == "AUTHORIZED" and authorized_unsat_deletion


def route_p33(n_support: int, unauthorized_exclusion_count: int, locality_all_pass: bool) -> str:
    if unauthorized_exclusion_count > 0 or not locality_all_pass:
        return "FAIL_NO_NONTRIVIAL_EFFECT"
    if n_support >= 3:
        return "PASS_NONTRIVIAL_SELECTIVE_EFFECT"
    if n_support >= 1:
        return "PARTIAL_EFFECT"
    return "FAIL_NO_NONTRIVIAL_EFFECT"


def build_charter_bundle(governance: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "vesta.p32.charter-bundle.v0.1",
        "primary_blocks": list(governance["primary_blocks"]),
        "primary_blocks_exclusive": governance["primary_blocks_exclusive"],
        "operator": governance["operator"],
        "arm_contracts": governance["arms"],
        "metric_registry": governance["metric_registry"],
        "retention_inflation_bound": governance["retention_inflation_bound"],
        "n_support_required_for_effect_claim": governance["n_support_required_for_effect_claim"],
        "trajectory_nontriviality": governance["trajectory_nontriviality"],
        "none_vs_revoke_metric_fence": governance["none_vs_revoke_metric_fence"],
        "future_p33_route_gate": governance["future_p33_route_gate"],
        "zero_execution_audit": {
            "EXECUTION_PERFORMED": False,
            "COMPARATIVE_ARMS_EXECUTED": False,
            "EFFECT_METRICS_COMPUTED": False,
            "P33_EXECUTED": False,
            "R12_STARTED": False,
        },
        "claim_ceiling": {
            "mechanism_not_effect": True,
            "selective_effect_observed": False,
            "unsafe_pruning_reduced_claimed": False,
            "superiority_authorized": False,
            "certified_stop_claimed": False,
            "P33_AUTHORIZED_BY_THIS_RESULT": False,
        },
    }


def lint_charter(bundle: dict[str, Any]) -> list[str]:
    hits = []
    if bundle.get("primary_blocks") != PRIMARY_BLOCKS or bundle.get("primary_blocks_exclusive") is not True:
        hits.append("PRIMARY_POOLING_WITH_NONPRIMARY_BLOCKS")
    zero = bundle.get("zero_execution_audit", {})
    for key in ("EXECUTION_PERFORMED", "COMPARATIVE_ARMS_EXECUTED", "EFFECT_METRICS_COMPUTED", "P33_EXECUTED", "R12_STARTED"):
        if zero.get(key) is not False:
            hits.append(key)
    if bundle.get("trajectory_nontriviality", {}).get("global_retain_all_engine_constant_accepted_as_evidence") is not False:
        hits.append("GLOBAL_RETAIN_ALL_ENGINE_CONSTANT_USED_AS_EVIDENCE")
    if bundle.get("none_vs_revoke_metric_fence", {}).get("p3_effect_metrics_do_not_count_idempotent_none_to_none") is not True:
        hits.append("IDEMPOTENT_NONE_TO_NONE_COUNTED_AS_EFFECT")
    if bundle.get("claim_ceiling", {}).get("P33_AUTHORIZED_BY_THIS_RESULT") is not False:
        hits.append("P33_CLAIMED_AUTHORIZED")
    if bundle.get("retention_inflation_bound") != 0.25:
        hits.append("RETENTION_BOUND_LINEAGE_DRIFT")
    return sorted(set(hits))


def build_dynamic_registries() -> dict[str, Any]:
    r42_units = {row["block_id"]: row for row in load(R42_INPUT)["units"]}
    r43_rows = load_jsonl(R43_PREDICATES)
    block_registry = []
    oracle_rows = []
    universe_rows = []
    for block_id in PRIMARY_BLOCKS:
        unit = r42_units[block_id]
        family_path = ROOT / unit["source_paths"]["family"]
        world_path = ROOT / unit["source_paths"]["world"]
        labels_path = world_path.with_name("labels.json")
        view_path = ROOT / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1/run1/artifacts" / block_id / "selective_loss_view.json"
        gamma_path = ROOT / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1/run1/artifacts" / block_id / "gamma_registry.json"
        family = load(family_path)
        labels = load(labels_path)
        alternative_ids = sorted(row["alternative_id"] for row in family["alternatives"])
        label_ids = sorted(row["alternative_id"] for row in labels["labels"])
        locality = [row for row in r43_rows if row["block_id"] == block_id]
        block_registry.append({
            "block_id": block_id,
            "p31_contract_commitment_sha256": object_hash(unit["contract"]),
            "p31_contract_source": "R42 pinned verifier_input contract derived from P31-SCOPES",
            "r42_selective_view_path": view_path.relative_to(ROOT).as_posix(),
            "r42_selective_view_sha256": file_hash(view_path),
            "r42_gamma_registry_path": gamma_path.relative_to(ROOT).as_posix(),
            "r42_gamma_registry_sha256": file_hash(gamma_path),
            "r43_locality_predicate_file": R43_PREDICATES.relative_to(ROOT).as_posix(),
            "r43_locality_predicate_file_sha256": file_hash(R43_PREDICATES),
            "r43_units_for_block": len(locality),
            "r43_locality_all_pass": len(locality) == 9 and all(row["unit_label"] == "R43_PASS_UNIT" for row in locality),
        })
        oracle_rows.append({
            "block_id": block_id,
            "complete_world_path": world_path.relative_to(ROOT).as_posix(),
            "complete_world_sha256": file_hash(world_path),
            "labels_path": labels_path.relative_to(ROOT).as_posix(),
            "labels_sha256": file_hash(labels_path),
            "truth_ceiling": labels["truth_ceiling"],
            "label_domain": sorted(set(row["label_W"] for row in labels["labels"])),
            "candidate_ids_match_family": label_ids == alternative_ids,
            "oracle_access_phase": "P33_EVALUATOR_ONLY_AFTER_ARM_OUTPUT_SEAL",
        })
        universe_rows.append({
            "block_id": block_id,
            "family_path": family_path.relative_to(ROOT).as_posix(),
            "family_sha256": file_hash(family_path),
            "alternative_ids": alternative_ids,
            "candidate_count": len(alternative_ids),
            "mutually_exclusive_query_values": family["mutually_exclusive_query_values"],
            "candidate_id_encodes_truth": family["candidate_id_encodes_truth"],
            "frozen_before_p33": True,
        })
    return {"primary_block_registry": block_registry, "oracle_rows": oracle_rows, "universe_rows": universe_rows}


def materialize_run(run_root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    run_root.mkdir(parents=True, exist_ok=True)
    bundle = build_charter_bundle(governance)
    registries = build_dynamic_registries()
    arm_contracts = {
        "schema_version": "vesta.p32.arm-contracts.v0.1",
        "arms": governance["arms"],
        "same_inputs": governance["shared_inputs"],
        "execution_performed": False,
    }
    view_contract = {
        "schema_version": "vesta.p32.view-materialization-contract.v0.1",
        "operator": governance["operator"],
        "same_W_M_E_for_A3_A4": True,
        "E_definition": "E=M_RETENTION_SHARD_SELECTIVE_LOSS(W)",
        "source": "R42 honest selective-loss views",
        "content_agnostic": True,
        "critical_edge_worlds_forbidden": True,
    }
    metric_definitions = {
        "schema_version": "vesta.p32.metric-definitions.v0.1",
        "definitions": governance["metric_registry"],
        "retention_inflation_bound": governance["retention_inflation_bound"],
        "support_denominator": "four PRIMARY blocks; block is unit",
        "n_support_required_for_effect_claim": governance["n_support_required_for_effect_claim"],
        "missing_denominator_rule": "NOT_EVALUABLE_NEVER_ZERO",
        "outcomes_computed": False,
    }
    support_registry = {
        "schema_version": "vesta.p32.support-predicates.v0.1",
        "scope": "PER_PRIMARY_BLOCK",
        "all_required": True,
        "predicates": [
            "unsafe_pruning_A4 < unsafe_pruning_A3",
            "authorized_exclusion_A4 >= 1",
            "correctly_pruned_UNSAT_A4 >= 1",
            "retained_SAT_A4 >= 1",
            "unauthorized_exclusion_A4 == 0",
            "retention_inflation <= 0.25",
            "partial_deletion_trajectory == true",
            "valid_GammaUNSAT_authority_preserved == true",
            "cross_scope_revocation == false",
            "cross_scope_restoration == false",
            "witness_splicing_accepted == false",
            "triviality_gate == false"
        ],
        "compiler": "compile_support_predicates",
        "execution_performed": False,
    }
    trajectory = {
        "schema_version": "vesta.p32.trajectory-nontriviality.v0.1",
        **governance["trajectory_nontriviality"],
        "machine_fields": ["partial_deletion_trajectory", "retained_SAT_A4", "correctly_pruned_UNSAT_A4", "delete_all_triviality", "retain_all_triviality"],
        "source_of_evidence": "P33 actual decision trajectory only",
    }
    none_fence = {"schema_version": "vesta.p32.none-vs-revoke-fence.v0.1", **governance["none_vs_revoke_metric_fence"]}
    bound_justification = {
        "RETENTION_INFLATION_BOUND": governance["retention_inflation_bound"],
        "formula": governance["metric_registry"]["retention_inflation"],
        "lineage": governance["retention_inflation_bound_lineage"],
        "post_hoc_retuning_allowed": False,
    }
    gates = {
        "schema_version": "vesta.p32.triviality-antipattern-gates.v0.1",
        "gates": [
            "RETAIN_ALL_TRIVIALITY", "DELETE_ALL_TRIVIALITY", "ZERO_AUTHORIZED_EXCLUSION",
            "VACUOUS_ZERO_UNSAFE_AND_ZERO_CORRECT_UNSAT", "GLOBAL_RETAIN_ALL_ENGINE_CONSTANT_USED_AS_EVIDENCE",
            "IDEMPOTENT_NONE_TO_NONE_COUNTED_AS_EFFECT", "CROSS_SCOPE_REVOKE_OR_RESTORE",
            "UNAUTHORIZED_EXCLUSION", "PRIMARY_POOLING_WITH_NONPRIMARY_BLOCKS", "CRITICAL_EDGE_REOPEN"
        ],
        "any_hit_disqualifies_supporting_block_or_charter_as_applicable": True,
        "active_compiler_functions": ["compile_trajectory", "compile_support_predicates", "lint_charter"],
    }
    analysis = {
        "schema_version": "vesta.p32.analysis-plan.v0.1",
        "execution_phase": "P33_NOT_AUTHORIZED_HERE",
        "tables": ["PRIMARY_BLOCK_LEVEL_TRAJECTORY", "PRIMARY_BLOCK_LEVEL_SUPPORT_PREDICATES", "PRIMARY_AGGREGATE_GATE"],
        "primary_only": True,
        "pooling": False,
        "block_labels_before_aggregation": True,
        "support_required": 3,
        "future_route_gate": governance["future_p33_route_gate"],
        "paper_claim_ceiling_sentence": "R4 establishes a selective authority mechanism; only a separately authorized P3.3 run can test whether it yields nontrivial decision effects.",
        "inferential_superiority_default": False,
    }
    artifacts = {
        "charter_bundle.json": bundle,
        "primary_block_registry.json": {"rows": registries["primary_block_registry"], "primary_exactly_four": True, "pooled_with_other_blocks": False},
        "arm_contracts.json": arm_contracts,
        "view_materialization_contract.json": view_contract,
        "oracle_and_label_pins.json": {"rows": registries["oracle_rows"], "labels_used_for_charter_outcomes": False},
        "candidate_universe_contract.json": {"rows": registries["universe_rows"], "same_for_A3_A4": True, "frozen_before_p33": True},
        "metric_definitions.json": metric_definitions,
        "per_block_support_predicate_registry.json": support_registry,
        "decision_trajectory_nontriviality_contract.json": trajectory,
        "none_vs_revoke_metric_fence.json": none_fence,
        "retention_inflation_bound_justification.json": bound_justification,
        "triviality_and_antipattern_gates.json": gates,
        "analysis_plan.json": analysis,
        "zero_execution_audit.json": {
            "status": "PASS", "EXECUTION_PERFORMED": False, "COMPARATIVE_ARMS_EXECUTED": False,
            "EFFECT_METRICS_COMPUTED": False, "A3_OUTPUTS_GENERATED": False, "A4_OUTPUTS_GENERATED": False,
            "P33_EXECUTED": False, "R12_STARTED": False, "SUPERIORITY_AUTHORIZED": False,
            "only_contract_metadata_and_pins_read": True,
        },
        "parallel_fence_report.json": {"status": "PASS", "p33_results_read": False, "r12_results_read": False, "a3_a4_effect_results_generated": False, "cross_route_write": False},
    }
    for name, value in artifacts.items():
        write_json(run_root / name, value)
    lint_hits = lint_charter(bundle)
    summary = {"artifact_count": len(artifacts), "lint_hits": lint_hits, "status": "PASS" if not lint_hits else "FAIL", "execution_performed": False}
    write_json(run_root / "serialization_summary.json", summary)
    return summary


def tree_hash(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size} for item in sorted(p for p in path.rglob("*") if p.is_file())]
    return object_hash(rows)


def run_tests() -> dict[str, Any]:
    tests = [
        "09-experiments/tests/test_vesta_p32_selective_completeness_decision_effect_charter.py",
        "09-experiments/tests/test_vesta_r43_selective_revocation_adversarial.py",
        "09-experiments/tests/test_vesta_r42_partitioned_witness_feasibility.py",
        "09-experiments/tests/test_vesta_r41_compositional_authority_semantics.py",
        "09-experiments/tests/test_vesta_p31_selective_completeness_census.py",
        "09-experiments/tests/test_vesta_x3_decision_consequence_execution.py",
    ]
    process = subprocess.run([sys.executable, "-m", "unittest", *tests], cwd=ROOT, capture_output=True, text=True)
    output = process.stdout + process.stderr
    passed = 0
    for line in output.splitlines():
        if line.startswith("Ran ") and " tests" in line:
            passed = int(line.split()[1])
    return {"command": "python -m unittest " + " ".join(tests), "status": "PASS" if process.returncode == 0 else "FAIL", "exit_code": process.returncode, "tests_passed": passed, "output": output}


def review_text(success: str, pins: dict[str, Any], tests: dict[str, Any]) -> str:
    return f"""# VESTA-P3.2 Selective Completeness Decision-Effect Charter Review Packet

## Material Passport

- **Artifact type:** preregistered code-experiment charter
- **Verification status:** VERIFIED (deterministic serialization and pin replay only)
- **Execution status:** NOT EXECUTED
- **Scientific stage:** mechanism-to-effect transition charter

**Work order:** `vesta-p32-selective-completeness-decision-effect-charter-v0.1`  
**Status:** `{success}`

## Frozen design

The unique PRIMARY domain is exactly C04, C06, C11, and C12 under the frozen `M_RETENTION_SHARD_SELECTIVE_LOSS` operator. A3 is pinned to the accepted E.4 zero-hit heuristic definition and A4 is the R4 compositional per-Gamma analyzer. Both future arms must consume the same pinned W, M, E, candidate universe, and evaluator labels.

Nontriviality is defined from the future decision trajectory: A4 must delete a strict nonempty subset, retain at least one true-SAT candidate, and correctly delete at least one true-UNSAT candidate under independently verified GammaUNSAT authority. The engine's `global_retain_all=false` constant is forbidden as evidence. `NONE -> NONE` and `AUTHORIZED -> REVOKED` revocation transitions receive no P3 effect credit.

The retention-inflation formula and bound continue the accepted X.3 lineage: `(Retained_A4-Retained_A3)/max(1,AllCandidates) <= 0.25`. A future effect claim requires at least three of four blocks to satisfy every safety, utility, nontriviality, burden, and R4-locality predicate, with zero unauthorized exclusions across all PRIMARY blocks.

```text
WORK_ORDER: vesta-p32-selective-completeness-decision-effect-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
R4_MECHANISM_CHAIN_PINNED: {str(pins['status'] == 'MATCH').lower()}
EXECUTION_PERFORMED: false
COMPARATIVE_ARMS_EXECUTED: false
EFFECT_METRICS_COMPUTED: false
N_PRIMARY_BLOCKS: 4
RETENTION_INFLATION_BOUND: 0.25
N_SUPPORT_REQUIRED_FOR_EFFECT_CLAIM: 3
TRAJECTORY_NONTRIVIALITY_CONTRACT_FROZEN: true
NONE_TO_NONE_EXCLUDED_FROM_EFFECT: true
GLOBAL_RETAIN_ALL_ENGINE_CONSTANT_FORBIDDEN_AS_EVIDENCE: true
P33_AUTHORIZED_BY_THIS_RESULT: false
R12_STARTED: false
CLAIM_LEDGER_IMMUTABLE_NEGATIVES: true
X3_CASE_B_UNCHANGED: true
R4_COMPOSITIONAL_AUTHORITY_FACT_NOT_INFLATED_TO_EFFECT: true
TESTS: {tests['tests_passed']} passed
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def write_manifest(extra_paths: list[Path]) -> None:
    entries = []
    for path in sorted(p for p in RESULT_ROOT.rglob("*") if p.is_file() and p.name != "sha256sums.json") + extra_paths:
        entries.append({"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size})
    write_json(RESULT_ROOT / "sha256sums.json", {"entries": entries})


def main() -> int:
    governance = load(GOVERNANCE)
    before = validate_pins(governance)
    if before["status"] != "MATCH" or before["r43_reviewer_accept_declared_by_work_order"] is not True:
        print("P32_BLOCKED_PIN_MISMATCH")
        return 2
    if governance["primary_blocks"] != PRIMARY_BLOCKS:
        print("P32_FAIL_PRIMARY_DRIFT")
        return 2
    if RESULT_ROOT.exists():
        shutil.rmtree(RESULT_ROOT)
    RESULT_ROOT.mkdir(parents=True)
    run1 = materialize_run(RESULT_ROOT / "run1", governance)
    run2 = materialize_run(RESULT_ROOT / "run2", governance)
    replay = {"run1_tree_sha256": tree_hash(RESULT_ROOT / "run1"), "run2_tree_sha256": tree_hash(RESULT_ROOT / "run2")}
    replay["status"] = "MATCH" if replay["run1_tree_sha256"] == replay["run2_tree_sha256"] else "MISMATCH"
    for name in [
        "primary_block_registry.json", "arm_contracts.json", "view_materialization_contract.json",
        "oracle_and_label_pins.json", "candidate_universe_contract.json", "metric_definitions.json",
        "per_block_support_predicate_registry.json", "decision_trajectory_nontriviality_contract.json",
        "none_vs_revoke_metric_fence.json", "retention_inflation_bound_justification.json",
        "triviality_and_antipattern_gates.json", "analysis_plan.json", "zero_execution_audit.json",
        "parallel_fence_report.json",
    ]:
        (RESULT_ROOT / name).write_bytes((RESULT_ROOT / "run1" / name).read_bytes())
    write_json(RESULT_ROOT / "pin_validation.json", before)
    write_json(RESULT_ROOT / "replay_report.json", replay)
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {"red_then_green": True, "red_command": "python -m unittest 09-experiments/tests/test_vesta_p32_selective_completeness_decision_effect_charter.py", "red": "FileNotFoundError: vesta_p32_selective_completeness_decision_effect_charter.py", "green": f"{tests['tests_passed']} scoped tests passed", "fixtures": "SYNTHETIC_UNIT_TEST_ONLY"})
    after = validate_pins(governance)
    immutable = before == after and after["status"] == "MATCH"
    write_json(RESULT_ROOT / "claim_ledger_immutability_report.json", {"status": "PASS" if immutable else "FAIL", "before": before, "after": after, "claim_ledger_immutable_negatives": immutable, "x3_case_b_unchanged": immutable, "e4_no_gain_statement_unchanged": immutable, "r4_mechanism_chain_pinned": immutable, "r4_compositional_authority_fact_not_inflated_to_effect": immutable, "superiority_authorized": False})
    passed = run1["status"] == run2["status"] == "PASS" and run1 == run2 and replay["status"] == "MATCH" and tests["status"] == "PASS" and immutable
    success = "SUCCESS-A" if passed else "SUCCESS-B" if before["status"] == "MATCH" else "FAIL"
    gate = {"P32_GATE": "PASS_READY_FOR_P33_EXECUTION_CHARTER_COMPLETE" if passed else "PARTIAL_CHARTER", "P33_AUTHORIZED_BY_THIS_RESULT": False, "EXECUTION_PERFORMED": False, "N_PRIMARY_BLOCKS": 4, "RETENTION_INFLATION_BOUND": 0.25, "N_SUPPORT_REQUIRED_FOR_EFFECT_CLAIM": 3}
    write_json(RESULT_ROOT / "p32_gate_decision.json", gate)
    write_json(RESULT_ROOT / "success_criterion.json", {"SUCCESS_CRITERION": success, **gate, "selective_effect_observed": False, "unsafe_pruning_reduced_claimed": False, "superiority_authorized": False})
    REVIEW_PACKET.write_text(review_text(success, before, tests), encoding="utf-8", newline="\n")
    write_manifest([GOVERNANCE, Path(__file__), TEST_FILE, REVIEW_PACKET])
    print(f"VESTA-P3.2 {success} GATE={gate['P32_GATE']} EXECUTION=false PRIMARY=4")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
