# VESTA-PIDS-NR1 Review Packet v0.1

Date: 2026-08-11  
Work order: `vesta-pids-nr1-wsl-live-memory-ceiling-semantics-and-resource-reaffirmation-contract-v0.1`

## Outcome

`SUCCESS-A / PASS_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_REAFFIRMATION_CONTRACT_FROZEN`

Five outcome-blind restart probes were performed at the unchanged 24 GiB memory
and 8 GiB swap configuration. All boot IDs were distinct. Live `MemTotal` ranged
from 25,198,997,504 to
25,199,009,792 bytes (range 12,288 bytes), while
`SwapTotal` was exactly 8,589,934,592 bytes in every probe.

The preregistered rule therefore classified the mapping as `BOUNDED_STABLE` and
froze `resource_reaffirmation_contract_v0.2`. For this target and exact config,
the future one-probe acceptance band is:

- requested-minus-MemTotal delta: 537,239,552
  through 604,360,704 bytes, inclusive;
- equivalent MemTotal: 25,165,443,072
  through 25,232,564,224 bytes, inclusive;
- SwapTotal must equal 8,589,934,592 bytes.

The band was derived using the predeclared 32 MiB two-sided margin. It does not
modify NP1's historical 256 MiB gate.

## Claim ceiling

No ORTHRUS, Track N, Track O, join, paired evaluator, or N-vs-O comparison ran.
This contract characterizes WSL ceiling semantics only. It neither establishes
nor refutes the sufficiency of 24 GiB + 8 GiB for ORTHRUS, and it does not itself
authorize a later runtime.

## Verification

- Tests: 23 passed, 0 failed.
- Independent verifier and delivery SHA inventory are included.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
