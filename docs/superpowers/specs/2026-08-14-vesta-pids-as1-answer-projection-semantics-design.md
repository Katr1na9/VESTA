# VESTA-PIDS-AS1 Prospective Answer and Projection Semantics Design

Date: 2026-08-14  
Work order: `vesta-pids-as1-prospective-tracehypothesis-answer-and-projection-semantics-design-freeze-v0.1`

## Scope and immutable scientific state

AS1 freezes one new prospective, GT-blind TraceHypothesis answer object and matching final-projection ABI. It does not mutate or reinterpret VA2R, MB3, QS1, or VD3; run VA3, MB4, an evaluator, or matched-input scoring; change POI/declaration scope; rewrite HT2E competition; or authorize superiority or a historical fix.

The accepted motivation is the sealed VD3 diagnosis: the QS1 declaration, hypothesis, resolution, competition-winner, and projection node sets all contained the same six source/focal UUIDs. AS1 may use that bottleneck classification as motivation, but may not use VD3 GT overlay, IS1 fate, or MB3 scores as answer-admission or family-selection labels.

The frozen interpretation of `broader` is semantic and structural: the six unique entity UUIDs may remain unchanged if the new answer object adds independently replayable, answer-bearing typed event relations and participant roles. Merely renaming fields or attaching metadata is not broader.

## Design space and selection

Exactly three answer-semantics families are registered before materialization:

1. `FAMILY_VA2R_SOURCE_PLUS_FOCAL_ROUTE_ENDPOINTS` is the historical contrast. Its answer meaning is a single selected route event represented by source/focal endpoints; it is not re-frozen as a new mechanism.
2. `FAMILY_ROUTE_INTERNAL_PROVENANCE_PARTICIPANTS` represents one selected route event with explicit participant roles. It is deterministic and GT-blind, but on the sealed QS1 surface it adds no mediator and remains too close to the historical single-edge answer.
3. `FAMILY_TYPED_MULTI_NODE_RECONSTRUCTION_EXPLANATION` bundles every eligible sealed QS1 provenance record in one slot into a typed, ordered reconstruction explanation. It is selected because its relations are answer-bearing rather than residual evidence or projection metadata.

The selection rubric is frozen before any optional GT characterization:

- S1: explicit reconstruction meaning rather than residual node aggregation;
- S2: deterministic membership from sealed QS1 evidence only;
- S3: a strict extension of the VA2R endpoint answer by unique nodes and/or answer-bearing typed roles and relations;
- S4: partition, detector-seed, event, time, graph, and visibility provenance retained;
- S5: no competition rewrite required;
- S6: replayable construction and an explicit projection ABI.

The selected mechanism version is:

```text
VESTA_AS1_ANSWER_SEMANTICS_v0.1
```

## Answer object

Each sealed QS1 slot produces at most one `TypedMultiNodeReconstructionExplanation` with these semantic components:

```text
mechanism_version_id
question_type
partition
slot_id
answer_object_type
participants[]
ordered_relations[]
scope_and_lineage
canonical_answer_sha256
```

`participants[]` contains the slot source as `PROVENANCE_SOURCE` and `ENTRY`, and the focal entity as `RECONSTRUCTION_TARGET` and `IMPACT`. Each participant retains its canonical entity UUID and sealed index identity.

Every member of `ordered_relations[]` is an answer-bearing provenance relation, not a supporting annotation. It carries the event UUID and type, direction, timestamp, subject/source identity, object/focal identity, graph SHA-256, time window, and witness reference.

`scope_and_lineage` binds the explanation to its partition, slot, detector seed, QS1 mechanism version, visibility contract, and canonical input identities.

## Membership predicate and canonicalization

For a QS1 slot row, a provenance record is included if and only if all of the following hold:

- its event UUID is in both the sealed declaration and support event sets;
- its source and focal UUIDs match the row identities and belong to both sealed declaration and support node sets;
- its partition, slot, detector seed, graph SHA, time window, timestamp, event type, and visibility lineage are present and internally consistent;
- it comes from the sealed QS1 `provenance_records` array rather than GT, evaluator, fate, score, or an expanded graph query.

Eligible relations are sorted by `(timestamp_nanos, event_uuid, graph_sha256)`. Participants and all set-valued fields use deterministic canonical ordering. Canonical JSON is hashed only after full semantic payload construction. Missing, conflicting, out-of-scope, or unpinned identities fail closed; they are never silently dropped.

The sealed QS1 expectation is four answer objects with relation counts `2/3/4/3` for `graph_6/11/12/13`, totaling 12 answer-bearing events over six unique entity UUIDs.

## Broader-than-baseline metric

The comparison uses typed answer atoms, not raw field counts.

