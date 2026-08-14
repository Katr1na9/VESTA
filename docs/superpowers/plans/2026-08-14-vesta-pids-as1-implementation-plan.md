# VESTA-PIDS-AS1 Implementation Plan

Date: 2026-08-14  
Design spec: `docs/superpowers/specs/2026-08-14-vesta-pids-as1-answer-projection-semantics-design.md`  
Design spec SHA-256: `59c976673a29d6a911da9d319a8380e105b70039aa44644fd412ee9522094196`

## Constraints

- Write only new AS1 script, test, governance, result, review, spec, and plan files.
- Never read GT overlay, IS1 fate, MB3 evaluator scores, or evaluator outputs during family selection or answer construction.
- Never mutate VA2R, MB3, QS1, VD3, or their historical scripts and artifacts.
- Do not run HT2E competition, VA3, MB4, evaluator, matched-input scoring, or detection.
- Do not stage, commit, push, or open a PR.

## Step 1: Entry validation and Phase 0

1. Resolve the seven direct AS1 pin paths and verify their expected SHA-256 values.
2. Reuse the sealed transitive-entry identities exposed by accepted VD3/QS1/VA2R manifests without reading prohibited result fields.
3. Record pre-execution hashes for all preserved historical delivery inventories.
4. Write the five mandatory Phase 0 artifacts and a manifest that proves they existed before answer materialization.
5. Close as `SUCCESS-B` without materialization if any pin, ordering, or anti-GT fence fails.

## Step 2: Generator and canonical artifacts

1. Add a focused AS1 generator using only sealed QS1 slot/census inputs plus allowed preservation artifacts.
2. Encode exactly three family specifications and the frozen S1-S6 rubric.
3. Select `FAMILY_TYPED_MULTI_NODE_RECONSTRUCTION_EXPLANATION` from rubric evidence only.
4. Build one explanation per partition with exact relation counts `2/3/4/3` and canonical ordering `(timestamp_nanos, event_uuid, graph_sha256)`.
5. Emit full-payload final projections, per-partition/aggregate census, typed-atom baseline/delta, unchanged cardinality authority, and runtime counters.

## Step 3: Dual generation and independent verification

1. Run the generator in two isolated temporary roots.
2. Require byte identity for all core semantic artifacts before copying a sealed run to the final result root.
3. Add an independent verifier that does not import the generator and directly reconstructs membership, sorting, hashes, counts, projection completeness, and typed-atom strict inclusion from sealed QS1 inputs.
4. Fail closed on any byte, count, identity, scope, lineage, or strict-inclusion mismatch.

## Step 4: Tests

1. Test pins, Phase 0 ordering, exactly three families, anti-GT source fences, deterministic membership/order, `2/3/4/3`, full projection payload, typed-atom proper superset, unchanged `AT_MOST_ONE`, dual generation, independent verifier separation, forbidden runtime counters, historical preservation, and claim ceiling.
2. Run the new AS1 tests and relevant QS1, QR1, VA2R, VD3, HT2/HT2E regression tests.
3. Record exact commands, counts, and outcomes in `test_report.json`.

## Step 5: Closeout

1. Re-hash preserved histories and require pre/post equality.
2. Produce stage-gate, claim-ceiling, gate-decision, governance, review-packet, delivery-inventory, and SHA manifest artifacts.
3. Run the independent verifier after closeout without invoking the evaluator or generator.
4. Confirm AS1 is the only newly touched work-order surface and Git has no staged AS1 files.
5. Return the exact AS1 delivery footer for Reviewer #1.
