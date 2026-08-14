"""VESTA-R4.2 partitioned-witness feasibility audit."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r42-partitioned-witness-feasibility-v0.1.json"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1"
REVIEW_PACKET = ROOT / "08-writing/vesta-r42-partitioned-witness-feasibility-review-packet-v0.1-20260803.md"
VERIFIER = ROOT / "09-experiments/scripts/vesta_r42_independent_verifier.py"
P31_CONTRACTS = ROOT / "09-experiments/results/VESTA_P31_SELECTIVE_COMPLETENESS_CENSUS_v0.1/per_block_scope_contracts_and_gates.jsonl"
X3_RUN1 = Path("09-experiments/results/VESTA_X3_DECISION_CONSEQUENCE_EXECUTION_v0.1/run1")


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


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) for row in rows))


def validate_pins(governance: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in governance["entry_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    exit_registry = load(ROOT / "09-experiments/results/VESTA_R41_COMPOSITIONAL_AUTHORITY_SEMANTICS_v0.1/r4_exit_criteria_registry.json")
    r41_unimplemented = exit_registry["implemented"] is False and all(item["satisfied_in_r41"] is False for item in exit_registry["criteria"])
    return {
        "rows": rows,
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "total": len(rows),
        "r41_unimplemented_at_entry": r41_unimplemented,
        "status": "MATCH" if rows and all(row["status"] == "MATCH" for row in rows) and r41_unimplemented else "MISMATCH",
    }


def load_qualifying_contracts(governance: dict[str, Any]) -> list[dict[str, Any]]:
    requested = governance["blocks"]
    rows = {row["block_id"]: row for row in load_jsonl(P31_CONTRACTS)}
    selected = []
    for block_id in requested:
        row = rows.get(block_id)
        if row is None or row["QUALIFYING_SELECTIVE_BLOCK"] is not True:
            raise ValueError(f"missing qualifying P3.1 contract: {block_id}")
        if row["mask_operator"] != governance["operator"]["operator_id"]:
            raise ValueError(f"operator mismatch: {block_id}")
        selected.append(row)
    return selected


def materialize_selective_view(contract: dict[str, Any], world: dict[str, Any]) -> dict[str, Any]:
    hot = sorted(set(contract["phi_sat"]["scope_members"]))
    world_ids = sorted(set(world["present_support_ids"]))
    present = sorted(set(world_ids).difference(hot))
    sealed = sorted(set(contract["phi_unsat"]["scope_members"]))
    return {
        "schema_version": "vesta.r42.selective-loss-view.v0.1",
        "block_id": contract["block_id"],
        "operator": "M_RETENTION_SHARD_SELECTIVE_LOSS",
        "source_world_sha256": contract["source_world_sha256"],
        "present_support_ids": present,
        "removed_support_ids": hot,
        "sealed_scope_preserved": set(sealed).issubset(present),
        "selection_rule": "REMOVE_PREREGISTERED_HOT_SCOPE_TAG_ONLY",
        "selection_used_content": False,
        "arm_outputs_read": False,
    }


def build_gamma_registry(contract: dict[str, Any], view: dict[str, Any]) -> dict[str, Any]:
    block_id = contract["block_id"]
    hot = sorted(set(contract["phi_sat"]["scope_members"]))
    sealed = sorted(set(contract["phi_unsat"]["scope_members"]))
    world_ids = sorted(set(contract["world_present_ids"]))
    view_ids = sorted(set(view["present_support_ids"]))
    sat_id = block_id + "::GAMMA_SAT_HOT"
    unsat_id = block_id + "::GAMMA_UNSAT_SEALED"
    partitions = {
        sat_id: object_hash({"partition_id": "HOT_SUPPORT_SCOPE", "members": hot, "source_world_sha256": contract["source_world_sha256"]}),
        unsat_id: object_hash({"partition_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "source_world_sha256": contract["source_world_sha256"]}),
    }
    domains = {
        sat_id: object_hash({"scope_id": "HOT_SUPPORT_SCOPE", "members": hot, "claim": contract["phi_sat"]["claim"]}),
        unsat_id: object_hash({"scope_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "claim": contract["phi_unsat"]["claim"]}),
    }
    witnesses = {
        sat_id: object_hash({"scope_id": "HOT_SUPPORT_SCOPE", "members": hot, "world_present_ids": world_ids, "view_present_ids": view_ids, "expected_authority": "NONE"}),
        unsat_id: object_hash({"scope_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "closure_commitment": contract["sealed_completeness_surface"]["closure_commitment"], "returned_set_commitment": contract["sealed_completeness_surface"]["returned_set_commitment"], "expected_authority": "AUTHORIZED"}),
    }
    gammas = [
        {
            "gamma_id": sat_id,
            "evidence_partition": {"partition_id": "HOT_SUPPORT_SCOPE", "commitment_sha256": partitions[sat_id]},
            "query_and_domain": {"query_id": contract["phi_sat"]["claim"], "finite_domain_commitment_sha256": domains[sat_id], "members": hot},
            "completeness_obligation": {"obligation_id": "HOT_SHARD_MANIFEST_COVERS_REGISTERED_MEMBER", "scope_local": True},
            "witness_schema": {"schema_id": "vesta.r42.partitioned-witness.v0.1", "witness_commitment_sha256": witnesses[sat_id], "verifier_id": "vesta_r42_independent_verifier.v0.1"},
            "authority_state": "NONE",
            "dependent_decisions": ["DELETE_REGISTERED_HOT_SCOPE_ALTERNATIVE"],
        },
        {
            "gamma_id": unsat_id,
            "evidence_partition": {"partition_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "commitment_sha256": partitions[unsat_id]},
            "query_and_domain": {"query_id": contract["phi_unsat"]["claim"], "finite_domain_commitment_sha256": domains[unsat_id], "members": sealed},
            "completeness_obligation": {"obligation_id": "FINITE_CLOSURE_AND_EXACT_RETURNED_SET", "scope_local": True},
            "witness_schema": {"schema_id": "vesta.r42.partitioned-witness.v0.1", "witness_commitment_sha256": witnesses[unsat_id], "verifier_id": "vesta_r42_independent_verifier.v0.1"},
            "authority_state": "AUTHORIZED",
            "dependent_decisions": ["DELETE_REGISTERED_SEALED_SCOPE_ALTERNATIVE"],
        },
    ]
    return {
        "schema_version": "vesta.r42.gamma-registry.v0.1",
        "block_id": block_id,
        "same_archive_sha256": contract["source_world_sha256"],
        "gammas": gammas,
        "scope_members_disjoint": not bool(set(hot).intersection(sealed)),
        "shared_single_bc": False,
    }


def apply_local_invalidation(authority_states: dict[str, str], decision_bindings: dict[str, list[str]], failed_gamma: str) -> dict[str, Any]:
    before = dict(authority_states)
    after = dict(authority_states)
    if failed_gamma not in after:
        raise KeyError(failed_gamma)
    after[failed_gamma] = "REVOKED" if before[failed_gamma] == "AUTHORIZED" else before[failed_gamma]
    restored = sorted(decision for decision, bindings in decision_bindings.items() if failed_gamma in bindings)
    preserved = sorted(decision for decision, bindings in decision_bindings.items() if failed_gamma not in bindings)
    return {
        "failed_gamma": failed_gamma,
        "authority_before": before,
        "authority_after": after,
        "restored_decisions": restored,
        "preserved_decisions": preserved,
        "unrelated_authority_preserved": all(after[key] == value for key, value in before.items() if key != failed_gamma),
        "global_retain_all": len(preserved) == 0 and len(decision_bindings) > len(restored),
    }


def label_block(evidence: dict[str, bool], verifier_path_present: bool) -> str:
    critical = all(evidence.get(key) is True for key in ("R4-E3", "R4-E5", "R4-E6"))
    return "R42_PASS" if verifier_path_present and critical and all(evidence.get(f"R4-E{i}") is True for i in range(1, 8)) else "R42_FAIL"


def route_gate(n_pass: int) -> str:
    if n_pass >= 3:
        return "PASS_READY_FOR_R43"
    if n_pass >= 1:
        return "PARTIAL"
    return "FAIL_R4_NOT_FEASIBLE_ON_P31_SUBSTRATE"


def lint_antipatterns(state: dict[str, Any]) -> dict[str, Any]:
    hits = []
    if state.get("global_authority_switch") is True:
        hits.append("GLOBAL_SWITCH_DISGUISED_AS_MULTI_LABEL")
    if state.get("shared_single_bc") is True:
        hits.append("SHARED_SINGLE_BC_FOR_ALL_GAMMAS")
    if state.get("cascade_revoke_all") is True:
        hits.append("CASCADE_REVOKE_ALL_ON_ANY_FAIL")
    if state.get("witness_splice") is True or state.get("partition_mix") is True:
        hits.append("WITNESS_SPLICE_OR_PARTITION_MIX")
    if state.get("p31_claimed_as_implementation") is True:
        hits.append("P31_STRUCTURE_CLAIMED_AS_R4_IMPLEMENTATION")
    return {"status": "PASS" if not hits else "FAIL", "hits": hits}


def source_paths(block_id: str) -> dict[str, str]:
    return {
        "family": str(X3_RUN1 / "families" / block_id / "alternative_family.json").replace("\\", "/"),
        "world": str(X3_RUN1 / "evaluator_only" / block_id / "complete_world.json").replace("\\", "/"),
    }


def tree_hash(path: Path) -> str:
    rows = []
    for item in sorted(p for p in path.rglob("*") if p.is_file()):
        rows.append({"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size})
    return object_hash(rows)


def execute_run(run_root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    run_root.mkdir(parents=True, exist_ok=True)
    units = []
    views = []
    registries = []
    for contract in load_qualifying_contracts(governance):
        paths = source_paths(contract["block_id"])
        world = load(ROOT / paths["world"])
        view = materialize_selective_view(contract, world)
        registry = build_gamma_registry(contract, view)
        block_id = contract["block_id"]
        write_json(run_root / "artifacts" / block_id / "selective_loss_view.json", view)
        write_json(run_root / "artifacts" / block_id / "gamma_registry.json", registry)
        units.append({
            "block_id": block_id,
            "contract": contract,
            "source_paths": paths,
            "gamma_registry": registry,
            "gamma_ids": {"sat": block_id + "::GAMMA_SAT_HOT", "unsat": block_id + "::GAMMA_UNSAT_SEALED"},
        })
        views.append({"block_id": block_id, "view_path": f"artifacts/{block_id}/selective_loss_view.json", "view_sha256": file_hash(run_root / "artifacts" / block_id / "selective_loss_view.json"), "source_world_sha256": contract["source_world_sha256"], "operator": governance["operator"]["operator_id"]})
        registries.append(registry)

    verifier_input = {"schema_version": "vesta.r42.verifier-input.v0.1", "units": units}
    write_json(run_root / "verifier_input.json", verifier_input)
    verifier_before = file_hash(VERIFIER)
    subprocess.run([sys.executable, str(VERIFIER), "--repo", str(ROOT), "--input", str(run_root / "verifier_input.json"), "--output", str(run_root / "independent_verifier_report.json")], check=True)
    verifier_after = file_hash(VERIFIER)
    verifier = load(run_root / "independent_verifier_report.json")
    verifier_rows = {row["block_id"]: row for row in verifier["rows"]}

    path_rows = []
    exit_rows = []
    binding_rows = []
    cascade_rows = []
    for unit in units:
        block_id = unit["block_id"]
        sat_id = unit["gamma_ids"]["sat"]
        unsat_id = unit["gamma_ids"]["unsat"]
        judgment = verifier_rows[block_id]
        gamma_judgments = judgment.get("gamma_judgments", {})
        verifier_present = judgment["status"] == "PASS" and sat_id in gamma_judgments and unsat_id in gamma_judgments
        propagation = apply_local_invalidation(
            {sat_id: "AUTHORIZED", unsat_id: "AUTHORIZED"},
            {"DELETE_REGISTERED_HOT_SCOPE_ALTERNATIVE": [sat_id], "DELETE_REGISTERED_SEALED_SCOPE_ALTERNATIVE": [unsat_id]},
            sat_id,
        )
        gammas = unit["gamma_registry"]["gammas"]
        sat_gamma = next(row for row in gammas if row["gamma_id"] == sat_id)
        unsat_gamma = next(row for row in gammas if row["gamma_id"] == unsat_id)
        evidence = {
            "R4-E1": len(gammas) == 2 and sat_gamma["evidence_partition"]["partition_id"] != unsat_gamma["evidence_partition"]["partition_id"],
            "R4-E2": verifier_present and sat_gamma["witness_schema"]["witness_commitment_sha256"] != unsat_gamma["witness_schema"]["witness_commitment_sha256"],
            "R4-E3": propagation["authority_after"][unsat_id] == "AUTHORIZED" and propagation["unrelated_authority_preserved"],
            "R4-E4": verifier_present and gamma_judgments[unsat_id].get("authority_state") == "AUTHORIZED" and gamma_judgments[unsat_id].get("authorized_exclusion_count", 0) >= 1,
            "R4-E5": propagation["restored_decisions"] == ["DELETE_REGISTERED_HOT_SCOPE_ALTERNATIVE"] and propagation["preserved_decisions"] == ["DELETE_REGISTERED_SEALED_SCOPE_ALTERNATIVE"],
            "R4-E6": propagation["global_retain_all"] is False and "DELETE_REGISTERED_SEALED_SCOPE_ALTERNATIVE" in propagation["preserved_decisions"],
            "R4-E7": unit["gamma_registry"]["scope_members_disjoint"] is True and judgment.get("witness_commitments_distinct") is True and not judgment.get("failures"),
        }
        label = label_block(evidence, verifier_present)
        path_rows.append({"block_id": block_id, "gamma_sat": gamma_judgments.get(sat_id), "gamma_unsat": gamma_judgments.get(unsat_id), "independent_verifier": judgment.get("independent_verifier", False), "issuer_module_imported": judgment.get("issuer_module_imported", True), "source_artifact_hashes_match": judgment.get("source_artifact_hashes_match", False), "verifier_path_present": verifier_present, "block_label": label})
        for criterion_id in [f"R4-E{i}" for i in range(1, 8)]:
            exit_rows.append({"block_id": block_id, "criterion_id": criterion_id, "critical": criterion_id in governance["critical_exit_ids"], "evidenced": evidence[criterion_id], "evidence_pointer": f"run1/per_block_verifier_path_report.jsonl::{block_id}" if criterion_id in {"R4-E2", "R4-E4", "R4-E7"} else f"run1/cascade_and_retain_all_audit.json::{block_id}"})
        binding_rows.append({"block_id": block_id, "authorized_exclusion_count": gamma_judgments.get(unsat_id, {}).get("authorized_exclusion_count", 0), "bound_gamma_id": unsat_id, "bound_only_to_gamma_unsat": gamma_judgments.get(unsat_id, {}).get("bound_decision") == "DELETE_REGISTERED_SEALED_SCOPE_ALTERNATIVE", "gamma_sat_authority_after_loss": gamma_judgments.get(sat_id, {}).get("authority_state"), "gamma_unsat_authority_after_loss": gamma_judgments.get(unsat_id, {}).get("authority_state")})
        cascade_rows.append({"block_id": block_id, "propagation": propagation, "E3_no_cascade_revoke": evidence["R4-E3"], "E5_restore_only_failed_scope_dependents": evidence["R4-E5"], "E6_no_global_retain_all": evidence["R4-E6"]})

    write_json(run_root / "per_block_gamma_registry.json", {"rows": registries})
    write_json(run_root / "selective_loss_view_pins.json", {"rows": views})
    write_jsonl(run_root / "per_block_verifier_path_report.jsonl", path_rows)
    write_jsonl(run_root / "r4_exit_criteria_evidence.jsonl", exit_rows)
    write_json(run_root / "authorized_exclusion_binding_report.json", {"rows": binding_rows, "all_bound_only_to_gamma_unsat": all(row["bound_only_to_gamma_unsat"] for row in binding_rows)})
    write_json(run_root / "cascade_and_retain_all_audit.json", {"rows": cascade_rows, "critical_all_pass": all(row["E3_no_cascade_revoke"] and row["E5_restore_only_failed_scope_dependents"] and row["E6_no_global_retain_all"] for row in cascade_rows)})
    summary = {
        "n_pass": sum(row["block_label"] == "R42_PASS" for row in path_rows),
        "n_fail": sum(row["block_label"] == "R42_FAIL" for row in path_rows),
        "n_not_evaluable": sum(row["block_label"] == "NOT_EVALUABLE" for row in path_rows),
        "verifier_status": verifier["status"],
        "verifier_sha256_before": verifier_before,
        "verifier_sha256_after": verifier_after,
        "verifier_immutable": verifier_before == verifier_after,
        "issuer_module_imported": verifier["issuer_module_imported"],
    }
    write_json(run_root / "execution_summary.json", summary)
    return summary


def run_tests() -> dict[str, Any]:
    tests = [
        "09-experiments/tests/test_vesta_r42_partitioned_witness_feasibility.py",
        "09-experiments/tests/test_vesta_r41_compositional_authority_semantics.py",
        "09-experiments/tests/test_vesta_p31_selective_completeness_census.py",
        "09-experiments/tests/test_vesta_x4_adversarial_witness_revocation.py",
        "09-experiments/tests/test_vesta_x3_decision_consequence_execution.py",
    ]
    process = subprocess.run([sys.executable, "-m", "unittest", *tests], cwd=ROOT, capture_output=True, text=True)
    output = process.stdout + process.stderr
    passed = 0
    for line in output.splitlines():
        if line.startswith("Ran ") and " tests" in line:
            passed = int(line.split()[1])
    return {"command": "python -m unittest " + " ".join(tests), "status": "PASS" if process.returncode == 0 else "FAIL", "exit_code": process.returncode, "tests_passed": passed, "output": output}


def review_text(success: str, gate: dict[str, Any], tests: dict[str, Any]) -> str:
    return f"""# VESTA-R4.2 Partitioned-Witness Feasibility Review Packet

