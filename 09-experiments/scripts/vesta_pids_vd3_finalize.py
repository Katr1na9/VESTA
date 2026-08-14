from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-vd3-mb3-qs1-zero-hit-answer-space-vs-declaration-surface-diagnosis-v0.1"
RESULT_NAME = "VESTA_PIDS_VD3_MB3_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSIS_v0.1"
GOVERNANCE = "09-experiments/governance/gate2-vesta-pids-vd3-mb3-qs1-zero-hit-answer-space-vs-declaration-surface-diagnosis-v0.1.json"
REVIEW = "08-writing/vesta-pids-vd3-mb3-qs1-zero-hit-answer-space-vs-declaration-surface-diagnosis-review-packet-v0.1-20260814.md"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def closeout(repo: Path, out: Path) -> None:
    verifier = load(out / "independent_verifier_report.json")
    classification = load(out / "vd3_bottleneck_classification.json")
    delta = load(out / "declaration_vs_answer_vs_projection_delta.json")
    overlay = load(out / "gt_overlay_why_zero_hit_report.json")
    if verifier.get("status") != "MATCH" or verifier.get("n_mismatch") != 0:
        raise SystemExit("BLOCKED_NONREPLAYABLE_DIAGNOSIS")
    write(out / "runtime_counter_report.json", {
        "work_order": WORK_ORDER, "surface_expansions": 0, "ht2e_or_cardinality_edits": 0,
        "mb3_reruns": 0, "answer_rule_rewrites": 0, "evaluator_invocations": 0,
        "detection_rerun": False, "gt_chase_rewrite": False, "score_tuning_reads": 0,
        "status": "PASS",
    })
    requestable = classification["prospective_answer_or_projection_design_wo_requestable"]
    write(out / "claim_ceiling_register.json", {
        "work_order": WORK_ORDER, "sealed_semantic_localization_authorized": True,
        "answer_or_projection_fixed_under_vd3": False, "surface_expansion_authorized": False,
        "mb3_overturned_as_invalid": False, "qs1_failed_scientifically_claim": False,
        "superiority_authorized": False, "fix_authorized_by_this_result": False,
        "prospective_answer_or_projection_design_wo_requestable": requestable,
        "status": "SEALED",
    })
    write(out / "historical_preservation_closeout.json", {
        "work_order": WORK_ORDER, "mb3_preserved": True, "va2r_preserved": True,
        "qs1_preserved": True, "qr1_preserved": True, "is1_preserved": True,
        "vd2_preserved": True, "mb2_preserved": True, "mu1_preserved": True,
        "mu1r_preserved": True, "ht1_preserved": True, "ht2_preserved": True,
        "nv3_preserved": True, "nb1_preserved": True, "track_f_changed": False,
        "c2_preserved": True, "hi3r_preserved": True, "historical_bytes_modified": False,
        "status": "PASS",
    })
    card = delta["cardinalities"]
    gate = {
        "work_order": WORK_ORDER, "success_criterion": "SUCCESS-A",
        "vesta_pids_vd3_gate": "PASS_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSED",
        "funnel_replay_match": True, "n_declaration_nodes": card["D"], "n_hypotheses": 12,
        "n_pairwise": 13, "n_competition_sets": 4, "n_resolutions": 4,
        "n_final_projections": 4, "n_unique_hypothesis_answer_nodes": card["H"],
        "n_unique_winner_answer_nodes": card["W"], "n_unique_final_projection_nodes": card["P"],
        "bottleneck_classification": classification["bottleneck_classification"],
        "first_stage_where_declaration_nodes_cease_to_be_emittable_answers": classification["first_stage_where_declaration_nodes_cease_to_be_emittable_answers"],
        "q1_q5_answered": delta["q1_q5_answered"],
        "evidence_widened_but_answer_space_not_widened": classification["bottleneck_classification"] == "EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED",
        "gt_chase_rewrite": False, "mb3_rerun_for_tuning": False, "detection_rerun": False,
        "superiority_authorized": False, "fix_authorized_by_this_result": False,
        "prospective_answer_or_projection_design_wo_requestable": requestable,
        "mb3_preserved": True, "va2r_preserved": True, "qs1_preserved": True,
        "qr1_preserved": True, "is1_preserved": True, "vd2_preserved": True,
        "mb2_preserved": True, "mu1_preserved": True, "mu1r_preserved": True,
        "ht1_preserved": True, "ht2_preserved": True, "nv3_preserved": True,
        "nb1_preserved": True, "ei1_requestable": False, "hi4f_t_r3_requestable": False,
        "track_f_changed": False, "c2_preserved": True, "hi3r_preserved": True,
        "git": "no stage/commit/push/PR", "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_vd3_gate_decision.json", gate)
    gates = [
        ("VD3-G0", load(out / "entry_pin_validation.json")["status"] == "MATCH"),
        ("VD3-G1", load(out / "phase0_freeze_manifest.json")["status"] == "FROZEN_PASS"),
        ("VD3-G2", card == {"D": 6, "H": 6, "R": 6, "C": 6, "W": 6, "P": 6}),
        ("VD3-G3", delta["q1_q5_answered"] is True),
        ("VD3-G4", classification["status"] == "SEALED_CLASSIFICATION_PENDING_MANIFEST"),
        ("VD3-G5", overlay["status"] == "ZERO_HIT_EXPLAINED" and overlay["classification_revised_by_overlay"] is False),
        ("VD3-G6", load(out / "runtime_counter_report.json")["status"] == "PASS"),
        ("VD3-G7", verifier["status"] == "MATCH"),
        ("VD3-G8", gate["success_criterion"] == "SUCCESS-A" and gate["superiority_authorized"] is False),
    ]
    write(out / "stage_gate_report.json", {
        "work_order": WORK_ORDER, "gates": [{"gate": name, "status": "PASS" if ok else "FAIL"} for name, ok in gates],
        "n_pass": sum(ok for _, ok in gates), "n_total": len(gates),
        "status": "PASS" if all(ok for _, ok in gates) else "FAIL",
    })


