# VESTA SDS.3-ES2 Explanation-Unit Compiler / Materialization — Review Packet v0.1

Date: 2026-08-05  
Work order: `vesta-sds3-es2-explanation-unit-compiler-materialization-v0.1`  
Diagnostic subject: `SDS3U4-POSTT0-CTRL-BLOCK-0001`

## Decision

`SUCCESS-A / PASS_DIAGNOSTIC_INCOMPLETE_NO_DEFAULTS`

The deterministic ES2 compiler and independent verifier are complete. All 11 sealed U4 legacy candidates are accounted for and adjudicated `INCOMPLETE_FAIL_CLOSED`. No explanation unit, inter-unit relation, or competition set is emitted because the legacy records do not declare the ES1-required explanation-unit and rivalry semantics. The compiler uses no silent defaults and does not retrofit U4.

This is a successful fail-closed toolchain result, not a compiler failure and not evidence that natural competition sets exist. U4 remains a diagnostic fixture and is not a confirmatory denominator for an ES-aware stack.

## Entry pins

All 20 entry pins are `MATCH`: the complete ES1 charter stack; sealed CIM domain, obligation registry, and manifest; CS2 gate; POSTRI-EXEC gate; U4 raw bytes; post-RI stack manifest; and science contract.

The diagnostic identity remains:

```text
natural_scope_id = VESTA-NATURAL-SCOPE-POSTRI-U4-BLOCK-0001-v1
domain_hash = 30642515013b1483387f39bca02a65454f21869d4d5ea19b0c29f5f9572b348f
legacy_protocol_id = VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1
N_LEGACY_CANDIDATES = 11
```

## Compiler result

| Adjudication/output | Count |
|---|---:|
| Legacy candidates accounted | 11 |
| `COMPLETE_UNIT` | 0 |
| `INCOMPLETE_FAIL_CLOSED` | 11 |
| `REJECTED_INVALID` | 0 |
| Explanation units | 0 |
| Inter-unit relations | 0 |
| Competition sets | 0 |
| Hidden drops | 0 |
| U4 candidates relabeled | 0 |

Under the strict ES1 output-field contract, every legacy candidate lacks 13 required fields: `explanation_unit_id`, `slot_kind`, `slot_identity`, `role_identity`, `object_identity`, `causal_or_temporal_position`, `cardinality_constraint`, `joint_truth_semantics`, `relation_targets`, `scope_boundary`, `source_pointers`, `generation_protocol_id`, and `generation_protocol_version`.

The conclusion is robust to benign bookkeeping aliases: even if legacy `candidate_source_pointers`, `candidate_generation_protocol_*`, and domain/candidate scope metadata are treated as equivalent bookkeeping, nine required declarations remain absent, including all slot/cardinality/joint-truth semantics. Therefore the zero-unit result is not caused solely by field naming.

No slot kind, slot identity, `EXACTLY_ONE`, `AT_MOST_ONE`, mutex, role/object rivalry, or relation target was inferred from event ordinals, candidate IDs, shared generation batch, CS2 unresolved reasons, or desired shrink.

## Competition construction

Competition construction accepts only `COMPLETE_UNIT` rows and implements `VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1`. Membership uses sealed slot kind/identity, cardinality, joint-truth semantics, and scope. Singleton sets are forbidden; empty sets and all-independent domains are valid. With zero complete units, relations and sets are correctly empty.

## Independent verification

- Verifier: `38/38 MATCH`.
- Compiler module imported by verifier: false.
- ES1 issuer, SDS, and EXEC modules imported by verifier: false.
- Missing fields independently recomputed from sealed candidate bytes: MATCH.
- Source-pointer raw SHA verification: MATCH.
- Canonical-signature recomputation and relation/set legality: PASS (vacuously for zero complete units).
- Deterministic dual replay: MATCH.
- TDD red: `1 passed, 5 failed` because the compiler did not yet exist.
- TDD green: `6 passed`.
- CS1+CS2+ES1+ES2 regression: `32 passed`.

## Immutable claims and ceilings

CS2 remains `E_UNCLASSIFIABLE_FAIL_CLOSED` with 11/11 unresolved candidates. POSTRI-EXEC remains SAT `11→11`, `CARD_SHRINK=false`, and the accepted narrow natural negative. Neither result is rewritten.

No authority/witness object, SDS execution, applicability inspection, SAT rescoring, CARD_SHRINK scoring, U5 capture, confirmatory effect on U4, stack mutation, commit, push, or PR occurred.

`COMPETITION_REAUDIT_REQUESTABLE=false` for this gate. The next hint is limited to revising upstream candidate generation so it explicitly emits ES1 fields, or designing a new ES-aware capture protocol before U5. This result does not authorize either action.

## Decision block

```text
WORK_ORDER: vesta-sds3-es2-explanation-unit-compiler-materialization-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ES1_PINNED: true
DIAGNOSTIC_SUBJECT: SDS3U4-POSTT0-CTRL-BLOCK-0001
DIAGNOSTIC_NOT_CONFIRMATORY: true
DOMAIN_HASH_UNCHANGED: true
N_LEGACY_CANDIDATES_ACCOUNTED: 11
N_EXPLANATION_UNITS: 0
N_INCOMPLETE_FAIL_CLOSED: 11
N_INTER_UNIT_RELATIONS: 0
N_COMPETITION_SETS: 0
HIDDEN_DROPS: 0
U4_CANDIDATES_RELABELED: 0
SILENT_DEFAULTS_USED: false
CS2_E_PRESERVED: true
EXEC_NARROW_NEGATIVE_PRESERVED: true
SDS3_ES2_GATE: PASS_DIAGNOSTIC_INCOMPLETE_NO_DEFAULTS
COMPETITION_REAUDIT_REQUESTABLE: false
AUTHORITY_WITNESS_CHARTER_REQUESTABLE: false
MULTI_FACT_COMPLETENESS_TRACK_REQUESTABLE: false
AUTHORITY_WITNESS_BUILT: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
COMPETITION_REAUDIT_AUTHORIZED_BY_THIS_RESULT: false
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
