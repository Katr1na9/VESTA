# VESTA-PIDS QS1 Review Packet

## Decision requested

`SUCCESS-A` — `PASS_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FROZEN`.

QS1 froze a new prospective `PROVENANCE_AWARE_ROUTE_SURFACE` question under mechanism version `VESTA_QS1_QUESTION_SURFACE_v0.1`. The design was selected and sealed without GT, IS1 fate, VD1 GT8, evaluator, or MB2 score inputs. Historical VA1/IS1/VD2/MB2 bytes remain untouched.

## Design choice

Three families were registered: historical VA1 single-focal baseline, rejected all-eligible-POI multi-focal surface, and selected provenance-aware route surface. The selected family preserves VA1 partition binding, fixed `y_hat=1` POIs, incoming-edge predicate, deduplication, eligibility threshold, minimum numeric focal, and top-eight cap. It changes only declaration-vs-support semantics: retained focal/source entity UUIDs, event UUIDs, and provenance records are explicitly declared.

The all-eligible-POI family was rejected because it would change focal multiplicity and declaration policy together, confounding later attribution.

## Frozen scientific semantics

The question asks: for one fixed partition-scoped focal POI, what bounded provenance-bearing incoming evidence jointly defines the later route-explanation request?

The declared surface is evidence, not an answer, attack truth, or node dump. `AT_MOST_ONE` is preserved unchanged and constrains only a future primary explanation output; it does not constrain evidence membership or assert reality uniqueness.

## GT-blind materialization

| Metric | VA1 historical | QS1 prospective | Delta |
|---|---:|---:|---:|
| Declaration nodes | 3 | 6 | +3 |
| Declaration events | 0 | 12 | +12 |
| Support nodes | 6 | 6 | 0 |
| Support events | 12 | 12 | 0 |

All 333 MU1 graph slices matched pins. The four partition focal IDs and retained-edge selections replayed VA1 exactly. Per-partition declared events were 2/3/4/3. The required aggregate `6 nodes / 12 events` hard gate passed without rule changes.

## Verification and fences

- Entry pins: 17/17 MATCH.
- Phase 0 and design freeze preceded materialization.
- Dual generation: 10/10 core files byte-identical.
- Independent third raw-graph replay: 23/23 MATCH; generator not imported.
- Tests: 37 passed (8 QS1 directed + 29 authorized regressions).
- Stage gates: 9/9 PASS.
- GT characterization: omitted by confirmed design.
- VA1 rewrites, MB2 reruns, downstream activations/comparisons, HT2 edits, POI-radius GT chase, detection reruns: all zero.
- No stage, commit, push, or PR.

## Claim ceiling

Allowed: a new prospective question/slot surface was frozen GT-blind and is structurally broader than VA1's focal-only declaration under a sealed metric; historical results remain unchanged; a separate VA2/MB3 work order may be requested.

Forbidden: historical VA1 was fixed; GT coverage improved; MB2 was overturned; superiority; product claims; silent downstream activation.

## Delivery footer

```text
WORK_ORDER: vesta-pids-qs1-prospective-question-surface-slot-design-freeze-v0.1
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_QS1_GATE: PASS_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FROZEN
VA1_HISTORICAL_PRESERVED: true
IS1_PRESERVED: true
DESIGN_GT_BLIND: true
FATE_TABLE_USED_AS_ADMISSION_LABEL: false
N_CANDIDATE_FAMILIES: 3
SELECTED_FAMILY: FAMILY_PROVENANCE_AWARE_ROUTE_SURFACE
MECHANISM_VERSION_ID: VESTA_QS1_QUESTION_SURFACE_v0.1
BROADER_THAN_VA1_DECLARATION_BY_SEALED_METRIC: true
QS1_DECLARATION_NODES: 6
QS1_SUPPORT_NODES: 6
QS1_SUPPORT_EVENTS: 12
AT_MOST_ONE_REWRITTEN: false
AT_MOST_ONE_REWRITE_JUSTIFIED: na
DOWNSTREAM_COMPARISON_EXECUTED: false
MB2_RERUN_FOR_TUNING: false
DETECTION_RERUN: false
HISTORICAL_VA1_SLOT_FIXED: false
GT_CHARACTERIZATION_EXECUTED: false
SUPERIORITY_AUTHORIZED: false
FIX_AUTHORIZED_BY_THIS_RESULT: false
VA2_OR_MB3_REQUESTABLE: true
VD2_PRESERVED: true
VA1_PRESERVED: true
MB2_PRESERVED: true
VD1_PRESERVED: true
IS1_PRESERVED: true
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
