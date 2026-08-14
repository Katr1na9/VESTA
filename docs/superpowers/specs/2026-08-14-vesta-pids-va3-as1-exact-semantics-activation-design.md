# VESTA-PIDS-VA3 AS1 Exact-Semantics Activation Design

Date: 2026-08-14  
Work order: `vesta-pids-va3-as1-exact-semantics-natural-full-downstream-architecture-activation-qualification-after-as1-v0.1`

## Scope and immutable state

VA3 qualifies whether the sealed AS1 `TypedMultiNodeReconstructionExplanation` semantics activate end to end on the MU1 natural path through QS1 and QR1/HT2E. It does not redesign AS1; change QR1, QS1, HT2E deduplication, or `AT_MOST_ONE`; mutate VA2R, MB3, VD3, or any accepted bytes; run MB4, NB1 join/evaluator, ORTHRUS comparison, detection, or matched scoring; invent edge truth; or authorize superiority or a historical fix.

The immutable AS1 identities are:

```text
mechanism_version_id = VESTA_AS1_ANSWER_SEMANTICS_v0.1
selected_family = FAMILY_TYPED_MULTI_NODE_RECONSTRUCTION_EXPLANATION
answer_object_type = TypedMultiNodeReconstructionExplanation
question_type = PROVENANCE_AWARE_ROUTE_SURFACE
answer nodes = 6
answer-bearing relations = 12
typed answer atoms = 20
per-partition relations = graph_6:2, graph_11:3, graph_12:4, graph_13:3
cardinality = AT_MOST_ONE
```

VA3 answers only whether this exact payload survives the natural full architecture. It does not answer whether the current node-level NB1 evaluator can observe relation-layer changes.

## Authorized activation adapter

The only authorized adapter is:

```text
VA3_AS1_HT2E_ANCHOR_ENVELOPE_ADAPTER_v0.1
```

This is an activation binding, not an AS1 semantic revision or an HT2E deduplication change. For each sealed AS1 slot object and each member of its `ordered_relations`, the adapter constructs exactly one TraceHypothesis envelope:

```text
TraceHypothesis.answer_signature = {
  as1_explanation: SEALED_AS1_OBJECT_FOR_SLOT,
  resolution_candidate: {
    anchor_event_uuid: MEMBER_EVENT_UUID_FROM_THAT_OBJECT_ORDERED_RELATIONS
  }
}
```

The raw InvestigationSlot uses the adapter-level required answer fields `as1_explanation` and `resolution_candidate`. This is a per-activation slot binding; the QR1 registry bytes and HT2E compiler bytes remain unchanged.

Within one slot, every `as1_explanation` is field-for-field and canonical-hash identical to the same sealed AS1 object. The only scientific payload difference among envelopes is `resolution_candidate.anchor_event_uuid`. Hypothesis IDs and hashes may differ only as deterministic bookkeeping derived from the anchor. No false relation, membership change, ABI change, family reselection, or other discriminator is permitted.

Expected envelope counts are `2/3/4/3`, one for every answer-bearing relation. This yields four slots, 12 hypotheses, 13 pairwise relations, four competition sets, four resolutions, and four final outputs.

## Competition and resolution semantics

HT2E canonical answer signatures differ because each legal envelope contains a different anchor proposal. Existing pairwise classification and competition-set formation run without code or rule edits under the sealed query-scoped `AT_MOST_ONE` authority.

The audit must assert:

```text
COMPETITION_SELECTS_AMONG_EQUIVALENT_AS1_ANCHOR_PROPOSALS = true
MULTIPLE_DISTINCT_ATTACK_CONCLUSIONS = false
```

Competition does not establish multiple attack conclusions or change AS1 to multi-answer cardinality. It selects a primary anchor proposal among envelopes that all carry the same complete reconstruction explanation.

Resolution is deterministic by `(anchor timestamp, anchor_event_uuid, canonical_hypothesis_hash)`. The winning anchor changes only envelope bookkeeping. Because every member carries the identical AS1 body, resolution cannot change the reconstructed answer.

## Natural full-path construction

For each `graph_6/11/12/13` partition, VA3 performs:

```text
sealed QS1 evidence
+ sealed AS1 explanation
→ EvidenceGraph
→ exact QR1 InvestigationSlot on HT2E
→ AS1 anchor envelopes as TraceHypotheses
→ HT2E pairwise relation classification
→ HT2E NaturalCompetitionSet
→ deterministic uncertainty resolution
→ post-resolution MU1R identity validation
→ exact full-AS1 final projection
```

Each raw and compiled TraceHypothesis retains the complete AS1 participant set, complete ordered relation set, complete trace steps, support witnesses, graph hashes, timestamps, slot scope, question type, mechanism identity, and visibility lineage. Within one slot, these fields are identical across envelopes.

MU1R is loaded only after all four resolutions. It independently checks each sealed index ID to canonical UUID binding but does not construct hypotheses, select anchors, rank candidates, or alter final payloads.

## Stage-wise payload retention

Retention is established by a stage-wise hash join:

