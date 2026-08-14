## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_iso_postri_v0.1

# VESTA SDS.3 ISO-POSTRI Held-Out Confirmatory Isolation — Review Packet

## Outcome

`SUCCESS-B / ISOLATION_REJECTED`. The U3 raw identity, seal, single-attempt census, dry-validation non-count, lineage separation, and all entry pins pass. Isolation is nevertheless rejected fail-closed because the accepted PSF governance declares `frozen_at=2026-08-04T23:00:00+08:00`, which is not earlier than the U3 protocol freeze at `2026-08-04T22:39:28.1938709+08:00`.

PSF file creation/seal diagnostics precede the U3 protocol freeze, and U3 governance hash-pins the PSF stack. The preregistered ISO rule makes declared governance timestamps primary and forbids file metadata or causal dependency from overriding a contradictory declaration. Therefore the unit is not registered; this is `SUCCESS-B`, not a repairable SUCCESS-A inside this work order.

## Verification

- Independent auditor: `MATCH` (28/28); issuer imported: `false`.
- Dual deterministic replay: `MATCH`.
- Tests: 62 passed.
- Timeline failure code: `STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE`.

## Claim ceiling

No candidate generation, RI2 enumeration, channel applicability, SDS, SAT, or CARD_SHRINK execution occurred. Historical CTRL and RI2 diagnostic instances were not promoted. `EXEC_AUTHORIZED_BY_THIS_RESULT=false`.

## Decision block

```text
WORK_ORDER: vesta-sds3-iso-postri-held-out-confirmatory-isolation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-B
U3_PINNED: true
POST_RI_STACK_PINNED: true
STACK_ID: VESTA-POST-RI-STACK-v1
DENOMINATOR_UNIT: NONE
CONFIRMATORY_SET_STATUS: REJECTED
N_CONFIRMATORY_UNITS_REGISTERED: 0
RAW_SHA256_MATCH: true
BYTE_COUNT: 2572
EVENT_COUNT: 11
TIMELINE_INTEGRITY: FAIL
DRY_VALIDATION_NONCOUNT_PROVEN: true
HISTORICAL_CTRL_SEPARATED: true
LINEAGE_CLEAN: true
CANDIDATES_MATERIALIZED: false
RULE_INSTANCES_MATERIALIZED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ISO_POSTRI_GATE: ISOLATION_REJECTED
EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
