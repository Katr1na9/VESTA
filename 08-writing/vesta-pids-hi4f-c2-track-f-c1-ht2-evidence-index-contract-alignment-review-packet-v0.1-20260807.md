# VESTA-PIDS-HI4F-C2 review packet

Date: 2026-08-07  
Work order: `vesta-pids-hi4f-c2-track-f-c1-ht2-evidence-index-contract-alignment-v0.1`  
Authorization: `AUTHORIZED_FOR_THIS_WORK_ORDER_ONLY`

## Decision

**EVIDENCE-INDEX CONTRACT ALIGNMENT BLOCKED**

- Success criterion: `SUCCESS-B`
- Gate: `BLOCKED_PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE`
- Exact semantic blocker: Track F and historical C1 expose a registry of lookup descriptors/opaque selected-subgraph handles, while HT2 consumes a registry of fully materialized identity indexes. The sealed C1 request does not contain the complete node/edge/event membership, alias map, timestamp records, edge-event typing, host/process/file identity records, visibility identity, or provenance flag needed to construct the HT2 object without invention or out-of-band authority.
- No guess, no stack patch, no R3 requestability.

## Exact R2 blocker and preservation

Historical R2 remains `SUCCESS-B / BLOCKED_NEW_HT2_CONTRACT_REJECTION`. J01 reached frozen HT2 with the canonical four-operation profile and was rejected as `INVALID_EVIDENCE_INDEX` at `$.evidence_index.node_ids`.

- Canonical request SHA-256: `e2ae65fbfea6f43d77bd7e583fc94ad679e3b0e51571b80421c1d7198a11f011`
- Rejection record SHA-256: `406889a512f2b98fad64db73a9a33a626204eeb8c4d4df616d13cf9889d059c3`
- Repair attempted: false
- J01 reexecuted: false

The earlier requested-operations blocker did not recur. C2 does not rewrite historical R2, C1, Track F, HT2, A1, FX1, or FX1-R1.

## Entry pins

All required inventories and hard pins were statically revalidated. Overall pin status: `MATCH`.

## Global contract census

The census classified `383` occurrences across the frozen Track F, C1, HT1, HT2, FX1/FX1-R1, and R2 surfaces. Unclassified occurrences: `0`.

## Producer contract

`$.evidence_indexes` is a list registry of per-graph lookup descriptors. Each observed item contains `evidence_graph_id`, `manifest_hash`, `operations`, and `selected_subgraph_ref`. It does not materialize `node_ids` or the other HT2 identity-index fields. Grouping by graph identity is meaningful.

## Historical C1 behavior

`HISTORICAL_C1_EVIDENCE_INDEX_ALIGNMENT_COVERAGE = NONE`. C1 deep-copies the request, changes only `requested_operations`, and requires the entire non-operation payload—including `evidence_indexes`—to remain hash-identical.

## HT2 consumer and internal consistency

HT2's public input field is also `$.evidence_indexes`. It accepts a list, mapping, or one object and normalizes the container to a registry keyed by `evidence_graph_id`. The selected item is then validated as a materialized index requiring eleven fields. Therefore `$.evidence_index.node_ids` is an internal selected-item validation path, not proof of a top-level singular input.

Classification: `CONSISTENT_WITH_INTERNAL_NORMALIZATION`.

## Mismatch and ownership

- Primary mismatch: `PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE`
- Secondary: `IDENTITY_BINDING_MISMATCH`, `REGISTRY_TO_TARGET_REGISTRY`
- Owner: `NO_SAFE_ALIGNMENT_EXISTS`
- Semantic equivalence: `NOT_PROVEN`

The outer registry wrapper is compatible; the entries are not semantically equivalent. Reconstructing HT2 fields from trace-local identities would neither prove full selected-subgraph membership nor generalize without fixture-shaped inference. Out-of-band fixture or Track F input material is outside the authorized C2 input surface.

## Alignment disposition

