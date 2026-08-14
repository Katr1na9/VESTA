# VESTA-P3.2 Selective Completeness Decision-Effect Charter Review Packet

## Material Passport

- **Artifact type:** preregistered code-experiment charter
- **Verification status:** VERIFIED (deterministic serialization and pin replay only)
- **Execution status:** NOT EXECUTED
- **Scientific stage:** mechanism-to-effect transition charter

**Work order:** `vesta-p32-selective-completeness-decision-effect-charter-v0.1`  
**Status:** `SUCCESS-A`

## Frozen design

The unique PRIMARY domain is exactly C04, C06, C11, and C12 under the frozen `M_RETENTION_SHARD_SELECTIVE_LOSS` operator. A3 is pinned to the accepted E.4 zero-hit heuristic definition and A4 is the R4 compositional per-Gamma analyzer. Both future arms must consume the same pinned W, M, E, candidate universe, and evaluator labels.

Nontriviality is defined from the future decision trajectory: A4 must delete a strict nonempty subset, retain at least one true-SAT candidate, and correctly delete at least one true-UNSAT candidate under independently verified GammaUNSAT authority. The engine's `global_retain_all=false` constant is forbidden as evidence. `NONE -> NONE` and `AUTHORIZED -> REVOKED` revocation transitions receive no P3 effect credit.

The retention-inflation formula and bound continue the accepted X.3 lineage: `(Retained_A4-Retained_A3)/max(1,AllCandidates) <= 0.25`. A future effect claim requires at least three of four blocks to satisfy every safety, utility, nontriviality, burden, and R4-locality predicate, with zero unauthorized exclusions across all PRIMARY blocks.

```text
WORK_ORDER: vesta-p32-selective-completeness-decision-effect-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R4_MECHANISM_CHAIN_PINNED: true
EXECUTION_PERFORMED: false
COMPARATIVE_ARMS_EXECUTED: false
EFFECT_METRICS_COMPUTED: false
N_PRIMARY_BLOCKS: 4
RETENTION_INFLATION_BOUND: 0.25
N_SUPPORT_REQUIRED_FOR_EFFECT_CLAIM: 3
TRAJECTORY_NONTRIVIALITY_CONTRACT_FROZEN: true
NONE_TO_NONE_EXCLUDED_FROM_EFFECT: true
GLOBAL_RETAIN_ALL_ENGINE_CONSTANT_FORBIDDEN_AS_EVIDENCE: true
P33_AUTHORIZED_BY_THIS_RESULT: false
R12_STARTED: false
CLAIM_LEDGER_IMMUTABLE_NEGATIVES: true
X3_CASE_B_UNCHANGED: true
R4_COMPOSITIONAL_AUTHORITY_FACT_NOT_INFLATED_TO_EFFECT: true
TESTS: 61 passed
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
