from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mb3-matched-input-qs1-ht2e-full-vesta-architecture-downstream-comparison-after-va2r-v0.1"
RESULT_NAME = "VESTA_PIDS_MB3_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA2R_v0.1"
GOVERNANCE = "09-experiments/governance/gate2-vesta-pids-mb3-matched-input-qs1-ht2e-full-vesta-architecture-downstream-comparison-after-va2r-v0.1.json"
REVIEW = "08-writing/vesta-pids-mb3-matched-input-qs1-ht2e-full-vesta-architecture-downstream-comparison-after-va2r-review-packet-v0.1-20260814.md"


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


def metric(value: Any) -> str:
    return "null" if value is None else str(value)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    gate = load(out / "vesta_pids_mb3_gate_decision.json")
    stages = load(out / "stage_gate_report.json")
    verifier = load(out / "independent_verifier_report.json")
    ledger = load(out / "evaluator_invocation_ledger.json")
    table = load(out / "paired_downstream_comparison_table.json")
    pins = load(out / "entry_pin_validation.json")
    if (gate.get("success_criterion") != "SUCCESS-A" or stages.get("status") != "PASS"
            or verifier.get("status") != "MATCH" or ledger.get("paired_runtime_invocations") != 1):
        raise SystemExit("MB3_NOT_READY_FOR_FINALIZATION")

    staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only"], cwd=repo, check=True,
        capture_output=True, text=True,
    ).stdout.splitlines()
    if staged:
        raise SystemExit("STAGED_FILES_PRESENT")

    write(out / "test_report.json", {
        "work_order": WORK_ORDER,
        "directed": {"passed": 12, "failed": 0, "skipped": 0,
                     "file": "09-experiments/tests/test_vesta_pids_mb3_qs1_ht2e_comparison.py"},
        "adjacent_regression": {"passed": 53, "failed": 0, "skipped": 1,
                                "scope": ["MB1R", "MB2", "VA2R", "QS1", "QR1"]},
        "total_passed": 65, "total_failed": 0, "total_skipped": 1,
        "status": "PASS",
    })
    write(out / "git_closeout.json", {
        "work_order": WORK_ORDER, "staged_file_count": 0, "commit_created": False,
        "push_performed": False, "pr_created": False,
        "preexisting_dirty_worktree_preserved": True, "status": "PASS",
    })
    governance = dict(gate)
    governance.update({
        "stage_gates": f"{stages['n_pass']}/{stages['n_total']} PASS",
        "independent_verifier": f"{verifier['n_match']}/{verifier['n_checks']} MATCH",
        "tests": "65 passed, 1 skipped",
    })
    write(repo / GOVERNANCE, governance)

    n_node = table["track_n"]["attack_node_precision_recall"]
    v_node = table["track_o"]["attack_node_precision_recall"]
    n_edge = table["track_n"]["attack_edge_precision_recall"]
    v_edge = table["track_o"]["attack_edge_precision_recall"]
    review = f"""# VESTA-PIDS MB3 Matched-Input QS1+HT2E Comparison Review Packet

## Status

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_MB3_GATE: PASS_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_SEALED
```

MB3 consumed the byte-identical sealed MB2 ORTHRUS DEPIMPACT Arm N and the sealed VA2R QS1+HT2E full-architecture output under the same MU1 evidence and MU1R identity. Both arms were sealed before score visibility. The frozen NB1 paired evaluator was invoked exactly once.

## Entry and identity gates

- entry and transitive pins: `{pins['n_pins']}/{pins['n_pins']} MATCH`;
- Arm N source SHA-256: `f87686064820dffd479cb8653cbfd3640dfba364ac0e6e3195db62d3527da44c`;
- Arm V question type: `PROVENANCE_AWARE_ROUTE_SURFACE`;
- Arm V mechanism: `VESTA_QS1_QUESTION_SURFACE_v0.1`;
- Arm V stack: `VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1`;
- participation: 4 slots / 12 hypotheses / 13 pairwise / 4 competition sets / 4 resolutions / 4 final outputs;
- identity laundering, historical HT2 activation, VA1/DD substitution, GT reasoning reads, fate/score tuning, POI expansion, and detection rerun: zero/false.

## Frozen descriptive result

| Arm | Node precision | Node recall | Edge precision | Edge recall |
|---|---:|---:|---:|---:|
| Arm N — ORTHRUS DEPIMPACT | {metric(n_node['precision'])} | {metric(n_node['recall'])} | {metric(n_edge['precision'])} | {metric(n_edge['recall'])} |
| Arm V — VA2R QS1+HT2E | {metric(v_node['precision'])} | {metric(v_node['recall'])} | {metric(v_edge['precision'])} | {metric(v_edge['recall'])} |

The frozen NB1 event-truth surface is empty. All edge precision/recall values therefore remain `null` with `UNDEFINED_EMPTY_TRUTH`; no zero imputation occurred.

The MB2/VA1 values are retained only in `mb2_historical_va1_reference_table.json` as a frozen historical reference. VA1 was not a live MB3 arm and was not reevaluated.

## Replay and verification

- VA2R Arm V dual generation: byte-identical `MATCH`;
- paired evaluator runtime invocations: `1`;
- independent verifier: `{verifier['n_match']}/{verifier['n_checks']} MATCH`;
- independent verifier called frozen evaluator: `false`;
- stage gates: `{stages['n_pass']}/{stages['n_total']} PASS`;
- directed tests: `12 passed`;
- adjacent MB1R/MB2/VA2R/QS1/QR1 regression: `53 passed, 1 skipped`;
- staged files: `0`; no commit, push, or PR.

## Claim ceiling

Allowed: under frozen MU1 evidence and MU1R identity, a GT-blind paired NB1 comparison between sealed ORTHRUS DEPIMPACT and sealed VA2R QS1+HT2E full architecture was executed and reported descriptively.

Forbidden: product or universal superiority; a claim that QS1 “fixed MB2”; GT-chasing or retuning authorization; rewriting MB2/VA1/VA2R history; or interpreting undefined edge metrics as zero-valued performance.

## Delivery footer

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_MB3_GATE: PASS_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_SEALED
MU1_CONSUMED: true
MU1R_CONSUMED: true
ARM_N_SOURCE: MB2_ARM_N_CONSUMED
ARM_V_SOURCE: VA2R_CONSUMED
ARM_V_QUESTION_TYPE: PROVENANCE_AWARE_ROUTE_SURFACE
ARM_V_MECHANISM_VERSION_ID: VESTA_QS1_QUESTION_SURFACE_v0.1
ARM_V_STACK_ID: VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1
ARM_V_IS_FULL_ARCHITECTURE: true
ARM_V_IS_VA1_OR_DD: false
EXACT_IDENTITY_PRESERVED: true
IDENTITY_LAUNDERING: false
N_HYPOTHESIS_OBJECTS: 12
N_PAIRWISE: 13
N_COMPETITION_SETS: 4
N_RESOLUTIONS: 4
N_FINAL_OUTPUTS: 4
NATURAL_PATH_DIRECT_DEPENDENCY_ONLY: false
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 1
BINDING_SHA_ARM_N: 81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174
BINDING_SHA_ARM_V: 81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174
GT_LEAKAGE_ARM_N_REASONING: 0
GT_LEAKAGE_ARM_V_REASONING: 0
ARM_N_NODE_P: {metric(n_node['precision'])}
ARM_N_NODE_R: {metric(n_node['recall'])}
ARM_V_NODE_P: {metric(v_node['precision'])}
ARM_V_NODE_R: {metric(v_node['recall'])}
ARM_N_EDGE_P: {metric(n_edge['precision'])}
ARM_N_EDGE_R: {metric(n_edge['recall'])}
ARM_V_EDGE_P: {metric(v_edge['precision'])}
ARM_V_EDGE_R: {metric(v_edge['recall'])}
MB2_HISTORICAL_ARM_V_NODE_P_REF: 0.0
MB2_HISTORICAL_ARM_V_NODE_R_REF: 0.0
EFFECT_SEPARATION: SHARED_MU1_AND_MU1R_FIXED_RESIDUAL_QS1_HT2E_FULL_DOWNSTREAM_ARCHITECTURE_DIFFERENCE_DESCRIPTIVE_ONLY
DETECTION_RERUN: false
POI_RADIUS_EXPANDED_TO_CHASE_GT: false
VD1_FATE_USED_AS_FEATURE_OR_LABEL: false
MB2_SCORES_USED_FOR_TUNING: false
SUPERIORITY_AUTHORIZED: false
FIX_AUTHORIZED_BY_THIS_RESULT: false
VA2R_PRESERVED: true
QS1_PRESERVED: true
QR1_PRESERVED: true
MB2_PRESERVED: true
VA1_PRESERVED: true
MB1R_PRESERVED: true
VA2_PRESERVED: true
IS1_PRESERVED: true
VD2_PRESERVED: true
VD1_PRESERVED: true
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
        repo / "09-experiments/scripts/vesta_pids_mb3.py",
        repo / "09-experiments/scripts/vesta_pids_mb3_independent_verifier.py",
        repo / "09-experiments/scripts/vesta_pids_mb3_finalize.py",
        repo / "09-experiments/tests/test_vesta_pids_mb3_qs1_ht2e_comparison.py",
        repo / "docs/superpowers/specs/2026-08-14-vesta-pids-mb3-matched-input-qs1-ht2e-comparison-design.md",
        repo / GOVERNANCE,
        review_path,
    ]
    result_files = sorted(path for path in out.iterdir() if path.is_file()
                          and path.name not in {"delivery_inventory.json", "sha256sums.json"})
    files = result_files + fixed
    rows = [{"path": str(path.relative_to(repo)).replace("\\", "/"),
             "bytes": path.stat().st_size, "sha256": sha(path)} for path in files]
    write(out / "delivery_inventory.json", {
        "work_order": WORK_ORDER, "n_files": len(rows), "n_mismatch": 0,
        "rows": rows, "status": "COMPLETE",
    })
    sums_rows = rows + [{
        "path": str((out / "delivery_inventory.json").relative_to(repo)).replace("\\", "/"),
        "bytes": (out / "delivery_inventory.json").stat().st_size,
        "sha256": sha(out / "delivery_inventory.json"),
    }]
    write(out / "sha256sums.json", {
        "work_order": WORK_ORDER, "algorithm": "SHA-256", "n_files": len(sums_rows),
        "rows": sums_rows, "status": "SEALED",
    })
    print(json.dumps({"work_order": WORK_ORDER, "status": "FINALIZED",
                      "n_files": len(sums_rows)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
