## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_ri2_v0.1

# VESTA SDS.3-RI2 Natural Rule-Instance Compiler — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_POST_RI_STACK_FREEZE`. The frozen `VESTA-I-CTRL-v1` protocol compiled the diagnostic Q2 inputs into 33 deterministic mechanism instances: 11 each for C2, C1, and C4. The complete pre-registered legal combination set was emitted; hidden drops and C3 instances are both zero.

This is mechanism validation only. Every row is `MECHANISM_DIAGNOSTIC`, carries `confirmatory_claim=false`, and retains `APPLICABILITY_NOT_INSPECTED=true` and `RULE_NOT_FIRED=true`. No SDS, applicability, SAT, CARD_SHRINK, exclusion event, or Certified STOP evaluation occurred.

`SDS3U2-CTRL-BLOCK-0001` remains `CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK / PASS_NO_CARD_SHRINK` and cannot be used as a post-RI confirmatory denominator. RI2 does not authorize U3, R1.3, R3.0, superiority, or natural-effect claims.

## Verification

- Pins: 21/21 MATCH.
- Independent verifier: MATCH (39/39); compiler module imported=false.
- Dual deterministic replay: MATCH.
- TDD: red (missing compiler) then green (13 tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-ri2-natural-rule-instance-compiler-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
RI1_PINNED: true
I_CTRL_CHARTER_ID: VESTA-I-CTRL-v1
N_INSTANCES_MATERIALIZED: 33
INSTANCE_ENUMERATION_COMPLETED: true
INSTANCE_MANIFEST_HASH_PRESENT: true
HIDDEN_INSTANCE_DROPS: 0
N_C3_INSTANCES: 0
EFFECT_EVALUATION: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
RESULT_CLASS: MECHANISM_DIAGNOSTIC
HISTORICAL_CTRL_STATUS: CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK
HISTORICAL_CTRL_POST_RI_CONFIRMATORY_CLAIM: false
REEXEC_NARROW_NEGATIVE_PRESERVED: true
SDS_ENGINE_TUNED: false
SDS3_RI2_GATE: PASS_READY_FOR_POST_RI_STACK_FREEZE
U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
