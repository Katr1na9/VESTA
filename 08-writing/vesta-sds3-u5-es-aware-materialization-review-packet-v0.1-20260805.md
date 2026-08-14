## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u5_es_mat_v0.1

# VESTA SDS.3 U5 ES-aware Materialization — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_NATURAL_COMPETITION_AUDIT` with branch `U5_ES_NARROW_NEGATIVE_NO_COMPLETE_UNITS`. The frozen ES4 generator and ES2 compiler processed only the isolated U5 raw and its sealed pre-capture annotations. Missing ES declarations remained fail-closed; no fields were invented.

This is structural materialization only. It does not perform or authorize natural competition audit, Authority/Witness, SDS, SAT, CARD_SHRINK, or U6.

## Verification

- Pins: 29/29 MATCH.
- Independent verifier: MATCH (25/25).
- Dual deterministic replay: MATCH.
- TDD: red (missing issuer), then green (10 tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u5-es-aware-materialization-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ISO_U5_PINNED: true
DENOMINATOR_UNIT: SDS3U5-ESAWARE-CTRL-BLOCK-0001
STACK_ID: VESTA-ES-AWARE-STACK-v1
STACK_UNCHANGED: true
RAW_SHA256_MATCH: true
N_ES_AWARE_CANDIDATES: 0
N_COMPLETE_EXPLANATION_UNITS: 0
N_INCOMPLETE_FAIL_CLOSED: 4
N_INTER_UNIT_RELATIONS: 0
N_COMPETITION_SETS: 0
SILENT_DEFAULTS: 0
HIDDEN_CANDIDATE_DROPS: 0
HIDDEN_RELATION_DROPS: 0
HIDDEN_SET_DROPS: 0
FIELD_PROVENANCE_RECOMPUTE_MATCH: true
BRANCH_HINT: U5_ES_NARROW_NEGATIVE_NO_COMPLETE_UNITS
NATURAL_COMPETITION_AUDIT_PERFORMED: false
NATURAL_COMPETITION_AUDIT_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
SDS3_U5_ES_MAT_GATE: PASS_READY_FOR_NATURAL_COMPETITION_AUDIT
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
