# VESTA-E.1 Comparative Evaluation and Ablation Charter — Review Packet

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
