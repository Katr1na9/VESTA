## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_iso_postri_v02_v0.1

# VESTA SDS.3 ISO-POSTRI-v0.2 Held-Out Confirmatory Isolation — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_CANDIDATE_AND_INSTANCE_MATERIALIZATION`. The sealed U4 unit `SDS3U4-POSTT0-CTRL-BLOCK-0001` is registered as the sole `ISOLATED_AND_PINNED` post-RI confirmatory denominator. Raw identity, strict `T0<T1<T2<T3` ordering, one-attempt census, dry-validation non-count, lineage separation, and stack immutability all passed.

This is eligibility only. No candidates, rule instances, channel applicability, SDS, SAT, or CARD_SHRINK were materialized or executed. U3 remains `ISOLATION_REJECTED_TIMELINE` with zero confirmatory credit. This result does not authorize EXEC.

## Verification

- Pins: 20/20 MATCH.
- Independent auditor: MATCH (29/29).
- Dual deterministic replay: MATCH.
- TDD: red (missing issuer), then green (10 tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-iso-postri-v02-held-out-confirmatory-isolation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
U4_PINNED: true
POST_RI_STACK_PINNED: true
STACK_ID: VESTA-POST-RI-STACK-v1
DENOMINATOR_UNIT: SDS3U4-POSTT0-CTRL-BLOCK-0001
CONFIRMATORY_SET_STATUS: ISOLATED_AND_PINNED
N_CONFIRMATORY_UNITS_REGISTERED: 1
RAW_SHA256_MATCH: true
BYTE_COUNT: 2378
EVENT_COUNT: 11
TIMELINE_INTEGRITY: PASS
T0_T1_T2_T3_ORDER_PASS: true
DRY_VALIDATION_NONCOUNT_PROVEN: true
U3_REJECTION_PRESERVED: true
HISTORICAL_CTRL_SEPARATED: true
LINEAGE_CLEAN: true
CANDIDATES_MATERIALIZED: false
RULE_INSTANCES_MATERIALIZED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ISO_POSTRI_V02_GATE: PASS_READY_FOR_CANDIDATE_AND_INSTANCE_MATERIALIZATION
EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
UPLOAD: Reviewer #1 accept | request_revision | reject
REQUEST: Reviewer #1 accept | request_revision | reject
```
