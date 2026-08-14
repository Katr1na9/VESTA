## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_isolation_v02_v0.1

# VESTA SDS.3 Held-Out Isolation v0.2 — Review Packet

## Outcome

`SUCCESS-A / ISOLATED_AND_PINNED` is established for exactly one controlled-naturalistic unit: `SDS3U2-CTRL-BLOCK-0001`. The register contains one row. This does not run or authorize SDS.3-EXEC.

The four acquired E5/OpTC objects remain rejected as contaminated. No rewindowing, splitting, candidate-domain redefinition, open-world claim, or cross-capture generalization is permitted.

## Qualification evidence

- Raw identity: hash=ac761a0022a4d62fb0bf164171a74418bccb2161fe9ff527ff4ba0bc45acff63, bytes=2406, events=11; all match the U2 seal.
- Timeline: protocol freeze < capture < raw seal < isolation review; SDS applicability check=`NOT_PERFORMED`.
- Prior use: CLEAN for the exact `(capture_id, block_id, raw_hash)` identity; candidate-domain lineage is empty.
- Register label: `controlled-naturalistic confirmatory unit` only.
- Scope Contract reminder: frozen corpus is not a closed world; absence has exclusion meaning only under a declared Scope Contract with coverage, retention, and bounded completeness satisfied. No absence effect was evaluated here.

## Verification

- Independent auditor: `MATCH`, 23/23 checks; issuer import false.
- Dual deterministic replay: `MATCH`.
- Tests: 79 passed.
- Rejected acquisition units: 4.

## Hard non-claims

No SDS engine, channel applicability, rule firing, SAT rescoring, CARD_SHRINK, L0–L5 effect, C3, superiority, open-world, or cross-capture result was evaluated. Owner authorization remains mandatory for any SDS.3-EXEC.

## Decision block

```text
WORK_ORDER: vesta-sds3-held-out-isolation-v0.2
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
U2_PINNED: true
PRIMARY_CANDIDATE: SDS3U2-CTRL-BLOCK-0001
CTRL_RAW_HASH_MATCH: true
CONFIRMATORY_SET_STATUS: ISOLATED_AND_PINNED
N_CONFIRMATORY_UNITS_REGISTERED: 1
CONTROLLED_CAPTURE_UNIT_REGISTERED: true
N_REJECTED_ACQUISITION_UNITS: 4
EXISTING_13_EXCLUDED: true
DIAGNOSTIC_39_EXCLUDED: true
CONTAMINATED_PROMOTED_TO_CONFIRMATORY: false
OPEN_WORLD_CLAIM: false
CROSS_CAPTURE_GENERALIZATION_CLAIM: false
SDS_ENGINE_RUN_ON_NATURAL: false
CHANNEL_APPLICABILITY_INSPECTED: false
NATURAL_OBSERVATIONS_EXECUTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ISOLATION_V02_GATE: PASS_READY_FOR_SDS3_EXEC_OWNER_AUTH
SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
U2_ACQUISITION_UNCHANGED: true
U1_CHARTER_UNCHANGED: true
SDS3_CHARTER_UNCHANGED: true
SDS2_MECHANISM_UNCHANGED: true
R23_H_B_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
