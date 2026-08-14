# VESTA R2A.1 Candidate-Preserving Read-Only Catalog-v2 Charter — Review Packet v0.1

## Material Passport

- Origin Skill: experiment-agent
- Origin Mode: plan
- Origin Date: 2026-08-04
- Verification Status: UNVERIFIED
- Version Label: code_plan_v1
- Charter Integrity Status: VERIFIED (independent schema audit and deterministic replay)
- Execution note: design artifact only; no Catalog-v2 observation or SAT/actionability run occurred

## Decision request

`Reviewer #1: accept | request_revision | reject`

```text
WORK_ORDER: vesta-r2a1-candidate-preserving-catalog-v2-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R22_PINNED: true
N_PRIMARY_PAIRS: 39
N_SECONDARY_EQUIVALENCE_PAIRS: 8
EXECUTION_PERFORMED: false
CATALOG_V2_ACTIONS_EXECUTED: false
SAT_SETS_RESCORED: false
QUERY_EQUIVALENCE_MERGED: false
R2A1_GATE: PASS_READY_FOR_R2A2_IMPLEMENTATION_CHARTER_COMPLETE
R2A2_AUTHORIZED_BY_THIS_RESULT: false
R23_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED: true
R22_DIAGNOSIS_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Frozen entry and target registers

- Pins: `81/81 MATCH` (9 direct R2.2 pins plus 72 inherited/revalidated pins).
- The accepted R2.2 pin file's mojibake display path for `SCIENCE-CONTRACT` was resolved by pin ID to `08-writing/研究考察报告v0.2.md`; the expected and actual hash remain `6825cff2…e51c4`. No upstream byte changed.
- PRIMARY is the exact 39 rows with `label=DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING`; set equality and copied candidate fields were independently checked.
- SECONDARY is the exact eight query-equivalence rows. `NO_MERGE`, `NO_R2A_SUCCESS_CREDIT`, and `NO_CATALOG_V2_TARGET` are all hard true.

## Catalog-v2 charter

Four candidate-preserving read-only templates are frozen over registered component predicates: claim/pointer, stage/dependency, subject/object binding, and claim/source type. Every future observation must retain claim IDs, stages, exact source pointers, subject/object bindings, support class, and zero-hit legality. Candidate identity may key a projection but cannot determine its answer.

The canonical outcome partition is `QI_ONLY | QJ_ONLY | BOTH | ZERO_HIT_LEGAL | MALFORMED`. `MALFORMED` is protocol failure; `ZERO_HIT_LEGAL` is not absence authority. R2.1 union/histogram outputs remain available only as controls and cannot be the sole PRIMARY outcome cell.

The frozen cost is a deterministic ordinal `catalog_v2_registered_read_cost_unit`; it is not wall time, LLM-token count, or scientific utility. All future R2.3 recovery predicates remain `evaluated=false, count=null`.

## Fence and reproducibility evidence

- Catalog-v2 execution, corpus observation materialization, SAT rescoring, query merging, R2A.2/R2.3/R3 startup, superiority, and git publication: all false.
- Independent auditor: `PASS`; `issuer_module_imported=false`; it revalidates pins, exact 39/8 sets, schemas, costs, and fences without importing the issuer.
- Dual deterministic replay: `MATCH`.
- Tests: `42 passed`, including the required pre-executor red failure and schema/fence/set-equality regressions.

## Claim ceiling

This result freezes an implementation interface only. It does not recover actionability, does not alter `Δ_actionable=0`, does not authorize R2A.2 or R2.3, and does not reopen R3 or Certified STOP. The only readiness statement is non-authorizing: a separate R2A.2 work order may now be requested after Reviewer #1 accepts this package.
