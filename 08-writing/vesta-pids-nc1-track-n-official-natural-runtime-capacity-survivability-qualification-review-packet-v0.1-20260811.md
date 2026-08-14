# VESTA-PIDS NC1 Track N Capacity Survivability Qualification Review Packet v0.1

Date: 2026-08-11  
Work order: `vesta-pids-nc1-track-n-official-natural-runtime-capacity-survivability-qualification-v0.1`

## Decision

`SUCCESS-A / PASS_TRACK_N_OFFICIAL_NATURAL_RUNTIME_CAPACITY_SURVIVABILITY_QUALIFIED`

NC1 identifies the NV2-R2 signal-9 termination as `KERNEL_PROVEN_OOM`. A persistent WSL kernel journal for immutable boot ID `819e6f4c5f224f03a1495ebb491fa0ee` names `global_oom` and records `Killed process 724 (python)` with 15,764,576 kB anonymous RSS and zero free swap. This independently matches NV2-R2's exit 137, 15,764,940 kB `/usr/bin/time` peak, and end timestamp within one second.

NC1 qualifies a resource-only remedy as a candidate. It does not establish a deterministic sufficient capacity, change resource configuration, rerun Track N, or execute an N-vs-O comparison.

## Entry and forensic evidence

- Entry pins: 11/11 MATCH.
- NV2-R2 historical result remains `SUCCESS-B / BLOCKED_TRACK_N_OFFICIAL_NATURAL_RUNTIME_FAILURE`.
- Official command hash: `c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0`.
- Runtime: 878.46 seconds; signal 9 / exit 137.
- Last completed phase: node vectors complete; edge embedding in progress; no `results.pth` or sealable reconstruction.
- Filesystem input blocks: 37,838,657; output blocks: 8.

## Kernel attribution

At `2026-08-11T04:43:46Z`, the verified journal records:

```text
oom-kill: ... global_oom ... task=python,pid=724
Out of memory: Killed process 724 (python) ... anon-rss:15764576kB
Free swap = 0kB; Total swap = 4194304kB
```

The immutable boot-ID replay reproduced the victim, PID, global-OOM class, and RSS. The first relative boot-index replay returned no match because subsequent WSL start/stop cycles changed the index; the fixed boot ID resolved this without changing evidence.

## Capacity census

- Windows host: 34,190,884,864 physical bytes; current available memory 20,338,515,968 bytes; 2 GiB pagefile; no contemporaneous Windows event 2004.
- WSL: no `.wslconfig`; observed default memory ceiling 16,682,471,424 bytes (15.54 GiB); swap 4,294,967,296 bytes (4 GiB).
- At OOM: swap exhausted; ORTHRUS RSS occupied about 96.8% of WSL RAM.
- ORTHRUS resident plus recorded process swap: 20,311,498,752 bytes (about 18.92 GiB).
- PostgreSQL current summed RSS: 81,072 kB; shared_buffers=128 MB. Kernel task-state PostgreSQL RSS was orders of magnitude below the Python victim; PostgreSQL is not the dominant footprint.

## Capacity estimate and recommendation

The observed process resident-plus-swap value is a lower bound at failure. A 25% advisory headroom hypothesis is 25,389,373,440 bytes (about 23.65 GiB), but later reconstruction growth was never observed. Therefore:

```text
DETERMINISTIC_CAPACITY_REQUIREMENT = EXPLICITLY_UNDETERMINED
RESOURCE_ONLY_REMEDY_CANDIDATE = true
```

For a separate Owner-authorized provisioning experiment only, NC1 recommends evaluating a 24 GiB WSL memory plus 8 GiB swap candidate with the byte-identical command and full monitoring. This is not a sufficiency claim. No `.wslconfig`, pagefile, PostgreSQL GUC, data, protocol, or ORTHRUS change was applied under NC1.

## Diagnostic rerun

Skipped. The verified kernel killer log and live capacity census are sufficient for NC1 attribution and candidate qualification. Track N diagnostic invocations under NC1: 0.

## Validation and non-claims

- Independent verifier: 34/34 MATCH.
- Journal replay: MATCH with immutable boot ID.
- Tests: 30 passed; Python compile: 2 passed.
- Stage gates: 9/9 PASS, including one conditional `PASS_NOT_INVOKED`.
- `ORTHRUS_RSS_TRAJECTORY_CHARACTERIZED=false`: peak and kill-time points exist, not a full trajectory.
- Track O runtime, join, paired evaluator, N-vs-O comparison, superiority and resource provisioning remain unexecuted/unauthorized.
- NV2-R2, NE3, NE2-R2, NB1, TO1, Study A, Track F and C2 are preserved.

## Required footer

```text
WORK_ORDER: vesta-pids-nc1-track-n-official-natural-runtime-capacity-survivability-qualification-v0.1
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_NC1_GATE: PASS_TRACK_N_OFFICIAL_NATURAL_RUNTIME_CAPACITY_SURVIVABILITY_QUALIFIED
SIGKILL_ATTRIBUTION_CLASS: KERNEL_PROVEN_OOM
KERNEL_PROVEN_OOM: true
RESOURCE_EXHAUSTION_CONSISTENT: true
WSL_MEMORY_CEILING_CHARACTERIZED: true
HOST_MEMORY_SWAP_CHARACTERIZED: true
POSTGRES_FOOTPRINT_CHARACTERIZED: true
ORTHRUS_RSS_TRAJECTORY_CHARACTERIZED: false
DETERMINISTIC_CAPACITY_REQUIREMENT: EXPLICITLY_UNDETERMINED
RESOURCE_ONLY_REMEDY_CANDIDATE: true
RESOURCE_PROVISIONING_APPLIED: false
DIAGNOSTIC_RERUN_INVOKED: false
DIAGNOSTIC_SEALABLE_OUTPUT_OBSERVED: false
TRACK_N_SEMANTIC_PATCH_APPLIED: false
N_TRACK_O_RUNTIME_INVOCATIONS: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
N_VS_O_COMPARISON_EXECUTED: false
SUPERIORITY_AUTHORIZED: false
NV2_R2_PRESERVED: true
NE3_PRESERVED: true
NE2_R2_PRESERVED: true
NB1_PRESERVED: true
TO1_PRESERVED: true
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
