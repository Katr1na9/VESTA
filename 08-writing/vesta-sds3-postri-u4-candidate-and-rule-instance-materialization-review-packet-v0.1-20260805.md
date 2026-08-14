# VESTA SDS.3 POSTRI-CIM Review Packet v0.1

Date: 2026-08-05  
Decision requested: `accept | request_revision | reject`

## Material Passport

- Material ID: `VESTA-SDS3-POSTRI-CIM-v0.1`
- Type: deterministic experiment materialization and reproducibility record
- Verification status: `VERIFIED`
- Subject: `SDS3U4-POSTT0-CTRL-BLOCK-0001`
- Stack: `VESTA-POST-RI-STACK-v1`
- Scope: Layer A candidate/Γ/B schema materialization plus Layer B frozen-RI2 instance enumeration only

## Outcome

`SUCCESS-A / PASS_READY_FOR_QUALIFICATION_REVIEW`.

The isolated U4 denominator produced 11 deterministic public-event candidates, a non-null domain hash, four schema bindings in the frozen order C2/C1/C4/C3, and 33 legal C2/C1/C4 rule-instance records. Candidate and instance hidden drops are zero; C3 instances are zero. The 33 count is a derived enumeration result, not a preregistered target and not evidence of applicability or effect.

Governance was frozen before observing Layer A/B materialization outcomes:

- governance SHA-256: `6862b1f5af413e1dcbef4d5e9279cf51024379198df57dfdb0ba1957eea7d9d5`
- issuer SHA-256: `1efc02851204a5ce5547ca952a066617ed54114fa714b73d7f66e35f7aa59d5c`
- independent auditor SHA-256: `7f154044fc65781cd560f162b2a2ce0064e4f4296c4955681b3158e4b0d4deea`
- test SHA-256: `dc95b58c24c6b8e7f1c9d1f5b3b3cbdb42422ac965f1a2655c1da9f9413e7ff6`

## Entry and subject integrity

- Entry pins: 32/32 `MATCH` (including the Q2 heritage-only references).
- U4 raw: SHA `da9bb288914a91dd388da99a35a145f64b92cb98154a16be958e1cf232632104`, 2378 bytes, 11 events, independently recomputed `MATCH`.
- Domain hash: `30642515013b1483387f39bca02a65454f21869d4d5ea19b0c29f5f9572b348f`.
- Instance-manifest SHA: `b8db79b615d4ce4b19fc83a895553893ca9d507a9802a9d7c6261797f04c933c`.
- U4 raw bytes, block boundary, capture count, stack manifest, RI2 compiler/verifier, and SDS2 engine/verifier remain unchanged.

## Layer A

- `N_MATERIALIZED_CANDIDATES=11`; deterministic total order and all generated candidates registered.
- `HIDDEN_CANDIDATE_DROPS=0`; no outcome-conditioned filtering.
- Coverage mode is finite registered U4-derived heuristic, not reality-exhaustive.
- Γ evidence states are explicit. Coverage/retention are scope-limited; bounded completeness remains `NOT_AVAILABLE`; absence authority is not discharged.
- B consists only of four schema bindings. Every binding keeps `CHANNEL_APPLICABILITY_NOT_INSPECTED=true` and `RULE_NOT_FIRED=true`.

## Layer B

- The pinned RI2 file was not modified. The issuer calls its frozen `enumerate_instances` core with the sealed U4 domain hash/cardinality and the registered result class `POST_RI_CONFIRMATORY_INPUT_MATERIALIZATION`.
- `INSTANCE_ENUMERATION_COMPLETED=true`; 33/33 derived legal combinations emitted.
- `HIDDEN_INSTANCE_DROPS=0`; `N_C3_INSTANCES=0`; manifest hash present.
- Historical RI2 diagnostic instances were not copied or credited.

## Verification

- TDD: expected missing-issuer red, then green.
- Current plus Q2/RI2/POST-RI stack/U4/ISO-v0.2 regressions: 69 passed.
- Independent auditor/verifier: `MATCH`, 37/37, with issuer/RI2/SDS module imports all false.
- Dual replay: `MATCH`; 28 core files share digest `a63dda64c428e02f0c232819fcef3ec430a42e9fa02699452ef21ec6fa9ffcbc`.
- Antipattern lint and harness: PASS.

## Scientific ceiling and non-claims

`ISOLATED_AND_PINNED` does not imply a candidate domain, instances, applicability, exclusions, or CARD_SHRINK. Materialized candidates do not imply applicable rules; materialized instances do not imply fired rules or a natural effect. The primary endpoint remains `|SAT_after| < |SAT_before|`, which this work order did not evaluate.

No SDS engine, channel-applicability inspection, rule firing, SAT rescoring, CARD_SHRINK scoring, natural exclusion, C3 absence execution, U3 rehabilitation, historical CTRL promotion, stack/engine mutation, R1.3/R3.0 authorization, superiority claim, commit, push, or PR occurred.

## Decision block

```text
WORK_ORDER: vesta-sds3-postri-u4-candidate-and-rule-instance-materialization-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
DENOMINATOR_UNIT: SDS3U4-POSTT0-CTRL-BLOCK-0001
STACK_ID: VESTA-POST-RI-STACK-v1
N_MATERIALIZED_CANDIDATES: 11
DOMAIN_HASH_PRESENT: true
HIDDEN_CANDIDATE_DROPS: 0
N_MATERIALIZED_NATURAL_BINDINGS: 4
N_INSTANCES_MATERIALIZED: 33
INSTANCE_MANIFEST_HASH_PRESENT: true
HIDDEN_INSTANCE_DROPS: 0
N_C3_INSTANCES: 0
U4_RAW_BYTES_CHANGED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
RULES_FIRED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EXCLUSION_EVENTS: 0
SDS3_POSTRI_CIM_GATE: PASS_READY_FOR_QUALIFICATION_REVIEW
QUALIFICATION_REVIEW_REQUESTED: true
EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
UPLOAD: Reviewer #1 accept | request_revision | reject
REQUEST: Reviewer #1 accept | request_revision | reject
```
