# VESTA SDS.2 Support / Discrimination Mechanism — Review Packet v0.1

## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + deterministic validation
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds2_mechanism_v0.1

## Decision

`SUCCESS-A`; `PASS_READY_FOR_SDS3_CONFIRMATORY_CHARTER`. The result proves only that the four SDS.1 channels can be implemented and independently recomputed over preregistered synthetic fixtures with fail-closed audit chains.

## Mechanism result

- Channels implemented: 4, priority C2 → C1 → C4 → C3.
- Positive fixtures: 4 fixture-only `EXCLUSION_EVENT` results with complete audit chains.
- Adversarial fixtures: 15 `FAIL_CLOSED` results, covering all 15 SDS.1 failure codes.
- C3: valid synthetic hash-pinned BC receipt passes; no-BC, wrong-scope/expired, unpinned obligation, and zero-hit-smuggling probes fail closed.
- Independent verifier: `MATCH`, issuer module imported=false, PASS/FAIL outputs recomputed byte-identically.

## Science boundary

No natural observations or diagnostic pair outcomes were scored. The 39 diagnostic pairs were not consumed. Fixture exclusion count is not card shrink, actionable recovery, or confirmatory success. SAT/card shrink remain unscored and the confirmatory set remains reserved for a separate SDS.3 charter.

## Reproducibility

- Dual deterministic replay: `MATCH`.
- Tests: `10 tests OK` with red-before-green evidence.
- SDS.1 and nested pins: MATCH; charter bytes unchanged.

## Reviewer decision block

```text
WORK_ORDER: vesta-sds2-support-discrimination-mechanism-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
SDS1_PINNED: true
N_CHANNELS_IMPLEMENTED: 4
N_PASS_FIXTURES: 4
N_FAIL_CLOSED_FIXTURES: 15
N_ADVERSARIAL_PROBES: 15
N_EXCLUSION_EVENTS: 4
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
CONFIRMATORY_DENOMINATOR_USED: false
DIAGNOSTIC_PAIRS_COUNTED_AS_SUCCESS: false
SDS2_GATE: PASS_READY_FOR_SDS3_CONFIRMATORY_CHARTER
SDS3_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R23_H_B_UNCHANGED: true
SDS1_CHARTER_UNCHANGED: true
R21_FAIL_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
