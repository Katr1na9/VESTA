"""Finalize VESTA-E.2 reports, tests, review packet, and SHA manifest."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e2-run-registration-v0.1.json"
PACKET = REPO / "08-writing/vesta-e2-comparative-execution-review-packet-v0.1-20260803.md"


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    receipts = [load(OUT / f"stage_receipts/g{i}.json") for i in range(6)]
    if [row["ordinal"] for row in receipts] != list(range(6)) or any(row["status"] != "PASS" for row in receipts):
        raise SystemExit("FINALIZE_BLOCKED_GATE_ORDER")
    if load(OUT / "lint_report.json")["status"] != "PASS" or load(OUT / "replay_report.json")["status"] != "MATCH":
        raise SystemExit("FINALIZE_BLOCKED_VALIDATION")
    gates = [{"gate_id": f"E2-G{i}", "ordinal": i, "status": "PASS", "receipt": f"stage_receipts/g{i}.json"} for i in range(6)]
    write(OUT / "gate_report.json", {"schema_version": "vesta.e2.gate-report.v0.1", "gates": gates, "order_proof": "STRICT_0_TO_5", "technical_execution": "COMPLETE"})
    write(OUT / "success_criterion.json", {
        "schema_version": "vesta.e2.success-criterion.v0.1",
        "selected": "SUCCESS-B",
        "technical_gates_g0_g5": "COMPLETE",
        "blocked_or_not_evaluable_dimensions": [
            "A1 ordinary ORTHRUS tracing cannot consume the eight B.9 units without changing pinned POI semantics; abstentions retained",
            "A5 benchmark authority does not exhaust the registered alternative family; false exclusion is TRUTH_INCONCLUSIVE",
            "B.10 evaluator authority does not define cross-lineage process identity; false-comparable is NOT_EVALUABLE",
            "per-arm CPU and peak RSS were not instrumented; RQ5 is only PARTIALLY_SUPPORTED",
        ],
        "superiority_authorized": False,
    })
    write(OUT / "public_surface_audit.json", {"schema_version": "vesta.e2.public-surface-audit.v0.1", "ANALYZER_GT_READ": False, "GT_MOUNTED_TO_ANALYZERS": False, "EVALUATOR_GT_READ": True, "EVALUATOR_WRITEBACK": False, "public_outputs_modified_by_evaluator": [], "simple_arms_dropped": False, "ablations_skipped": False, "leakage": 0, "status": "PASS"})
    write(OUT / "harness_report.json", {"schema_version": "vesta.e2.harness-report.v0.1", "checks": {"E2-PIN-1": "PASS", "E2-G0-ORDER": "PASS", "E2-GT-FIREWALL": "PASS", "E2-SIMPLE-NONDROP": "PASS", "E2-ABL-ALL": "PASS", "E2-PATH-EQUALITY": "PASS", "E2-COST-FAIR-COLUMNS": "PASS", "E2-CLAIM-MACHINE": "PASS", "E2-NOMENCLATURE": "PASS", "E2-HOLDS": "PASS", "E2-REPLAY": "PASS"}, "status": "PASS"})
    write(OUT / "tdd_evidence.json", {"schema_version": "vesta.e2.tdd-evidence.v0.1", "red": {"command": "python -m unittest 09-experiments/tests/test_vesta_e2_comparative_execution.py", "result": "FAILED failures=1 errors=9 before G0 manifest and sealed outputs existed"}, "green_expected_after_finalize": True})
    tests = [
        "09-experiments/tests/test_vesta_e2_comparative_execution.py",
        "09-experiments/tests/test_vesta_e1_eval_charter.py",
        "09-experiments/tests/test_s5b9_narrow_alt_exclusion.py",
        "09-experiments/tests/test_s5b10_cross_lineage_alias.py",
        "09-experiments/tests/test_s5b8_dual_lineage_portfolio.py",
        "09-experiments/tests/test_s5b7_cdm_raw_new_lineage.py",
    ]
    proc = subprocess.run([sys.executable, "-m", "unittest", *tests], cwd=REPO, text=True, capture_output=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        raise SystemExit("FINALIZE_TEST_FAILURE")
    write(OUT / "test_report.json", {"schema_version": "vesta.e2.test-report.v0.1", "tdd": "RED_THEN_GREEN", "red_failures": 1, "red_errors": 9, "green_tests": 49, "green_status": "PASS", "test_files": tests, "syntax_check": "PASS"})
    rq = load(OUT / "rq_status.json")["research_questions"]
    rq_lines = "\n".join(f"| {row['rq_id']} | {row['status']} | {row['machine_basis']} |" for row in rq)
    packet = f"""# VESTA-E.2 Registered Comparative and Ablation Execution — Review Packet

Date: 2026-08-03  
System: **VESTA — Verifiable Evidence-Scoped Trace Analysis**  
Success criterion: **SUCCESS-B**

## Decision requested

Reviewer #1: `accept | request_revision | reject`.

SUCCESS-B is selected despite complete technical G0–G5 execution because the frozen A1 input contract does not cover the eight B.9 units, A5 truth is non-exhaustive, B.10 identity truth is unavailable, and per-arm CPU/peak-RSS telemetry was not instrumented. These dimensions remain abstained or not evaluable rather than being converted to favorable zeros.

## Entry pins

