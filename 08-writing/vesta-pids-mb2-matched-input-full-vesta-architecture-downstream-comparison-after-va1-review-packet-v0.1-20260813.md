# VESTA-PIDS MB2 Review Packet

## Decision requested

`SUCCESS-A` — `PASS_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_SEALED`.

Under the frozen MU1 evidence and MU1R identity surface, MB2 consumed the eligible sealed MB1R ORTHRUS DEPIMPACT output as Arm N and the eligible sealed VA1 post-HT2 full-architecture output as Arm V. Both outputs were sealed before the single frozen NB1 join/evaluator invocation. This is the first authorized matched-input comparison against the full VESTA hypothesis/competition/HT2 architecture; it does not authorize a superiority claim.

## Phase 0 and arm identity

- Entry validation: 20/20 pins `MATCH`.
- Phase 0: `FROZEN_PASS`; source decisions were fixed before MB2 scores.
- Arm N: `MB1R_CONSUMED`, ORTHRUS DEPIMPACT from MU1, reasoning GT reads = 0.
- Arm V: `VA1_CONSUMED`, full VESTA hypothesis + competition + HT2 + uncertainty resolution from MU1, reasoning GT reads = 0.
- Arm V participation: 12 complete hypotheses, 13 pairwise classifications, 4 competition sets, 4 resolutions; `natural_path_direct_dependency_only=false`.
- The historical MB1R direct-dependency Arm V was not consumed.

## Frozen paired result

| Arm | Node precision | Node recall | Edge precision | Edge recall |
|---|---:|---:|---:|---:|
| ORTHRUS DEPIMPACT | 0.4090909091 | 0.125 | null | null |
| Full VESTA architecture | 0.0 | 0.0 | null | null |

Edge truth is empty under the frozen NB1 evaluator surface, so edge metrics remain undefined (`null`); zero imputation was not used. The result is a descriptive narrow negative outcome for this full-architecture natural comparison. It does not invalidate VA1's architecture-activation result and does not establish product or universal mechanism superiority.

## Integrity and replay

- Both arm seals existed before the join/evaluator.
- Paired evaluator runtime invocations: 1.
- Binding SHA on both arms: `81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174`.
- POI radius expansion: false.
- VD1 fate used as feature/label: false.
- MB1R/NV3 scores used for tuning: false.
- Independent third replay: 36/36 `MATCH` without importing the MB2 generator or MB1R comparison module.
- Directed and authorized regression tests: 33 passed, 1 skipped, 0 failed/errors.
- Stage gates: 9/9 `PASS`.

## Claim ceiling

Allowed: under MU1+MU1R matched input, a GT-blind downstream comparison between ORTHRUS DEPIMPACT and the VA1-qualified full VESTA hypothesis/competition/HT2 architecture was executed and sealed with the frozen NB1 evaluator.

Forbidden: product/universal superiority; rewriting MB1R as invalid; claiming VD1 reachability was fixed; using MB2 scores to retune; expanding the POI radius; changing Track F, C2, HT1, HT2, NB1, or historical accepted bytes.

## Delivery footer

```text
WORK_ORDER: vesta-pids-mb2-matched-input-full-vesta-architecture-downstream-comparison-after-va1-v0.1
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_MB2_GATE: PASS_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_SEALED
MU1_CONSUMED: true
MU1R_CONSUMED: true
ARM_N_SOURCE: MB1R_CONSUMED
ARM_V_SOURCE: VA1_CONSUMED
ARM_V_IS_FULL_ARCHITECTURE: true
ARM_V_IS_MB1R_DIRECT_DEPENDENCY: false
HYPOTHESIS_OBJECTS_CREATED: true
N_HYPOTHESIS_OBJECTS: 12
HT2_INVOKED: true
NATURAL_COMPETITION_LOGIC_INVOKED: true
NATURAL_PATH_DIRECT_DEPENDENCY_ONLY: false
EXPERIMENT_B_FULL_ARCHITECTURE_COMPARISON_EXECUTED: true
DETECTION_RERUN: false
POI_RADIUS_EXPANDED_TO_CHASE_GT: false
VD1_FATE_USED_AS_FEATURE_OR_LABEL: false
MB1R_SCORES_USED_FOR_TUNING: false
N_ORTHRUS_RECONSTRUCTION_FROM_MU1: 1
N_FULL_VESTA_DOWNSTREAM_FROM_MU1: 1
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 1
BINDING_SHA_ARM_N: 81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174
BINDING_SHA_ARM_V: 81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174
GT_LEAKAGE_ARM_N_REASONING: 0
GT_LEAKAGE_ARM_V_REASONING: 0
ARM_N_NODE_P: 0.4090909090909091
ARM_N_NODE_R: 0.125
ARM_V_NODE_P: 0.0
ARM_V_NODE_R: 0.0
ARM_N_EDGE_P: null
ARM_N_EDGE_R: null
ARM_V_EDGE_P: null
ARM_V_EDGE_R: null
IDENTITY_OVERLAP: 6
EFFECT_SEPARATION: SHARED_MU1_AND_MU1R_FIXED_RESIDUAL_FULL_DOWNSTREAM_ARCHITECTURE_DIFFERENCE_DESCRIPTIVE_ONLY
SUPERIORITY_AUTHORIZED: false
VA1_PRESERVED: true
MB1R_PRESERVED: true
VD1_PRESERVED: true
MU1_PRESERVED: true
MU1R_PRESERVED: true
HT1_PRESERVED: true
HT2_PRESERVED: true
NV3_PRESERVED: true
NB1_PRESERVED: true
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
