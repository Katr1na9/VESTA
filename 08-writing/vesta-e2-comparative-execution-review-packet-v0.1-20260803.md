# VESTA-E.2 Registered Comparative and Ablation Execution — Review Packet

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
| RQ1 | PARTIALLY_SUPPORTED | A0 has no lawful exclusion authority; A1 also has none but all eight registered units are outside the pinned upstream POI input contract. |
| RQ2 | PARTIALLY_SUPPORTED | A2 and A4 path sets are equal; authority differs; false-exclusion direction is truth-inconclusive. |
| RQ3 | SUPPORTED | Removing the registered completeness witness collapses exclusion authority and never preserves same-grade exclusion. |
| RQ4 | PARTIALLY_SUPPORTED | Coverage and rejection tradeoff is observable, but false-comparable truth is unavailable. |
| RQ5 | PARTIALLY_SUPPORTED | All arms have separated deterministic operation costs and stage wall-clock telemetry; per-arm CPU, peak RSS, and inferential cost comparison remain unavailable. |
| RQ6 | SUPPORTED | Registered witness, scope, transfer, and verifier removals revoke or downgrade strong authority; global claims remain held. |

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
