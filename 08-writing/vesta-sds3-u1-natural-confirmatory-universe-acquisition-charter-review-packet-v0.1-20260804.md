## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u1_acquisition_charter_v0.1

# VESTA SDS.3-U1 Natural Confirmatory Universe Acquisition Charter — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_U2_ACQUISITION` is established at charter level only. A prospective controlled-naturalistic-capture route is concretely implementable without selecting on SDS applicability. No bytes were acquired, no confirmatory unit was registered, and U2 remains unauthorized until an explicit Owner order.

The other three allowed source classes remain `ROUTE_UNKNOWN_PENDING_U2`; this packet does not claim untouched E5, OpTC, or externally pre-isolated bytes currently exist.

## Frozen route ledger

| Source class | Adjudication | Meaning |
|---|---|---|
| `untouched_E5` | `ROUTE_UNKNOWN_PENDING_U2` | No untouched E5 bytes are asserted available by this charter. |
| `untouched_OpTC` | `ROUTE_UNKNOWN_PENDING_U2` | No untouched OpTC bytes are asserted available by this charter; any future use is EXTENSION_CORPUS. |
| `new_controlled_capture` | `ROUTE_FEASIBLE` | A concrete acquisition protocol can be executed prospectively without selecting on SDS applicability; no bytes are captured or registered here. |
| `externally_preisolated_partition` | `ROUTE_UNKNOWN_PENDING_U2` | Post-hoc affidavit alone is insufficient; timestamp, access log, and hash are required. |

The acquisition search stops at the first implementable route. The route order and all independence rules were frozen before adjudication; `results_observed_before_freeze=false`.

## Independence and anti-laundering

Each future unit must carry `capture_id`, `block_id`, `source_version`, `raw_byte_hash`, `first_access_timestamp`, a complete prior-use census, candidate-domain lineage, and a `CLEAN|CONTAMINATED|UNKNOWN` overlap verdict before any SDS check. `UNKNOWN` is fail-closed as contaminated.

Re-windowing, renaming, resegmentation, candidate-ID replacement, pointer reaggregation, or adapter rewrapping never restores held-out status. The existing 13 blocks, diagnostic-39 derivatives, P3 lineage, and Phase-1 historical objects remain permanently excluded.

## Controlled-capture route

Before capture, U2 must freeze sensor/config/binary hashes, immutable raw retention, entity/time/event-family coverage, attack-independent segmentation, truth-blind candidate generation, BC manifest obligations, and deterministic train/dev/confirmatory partitioning. Reshooting or filtering on SDS applicability is forbidden. Analysis is read-only after sealing. The resulting corpus is labeled `controlled_naturalistic_capture`, not an open-world population.

## Verification

- Pins: `180/180` MATCH, including all `165` isolation-nested pins.
- Independent auditor: `MATCH`; `issuer_module_imported=false`.
- Dual deterministic replay: `MATCH`.
- Tests: `58 passed across U1 and frozen upstream regression suites.
- Confirmatory denominator: `0`; status remains `PLACEHOLDER_REQUIRES_ISOLATION_PROOF`.

## Hard non-claims

No natural observation, SDS channel applicability, SAT set, CARD_SHRINK, L0–L5 effect, C3, superiority, fifth channel, or Catalog-v3 was evaluated. This charter does not authorize U2, ISOLATION-v0.2, SDS.3-EXEC, R1.3, or R3.0.

## Decision block

```text
WORK_ORDER: vesta-sds3-u1-natural-confirmatory-universe-acquisition-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ISO_PINNED: true
SDS3_CHARTER_PINNED: true
SDS_ENGINE_FROZEN: true
N_ROUTE_FEASIBLE: 1
N_ROUTE_INFEASIBLE: 0
N_CONFIRMATORY_UNITS_REGISTERED: 0
CONFIRMATORY_SET_STATUS: PLACEHOLDER_REQUIRES_ISOLATION_PROOF
EXISTING_13_EXCLUDED: true
DIAGNOSTIC_39_EXCLUDED: true
SDS_ENGINE_RUN_ON_NATURAL: false
CHANNEL_APPLICABILITY_INSPECTED: false
NATURAL_OBSERVATIONS_EXECUTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_U1_GATE: PASS_READY_FOR_U2_ACQUISITION
U2_AUTHORIZED_BY_THIS_RESULT: false
ISOLATION_V02_AUTHORIZED_BY_THIS_RESULT: false
SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
ISO_FINDINGS_UNCHANGED: true
SDS3_CHARTER_UNCHANGED: true
SDS2_MECHANISM_UNCHANGED: true
R23_H_B_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
