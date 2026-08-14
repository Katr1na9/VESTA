## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_post_ri_pre_u4_freeze_reaffirmation_v0.1

# VESTA SDS.3 Post-RI Pre-U4 Freeze Reaffirmation — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_U4_PROTOCOL_FREEZE_AFTER_T0`. The sealed `VESTA-POST-RI-STACK-v1` content remains byte-identical. A new authoritative declaration time `T0=2026-08-04T23:25:54.9824079+08:00` applies only to future captures and requires `T0 < T1(U4 protocol freeze) < T2(U4 capture) < T3(U4 raw seal)`.

This result does not rehabilitate U3. `SDS3U3-POSTRI-CTRL-BLOCK-0001` remains `ACQUIRED_CLEAN / ISOLATION_REJECTED_TIMELINE`, with `POST_RI_CONFIRMATORY_CREDIT=false`; it cannot be reused, recut, renamed, or reregistered as U4. The historical PSF `frozen_at=2026-08-04T23:00:00+08:00` and ISO rejection remain unchanged.

No U4 protocol freeze or capture, candidates, rule instances, SDS, channel applicability inspection, SAT rescoring, or CARD_SHRINK scoring occurred. This result is ready only to request a separate U4 protocol-freeze authorization after T0.

## Verification

- Hard pins: 16/16 MATCH.
- ISO rejection: preserved (`SUCCESS-B / ISOLATION_REJECTED / N=0`).
- Independent auditor: MATCH (36/36).
- Dual deterministic replay: MATCH.
- TDD: red (missing issuer), then green (10 tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-post-ri-pre-u4-freeze-reaffirmation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ISO_POSTRI_PINNED: true
ISO_REJECTION_PRESERVED: true
STACK_ID: VESTA-POST-RI-STACK-v1
STACK_MANIFEST_HASH_UNCHANGED: true
STACK_CONTENT_CHANGED: false
AUTHORITATIVE_FREEZE_DECLARATION_TIME_PRESENT: true
T0: 2026-08-04T23:25:54.9824079+08:00
U4_PROTOCOL_FREEZE_MUST_BE_AFTER_T0: true
U4_CAPTURE_MUST_BE_AFTER_PROTOCOL_FREEZE: true
U3_CONFIRMATORY_REHABILITATION_FORBIDDEN: true
U3_RAW_REUSE_FOR_U4_FORBIDDEN: true
U3_POST_RI_CONFIRMATORY_CREDIT: false
U4_CAPTURE_PERFORMED: false
U4_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
CARD_SHRINK_SCORED: false
SDS3_PRE_U4_REAFFIRM_GATE: PASS_READY_FOR_U4_PROTOCOL_FREEZE_AFTER_T0
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Non-claims

The declaration is not U4 authorization, not U3 rehabilitation, not a rewrite of the old PSF time, and not evidence of natural CARD_SHRINK, R1.3, R3.0, C3, or superiority.
