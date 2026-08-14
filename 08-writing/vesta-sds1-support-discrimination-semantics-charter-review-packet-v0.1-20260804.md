# VESTA SDS.1 Support / Discrimination Semantics Charter — Review Packet v0.1

## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: plan + deterministic validation
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds1_charter_v0.1

## Decision

`SUCCESS-A`; `PASS_READY_FOR_SDS2_IMPLEMENTATION_CHARTER_COMPLETE`. This package freezes semantics and audit schemas only. It executes no discrimination rule, rescales no SAT set, and grants no downstream authorization.

## Frozen semantics

Exactly four exclusion channels are registered: C1 exclusive binding, C2 explicit contradiction, C3 BC-authorized required absence, and C4 nontransferable support. Implementation priority is C2 → C1 → C4 → C3. Every channel is fail-closed and every future exclusion must serialize the complete obligation → observation → rule → authority/BC → UNSAT audit chain.

Payload difference, pointer difference, observation separation, `BOTH` asymmetry, and zero-hit without BC have no effect. Evaluator labels, final SAT tags, and attack-class labels cannot create rules.

## Corpus boundary

The exact 39 R2.3 PRIMARY pairs are diagnostic-only for requirement mining and future SDS.2 dry-debug. They are not a confirmatory denominator. The confirmatory set remains `PLACEHOLDER_REQUIRES_SDS3_CHARTER`; moving diagnostic pairs after peeking is `PROTOCOL_FAIL`.

## Validation

- Entry and nested pins: MATCH.
- Dual deterministic replay: `MATCH`.
- Independent schema auditor, without issuer import: `PASS`.
- Tests: `9 tests OK`; red-before-green evidence retained.
- R2.3 results and positive-presence baseline: immutable.

## Claim ceiling

SDS.1 establishes only a preregistered semantic interface. It does not show that any channel is instantiated on natural data, that any candidate becomes UNSAT, or that any card shrinks. SDS.2, SDS.3, R1.3, R3.0, Catalog-v3, Certified STOP, and superiority remain unauthorized.

## Reviewer decision block

```text
WORK_ORDER: vesta-sds1-support-discrimination-semantics-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R23_PINNED: true
R23_RESULT_IMMUTABLE: true
POSITIVE_PRESENCE_ONLY_BASELINE_PINNED: true
N_ALLOWED_CHANNELS: 4
EXECUTION_PERFORMED: false
RULES_FIRED_ON_CORPUS: false
SAT_SETS_RESCORED: false
CATALOG_V3_STARTED: false
QUERY_EQUIVALENCE_MERGED: false
SDS1_GATE: PASS_READY_FOR_SDS2_IMPLEMENTATION_CHARTER_COMPLETE
SDS2_AUTHORIZED_BY_THIS_RESULT: false
SDS3_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R23_H_B_UNCHANGED: true
R21_FAIL_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
