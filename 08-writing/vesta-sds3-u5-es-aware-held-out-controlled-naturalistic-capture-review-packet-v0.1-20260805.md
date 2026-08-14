## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u5_es_aware_capture_v0.1

# VESTA SDS.3 U5 ES-aware Single Held-Out Capture — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_U5_ISOLATION`. Exactly one new unit `SDS3U5-ESAWARE-CTRL-BLOCK-0001` was captured under the frozen U5 protocol and sealed immediately. Raw SHA-256 is `e2f5e37d5f7769315eb25f3c5d68750bd34001034a30bf093e77a6d46f9fecbb` (2519 bytes, 12 events). Timeline order `T0 < T1 < T2 < T3` passed.

The acquisition label is `CLEAN` and concerns protocol/sensor/retention/identity integrity only. ES annotations contain only predeclared scenario declarations and observed event-pointer bindings; missing ES fields are reported honestly and caused no retry. No isolation, confirmatory registration, ES materialization, competition audit, Authority/Witness, SDS/SAT/CARD_SHRINK, or downstream authorization occurred.

## Verification

- Entry pins: 23/23 MATCH.
- Independent auditor: MATCH (45/45).
- Metadata replay without recapture: MATCH.
- TDD: RED (missing issuer) → GREEN (11 tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u5-es-aware-held-out-controlled-naturalistic-capture-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
T0_PINNED: true
T0: 2026-08-05T12:00:00+08:00
T1_PROTOCOL_FREEZE: 2026-08-05T20:22:40.8200012+08:00
T2_CAPTURE: 2026-08-05T12:48:21.551246+00:00
T3_RAW_SEAL: 2026-08-05T12:48:21.861872+00:00
TIMELINE_ORDER_PASS: true
STACK_ID: VESTA-ES-AWARE-STACK-v1
STACK_MANIFEST_HASH_MATCH: true
PROTOCOL_PACKAGE_SHA256_MATCH: true
N_CAPTURE_ATTEMPTS: 1
CONTROLLED_CAPTURE_EXECUTED: true
UNIT_ID: SDS3U5-ESAWARE-CTRL-BLOCK-0001
RAW_SHA256: e2f5e37d5f7769315eb25f3c5d68750bd34001034a30bf093e77a6d46f9fecbb
BYTE_COUNT: 2519
EVENT_COUNT: 12
ACQUISITION_LABEL: CLEAN
U4_RAW_REUSED: false
U3_RAW_REUSED: false
COMPLETENESS_CONDITIONED_RETRY: false
COMPETITION_SET_PEEK_BEFORE_SEAL: false
CONFIRMATORY_UNIT_REGISTERED: false
ISOLATION_PERFORMED: false
ES_MATERIALIZATION_PERFORMED: false
COMPETITION_AUDIT_PERFORMED: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
SDS3_U5_CAPTURE_GATE: PASS_READY_FOR_U5_ISOLATION
ISOLATION_AUTHORIZED_BY_THIS_RESULT: false
ES_MATERIALIZATION_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
