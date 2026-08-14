# VESTA-R4.1 Compositional Authority Semantics Charter — Review Packet v0.1

Date: 2026-08-03  
Work order: `vesta-r41-compositional-authority-semantics-v0.1`

## Decision line

```text
SUCCESS_CRITERION = SUCCESS-A
R4_IMPLEMENTED = false
P31_EQUALS_R4 = false
COMPARATIVE_ARMS_EXECUTED = false
```

## Frozen formal semantics

R4.1 replaces a single global authority switch with a machine-serializable mapping `Authority(gamma_i) -> {AUTHORIZED, NONE, REVOKED}`. Every `gamma_i` must bind its own evidence partition, finite query/domain, completeness obligation, witness schema, verifier, authority state, and dependent decisions. Unverified scopes default to `NONE`; no authority crosses a scope boundary.

`Invalidate(gamma_i)` revokes only certificates bound to `gamma_i`, restores only decisions depending on `gamma_i`, and preserves every unrelated valid `gamma_j`. This is a frozen semantic contract, not evidence that an implementation or natural case already satisfies it.

## Exit criteria and fail-closed lint

R4-E1 through R4-E7 are frozen. R4-E3, R4-E5, and R4-E6 are marked critical; every criterion remains `satisfied_in_r41=false`. The linter rejects all five registered anti-patterns: a disguised global switch, one shared completeness object, cascade revoke-all, witness/partition splice, and relabeling P3.1 structure as implemented R4.

## Integrity

- Entry pins: `19/19 MATCH`
- Dual build plus third deterministic replay: `MATCH`
- Claim Ledger immutable: `true`
- Comparative outcomes emitted: `0`
- R4.2/R4.3/R1.1 results consumed: `false`
- Scoped regression: `43 tests PASS`
- Git publication: `none`

## Scientific boundary

This charter makes no A3/A4 comparison, effect, planning, P3.2, safety, generalization, or superiority claim. X.3 Case B and E.4 remain unchanged. P3.1 establishes only selective structure feasibility on its frozen blocks and is not R4 implementation evidence.

## Reviewer request

`Reviewer #1: accept | request_revision | reject`
