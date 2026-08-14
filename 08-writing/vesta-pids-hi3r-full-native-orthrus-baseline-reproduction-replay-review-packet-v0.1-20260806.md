# VESTA-PIDS-HI3R Full Native ORTHRUS Baseline Reproduction Replay Review Packet v0.1

## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + reproducibility validation
- Origin Date: 2026-08-06
- Verification Status: VERIFIED_BLOCKER
- Version Label: vesta_pids_hi3r_review_v0.1

> FULL NATIVE ORTHRUS BASELINE NOT REPRODUCED — EXACT BLOCKER: SEMANTIC_PATCH_REQUIRED

## 1. Work-order identity and authorization

Authorized work order: `vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-v0.1`. Authorization covered two frozen native runs only after all pre-execution gates. No network, source mutation, VESTA policy, comparative arm, U5 rewrite, commit, push, or PR was authorized or performed.

## 2. Immutable dual-rail Claim Ledger

HI3A-v0.1 remains an accepted failure. HI3A-R1 remains SUCCESS-A for asset requalification only. U5 remains parked. This HI3R result is a build-ledger SUCCESS-B and supplies no scientific-effect credit.

## 3. HI1/HI2/HI3/HI3A-v0.1/HI3A-R1/U5 pin results

All direct pins MATCH. Transitive manifests: HI2 33/33, HI3 45/45, HI3A-v0.1 53/53, HI3A-R1 64/64. U5 anchors MATCH; no upstream sealed bytes changed.

## 4. Frozen canonical execution path

Path ID: `ORTHRUS_CADETS_E3_OFFICIAL_PRETRAINED_FULL_PATH`. The official README command and canonical CADETS_E3 target were unambiguous and frozen before execution. No target/path shopping occurred.

## 5. Source, asset and environment validation

Assets 13/13 and CADETS objects 9/9 validated from the accepted R1 manifest. ORTHRUS/PIDSMaker commits and trees match and remain clean. The Windows host lacks the documented Ubuntu/Python 3.9/Docker/Java/PostgreSQL environment, recorded as a secondary finding; no dependency was downloaded.

## 6. Compatibility classification

`SEMANTIC_PATCH_REQUIRED`. In pinned `src/orthrus.py`, `evaluation.main(cfg)` precedes `tracing.main(cfg)`. `node_evaluation.py` reads Ground Truth before reconstruction, while `depimpact.py` reads Ground Truth inside reconstruction. Moving/removing those reads to satisfy evaluator-only-after-seal would change the pinned semantic path. No patch was applied.

## 7. Exact commands/configuration/checkpoint/seeds

The exact README command, `CADETS_E3`, checkpoint identity, config overrides, `PYTHONHASHSEED=0`, ORTHRUS seed 4, and numeric tolerance 1e-6 were frozen. Actual native commands executed: 0.

## 8. RUN-1 stage-by-stage execution

S0 validation PASS. S1 BLOCKED before native import/command. S2–S8 `NOT_REACHED_DUE_TO_BLOCKER`. RUN-1 native output root was not created.

## 9. RUN-2 stage-by-stage execution

S0 validation PASS. S1 BLOCKED by the same preregistered semantic incompatibility. S2–S8 `NOT_REACHED_DUE_TO_BLOCKER`. RUN-2 native output root was not created.

## 10. Detector and seed/POI sealing

Not reached. No detector, anomaly-score, seed, or POI artifact was fabricated.

## 11. Native reconstruction output summary

No native reconstruction command ran; output present=false. This is `NOT_EXECUTED`, not an empty native result.

## 12. Native replay comparison

`NOT_EXECUTED`; native runs completed=0. No third run, best-run selection, averaging, or mismatch concealment occurred.

## 13. HI2 adapter results on real native artifacts

Not reached because no real native artifact exists. Accounting percentages, hidden drops, silent defaults, lineage, and cost determinism remain null rather than being imputed as successful zeros. The sealed HI2 adapter was not modified.

## 14. Ground Truth evaluator-only chronology and backflow audit

No semantic Ground Truth access occurred. Pre-seal reads=false; reconstruction/shared-surface GT=false; evaluator started=false; backflow events=0. The blocker was raised specifically to avoid violating this boundary.

## 15. Baseline metrics and availability census

Available metrics=0; explicitly unavailable=20; synthesized metrics=0. No paper-number or superiority comparison was performed.

## 16. Independent verifier/replay/TDD/regression/lint

Independent verifier MATCH with runner/native-runtime imports=false. Blocker replay MATCH. HI3R TDD red→green: 30/30. Authorized regression: 121 run, 120 effective PASS, one privilege-only symlink skip with junction fallback PASS. Antipattern lint PASS.

## 17. External/runtime blockers, if any

Primary and controlling blocker: `SEMANTIC_PATCH_REQUIRED`. Secondary environment findings: no local WSL distribution, Docker, Java, PostgreSQL client, or documented Python 3.9 runtime. The primary blocker alone requires immediate stop under the work order.

## 18. Explicit nonclaims

No full native reproduction, native output, native replay, real-path HI2 result, baseline metric, VESTA comparison, superiority, HT1/HA1/HM1, Authority, U6, R1.3, or R3.0 claim is made.

## 19. Decision block

```text
WORK_ORDER: vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-v0.1
SUCCESS_CRITERION: SUCCESS-B
VESTA_PIDS_HI3R_GATE: BLOCKED_SEMANTIC_PATCH_REQUIRED
CANONICAL_TARGET_ID: CADETS_E3
N_VALIDATED_ASSETS: 13
N_CADETS_E3_VALIDATED_OBJECTS: 9
COMPATIBILITY_CLASSIFICATION: SEMANTIC_PATCH_REQUIRED
N_NATIVE_RUNS_COMPLETED: 0
FULL_NATIVE_PIPELINE_EXECUTED: false
NATIVE_REPLAY_STATUS: NOT_EXECUTED
GROUND_TRUTH_EVALUATOR_ONLY_READ_PERFORMED: false
GROUND_TRUTH_BACKFLOW_EVENTS: 0
BASELINE_METRICS_PRESENT: false
HT1_REQUESTABLE: false
HT1_AUTHORIZED_BY_THIS_RESULT: false
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```

## 20. SHA inventory

The complete canonical SHA inventory is `09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json` with `self_excluded=true`.
