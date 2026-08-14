# VESTA R2.2 Observational Distinguishability and Catalog-Gap Audit — Review Packet v0.1

## Material Passport

- Schema: ARS Material Passport 9
- Artifact type: deterministic diagnostic audit and reproducibility package
- Verification status: VERIFIED
- Scope: the exact 47 R2.1 structural MinDiff pairs
- External upload: none
- Evaluator-label use: none

## Decision request

`Reviewer #1: accept | request_revision | reject`

```text
WORK_ORDER: vesta-r22-observational-distinguishability-catalog-gap-audit-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R21_PINNED: true
N_STRUCT_PAIRS: 47
N_ACTIONABLE_PAIRS: 0
N_OBSERVATIONALLY_EQUIVALENT: 8
N_CATALOG_MISSING: 39
N_ACTION_FEASIBLE_WITH_COST: 0
N_DISTINGUISHABLE_BUT_INFEASIBLE: 0
N_UNRESOLVABLE_UNDER_FROZEN_CORPUS: 0
R22_GATE: DIAGNOSIS_COMPLETE
HINT_R2E: NOT_INDICATED
HINT_R2A: PASS_READY_FOR_R2A_CATALOG_V2_CHARTER
HINT_NEW_CAPTURE: NOT_INDICATED
R2E_AUTHORIZED_BY_THIS_RESULT: false
R2A_AUTHORIZED_BY_THIS_RESULT: false
R23_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R12_FAIL_UNCHANGED: true
R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Frozen entry and layer registry

- Pins: `72/72 MATCH`, including 59 inherited R2.1/R1 pins.
- `Δ_struct = 47`, `Δ_observable = 47`, `Δ_actionable = 0`.
- Every R2.1 card still records `exists_observation_that_can_shrink_SAT_set=false`; any positive actionable count would have failed this protocol.

## Pair-level diagnosis

| Mutually exclusive label | Count |
|---|---:|
| OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY | 8 |
| DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING | 39 |
| DISTINGUISHING_ACTION_FEASIBLE_WITH_COST | 0 |
| DISTINGUISHABLE_BUT_INFEASIBLE | 0 |
| UNRESOLVABLE_UNDER_FROZEN_CORPUS | 0 |

The eight query pairs retain anchor support and non-anchor direct witnesses in separate observation fields, but both sealed values are simultaneously compatible; they are equivalence candidates only and are not merged. The 39 component pairs have candidate-specific claim IDs, stages, source pointers, bindings, and dependency bytes, while R2.1 materializes card-level unions/histograms and one shared SAT cell; they are catalog-aggregation gaps.

## Route hints and ceiling

- `HINT_R2A=PASS_READY_FOR_R2A_CATALOG_V2_CHARTER` because 39/47 pairs are catalog-missing diagnoses.
- `HINT_R2E=NOT_INDICATED` and `HINT_NEW_CAPTURE=NOT_INDICATED`.
- All hints are non-authorizing. No candidate quotient, catalog-v2 execution, planner, Oracle-gap audit, dynamic STOP, or U-line run occurred.
- `proposed_action_drafts.jsonl` is empty; R2.2 does not count a speculative action as actionable.

## Reproducibility

- Independent auditor: `PASS`; it imports no issuer module and recomputes pair commitments and labels from pinned bytes.
- Dual replay: `MATCH`.
- Tests: `34 passed`.
- Antipattern and claim-ledger fences: PASS.
