# VESTA-PIDS-HI3 Full Native ORTHRUS Baseline Reproduction — Review Packet v0.1

Date: 2026-08-05  
Work order: `vesta-pids-hi3-full-native-orthrus-baseline-reproduction-v0.1`  
Authorization: `AUTHORIZED_FOR_THIS_WORK_ORDER_ONLY`

## 1. Work-order identity and authorization

This packet reports only the Integration/Benchmark HI3 work order. It does not implement VESTA policy, HT1/HA1/HM1, U5 retrofit, U6, Authority/Witness, CARD_SHRINK, or superiority.

## 2. Immutable Claim Ledger

HI1 remains `PASS_READY_FOR_HI2_ADAPTER`. HI2 remains `SUCCESS-B / ADAPTER_COMPLETE_NATIVE_PATH_BLOCKED`. U5-NCA remains `PASS_SEALED_NOT_EVALUABLE_NO_COMPLETE_UNITS`; no U5 record was modified, retrofitted, or reused as HI3 effect evidence.

## 3. HI1/HI2/U5 entry-pin results

Direct pins: `16/16 MATCH`; mismatches: `0`. HI2 transitive manifest: `33/33` entries checked, mismatches `0`.

## 4. Canonical-target selection chronology

Governance froze at `2026-08-05T23:20:36.1638741+08:00`. Before native metrics or reconstruction output, the pinned ORTHRUS README yielded six official pretrained full-path targets; lexicographic selection froze `CADETS_E3` at `2026-08-05T23:26:36.2412459+08:00`. `metrics_observed_before_selection=false`.

## 5. Native checkout and asset census

ORTHRUS native checkout present: `false`; PIDSMaker native checkout present: `false`. The ORTHRUS external directory contains only incomplete git metadata from a failed fetch and is not treated as a checkout. Required assets present: `false`; missing required assets: `13`.

## 6. Environment and compatibility status

The official requirements are frozen (Ubuntu 22.04, Python 3.9, PyTorch 1.13.1, CUDA 11.7, torch-geometric 2.5.3, gensim 4.3.1, PostgreSQL, Java 8). No execution environment was instantiated. Compatibility classification is `NO_PATCH`: no source, semantic, or environment compatibility patch was applied.

## 7. Exact frozen commands/configuration/seeds

```text
PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights --detection.gnn_training.encoder.graph_attention.dropout=0.25 --detection.gnn_training.node_hid_dim=256 --detection.gnn_training.node_out_dim=256 --detection.gnn_training.lr=0.001 --detection.gnn_training.num_epochs=20 --seed=4
```

Official pretrained mode, target `CADETS_E3`, `seed=4`, `PYTHONHASHSEED=0`; configuration/threshold/seed shopping is forbidden and did not occur.

## 8. Native stage-by-stage execution ledger

S0 is `BLOCKED` by missing official assets. S1–S8 are `NOT_REACHED_DUE_TO_BLOCKER`. Required stages: 9; passed: 0; blocked: 1; native commands executed: 0.

## 9. Native run/replay results

Native runs completed: 0. Native replay: `NOT_EXECUTED`. Canonical blocked-path artifact replay: `MATCH`. No success-conditioned retry occurred.

## 10. Native ORTHRUS reconstruction output summary

`NATIVE_RECONSTRUCTION_RESULT=NOT_EXECUTED`; no native output exists, and no empty/partial/fixture output was relabelled as native.

## 11. HI2 adapter results on real native artifacts

Real-path adapter execution was not reached. Native input/output accounting, lineage, and cost determinism are explicitly `NOT_EXECUTED`; the accepted HI2 fixture mechanism was not laundered as real-path evidence.

## 12. Ground-truth isolation and fairness report

The Ground_Truth submodule was not acquired. It remains `EVALUATOR_ONLY`; no reconstruction/shared-input policy surface was created. Observed leakage events: 0, with real-path leakage status `NOT_APPLICABLE_DUE_TO_BLOCKER` rather than a fabricated adapter score.

## 13. Baseline metrics with descriptive-only ceiling

`BASELINE_METRICS_PRESENT=false`. Every requested metric is `EXPLICITLY_UNAVAILABLE`; no paper value, VESTA comparison, improvement, regression, or superiority is reported.

