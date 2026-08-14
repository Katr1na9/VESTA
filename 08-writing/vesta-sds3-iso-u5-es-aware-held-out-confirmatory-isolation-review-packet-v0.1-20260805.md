## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_iso_u5_v0.1

# VESTA SDS.3 ISO-U5 ES-aware Held-Out Confirmatory Isolation — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_ES_AWARE_MATERIALIZATION`. The sealed U5 unit `SDS3U5-ESAWARE-CTRL-BLOCK-0001` is registered as the sole ES-aware confirmatory denominator with `credit_scope=ELIGIBILITY_ONLY`. Raw identity, strict `T0<T1<T2<T3`, one-attempt anti-shopping, lineage separation, and stack/protocol immutability passed.

This is isolation eligibility only. No ES materialization, competition audit, Authority/Witness, SDS, SAT, or CARD_SHRINK was executed or authorized. U3 remains rejected; U4 remains a non-ES-aware historical denominator.

## Verification

- Pins: 24/24 MATCH.
- Independent auditor: MATCH (30/30).
- Dual deterministic replay: MATCH.
- TDD: red (missing issuer), then green (11 tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-iso-u5-es-aware-held-out-confirmatory-isolation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
U5_PINNED: true
ES_AWARE_STACK_PINNED: true
STACK_ID: VESTA-ES-AWARE-STACK-v1
DENOMINATOR_UNIT: SDS3U5-ESAWARE-CTRL-BLOCK-0001
CONFIRMATORY_SET_STATUS: ISOLATED_AND_PINNED
N_CONFIRMATORY_UNITS_REGISTERED: 1
RAW_SHA256_MATCH: true
BYTE_COUNT: 2519
EVENT_COUNT: 12
TIMELINE_INTEGRITY: PASS
T0_T1_T2_T3_ORDER_PASS: true
SINGLE_ATTEMPT_PROVEN: true
ANTI_SHOPPING_PASS: true
U3_REJECTION_PRESERVED: true
U4_NON_ES_AWARE_SEPARATED: true
LINEAGE_CLEAN: true
STACK_UNCHANGED: true
PROTOCOL_PACKAGE_UNCHANGED: true
ES_MATERIALIZATION_PERFORMED: false
COMPETITION_AUDIT_PERFORMED: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
SDS3_ISO_U5_GATE: PASS_READY_FOR_ES_AWARE_MATERIALIZATION
ES_MATERIALIZATION_AUTHORIZED_BY_THIS_RESULT: false
COMPETITION_AUDIT_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
