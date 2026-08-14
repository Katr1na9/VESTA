# VESTA-PIDS NE3 ORTHRUS CADETS_E3 Materialization Review Packet v0.1

Date: 2026-08-11  
Work order: `vesta-pids-ne3-orthrus-cadets-e3-raw-data-postgres-db-materialization-v0.1`

## Decision

`SUCCESS-A / PASS_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZED`

NE3 materialized the frozen three-archive, ten-member CADETS_E3 JSON corpus into `/opt/vesta-cadets-e3-raw-v0.1`, bound `/data`, established persistent local resolution for `postgres`, and populated the local-only PostgreSQL database `cadets_e3` through the official unmodified ORTHRUS ingest path.

## Evidence summary

- Raw: 10 files, 38,337,204,163 exact file bytes (38,337,208,259 bytes by `du -sb`).
- Database: 11,558,841,691 bytes.
- Tables: subject=224,146; file=316,878; netflow=2,143,601; event=36,484,667.
- Security: `listen_addresses=localhost`; observed listener `127.0.0.1:5432`; pg_hba host ranges only `127.0.0.1/32` and `::1/128`.
- Source: accepted ORTHRUS manifest 65/65 MATCH before and after; commit `e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543`.
- Independent verifier: 17/17 MATCH.
- Stage gates: 11/11 PASS.

## Fail-closed remediations

Two hostname attempts stopped before PostgreSQL ingest: WSL regenerated `/etc/hosts`, then the correct `getent` result exceeded a five-second probe limit. The frozen hostname persistence erratum set `generateHosts=false`, retained exactly one `127.0.0.1 postgres` binding, and passed restart replay. The official schema shell script used accepted CRLF bytes; its heredoc could not execute in Bash. The frozen compatibility erratum normalized CR only in the execution stream, while the ORTHRUS source tree remained byte-identical.

## Separation and non-claims

- NE2-R2 stack readiness is preserved and remains distinct from NE3 ingest readiness.
- Track N comparison runtime invocations: 0.
- Track O runtime invocations: 0.
- Paired evaluator invocations: 0.
- NV2-R1 Phase 0 was not completed by NE3.
- No reconstruction score, comparison result, or superiority claim was produced.
- The weak password `postgres` is the pinned ORTHRUS default and is confined to the local WSL research target; this is not a production-security claim.

## Required footer

```text
WORK_ORDER: vesta-pids-ne3-orthrus-cadets-e3-raw-data-postgres-db-materialization-v0.1
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_NE3_GATE: PASS_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZED
TRACK_N_ORTHRUS_INGEST_SURFACE_READY: true
RAW_EXTRACT_BYTES: 38337204163
DATA_BIND_PATH: /data
POSTGRES_HOSTNAME_RESOLVES: true
CADETS_E3_DB_POPULATED: true
SECURITY_LOCALHOST_ONLY: true
ORTHRUS_SOURCE_UNCHANGED: true
N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS: 0
N_TRACK_O_RUNTIME_INVOCATIONS: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
NV2_R1_PHASE0_ENVIRONMENT_REAFFIRMATION_REQUESTABLE: true
NV2_R1_RUNTIME_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
NE2_R2_PRESERVED: true
TO1_PRESERVED: true
NB1_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
