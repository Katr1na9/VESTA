## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate + protocol freeze
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u5_es_aware_capture_protocol_freeze_v0.1

# VESTA SDS.3 U5 ES-aware Capture Protocol Freeze — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_U5_CAPTURE`. T0 is the accepted ES-aware stack governance timestamp `2026-08-05T12:00:00+08:00`; T1 is `2026-08-05T20:22:40.8200012+08:00` and strictly follows T0. The sealed protocol package hash is `76d5fc91f22bc02d951babcd5bb7e3f6393d0ca5200ce7e09de23d41f54720bb`.

The package freezes one new controlled-naturalistic capture attempt, one fixed new block, sensor/coverage/retention ceilings, ES field provenance, all analysis versions, historical non-reuse, and anti-retry/shopping constraints. `VESTA-ES-AWARE-STACK-v1` remains byte-identical.

No U5 byte, capture marker, isolation, ES materialization, competition audit, Authority/Witness, SDS/applicability/SAT/CARD_SHRINK, retrofit, fixture promotion, or downstream authorization occurred. `PASS_READY_FOR_U5_CAPTURE` is readiness to request a separate Owner authorization; it is not capture authorization.

## Verification

- Entry pins: 28/28 MATCH.
- Independent auditor: MATCH (47/47).
- Dual replay: MATCH.
- TDD: RED (missing issuer) → GREEN (14 tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u5-es-aware-capture-protocol-freeze-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ES_AWARE_STACK_PINNED: true
STACK_ID: VESTA-ES-AWARE-STACK-v1
STACK_MANIFEST_HASH_UNCHANGED: true
STACK_CONTENT_CHANGED: false
T0_PRESENT: true
T1_PRESENT: true
T1_AFTER_T0: true
CAPTURE_PROTOCOL_FROZEN: true
ES_FIELD_ACQUISITION_PROTOCOL_FROZEN: true
SENSOR_RETENTION_FROZEN: true
BLOCK_PARTITION_FROZEN: true
NO_SILENT_DEFAULTS: true
NO_COMPLETENESS_CONDITIONED_RETRY: true
NO_COMPETITION_SET_PEEK_BEFORE_SEAL: true
U4_U3_NONREUSE: true
ES4_FIXTURE_NONCREDIT: true
U5_CAPTURE_PERFORMED: false
U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
ISOLATION_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
SDS3_U5_PROTOCOL_FREEZE_GATE: PASS_READY_FOR_U5_CAPTURE
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
