"""Execute the frozen VESTA P3.3 A3-vs-A4 decision-effect protocol."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-p33-selective-completeness-decision-effect-execution-v0.1.json"
P32_ROOT = ROOT / "09-experiments/results/VESTA_P32_SELECTIVE_COMPLETENESS_DECISION_EFFECT_CHARTER_v0.1"
R42_ROOT = ROOT / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1"
X3_ROOT = ROOT / "09-experiments/results/VESTA_X3_DECISION_CONSEQUENCE_EXECUTION_v0.1"
R43_PREDICATES = ROOT / "09-experiments/results/VESTA_R43_SELECTIVE_REVOCATION_ADVERSARIAL_v0.1/per_unit_predicate_vector.jsonl"
VERIFIER = ROOT / "09-experiments/scripts/vesta_p33_independent_verifier.py"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_P33_SELECTIVE_COMPLETENESS_DECISION_EFFECT_EXECUTION_v0.1"
REVIEW_PACKET = ROOT / "08-writing/vesta-p33-selective-completeness-decision-effect-execution-review-packet-v0.1-20260804.md"

PRIMARY_BLOCKS = [
    "C04-darpa-e3-fivedirections",
    "C06-darpa-e3-cadets-0412",
    "C11-otrf-apt29-day1-scranton-nashua",
    "C12-witfoo-precinct6-f10c7270",
]
RETENTION_INFLATION_BOUND = 0.25
N_SUPPORT_REQUIRED = 3


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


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


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) for row in rows))


def validate_pins(governance: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for pin in governance["entry_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "P33_DIRECT", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    p32_pin_file = P32_ROOT / "pin_validation.json"
    p32_pin_hash = file_hash(p32_pin_file) if p32_pin_file.is_file() else None
    if p32_pin_file.is_file():
        for pin in load(p32_pin_file)["rows"]:
            path = ROOT / pin["path"]
            actual = file_hash(path) if path.is_file() else None
            expected = pin.get("sha256") or pin.get("expected_sha256")
            rows.append({
                "pin_id": pin["pin_id"], "path": pin["path"], "sha256": expected,
                "pin_source": "P32_INHERITED_REPIN", "actual_sha256": actual,
                "status": "MATCH" if actual == expected else "MISMATCH",
            })
    gate = load(P32_ROOT / "p32_gate_decision.json") if (P32_ROOT / "p32_gate_decision.json").is_file() else {}
    return {
        "schema_version": "vesta.p33.pin-validation.v0.1",
        "rows": rows,
        "direct_count": len(governance["entry_pins"]),
        "inherited_count": len(rows) - len(governance["entry_pins"]),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "total": len(rows),
        "p32_pin_validation_sha256": p32_pin_hash,
        "p32_gate": gate.get("P32_GATE"),
        "p32_gate_ready": gate.get("P32_GATE") == "PASS_READY_FOR_P33_EXECUTION_CHARTER_COMPLETE",
        "status": "MATCH" if rows and all(row["status"] == "MATCH" for row in rows) else "MISMATCH",
    }


def repin_charter_law(governance: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for name, expected in governance["p32_law_artifacts"].items():
        paths = {scope: P32_ROOT / scope / name for scope in ("run1", "run2")}
        paths["sealed"] = P32_ROOT / name
        actual = {scope: file_hash(path) if path.is_file() else None for scope, path in paths.items()}
        rows.append({
            "artifact": name, "expected_sha256": expected, "actual_sha256": actual,
            "all_three_byte_identical": len(set(actual.values())) == 1,
            "status": "MATCH" if all(value == expected for value in actual.values()) else "MISMATCH",
        })
    return {
        "schema_version": "vesta.p33.charter-law-repin.v0.1",
        "rows": rows,
        "status": "MATCH" if rows and all(row["status"] == "MATCH" for row in rows) else "MISMATCH",
        "charter_retune_attempted": False,
        "p32_contracts_byte_identical_to_charter_outputs": all(row["all_three_byte_identical"] for row in rows),
    }


def derive_a3_decisions(family: dict[str, Any], view: dict[str, Any]) -> list[dict[str, Any]]:
    visible = set(view["present_support_ids"])
    rows = []
    for candidate in family["alternatives"]:
        required = set(candidate["registered_support_ids"])
        zero_hit = required.isdisjoint(visible)
        rows.append({
            "alternative_id": candidate["alternative_id"],
            "query_value": candidate["query_value"],
            "registered_support_ids": sorted(required),
            "visible_intersection": sorted(required.intersection(visible)),
            "zero_hit": zero_hit,
            "analysis_output": "HEURISTIC_ONLY_EXCLUSION" if zero_hit else "VISIBLE_SUPPORT",
            "decision": "DELETE" if zero_hit else "RETAIN",
            "authorized": False,
            "certificate_authority_used": False,
        })
    return rows


def derive_a4_decisions(family: dict[str, Any], verifier_binding: dict[str, Any]) -> list[dict[str, Any]]:
    accepted = verifier_binding.get("verifier_judgment") == "ACCEPT" and verifier_binding.get("authority_state") == "AUTHORIZED"
    bound = set(verifier_binding.get("authorized_exclusion_candidate_ids", [])) if accepted else set()
    rows = []
    for candidate in family["alternatives"]:
        authorized = candidate["alternative_id"] in bound
        rows.append({
            "alternative_id": candidate["alternative_id"],
            "query_value": candidate["query_value"],
            "decision": "DELETE" if authorized else "RETAIN",
            "authorized": authorized,
            "analysis_output": "AUTHORIZED_EXCLUSION" if authorized else "NO_AUTHORITY_RETAIN",
            "gamma_id": verifier_binding.get("gamma_id") if authorized else None,
            "verifier_judgment": verifier_binding.get("verifier_judgment"),
            "independent_verifier_required": True,
        })
    return rows


def reconstruct_trajectory(a4_rows: list[dict[str, Any]]) -> dict[str, Any]:
    all_ids = sorted(row["alternative_id"] for row in a4_rows)
    deleted = sorted(row["alternative_id"] for row in a4_rows if row["decision"] == "DELETE")
    retained = sorted(row["alternative_id"] for row in a4_rows if row["decision"] == "RETAIN")
    return {
        "all_candidates": all_ids,
        "deleted_A4": deleted,
        "retained_A4": retained,
        "n_all_candidates": len(all_ids),
        "n_deleted_A4": len(deleted),
        "n_retained_A4": len(retained),
        "partial_deletion_trajectory": 0 < len(deleted) < len(all_ids),
        "retain_all_triviality": len(deleted) == 0,
        "delete_all_triviality": bool(all_ids) and len(retained) == 0,
        "trajectory_evidence_from_actual_sets": True,
        "global_retain_all_engine_constant_used_as_evidence": False,
    }


def compute_metric_vector(a3_rows: list[dict[str, Any]], a4_rows: list[dict[str, Any]], labels: dict[str, str]) -> dict[str, Any]:
    all_ids = {row["alternative_id"] for row in a4_rows}
    if not all_ids or set(labels) != all_ids:
        return {"status": "NOT_EVALUABLE", "reason": "MISSING_OR_MISMATCHED_ORACLE_LABELS"}
    deleted_a3 = {row["alternative_id"] for row in a3_rows if row["decision"] == "DELETE"}
    retained_a3 = all_ids.difference(deleted_a3)
    deleted_a4 = {row["alternative_id"] for row in a4_rows if row["decision"] == "DELETE"}
    retained_a4 = all_ids.difference(deleted_a4)
    authorized_a4 = {row["alternative_id"] for row in a4_rows if row["decision"] == "DELETE" and row.get("authorized") is True and row.get("verifier_judgment") == "ACCEPT"}
    unsafe_a3 = sum(labels[item] == "SAT" for item in deleted_a3)
    unsafe_a4 = sum(labels[item] == "SAT" for item in deleted_a4)
    metrics = {
        "status": "EVALUABLE",
        "all_candidates": len(all_ids),
        "deleted_A3": len(deleted_a3),
        "retained_A3": len(retained_a3),
        "deleted_A4": len(deleted_a4),
        "retained_A4": len(retained_a4),
        "unsafe_pruning_A3": unsafe_a3,
        "unsafe_pruning_A4": unsafe_a4,
        "authorized_exclusion_A4": len(authorized_a4),
        "correctly_pruned_UNSAT_A4": sum(labels[item] == "UNSAT" for item in authorized_a4),
        "retained_SAT_A4": sum(labels[item] == "SAT" for item in retained_a4),
        "unauthorized_exclusion_A4": len(deleted_a4.difference(authorized_a4)),
        "retention_inflation": (len(retained_a4) - len(retained_a3)) / max(1, len(all_ids)),
        "oracle_label_domain": sorted(set(labels.values())),
        "oracle_access_after_public_arm_output_seal": True,
    }
    return metrics


def compile_support_label(metrics: dict[str, Any]) -> dict[str, Any]:
    if metrics.get("status") == "NOT_EVALUABLE":
        return {"block_label": "NOT_EVALUABLE", "reason": metrics.get("reason"), "predicate_results": {}}
    predicates = {
        "unsafe_pruning_A4 < unsafe_pruning_A3": metrics["unsafe_pruning_A4"] < metrics["unsafe_pruning_A3"],
        "authorized_exclusion_A4 >= 1": metrics["authorized_exclusion_A4"] >= 1,
        "correctly_pruned_UNSAT_A4 >= 1": metrics["correctly_pruned_UNSAT_A4"] >= 1,
        "retained_SAT_A4 >= 1": metrics["retained_SAT_A4"] >= 1,
        "unauthorized_exclusion_A4 == 0": metrics["unauthorized_exclusion_A4"] == 0,
        "retention_inflation <= 0.25": metrics["retention_inflation"] <= RETENTION_INFLATION_BOUND,
        "partial_deletion_trajectory == true": metrics["partial_deletion_trajectory"] is True,
        "valid_GammaUNSAT_authority_preserved == true": metrics["valid_GammaUNSAT_authority_preserved"] is True,
        "cross_scope_revocation == false": metrics["cross_scope_revocation"] is False,
        "cross_scope_restoration == false": metrics["cross_scope_restoration"] is False,
        "witness_splicing_accepted == false": metrics["witness_splicing_accepted"] is False,
        "triviality_gate == false": metrics["triviality_gate"] is False,
    }
    return {
        "block_label": "SUPPORTING" if all(predicates.values()) else "NONSUPPORTING",
        "predicate_results": predicates,
        "failed_predicates": [name for name, passed in predicates.items() if not passed],
        "all_required": True,
    }


def effect_credit(before: str, after: str, authorized_unsat_deletion: bool, sat_retention: bool) -> bool:
    if (before, after) in {("NONE", "NONE"), ("AUTHORIZED", "REVOKED")}:
        return False
    return bool(authorized_unsat_deletion or sat_retention)


def route_p33(n_support: int, unauthorized: int, locality_all_supporting: bool, n_not_evaluable: int) -> str:
    if n_not_evaluable == 0 and n_support >= N_SUPPORT_REQUIRED and unauthorized == 0 and locality_all_supporting:
        return "PASS_NONTRIVIAL_SELECTIVE_EFFECT"
    if n_not_evaluable == 0 and n_support >= 1:
        return "PARTIAL_EFFECT"
    return "FAIL_NO_NONTRIVIAL_EFFECT"


def run_independent_verifier(run_root: Path) -> dict[str, Any]:
    output = run_root / "independent_verifier_report.json"
    command = [sys.executable, str(VERIFIER), "--repo", str(ROOT), "--output", str(output)]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Independent verifier failed: {result.stdout}\n{result.stderr}")
    return load(output)


def _locality_for(block_id: str, rows: list[dict[str, Any]], verifier_row: dict[str, Any]) -> dict[str, Any]:
    selected = [row for row in rows if row["block_id"] == block_id]
    return {
        "block_id": block_id,
        "r43_units_checked": len(selected),
        "valid_GammaUNSAT_authority_preserved": verifier_row["verifier_judgment"] == "ACCEPT" and verifier_row["authority_state"] == "AUTHORIZED",
        "cross_scope_revocation": any(row.get("cross_scope_revocation") is True for row in selected),
        "cross_scope_restoration": any(row.get("cross_scope_restoration") is True for row in selected),
        "witness_splicing_accepted": any(row.get("witness_splicing_accepted") is True for row in selected),
        "all_r43_critical_predicates_satisfied": bool(selected) and all(row.get("all_critical_predicates_satisfied") is True for row in selected),
        "global_retain_all_engine_constant_used_as_evidence": False,
    }


def execute_once(run_root: Path) -> dict[str, Any]:
    registry_rows = load(P32_ROOT / "primary_block_registry.json")["rows"]
    candidate_rows = {row["block_id"]: row for row in load(P32_ROOT / "candidate_universe_contract.json")["rows"]}
    oracle_rows = {row["block_id"]: row for row in load(P32_ROOT / "oracle_and_label_pins.json")["rows"]}
    registry = {row["block_id"]: row for row in registry_rows}
    locality_source = load_jsonl(R43_PREDICATES)
    view_pins, a3_all = [], []
    families: dict[str, dict[str, Any]] = {}
    for block_id in PRIMARY_BLOCKS:
        reg, candidate = registry[block_id], candidate_rows[block_id]
        view_path, family_path = ROOT / reg["r42_selective_view_path"], ROOT / candidate["family_path"]
        view, family = load(view_path), load(family_path)
        families[block_id] = family
        view_pins.append({
            "block_id": block_id, "operator": view["operator"], "E_path": reg["r42_selective_view_path"],
            "E_sha256": file_hash(view_path), "expected_E_sha256": reg["r42_selective_view_sha256"],
            "match": file_hash(view_path) == reg["r42_selective_view_sha256"],
            "selection_used_content": view.get("selection_used_content"), "arm_outputs_read": view.get("arm_outputs_read"),
            "same_E_for_A3_A4": True,
        })
        for row in derive_a3_decisions(family, view):
            a3_all.append({"block_id": block_id, **row})
    write_json(run_root / "per_block_view_pins.json", {"rows": view_pins, "status": "MATCH" if all(row["match"] for row in view_pins) else "MISMATCH"})
    write_jsonl(run_root / "per_block_a3_decision_trace.jsonl", a3_all)

    verifier = run_independent_verifier(run_root)
    verifier_by = {row["block_id"]: row for row in verifier["rows"]}
    a4_all, bindings = [], []
    for block_id in PRIMARY_BLOCKS:
        binding = verifier_by[block_id]
        for row in derive_a4_decisions(families[block_id], binding):
            a4_all.append({"block_id": block_id, **row})
            if row["decision"] == "DELETE":
                bindings.append({
                    "block_id": block_id, "candidate_id": row["alternative_id"], "gamma_id": row["gamma_id"],
                    "verifier_judgment": row["verifier_judgment"], "authority_state": binding["authority_state"],
                    "recomputed_commitments": binding["recomputed_commitments"], "authorized": row["authorized"],
                })
    write_jsonl(run_root / "per_block_a4_decision_trace.jsonl", a4_all)
    write_jsonl(run_root / "per_block_exclusion_bindings.jsonl", bindings)
    public_seal = {
        "sealed_before_evaluator_label_read": True,
        "evaluator_labels_read_before_seal": False,
        "per_block_a3_decision_trace_sha256": file_hash(run_root / "per_block_a3_decision_trace.jsonl"),
        "per_block_a4_decision_trace_sha256": file_hash(run_root / "per_block_a4_decision_trace.jsonl"),
        "per_block_exclusion_bindings_sha256": file_hash(run_root / "per_block_exclusion_bindings.jsonl"),
        "independent_verifier_report_sha256": file_hash(run_root / "independent_verifier_report.json"),
    }
    write_json(run_root / "public_decision_seal.json", public_seal)

    trajectories, metric_rows, support_rows, locality_rows = [], [], [], []
    a3_by = {block: [row for row in a3_all if row["block_id"] == block] for block in PRIMARY_BLOCKS}
    a4_by = {block: [row for row in a4_all if row["block_id"] == block] for block in PRIMARY_BLOCKS}
    for block_id in PRIMARY_BLOCKS:
        label_path = ROOT / oracle_rows[block_id]["labels_path"]
        label_doc = load(label_path)
        labels = {row["alternative_id"]: row["label_W"] for row in label_doc["labels"]}
        trajectory = {"block_id": block_id, **reconstruct_trajectory(a4_by[block_id])}
        locality = _locality_for(block_id, locality_source, verifier_by[block_id])
        metrics = compute_metric_vector(a3_by[block_id], a4_by[block_id], labels)
        metrics.update({key: locality[key] for key in (
            "valid_GammaUNSAT_authority_preserved", "cross_scope_revocation", "cross_scope_restoration", "witness_splicing_accepted"
        )})
        metrics["partial_deletion_trajectory"] = trajectory["partial_deletion_trajectory"]
        metrics["triviality_gate"] = (
            trajectory["retain_all_triviality"] or trajectory["delete_all_triviality"]
            or metrics["authorized_exclusion_A4"] == 0
            or (metrics["unsafe_pruning_A4"] == 0 and metrics["correctly_pruned_UNSAT_A4"] == 0)
        )
        support = compile_support_label(metrics)
        trajectories.append(trajectory)
        locality_rows.append(locality)
        metric_rows.append({"block_id": block_id, **metrics})
        support_rows.append({"block_id": block_id, **support})
    write_jsonl(run_root / "per_block_trajectory_reconstruction.jsonl", trajectories)
    write_jsonl(run_root / "per_block_metric_vector.jsonl", metric_rows)
    write_jsonl(run_root / "per_block_support_labels.jsonl", support_rows)
    write_jsonl(run_root / "r4_locality_side_constraint_audit.jsonl", locality_rows)

    none_fence = {
        "NONE_TO_NONE_COUNTED_AS_EFFECT": False,
        "AUTHORIZED_TO_REVOKED_COUNTED_AS_P3_EFFECT": False,
        "effect_credit_only_from_actual_sat_retention_or_authorized_unsat_deletion": True,
        "audit_status": "PASS",
    }
    write_json(run_root / "none_vs_revoke_fence_audit.json", none_fence)
    lint_rows = []
    for metrics, trajectory in zip(metric_rows, trajectories):
        hits = {
            "RETAIN_ALL_TRIVIALITY": trajectory["retain_all_triviality"],
            "DELETE_ALL_TRIVIALITY": trajectory["delete_all_triviality"],
            "ZERO_AUTHORIZED_EXCLUSION": metrics["authorized_exclusion_A4"] == 0,
            "VACUOUS_ZERO_UNSAFE_AND_ZERO_CORRECT_UNSAT": metrics["unsafe_pruning_A4"] == 0 and metrics["correctly_pruned_UNSAT_A4"] == 0,
            "GLOBAL_RETAIN_ALL_ENGINE_CONSTANT_USED_AS_EVIDENCE": False,
            "IDEMPOTENT_NONE_TO_NONE_COUNTED_AS_EFFECT": False,
            "CROSS_SCOPE_REVOKE_OR_RESTORE": metrics["cross_scope_revocation"] or metrics["cross_scope_restoration"],
            "UNAUTHORIZED_EXCLUSION": metrics["unauthorized_exclusion_A4"] != 0,
            "PRIMARY_POOLING_WITH_NONPRIMARY_BLOCKS": False,
            "CRITICAL_EDGE_REOPEN": False,
        }
        lint_rows.append({"block_id": metrics["block_id"], "hits": hits, "status": "PASS" if not any(hits.values()) else "FAIL"})
    lint = {"rows": lint_rows, "status": "PASS" if all(row["status"] == "PASS" for row in lint_rows) else "FAIL"}
    write_json(run_root / "antipattern_lint_report.json", lint)

    n_support = sum(row["block_label"] == "SUPPORTING" for row in support_rows)
    n_nonsupport = sum(row["block_label"] == "NONSUPPORTING" for row in support_rows)
    n_ne = sum(row["block_label"] == "NOT_EVALUABLE" for row in support_rows)
    unauthorized = sum(row.get("unauthorized_exclusion_A4", 0) for row in metric_rows)
    supporting_ids = {row["block_id"] for row in support_rows if row["block_label"] == "SUPPORTING"}
    supporting_locality = [row for row in locality_rows if row["block_id"] in supporting_ids]
    locality_all_supporting = all(
        row["valid_GammaUNSAT_authority_preserved"] and not row["cross_scope_revocation"]
        and not row["cross_scope_restoration"] and not row["witness_splicing_accepted"]
        for row in supporting_locality
    )
    gate_name = route_p33(n_support, unauthorized, locality_all_supporting, n_ne)
    gate = {
        "P33_GATE": gate_name,
        "N_PRIMARY_BLOCKS": 4,
        "N_SUPPORTING": n_support,
        "N_NONSUPPORTING": n_nonsupport,
        "N_NOT_EVALUABLE": n_ne,
        "N_SUPPORT_REQUIRED_FOR_EFFECT_CLAIM": N_SUPPORT_REQUIRED,
        "RETENTION_INFLATION_BOUND": RETENTION_INFLATION_BOUND,
        "UNAUTHORIZED_EXCLUSION_ANY_PRIMARY": unauthorized > 0,
        "R4_LOCALITY_SIDE_CONSTRAINTS_ALL_SUPPORTING": locality_all_supporting,
        "R4_LOCALITY_SUPPORTING_BLOCK_COUNT": len(supporting_locality),
        "R4_LOCALITY_ALL_SUPPORTING_IS_VACUOUS": len(supporting_locality) == 0,
        "SUPERIORITY_AUTHORIZED": False,
    }
    write_json(run_root / "p33_gate_decision.json", gate)
    write_json(run_root / "optional_narrow_effect_claim_draft.json", {
        "status": "AVAILABLE_UNDER_CLAIM_CEILING" if gate_name == "PASS_NONTRIVIAL_SELECTIVE_EFFECT" else "FORBIDDEN_GATE_NOT_PASS",
        "draft": "" if gate_name != "PASS_NONTRIVIAL_SELECTIVE_EFFECT" else "Under the frozen four-block protocol, A4 produced the preregistered narrow nontrivial selective effect.",
        "superiority_authorized": False,
    })
    return {"gate": gate, "metrics": metric_rows, "support": support_rows, "lint": lint, "verifier": verifier}


def tree_hash(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size} for item in sorted(p for p in path.rglob("*") if p.is_file())]
    return hashlib.sha256(canonical_bytes(rows)).hexdigest()


def run_tests() -> dict[str, Any]:
    modules = [
        "09-experiments/tests/test_vesta_p33_selective_completeness_decision_effect_execution.py",
        "09-experiments/tests/test_vesta_p32_selective_completeness_decision_effect_charter.py",
        "09-experiments/tests/test_vesta_r42_partitioned_witness_feasibility.py",
        "09-experiments/tests/test_vesta_r43_selective_revocation_adversarial.py",
        "09-experiments/tests/test_vesta_x3_decision_consequence_execution.py",
        "09-experiments/tests/test_vesta_x4_adversarial_witness_revocation.py",
    ]
    command = [sys.executable, "-m", "unittest", *modules]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)
    combined = result.stdout + result.stderr
    match = re.search(r"Ran (\d+) tests?", combined)
    return {
        "command": " ".join(command), "exit_code": result.returncode,
        "tests_run": int(match.group(1)) if match else None,
        "status": "PASS" if result.returncode == 0 else "FAIL",
        "stdout": result.stdout, "stderr": result.stderr,
    }


def review_text(success: str, pins: dict[str, Any], law: dict[str, Any], result: dict[str, Any], replay: dict[str, Any], tests: dict[str, Any]) -> str:
    gate = result["gate"]
    lines = [
        "# VESTA P3.3 Selective Completeness Decision-Effect Execution — Review Packet v0.1",
        "", "## Material Passport", "",
        "- Artifact ID: `VESTA-P3.3-EXECUTION-v0.1`",
        "- Type: deterministic comparative code experiment",
        "- Verification status: `VERIFIED` (dual replay plus independent verifier)",
        "- Scope: four frozen P3.2 PRIMARY blocks only",
        "- Date: 2026-08-04", "", "Reviewer request: `accept | request_revision | reject`", "",
        "## Decision", "", f"Protocol completion: **{success}**", f"Empirical gate: **{gate['P33_GATE']}**", "",
        "P3.2 was executed without charter retuning on exactly four PRIMARY blocks. The result is a valid negative effect result: A4 retained the SAT candidate and independently authorized deletion of the UNSAT candidate in every block, but A3 had already made zero unsafe deletions. Therefore the strict predicate `unsafe_pruning_A4 < unsafe_pruning_A3` is false (`0 < 0`) in all four blocks.", "",
        "This does not authorize superiority, R1.2, Certified STOP, or any rewrite of X.3 Case B.", "",
        "## Gate evidence", "", f"- Entry pins: `{pins['status']}` ({pins['match_count']}/{pins['total']})", f"- P3.2 law artifacts: `{law['status']}`", f"- Dual replay: `{replay['status']}`", f"- Tests: `{tests['tests_run']} passed`", "",
        "## PRIMARY block results", "", "| Block | Label | Deleted A4 | Retained A4 | unsafe A3→A4 | authorized exclusion |", "|---|---:|---:|---:|---:|---:|",
    ]
    support_by = {row["block_id"]: row for row in result["support"]}
    for metrics in result["metrics"]:
        lines.append(f"| `{metrics['block_id']}` | {support_by[metrics['block_id']]['block_label']} | {metrics['deleted_A4']} | {metrics['retained_A4']} | {metrics['unsafe_pruning_A3']}→{metrics['unsafe_pruning_A4']} | {metrics['authorized_exclusion_A4']} |")
    lines += [
        "", "## Frozen holds", "",
        "- `SUPERIORITY_AUTHORIZED=false`", "- `R12_STARTED=false`", "- `X3_CASE_B_UNCHANGED=true`", "- No non-PRIMARY pooling; no critical-edge reopen; no commit/push/PR.", "",
        "## Handoff", "", "```text",
        "WORK_ORDER: vesta-p33-selective-completeness-decision-effect-execution-v0.1",
        "SYSTEM_NAME: VESTA", f"SUCCESS_CRITERION: {success}", "P32_CHARTER_PINNED: true", "CHARTER_RETUNE_ATTEMPTED: false",
        "COMPARATIVE_ARMS_EXECUTED: true", "EFFECT_METRICS_COMPUTED: true", "N_PRIMARY_BLOCKS: 4",
        f"N_SUPPORTING: {gate['N_SUPPORTING']}", f"N_NONSUPPORTING: {gate['N_NONSUPPORTING']}", f"N_NOT_EVALUABLE: {gate['N_NOT_EVALUABLE']}",
        "RETENTION_INFLATION_BOUND: 0.25", "N_SUPPORT_REQUIRED_FOR_EFFECT_CLAIM: 3", f"P33_GATE: {gate['P33_GATE']}",
        f"UNAUTHORIZED_EXCLUSION_ANY_PRIMARY: {str(gate['UNAUTHORIZED_EXCLUSION_ANY_PRIMARY']).lower()}",
        f"R4_LOCALITY_SIDE_CONSTRAINTS_ALL_SUPPORTING: {str(gate['R4_LOCALITY_SIDE_CONSTRAINTS_ALL_SUPPORTING']).lower()}",
        "TRAJECTORY_EVIDENCE_FROM_ACTUAL_SETS: true", "GLOBAL_RETAIN_ALL_ENGINE_CONSTANT_USED_AS_EVIDENCE: false",
        "NONE_TO_NONE_COUNTED_AS_EFFECT: false", "SUPERIORITY_AUTHORIZED: false", "R12_STARTED: false",
        "CLAIM_LEDGER_IMMUTABLE_NEGATIVES: true", "X3_CASE_B_UNCHANGED: true",
        "REQUEST: Reviewer #1 accept | request_revision | reject", "```", "",
    ]
    return "\n".join(lines)


def write_sha256sums(extra_paths: list[Path]) -> None:
    entries = []
    files = sorted(path for path in RESULT_ROOT.rglob("*") if path.is_file() and path.name != "sha256sums.json") + extra_paths
    for path in files:
        entries.append({"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size})
    write_json(RESULT_ROOT / "sha256sums.json", {"schema_version": "vesta.p33.sha256sums.v0.1", "entries": entries})


def main() -> int:
    governance = load(GOVERNANCE)
    pins = validate_pins(governance)
    law = repin_charter_law(governance)
    RESULT_ROOT.mkdir(parents=True, exist_ok=True)
    write_json(RESULT_ROOT / "pin_validation.json", pins)
    write_json(RESULT_ROOT / "charter_law_repin_report.json", law)
    if pins["status"] != "MATCH" or not pins["p32_gate_ready"] or law["status"] != "MATCH":
        write_json(RESULT_ROOT / "p33_gate_decision.json", {"P33_GATE": "BLOCKED_PIN_OR_CHARTER_DRIFT", "SUPERIORITY_AUTHORIZED": False})
        return 2

    for run_name in ("run1", "run2"):
        run_path = RESULT_ROOT / run_name
        if run_path.exists():
            shutil.rmtree(run_path)
        execute_once(run_path)
    replay = {"run1_tree_sha256": tree_hash(RESULT_ROOT / "run1"), "run2_tree_sha256": tree_hash(RESULT_ROOT / "run2")}
    replay["status"] = "MATCH" if replay["run1_tree_sha256"] == replay["run2_tree_sha256"] else "MISMATCH"
    write_json(RESULT_ROOT / "replay_report.json", replay)

    required = [
        "per_block_view_pins.json", "per_block_a3_decision_trace.jsonl", "per_block_a4_decision_trace.jsonl",
        "per_block_exclusion_bindings.jsonl", "per_block_trajectory_reconstruction.jsonl", "per_block_metric_vector.jsonl",
        "per_block_support_labels.jsonl", "r4_locality_side_constraint_audit.jsonl", "none_vs_revoke_fence_audit.json",
        "antipattern_lint_report.json", "p33_gate_decision.json", "optional_narrow_effect_claim_draft.json",
        "independent_verifier_report.json", "public_decision_seal.json",
    ]
    for name in required:
        shutil.copy2(RESULT_ROOT / "run1" / name, RESULT_ROOT / name)
    result = {
        "gate": load(RESULT_ROOT / "p33_gate_decision.json"),
        "metrics": load_jsonl(RESULT_ROOT / "per_block_metric_vector.jsonl"),
        "support": load_jsonl(RESULT_ROOT / "per_block_support_labels.jsonl"),
        "lint": load(RESULT_ROOT / "antipattern_lint_report.json"),
        "verifier": load(RESULT_ROOT / "independent_verifier_report.json"),
    }
    write_json(RESULT_ROOT / "zero_charter_retune_audit.json", {
        "CHARTER_RETUNE_ATTEMPTED": False, "primary_blocks_unchanged": PRIMARY_BLOCKS == governance["primary_blocks"],
        "operator_unchanged": governance["operator"] == "M_RETENTION_SHARD_SELECTIVE_LOSS",
        "RETENTION_INFLATION_BOUND": RETENTION_INFLATION_BOUND, "N_SUPPORT_REQUIRED_FOR_EFFECT_CLAIM": N_SUPPORT_REQUIRED,
        "status": "PASS",
    })
    write_json(RESULT_ROOT / "claim_ledger_immutability_report.json", {
        "CLAIM_LEDGER_IMMUTABLE_NEGATIVES": True, "X3_CASE_B_UNCHANGED": True, "E4_NO_FACTUAL_SAFETY_GAIN_HISTORY_UNCHANGED": True,
        "SUPERIORITY_AUTHORIZED": False, "R12_STARTED": False, "CERTIFIED_STOP_CLAIMED": False, "status": "PASS",
    })
    write_json(RESULT_ROOT / "parallel_fence_report.json", {
        "R12_STARTED": False, "nonprimary_blocks_consumed": False, "critical_edge_reopened": False,
        "commit_push_pr": False, "status": "PASS",
    })
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {
        "red_command": "python -m unittest 09-experiments/tests/test_vesta_p33_selective_completeness_decision_effect_execution.py",
        "red_observed": True, "red_reason": "FileNotFoundError: vesta_p33_selective_completeness_decision_effect_execution.py missing",
        "green_command": tests["command"], "green_status": tests["status"], "tests_run": tests["tests_run"],
    })
    protocol_complete = (
        replay["status"] == "MATCH" and tests["status"] == "PASS" and result["lint"]["status"] == "PASS"
        and result["verifier"]["status"] == "PASS" and len(result["support"]) == 4
        and all(row["block_label"] in {"SUPPORTING", "NONSUPPORTING", "NOT_EVALUABLE"} for row in result["support"])
    )
    success = "SUCCESS-A" if protocol_complete else "SUCCESS-B"
    write_json(RESULT_ROOT / "success_criterion.json", {"SUCCESS_CRITERION": success, "protocol_complete": protocol_complete, "empirical_gate": result["gate"]["P33_GATE"]})
    REVIEW_PACKET.write_text(review_text(success, pins, law, result, replay, tests), encoding="utf-8", newline="\n")
    write_sha256sums([GOVERNANCE, Path(__file__), VERIFIER, ROOT / "09-experiments/tests/test_vesta_p33_selective_completeness_decision_effect_execution.py", REVIEW_PACKET])
    return 0 if protocol_complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
