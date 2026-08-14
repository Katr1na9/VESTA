# VESTA SDS.3-ES1 Explanation-Unit Revision Charter — Review Packet v0.1

Date: 2026-08-05  
Work order: `vesta-sds3-es1-explanation-unit-revision-charter-v0.1`  
System: VESTA

## Decision

`SUCCESS-A / PASS_READY_FOR_ES2_COMPILER`

ES1 freezes the schema, relation vocabulary, and outcome-blind competition-set protocol required for future explanation-unit candidates to express rivalry, co-tenability, or conditional rivalry directly in sealed bytes. It creates no explanation units, does not relabel the 11 U4 candidates, and does not execute or authorize ES2.

The CS2 diagnosis remains immutable: the pre-ES U4 domain has 11/11 `UNRESOLVED`, zero competition sets, zero independent candidates, and verdict `E_UNCLASSIFIABLE_FAIL_CLOSED`. POSTRI-EXEC remains the accepted narrow negative with SAT `11→11` and `CARD_SHRINK=false`.

## Entry validation

All 14 entry pins are `MATCH`: CS2 packet/governance/manifest/gate/verdict; CS1 packet/manifest/vocabulary; Q1 candidate charter; POSTRI-EXEC gate; post-RI stack manifest; science contract; U4 raw bytes; and the sealed CIM domain.

## Frozen charter objects

1. `explanation_unit_schema_charter.json`
   - Freezes 16 mandatory fields.
   - Freezes six slot kinds, four cardinality values, and five joint-truth semantics.
   - Requires non-empty sealed obligations, frozen scope boundary, sealed public-byte pointers, deterministic signature, and protocol identity/version.
   - Missing slot, cardinality, or joint-truth semantics is ES2-incomplete and fail-closed; silent `EXACTLY_ONE` or mutex defaults are forbidden.

2. `inter_candidate_relation_vocabulary.json`
   - Freezes `MUTUALLY_EXCLUSIVE`, `AT_MOST_ONE`, `EXACTLY_ONE`, `JOINTLY_SATISFIABLE`, `CONDITIONAL_RIVALRY`, `INDEPENDENT`, and `UNRESOLVED_SCHEMA_INCOMPLETE`.
   - `UNRESOLVED_SCHEMA_INCOMPLETE` is a pre-ES2 failure class, not a successful class after an ES2 seal.

3. `explanation_unit_competition_set_protocol.json`
   - Protocol: `VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1`.
   - Membership is a pure function of slot kind/identity, cardinality, joint-truth semantics, and frozen scope.
   - EXEC, SDS, applicability, SAT, CARD_SHRINK, authority, GT, evaluator oracles, and future-shrink foresight are forbidden inputs.
   - Empty competition sets and all-independent domains remain valid; hidden drops and singleton competition sets are forbidden.

4. `anti_retrofit_and_shrink_shopping_rules.json`
   - Forbids U4 relabeling, shrink-motivated mutex, batch-as-rivalry, pre-semantics authority, U4 ES-aware effect reuse, CS2-reason-to-witness conversion, and competitive-residue shopping.

5. `downstream_authorization_policy.json`
   - ES2 requires a new Owner work order.
   - After ES2, a new competition audit is mandatory.
   - Authority/Witness Charter is requestable only after a positive registered competition-set audit.
   - A zero-set result must park honestly or move to a multi-fact completeness track; authority must not be built to force shrink.
   - Any ES-aware confirmatory denominator must be post-freeze U5+; U4 reuse is forbidden.

6. `zero_materialization_honesty_rules.json`
   - Explanation units materialized: 0.
   - U4 candidates relabeled: 0.
   - Competition sets materialized: 0.
   - ES2 compiler executed: false.
   - Authority witness built: false.

## Validation

- TDD red: `1 passed, 5 failed` because the issuer module did not yet exist.
- TDD green: `6 passed`.
- CS1+CS2+ES1 regression: `26 passed`.
- Deterministic dual replay: `MATCH`.
- Independent auditor: `45/45 MATCH`; issuer, ES2, and SDS modules were not imported.
- Antipattern lint: `PASS`.
- Pin validation: `14/14 MATCH`.
- Claim immutability: CS2-E and POSTRI-EXEC narrow negative preserved.

## Claim ceiling and holds

ES1 does not claim that future natural candidates will compete, that authority exists, that CARD_SHRINK will occur, or that Certified STOP/C3/superiority is established. ES2, Authority/Witness, U5, R1.3, R3.0, C3, and superiority remain unauthorized. No commit, push, or PR was performed.

## Decision block

```text
WORK_ORDER: vesta-sds3-es1-explanation-unit-revision-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
CS2_PINNED: true
CS2_E_PRESERVED: true
EXEC_NARROW_NEGATIVE_PRESERVED: true
EXPLANATION_UNIT_SCHEMA_FROZEN: true
INTER_CANDIDATE_RELATION_VOCAB_FROZEN: true
COMPETITION_SET_PROTOCOL_FROZEN: true
ANTI_RETROFIT_EXPLICIT: true
OUTCOME_BLIND_EXPLICIT: true
EMPTY_COMPETITION_SET_HONESTY_EXPLICIT: true
N_EXPLANATION_UNITS_MATERIALIZED: 0
N_U4_CANDIDATES_RELABELED: 0
N_COMPETITION_SETS_MATERIALIZED: 0
ES2_COMPILER_EXECUTED: false
AUTHORITY_WITNESS_BUILT: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ES1_GATE: PASS_READY_FOR_ES2_COMPILER
ES2_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
UPLOAD: Reviewer #1 accept | request_revision | reject
REQUEST: Reviewer #1 accept | request_revision | reject
```

Reviewer #1: `accept | request_revision | reject`.
