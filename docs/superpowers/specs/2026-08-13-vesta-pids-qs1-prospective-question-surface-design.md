# VESTA-PIDS QS1 Prospective Question-Surface Design

## Authority and scope

This specification implements Owner-approved design intent for `vesta-pids-qs1-prospective-question-surface-slot-design-freeze-v0.1`. It freezes one new prospective, GT-blind question/slot surface. It does not mutate VA1, IS1, VD2, MB2, or any accepted history; does not run hypotheses, competition, resolution, evaluation, or matched-input comparison; and does not authorize superiority or a historical fix.

## Scientific question

For one partition-scoped focal POI selected by the existing deterministic VA1 evidence rule, what provenance-bearing incoming evidence jointly defines the bounded route-explanation request?

The object of inquiry is a bounded, provenance-aware evidence surface for later primary route explanation. It is not a claim that all declared evidence belongs to one real attack, not a node dump, and not an answer to the route question.

## Candidate families

1. `FAMILY_VA1_SINGLE_FOCAL_CAUSAL_ROUTE` — historical contrast only. It declares one focal object and keeps retained incoming edge endpoints/events as support.
2. `FAMILY_MULTI_EVIDENCE_POI_ADJACENT_SURFACE` — prospectively declares evidence adjacent to every fixed eligible MU1 POI in a partition. It is deterministic and broader, but changes both focal multiplicity and declaration policy, weakening causal attribution of the structural delta.
3. `FAMILY_PROVENANCE_AWARE_ROUTE_SURFACE` — selected. It retains the VA1 partition binding, fixed `y_hat=1` POIs, incoming-edge predicate, deduplication, eligibility threshold, minimum numeric focal, and first-eight sorted-edge cap. It changes only the new question surface: focal and source entity UUIDs plus retained event UUIDs and source provenance references are declared as the bounded evidence surface.

## Selection rubric

The rubric is frozen before any GT characterization:

- S1: explicit investigation meaning rather than residual node aggregation.
- S2: deterministic construction from frozen MU1 evidence only.
- S3: structurally broader than VA1 by declaration nodes and/or declaration events.
- S4: preserves partition, detector-seed, graph, event, and time provenance.
- S5: requires no HT2 or `AT_MOST_ONE` rewrite.
- S6: supports byte-stable dual generation and an independent raw-graph replay.

The selected family is preferred because it meets all six criteria while changing only declaration-vs-support semantics. The broader all-eligible-POI family is retained as a rejected design candidate because its added focal multiplicity makes the source of any future effect harder to isolate.

## Deterministic admission and surface rules

For each of `graph_6`, `graph_11`, `graph_12`, and `graph_13`:

1. Read only the frozen MU1 detector projection and graph manifest.
2. Let POIs be nodes with `y_hat=1`.
3. Collect graph edges whose destination is a POI.
4. Deduplicate by `(timestamp_nanos, event_uuid, int(src), int(dst))`.
5. A POI is eligible when it has at least two unique incoming edges.
6. Select the minimum numeric eligible POI.
7. Sort its unique incoming edges and retain the first eight.
8. Declare one prospective `PROVENANCE_AWARE_ROUTE_SURFACE` slot containing:
   - the selected focal entity UUID;
   - all retained source entity UUIDs;
   - all retained event UUIDs;
   - the retained edge graph SHA, time-window, event-type, and timestamp provenance.
9. Support equals the same bounded retained-edge evidence. No radius traversal, outgoing expansion, GT UUID, fate, evaluator result, or score-derived selection is permitted.

The expected sealed structural metric, derived from the already frozen GT-blind VA1 retained-edge surface, is 6 aggregate declaration nodes and 12 declaration events versus VA1's 3 declaration nodes and 0 declaration events. Actual counts must be materialized and replayed; mismatch fails closed.

## Cardinality

`AT_MOST_ONE` is retained unchanged for a future primary explanation answer. It does not limit evidence membership, assert reality uniqueness, or make the declared surface itself an answer. `AT_MOST_ONE_REWRITTEN=false`; rewrite justification is `na`.

## Isolation and failure behavior

Construction and selection must record `gt_read=false`, `fate_table_used_as_admission_label=false`, and zero counters for VA1 rewrites, MB2 reruns, downstream activation/comparison, HT2 edits, POI-radius GT chase, and detection reruns. Any pin mismatch, GT/fate use, surface replay mismatch, dual-generation mismatch, or historical byte mutation closes as `SUCCESS-B`.

Optional GT characterization is omitted in QS1. It is unnecessary for structural success and avoids accidental use of overlap as a design objective.

## Verification

- Phase 0 must freeze motivation, design space, anti-GT fence, and outcome-blind attestation before materialization.
- Two independent generations of core mechanism and surface artifacts must be byte-identical.
- An independent verifier must not import the QS1 generator and must rescan the 333 pinned MU1 graph slices.
- Directed QS1 tests plus authorized IS1/VA1/VD1/VD2 regressions must pass.
- Final delivery must include 9/9 stage gates, governance, SHA inventory, review packet, and no staged/committed/pushed/PR changes.