The baseline atom set contains partition-scoped source/focal entity-role bindings derived from the sealed VA2R endpoint answer. The AS1 atom set contains those same entity-role bindings plus one typed `PROVENANCE_RELATION` answer atom for every eligible sealed QS1 event. Each relation atom is identified by partition, event UUID, event type, direction, subject UUID, object UUID, and semantic role.

AS1 passes the structural gate only if:

```text
AS1_TYPED_ANSWER_ATOMS proper-superset-of VA2R_ENDPOINT_ANSWER_ATOMS
```

Expected descriptive counts are six unique entity UUIDs, 12 answer-bearing event UUIDs, and 12 typed provenance-relation instances. The strict extension is caused by answer-bearing relations with sealed identities, not by label multiplication.

## Cardinality and projection ABI

Query-scoped `AT_MOST_ONE` remains unchanged. It means zero or one primary bundled reconstruction explanation may be emitted for a frozen slot; it does not deny that multiple events or paths may co-occur in reality.

The prospective final projection emits the complete `TypedMultiNodeReconstructionExplanation`, including participants, ordered relations, scope, lineage, and canonical answer hash. A digest-only or endpoint-only projection is invalid because it would discard the answer-bearing semantics. The projection stage is identified as `AS1_DESIGN_MATERIALIZATION`; it is not presented as a historical VA2R runtime output.

AS1 does not need full HT2E competition: each slot's explanation is a deterministic bundle of every eligible sealed relation. Running or retuning competition would add no definition authority and is out of scope.

## Processing and isolation

The pipeline has four ordered stages:

1. **Phase 0 freeze.** Validate direct and transitive pins and seal preservation, motivation, anti-GT-label, design-space, and outcome-blind attestations before selection or materialization.
2. **GT-blind selection.** Freeze the three family specifications, S1-S6 rubric, rubric-only decision, selected family, mechanism charter, membership predicate, projection ABI, and unchanged-cardinality authority.
3. **Dual materialization.** Generator A and Generator B independently construct the four answer objects and core census artifacts from the same sealed QS1 tables. Core bytes must match.
4. **Independent verification.** A verifier that does not import the generator performs a third reconstruction of membership, canonical order, counts, hashes, projection completeness, and the strict atom-set extension.

Optional GT characterization is omitted for AS1, recorded as `GT_CHARACTERIZATION_OMITTED=true`. No post-seal overlay is needed to establish the design result.

## Fail-closed behavior

AS1 closes as `SUCCESS-B` without rule changes if any direct or transitive pin mismatches; Phase 0 occurs late; GT, fate, scores, or evaluator data enter selection or construction; the family count or identities drift; relation counts differ from the sealed QS1 records; an identity, scope, graph SHA, or lineage check fails; the projection omits answer-bearing relations; dual generation differs; the independent verifier cannot reproduce the result; the typed atom set is not a strict superset; a preserved historical byte changes; or any evaluator, VA3, MB4, matched comparison, or full competition execution occurs.

No failure permits post-hoc predicate widening, candidate replacement, POI expansion, silent fallback, or historical byte repair.

## Tests and audit artifacts

The test matrix covers:

- direct/transitive pin validation and historical pre/post preservation;
- Phase 0 ordering and anti-GT/fate/score fences;
- exactly three registered families and rubric-only selection;
- exact membership, canonical relation ordering, and `2/3/4/3` counts;
- full-payload projection and unchanged `AT_MOST_ONE`;
- strict typed-atom proper-superset evaluation;
- byte-identical dual generation;
- verifier non-import of the generator and independent third reconstruction;
- zero evaluator, VA3, MB4, HT2E competition, detection rerun, POI expansion, and historical mutation counters;
- claim-ceiling and no-superiority assertions.

Required result artifacts include the Phase 0 files named in the work order; candidate family, rubric, decision, charter, predicate, ABI, cardinality, mechanism ID, per-partition and aggregate census, and VA2R delta files; plus `phase0_freeze_manifest.json`, `candidate_selection_audit.json`, `dual_generation_report.json`, `independent_verifier_report.json`, `historical_byte_preservation_closeout.json`, `runtime_counter_report.json`, `stage_gate_report.json`, `test_report.json`, `claim_ceiling_register.json`, `delivery_inventory.json`, `sha256sums.json`, the gate decision, governance file, and review packet.

## Claim ceiling and Git

On `SUCCESS-A`, AS1 may claim only that one new prospective TraceHypothesis answer and projection semantics version was frozen GT-blind from sealed QS1 evidence and explicit reconstruction meaning, and that its answer-bearing typed relation set is structurally broader than the sealed VA2R source/focal endpoint answer. Historical VA2R, MB3, QS1, and VD3 remain untouched. A separate VA3/MB4 work order may then be requested.

AS1 does not claim historical repair, improved GT coverage, an MB3 reversal, competition improvement, superiority, or a product win.

No files are staged, committed, pushed, or submitted in a pull request.
