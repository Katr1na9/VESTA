# VESTA-PIDS-NP4 Review Packet v0.1

Date: 2026-08-11  
Work order: `vesta-pids-np4-track-n-official-survivability-retry-under-ns2-v0.3-and-ng1-gt-v0.1`

## Outcome

`SUCCESS-A / PASS_TRACK_N_OFFICIAL_NATURAL_RUNTIME_SURVIVED_UNDER_NS2_V0_3_AND_NG1_GT`

Contract v0.3, NS2, and the three sealed NG1 ground-truth files were reaffirmed before runtime. Exactly one byte-identical official Track N invocation completed graph construction, node and edge embedding, GNN training, validation, test 333/333, official ground-truth evaluation, and tracing. The wrapper exited 0, the WSL boot ID remained continuous, and all capacity monitors finalized normally.

The runtime loaded the official GT surface (4887/4889 edge labels found) and produced one sealable `results.pth` with SHA-256 `d65f016e6c7dc7a5f828a3d182442760b405fcc2928a7de1fa6c1eb76a2b62fa`. The sealed artifact inventory contains 2,371 files. Peak monitored ORTHRUS RSS was 24,103,040 KiB; peak system swap use was 6,737,420 KiB; minimum MemAvailable was 0 KiB.

## Claim ceiling

NP4 establishes survivability only for this sealed run under the accepted 24 GiB / 8 GiB contract. It does not establish universal sufficiency, superiority, or any N-vs-O result. Track O, paired evaluator, and N-vs-O comparison invocation counts are zero. N-vs-O is requestable only under a separate Owner work order. NP3 remains historical SUCCESS-B; NG1 and all accepted scientific surfaces remain preserved.

## Verification

- NP4 tests: 109 passed, 0 failed.
- Independent verifier: 43 checks MATCH.
- Raw monitors, journals, wrapper records, output inventory, and delivery SHA inventory are sealed.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