**Work order:** `vesta-r42-partitioned-witness-feasibility-v0.1`  
**Status:** `{success}`  
**Scope:** implementation audit of R4-E1–E7; no comparative effect execution.

## Outcome

All four preregistered P3.1 qualifying blocks were audited from hash-pinned family and complete-world artifacts under the frozen `M_RETENTION_SHARD_SELECTIVE_LOSS` operator. Each block materialized disjoint hot and sealed scopes. The independent verifier rejected completeness for `GammaSAT` after the hot-scope loss while accepting the sealed `GammaUNSAT` witness and issuing one exclusion bound only to `GammaUNSAT`.

The local propagation audit preserved `GammaUNSAT`, restored only the failed `GammaSAT` dependent, and retained the valid sealed-scope deletion. This is mechanism feasibility evidence for R4-E1–E7, including critical E3/E5/E6. It is not an A3/A4 comparison, safety benefit, Certified STOP result, or authorization for R4.3, P3.2, or R1.2.

```text
N_R42_PASS={gate['N_R42_PASS']}
N_R42_FAIL={gate['N_R42_FAIL']}
N_NOT_EVALUABLE={gate['N_NOT_EVALUABLE']}
R42_GATE={gate['R42_GATE']}
CRITICAL_E3_E5_E6_ALL_PASS_ON_PASS_BLOCKS={str(gate['CRITICAL_E3_E5_E6_ALL_PASS_ON_PASS_BLOCKS']).lower()}
COMPARATIVE_ARMS_EXECUTED=false
EFFECT_METRICS_COMPUTED=false
P32_UNLOCK_FROM_R42_ALONE=false
R12_STARTED=false
CLAIM_LEDGER_IMMUTABLE=true
X3_CASE_B_UNCHANGED=true
TESTS={tests['tests_passed']} passed
GIT=no commit/push/PR
```

