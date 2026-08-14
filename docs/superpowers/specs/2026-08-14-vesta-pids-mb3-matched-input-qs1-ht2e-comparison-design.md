# VESTA-PIDS MB3 Matched-Input QS1+HT2E Comparison Design

## Decision and scope

MB3 uses a new, isolated comparison adapter. It consumes the byte-identical historical MB2 Arm N output and the sealed VA2R `activation_run_a.json`, projects the VA2R resolved outputs into the frozen MB1R arm ABI, seals both arms before score visibility, and invokes the frozen NB1 paired evaluator exactly once.

MB3 is descriptive only. It does not rerun detection or reconstruction, expand a POI radius, change QS1/QR1/HT2E, tune from GT/fate/scores, replace VA2R with VA1 or direct-dependency output, rewrite historical artifacts, zero-impute undefined edge metrics, or authorize superiority.

## Inputs and immutable identities

Before Phase 0, the adapter validates every work-order pin. In particular:

- MB2 `arm_n_output.json` must be byte-identical to SHA-256 `f87686064820dffd479cb8653cbfd3640dfba364ac0e6e3195db62d3527da44c`;
- VA2R `activation_run_a.json` must match SHA-256 `b4288b790612830ba0c0ae544f8c061bb23175a8053caadb17c3c9455bcd1bf2`;
- the VA2R gate, review packet, QS1, QR1, MB2, MB1R, MU1, MU1R, NB1, and transitive work-order pins must match;
- the comparison unit must remain `NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01` over `graph_6`, `graph_11`, `graph_12`, and `graph_13`;
- both arms must use MU1R binding SHA-256 `81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174`.

Arm N has one allowed source: the pinned MB2 `arm_n_output.json`. No MB1R reconstruction fallback is attempted. A missing, changed, or ineligible source closes MB3 as `SUCCESS-B`.

Arm V has one allowed source: the pinned VA2R activation. It must retain:

```text
question_type = PROVENANCE_AWARE_ROUTE_SURFACE
mechanism_version_id = VESTA_QS1_QUESTION_SURFACE_v0.1
activation_stack_id = VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1
historical_ht2_v01_activation = false
natural_path_direct_dependency_only = false
participation = 4 slots / 12 hypotheses / 13 pairwise /
                4 competition sets / 4 resolutions / 4 final outputs
```

## Phase 0 and outcome blindness

Phase 0 is a separate command and must finish before any MB3 arm materialization, join, GT loading, or evaluator output exists. It writes and seals:

- `va2r_mb2_mu1_preservation.json`;
- `arm_source_decision.json`;
- `arm_identity_contract.json`;
- `anti_tuning_anti_gt_fence.json`;
- `outcome_blind_attestation.json`;
- `phase0_freeze_manifest.json` and entry-pin validation.

Phase 0 records that the MB2 Arm N source is exclusive, the VA2R Arm V source is exclusive, evaluator invocations are zero, reasoning GT reads are zero, score/fate tuning reads are zero, and the historical MB2 table is reference-only. It fails closed if an MB3 score artifact already exists.

## Arm N materialization

The adapter copies the pinned MB2 Arm N bytes without JSON reserialization. It verifies the copied file hash, embedded arm seal, four-partition scope, mechanism lineage, unit ID, binding SHA, and sealed status. It records `mechanism_reexecuted=false` and `detection_rerun=false`.

Because the exact MB2 bytes are the scientific source, the adapter never regenerates or repairs Arm N. Any mismatch produces `BLOCKED_WRONG_ARM_SOURCES` and prevents evaluator execution.

## Arm V projection and frozen ABI

For each VA2R partition, the adapter locates exactly one hypothesis whose ID equals the sealed `resolved_hypothesis_id`. It verifies that:

1. the resolved hypothesis and the sealed final projection both retain the exact QS1 question type;
2. the hypothesis contains exactly one resolved ordered trace step;
3. the step event matches `canonical_event_uuid` in the sealed projection;
4. the step subject/object index identities map, through the pinned MU1R binding, to the sealed projection's source/focal canonical UUIDs;
5. the resulting source/focal UUIDs belong to the sealed QS1 declaration surface;
6. the resolved hypothesis ID, partition, projection stage, stack identity, mechanism identity, and participation census all match VA2R.

The frozen arm ABI contains one final resolved path projection per partition:

```text
selected_subgraph.nodes = [source_canonical_entity_uuid,
                           focal_canonical_entity_uuid]
selected_subgraph.edges = [{event_uuid, source_uuid, target_uuid,
                            event_type, timestamp_nanos}]
```

