# VESTA E.4 Truth-Grounded Comparative Evaluation Charter Review Packet v0.1

Date: 2026-08-03  
Status: **SUCCESS-A**

## Frozen design

Track E4-A is the primary truth-grounded comparison over eight B.9 seed-terminal queries and the 16 E.3C2 evaluator-world cells. Track E4-B is a separate capability-boundary study over three E.3B joinable contracts in one POI block; it does not repair Track A A1 abstention and is not pooled with Track A. Track E4-C is restricted to the two E.3D1-covered event locators and fail-closed ambiguity behavior.

TRQ1-TRQ6, arm outputs, denominators, BC ablations, cost partitions, information access, post-seal evaluator joins, and machine claim adjudication are frozen. Truth and declaration authority remain separate: an evaluator UNSAT label does not authorize an arm lacking BC to issue same-grade exclusion.

E.2 remains `SUCCESS-B`. E.3C2 truth is limited to `EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY`. E.3D1 remains `PARTIAL`, so object identity accuracy and object-level false-comparable are out of scope. Validation: independent lint PASS; replay MATCH; combined regression 119 tests PASS. No comparative results, outcome rows, superiority claims, commit, push, or PR were produced.

```text
WORK_ORDER: vesta-e4-truth-grounded-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
RESULTS_OBSERVED_BEFORE_FREEZE: false
FORMAL_COMPARATIVE_RUNS_EXECUTED: false
TRACK_A: FROZEN
TRACK_B: FROZEN
TRACK_C: FROZEN_EVENT_LOCATOR_ONLY
OBJECT_LEVEL_FALSE_COMPARABLE: OUT_OF_SCOPE
E2_REWRITE: false
E3D2_REQUIRED: false
COMPARATIVE_CLAIMS_AUTHORIZED: false_until_this_accept_plus_registered_execution
REQUEST: Reviewer #1 accept | request_revision | reject
```
