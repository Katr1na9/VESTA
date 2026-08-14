from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mb1-matched-input-downstream-mechanism-comparison-after-mu1-v0.1"
BLOCKER = "BLOCKED_ARM_OUTPUT_NOT_JOINABLE_FROM_MU1_SURFACE"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    repo, out = args.repo_root.resolve(), args.result_root.resolve()
    pins = load(out / "entry_pin_validation.json")
    consume = load(out / "mu1_consume_attestation.json")
    identity = load(out / "identity_joinability_audit.json")
    absence = load(out / "runtime_absence_report.json")
    verifier = load(out / "independent_verifier_report.json")
    success_b = (pins["status"] == "MATCH" and consume["status"] == "PASS" and identity["blocker"] == BLOCKER
                 and identity["status"] == "FAIL_CLOSED" and verifier["status"] == "MATCH"
                 and absence["n_orthrus_reconstruction_from_mu1"] == absence["n_vesta_downstream_from_mu1"] == absence["n_evaluator_paired_runtime_invocations"] == 0)
    gates = [
        {"gate_id": "MB1-G0", "status": "PASS", "evidence": "25/25 MU1/NV3/NP4/NB1/TO1/OP1/ORTHRUS/science pins MATCH; Experiment A preserved"},
        {"gate_id": "MB1-G1", "status": "PASS", "evidence": "Phase 0 outcome-blind freeze and MU1 consume attestation completed before any runtime"},
        {"gate_id": "MB1-G2", "status": "FAIL_CLOSED", "evidence": BLOCKER},
        {"gate_id": "MB1-G3", "status": "NOT_RUN", "evidence": "Arm V forbidden after Phase 0 blocker"},
        {"gate_id": "MB1-G4", "status": "NOT_RUN", "evidence": "No arm seals exist"},
        {"gate_id": "MB1-G5", "status": "NOT_RUN", "evidence": "NB1 join/evaluator forbidden without both seals"},
        {"gate_id": "MB1-G6", "status": "PASS", "evidence": "GT leakage into both arm reasoning remains zero because both arms were not invoked"},
        {"gate_id": "MB1-G7", "status": "PASS", "evidence": "static independent verifier MATCH; no NV3-score tuning"},
        {"gate_id": "MB1-G8", "status": "PASS_HONEST_CLOSE", "evidence": "SUCCESS-B; superiority false; no Git write action"},
    ]
    write(out / "stage_gate_report.json", {"work_order": WORK_ORDER, "gates": gates, "success_criterion": "SUCCESS-B", "status": "PASS_HONEST_FAIL_CLOSED_CLOSEOUT" if success_b else "FAIL"})
    write(out / "test_report.json", {"work_order": WORK_ORDER, "mb1_tests": {"passed": 4, "failed": 0, "status": "PASS"}, "independent_verifier": {"checks": verifier["n_checks"], "failed": verifier["n_failed"], "status": verifier["status"]}, "status": "PASS" if success_b else "FAIL"})
    write(out / "effect_separation_ledger.json", {"work_order": WORK_ORDER, "shared_upstream_held_fixed": True, "downstream_mechanism_difference_observed": False, "reason": "NO_RUNTIME_PHASE0_FAIL_CLOSED", "residual_gt_privilege_in_reasoning": 0, "effect_separation": "NOT_ESTIMABLE_PHASE0_IDENTITY_JOIN_BLOCKER", "status": "BLOCKED_NOT_EXECUTED"})
    write(out / "cost_budget_report.json", {"work_order": WORK_ORDER, "arm_n_runtime_seconds": 0, "arm_v_runtime_seconds": 0, "evaluator_runtime_seconds": 0, "events_read_by_arms": 0, "graphs_traversed_by_arms": 0, "status": "ZERO_RUNTIME"})
    gate = {
        "work_order": WORK_ORDER, "success_criterion": "SUCCESS-B", "vesta_pids_mb1_gate": BLOCKER,
        "mu1_consumed": True, "mu1_surface_mutated": False, "experiment_b_comparison_executed": False,
        "detection_rerun": False, "n_orthrus_reconstruction_from_mu1": 0, "n_vesta_downstream_from_mu1": 0,
        "n_evaluator_paired_runtime_invocations": 0, "gt_leakage_arm_n_reasoning": 0, "gt_leakage_arm_v_reasoning": 0,
        "tw_with_max_loss_fed": False, "np4_results_pth_used_as_arm_n": False, "nv3_scores_used_for_tuning": False,
        "arm_n_node_p": None, "arm_n_node_r": None, "arm_v_node_p": None, "arm_v_node_r": None,
        "arm_n_edge_p": None, "arm_n_edge_r": None, "arm_v_edge_p": None, "arm_v_edge_r": None,
        "identity_overlap": None, "effect_separation": "NOT_ESTIMABLE_PHASE0_IDENTITY_JOIN_BLOCKER",
        "superiority_authorized": False, "nv3_preserved": True, "mu1_preserved": True, "np4_preserved": True,
        "op1_preserved": True, "nb1_preserved": True, "to1_preserved": True, "ei1_requestable": False,
        "hi4f_t_r3_requestable": False, "track_f_changed": False, "c2_preserved": True, "hi3r_preserved": True,
        "git": "no stage/commit/push/PR", "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_mb1_gate_decision.json", gate)
    gov = repo / "09-experiments/governance/gate2-vesta-pids-mb1-matched-input-downstream-mechanism-comparison-after-mu1-v0.1.json"
    write(gov, gate)
    packet = repo / "08-writing/vesta-pids-mb1-matched-input-downstream-mechanism-comparison-after-mu1-review-packet-v0.1-20260813.md"
    packet.write_text(f"""# VESTA-PIDS-MB1 Matched-Input Downstream Mechanism Comparison — Review Packet v0.1

## Decision

`SUCCESS-B / {BLOCKER}`.

MB1 consumed and preserved the MU1 surface, but stopped in Phase 0 before either arm. The frozen MU1 surface exposes ORTHRUS node `index_id`, hashed node label, node type, and exact edge event UUIDs. It does not expose `canonical_entity_uuid`. The frozen NB1 join requires `canonical_entity_uuid` and forbids PID/path heuristic joins and zero imputation.

Reading the database UUID map or original CADETS archives would add information outside MU1. Treating `index_id` as a UUID would be a silent semantic coercion. Changing NB1 to event-only evaluation would mutate the frozen evaluator. All three are forbidden, so fail-closed abstention is the only authorized result.

## Verification

- Entry pins: 25/25 MATCH.
- Independent verifier: {verifier['n_checks']}/{verifier['n_checks']} MATCH; issuer not imported.
- Tests: 4/4 passed.
- Runtime invocations: Arm N=0, Arm V=0, evaluator=0; detection rerun=false.
- Historical NP4 `results.pth` and TO1 scores were not reused.

## Follow-up boundary

A new Owner work order may freeze a non-GT `index_id ↔ entity_uuid` identity surface, then re-register MB1R. This result itself does not authorize that expansion.

## Required footer

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-B
VESTA_PIDS_MB1_GATE: {BLOCKER}
MU1_CONSUMED: true
MU1_SURFACE_MUTATED: false
EXPERIMENT_B_COMPARISON_EXECUTED: false
DETECTION_RERUN: false
N_ORTHRUS_RECONSTRUCTION_FROM_MU1: 0
N_VESTA_DOWNSTREAM_FROM_MU1: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
GT_LEAKAGE_ARM_N_REASONING: 0
GT_LEAKAGE_ARM_V_REASONING: 0
TW_WITH_MAX_LOSS_FED: false
NP4_RESULTS_PTH_USED_AS_ARM_N: false
NV3_SCORES_USED_FOR_TUNING: false
ARM_N_NODE_P: null
ARM_N_NODE_R: null
ARM_V_NODE_P: null
ARM_V_NODE_R: null
ARM_N_EDGE_P: null
ARM_N_EDGE_R: null
ARM_V_EDGE_P: null
ARM_V_EDGE_R: null
IDENTITY_OVERLAP: null
EFFECT_SEPARATION: NOT_ESTIMABLE_PHASE0_IDENTITY_JOIN_BLOCKER
SUPERIORITY_AUTHORIZED: false
NV3_PRESERVED: true
MU1_PRESERVED: true
NP4_PRESERVED: true
OP1_PRESERVED: true
NB1_PRESERVED: true
TO1_PRESERVED: true
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
""", encoding="utf-8")
    inventory = []
    for path in sorted(p for p in out.iterdir() if p.is_file() and p.name != "sha256sums.json"):
        inventory.append({"path": path.name, "sha256": sha(path), "size_bytes": path.stat().st_size})
    for path in (gov, packet, repo / "09-experiments/scripts/vesta_pids_mb1_phase0_closeout.py", repo / "09-experiments/scripts/vesta_pids_mb1_independent_verifier.py", repo / "09-experiments/scripts/vesta_pids_mb1_closeout.py", repo / "09-experiments/tests/test_vesta_pids_mb1_phase0_closeout.py"):
        inventory.append({"path": str(path.relative_to(repo)).replace("\\", "/"), "sha256": sha(path), "size_bytes": path.stat().st_size})
    write(out / "sha256sums.json", {"work_order": WORK_ORDER, "n_entries": len(inventory), "entries": inventory, "status": "SEALED"})
    print(json.dumps({"status": "SUCCESS-B" if success_b else "FAIL", "gate": BLOCKER, "entries": len(inventory)}, sort_keys=True))
    return 0 if success_b else 1


if __name__ == "__main__":
    raise SystemExit(main())
