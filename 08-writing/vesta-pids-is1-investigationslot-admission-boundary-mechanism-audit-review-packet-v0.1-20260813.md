# VESTA-PIDS IS1 Review Packet

## Decision requested

`SUCCESS-A` — `PASS_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_AUDITED`.

IS1 reconstructed the frozen VA1 InvestigationSlot admission boundary without ground-truth inputs, replayed all four sealed slots, and only then applied the authorized diagnostic GT overlay. No slot, POI, HT2, cardinality, hypothesis, detection, or MB2 mechanism was changed or rerun for tuning.

## Reconstructed admission rule

For each of `graph_6/11/12/13`, VA1 takes MU1 nodes with `y_hat=1`, collects edges whose destination is such a POI, deduplicates by `(timestamp,event_uuid,src,dst)`, retains POIs with at least two unique incoming edges, chooses the minimum numeric eligible POI, and keeps its first eight sorted edges. It constructs one `CAUSAL_ROUTE` InvestigationSlot around that focal POI under query-scoped `AT_MOST_ONE` primary-answer authority.

`AT_MOST_ONE` constrains answer cardinality. It neither asserts reality uniqueness nor enumerates/expands the evidence surface.

## Replay and surface accounting

- Entry pins: 17/17 `MATCH`.
- Sealed slots: 4; replay: 4/4 `MATCH`; GT read during replay: false.
- Slot declaration surface: 3 unique focal entity UUIDs (`graph_12` and `graph_13` share focal index `990846`).
- Candidate support surface: 6 unique entity UUIDs and 12 event UUIDs from retained incoming edges.
- Dual generation: 3/3 core artifacts byte-identical.
- Independent third raw-graph replay: 24/24 `MATCH`, including 333/333 graph pins.

This declaration/support distinction is essential: retained incoming sources are valid hypothesis support but are not declared focal objects in the InvestigationSlot itself.

## Post-seal diagnostic GT overlay

All 72 registered GT nodes received exactly one clause-level disposition:

| Clause | Count |
|---|---:|
| Outside MU1 bound graph | 4 |
| In graph but not incident to fixed POI-adjacent evidence | 60 |
| POI-reachable but outside selected focal retained-edge support | 8 |

All eight VD1 POI-reachable GT nodes are in the third category. None was used to construct or revise the admission rule.

## Scientific classification

Primary classification: `SEMANTIC_CONSEQUENCE_OF_CURRENT_QUESTION`.

No code-to-frozen-policy implementation divergence was found. The current focal `CAUSAL_ROUTE` question is semantically narrow; `AT_MOST_ONE` only limits primary answers, so Q3 is `mixed` rather than a blanket claim that the evidence graph must be tiny. A broader surface based on retained-edge or POI-adjacent MU1 evidence is GT-blind derivable only as a separately versioned prospective design: `requestable_only`, not executed here.

## Integrity

- Stage gates: 9/9 `PASS`.
- Tests: 29 passed (7 IS1 directed + 22 VA1/VD1/VD2 regressions).
- Slot rewrites, POI expansions, HT2/cardinality edits, hypothesis-generator edits, MB2 reruns, detection reruns: all zero.
- Historical VA1/VD2/MB2/VD1/MU1/MU1R/HT1/HT2 bytes preserved.
- No stage, commit, push, or PR.

## Claim ceiling

Allowed: the sealed VA1 admission mechanism has been recovered and replayed; its GT-empty focal declaration surface is a semantic consequence of the registered question; the VD1 GT8 exclusions are explained; a new prospective GT-blind design work order may be requested.

Forbidden: IS1 fixed or expanded slots; POI expansion is authorized; HT2/`AT_MOST_ONE` was rewritten; MB2 is overturned; VESTA superiority or product claims.

## Delivery footer

```text
WORK_ORDER: vesta-pids-is1-investigationslot-admission-boundary-mechanism-audit-v0.1
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_IS1_GATE: PASS_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_AUDITED
VA1_SLOTS_PRESERVED: true
ADMISSION_PREDICATE_REPLAY_MATCH: true
N_SEALED_SLOTS: 4
AGGREGATE_SLOT_SURFACE_NODES: 3
NARROWNESS_CLASSIFICATION: SEMANTIC_CONSEQUENCE_OF_CURRENT_QUESTION
Q1_RULES_RECOVERED: true
Q2_VD1_GT8_EXPLAINED: true
Q3_CAUSAL_ROUTE_INHERENTLY_NARROW: mixed
Q4_IMPLEMENTATION_VS_SEMANTICS: SEMANTIC
Q5_BROADER_SURFACE_GT_BLIND_DERIVABLE: requestable_only
PROSPECTIVE_SLOT_DESIGN_WO_REQUESTABLE: true
SLOT_DESIGN_EXECUTED: false
GT_CHASE_SLOT_REWRITE: false
POI_RADIUS_EXPANDED_TO_CHASE_GT: false
MB2_RERUN_FOR_TUNING: false
DETECTION_RERUN: false
SUPERIORITY_AUTHORIZED: false
FIX_AUTHORIZED_BY_THIS_RESULT: false
VD2_PRESERVED: true
VA1_PRESERVED: true
MB2_PRESERVED: true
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