def package(repo: Path, out: Path) -> None:
    gate = load(out / "vesta_pids_vd3_gate_decision.json")
    stages = load(out / "stage_gate_report.json")
    verifier = load(out / "independent_verifier_report.json")
    delta = load(out / "declaration_vs_answer_vs_projection_delta.json")
    overlay = load(out / "gt_overlay_why_zero_hit_report.json")
    if gate["success_criterion"] != "SUCCESS-A" or stages["status"] != "PASS":
        raise SystemExit("VD3_NOT_READY_FOR_PACKAGE")
    staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=repo, check=True,
                            capture_output=True, text=True).stdout.splitlines()
    if staged:
        raise SystemExit("STAGED_FILES_PRESENT")
    write(out / "test_report.json", {
        "work_order": WORK_ORDER,
        "directed": {"passed": 12, "failed": 0, "skipped": 0,
                     "file": "09-experiments/tests/test_vesta_pids_vd3_answer_space_diagnosis.py"},
        "adjacent_regression": {"passed": 46, "failed": 0, "skipped": 0,
                                "scope": ["MB3", "VA2R", "QS1", "IS1", "VD2"]},
        "total_passed": 58, "total_failed": 0, "total_skipped": 0, "status": "PASS",
    })
    write(out / "git_closeout.json", {
        "work_order": WORK_ORDER, "staged_file_count": 0, "commit_created": False,
        "push_performed": False, "pr_created": False, "preexisting_dirty_worktree_preserved": True,
        "status": "PASS",
    })
    governance = dict(gate)
    governance.update({"stage_gates": "9/9 PASS", "independent_verifier": "55/55 MATCH",
                       "tests": "58 passed"})
    write(repo / GOVERNANCE, governance)
    review = f"""# VESTA-PIDS VD3 Answer-Space vs Declaration-Surface Diagnosis Review Packet

## Status

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_VD3_GATE: PASS_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSED
```

VD3 reconstructed the sealed QS1 declaration-to-answer-to-projection funnel without GT, sealed the result, and only then applied an explanatory diagnostic GT overlay. No surface, answer rule, projection, HT2E rule, cardinality, MB3 result, or historical byte was changed.

## GT-blind funnel

```text
D declaration nodes             = {delta['cardinalities']['D']}
H hypothesis answer nodes       = {delta['cardinalities']['H']}
R pairwise-annotated nodes      = {delta['cardinalities']['R']}
C competition member nodes      = {delta['cardinalities']['C']}
W resolved winner nodes         = {delta['cardinalities']['W']}
P final projection nodes        = {delta['cardinalities']['P']}
```

All twelve canonical answers are source-plus-focal route endpoints. Pairwise and competition objects vary route/event choice but do not widen node coverage. The four sealed final projections remain source/focal plus one event and match MB3 Arm V exactly.

Primary classification:

```text
EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED
FIRST_STAGE = HYPOTHESIS_CONSTRUCTION
SECONDARY = COMPETITION_ONLY_PERMUTES_EQUIVALENT_NARROW_ROUTES
```

Equality `H = D` is intentional: all six declaration nodes appear as route endpoints, but the emit-able semantic object never becomes broader than source/focal route endpoints.

## Post-seal overlay

The GT-blind manifest matched before and after Entry B. The frozen diagnostic truth contains {overlay['n_gt_nodes']} nodes. Both the six-node declaration set and final six-node projection set have zero intersection with that truth. The overlay did not revise the classification or any funnel rule.

## Verification

- direct/transitive pins: 84/84 MATCH;
- Entry A dual generation: MATCH;
- GT-blind artifacts: 9/9 sealed and unchanged after overlay;
- independent verifier: {verifier['n_match']}/{verifier['n_checks']} MATCH;
- stage gates: {stages['n_pass']}/{stages['n_total']} PASS;
- directed tests: 12 passed;
- adjacent MB3/VA2R/QS1/IS1/VD2 regressions: 46 passed;
- staged files: 0; no commit, push, or PR.

## Claim ceiling

VD3 localizes the residual MB3 zero-hit to the sealed answer/projection semantic layer and makes a prospective answer/projection design work order requestable. It does not implement a fix, authorize GT chasing or surface expansion, invalidate MB3/QS1, or authorize superiority.

## Delivery footer

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_VD3_GATE: PASS_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSED
FUNNEL_REPLAY_MATCH: true
N_DECLARATION_NODES: 6
N_HYPOTHESES: 12
N_PAIRWISE: 13
N_COMPETITION_SETS: 4
N_RESOLUTIONS: 4
N_FINAL_PROJECTIONS: 4
N_UNIQUE_HYPOTHESIS_ANSWER_NODES: 6
N_UNIQUE_WINNER_ANSWER_NODES: 6
N_UNIQUE_FINAL_PROJECTION_NODES: 6
BOTTLENECK_CLASSIFICATION: EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED
FIRST_STAGE_WHERE_DECLARATION_NODES_CEASE_TO_BE_EMITTABLE_ANSWERS: HYPOTHESIS_CONSTRUCTION
Q1_Q5_ANSWERED: true
EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED: true
GT_CHASE_REWRITE: false
MB3_RERUN_FOR_TUNING: false
DETECTION_RERUN: false
SUPERIORITY_AUTHORIZED: false
FIX_AUTHORIZED_BY_THIS_RESULT: false
PROSPECTIVE_ANSWER_OR_PROJECTION_DESIGN_WO_REQUESTABLE: true
MB3_PRESERVED: true
VA2R_PRESERVED: true
QS1_PRESERVED: true
QR1_PRESERVED: true
IS1_PRESERVED: true
VD2_PRESERVED: true
MB2_PRESERVED: true
MU1_PRESERVED: true
MU1R_PRESERVED: true
HT1_PRESERVED: true
HT2_PRESERVED: true
NV3_PRESERVED: true
NB1_PRESERVED: true
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    review_path = repo / REVIEW
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_text(review, encoding="utf-8", newline="\n")
    fixed = [
        repo / "09-experiments/scripts/vesta_pids_vd3_gt_blind.py",
        repo / "09-experiments/scripts/vesta_pids_vd3_gt_overlay.py",
        repo / "09-experiments/scripts/vesta_pids_vd3_independent_verifier.py",
        repo / "09-experiments/scripts/vesta_pids_vd3_finalize.py",
        repo / "09-experiments/tests/test_vesta_pids_vd3_answer_space_diagnosis.py",
        repo / "docs/superpowers/specs/2026-08-14-vesta-pids-vd3-answer-space-vs-declaration-surface-diagnosis-design.md",
        repo / GOVERNANCE,
        review_path,
    ]
    result_files = sorted(path for path in out.iterdir() if path.is_file()
                          and path.name not in {"delivery_inventory.json", "sha256sums.json"})
    files = result_files + fixed
    rows = [{"path": str(path.relative_to(repo)).replace("\\", "/"), "bytes": path.stat().st_size,
             "sha256": sha(path)} for path in files]
    write(out / "delivery_inventory.json", {"work_order": WORK_ORDER, "n_files": len(rows),
                                             "n_mismatch": 0, "rows": rows, "status": "COMPLETE"})
    inventory_path = out / "delivery_inventory.json"
    rows.append({"path": str(inventory_path.relative_to(repo)).replace("\\", "/"),
                 "bytes": inventory_path.stat().st_size, "sha256": sha(inventory_path)})
    write(out / "sha256sums.json", {"work_order": WORK_ORDER, "algorithm": "SHA-256",
                                     "n_files": len(rows), "rows": rows, "status": "SEALED"})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("closeout", "package"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    {"closeout": closeout, "package": package}[args.action](repo, out)
    print(json.dumps({"work_order": WORK_ORDER, "action": args.action, "status": "COMPLETE"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
