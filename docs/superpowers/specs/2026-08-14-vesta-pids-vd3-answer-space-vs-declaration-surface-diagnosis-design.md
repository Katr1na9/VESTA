# VESTA-PIDS VD3 Answer-Space vs Declaration-Surface Diagnosis Design

## Decision and scope

VD3 uses a dual-stage isolated auditor. Entry A reconstructs and classifies the sealed QS1 declaration-to-answer-to-projection funnel without GT. Its outputs are frozen by SHA-256 before Entry B may read authorized diagnostic GT. Entry B can add membership and explanation artifacts only; it cannot revise the funnel, classification, or any historical object.

VD3 diagnoses sealed outputs. It does not replay VA2R runtime, rerun MB3 or an evaluator, expand a surface or POI radius, edit HT2E or `AT_MOST_ONE`, change answer or projection semantics, tune from GT/fate/scores, mutate historical bytes, implement a fix, or authorize superiority.

## Inputs and immutable identities

Before Phase 0, VD3 validates the direct work-order pins for the MB3 gate, MB3 review packet, MB3 Arm V, VA2R gate, VA2R activation, QS1 gate, and QS1 surface census. It also independently revalidates the QR1, MU1, MU1R, IS1, VD2, NB1, and science pins carried by the sealed entry manifests.

The only Entry A scientific inputs are:

- sealed VA2R `activation_run_a.json`;
- sealed MB3 `arm_v_output.json`;
- sealed QS1 aggregate declaration census and per-partition surface table;
- the pinned MU1R index-ID-to-canonical-UUID binding solely for deterministic answer-node projection;
- sealed IS1 and VD2 reports only for the later descriptive bottleneck-shift comparison.

The primary answer-node definition is frozen as:

```text
hypothesis.canonical_answer_signature
  .question_specific_semantic_answer
  .route_node_ids
```

`identity_lineage.node_ids` is a required cross-check, not an alternative answer source. A declaration or support node that is absent from the canonical answer signature is not counted as an emit-able answer node.

## Phase 0

Phase 0 is outcome-blind and runs before any VD3 funnel artifact or GT overlay exists. It writes:

- `mb3_va2r_qs1_preservation.json`;
- `answer_audit_plan.json` containing Q1–Q5, the answer-node definition, stage-set definitions, classification precedence, and success/failure rules;
- `anti_gt_chase_fence.json`;
- `no_retune_attestation.json`;
- `outcome_blind_attestation.json`;
- `entry_pin_validation.json` and `phase0_freeze_manifest.json`.

Phase 0 records zero GT reads, surface expansions, HT2E/cardinality edits, MB3 reruns, answer-rule rewrites, detection reruns, and evaluator invocations. It fails closed if any Entry A/B or diagnostic result artifact already exists.

## Entry A: GT-blind funnel extractor

Entry A has no GT path, import, parameter, or file constant. It loads only the sealed inputs named above and emits the mandatory §4.1–4.2 artifacts.

### Declaration surface

`declaration_node_census.json` independently reconciles the QS1 aggregate census, the per-partition declaration membership, and the VA2R embedded QS1 surface. It requires six unique declaration nodes and twelve unique declaration events without changing membership.

### Hypothesis answer objects

For each of the twelve sealed hypotheses, `hypothesis_answer_object_table.jsonl` records:

- hypothesis, partition, completeness, and canonical answer-signature identities;
- answer node index IDs and their pinned MU1R canonical UUIDs;
- answer event UUIDs and direction/type;
- declaration-surface subset status;
- answer shape: `FOCAL_ONLY`, `SOURCE_PLUS_FOCAL`, or `BROADER`;
- agreement between canonical answer nodes and identity-lineage nodes.

The extractor rejects missing, ambiguous, incomplete, or conflicting answer signatures. It never substitutes entry claims, impact claims, support witnesses, declaration membership, or GT membership for the canonical answer signature.

### Pairwise, competition, resolution, and projection

`pairwise_effect_on_answer_nodes_report.json` maps every one of the thirteen sealed relations to its two member answer-node sets and states whether the relation changes coverage or only orders/classifies routes. Pairwise objects are not treated as new answer emitters.

`competition_set_answer_space_report.json` records each of the four sets, member answer-node sets, union, intersection, and whether members are node-equivalent but event/route-distinct.

`resolution_winner_answer_report.json` records each of the four sealed winners and its answer nodes/events. Winner identity must match both `resolved_hypothesis_id` and `resolved_hypothesis`.

`final_projection_node_event_census.json` independently joins the four VA2R projected outputs to the four MB3 Arm V partitions and requires exact event/source/focal UUID agreement. No VA2R function is called and no projection is regenerated.

### Stage-set model and Q1–Q5

The GT-blind delta is defined by the following sets:

```text
D = union of sealed declaration-node UUIDs
H = union of all canonical hypothesis answer-node UUIDs
R = H, annotated by the thirteen pairwise relations
C = union of member answer-node UUIDs across formed competition sets
W = union of four resolved-winner answer-node UUIDs
P = union of four sealed final-projection node UUIDs
```

`declaration_vs_answer_vs_projection_delta.json` records all sets, cardinalities, subset/equality relations, lost/retained nodes at each transition, and explicit GT-blind answers to Owner Q1–Q5.

## Classification

The primary classification is produced solely from the sealed GT-blind stage sets and answer shapes. Classification precedence is:

