## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u2_acquisition_v0.1

# VESTA SDS.3-U2 Natural Confirmatory Universe Acquisition — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_ISOLATION_V02` is established for acquisition only. Four previously used E5/OpTC objects were located and remained contaminated. No qualifying external pre-isolation proof object was found. Because Routes 1–3 yielded zero CLEAN units, the frozen Route 4 protocol executed once and produced one hash-pinned `controlled_naturalistic_capture` block.

This is not a confirmatory denominator. `N_CONFIRMATORY_UNITS_REGISTERED=0`, and isolation-v0.2 remains separately Owner-authorized work.

## Route census

| Route | Status | Candidates |
|---|---|---:|
| `untouched_E5` | `ACQUIRED_CONTAMINATED` | 2 |
| `untouched_OpTC` | `ACQUIRED_CONTAMINATED` | 2 |
| `externally_preisolated_partition` | `UNAVAILABLE` | 0 |
| `new_controlled_capture` | `ACQUIRED_CLEAN` | 1 |

## Acquisition integrity

- Acquired natural objects: 5 total; 1 CLEAN and 4 contaminated.
- Every acquired object has a byte hash, identity, first-access timestamp, prior-use census, and candidate-domain lineage.
- Existing 13 and diagnostic-39 objects were never relabeled CLEAN.
- The controlled capture followed the frozen sequence: protocol/sensor freeze → retention/partition freeze → one capture → SHA seal → stop.

## Verification

- Independent auditor: `MATCH`, 25/25 checks; issuer import false.
- Raw hashes independently recomputed: 5/5.
- Deterministic artifact replay over frozen raw bytes: `MATCH`.
- Tests: 68 passed.

## Hard non-claims

No SDS engine, channel-applicability inspection, rule firing, SAT rescoring, CARD_SHRINK, L0–L5 effect, C3, or superiority evaluation occurred. Acquisition does not imply `ISOLATED_AND_PINNED`.

## Decision block

```text
WORK_ORDER: vesta-sds3-u2-natural-confirmatory-universe-acquisition-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
U1_PINNED: true
SDS_ENGINE_FROZEN: true
N_ROUTE_ACQUIRED_CLEAN: 1
N_ROUTE_ACQUIRED_CONTAMINATED: 2
N_ROUTE_UNAVAILABLE: 1
N_ROUTE_UNVERIFIABLE: 0
N_ACQUIRED_NATURAL_UNITS: 5
N_ACQUIRED_CLEAN_UNITS: 1
N_CONFIRMATORY_UNITS_REGISTERED: 0
CONFIRMATORY_SET_STATUS: PLACEHOLDER_REQUIRES_ISOLATION_PROOF
CONTROLLED_CAPTURE_EXECUTED: true
EXISTING_13_EXCLUDED: true
DIAGNOSTIC_39_EXCLUDED: true
SDS_ENGINE_RUN_ON_NATURAL: false
CHANNEL_APPLICABILITY_INSPECTED: false
NATURAL_OBSERVATIONS_EXECUTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_U2_GATE: PASS_READY_FOR_ISOLATION_V02
ISOLATION_V02_AUTHORIZED_BY_THIS_RESULT: false
SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
U1_CHARTER_UNCHANGED: true
ISO_FINDINGS_UNCHANGED: true
SDS2_MECHANISM_UNCHANGED: true
R23_H_B_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
