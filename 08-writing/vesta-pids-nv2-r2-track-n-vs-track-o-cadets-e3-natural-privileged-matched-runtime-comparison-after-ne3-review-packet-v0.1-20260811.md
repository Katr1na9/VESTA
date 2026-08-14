# VESTA-PIDS NV2-R2 Natural Privileged Matched Runtime Comparison Review Packet v0.1

Date: 2026-08-11  
Work order: `vesta-pids-nv2-r2-track-n-vs-track-o-cadets-e3-natural-privileged-matched-runtime-comparison-after-ne3-v0.1`

## Decision

`SUCCESS-B / BLOCKED_TRACK_N_OFFICIAL_NATURAL_RUNTIME_FAILURE`

Phase 0 passed and the single official Track N runtime was launched on the frozen CADETS_E3 whole-test-split protocol. The process was terminated by signal 9 (`exit_code=137`) before producing a sealable Track N reconstruction. The arm therefore remained unsealed. Track O, the NB1 join, and the paired evaluator were not started.

This is a fail-closed runtime result, not a natural N-vs-O comparison result.

## Phase 0 and entry evidence

- Entry pins: 16/16 MATCH.
- Environment: NE2-R2 stack READY; NE3 `/data` + localhost PostgreSQL `cadets_e3` READY; TO1 NATURAL_EXECUTABLE.
- Phase 0 independent verifier: 35/35 MATCH.
- Outcome-blind freeze preceded both arms.
- Registered unit: `NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01` with graph_6, graph_11, graph_12, and graph_13.

## Track N runtime evidence

- Runtime invocations: 1.
- Official command: pinned CADETS_E3 `--from_weights`, seed 4, no GT strip and no semantic patch.
- Start/end: `2026-08-11T04:29:09Z` / `2026-08-11T04:43:47Z`.
- Elapsed wall time: 878.46 seconds.
- Maximum resident set: 15,764,940 KB.
- Termination: signal 9; wrapper exit code 137.
- Python traceback: none observed.
- Track N output seal: absent.

The RSS and exit shape are consistent with resource exhaustion near the observed WSL memory ceiling, but the WSL kernel log was no longer available after restart. This packet therefore does not claim a kernel-proven OOM event.

## Fail-closed downstream behavior

- Track O runtime invocations: 0.
- Paired evaluator invocations: 0.
- Join invocations: 0.
- Zero imputation: false.
- Comparison units attempted: 1; successfully executed/sealed: 0.
- Paired metrics: NOT_RUN / null for both arms.
- Independent closeout verifier: 24/24 MATCH.

## Representation compatibility erratum

Before any reconstruction output existed, static inspection found that ORTHRUS NetworkX node keys are decimal strings while the selected native node IDs are integers. A tested v2 postprocessor freezes exact decimal-string-to-integer relabeling with fail-closed handling for nonnumeric keys and collisions. It was never invoked because Track N failed before postprocessing. It changes no official runtime, candidate, GT, join, evaluator, or comparison semantics and is not counted as a Track N semantic patch.

## Validation

- Bounded NV2-R2 + direct NE2-R2/NB1/TO1 regressions: 34 passed.
- Frozen ORTHRUS-environment compatibility tests: 2 passed.
- Python compile checks: 9 passed.
- Stage gates: 9 PASS, 2 FAIL, 2 NOT_RUN_FAIL_CLOSED.

## Separation and non-claims

- GT available/consumed is separately recorded: Track N consumed the five official-path visibility items; Track O consumed 0; paired evaluator consumed 0.
- `GT_PRIVILEGE_EFFECT`, `SHARED_OBSERVABLE_EFFECT`, and `VESTA_MECHANISM_EFFECT` are all `NOT_OBSERVED` because no paired comparison exists.
- NE3 remains ingest readiness only; TO1 remains executability only.
- No superiority, EI1, HI4F-T-R3, Authority, U6, or Study A uplift is authorized.
- OP1 historical parity bytes are unchanged.
- No stage, commit, push, or PR was performed.

## Required footer

```text
WORK_ORDER: vesta-pids-nv2-r2-track-n-vs-track-o-cadets-e3-natural-privileged-matched-runtime-comparison-after-ne3-v0.1
SUCCESS_CRITERION: SUCCESS-B
VESTA_PIDS_NV2_R2_GATE: BLOCKED_TRACK_N_OFFICIAL_NATURAL_RUNTIME_FAILURE
PHASE0_ENVIRONMENT_REAFFIRMED: true
N_COMPARISON_UNITS_REGISTERED: 1
N_COMPARISON_UNITS_EXECUTED: 0
N_TRACK_N_RUNTIME_INVOCATIONS: 1
N_TRACK_O_RUNTIME_INVOCATIONS: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
N_OP1_GT_ITEMS_AVAILABLE_TO_O: 5
N_OP1_GT_ITEMS_CONSUMED_BY_O: 0
N_GT_ITEMS_CONSUMED_BY_N: 5
GT_PRIVILEGE_EFFECT: NOT_OBSERVED
SHARED_OBSERVABLE_EFFECT: NOT_OBSERVED
VESTA_MECHANISM_EFFECT: NOT_OBSERVED
TRACK_N_SEMANTIC_PATCH_APPLIED: false
SUPERIORITY_AUTHORIZED: false
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
NB1_PRESERVED: true
NE2_R2_PRESERVED: true
NE3_PRESERVED: true
TO1_PRESERVED: true
OP1_HISTORICAL_PARITY_FILE_UNCHANGED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