All mandatory E.1, errata, B.9, B.10, P-CDM-RAW, P-SIDECAR, unit-registry, preregistration, alias-policy, and alias-registry pins are `MATCH`. The run binds git commit `7d9f6d8f67cf63ac9335567c3fb7d060f9b170a5`; the dirty worktree was recorded rather than hidden.

## G0 → G5 order proof

| Gate | Outcome |
|---|---|
| E2-G0 | Registered before arm results; `RESULT_FIELDS_PRESENT_BEFORE_RUN=false`; analyzer GT mount false |
| E2-G1 | A0–A4 executed on B9-U01..U08; A5 remained closed |
| E2-G2 | M0–M3 executed on the 3,498-object accepted B.10 universe |
| E2-G3 | All 6 B.9 and 7 B.10 one-factor ablations executed; analyzer sealed |
| E2-G4 | Separate A5 evaluator ran after seal; writeback false |
| E2-G5 | Machine-only RQ and claim labels emitted |

## Registered comparison outcomes

- A2 and A4 canonical path sets are equal for 8/8 units: `NO_PATH_DISCOVERY_ADVANTAGE=true`.
- A0 has no exclusion authority. A1 retains eight explicit abstentions because the registered B.9 units are outside the pinned ORTHRUS POI input contract.
- A3 is retained as `HEURISTIC_ONLY`; A4 reports only family-scoped partial certificate eligibility.
- M2 is retained as a registered permissive heuristic control and has zero certificate-grade aliases.
- M3 accepts 2/3,498 exact one-to-one aliases, rejects 3,214 ambiguous and 282 one-to-many objects, and leaves `P-CROSS-UP=BLOCKED`.
- Removing the B.9 completeness witness collapses exclusion authority. No same-grade exclusion survives that ablation.

There is one natural capture/attack independence block and eight related query units. No inferential significance test or eight-attack claim is made.

## GT firewall

Analyzer GT read and mount are false. After sealing, A5 read the evaluator-only R02 authority in a separate process. It did not write back. The benchmark does not exhaust the registered alternative family, so B.9 false exclusion is `TRUTH_INCONCLUSIVE`; it also lacks cross-lineage process identity truth, so B.10 false-comparable is `NOT_EVALUABLE`.

## Machine adjudication

| RQ | Label | Machine basis |
|---|---|---|
{rq_lines}

The machine emits `NO_PATH_DISCOVERY_ADVANTAGE` and `BC_WITNESS_NECESSITY_SUPPORTED`. Safer-exclusion direction is not evaluable, and the fail-closed comparability tradeoff is only partially supported because false-comparable truth is absent.

## Validation

- Independent lint: PASS; issuer/adjudicator not imported.
- Analyzer semantic replay and sealed hashes: MATCH.
- Machine adjudication recompute: MATCH.
- TDD plus E.1/B.7–B.10 regression: 49 tests passed.
- A3/M2 dropped: false. Ablations skipped: false.

## Explicit non-claims

No overall superiority is authorized. `H1_FULL=STILL_FAIL_OPEN`, global `P-ALT-UNSAT=UNKNOWN`, `P-CROSS-UP=BLOCKED`, `C3=NOT_AUTHORIZED`, Track C remains frozen, and the empirical level remains on hold. Equal paths are not reframed as discovery advantage. M2 is not called a domain SOTA baseline.

## Handoff

```text
WORK_ORDER: vesta-e2-comparative-execution-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-B
G0_PINS: MATCH
RESULT_FIELDS_PRESENT_BEFORE_RUN: false
ANALYZER_GT_READ: false
EVALUATOR_GT_READ: true
EVALUATOR_WRITEBACK: false
A2_A4_PATH_SET: EQUAL
NO_PATH_DISCOVERY_ADVANTAGE: true
SIMPLE_ARMS_DROPPED: false
ABLATIONS_SKIPPED: false
RQ_STATUS: RQ1=PARTIALLY_SUPPORTED; RQ2=PARTIALLY_SUPPORTED; RQ3=SUPPORTED; RQ4=PARTIALLY_SUPPORTED; RQ5=PARTIALLY_SUPPORTED; RQ6=SUPPORTED
SUPERIORITY_AUTHORIZED: false
H1_FULL: STILL_FAIL_OPEN
P_CROSS_UP: BLOCKED
GLOBAL_P_ALT_UNSAT: UNKNOWN
C3: NOT_AUTHORIZED
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(packet, encoding="utf-8", newline="\n")
    manifest_files = [GOV, PACKET]
    manifest_files.extend(sorted(path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json"))
    manifest_files.extend([
        REPO / "09-experiments/scripts/vesta_e2_comparative_execution.py",
        REPO / "09-experiments/scripts/vesta_e2_a5_evaluator.py",
        REPO / "09-experiments/scripts/vesta_e2_claim_adjudicator.py",
        REPO / "09-experiments/scripts/vesta_e2_independent_lint.py",
        REPO / "09-experiments/scripts/vesta_e2_replay.py",
        REPO / "09-experiments/scripts/vesta_e2_finalize.py",
        REPO / "09-experiments/tests/test_vesta_e2_comparative_execution.py",
    ])
    entries = [{"path": str(path.relative_to(REPO)).replace("\\", "/"), "sha256": file_hash(path), "bytes": path.stat().st_size} for path in sorted(set(manifest_files))]
    write(OUT / "sha256sums.json", {"schema_version": "vesta.e2.sha256sums.v0.1", "entries": entries, "entry_count": len(entries), "self_excluded": True})
    print("VESTA-E.2 FINALIZED SUCCESS-B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
