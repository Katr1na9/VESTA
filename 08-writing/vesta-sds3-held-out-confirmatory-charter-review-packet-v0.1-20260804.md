# VESTA SDS.3 Held-Out Confirmatory Charter — Review Packet v0.1

## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_charter_v0.1

## 1. Decision summary

```text
WORK_ORDER: vesta-sds3-held-out-confirmatory-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
SDS3_CHARTER_GATE: PASS_READY_FOR_SDS3_EXEC_ISOLATION
CONFIRMATORY_SET_STATUS: PLACEHOLDER_REQUIRES_ISOLATION_PROOF
N_CONFIRMATORY_UNITS_REGISTERED: 0
PRIMARY_ENDPOINT: CARD_SHRINK
```

This result freezes an outcome-blind confirmatory selection algorithm, the L0–L5 endpoint layers, A–E scenario adjudication, safety rules, non-pooling rules, and non-authorizing exit predicates. It does not isolate or execute a natural confirmatory set. The work order explicitly permits `SUCCESS-A` with the placeholder when G0–G4 pass; the corresponding gate therefore points only to a future isolation work order.

## 2. Entry pins and immutability

| Check | Result |
|---|---:|
| SDS.2 direct pins | 8/8 MATCH |
| SDS.2 nested accepted-stack pins | 138/138 MATCH |
| Total independently recomputed | 146/146 MATCH |
| SDS.2 mechanism | unchanged |
| SDS.1 charter | unchanged |
| R2.3 `H_B_SUPPORTED; 0/8 card shrink` | unchanged |
| R2.1 / R1.2 / P3.3 negatives | unchanged |

The UTF-8 science-contract path was resolved as `08-writing/研究考察报告v0.2.md`; its SHA-256 remains `6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4`.

## 3. Confirmatory denominator freeze

No demonstrably held-out natural universe is presently isolated without outcome-peeking risk. The charter therefore freezes:

- sample unit: natural card by default;
- finer unit: card×scope only with pre-isolated independence proof;
- universe source: a future Owner-authorized, hash-pinned isolation manifest created before channel firing or outcome inspection;
- selection: deterministic enumeration of every universe unit, with every row retained as `ELIGIBLE` or `INELIGIBLE` under a registered reason code;
- exclusions: the 39 R2.3 diagnostic pairs/card identities and all SDS.2 synthetic fixtures;
- forbidden selection inputs: channel firing, SAT outcomes, shrinkage, evaluator truth, and attack-class labels.

Because no such universe manifest exists yet, `confirmatory_unit_register.jsonl` is intentionally zero bytes. This is permitted only under `PLACEHOLDER_REQUIRES_ISOLATION_PROOF`; SDS.3-EXEC remains unauthorized.

## 4. Endpoint and reporting contract

| Layer | Endpoint | Role |
|---|---|---|
| L0 | `CHANNEL_APPLICABLE` | precondition/applicability only |
| L1 | `EXCLUSION_EVENT_VERIFIED` | independently verified audit chain to UNSAT |
| L2 | `PAIR_SHRINK` | pair-level SAT alternative removed |
| L3 | `CARD_SHRINK` | **primary endpoint**, same frozen card/scope |
| L4 | `UNIQUE_CANDIDATE` | secondary readiness diagnostic |
| L5 | `CERTIFIED_STOP_ELIGIBLE` | secondary adjudication with exhaustive-domain obligations |

Hard non-collapse rules are machine-pinned: `L0 != L3`, `L1 != L3`, `L2 != L3`, and `L4 != L5`. SDS.2 fixture PASS and diagnostic dry-debug are not natural confirmatory effects. Channel histograms must be reported separately in frozen order `C2/C1/C4/C3`; query/pair rows cannot be pooled as independent samples.

## 5. Scenario taxonomy and authority ceiling

- A: no channel applicable; R1.3/R3 stay closed.
- B: verified exclusion exists but card shrink is zero; STOP/planning stay closed.
- C: card shrink is positive; may request, but does not receive, an R1.3 work order.
- D: unique candidate exists; L5 must still be adjudicated and no automatic STOP follows.
- E: multiple actionable choices exist; may request, but does not receive, an R3.0 charter; C3 remains closed.

All readiness predicates are explicitly non-authorizing. Every execution, rescoring, superiority, catalog-v3, commit/push/PR, and downstream authorization bit is false.

## 6. Verification

| Verification | Result |
|---|---:|
| TDD red | expected `FileNotFoundError` before generator existed |
| SDS.3 charter tests | 10/10 PASS |
| Accepted-stack regressions | 28/28 PASS |
| Total tests | 38/38 PASS |
| Independent auditor | MATCH, 19/19 checks |
| Issuer imported by auditor | false |
| Dual replay | MATCH |
| Natural observations executed | false |
| SAT sets rescored | false |
| Card shrink scored | false |

## 7. Scientific status and non-claims

```text
C2 mechanism chain COMPLETE
C2 natural confirmatory effectiveness NOT TESTED
C3 CLOSED
```

This charter does not establish channel applicability on natural tasks, any exclusion event on natural tasks, pair/card shrink, unique-candidate incidence, Certified STOP, R1.3 readiness, R3 readiness, or superiority.

## 8. Reviewer decision block

```text
WORK_ORDER: vesta-sds3-held-out-confirmatory-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
SDS2_PINNED: true
CONFIRMATORY_SET_STATUS: PLACEHOLDER_REQUIRES_ISOLATION_PROOF
N_CONFIRMATORY_UNITS_REGISTERED: 0
DIAGNOSTIC_39_USED_AS_CONFIRMATORY_DENOMINATOR: false
PRIMARY_ENDPOINT: CARD_SHRINK
NATURAL_OBSERVATIONS_EXECUTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_CHARTER_GATE: PASS_READY_FOR_SDS3_EXEC_ISOLATION
SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SDS2_MECHANISM_UNCHANGED: true
SDS1_CHARTER_UNCHANGED: true
R23_H_B_UNCHANGED: true
R21_FAIL_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

Git: no commit, no push, no PR.
