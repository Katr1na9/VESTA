# VESTA-PIDS-MB1 Matched-Input Downstream Mechanism Comparison — Review Packet v0.1

## Decision

`SUCCESS-B / BLOCKED_ARM_OUTPUT_NOT_JOINABLE_FROM_MU1_SURFACE`.

MB1 consumed and preserved the MU1 surface, but stopped in Phase 0 before either arm. The frozen MU1 surface exposes ORTHRUS node `index_id`, hashed node label, node type, and exact edge event UUIDs. It does not expose `canonical_entity_uuid`. The frozen NB1 join requires `canonical_entity_uuid` and forbids PID/path heuristic joins and zero imputation.

Reading the database UUID map or original CADETS archives would add information outside MU1. Treating `index_id` as a UUID would be a silent semantic coercion. Changing NB1 to event-only evaluation would mutate the frozen evaluator. All three are forbidden, so fail-closed abstention is the only authorized result.

## Verification

- Entry pins: 25/25 MATCH.
- Independent verifier: 18/18 MATCH; issuer not imported.
- Tests: 4/4 passed.
- Runtime invocations: Arm N=0, Arm V=0, evaluator=0; detection rerun=false.
- Historical NP4 `results.pth` and TO1 scores were not reused.

## Follow-up boundary

A new Owner work order may freeze a non-GT `index_id ↔ entity_uuid` identity surface, then re-register MB1R. This result itself does not authorize that expansion.

## Required footer

```text
WORK_ORDER: vesta-pids-mb1-matched-input-downstream-mechanism-comparison-after-mu1-v0.1
SUCCESS_CRITERION: SUCCESS-B
VESTA_PIDS_MB1_GATE: BLOCKED_ARM_OUTPUT_NOT_JOINABLE_FROM_MU1_SURFACE
MU1_CONSUMED: true
MU1_SURFACE_MUTATED: false
EXPERIMENT_B_COMPARISON_EXECUTED: false
DETECTION_RERUN: false
N_ORTHRUS_RECONSTRUCTION_FROM_MU1: 0
N_VESTA_DOWNSTREAM_FROM_MU1: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
GT_LEAKAGE_ARM_N_REASONING: 0
GT_LEAKAGE_ARM_V_REASONING: 0
TW_WITH_MAX_LOSS_FED: false
NP4_RESULTS_PTH_USED_AS_ARM_N: false
NV3_SCORES_USED_FOR_TUNING: false
ARM_N_NODE_P: null
ARM_N_NODE_R: null
ARM_V_NODE_P: null
ARM_V_NODE_R: null
ARM_N_EDGE_P: null
ARM_N_EDGE_R: null
ARM_V_EDGE_P: null
ARM_V_EDGE_R: null
IDENTITY_OVERLAP: null
EFFECT_SEPARATION: NOT_ESTIMABLE_PHASE0_IDENTITY_JOIN_BLOCKER
SUPERIORITY_AUTHORIZED: false
NV3_PRESERVED: true
MU1_PRESERVED: true
NP4_PRESERVED: true
OP1_PRESERVED: true
NB1_PRESERVED: true
TO1_PRESERVED: true
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
