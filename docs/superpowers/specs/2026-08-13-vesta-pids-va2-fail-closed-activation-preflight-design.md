# VESTA-PIDS VA2 Fail-Closed Activation Preflight Design

## Decision

Reviewer #1 confirmed execution plan 3 for `vesta-pids-va2-qs1-natural-full-downstream-architecture-activation-qualification-v0.1`:

- `SUCCESS_CRITERION = SUCCESS-B`
- `VESTA_PIDS_VA2_GATE = BLOCKED_QS1_QUESTION_TYPE_NOT_REGISTERED_IN_FROZEN_HT2`

QS1 remains a valid frozen prospective design. VA2 full-architecture activation is not qualified under the current frozen HT1/HT2 registry.

## Interface conflict

QS1 requires exact identities:

- mechanism version: `VESTA_QS1_QUESTION_SURFACE_v0.1`
- question type: `PROVENANCE_AWARE_ROUTE_SURFACE`

Frozen HT1/HT2 accepts exactly seven question types: `ENTRY_ORIGIN`, `PARENT_PROVENANCE`, `ARTIFACT_CREATOR`, `EXECUTION_ACTOR`, `CAUSAL_ROUTE`, `IMPACT_CAUSE`, and `OTHER_DECLARED`. `compile_question_registry()` rejects registry drift, while `validate_question()` rejects an unknown type as `UNREGISTERED_QUESTION_TYPE`.

Mapping QS1 to `OTHER_DECLARED` would change the compiled identity and still require an explicit extension schema. Mapping it to `CAUSAL_ROUTE` would be a prohibited historical VA1 fallback. Editing the registry is outside VA2 authority.

## Authorized execution

1. Phase 0 freezes entry pins, preservation, activation intent, anti-GT/anti-score fence, and no-MB3 attestation.
2. Reconsume the sealed QS1 6-node/12-event surface without editing it.
3. Construct one minimal raw InvestigationSlot from the sealed QS1 `graph_6` surface with exact QS1 mechanism/question identities.
4. Pass it to the frozen HT2 slot compiler with the pinned seven-entry HT1 registry.
5. Require the precise fail-closed result:
   - slot status `INVALID_SLOT`;
   - diagnostic includes `UNREGISTERED_QUESTION_TYPE`;
   - no `CAUSAL_ROUTE` fallback;
   - no `OTHER_DECLARED` mapping;
   - no registry mutation.
6. Stop before TraceHypothesis, pairwise classification, NaturalCompetitionSet, resolution, projection, evaluator, or MB3.

## Output semantics

Required counters:

- slots attempted: 1 preflight object;
- valid QS1 slots entering architecture: 0;
- hypotheses, pairs, competition sets, resolutions, final outputs: all 0;
- reasoning GT reads: 0;
- paired evaluator, ORTHRUS comparison, MB3, MB2 rerun, detection rerun: all false/zero.

The preflight object is diagnostic only and is not presented as an activated InvestigationSlot.

## Claim ceiling

Allowed: under the frozen HT2 registry, the exact QS1 question type cannot enter the full architecture; VA2 therefore fails closed before hypothesis construction. QS1 design freeze and all historical results remain intact. A separately authorized prospective HT1/HT2 question-type extension work order is required before VA2R.

Forbidden: QS1 is scientifically invalid; QS1 should silently become `CAUSAL_ROUTE` or `OTHER_DECLARED`; the HT2 registry was changed; full architecture ran; MB3 is requestable; recall, GT coverage, superiority, or a historical fix was established.

## Verification

- Two minimal preflight runs must be byte-identical.
- An independent verifier must not import the VA2 generator and must directly re-invoke the frozen slot compiler.
- Directed tests and QS1/VA1/HT1/HT2 regressions must pass.
- Delivery requires 9/9 stage gates interpreted for honest SUCCESS-B, SHA inventory match, and zero staged/committed/pushed/PR changes.