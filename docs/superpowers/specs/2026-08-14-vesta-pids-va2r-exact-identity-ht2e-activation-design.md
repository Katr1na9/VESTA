# VESTA-PIDS VA2R Exact-Identity HT2E Activation Design

## Decision and scope

VA2R uses a new, isolated activation adapter. It reuses the proven VA1 full-path control flow while consuming only the sealed QS1 partition rows and invoking only the QR1 `vesta_pids_ht2e` stack. Historical VA1, VA2, QS1, QR1, HT1, and HT2 bytes remain unchanged.

VA2R does not run an evaluator, ORTHRUS comparison, MB3, POI expansion, detection, GT/fate/score tuning, or any superiority analysis.

## Inputs and immutable identities

The adapter consumes:

- the sealed QS1 per-partition surface table for `graph_6`, `graph_11`, `graph_12`, and `graph_13`;
- the sealed QS1 aggregate census containing exactly six declaration nodes and twelve declaration events;
- the QR1 eight-type registry;
- the QR1 sibling compiler stack `VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1`;
- the existing query-scoped `AT_MOST_ONE` authority;
- the MU1R index-to-UUID binding only after uncertainty resolution.

Every emitted slot, hypothesis, competition object, resolution record, and final projection retains:

`question_type = PROVENANCE_AWARE_ROUTE_SURFACE`

No `CAUSAL_ROUTE` or `OTHER_DECLARED` representation is allowed.

## Architecture and data flow

Phase 0 validates all work-order pins and freezes preservation, HT2E-only activation, anti-laundering, anti-GT, and no-MB3 attestations before any runtime output exists.

For each sealed QS1 partition row:

1. Recompute and verify its declaration node/event sets against the sealed QS1 census without changing membership.
2. Build one exact-identity `InvestigationSlot` from the sealed row and the unchanged `AT_MOST_ONE` authority.
3. Build the evidence index only from the row's declared provenance records.
4. Materialize one natural `TraceHypothesis` per declared provenance record. Candidate generation does not inspect GT, evaluator output, scores, or any expanded graph neighborhood.
5. Invoke HT2E pairwise classification and `NaturalCompetitionSet` construction.
6. Resolve a formed set deterministically with the frozen VA1 rule: minimum `(first_step_timestamp, canonical_hypothesis_hash)`.
7. Load MU1R only after resolution and project the resolved index identities to canonical UUIDs.

The same raw QS1 slot is passed to historical HT2 only as a sealed rejection contrast. Historical HT2 must return `INVALID_SLOT / UNREGISTERED_QUESTION_TYPE`; it is never used for activation.

## Isolation and identity enforcement

The VA2R adapter imports `vesta_pids_ht2e` explicitly and records its stack/version identities. It fails closed if the imported stack ID is historical HT2, if the registry is not the sealed QR1 eight-type registry, or if any emitted object changes question type.

The adapter does not parameterize or edit the VA1 runtime. This prevents mixed-stack execution and makes the only scientific change attributable to the sealed QS1 surface plus QR1 registration.

## Failure behavior

VA2R closes as `SUCCESS-B` if any required pin mismatches, the QS1 6/12 surface changes, an exact slot is not valid, a hypothesis is incomplete, a competition set is not formed, resolution or final projection is absent, historical HT2 is used as the activation stack, identity laundering occurs, MU1R is loaded before resolution, or any forbidden evaluator/GT/MB3 path runs.

No rule, candidate family, cardinality authority, or tie-break is changed to rescue a failed result.

## Verification

The implementation must provide:

- two byte-identical activation runs;
- a direct historical-HT2 rejection contrast on the same raw slots;
- per-stage exact-identity retention and invocation reports;
- proof that MU1R loading occurs only after resolution;
- an independent verifier that does not import the VA2R generator;
- directed VA2R tests plus historical HT1/HT2, QR1, QS1, VA2, and VA1 regression tests;
- nine passing VA2R stage gates and a complete SHA inventory;
- zero staged files and no commit, push, or PR.

## Claim ceiling

On `SUCCESS-A`, VA2R may state only that the sealed QS1 exact identity traversed the MU1 natural path through QR1/HT2E end-to-end and that a separately authorized matched-input MB3 comparison may be requested.

VA2R cannot claim improved recall or precision, GT recovery, superiority over ORTHRUS, a product win, or that historical HT2 now accepts the QS1 type.
