# VESTA-R4.3 Selective Revocation Adversarial Review Packet

**Work order:** `vesta-r43-selective-revocation-adversarial-v0.1`  
**Status:** `SUCCESS-A`  
**Scope:** compositional-boundary adversarial mechanism test only; no A3/A4, P3.2, R1.2, effect metric, superiority, or Certified STOP execution.

## Outcome

The frozen 4-block x 9-threat matrix executed 36 deterministic attack units on the accepted R4.2 substrate. The independent verifier did not import the issuer and recomputed partition, domain, witness, and source commitments from pinned R4.2 bytes. Every accepted unit was required to reject the attacked scope, route revocation/restoration only through trusted per-Gamma bindings, preserve any valid unattacked authority and its exclusions, reject witness splice/stale pollution, and avoid a global retain-all switch.

`GammaSAT` is `NONE` in the honest R4.2 post-loss baseline. Attacks targeting it therefore exercise an idempotent local `NONE -> NONE` revocation route; attacks targeting authorized `GammaUNSAT` exercise `AUTHORIZED -> REVOKED`. The `unattacked_scope_still_authorized` predicate quantifies over scopes authorized at honest baseline and separately requires every unattacked state to remain unchanged.

The nine antipattern checks are active injected probes, not a hardcoded all-false fixture. This result establishes only adversarial feasibility of local Reject -> Revoke -> Restore boundaries on the pinned substrate. It does not establish decision benefit, unsafe-pruning reduction, superiority, a Certified STOP, paper-level R4 completion, or authorization to run P3.2.

```text
WORK_ORDER: vesta-r43-selective-revocation-adversarial-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R42_FEASIBILITY_PINNED: true
COMPARATIVE_ARMS_EXECUTED: false
EFFECT_METRICS_COMPUTED: false
N_BLOCKS: 4
N_THREAT_FAMILIES: 9
N_UNITS: 36
N_PASS_UNITS: 36
N_FAIL_UNITS: 0
N_NOT_EVALUABLE: 0
R43_GATE: PASS_READY_FOR_P32_CHARTER
CRITICAL_LOCALITY_PREDICATES_ALL_PASS: true
P32_UNLOCK_FROM_R43_ALONE: false
R12_STARTED: false
CLAIM_LEDGER_IMMUTABLE_NEGATIVES: true
R42_NARROW_FACT_NOT_INFLATED: true
X3_CASE_B_UNCHANGED: true
TESTS: 61 passed
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Threat-family summary

See `threat_family_summary.json`; each family has four units and no unit is treated as a favorable zero. Any failed critical predicate points to `per_unit_predicate_vector.jsonl` and is routed as `R43_FAIL_UNIT`.
