## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u4_post_t0_capture_v0.1

# VESTA SDS.3-U4 Post-T0 Controlled-Naturalistic Capture — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_ISO_POSTRI_V02`. Exactly one new controlled-naturalistic acquisition was attempted under protocols frozen after T0, then the new raw bytes were immediately SHA-256 sealed. The declared timeline is strictly ordered: `2026-08-04T23:25:54.9824079+08:00 < 2026-08-04T23:43:34.0589081+08:00 < 2026-08-04T15:45:19.861052+00:00 < 2026-08-04T15:45:20.172140+00:00`.

The unit `SDS3U4-POSTT0-CTRL-BLOCK-0001` is acquisition-only and is not registered in the confirmatory denominator. U3 remains permanently non-confirmatory and its ID/raw were not reused. No isolation, candidate or rule-instance materialization, SDS/applicability/SAT/CARD_SHRINK evaluation, retuning, or downstream authorization occurred.

## Verification

- Hard pins: 15/15 MATCH.
- Acquisition label: `CLEAN`; raw `2378` bytes / `11` events.
- Independent auditor: MATCH (38/38).
- Dual deterministic metadata replay: MATCH (no recapture).
- TDD: red (missing issuer), then green (10 capture-free tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u4-post-t0-held-out-controlled-naturalistic-capture-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
T0_PINNED: true
T0: 2026-08-04T23:25:54.9824079+08:00
T1_PROTOCOL_FREEZE: 2026-08-04T23:43:34.0589081+08:00
T2_CAPTURE: 2026-08-04T15:45:19.861052+00:00
T3_RAW_SEAL: 2026-08-04T15:45:20.172140+00:00
TIMELINE_ORDER_PASS: true
STACK_ID: VESTA-POST-RI-STACK-v1
STACK_MANIFEST_HASH_MATCH: true
PRE_CAPTURE_PROTOCOLS_FROZEN: true
N_CAPTURE_ATTEMPTS: 1
CONTROLLED_CAPTURE_EXECUTED: true
UNIT_ID: SDS3U4-POSTT0-CTRL-BLOCK-0001
RAW_SHA256: da9bb288914a91dd388da99a35a145f64b92cb98154a16be958e1cf232632104
BYTE_COUNT: 2378
EVENT_COUNT: 11
ACQUISITION_LABEL: CLEAN
U3_RAW_REUSED: false
U3_REHABILITATED: false
CONFIRMATORY_UNIT_REGISTERED: false
ISOLATION_PERFORMED: false
CANDIDATES_MATERIALIZED: false
RULE_INSTANCES_MATERIALIZED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_U4_GATE: PASS_READY_FOR_ISO_POSTRI_V02
ISOLATION_AUTHORIZED_BY_THIS_RESULT: false
EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