- raw and compiled hypotheses directly expose a complete sealed AS1 body;
- each pairwise endpoint resolves to a hypothesis whose body hash matches the sealed object;
- each competition member hash resolves to a hypothesis with the same matching body;
- each resolution winner retains that body;
- each final projection equals the sealed AS1 object and contains no envelope metadata.

At every answer-bearing stage, the union of answer atoms after deduplication must remain six unique entity UUIDs, 12 answer-bearing relations, and 20 typed answer atoms, with relation counts `2/3/4/3`. Repetition of the same complete body across anchor envelopes never multiplies the scientific census.

The final projection removes `resolution_candidate` and every envelope field. It emits the complete sealed AS1 object without changing its `projection_stage`, canonical hash, participants, relations, scope, or lineage. VA3 runtime-stage facts are recorded only in separate activation reports.

## Phase 0 and isolation

Before activation, VA3 validates all direct and transitive pins and seals these mandatory artifacts in the new VA3 result root:

1. `as1_va2r_qs1_qr1_preservation.json`
2. `activation_plan.json`
3. `anti_collapse_anti_gt_fence.json`
4. `no_mb4_no_evaluator_attestation.json`
5. `evaluator_observability_nonclaim_attestation.json`
6. `outcome_blind_attestation.json`

`activation_plan.json` includes the exact adapter mapping, adapter ID, expected counts, and both competition-semantic declarations. At freeze time, activation, HT2E competition, GT reasoning reads, MU1R loads, MB4, evaluator, ORTHRUS, and NB1 join counters are zero.

The activation implementation consumes sealed AS1 objects, AS1 ABI and cardinality artifacts, QS1 surface rows, QR1 registry/compiler interfaces, and allowed non-GT identity material. It does not read VD3 GT overlay, IS1 fate, MB3 scores, evaluator output, or GT labels.

## Fail-closed behavior

VA3 closes as `SUCCESS-B` without rule changes if any pin or preservation hash mismatches; Phase 0 occurs after activation; an AS1 body differs from its sealed object; same-slot body hashes differ; an anchor is absent from the body's ordered relations; any non-bookkeeping semantic difference other than anchor exists; counts differ from `4/12/13/4/4/4`; relation or atom census drops below `6/12/20`; historical HT2 replaces HT2E; competition is represented as distinct attack conclusions; projection retains envelope metadata, becomes endpoint/digest-only, or changes the AS1 object; MU1R is loaded before resolution; GT, fate, scores, evaluator, MB4, ORTHRUS, NB1 join, detection, or POI expansion runs; dual generation differs; or the independent verifier cannot reproduce the path.

No failure permits an AS1 family, membership, ABI, cardinality, QR1 registry, HT2E deduplication, evaluator, or historical-byte edit.

## Negative controls

The activation harness includes six fail-closed controls:

1. an anchor outside `ordered_relations` is rejected before compilation;
2. a one-field AS1 body mutation is rejected by sealed hash equality;
3. endpoint-only projection is rejected;
4. digest-only projection is rejected;
5. duplicate identical anchor envelopes are deduplicated and cannot form the required competition;
6. historical HT2 rejects the exact QR1 question type and cannot count as activation.

## Verification and tests

Two isolated activation runs must be byte-identical on all core artifacts. An independent verifier that does not import the activation generator directly rebuilds envelope membership, legal anchors, body hashes, slot compilation, pairwise relations, competition membership, deterministic resolution, payload retention, projection equality, counts, and negative controls from sealed inputs.

Tests cover direct/transitive pins, Phase 0 ordering, exact adapter identity and mapping, sealed body equality, legal and unique anchor coverage, semantic-diff restrictions, `4/12/13/4/4/4` participation, exact QR1/HT2E stack invocation, `6/12/20` retention, full projection ABI, collapse absence, unchanged `AT_MOST_ONE`, post-resolution MU1R timing, zero GT reasoning reads, zero forbidden runtime counters, dual generation, verifier independence, historical preservation, and claim ceilings. Relevant AS1, QS1, QR1, VA2R, VD3, HT2, and HT2E regression suites remain green.

## Deliverables and claim ceiling

VA3 produces every report required by the work order plus `adapter_contract.json`, `negative_control_report.json`, `dual_generation_report.json`, `independent_verifier_report.json`, `historical_byte_preservation_closeout.json`, `runtime_counter_report.json`, `stage_gate_report.json`, `test_report.json`, `claim_ceiling_register.json`, `delivery_inventory.json`, `sha256sums.json`, the gate decision, governance record, and review packet.

On `SUCCESS-A`, VA3 may claim only that sealed AS1 exact answer and projection semantics were consumed end to end on the MU1 natural path through QR1/HT2E; competition ran among equivalent complete AS1 explanations differentiated only by legal relation anchors; and the resolved primary output was one full AS1 explanation without endpoint or digest collapse. A separate MB4 work order may then be requested.

VA3 does not claim multiple distinct reconstructions, multi-answer cardinality, an HT2E deduplication fix, node or edge precision/recall improvement, evaluator observability, GT recovery, MB3 reversal, ORTHRUS superiority, or a product win.

No VA3 or historical files are staged, committed, pushed, or submitted in a pull request.
