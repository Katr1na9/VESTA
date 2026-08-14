# VESTA-PIDS-MU1 Matched Upstream Evidence Surface Freeze — Review Packet v0.1

## Decision

`PASS_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FROZEN` / `SUCCESS-A`.

MU1 uniquely freezes `ORTHRUS_ATTACK_RECONSTRUCTION_ENTRY` after detection and before reconstruction. It does not rerun ORTHRUS, execute Track O, invoke a paired evaluator, or compare downstream outcomes.

## Reconstruction-entry census

- Sealed detector artifact: `result_model_epoch_1.pth`, SHA `b9487b6daac73ec3ffed75c4ab4ce8ed06f96e72edc7c15cb580a7d3a0089b62`.
- Native detector records: 268,153 (`y_hat=1`: 17; `y_hat=0`: 268,136).
- Fixed test-window graphs: 333.
- Native fields at the loaded detector door: `score`, `y_hat`, `y_true`, `tw_with_max_loss`.
- Shared reconstruction facts: node id, exact score, detector decision, window provenance, full content-addressed graph facts, and fixed interpretation configuration.
- `y_true` is OP1 `GT_VISIBILITY_ITEM_03`; ITEM_04 raw GT and ITEM_05 post-trace evaluations are excluded.
- `tw_with_max_loss` is explicitly not copied by official `transfer_results_of_node_evaluation` and is absent from `depimpact.main` input.
- NP4 `attack_reconstruction/.../results.pth` is reconstruction output (`graph_dir`, `subgraph_nodes`), not common upstream evidence.

## Semantic equivalence

ORTHRUS and VESTA input coverage are 100%/100%. The map is total, injective, surjective, and round-trip checked. Scores use exact IEEE-754 hexadecimal encoding; node ids use a bijective integer/canonical-decimal representation; graphs remain native content-addressed objects with explicit schema. Information gain=0, loss=0, guessed/coerced facts=0, GT leakage=0.

## Verification

- Independent verifier: 27/27 MATCH; generator module not imported.
- MU1 tests: 4/4 passed.
- Double static generation: BYTE_EXACT_MATCH across 10 core products.
- Runtime counters: ORTHRUS reconstruction=0; Track O downstream=0; paired evaluator=0.
- Gates: G0–G8 all PASS.

## Claim ceiling

This result makes a later Experiment B work order requestable. It does not execute Experiment B, authorize superiority, rewrite NV3, inject OP1 GT into VESTA reasoning, or reopen Study A/Track F.

## Required footer

```text
WORK_ORDER: vesta-pids-mu1-matched-upstream-evidence-surface-freeze-v0.1
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_MU1_GATE: PASS_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FROZEN
COMMON_UPSTREAM_EVIDENCE_SURFACE_FROZEN: true
CUT_ID: ORTHRUS_ATTACK_RECONSTRUCTION_ENTRY
ORTHRUS_INPUT_COVERAGE_PCT: 100.0
VESTA_INPUT_COVERAGE_PCT: 100.0
INFORMATION_GAIN: 0
INFORMATION_LOSS: 0
GT_LEAKAGE: 0
N_UPSTREAM_EVIDENCE_OBJECTS: 16
N_GT_EVALUATOR_OBJECTS_EXCLUDED: 6
EXPERIMENT_B_COMPARISON_REQUESTABLE: true
EXPERIMENT_B_COMPARISON_EXECUTED: false
N_ORTHRUS_RECONSTRUCTION_RERUNS: 0
N_TRACK_O_DOWNSTREAM_RUNTIME_INVOCATIONS: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
SUPERIORITY_AUTHORIZED: false
NV3_PRESERVED: true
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
