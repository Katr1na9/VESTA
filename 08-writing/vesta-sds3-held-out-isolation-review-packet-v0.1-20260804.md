# VESTA SDS.3 Held-Out Isolation — Review Packet v0.1

## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_isolation_v0.1

## 1. Decision summary

```text
WORK_ORDER: vesta-sds3-held-out-isolation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-B
SDS3_ISOLATION_GATE: ISOLATION_INCOMPLETE
CONFIRMATORY_SET_STATUS: PLACEHOLDER_REQUIRES_ISOLATION_PROOF
N_CONFIRMATORY_UNITS_REGISTERED: 0
N_ELIGIBLE: 0
```

The isolation protocol is complete and independently replayable, but no eligible pre-isolated natural denominator exists in the currently pinned repository universe. The implementation therefore keeps the confirmatory register empty and does not relabel the placeholder as `ISOLATED_AND_PINNED`.

## 2. Entry validation and immutable contracts

| Check | Result |
|---|---:|
| SDS.3 Charter direct pins | 14/14 MATCH |
| SDS.3 Charter nested accepted-stack pins | 146/146 MATCH |
| Identity-only source pins | 5/5 MATCH |
| Total independently recomputed | 165/165 MATCH |
| Selection rule | `SDS3C-OUTCOME-BLIND-HELDOUT-v1`, unchanged |
| Primary endpoint | `CARD_SHRINK`, unchanged |
| SDS.3 Charter / SDS.2 mechanism | unchanged |

The science contract remains pinned at SHA-256 `6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4` through the accepted nested stack.

## 3. Identity-only universe census

The frozen identity source contains 13 natural blocks. The isolation code reads only hash-pinned identity, source-object reference, declared content hash, lineage, and block-independence fields. It does not read the underlying raw objects.

| Identity adjudication | Count |
|---|---:|
| Candidate natural blocks audited | 13 |
| Diagnostic-39 card-identity overlap | 8 |
| P3 development-lineage overlap | 12 |
| Phase-1 historical block | 1 |
| Eligible held-out cards | 0 |
| Confirmatory units registered | 0 |

Primary reason-code accounting is mutually exclusive:

- 8 × `INELIGIBLE_DIAGNOSTIC_39_OVERLAP`;
- 5 × `INELIGIBLE_NO_PREISOLATION_PROOF`.

The development-lineage report separately records the overlapping P3/Phase-1 relationships. All 13 candidates appear exactly once in `isolation_candidate_census.jsonl`; hidden drops are zero. That audit table is not a confirmatory register and carries no natural-effect credit.

## 4. Why SUCCESS-A was not issued

`SUCCESS-A` requires a non-empty confirmatory register and at least one eligible natural card. The available identities fail that conjunction:

- the eight R2A1/R2.3 diagnostic card identities cannot be reused;
- twelve blocks have P3 development lineage;
- the remaining `C05-darpa-e3-cadets` object is a Phase-1 historical R02 block;
- no card×scope unit had a hash-pinned independence proof before this isolation;
- no outcome-blind candidate domain was previously frozen for a new held-out scope.

Creating new scopes after seeing the historical development lineage would not satisfy the frozen pre-isolation contract. The package therefore uses the work order's permitted `SUCCESS-B` path instead of fabricating a non-empty register.

## 5. Blindfold and non-pooling audit

Allowed selection inputs are limited to five identity registries. Machine lint confirms that the selection path does not touch evaluator-only, ground-truth, node-evaluation, SAT-before/after, shrink-adjudication, channel-evaluation, or fixture-evaluation surfaces.

```text
SDS_ENGINE_RUN_ON_NATURAL = false
CHANNEL_APPLICABILITY_INSPECTED = false
NATURAL_OBSERVATIONS_EXECUTED = false
SAT_SETS_RESCORED = false
CARD_SHRINK_SCORED = false
L0_L5_EFFECTS_CLAIMED = false
```

The sample unit remains a natural card. Query-equivalent pairs are not independent samples, diagnostic and confirmatory units are not pooled, and card×scope was not used because no pre-existing scope-independence proof was available.

## 6. Verification

| Verification | Result |
|---|---:|
| TDD red | expected `FileNotFoundError` before generator existed |
| Isolation tests | 10/10 PASS |
| Accepted-stack regressions | 38/38 PASS |
| Total tests | 48/48 PASS |
| Independent auditor | MATCH, 24/24 checks |
| Issuer imported by auditor | false |
| Dual replay | MATCH |
| Confirmatory register size | 0 bytes |
| Candidate identity census | 13 rows |

## 7. Claim ceiling and next gate

```text
C2 mechanism + confirmatory charter COMPLETE
C2 held-out natural validation NOT STARTED
Gate 4 confirmatory entry: still waiting for an independent natural denominator
```

This package does not establish L0–L5 effects, natural channel applicability, exclusion, pair/card shrink, unique candidate, Certified STOP, R1.3 readiness, R3 readiness, or superiority. `SDS3-EXEC` remains unauthorized. A future attempt requires genuinely new or demonstrably pre-isolated natural cards, followed by a new isolation review; it cannot reuse the audited development objects under new names.

## 8. Reviewer decision block

```text
WORK_ORDER: vesta-sds3-held-out-isolation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-B
SDS3_CHARTER_PINNED: true
CONFIRMATORY_SET_STATUS: PLACEHOLDER_REQUIRES_ISOLATION_PROOF
N_CONFIRMATORY_UNITS_REGISTERED: 0
N_ELIGIBLE: 0
N_INELIGIBLE: 13
DIAGNOSTIC_39_OVERLAP_ELIGIBLE: 0
SDS_ENGINE_RUN_ON_NATURAL: false
CHANNEL_APPLICABILITY_INSPECTED: false
NATURAL_OBSERVATIONS_EXECUTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ISOLATION_GATE: ISOLATION_INCOMPLETE
SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SDS3_CHARTER_UNCHANGED: true
SDS2_MECHANISM_UNCHANGED: true
R23_H_B_UNCHANGED: true
R21_FAIL_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

Git: no commit, no push, no PR.
