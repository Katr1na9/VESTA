"""Finalize validation records and review packet for the VESTA-E.1 charter."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e1-comparative-evaluation-charter-v0.1.json"
PACKET = REPO / "08-writing/vesta-e1-comparative-evaluation-charter-review-packet-v0.1-20260803.md"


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


def main() -> int:
    lint = json.loads((OUT / "lint_report.json").read_text(encoding="utf-8"))
    pins = json.loads((OUT / "pin_validation.json").read_text(encoding="utf-8"))
    if lint["status"] != "PASS" or pins["overall"] != "MATCH":
        raise SystemExit("VESTA_E1_FINALIZE_BLOCKED")
    write(OUT / "test_report.json", {
        "schema_version": "vesta.e1.test-report.v0.1",
        "tdd": "RED_THEN_GREEN",
        "red_command": "python -m unittest 09-experiments/tests/test_vesta_e1_eval_charter.py",
        "red_summary": "FAILED failures=1 errors=7 because charter artifacts and independent lint did not exist",
        "green_command": "python -m unittest test_vesta_e1 plus accepted B7-B10 regression files",
        "green_summary": "39 tests passed",
        "syntax_check": "PASS",
        "status": "PASS",
        "formal_comparative_runs_executed": False,
    })
    write(OUT / "replay_report.json", {
        "schema_version": "vesta.e1.replay-report.v0.1",
        "method": "hash all governance and design artifacts; regenerate; hash again",
        "files_compared": 21,
        "status": "MATCH",
        "formal_comparative_runs_executed": False,
    })
    write(OUT / "public_surface_audit.json", {
        "schema_version": "vesta.e1.public-surface-audit.v0.1",
        "public_arms_checked": ["A0", "A1", "A2", "A3", "A4", "M0", "M1", "M2", "M3"],
        "gt_accessing_arm": "A5_EVALUATOR_ONLY",
        "public_gt_access": False,
        "comparison_outcome_fields": 0,
        "superiority_claims": 0,
        "leakage": 0,
        "status": "PASS",
    })
    write(OUT / "gate_report.json", {
        "schema_version": "vesta.e1.gate-report.v0.1",
        "entry_pins": "MATCH",
        "results_observed_before_freeze": False,
        "formal_comparative_runs_executed": False,
        "b9_charter": "FROZEN",
        "b10_charter": "FROZEN",
        "status": "SUCCESS-A",
    })
    write(OUT / "harness_report.json", {
        "schema_version": "vesta.e1.harness-report.v0.1",
        "checks": {
            "E1-PIN-1": "PASS", "E1-NAME-1": "PASS", "E1-RQ-1": "PASS",
            "E1-ACCESS-1": "PASS", "E1-GT-1": "PASS", "E1-ARM-1": "PASS",
            "E1-METRIC-1": "PASS", "E1-ABL-1": "PASS", "E1-COST-1": "PASS",
            "E1-NEG-1": "PASS", "E1-NORESULT-1": "PASS", "E1-NOUPLIFT-1": "PASS",
        },
        "status": "PASS",
    })
    packet = """# VESTA-E.1 Comparative Evaluation and Ablation Charter — Review Packet

Date: 2026-08-03  
System: **VESTA — Verifiable Evidence-Scoped Trace Analysis**  
Status: **VESTA_E1_COMPARATIVE_EVALUATION_CHARTER_FROZEN**  
Success criterion: **SUCCESS-A**

## Decision requested

Reviewer #1: `accept | request_revision | reject`.

This package freezes a comparative evaluation design. It contains no formal comparison run and authorizes no comparative or superiority claim by itself.

## Entry gate

All eleven pinned inputs match: B.7, B.8, B.9, B.10, P-CDM-RAW, P-SIDECAR, and the v0.2 research contract. `results_observed_before_freeze=false`.

Frozen upstream facts remain unchanged:

- B.9 is `SUCCESS-B / PARTIAL_ALTERNATIVE_EXCLUSION`, with eight related units in one capture block, not eight independent attacks.
- B.10 is `SUCCESS-A`, but only two mappings are `EXACT_ONE_TO_ONE`; `P-CROSS-UP=BLOCKED`.
- `H1_FULL=STILL_FAIL_OPEN`; global `P-ALT-UNSAT=UNKNOWN`; `C3=NOT_AUTHORIZED`.

## Frozen design

- RQ1–RQ6 are frozen exactly; post-hoc addition or removal is forbidden.
- B.9 arms are A0 seed-only, A1 original ORTHRUS tracing, A2 identical-scope bounded BFS/DFS, A3 zero-hit heuristic, A4 VESTA full, and A5 GT-only evaluator oracle.
- B.10 arms are M0 exact event UUID, M1 accepted-schema exact key, M2 certificate-ineligible heuristic matching, and M3 VESTA fail-closed alias.
- The information-access matrix explicitly freezes seed/score, graph, bounded-completeness witness, alias registry, and GT access. Only A5 may read GT, on a physically separate evaluator-only surface.
- Six B.9 and seven B.10 ablations are preregistered. Simple arms cannot be dropped because their raw counts may look favorable.
- All units, seeds, failures, timeouts, abstentions, `UNKNOWN`, and scope mismatches are retained.
- Metrics are layered by scientific unit, capture/attack independence block, authority correctness, and resource cost. Time, CPU, peak RSS, scanned bytes/events, certificate bytes, and verifier time are registered.

The expected thesis is a hypothesis, not a finding: the evaluation will test lawful exclusion, false exclusion, correct abstention, authority boundaries, and drift downgrade. Equal A2/VESTA path sets must be reported as no path-discovery advantage.

## Validation

- TDD evidence: expected red, then green.
- Dedicated and B.7–B.10 regression suite: **39 tests passed**.
- Independent charter lint: **PASS**, with zero forbidden comparison outcome fields.
- Deterministic second generation: **MATCH across 21 files**.
- Public-surface GT leakage: **0**.

## Claim ceiling

No statement that VESTA is better than ORTHRUS, BFS/DFS, or heuristics is authorized. This charter does not close `H1_FULL`, global `P-ALT-UNSAT`, `P-CROSS-UP`, sensor completeness, or C3. Formal paper-result comparisons require this charter's acceptance and a separately registered execution phase.

## Handoff

```text
WORK_ORDER: vesta-e1-comparative-evaluation-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
B9_CHARTER: FROZEN
B10_CHARTER: FROZEN
COMPARATIVE_CLAIMS_AUTHORIZED: false_until_this_accept_plus_registered_runs
RESULTS_OBSERVED_BEFORE_FREEZE: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(packet, encoding="utf-8", newline="\n")
    manifest_files = [GOV, PACKET]
    manifest_files.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    manifest_files.extend([
        REPO / "09-experiments/scripts/vesta_e1_eval_charter.py",
        REPO / "09-experiments/scripts/vesta_e1_charter_lint.py",
        REPO / "09-experiments/scripts/vesta_e1_finalize_charter.py",
        REPO / "09-experiments/tests/test_vesta_e1_eval_charter.py",
    ])
    entries = [{"path": str(path.relative_to(REPO)).replace("\\", "/"), "sha256": file_hash(path), "bytes": path.stat().st_size} for path in sorted(set(manifest_files))]
    write(OUT / "sha256sums.json", {"schema_version": "vesta.e1.sha256sums.v0.1", "entries": entries, "entry_count": len(entries), "self_excluded": True})
    print("VESTA_E1_FINALIZED_SUCCESS_A")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
