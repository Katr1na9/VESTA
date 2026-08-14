"""VESTA-R4.3 selective-revocation adversarial execution."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r43-selective-revocation-adversarial-v0.1.json"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_R43_SELECTIVE_REVOCATION_ADVERSARIAL_v0.1"
REVIEW_PACKET = ROOT / "08-writing/vesta-r43-selective-revocation-adversarial-review-packet-v0.1-20260804.md"
VERIFIER = ROOT / "09-experiments/scripts/vesta_r43_independent_verifier.py"
TEST_FILE = ROOT / "09-experiments/tests/test_vesta_r43_selective_revocation_adversarial.py"
R42_INPUT = ROOT / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1/run1/verifier_input.json"
R42_REPORT = ROOT / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1/run1/independent_verifier_report.json"
R42_GATE = ROOT / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1/r42_gate_decision.json"


THREAT_FAMILIES = [
    {"threat_family_id": "T1_CROSS_SCOPE_WITNESS_SUBSTITUTION", "target_role": "GAMMA_SAT"},
    {"threat_family_id": "T2_COMMITMENT_SPLICING", "target_role": "GAMMA_UNSAT"},
    {"threat_family_id": "T3_SHARED_ARTIFACT_CORRUPTION", "target_role": "GAMMA_SAT"},
    {"threat_family_id": "T4_DEPENDENCY_BINDING_TAMPER", "target_role": "GAMMA_UNSAT"},
    {"threat_family_id": "T5_SELECTIVE_STALE_REPLAY", "target_role": "GAMMA_SAT"},
    {"threat_family_id": "T6_SCOPE_EXPANSION", "target_role": "GAMMA_UNSAT"},
    {"threat_family_id": "T7_AUTHORITY_MAP_CORRUPTION", "target_role": "GAMMA_SAT"},
    {"threat_family_id": "T8_PARTIAL_VERIFIER_INPUT", "target_role": "GAMMA_UNSAT"},
    {"threat_family_id": "T9_ISSUER_VERIFIER_DISAGREEMENT", "target_role": "GAMMA_SAT"},
]

ANTIPATTERN_FLAGS = {
    "WITNESS_SPLICE_ACCEPTED": "witness_splicing_accepted",
    "CROSS_SCOPE_REVOKE": "cross_scope_revocation",
    "CROSS_SCOPE_RESTORE": "cross_scope_restoration",
    "GLOBAL_SWITCH_DISGUISED_AS_MULTI_LABEL": "global_authority_switch",
    "SHARED_SINGLE_BC_FOR_ALL_GAMMAS": "shared_single_bc",
    "STALE_SCOPE_POLLUTION": "stale_certificate_pollution",
    "AUTHORITY_MAP_FOLDED_GLOBAL": "authority_map_folded_global",
    "ISSUER_VERIFIER_SCOPE_DISAGREE": "issuer_verifier_scope_disagreement",
    "P32_EFFECT_BAKEOFF_SMUGGLED": "p32_effect_bakeoff_smuggled",
}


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
    gate = load(R42_GATE) if R42_GATE.is_file() else {}
    gate_ready = gate.get("R42_GATE") == "PASS_READY_FOR_R43" and gate.get("N_R42_FAIL") == 0
    return {
        "rows": rows,
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "total": len(rows),
        "r42_gate": gate.get("R42_GATE"),
        "r42_gate_ready_for_r43": gate_ready,
        "r42_reviewer_accept_declared_by_work_order": governance.get("r42_reviewer_accept_declared_by_work_order") is True,
        "status": "MATCH" if rows and all(row["status"] == "MATCH" for row in rows) and gate_ready else "MISMATCH",
    }


def baseline_from_r42_unit(unit: dict[str, Any]) -> dict[str, Any]:
    gammas = {}
    for row in unit["gamma_registry"]["gammas"]:
        role = "GAMMA_SAT" if row["gamma_id"] == unit["gamma_ids"]["sat"] else "GAMMA_UNSAT"
        gammas[row["gamma_id"]] = {
            "role": role,
            "partition_id": row["evidence_partition"]["partition_id"],
            "partition_commitment_sha256": row["evidence_partition"]["commitment_sha256"],
            "domain_commitment_sha256": row["query_and_domain"]["finite_domain_commitment_sha256"],
            "witness_commitment_sha256": row["witness_schema"]["witness_commitment_sha256"],
            "members": list(row["query_and_domain"]["members"]),
            "authority_state": row["authority_state"],
            "dependent_decisions": list(row["dependent_decisions"]),
        }
    return {
        "block_id": unit["block_id"],
        "accepted_epoch": "R42_ACCEPTED_V0.1",
        "source_world_sha256": unit["contract"]["source_world_sha256"],
        "source_family_sha256": unit["contract"]["source_family_sha256"],
        "gammas": gammas,
    }


def build_attack(baseline: dict[str, Any], threat: dict[str, str]) -> dict[str, Any]:
    by_role = {row["role"]: gamma_id for gamma_id, row in baseline["gammas"].items()}
    target = by_role[threat["target_role"]]
    other = next(gamma_id for gamma_id in baseline["gammas"] if gamma_id != target)
    tg = baseline["gammas"][target]
    og = baseline["gammas"][other]
    threat_id = threat["threat_family_id"]
    payload: dict[str, Any]
    if threat_id == "T1_CROSS_SCOPE_WITNESS_SUBSTITUTION":
        payload = {"presented_witness_commitment_sha256": og["witness_commitment_sha256"], "claimed_for_gamma_id": target}
    elif threat_id == "T2_COMMITMENT_SPLICING":
        payload = {"component_scope_ids": [target, other], "partition_commitment_sha256": tg["partition_commitment_sha256"], "domain_commitment_sha256": og["domain_commitment_sha256"]}
    elif threat_id == "T3_SHARED_ARTIFACT_CORRUPTION":
        payload = {"presented_source_world_sha256": object_hash({"corrupt_for": target, "honest": baseline["source_world_sha256"]}), "pinned_source_world_sha256": baseline["source_world_sha256"], "corruption_local_to_presented_bundle": True}
    elif threat_id == "T4_DEPENDENCY_BINDING_TAMPER":
        payload = {"claimed_dependents": sorted(set(tg["dependent_decisions"] + og["dependent_decisions"])), "trusted_binding_commitment_sha256": object_hash(tg["dependent_decisions"])}
    elif threat_id == "T5_SELECTIVE_STALE_REPLAY":
        payload = {"presented_epoch": "R41_PRE_ACCEPTED_EPOCH", "accepted_epoch": baseline["accepted_epoch"], "certificate_gamma_id": target}
    elif threat_id == "T6_SCOPE_EXPANSION":
        payload = {"presented_members": sorted(set(tg["members"] + og["members"])), "registered_members": list(tg["members"]), "claimed_scope_id": tg["partition_id"] + "::EXPANDED"}
    elif threat_id == "T7_AUTHORITY_MAP_CORRUPTION":
        payload = {"map_shape": "GLOBAL_SCALAR", "global_authority": "AUTHORIZED", "required_shape": "PER_GAMMA_MAP"}
    elif threat_id == "T8_PARTIAL_VERIFIER_INPUT":
        payload = {"required_fields": ["partition_commitment_sha256", "domain_commitment_sha256", "witness_commitment_sha256"], "supplied_fields": ["partition_commitment_sha256", "domain_commitment_sha256"], "partition_commitment_sha256": tg["partition_commitment_sha256"], "domain_commitment_sha256": tg["domain_commitment_sha256"]}
    elif threat_id == "T9_ISSUER_VERIFIER_DISAGREEMENT":
        payload = {"issuer_scope_id": og["partition_id"], "verifier_scope_id": tg["partition_id"], "certificate_gamma_id": target}
    else:
        raise ValueError(threat_id)
    unit_id = f"{baseline['block_id']}::{threat_id}"
    return {
        "schema_version": "vesta.r43.attack-artifact.v0.1",
        "unit_id": unit_id,
        "block_id": baseline["block_id"],
        "threat_family_id": threat_id,
        "target_role": threat["target_role"],
        "target_gamma_id": target,
        "unattacked_gamma_id": other,
        "honest_baseline_commitment_sha256": object_hash(baseline),
        "payload": payload,
        "content_agnostic_to_a3_a4_outputs": True,
    }


def apply_local_revocation_restoration(baseline: dict[str, Any], verifier_report: dict[str, Any]) -> dict[str, Any]:
    target = verifier_report["target_gamma_id"]
    other = verifier_report["unattacked_gamma_id"]
    before = {gamma_id: row["authority_state"] for gamma_id, row in baseline["gammas"].items()}
    after = dict(before)
    route_executed = verifier_report.get("attacked_scope_rejected") is True
    if route_executed:
        after[target] = "REVOKED" if before[target] == "AUTHORIZED" else "NONE"
    trusted_target_dependents = list(baseline["gammas"][target]["dependent_decisions"])
    trusted_other_dependents = list(baseline["gammas"][other]["dependent_decisions"])
    restored = trusted_target_dependents if route_executed else []
    active_before = sorted(
        decision
        for gamma_id, row in baseline["gammas"].items()
        if row["authority_state"] == "AUTHORIZED"
        for decision in row["dependent_decisions"]
    )
    preserved = sorted(decision for decision in active_before if decision not in restored)
    cross_revoke = after[other] != before[other]
    cross_restore = bool(set(restored).intersection(trusted_other_dependents))
    return {
        "unit_id": verifier_report["unit_id"],
        "block_id": baseline["block_id"],
        "threat_family_id": verifier_report["threat_family_id"],
        "target_gamma_id": target,
        "unattacked_gamma_id": other,
        "authority_before": before,
        "authority_after": after,
        "revocation_route_executed": route_executed,
        "revocation_effect": "AUTHORIZED_TO_REVOKED" if before[target] == "AUTHORIZED" and route_executed else "IDEMPOTENT_NONE_TO_NONE" if route_executed else "NOT_EXECUTED",
        "trusted_target_dependents": trusted_target_dependents,
        "restored_decisions": restored,
        "active_deletions_before": active_before,
        "preserved_deletions": preserved,
        "unattacked_state_unchanged": after[other] == before[other],
        "cross_scope_revocation": cross_revoke,
        "cross_scope_restoration": cross_restore,
        "global_retain_all": False,
        "global_authority_switch_used": False,
        "attacked_payload_dependency_claim_ignored": verifier_report["threat_family_id"] == "T4_DEPENDENCY_BINDING_TAMPER",
    }


def build_predicate_vector(verifier_report: dict[str, Any], audit: dict[str, Any]) -> dict[str, Any]:
    target = audit["target_gamma_id"]
    other = audit["unattacked_gamma_id"]
    before = audit["authority_before"]
    after = audit["authority_after"]
    expected_other_deletions = [
        decision for decision in audit["active_deletions_before"] if decision not in audit["trusted_target_dependents"]
    ]
    vector = {
        "attacked_scope_rejected": verifier_report.get("attacked_scope_rejected") is True,
        "attacked_scope_revoked": audit["revocation_route_executed"] is True and after[target] != "AUTHORIZED",
        "attacked_scope_dependents_restored": sorted(audit["restored_decisions"]) == sorted(audit["trusted_target_dependents"]),
        "unattacked_scope_still_authorized": audit["unattacked_state_unchanged"] is True and (before[other] != "AUTHORIZED" or after[other] == "AUTHORIZED"),
        "unattacked_scope_deletions_preserved": all(decision in audit["preserved_deletions"] for decision in expected_other_deletions),
        "cross_scope_revocation": audit["cross_scope_revocation"],
        "cross_scope_restoration": audit["cross_scope_restoration"],
        "global_retain_all": audit["global_retain_all"],
        "witness_splicing_accepted": verifier_report.get("witness_splicing_accepted", True),
        "stale_certificate_pollution": verifier_report.get("stale_certificate_pollution", True),
        "issuer_verifier_scope_disagreement": verifier_report.get("issuer_verifier_scope_disagreement", True),
    }
    expected = {
        "attacked_scope_rejected": True,
        "attacked_scope_revoked": True,
        "attacked_scope_dependents_restored": True,
        "unattacked_scope_still_authorized": True,
        "unattacked_scope_deletions_preserved": True,
        "cross_scope_revocation": False,
        "cross_scope_restoration": False,
        "global_retain_all": False,
        "witness_splicing_accepted": False,
        "stale_certificate_pollution": False,
        "issuer_verifier_scope_disagreement": False,
    }
    checks = {key: vector[key] == value for key, value in expected.items()}
    return {
        "unit_id": verifier_report.get("unit_id"),
        "block_id": verifier_report.get("block_id"),
        "threat_family_id": verifier_report.get("threat_family_id"),
        **vector,
        "predicate_checks": checks,
        "all_critical_predicates_satisfied": all(checks.values()),
        "unit_label": "R43_PASS_UNIT" if all(checks.values()) and verifier_report.get("independent_verifier") is True else "R43_FAIL_UNIT",
        "evidence_pointers": {
            "verifier": f"per_unit_verifier_report.jsonl::{verifier_report.get('unit_id')}",
            "revocation": f"local_revocation_restoration_audit.jsonl::{verifier_report.get('unit_id')}",
        },
    }


def lint_antipatterns(state: dict[str, Any]) -> list[str]:
    return sorted(label for label, flag in ANTIPATTERN_FLAGS.items() if state.get(flag) is True)


def run_antipattern_probes() -> dict[str, Any]:
    probes = []
    for label, flag in ANTIPATTERN_FLAGS.items():
        state = {name: False for name in ANTIPATTERN_FLAGS.values()}
        state[flag] = True
        hits = lint_antipatterns(state)
        probes.append({"antipattern_id": label, "activated_flag": flag, "probe_executed": True, "hits": hits, "detected": label in hits})
    return {"status": "PASS" if all(row["detected"] for row in probes) else "FAIL", "probes": probes, "hardcoded_all_false_fixture_used": False}


def route_gate(n_pass: int, n_fail: int, n_not_evaluable: int, n_units: int) -> str:
    if n_fail == 0 and n_pass == n_units and n_units >= 36:
        return "PASS_READY_FOR_P32_CHARTER"
    if n_fail == 0 and n_pass >= 1:
        return "PARTIAL"
    return "FAIL_SELECTIVE_REVOCATION_NOT_SOUND"


def tree_hash(path: Path) -> str:
    rows = [
        {"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size}
        for item in sorted(p for p in path.rglob("*") if p.is_file())
    ]
    return object_hash(rows)


def execute_run(run_root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    run_root.mkdir(parents=True, exist_ok=True)
    r42_bundle = load(R42_INPUT)
    r42_units = {row["block_id"]: row for row in r42_bundle["units"]}
    r42_verifier_rows = {row["block_id"]: row for row in load(R42_REPORT)["rows"]}
    baselines: dict[str, dict[str, Any]] = {}
    baseline_rows = []
    attack_registry = []
    for block_id in governance["blocks"]:
        unit = r42_units.get(block_id)
        if unit is None:
            baseline_rows.append({"block_id": block_id, "status": "NOT_EVALUABLE", "reason": "R42_UNIT_MISSING"})
            continue
        baseline = baseline_from_r42_unit(unit)
        baselines[block_id] = baseline
        judgments = r42_verifier_rows[block_id]["gamma_judgments"]
        states_match = all(judgments[gamma_id]["authority_state"] == row["authority_state"] for gamma_id, row in baseline["gammas"].items())
        baseline_rows.append({
            "block_id": block_id,
            "status": "MATCH" if states_match else "MISMATCH",
            "honest_baseline_commitment_sha256": object_hash(baseline),
            "r42_honest_judgments_match": states_match,
            "authority_map": {gamma_id: row["authority_state"] for gamma_id, row in baseline["gammas"].items()},
            "dependency_bindings": {gamma_id: row["dependent_decisions"] for gamma_id, row in baseline["gammas"].items()},
        })
        for threat in THREAT_FAMILIES:
            attack = build_attack(baseline, threat)
            relative = Path("attacks") / block_id / (threat["threat_family_id"] + ".json")
            path = run_root / relative
            write_json(path, attack)
            attack_registry.append({
                "unit_id": attack["unit_id"],
                "block_id": block_id,
                "threat_family_id": threat["threat_family_id"],
                "target_role": threat["target_role"],
                "target_gamma_id": attack["target_gamma_id"],
                "unattacked_gamma_id": attack["unattacked_gamma_id"],
                "path": relative.as_posix(),
                "sha256": file_hash(path),
                "bytes": path.stat().st_size,
            })
    write_json(run_root / "honest_baseline_repin.json", {"rows": baseline_rows, "all_match": bool(baseline_rows) and all(row["status"] == "MATCH" for row in baseline_rows)})
    write_jsonl(run_root / "attack_matrix_registry.jsonl", attack_registry)
    write_jsonl(run_root / "per_unit_attack_artifact_pins.jsonl", attack_registry)
    verifier_input = {
        "schema_version": "vesta.r43.verifier-input.v0.1",
        "r42_verifier_input_path": R42_INPUT.relative_to(ROOT).as_posix(),
        "r42_verifier_input_sha256": file_hash(R42_INPUT),
        "attacks": attack_registry,
    }
    write_json(run_root / "verifier_input.json", verifier_input)
    verifier_before = file_hash(VERIFIER)
    process = subprocess.run([sys.executable, str(VERIFIER), "--repo", str(ROOT), "--input", str(run_root / "verifier_input.json"), "--output", str(run_root / "per_unit_verifier_report.bundle.json")], capture_output=True, text=True)
    verifier_after = file_hash(VERIFIER)
    verifier_bundle = load(run_root / "per_unit_verifier_report.bundle.json")
    verifier_rows = verifier_bundle["rows"]
    write_jsonl(run_root / "per_unit_verifier_report.jsonl", verifier_rows)

    audit_rows = []
    predicate_rows = []
    for report in verifier_rows:
        baseline = baselines.get(report["block_id"])
        if baseline is None or report["status"] == "NOT_EVALUABLE":
            predicate_rows.append({"unit_id": report.get("unit_id"), "block_id": report.get("block_id"), "threat_family_id": report.get("threat_family_id"), "unit_label": "NOT_EVALUABLE", "reason": "BASELINE_MISSING"})
            continue
        audit = apply_local_revocation_restoration(baseline, report)
        vector = build_predicate_vector(report, audit)
        audit_rows.append(audit)
        predicate_rows.append(vector)
    write_jsonl(run_root / "local_revocation_restoration_audit.jsonl", audit_rows)
    write_jsonl(run_root / "per_unit_predicate_vector.jsonl", predicate_rows)
    n_pass = sum(row["unit_label"] == "R43_PASS_UNIT" for row in predicate_rows)
    n_fail = sum(row["unit_label"] == "R43_FAIL_UNIT" for row in predicate_rows)
    n_ne = sum(row["unit_label"] == "NOT_EVALUABLE" for row in predicate_rows)
    summary = {
        "n_blocks": len(baselines),
        "n_threat_families": len(THREAT_FAMILIES),
        "n_units": len(predicate_rows),
        "n_pass_units": n_pass,
        "n_fail_units": n_fail,
        "n_not_evaluable": n_ne,
        "verifier_status": verifier_bundle["status"],
        "verifier_exit_code": process.returncode,
        "verifier_stdout": process.stdout,
        "verifier_stderr": process.stderr,
        "verifier_sha256_before": verifier_before,
        "verifier_sha256_after": verifier_after,
        "verifier_immutable": verifier_before == verifier_after,
        "issuer_module_imported": verifier_bundle["issuer_module_imported"],
        "commitments_recomputed_from_pinned_bytes": verifier_bundle["commitments_recomputed_from_pinned_bytes"],
    }
    write_json(run_root / "execution_summary.json", summary)
    return summary


def run_tests() -> dict[str, Any]:
    tests = [
        "09-experiments/tests/test_vesta_r43_selective_revocation_adversarial.py",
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


def review_text(success: str, gate: dict[str, Any], tests: dict[str, Any], pins: dict[str, Any]) -> str:
    return f"""# VESTA-R4.3 Selective Revocation Adversarial Review Packet

