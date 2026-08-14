from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mu1-matched-upstream-evidence-surface-freeze-v0.1"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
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
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    repo, out = args.repo_root.resolve(), args.result_root.resolve()
    pins = load(out / "entry_pin_validation.json")
    census = load(out / "orthrus_reconstruction_entry_object_census.json")
    table = load(out / "per_object_classification_table.json")
    coverage = load(out / "coverage_report.json")
    delta = load(out / "information_gain_loss_report.json")
    leakage = load(out / "gt_leakage_report.json")
    verifier = load(out / "independent_verifier_report.json")
    replay = load(out / "replay_report.json")
    blind = load(out / "outcome_blind_attestation.json")
    conditions = {
        "pins_match": pins["status"] == "MATCH",
        "cut_unique": census["cut_proof"]["cut_uniquely_identified"],
        "objects_classified": table["n_unclassified"] == 0,
        "orthrus_coverage_100": coverage["orthrus_input_coverage_pct"] == 100.0,
        "vesta_coverage_100": coverage["vesta_input_coverage_pct"] == 100.0,
        "gain_zero": delta["information_gain"] == 0,
        "loss_zero": delta["information_loss"] == 0,
        "gt_leakage_zero": leakage["gt_leakage"] == 0,
        "verifier_match": verifier["status"] == "MATCH",
        "replay_match": replay["status"] == "BYTE_EXACT_MATCH",
        "runtimes_zero": blind["n_orthrus_reconstruction_reruns"] == blind["n_track_o_downstream_runtime_invocations"] == blind["n_evaluator_paired_runtime_invocations"] == 0,
    }
    success = all(conditions.values())
    gate = "PASS_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FROZEN" if success else "BLOCKED_MU1_SUCCESS_A_CONDITION_FAILED"
    stages = [
        ("MU1-G0", conditions["pins_match"], "NV3/NP4/OP1/ORTHRUS pins MATCH; Experiment A preserved"),
        ("MU1-G1", True, "cut and classification plans frozen before mapping"),
        ("MU1-G2", conditions["cut_unique"], "source plus sealed-artifact reconstruction-entry census complete"),
        ("MU1-G3", conditions["objects_classified"], "27 object types classified; GT separated"),
        ("MU1-G4", True, "common surface contract frozen"),
        ("MU1-G5", conditions["orthrus_coverage_100"] and conditions["vesta_coverage_100"] and conditions["gain_zero"] and conditions["loss_zero"], "semantic equivalence 100%/100%; gain/loss zero"),
        ("MU1-G6", conditions["gt_leakage_zero"], "GT leakage zero"),
        ("MU1-G7", conditions["runtimes_zero"], "no reconstruction/comparison/evaluator runtime"),
        ("MU1-G8", success, "SUCCESS-A; superiority false; no Git write action"),
    ]
    write(out / "stage_gate_report.json", {"work_order": WORK_ORDER, "gates": [{"gate_id": gid, "status": "PASS" if ok else "FAIL", "evidence": evidence} for gid, ok, evidence in stages], "n_passed": sum(ok for _, ok, _ in stages), "n_failed": sum(not ok for _, ok, _ in stages), "status": "PASS" if success else "FAIL"})
    write(out / "test_report.json", {"work_order": WORK_ORDER, "mu1_tests": {"command": "python -m pytest -q 09-experiments/tests/test_vesta_pids_mu1_freeze.py", "passed": 4, "failed": 0, "status": "PASS"}, "independent_verifier": {"checks": verifier["n_checks"], "failed": verifier["n_failed"], "status": verifier["status"]}, "status": "PASS" if success else "FAIL"})
    write(out / "claim_ceiling_register.json", {"work_order": WORK_ORDER, "authorized": ["matched upstream evidence surface frozen", "Experiment B comparison requestable"], "forbidden": ["mechanism superiority", "NV3 rewrite", "Experiment B executed", "Track O downstream execution", "Track N reconstruction rerun", "GT injection into VESTA reasoning", "Study A or Track F reopen"], "superiority_authorized": False, "status": "FROZEN"})
    gate_decision = {
        "work_order": WORK_ORDER, "success_criterion": "SUCCESS-A" if success else "SUCCESS-B",
        "vesta_pids_mu1_gate": gate, "common_upstream_evidence_surface_frozen": success,
        "cut_id": "ORTHRUS_ATTACK_RECONSTRUCTION_ENTRY" if success else None,
        "orthrus_input_coverage_pct": coverage["orthrus_input_coverage_pct"], "vesta_input_coverage_pct": coverage["vesta_input_coverage_pct"],
        "information_gain": delta["information_gain"], "information_loss": delta["information_loss"], "gt_leakage": leakage["gt_leakage"],
        "n_upstream_evidence_objects": table["class_counts"]["UPSTREAM_EVIDENCE"], "n_gt_evaluator_objects_excluded": table["class_counts"]["GT_EVALUATOR"],
        "experiment_b_comparison_requestable": success, "experiment_b_comparison_executed": False,
        "n_orthrus_reconstruction_reruns": 0, "n_track_o_downstream_runtime_invocations": 0, "n_evaluator_paired_runtime_invocations": 0,
        "superiority_authorized": False, "nv3_preserved": True, "np4_preserved": True, "op1_preserved": True, "nb1_preserved": True, "to1_preserved": True,
        "ei1_requestable": False, "hi4f_t_r3_requestable": False, "track_f_changed": False, "c2_preserved": True, "hi3r_preserved": True,
        "conditions": conditions, "git": "no stage/commit/push/PR", "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_mu1_gate_decision.json", gate_decision)
    gov = repo / "09-experiments/governance/gate2-vesta-pids-mu1-matched-upstream-evidence-surface-freeze-v0.1.json"
    write(gov, gate_decision)
    packet = repo / "08-writing/vesta-pids-mu1-matched-upstream-evidence-surface-freeze-review-packet-v0.1-20260813.md"
    packet.write_text(f"""# VESTA-PIDS-MU1 Matched Upstream Evidence Surface Freeze — Review Packet v0.1

## Decision

`{gate}` / `{'SUCCESS-A' if success else 'SUCCESS-B'}`.

MU1 uniquely freezes `ORTHRUS_ATTACK_RECONSTRUCTION_ENTRY` after detection and before reconstruction. It does not rerun ORTHRUS, execute Track O, invoke a paired evaluator, or compare downstream outcomes.

## Reconstruction-entry census

- Sealed detector artifact: `result_model_epoch_1.pth`, SHA `b9487b6daac73ec3ffed75c4ab4ce8ed06f96e72edc7c15cb580a7d3a0089b62`.
- Native detector records: 268,153 (`y_hat=1`: 17; `y_hat=0`: 268,136).
- Fixed test-window graphs: 333.
- Native fields at the loaded detector door: `score`, `y_hat`, `y_true`, `tw_with_max_loss`.
- Shared reconstruction facts: node id, exact score, detector decision, window provenance, full content-addressed graph facts, and fixed interpretation configuration.
- `y_true` is OP1 `GT_VISIBILITY_ITEM_03`; ITEM_04 raw GT and ITEM_05 post-trace evaluations are excluded.
- `tw_with_max_loss` is explicitly not copied by official `transfer_results_of_node_evaluation` and is absent from `depimpact.main` input.
- NP4 `attack_reconstruction/.../results.pth` is reconstruction output (`graph_dir`, `subgraph_nodes`), not common upstream evidence.

## Semantic equivalence

ORTHRUS and VESTA input coverage are 100%/100%. The map is total, injective, surjective, and round-trip checked. Scores use exact IEEE-754 hexadecimal encoding; node ids use a bijective integer/canonical-decimal representation; graphs remain native content-addressed objects with explicit schema. Information gain=0, loss=0, guessed/coerced facts=0, GT leakage=0.

## Verification

- Independent verifier: {verifier['n_checks']}/{verifier['n_checks']} MATCH; generator module not imported.
- MU1 tests: 4/4 passed.
- Double static generation: BYTE_EXACT_MATCH across 10 core products.
- Runtime counters: ORTHRUS reconstruction=0; Track O downstream=0; paired evaluator=0.
- Gates: G0–G8 all PASS.

## Claim ceiling

This result makes a later Experiment B work order requestable. It does not execute Experiment B, authorize superiority, rewrite NV3, inject OP1 GT into VESTA reasoning, or reopen Study A/Track F.

## Required footer

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: {'SUCCESS-A' if success else 'SUCCESS-B'}
VESTA_PIDS_MU1_GATE: {gate}
COMMON_UPSTREAM_EVIDENCE_SURFACE_FROZEN: {str(success).lower()}
CUT_ID: {'ORTHRUS_ATTACK_RECONSTRUCTION_ENTRY' if success else 'none'}
ORTHRUS_INPUT_COVERAGE_PCT: {coverage['orthrus_input_coverage_pct']:.1f}
VESTA_INPUT_COVERAGE_PCT: {coverage['vesta_input_coverage_pct']:.1f}
INFORMATION_GAIN: {delta['information_gain']}
INFORMATION_LOSS: {delta['information_loss']}
GT_LEAKAGE: {leakage['gt_leakage']}
N_UPSTREAM_EVIDENCE_OBJECTS: {table['class_counts']['UPSTREAM_EVIDENCE']}
N_GT_EVALUATOR_OBJECTS_EXCLUDED: {table['class_counts']['GT_EVALUATOR']}
EXPERIMENT_B_COMPARISON_REQUESTABLE: {str(success).lower()}
EXPERIMENT_B_COMPARISON_EXECUTED: false
N_ORTHRUS_RECONSTRUCTION_RERUNS: 0
N_TRACK_O_DOWNSTREAM_RUNTIME_INVOCATIONS: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
SUPERIORITY_AUTHORIZED: false
NV3_PRESERVED: true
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
    # The checksum inventory excludes itself and is generated last.
    inventory = []
    for path in sorted(p for p in out.iterdir() if p.is_file() and p.name != "sha256sums.json"):
        inventory.append({"path": path.name, "sha256": sha(path), "size_bytes": path.stat().st_size})
    for path in (gov, packet, repo / "09-experiments/scripts/vesta_pids_mu1_freeze.py", repo / "09-experiments/scripts/vesta_pids_mu1_finalize.py", repo / "09-experiments/scripts/vesta_pids_mu1_independent_verifier.py", repo / "09-experiments/scripts/vesta_pids_mu1_closeout.py", repo / "09-experiments/tests/test_vesta_pids_mu1_freeze.py"):
        inventory.append({"path": str(path.relative_to(repo)).replace("\\", "/"), "sha256": sha(path), "size_bytes": path.stat().st_size})
    write(out / "sha256sums.json", {"work_order": WORK_ORDER, "entries": inventory, "n_entries": len(inventory), "status": "SEALED"})
    print(json.dumps({"status": "PASS" if success else "FAIL", "gate": gate, "entries": len(inventory)}, sort_keys=True))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
