# VESTA-PIDS-VD1 Review Packet v0.1

Date: 2026-08-13  
Work order: `vesta-pids-vd1-mb1r-arm-v-zero-recall-stage-funnel-diagnosis-v0.1`

## Outcome

`SUCCESS-A / PASS_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSED`

The frozen MB1R Arm V path was instrumented without algorithm or POI-policy changes. The replay reproduced the sealed Arm V output byte-for-byte (6 distinct nodes, 4 edges) before any GT UUID overlay.

## Funnel diagnosis

- A — MU1 bound graph evidence: 268,153 unique nodes; 68/72 registered GT nodes present.
- B — fixed-POI adjacency: 34 reachable nodes; 8/72 GT nodes survive.
- C — direct-dependency candidates: 141 edge occurrences; the same 8 GT nodes remain reachable.
- D — hypothesis/competition: 0 objects and 0 HT2/pairwise invocations; this stage was absent from the natural path.
- E — deterministic per-partition minimum edge: 6 distinct emitted nodes and 4 edges; 0 GT nodes survive.
- F — post-seal evaluator overlay: TP=0, precision=0, recall=0.

The 72 GT nodes partition into 4 `NEVER_IN_MU1_BOUND_GRAPH`, 60 `IN_GRAPH_BUT_NOT_REACHABLE_FROM_POI`, and 8 `REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE`. The registered first-zero rule therefore identifies `E_DIRECT_DEPENDENCY_FINAL_SELECTION` as the first irreversible loss stage.

## Architecture participation

MB1R Arm V exercised `VESTA_DETERMINISTIC_POI_ADJACENT_DIRECT_DEPENDENCY`. It did not create hypothesis objects or invoke investigation slots, pairwise competition, HT2 relation classification, or uncertainty resolution. This diagnosis must not be rewritten as full VESTA-architecture execution.

## Claim ceiling and verification

VD1 diagnoses the sealed 0/0 result only. It does not authorize a fix, retuning, MB1R score rerun, superiority, or a product claim. MB1R/MU1/MU1R/NV3/NB1 bytes remain preserved. Pins: 36/36 MATCH. Tests: 45 passed, 1 optional host skip. Independent verifier: 65/65 MATCH. Stage gates: 9/9 PASS. Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
