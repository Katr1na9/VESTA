# VESTA-PIDS-MB1R Review Packet v0.1

Date: 2026-08-13  
Work order: `vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-v0.1`

## Outcome

`SUCCESS-A / PASS_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_SEALED`

MU1's frozen detector projection and 333 native graph references were consumed by both downstream arms. MU1R binding `81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174` was loaded only after mechanism selection and used solely for output UUID projection and the frozen NB1 join. Both arm seals existed before the single paired evaluator invocation.

## Matched downstream result

- Arm N (native ORTHRUS DEPIMPACT core) node precision/recall: 0.4090909090909091 / 0.125.
- Arm V (VESTA direct-dependency downstream) node precision/recall: 0.0 / 0.0.
- Frozen event-truth query returned an empty set; edge precision/recall remains `null / UNDEFINED_EMPTY_TRUTH` for both arms, with no zero imputation.
- Distinct shared node identities across joined partition outputs: 6.

## Fences and claim ceiling

No detection, training, or embedding was rerun. Neither arm consumed `y_true`, ITEM_04/05, `tw_with_max_loss`, GT paths, evaluator outcomes, NP4 `results.pth` as an Arm N output, TO1 historical scores, or NV3 tuning results. This seals a matched-input downstream comparison only. `SUPERIORITY_AUTHORIZED=false`; no product or system superiority claim is licensed.

## Verification

- Entry pins: 27/27 MATCH.
- Shared projection replay: 3/3 byte MATCH (268,153 records; 17 POIs; 333 graphs).
- Tests: 46 passed, 2 optional host skips, 0 failed.
- Independent verifier: 67/67 MATCH; generator not imported; PostgreSQL/metric replay independent.
- Stage gates: 9/9 PASS.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
