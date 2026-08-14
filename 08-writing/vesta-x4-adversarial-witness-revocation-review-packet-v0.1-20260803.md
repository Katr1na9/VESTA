# VESTA-X.4 Adversarial Witness and Revocation Review Packet

**Work order:** `vesta-x4-adversarial-witness-revocation-v0.1`  
**Status:** `SUCCESS-A`  
**Scope:** mechanism only; no effect or safety comparison.

## Outcome

Eight preregistered E.4 Track-A/B.9 COMPLETE, BC-valid units each established one legal baseline authorized exclusion. The frozen 11-attack matrix was executed for every unit (88 attack cases). The independent verifier rejected every attacked witness, revoked authority, restored the previously deleted candidate, and accepted the clean pinned witness again.

This establishes only that the bounded-completeness witness object is attackable, independently verifiable, revocable, and recoverable on these pinned complete scopes. It does not alter X.3 Scientific Case B, does not measure A3 decision consequences, does not consume P3.1 substrate, and does not authorize any effect-superiority claim.

## Machine results

```text
N_BASELINE_AUTHORIZED_UNITS=8
AUTHORIZED_EXCLUSION_COUNT_BASELINE=8
ATTACK_MATRIX_COVERAGE=11/11
ATTACK_CASES=88
UNEXPECTED_ACCEPT=0
INDEPENDENT_VERIFIER=PASS
REVOCATION_RECOVERY=PASS
DUAL_REPLAY=MATCH
X3_IMMUTABLE=true
P31_SUBSTRATE_CONSUMED=false
EFFECT_CLAIMED=false
TESTS=47 passed
GIT=no commit/push/PR
```

## Claim ceiling

Allowed: verifier independence, fail-closed witness rejection, authority revocation, deleted-candidate restoration, and clean-witness reauthorization within the pinned complete scopes.

Held: X.3 Case B rewrite, safety/effect superiority, critical-edge reopening, C3, empirical generalization, and any P3.1 consequence. Eight queries are not eight independent attacks.

## Request

Reviewer #1: `accept | request_revision | reject`.
