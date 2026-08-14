## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u3_post_ri_capture_v0.1

# VESTA SDS.3-U3 Post-RI Held-Out Controlled-Naturalistic Capture — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_POST_RI_ISOLATION`. Exactly one new post-stack-freeze controlled-naturalistic acquisition attempt was made under protocols frozen before the first captured event. The resulting raw bytes were immediately SHA-256 sealed. Acquisition integrity is `CLEAN`; this label concerns protocol/sensor/retention/identity only, never SDS applicability or effect.

No isolation, confirmatory registration, candidate materialization, rule-instance enumeration, SDS execution, applicability inspection, SAT rescoring, or CARD_SHRINK scoring occurred. This result does not authorize any next phase.

## Frozen identity and seal

- Stack: `VESTA-POST-RI-STACK-v1` / `6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816`.
- Unit: `SDS3U3-POSTRI-CTRL-BLOCK-0001`; historical `SDS3U2-CTRL-BLOCK-0001` was not reused.
- Raw SHA-256: `ff660b2689fb1e7d8347e2e2ff68ca2619596754c5c3fc07805b9d67eeccb3ce`; bytes: 2572; events: 11.
- Independent auditor: `MATCH` (31/31); issuer imported: `false`.
- Deterministic metadata replay: `MATCH`; tests: 52 passed.

## Claim ceiling

`ACQUIRED_CLEAN != ISOLATED_AND_PINNED != CARD_SHRINK`. One controlled-naturalistic capture is neither an open-world nor a cross-capture claim. Post-RI natural CARD_SHRINK remains `NOT_TESTED`.

## Decision block

```text
WORK_ORDER: vesta-sds3-u3-post-ri-held-out-controlled-naturalistic-capture-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
POST_RI_STACK_PINNED: true
STACK_ID: VESTA-POST-RI-STACK-v1
STACK_MANIFEST_HASH_MATCH: true
PRE_CAPTURE_PROTOCOLS_FROZEN: true
N_CAPTURE_ATTEMPTS: 1
CONTROLLED_CAPTURE_EXECUTED: true
UNIT_ID: SDS3U3-POSTRI-CTRL-BLOCK-0001
RAW_SHA256: ff660b2689fb1e7d8347e2e2ff68ca2619596754c5c3fc07805b9d67eeccb3ce
BYTE_COUNT: 2572
EVENT_COUNT: 11
ACQUISITION_LABEL: CLEAN
HISTORICAL_CTRL_REUSED: false
CONFIRMATORY_UNIT_REGISTERED: false
ISOLATION_PERFORMED: false
CANDIDATES_MATERIALIZED: false
RULE_INSTANCES_MATERIALIZED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_U3_GATE: PASS_READY_FOR_POST_RI_ISOLATION
ISOLATION_AUTHORIZED_BY_THIS_RESULT: false
EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