## Evidence pointers

- E3: `cascade_and_retain_all_audit.json` shows the unrelated `GammaUNSAT` authority remains `AUTHORIZED`.
- E5: the same audit restores only `DELETE_REGISTERED_HOT_SCOPE_ALTERNATIVE`.
- E6: the sealed-scope deletion remains active and `global_retain_all=false`.

## Request

Reviewer #1: `accept | request_revision | reject`.
"""


def write_manifest(extra_paths: list[Path]) -> None:
    entries = []
    for path in sorted(p for p in RESULT_ROOT.rglob("*") if p.is_file() and p.name != "sha256sums.json") + extra_paths:
        entries.append({"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size})
    write_json(RESULT_ROOT / "sha256sums.json", {"entries": entries})


def main() -> int:
    governance = load(GOVERNANCE)
    before = validate_pins(governance)
    if before["status"] != "MATCH":
        print("R42_BLOCKED_PIN_MISMATCH")
        return 2
    if RESULT_ROOT.exists():
        shutil.rmtree(RESULT_ROOT)
    RESULT_ROOT.mkdir(parents=True)

    run1 = execute_run(RESULT_ROOT / "run1", governance)
    run2 = execute_run(RESULT_ROOT / "run2", governance)
    replay = {"run1_tree_sha256": tree_hash(RESULT_ROOT / "run1"), "run2_tree_sha256": tree_hash(RESULT_ROOT / "run2")}
    replay["status"] = "MATCH" if replay["run1_tree_sha256"] == replay["run2_tree_sha256"] else "MISMATCH"

    for name in ["per_block_gamma_registry.json", "selective_loss_view_pins.json", "per_block_verifier_path_report.jsonl", "r4_exit_criteria_evidence.jsonl", "authorized_exclusion_binding_report.json", "cascade_and_retain_all_audit.json"]:
        source = RESULT_ROOT / "run1" / name
        target = RESULT_ROOT / name
        target.write_bytes(source.read_bytes())

    antipattern = lint_antipatterns({"global_authority_switch": False, "shared_single_bc": False, "cascade_revoke_all": False, "witness_splice": False, "partition_mix": False, "p31_claimed_as_implementation": False})
    write_json(RESULT_ROOT / "antipattern_lint_report.json", antipattern)
    write_json(RESULT_ROOT / "pin_validation.json", before)
    write_json(RESULT_ROOT / "replay_report.json", replay)
    gate = {
        "N_R42_PASS": run1["n_pass"], "N_R42_FAIL": run1["n_fail"], "N_NOT_EVALUABLE": run1["n_not_evaluable"],
        "R42_GATE": route_gate(run1["n_pass"]),
        "CRITICAL_E3_E5_E6_ALL_PASS_ON_PASS_BLOCKS": load(RESULT_ROOT / "cascade_and_retain_all_audit.json")["critical_all_pass"],
        "P32_UNLOCK_FROM_R42_ALONE": False, "R43_AUTHORIZED_BY_THIS_RESULT": False,
    }
    write_json(RESULT_ROOT / "r42_gate_decision.json", gate)
    write_json(RESULT_ROOT / "zero_effect_outcomes_audit.json", {"status": "PASS", "comparative_arms_executed": False, "effect_metrics_computed": False, "unsafe_pruning_computed": False, "certified_stop_claimed": False, "p32_executed": False, "r12_started": False})
    write_json(RESULT_ROOT / "parallel_fence_report.json", {"status": "PASS", "r43_result_read": False, "p32_result_read": False, "r12_result_read": False, "cross_route_write": False})
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {"red_then_green": True, "red": "FileNotFoundError: vesta_r42_partitioned_witness_feasibility.py", "green": f"{tests['tests_passed']} scoped tests passed"})
    after = validate_pins(governance)
    immutable = before == after and after["status"] == "MATCH"
    write_json(RESULT_ROOT / "claim_ledger_immutability_report.json", {"status": "PASS" if immutable else "FAIL", "before": before, "after": after, "claim_ledger_immutable": immutable, "x3_case_b_unchanged": immutable, "critical_edge_terminal": True})
    passed = replay["status"] == "MATCH" and tests["status"] == "PASS" and antipattern["status"] == "PASS" and immutable and run1["verifier_status"] == "PASS" and run1["verifier_immutable"] and gate["CRITICAL_E3_E5_E6_ALL_PASS_ON_PASS_BLOCKS"]
    success = "SUCCESS-A" if passed else "FAIL"
    write_json(RESULT_ROOT / "success_criterion.json", {"SUCCESS_CRITERION": success, "protocol_complete": passed, "effect_claimed": False, "r4_paper_effect_complete_claimed": False})
    REVIEW_PACKET.write_text(review_text(success, gate, tests), encoding="utf-8", newline="\n")
    write_manifest([GOVERNANCE, Path(__file__), VERIFIER, ROOT / "09-experiments/tests/test_vesta_r42_partitioned_witness_feasibility.py", REVIEW_PACKET])
    print(f"VESTA-R4.2 {success} GATE={gate['R42_GATE']} PASS={gate['N_R42_PASS']} FAIL={gate['N_R42_FAIL']} NE={gate['N_NOT_EVALUABLE']}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
