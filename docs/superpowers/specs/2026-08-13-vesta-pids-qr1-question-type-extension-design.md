# VESTA-PIDS QR1 Question-Type Registration Extension Design

## Decision and scope

QR1 creates a prospective sibling registry/compiler stack that admits exact `PROVENANCE_AWARE_ROUTE_SURFACE`. It does not edit historical HT1/HT2 v0.1, QS1, or `AT_MOST_ONE`; does not run MU1 natural activation, VA2R, evaluator, ORTHRUS comparison, or MB3; and does not authorize superiority or a fix claim.

Approved identities:

- compiler stack ID: `VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1`
- implementation version: `vesta.pids.ht2e.v0.1`
- package: `09-experiments/scripts/vesta_pids_ht2e/`
- registry artifact: `qr1_investigation_question_type_registry.json`

## Versioning architecture

The frozen 14-file `vesta_pids_ht2/` package is copied byte-for-byte into a new sibling package. Only the new package may differ, and only in:

1. `constants.py`: new stack/version identities and one additive `PROVENANCE_AWARE_ROUTE_SURFACE` member in `QUESTION_TYPES`.
2. `question_registry.py`: exact registry cardinality derived from the new eight-member constant instead of the historical literal seven.

All other sibling modules remain byte-identical to their historical counterparts. Relative imports keep the new package internally closed, preventing mixed old/new constants. Historical source and accepted artifacts are pinned before and after generation.

## Prospective registry

The new registry contains the seven historical entries byte-equivalent at the entry-object level and adds exactly one closed entry:

- `question_type`: `PROVENANCE_AWARE_ROUTE_SURFACE`
- description: bounded provenance-bearing evidence surface for a later route-explanation request
- required answer field: `question_specific_semantic_answer`
- allowed cardinalities: the unchanged four classes, including `AT_MOST_ONE`
- default cardinality: `NONE`
- extension policy: `CLOSED_QR1_v0.1`

The new type is not an alias or `OTHER_DECLARED` extension.

## Behavioral proof

### Historical rejection

The frozen HT2 v0.1 package and frozen seven-type registry must continue to return `INVALID_SLOT / UNREGISTERED_QUESTION_TYPE` for exact QS1 identity.

### New-stack acceptance

Under the sibling package and eight-type registry:

- an otherwise valid exact QS1 slot must become `VALID_SLOT`;
- complete exact QS1 hypotheses must become `COMPLETE`;
- two distinct semantic answers in the same slot must receive a well-defined pairwise relation;
- under unchanged `AT_MOST_ONE`, a NaturalCompetitionSet must form and retain exact QS1 question identity.

No output may use `CAUSAL_ROUTE` or `OTHER_DECLARED` as a substitute.

### Historical seven-type non-regression

For an authorized deterministic fixture per original question type, old stack + old registry and new stack + new registry must yield equal semantic/canonical outputs after excluding only stack-source registry hashes that necessarily identify the versioned registry. Status, slot key, hypothesis hashes, answer signatures, relation, competition formation, diagnostics, authority semantics, and field accounting must remain equivalent.

If exact byte equality is impossible solely because `source_registry_sha256` is embedded, the report must name and isolate that field; no broader semantic tolerance is allowed.

## Identity-laundering controls

Two negative controls are mandatory:

- supplying `CAUSAL_ROUTE` while claiming the QS1 mechanism identity is rejected by the QR1 wrapper before compiler invocation;
- supplying `OTHER_DECLARED` with a QS1-like extension is rejected as laundering by the QR1 wrapper even if the historical generic mechanism could otherwise accept a complete extension schema.

The core sibling compiler still preserves the historical behavior of these original types; the QR1 exact-type entrypoint adds the identity guard.

## Phase ordering and failure behavior

1. Phase 0 pins historical bytes and freezes anti-laundering/no-VA2R fences.
2. Freeze the 8-type registry and stack manifest.
3. Run historical-rejection and new-stack-acceptance fixtures.
4. Run seven-type non-regression and laundering controls.
5. Run dual generation and an independent verifier that imports both packages but not the QR1 generator.

Any historical byte drift, non-additive registry delta, exact-type rejection, laundering acceptance, seven-type semantic mismatch, or VA2R/MB3 execution fails closed as `SUCCESS-B`.

## Deliverables and testing

QR1 delivers the required registry/charter/delta, stack manifest/runtime contract, historical rejection, exact acceptance, non-regression, laundering, registration-path coverage, cardinality preservation, dual-generation, verifier, tests, 9 stage gates, governance, SHA inventory, and review packet.

Directed tests cover package isolation, exact eight-type contract, exact slot/hypothesis/pairwise/competition path, historical rejection, laundering controls, seven-type non-regression, preservation counters, and claim ceiling. Historical HT1/HT2 tests remain green. Git remains unstaged and no commit/push/PR occurs.