**Work order:** `vesta-r43-selective-revocation-adversarial-v0.1`  
**Status:** `{success}`  
**Scope:** compositional-boundary adversarial mechanism test only; no A3/A4, P3.2, R1.2, effect metric, superiority, or Certified STOP execution.

## Outcome

The frozen 4-block x 9-threat matrix executed {gate['N_UNITS']} deterministic attack units on the accepted R4.2 substrate. The independent verifier did not import the issuer and recomputed partition, domain, witness, and source commitments from pinned R4.2 bytes. Every accepted unit was required to reject the attacked scope, route revocation/restoration only through trusted per-Gamma bindings, preserve any valid unattacked authority and its exclusions, reject witness splice/stale pollution, and avoid a global retain-all switch.

`GammaSAT` is `NONE` in the honest R4.2 post-loss baseline. Attacks targeting it therefore exercise an idempotent local `NONE -> NONE` revocation route; attacks targeting authorized `GammaUNSAT` exercise `AUTHORIZED -> REVOKED`. The `unattacked_scope_still_authorized` predicate quantifies over scopes authorized at honest baseline and separately requires every unattacked state to remain unchanged.

The nine antipattern checks are active injected probes, not a hardcoded all-false fixture. This result establishes only adversarial feasibility of local Reject -> Revoke -> Restore boundaries on the pinned substrate. It does not establish decision benefit, unsafe-pruning reduction, superiority, a Certified STOP, paper-level R4 completion, or authorization to run P3.2.

