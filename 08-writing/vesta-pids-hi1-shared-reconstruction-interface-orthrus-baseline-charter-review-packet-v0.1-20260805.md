# VESTA-PIDS-HI1 shared reconstruction interface / ORTHRUS baseline charter review packet v0.1

Date: 2026-08-05  
Work order: `vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-v0.1`

## Outcome

`SUCCESS-A` / `PASS_READY_FOR_HI2_ADAPTER`.

The shared input, action, output, cost, attack-subgraph, certificate-stub, fairness/visibility, and object-separation contracts are frozen. ORTHRUS and PIDSMaker are byte-anchored at exact commits and selected source-file SHA-256 values. The exact upstream code path establishes the real graph-construction → edge-featurization → detection → attack-reconstruction I/O shape.

A full offline ORTHRUS run was **not executed**: No complete local ORTHRUS/PIDSMaker checkout or full CADETS database is present in this workspace; a full baseline run was therefore not attempted. This packet therefore reports `CODE_PATH_CONTRACT_EXTRACTION_PASS_FULL_RUN_NOT_EXECUTED` and no baseline metric. The work-order SUCCESS-A disjunction is satisfied by independently audited equivalent code-path contract extraction, not by a fabricated full reproduction.

## Verification

- Heritage/support pins: 6/6 MATCH.
- Independent auditor: 34/34 checks, `MATCH`; issuer imported = false.
- Deterministic replay: `MATCH`, byte_exact=true.
- TDD: red import failure recorded before implementation; green 12 tests passed.

## Scientific ceiling

- The charters do not implement a VESTA policy, HI2 adapter, HT1 schema, HA1 catalog, or HM1 mechanism.
- No comparative A/B, superiority, Authority/Witness, SDS, CARD_SHRINK, or U6 capture ran.
- U5 remains the accepted narrow negative with zero complete explanation units.
- ORTHRUS upstream `y_true` is evaluator-only and is forbidden on the shared policy surface.
- `TraceHypothesis` is not a single attack node, and the upstream traced subgraph is not silently relabeled as a hypothesis domain.

## Decision block

```text
WORK_ORDER: vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ORTHRUS_PINNED: true
PIDSMAKER_PINNED: true
BASELINE_REPRODUCTION_STATUS: CODE_PATH_CONTRACT_EXTRACTION_PASS_FULL_RUN_NOT_EXECUTED
SHARED_INTERFACE_CHARTERS_FROZEN: true
OBJECT_SEPARATION_RULES_PRESENT: true
FAIRNESS_VISIBILITY_RULES_PRESENT: true
VESTA_POLICY_IMPLEMENTED: false
COMPARATIVE_SUPERIORITY_RUN: false
U5_NARROW_NEGATIVE_PRESERVED: true
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
VESTA_PIDS_HI1_GATE: PASS_READY_FOR_HI2_ADAPTER
SUPERIORITY_AUTHORIZED: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
