#!/usr/bin/env bash
set -euo pipefail

repo=/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero
result_root="$repo/09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1"
erratum="$result_root/crlf_execution_compatibility_erratum.json"
official="$repo/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543/settings/scripts/create_database.sh"

printf '%s  %s\n' 3f3ccd9f35366486a0d246e3db071c473a6eee7f3b3ae26749a4a26646be4cf6 "$erratum" | sha256sum -c -
printf '%s  %s\n' 417f0f49e8ecb9da67cc8e628d3d61e4aabf8be446296d677e87e4b18cf0f45a "$official" | sha256sum -c -
test -z "$(runuser -u postgres -- psql -Atqc "SELECT 1 FROM pg_database WHERE datname='cadets_e3'")"
sed 's/\r$//' "$official" | runuser -u postgres -- bash -s -- CADETS_E3
test "$(runuser -u postgres -- psql -d cadets_e3 -Atqc "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('event_table','file_node_table','netflow_node_table','subject_node_table')")" -eq 4
printf 'ORTHRUS_OFFICIAL_SCHEMA_CRLF_COMPATIBILITY_EXECUTION=PASS\n'
