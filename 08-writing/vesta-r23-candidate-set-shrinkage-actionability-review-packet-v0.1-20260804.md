# VESTA R2.3 Candidate-Set Shrinkage and Actionability — Review Packet v0.1

Date: 2026-08-04  
Scope: sealed R2A.2 Catalog-v2 observations only

## Decision

`SUCCESS-A` protocol completion; empirical gate `FAIL_NO_CARD_LEVEL_SHRINKAGE`; hypothesis `H_B_SUPPORTED`.

All 156 sealed candidate-keyed observations were applied under the unchanged R12/R21 positive required-claim-presence semantics. Observation separation is Layer O only. Payload inequality, `BOTH` asymmetry, non-empty evidence, and source-pointer difference receive zero SAT-shrinkage credit. No frozen contradiction, exclusivity, scope-negative, or transferable-union exclusion channel exists; therefore no L1–L5 effect fired and no component-card SAT set shrank.

## Four layers

- O: see `layer_o_observation_separated.json`; actionability credit is zero.
- P: actionable=0; distinguished/no-card-shrink=39; nondiscriminating=0; protocol-failure=0.
- C: shrinking cards=0; single=0; multi=0.
- G: `H_B_SUPPORTED`.

## Validation

- Pins and sealed inputs: MATCH; R2A.2 observations not regenerated.
- Dual replay: `MATCH`.
- Independent auditor (no issuer import): `MATCH`.
- Tests: `9 tests OK` (red-before-green evidence retained).
- SECONDARY pairs untouched: 8; GT read: false.

## Material Passport and claim ceiling

Input: sealed R2A.2 Catalog-v2, `BOTH=156`; units: 39 PRIMARY pairs / 8 component cards; SAT authority: pinned positive required-claim presence; new negative authority: none. This is an additive diagnosis only. R2.1 FAIL, R2.2 diagnosis, R2A.2 implementation status, and P3.3 FAIL remain unchanged. No planner/R3, R1.3, Catalog-v3, support-semantics charter, Certified STOP, or superiority is authorized.

## Reviewer decision block

```text
WORK_ORDER: vesta-r23-candidate-set-shrinkage-actionability-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R2A2_PINNED: true
N_PRIMARY_PAIRS: 39
N_SECONDARY_UNTOUCHED: 8
N_INSTANCES_SCORED: 156
N_PAIR_ACTIONABLE: 0
N_PAIR_DISTINGUISHED_NO_CARD_SHRINK: 39
N_PAIR_NONDISCRIMINATING: 0
N_PAIR_PROTOCOL_FAILURE: 0
N_CARDS_CARD_SHRINK: 0
N_ACTIONABLE_SINGLE_ACTION: 0
N_ACTIONABLE_MULTI_ACTION: 0
H_RESULT: H_B_SUPPORTED
R23_EMPIRICAL_GATE: FAIL_NO_CARD_LEVEL_SHRINKAGE
R23_GATE: DIAGNOSIS_COMPLETE
HINT_R30: NOT_INDICATED
HINT_R13: NOT_INDICATED
HINT_SUPPORT_SEMANTICS: PASS_READY_FOR_SUPPORT_SEMANTICS_CHARTER
R30_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
SUPPORT_SEMANTICS_AUTHORIZED_BY_THIS_RESULT: false
R21_FAIL_UNCHANGED_UNLESS_DELTA_ACTIONABLE_UPDATED_BY_THIS_WO: true
R22_DIAGNOSIS_UNCHANGED: true
R2A2_IMPLEMENTATION_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