## 14. Independent verifier results

Independent verifier: `MATCH`; checks `35/35`; `issuer_module_imported=false`; network used by verifier: `false`.

## 15. TDD/regression/replay/lint results

TDD red recorded before implementation. HI3 green tests: `16` passed. Authorized HI1+HI2+HI3 regression: `40` passed. Canonical replay and antipattern lint: `MATCH / PASS`.

## 16. External blocker

**FULL NATIVE BASELINE NOT REPRODUCED — EXACT BLOCKER: Official pinned ORTHRUS/PIDSMaker checkouts and the complete CADETS_E3 data/checkpoint/Ground_Truth asset set are unavailable locally; official git smart-HTTP acquisition attempts were reset by the network.**

Acquisition attempts failed by connection reset; the pinned PIDSMaker install-document path also returned 404. Owner action is required to supply/authorize exact pinned native assets before any new execution.

## 17. Explicit nonclaims

- No full or partial native baseline claim.
- No native metric, attack correctness, paper-wide replication, VESTA arm, or superiority claim.
- No natural competition, Authority/Witness, certified stop, CARD_SHRINK, U6, R1.3, or R3.0 authorization.
- `HT1_REQUESTABLE=false`; HT1 remains unauthorized.

## 18. Decision block

```text
WORK_ORDER: vesta-pids-hi3-full-native-orthrus-baseline-reproduction-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-B
HI1_PINNED: true
HI2_PINNED: true
ORTHRUS_COMMIT: e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543
PIDSMAKER_COMMIT: 32602734bc9f896be5fc0f03f0a185c967cd6624
CANONICAL_TARGET_ID: CADETS_E3
TARGET_SELECTED_OUTCOME_BLIND: true
ORTHRUS_NATIVE_CHECKOUT_PRESENT: false
PIDSMAKER_NATIVE_CHECKOUT_PRESENT: false
NATIVE_SOURCE_BYTES_UNCHANGED: false
COMPATIBILITY_CLASSIFICATION: NO_PATCH
ALL_REQUIRED_NATIVE_ASSETS_PRESENT: false
NATIVE_ENVIRONMENT_FROZEN: true
FULL_NATIVE_PIPELINE_EXECUTED: false
N_REQUIRED_NATIVE_STAGES: 9
N_NATIVE_STAGES_PASSED: 0
N_NATIVE_STAGES_BLOCKED: 1
N_NATIVE_RUNS_COMPLETED: 0
NATIVE_RECONSTRUCTION_OUTPUT_PRESENT: false
NATIVE_RECONSTRUCTION_RESULT: NOT_EXECUTED
NATIVE_REPLAY_STATUS: NOT_EXECUTED
NATIVE_INPUTS_ACCOUNTED_PCT: NOT_EXECUTED
NATIVE_OUTPUTS_ACCOUNTED_PCT: NOT_EXECUTED
HIDDEN_FIELD_DROPS: NOT_EXECUTED
SILENT_DEFAULTS: NOT_EXECUTED
GROUND_TRUTH_LEAKAGE: NOT_EXECUTED
IDENTIFIER_LINEAGE_RECOMPUTABLE: false
COST_COUNTERS_DETERMINISTIC: false
BASELINE_METRICS_PRESENT: false
BASELINE_METRICS_DESCRIPTIVE_ONLY: true
VESTA_POLICY_IMPLEMENTED: false
HT1_TRACE_SCHEMA_IMPLEMENTED: false
HA1_ACTION_CATALOG_IMPLEMENTED: false
HM1_MECHANISM_IMPLEMENTED: false
COMPARATIVE_SUPERIORITY_RUN: false
SUPERIORITY_AUTHORIZED: false
U5_NARROW_NEGATIVE_PRESERVED: true
U5_USED_AS_HI3_EFFECT_EVIDENCE: false
U5_REWRITTEN: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
VESTA_PIDS_HI3_GATE: BLOCKED_EXTERNAL_NATIVE_ASSETS
HT1_REQUESTABLE: false
HT1_AUTHORIZED_BY_THIS_RESULT: false
HI4_OR_HB_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## 19. SHA inventory

Complete byte counts and SHA-256 values are sealed in `09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json`.

Git: no commit, push, or PR.