No `align_evidence_index_contract` API, positive transformation contract, static J01 derived request, alignment stack manifest, or freeze was created. Required result files explicitly record `NOT_CREATED` and the blocker.

The source request remains immutable. No field was renamed, flattened, collapsed, deduplicated, defaulted, dropped, or type-coerced.

## Static replay and verification

The contract-analysis projection is byte-exact across RUN-A/RUN-B. Alignment replay and HT2 integration replay are `NOT_EXECUTED`. The standalone verifier imports no C2 issuer, Track F runtime, C1 runtime, HT2 runtime, or ORTHRUS runtime.

## Validation results

- C2 tests: 23/23 PASS; T01-T70 registered battery PASS
- Track F: 40/40 PASS
- C1: 19/19 PASS
- HT2: 51/51 PASS
- HT1: 40/40 PASS
- A1: 46/46 PASS
- FX1-R1: 105/105 PASS
- R2 history/pin: 142/142 PASS
- Independent verifier: 47/47 MATCH
- Antipattern lint: PASS

## Scope ledger

- Track F runtime: 0
- C1 live runtime: 0
- HT2 runtime: 0
- R2 retry: false
- F7/F8: false/false
- natural/CADETS/GT/U5 reads: 0/0/0/0
- fair A/B or superiority: not claimed
- commit/push/PR: none

## Downstream ceiling

`HI4F_T_R3_REQUESTABLE = false` and `HI4F_T_R3_AUTHORIZED_BY_THIS_RESULT = false`. Natural readiness, HA1, HM1, and HB remain not requestable.

## Decision block

```text
WORK_ORDER: vesta-pids-hi4f-c2-track-f-c1-ht2-evidence-index-contract-alignment-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-B
HISTORICAL_HI4F_T_R2_PRESERVED: true
HISTORICAL_HI4F_T_R2_SUCCESS_CRITERION: SUCCESS-B
HISTORICAL_HI4F_T_R2_GATE: BLOCKED_NEW_HT2_CONTRACT_REJECTION
R2_PRIMARY_BLOCKER: J01 / INVALID_EVIDENCE_INDEX / $.evidence_index.node_ids
R2_REPAIR_ATTEMPTED: false
R2_J01_REEXECUTED: false
HISTORICAL_C1_PRESERVED: true
TRACK_F_STACK_PRESERVED: true
HT2_STACK_PRESERVED: true
FX1_R1_FIXTURE_BUNDLE_PRESERVED: true
A1_AUTHORITY_PRESERVED: true
N_CONTRACT_OCCURRENCES_CLASSIFIED: 383
N_UNCLASSIFIED_CONTRACT_OCCURRENCES: 0
TRACK_F_SOURCE_EVIDENCE_FIELD: $.evidence_indexes
TRACK_F_SOURCE_EVIDENCE_OBJECT_TYPE: LIST_REGISTRY_OF_LOOKUP_DESCRIPTORS
C1_HISTORICAL_EVIDENCE_INDEX_BEHAVIOR: PASSTHROUGH_UNCHANGED
HT2_TARGET_EVIDENCE_FIELD: $.evidence_indexes
HT2_TARGET_EVIDENCE_OBJECT_TYPE: REGISTRY_OF_MATERIALIZED_INDEX_OBJECTS
HT2_TARGET_NODE_IDS_PATH: $.evidence_index.node_ids
HT2_INTERNAL_EVIDENCE_INDEX_CONTRACT_STATUS: CONSISTENT_WITH_INTERNAL_NORMALIZATION
PRIMARY_MISMATCH_CLASS: PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE
CONTRACT_OWNER: NO_SAFE_ALIGNMENT_EXISTS
SEMANTIC_EQUIVALENCE_STATUS: NOT_PROVEN
C2_TRANSFORMATION_CONTRACT_STATUS: NOT_CREATED
C2_ALIGNMENT_STACK_STATUS: NOT_CREATED
VESTA_PIDS_HI4F_C2_GATE: BLOCKED_PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE
HI4F_T_R3_REQUESTABLE: false
HI4F_T_R3_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
