## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u5_nca_v0.1

# VESTA SDS.3 U5 Natural Competition Audit - Review Packet

## Outcome

`SUCCESS-A / PASS_SEALED_NOT_EVALUABLE_NO_COMPLETE_UNITS`. The sealed U5 denominator is not evaluable for natural competition because it contains zero complete explanation units. All four inputs remain `MISSING_REQUIRED_FIELD / INCOMPLETE_FAIL_CLOSED`; no silent defaults, hidden complete units, hidden relations, hidden sets, rematerialization, or set invention were found.

This is a valid narrow negative and a seal-the-books audit. It does not establish either rivalry or non-rivalry among complete explanations and does not authorize Authority/Witness, SDS, SAT, CARD_SHRINK, U6, source-semantics revision, R1.3, R3.0, or superiority.

## Verification

- Entry pins: 18/18 MATCH.
- Independent auditor: MATCH (34/34).
- Dual deterministic replay: MATCH (`byte_exact=true`).
- TDD: red (`FileNotFoundError`, 0 tests), then green (10 tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u5-natural-competition-audit-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
U5_ES_MAT_PINNED: true
AUDIT_SUBJECT: SDS3U5-ESAWARE-CTRL-BLOCK-0001
AUDIT_DENOMINATOR_COMPLETE_UNITS: 0
N_INCOMPLETE_RECORDS_AUDITED: 4
N_NATURAL_COMPETITION_SETS: 0
HIDDEN_COMPLETE_UNIT_DROPS: 0
DOMAIN_VERDICT: NOT_EVALUABLE_NO_COMPLETE_UNITS
CAUSE_CODE: ZERO_COMPLETE_UNITS_DUE_TO_MISSING_REQUIRED_ES_FIELDS
REMATERIALIZATION_PERFORMED: false
AUTHORITY_WITNESS_CHARTER_REQUESTABLE: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
CARD_SHRINK_SCORED: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
SDS3_U5_NCA_GATE: PASS_SEALED_NOT_EVALUABLE_NO_COMPLETE_UNITS
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
