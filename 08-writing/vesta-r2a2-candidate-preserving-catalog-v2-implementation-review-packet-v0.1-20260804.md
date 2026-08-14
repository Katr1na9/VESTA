# VESTA R2A.2 Candidate-Preserving Catalog-v2 Implementation and Lineage Validation — Review Packet v0.1

## Material Passport

- Origin Skill: experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: exp_result_v1
- Experiment Type: deterministic generic implementation/lineage validation
- Working Directory: `C:/Users/35393/Desktop/workspace/Project05-Zotero`
- External Upload: none

## Decision request

`Reviewer #1: accept | request_revision | reject`

```text
WORK_ORDER: vesta-r2a2-candidate-preserving-catalog-v2-implementation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R2A1_PINNED: true
N_PRIMARY_PAIRS: 39
N_SECONDARY_UNTOUCHED: 8
N_TEMPLATES: 4
N_INSTANCES: 156
N_MALFORMED: 0
SAT_SETS_RESCORED: false
ACTIONABILITY_EVALUATED: false
QUERY_EQUIVALENCE_MERGED: false
R2A2_GATE: PASS_READY_FOR_R23_SAT_SHRINKAGE_CHARTER
R23_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED: true
R22_DIAGNOSIS_UNCHANGED: true
R2A1_CHARTER_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Entry and scope

- Pins: `96/96 MATCH` (15 direct R2A.1 plus 81 inherited pins).
- PRIMARY is the exact accepted 39-pair set; every pair has exactly the four frozen template instances.
- All eight SECONDARY pairs remain untouched: no observation, merge, rewrite, or success credit.

## Implementation result

- Materialized candidate-preserving instances: `156/156`; explicit holes: `0`.
- Partition histogram: `QI_ONLY=0`, `QJ_ONLY=0`, `BOTH=156`, `ZERO_HIT_LEGAL=0`, `MALFORMED=0`.
- Each sealed record retains candidate-keyed claim IDs, stages, source pointers, subject/object bindings, matched predicate values, cost, and raw record lineage.
- Lineage binds exact public artifact bytes and uniquely addressed node/edge/claim content hashes. Candidate identity binds scope but never supplies the observation answer.
- No union/histogram control was emitted; the required control JSONL is empty.

## Verification

- Independent verifier: `PASS` with `issuer_module_imported=false`; it reconstructs all instances and lineage from pinned case bytes.
- Dual deterministic replay: `MATCH` (byte-identical tree hashes).
- Tests: `52 passed`, including the pre-executor red failure and R2A.1/R2.2/R2.1/R1 regressions.
- Truth-blind, claim-ledger, science-fence, and antipattern gates: PASS.

## Claim ceiling

This result establishes implementation and lineage validity only. It does not evaluate remaining hypothesis sets, recover actionability, authorize planning, alter prior failure gates, or reopen R3/Certified STOP. `PASS_READY_FOR_R23_SAT_SHRINKAGE_CHARTER` is a non-authorizing readiness gate; R2.3 requires a separate accepted work order.
