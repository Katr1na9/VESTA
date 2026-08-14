# VESTA SDS.3 Held-Out Natural Confirmatory Re-Execution Review Packet v0.1

Date: 2026-08-04  
Decision requested: `accept | request_revision | reject`

## Outcome

`SUCCESS-A / PASS_NO_CARD_SHRINK` on the single QR-qualified controlled-naturalistic unit. The frozen natural solver produced SAT_BEFORE=11 and SAT_AFTER=11; `CARD_SHRINK=false`. C1/C2/C4 were adjudicated through the byte-pinned SDS2 engine and independent verifier; C3 was not called and remains `FORBIDDEN_NO_EFFECT`.

Primary scenario: `A`. Verified natural exclusions: 0; applicable channels: 0. This is a one-unit Scope Contract result only. It is not an effect rate, cross-capture result, superiority claim, or Certified STOP.

Governance SHA-256: `336d8b1cb6f929e1308e85b3b121763cd107ca167358a81caaa7690c74424821`. Independent verifier: `MATCH` (26/26); deterministic replay: `MATCH`; tests: 10 passed.

## Decision block

```text
WORK_ORDER: vesta-sds3-held-out-natural-confirmatory-reexecution-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
QR_PINNED: true
Q2_PINNED: true
Q1_PINNED: true
EXEC_V01_PRESERVED: true
DENOMINATOR_UNIT: SDS3U2-CTRL-BLOCK-0001
N_CONFIRMATORY_UNITS: 1
N_REGISTERED_CANDIDATES: 11
DOMAIN_HASH_UNCHANGED: true
N_CHANNEL_APPLICABLE: 0
N_VERIFIED_NATURAL_EXCLUSION_EVENTS: 0
SAT_BEFORE: 11
SAT_AFTER: 11
CARD_SHRINK: false
UNIQUE_CANDIDATE: false
CERTIFIED_STOP_ELIGIBLE: false
PRIMARY_SCENARIO: A
C3_EFFECT: FORBIDDEN_NO_EFFECT
C3_ZERO_HIT_SMUGGLED: false
FIXTURE_EXCLUSION_COUNTED_AS_NATURAL: false
CTRL_RAW_BYTES_CHANGED: false
BLOCK_RECUT: false
CAPTURE_REPEATED: false
CANDIDATE_DOMAIN_CHANGED: false
REMATERIALIZATION_PERFORMED: false
OPEN_WORLD_CLAIM: false
CROSS_CAPTURE_GENERALIZATION_CLAIM: false
SDS3_REEXEC_GATE: PASS_NO_CARD_SHRINK
R13_AUTHORIZED_BY_THIS_RESULT: false
R13_REQUESTABLE: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R30_REQUESTABLE: false
SUPERIORITY_AUTHORIZED: false
CERTIFIED_STOP_ISSUED: false
FIRST_EXEC_NOT_EVALUABLE_PRESERVED: true
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