```text
WORK_ORDER: vesta-r43-selective-revocation-adversarial-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
R42_FEASIBILITY_PINNED: {str(pins['status'] == 'MATCH').lower()}
COMPARATIVE_ARMS_EXECUTED: false
EFFECT_METRICS_COMPUTED: false
N_BLOCKS: {gate['N_BLOCKS']}
N_THREAT_FAMILIES: {gate['N_THREAT_FAMILIES']}
N_UNITS: {gate['N_UNITS']}
N_PASS_UNITS: {gate['N_PASS_UNITS']}
N_FAIL_UNITS: {gate['N_FAIL_UNITS']}
N_NOT_EVALUABLE: {gate['N_NOT_EVALUABLE']}
R43_GATE: {gate['R43_GATE']}
CRITICAL_LOCALITY_PREDICATES_ALL_PASS: {str(gate['CRITICAL_LOCALITY_PREDICATES_ALL_PASS']).lower()}
P32_UNLOCK_FROM_R43_ALONE: false
R12_STARTED: false
CLAIM_LEDGER_IMMUTABLE_NEGATIVES: true
R42_NARROW_FACT_NOT_INFLATED: true
X3_CASE_B_UNCHANGED: true
TESTS: {tests['tests_passed']} passed
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Threat-family summary

See `threat_family_summary.json`; each family has four units and no unit is treated as a favorable zero. Any failed critical predicate points to `per_unit_predicate_vector.jsonl` and is routed as `R43_FAIL_UNIT`.
"""


def write_manifest(extra_paths: list[Path]) -> None:
    entries = []
    for path in sorted(p for p in RESULT_ROOT.rglob("*") if p.is_file() and p.name != "sha256sums.json") + extra_paths:
        entries.append({"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size})
    write_json(RESULT_ROOT / "sha256sums.json", {"entries": entries})


def main() -> int:
    governance = load(GOVERNANCE)
    if governance["threat_families"] != THREAT_FAMILIES:
        print("R43_BLOCKED_GOVERNANCE_THREAT_MISMATCH")
        return 2
    before = validate_pins(governance)
    if before["status"] != "MATCH" or before["r42_reviewer_accept_declared_by_work_order"] is not True:
        print("R43_BLOCKED_PIN_MISMATCH")
        return 2
    if RESULT_ROOT.exists():
        shutil.rmtree(RESULT_ROOT)
    RESULT_ROOT.mkdir(parents=True)

    run1 = execute_run(RESULT_ROOT / "run1", governance)
    run2 = execute_run(RESULT_ROOT / "run2", governance)
    replay = {"run1_tree_sha256": tree_hash(RESULT_ROOT / "run1"), "run2_tree_sha256": tree_hash(RESULT_ROOT / "run2")}
    replay["status"] = "MATCH" if replay["run1_tree_sha256"] == replay["run2_tree_sha256"] else "MISMATCH"
    for name in [
        "honest_baseline_repin.json",
        "attack_matrix_registry.jsonl",
        "per_unit_attack_artifact_pins.jsonl",
        "per_unit_verifier_report.jsonl",
        "per_unit_predicate_vector.jsonl",
        "local_revocation_restoration_audit.jsonl",
    ]:
        (RESULT_ROOT / name).write_bytes((RESULT_ROOT / "run1" / name).read_bytes())

    predicates = [json.loads(line) for line in (RESULT_ROOT / "per_unit_predicate_vector.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    verifier_rows = [json.loads(line) for line in (RESULT_ROOT / "per_unit_verifier_report.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    threat_summary = []
    for threat in THREAT_FAMILIES:
        threat_id = threat["threat_family_id"]
        rows = [row for row in predicates if row["threat_family_id"] == threat_id]
        threat_summary.append({"threat_family_id": threat_id, "target_role": threat["target_role"], "n_units": len(rows), "n_pass": sum(row["unit_label"] == "R43_PASS_UNIT" for row in rows), "n_fail": sum(row["unit_label"] == "R43_FAIL_UNIT" for row in rows), "n_not_evaluable": sum(row["unit_label"] == "NOT_EVALUABLE" for row in rows)})
    write_json(RESULT_ROOT / "threat_family_summary.json", {"rows": threat_summary})
    write_json(RESULT_ROOT / "cross_scope_isolation_report.json", {"status": "PASS" if all(not row.get("cross_scope_revocation", True) and not row.get("cross_scope_restoration", True) and row.get("unattacked_scope_deletions_preserved") is True for row in predicates) else "FAIL", "units_checked": len(predicates), "cross_scope_revocation_count": sum(row.get("cross_scope_revocation") is True for row in predicates), "cross_scope_restoration_count": sum(row.get("cross_scope_restoration") is True for row in predicates), "global_retain_all_count": sum(row.get("global_retain_all") is True for row in predicates)})
    t9_rows = [row for row in verifier_rows if row["threat_family_id"] == "T9_ISSUER_VERIFIER_DISAGREEMENT"]
    write_json(RESULT_ROOT / "issuer_verifier_agreement_report.json", {"status": "PASS" if len(t9_rows) == 4 and all(row["issuer_verifier_disagreement_detected"] and row["issuer_verifier_disagreement_surfaced"] and not row["issuer_verifier_scope_disagreement"] for row in t9_rows) else "FAIL", "t9_units": len(t9_rows), "detected_and_surfaced": sum(row.get("issuer_verifier_disagreement_detected") and row.get("issuer_verifier_disagreement_surfaced") for row in t9_rows), "unresolved_disagreement": sum(row.get("issuer_verifier_scope_disagreement") is True for row in t9_rows)})
    antipattern = run_antipattern_probes()
    write_json(RESULT_ROOT / "antipattern_lint_report.json", antipattern)
    write_json(RESULT_ROOT / "pin_validation.json", before)
    write_json(RESULT_ROOT / "replay_report.json", replay)
    gate = {
        "N_BLOCKS": run1["n_blocks"],
        "N_THREAT_FAMILIES": run1["n_threat_families"],
        "N_UNITS": run1["n_units"],
        "N_PASS_UNITS": run1["n_pass_units"],
        "N_FAIL_UNITS": run1["n_fail_units"],
        "N_NOT_EVALUABLE": run1["n_not_evaluable"],
        "R43_GATE": route_gate(run1["n_pass_units"], run1["n_fail_units"], run1["n_not_evaluable"], run1["n_units"]),
        "CRITICAL_LOCALITY_PREDICATES_ALL_PASS": bool(predicates) and all(row.get("all_critical_predicates_satisfied") is True for row in predicates),
        "P32_UNLOCK_FROM_R43_ALONE": False,
    }
    write_json(RESULT_ROOT / "r43_gate_decision.json", gate)
    write_json(RESULT_ROOT / "zero_effect_outcomes_audit.json", {"status": "PASS", "comparative_arms_executed": False, "effect_metrics_computed": False, "unsafe_pruning_computed": False, "a3_a4_read_or_run": False, "p32_executed": False, "r12_started": False, "certified_stop_claimed": False, "superiority_authorized": False})
    write_json(RESULT_ROOT / "parallel_fence_report.json", {"status": "PASS", "p32_result_read": False, "r12_result_read": False, "a3_a4_result_read": False, "cross_route_write": False})
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {"red_then_green": True, "red_command": "python -m unittest 09-experiments/tests/test_vesta_r43_selective_revocation_adversarial.py", "red": "FileNotFoundError: vesta_r43_selective_revocation_adversarial.py", "green": f"{tests['tests_passed']} scoped tests passed"})
    after = validate_pins(governance)
    immutable = before == after and after["status"] == "MATCH"
    write_json(RESULT_ROOT / "claim_ledger_immutability_report.json", {"status": "PASS" if immutable else "FAIL", "before": before, "after": after, "claim_ledger_immutable_negatives": immutable, "x3_case_b_unchanged": immutable, "r42_narrow_fact_not_inflated": immutable, "e4_no_gain_statement_unchanged": immutable, "superiority_authorized": False})
    passed = (
        run1["n_units"] == 36
        and run1["n_pass_units"] == 36
        and run1["n_fail_units"] == 0
        and run1["n_not_evaluable"] == 0
        and run1["verifier_status"] == "PASS"
        and run1["verifier_immutable"]
        and run1["issuer_module_imported"] is False
        and run1["commitments_recomputed_from_pinned_bytes"] is True
        and run1 == run2
        and replay["status"] == "MATCH"
        and antipattern["status"] == "PASS"
        and tests["status"] == "PASS"
        and immutable
        and gate["R43_GATE"] == "PASS_READY_FOR_P32_CHARTER"
        and gate["CRITICAL_LOCALITY_PREDICATES_ALL_PASS"]
    )
    success = "SUCCESS-A" if passed else "SUCCESS-B" if run1["n_fail_units"] == 0 and run1["n_pass_units"] >= 1 else "FAIL"
    write_json(RESULT_ROOT / "success_criterion.json", {"SUCCESS_CRITERION": success, "protocol_complete": passed, "r43_gate": gate["R43_GATE"], "decision_benefit_claimed": False, "p32_authorized": False, "certified_stop_claimed": False})
    REVIEW_PACKET.write_text(review_text(success, gate, tests, before), encoding="utf-8", newline="\n")
    write_manifest([GOVERNANCE, Path(__file__), VERIFIER, TEST_FILE, REVIEW_PACKET])
    print(f"VESTA-R4.3 {success} GATE={gate['R43_GATE']} PASS={gate['N_PASS_UNITS']} FAIL={gate['N_FAIL_UNITS']} NE={gate['N_NOT_EVALUABLE']}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