1. If `P` is a strict subset of `W`, choose `PROJECTION_ABI_DROPS_ANSWER_NODES_PRESENT_IN_HYPOTHESES`; the first loss stage is `FINAL_PROJECTION`.
2. Else if `W` is a strict subset of `H` and `D` is a subset of `H` (`D ⊆ H`), choose `ANSWER_SPACE_WIDENED_BUT_RESOLUTION_COLLAPSED_TO_NARROW_WINNER`; the first loss stage is `RESOLUTION`. No post-hoc “relevant declaration subset” may replace `D`.
3. Else if `H` is a subset of `D` (`H ⊆ D`), every answer shape is either `FOCAL_ONLY` or `SOURCE_PLUS_FOCAL`, no `BROADER` answer exists, and neither `W` nor `P` introduces a node outside `H`, choose `EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED`; the first semantic-constraining stage is `HYPOTHESIS_CONSTRUCTION`. Equality `H = D` does not prevent this rule from matching. Rule 2 retains precedence when `D ⊆ H` and `W ⊂ H`.
4. Else if competition members are node-equivalent within every set and only route/event identity varies, choose `COMPETITION_ONLY_PERMUTES_EQUIVALENT_NARROW_ROUTES`; the first loss stage is the earliest preceding stage where `D` ceased to be emit-able, or `none` if no declaration node was lost.
5. Otherwise choose `MIXED_OR_INCONCLUSIVE` and do not infer a unique first stage without evidence.

Secondary labels may record additional true mechanisms but cannot replace the first matching primary rule. `vd3_bottleneck_classification.json` contains the exact enum, first loss stage, decisive predicates, secondary labels, and evidence-artifact hashes.

This classification does not use MB3 score values or GT membership. The accepted fact that MB3 node precision/recall is 0/0 motivates the authorized audit but is not a construction label.

## GT-blind seal boundary

Entry A is executed twice from the same pinned inputs into separate generation roots. All §4.1–4.2 outputs must be byte-identical. The accepted generation is copied to the live result root and frozen in `gt_blind_funnel_classification_seal_manifest.json`, which records every artifact SHA-256 and the Entry A source-code SHA.

After this manifest exists, Entry A refuses re-entry. Entry B refuses to start unless every sealed artifact and the Entry A source still match. A mismatch closes VD3 as `SUCCESS-B`; it is never repaired in place.

## Entry B: post-seal diagnostic GT overlay

Entry B is a separate module with no import of the Entry A generator. Its allowed inputs are:

- the complete sealed §4.1–4.2 artifact set and manifest;
- the frozen NB1 diagnostic node-truth surface already authorized for explanatory evaluation context;
- no MB3/VA2R runtime function and no score-based tuning input.

Before reading GT, Entry B verifies the entire GT-blind manifest. It then writes:

- `gt_overlay_declaration_answer_projection_table.jsonl`, with GT membership and D/H/W/P membership for each of the six declaration nodes;
- `gt_overlay_why_zero_hit_report.json`, containing clause-level set-intersection facts explaining why the sealed Arm V predicted-node set has zero GT hits.

Entry B never writes a GT UUID into a funnel, answer, winner, or projection artifact. It cannot change the primary classification, first loss stage, or Q1–Q5 answers. The overlay is explanatory only.

## IS1/VD2 contrast

`vd3_vs_is1_vd2_bottleneck_shift_report.json` uses sealed historical statuses only. It may state that pre-QS1 dominant loss was InvestigationSlot admission and, if VD3 evidence supports it, that the post-QS1 residual zero-hit is localized to answer/projection semantics. It cannot rewrite IS1/VD2 history or claim that QS1 was pointless or scientifically invalid.

## Failure behavior

VD3 closes as `SUCCESS-B` if pins mismatch; the funnel is not uniquely recoverable; counts, identities, or lineage disagree; answer signatures conflict with identity lineage; Entry A accesses GT; Entry A dual generation differs; the GT-blind seal drifts; Entry B changes a sealed artifact; classification lacks its stated evidence; or the diagnosis is not independently replayable.

No surface, question, cardinality, hypothesis, ranking, resolution, projection, evaluator, or historical result is changed to rescue a failed diagnosis.

## Independent verification and tests

The independent verifier imports neither Entry A nor Entry B. It independently:

- revalidates entry and delivery hashes;
- reconstructs D/H/R/C/W/P directly from sealed sources;
- checks the canonical-answer definition and lineage projection;
- recomputes the classification predicates and first loss stage;
- verifies Entry A dual-generation identity and the pre-overlay seal chronology;
- independently loads the authorized GT surface and recomputes overlay membership and zero-hit set intersections;
- proves that all §4.1–4.2 bytes are unchanged after overlay;
- checks zero forbidden counters, historical preservation, claim ceilings, and nine stage gates.

Directed tests cover pin failure, answer-signature determinism, identity-lineage disagreement, declaration membership, all classification branches, winner/projection mutation, dual-generation mismatch, Entry A GT isolation, Entry B seal mismatch, overlay non-mutation, independent replay, and no-fix/no-superiority fences. Focused MB3, VA2R, QS1, IS1, and VD2 regressions must remain green.

No file is staged, committed, pushed, or submitted as a PR. The work order's no-commit rule overrides the brainstorming skill's default recommendation to commit a design spec.

## Claim ceiling

On `SUCCESS-A`, VD3 may state only that sealed QS1/VA2R/MB3 outputs show whether and where a widened declaration/evidence surface failed to widen emit-able answer or projection coverage, and that the residual MB3 zero-hit was localized to the supported semantic layer. A later prospective answer/projection design work order may become requestable if and only if the sealed classification is non-inconclusive and the independent verifier matches.

VD3 cannot claim that answer/projection semantics were fixed, that surface expansion or GT chasing is authorized, that MB3 was invalid, that QS1 failed scientifically, or that VESTA has product or universal superiority.