The edge fields are copied from the resolved VA2R step and its sealed evidence index; no graph expansion or candidate rerun occurs. The remaining partition metadata is a deterministic projection of the sealed VA2R objects. The arm is sealed with the frozen MB1R `seal_arm` authority and the ABI-safe MU1R binding metadata, using the same validation convention as MB2. `TRACK_O` remains the frozen evaluator ABI label; source and identity attestations explicitly state `VA2R_CONSUMED` and never relabel the scientific mechanism as historical Track O, `CAUSAL_ROUTE`, `OTHER_DECLARED`, VA1, or direct dependency.

## Dual generation and pre-evaluator seal

Before evaluation, the adapter materializes Arm V twice from the same pinned inputs into two temporary targets and requires byte-identical canonical output and equal arm seals. It also verifies the copied Arm N bytes twice. Only the first validated Arm V artifact becomes the live arm.

`pre_evaluator_arm_seal_report.json` records both file hashes, embedded seals, source hashes, binding hashes, dual-generation equality, and the absence of evaluator/GT score artifacts at seal time. Any mismatch closes `SUCCESS-B` without loading GT.

## Single frozen evaluator invocation

The evaluation command refuses to run if a paired table, evaluator payload, or invocation ledger already exists. After validating the pre-evaluator seal report, it:

1. calls the byte-immutable MB1R `join_sealed_arms` authority;
2. loads the frozen NB1 node truth and sealed empty edge-truth surface using the MB2 contract;
3. calls `evaluate_paired_arms` exactly once;
4. writes the frozen payload and descriptive paired table;
5. atomically records `N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS=1`.

Undefined edge precision/recall remains JSON `null` with `UNDEFINED_EMPTY_TRUTH` and `zero_imputed=false`. The evaluator cannot be re-entered after the invocation ledger or result artifacts exist.

## Historical reference and effect separation

The adapter copies only the already frozen MB2 node/edge metrics into `mb2_historical_va1_reference_table.json`. Historical VA1 is not a live third arm and is not reevaluated. The effect class is fixed to:

```text
SHARED_MU1_AND_MU1R_FIXED_RESIDUAL_QS1_HT2E_FULL_DOWNSTREAM_ARCHITECTURE_DIFFERENCE_DESCRIPTIVE_ONLY
```

No delta is used for tuning or transformed into a superiority claim.

## Independent verification

The independent verifier does not import the MB3 generator and does not call the frozen paired evaluator. It independently:

- revalidates all source and delivery hashes;
- reconstructs the four VA2R projection identities from sealed hypotheses and MU1R binding;
- validates both arm seals and the pre-evaluator chronology;
- recomputes node and event identity sets and precision/recall with an independent local implementation;
- confirms empty edge truth yields null metrics rather than zeros;
- confirms the stored evaluator payload equals the independent arithmetic result;
- checks the single invocation ledger, all anti-tuning counters, preservation attestations, claim ceilings, and stage gates.

The verifier therefore supplies an independent third check without becoming a second frozen-evaluator invocation.

## Failure behavior

MB3 closes as `SUCCESS-B` before evaluation for any pin, arm source, binding, identity, participation, projection-lineage, dual-generation, or pre-seal mismatch. It closes as `SUCCESS-B` after evaluation if the frozen invocation cannot be independently replayed or if any zero-imputation, multiple invocation, GT/fate/score tuning, historical mutation, or forbidden fallback is detected.

No source, rule, projection, candidate, POI radius, evaluator, or metric is altered to rescue a failed result.

## Implementation and verification artifacts

The implementation adds MB3-specific generator/finalizer, independent verifier, and directed tests. The result directory contains Phase 0 artifacts, source and identity attestations, both sealed arms, the pre-evaluator seal report, frozen evaluator payload, paired table, historical reference table, effect ledger, counters, stage gates, test report, review packet, delivery inventory, and SHA-256 inventory.

Directed tests cover pin failure, exclusive Arm N sourcing, exact QS1/HT2E identity, VA1/direct-dependency/identity-laundering rejection, projection lineage, participation mismatch, dual-generation determinism, pre-seal chronology, one-shot evaluator enforcement, null edge metrics, independent metric replay, preservation, and no-superiority fences. Focused MB1R, MB2, VA2R, QS1, and QR1 regressions must remain green.

No file is staged, committed, pushed, or submitted as a PR.

## Claim ceiling

On `SUCCESS-A`, MB3 may state only that, under frozen MU1 evidence and MU1R identity, one GT-blind paired NB1 comparison between sealed ORTHRUS DEPIMPACT and sealed VA2R QS1+HT2E full-architecture output was executed and reported descriptively. Frozen MB2/VA1 scores may appear only as historical reference.

MB3 cannot claim product or universal superiority, that QS1 “fixed MB2,” authorization to retune or chase GT, validity changes to MB2/VA1/VA2R history, or meaningful zero-valued edge metrics where the frozen truth is empty.
