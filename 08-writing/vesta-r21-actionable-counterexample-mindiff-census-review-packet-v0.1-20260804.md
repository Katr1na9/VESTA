# VESTA R2.1 Actionable Counterexample and MinDiff Census — Review Packet v0.1

## Material Passport

- Schema: ARS Material Passport 9
- Artifact type: deterministic experiment result and reproducibility audit
- Verification status: VERIFIED
- Scope: the exact 16 R1.2 multi-SAT cards
- External upload: none
- Evaluator-label use in issuer path: none

## Decision request

`Reviewer #1: accept | request_revision | reject`

```text
WORK_ORDER: vesta-r21-actionable-counterexample-mindiff-census-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R12_MULTI_SAT_CORPUS_PINNED: true
N_CARDS: 16
N_ACTIONABLE_MULTI_ACTION: 0
N_ACTIONABLE_SINGLE_ACTION: 0
N_DISTINGUISHABLE_BUT_INFEASIBLE: 0
N_NO_KNOWN_DISTINGUISHING_ACTION: 0
N_UNRESOLVABLE_UNDER_CATALOG: 16
N_POSSIBLY_OBSERVATIONALLY_EQUIVALENT: 0
R21_GATE: FAIL_NO_ACTIONABLE_DISTINCTION
R30_AUTHORIZED_BY_THIS_RESULT: false
R13_STARTED: false
U_LINE_STARTED: false
R12_FAIL_NO_CERTIFIED_STOP_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Frozen entry and corpus

- Pins: `59/59 MATCH`; inherited count checks also MATCH.
- Corpus: exactly 16 immutable R1.2 IDs; SAT/UNSAT/UNKNOWN sets match R12-SOL.
- R1.2 remains `FAIL_NO_CERTIFIED_STOP`, `STOP_NOT_ISSUED × 16`, `ALTERNATIVE_REMAINS_SAT × 16`.
- No card replacement, retargeting, candidate merge, Certified STOP, planner run, Oracle-gap run, or U-line execution occurred.

## Census result

The census enumerated `47` unordered conclusion-changing SAT pairs. Every pair has a non-empty structural MinDiff over the frozen public vocabulary. However, each card's complete set of feasible catalog reads preserved the original R1.2 SAT set. Thus the artifacts distinguish candidate commitments descriptively, but no registered observation changes the candidate outcome partition.

| Label | Count |
|---|---:|
| ACTIONABLE_MULTI_ACTION | 0 |
| ACTIONABLE_SINGLE_ACTION | 0 |
| DISTINGUISHABLE_BUT_INFEASIBLE | 0 |
| NO_KNOWN_DISTINGUISHING_ACTION | 0 |
| UNRESOLVABLE_UNDER_CATALOG | 16 |
| POSSIBLY_OBSERVATIONALLY_EQUIVALENT | 0 |

`R30_ELIGIBLE_CARDS = []`. This register is descriptive only; R3.0 remains unauthorized.

## Ambiguity typology

- T1: 0
- T2: 16
- T3 primary: 0
- T3 is also retained as an auxiliary warning on every T2 card: simultaneous support for multiple sealed single-value conclusions may indicate an overfine domain, but R2.1 performs no merge.

## Reproducibility and independence

- Dual replay: `MATCH`.
- Independent auditor: `PASS`; it imports no issuer module and rebuilds SAT sets, pair counts, MinDiff commitments, action predicates, and labels from pinned bytes.
- Tests: `27 passed`.
- Truth-blind lint and antipattern lint: PASS.

## Scientific ceiling

This is a complete negative actionability census, not a planner failure and not a STOP result. R1.2 and P3.3 negative results remain immutable. Superiority, R3.0, R3, R1.3, dynamic STOP, and U-line confirmation remain outside this work order.
