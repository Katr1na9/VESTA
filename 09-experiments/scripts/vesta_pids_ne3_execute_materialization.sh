#!/usr/bin/env bash
set -euo pipefail
umask 022

repo=/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero
result_root="$repo/09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1"
source_root="$repo/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
source_manifest="$repo/09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/orthrus_source_tree_manifest.json"
source_verifier="$repo/09-experiments/scripts/vesta_pids_ne3_verify_source_manifest.py"
raw_source="$repo/09-experiments/external/CADETS_E3"
raw_root=/opt/vesta-cadets-e3-raw-v0.1
python=/opt/vesta-orthrus-py39/bin/python
plan="$result_root/materialization_plan.json"
expected_plan_sha=8abeb6f19e0baf338923c996e109872cef873862027fd45b94abc9ffd4bbbedd
expected_commit=e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543
expected_source_manifest_sha=12567f008e2eb19e9da9819089541319eb3631630759fd8a3f903aca6d8cf714

phase() { printf '%s phase=%s\n' "$(date --iso-8601=seconds)" "$1"; }
fail() { printf '%s NE3_FAIL_CLOSED=%s\n' "$(date --iso-8601=seconds)" "$1" >&2; exit "${2:-1}"; }

phase 'NE3-G1_VERIFY_FROZEN_PLAN'
test -f "$plan" || fail PLAN_MISSING 10
printf '%s  %s\n' "$expected_plan_sha" "$plan" | sha256sum -c -
install -d -m 0755 "$result_root/environment_preparation"
printf '%s\n' "$expected_plan_sha" > "$result_root/environment_preparation/frozen_plan_sha256.txt"

phase 'NE3-G0_VALIDATE_SOURCE_AND_ARCHIVES'
test "$(git -C "$source_root" rev-parse HEAD)" = "$expected_commit" || fail ORTHRUS_COMMIT_MISMATCH 11
python3 "$source_verifier" \
  --root "$source_root" \
  --manifest "$source_manifest" \
  --expected-manifest-sha256 "$expected_source_manifest_sha" \
  > "$result_root/environment_preparation/pre_source_manifest_verification.json" \
  || fail ORTHRUS_SOURCE_MANIFEST_MISMATCH 12
printf '%s  %s\n' e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e "$raw_source/ta1-cadets-e3-official.json.tar.gz" | sha256sum -c -
printf '%s  %s\n' fb5258950521fc0fec6f503480ee690cc779dffd19793cf87e1d62c461f9686e "$raw_source/ta1-cadets-e3-official-1.json.tar.gz" | sha256sum -c -
printf '%s  %s\n' 8d2f090d372cfb0d21bfb72dba6824884ce7870b5c8d24df34e9081b9b09c793 "$raw_source/ta1-cadets-e3-official-2.json.tar.gz" | sha256sum -c -
{
  date --iso-8601=seconds
  df -B1 / /mnt/c
  du -sb /var/lib/postgresql 2>/dev/null || true
  git -C "$source_root" rev-parse HEAD
} > "$result_root/environment_preparation/pre_mutation_census.txt"

phase 'NE3-G3_EXTRACT_FROZEN_RAW_MEMBERS'
if [[ ! -f "$raw_root/.extracted_complete" ]]; then
  if [[ -d "$raw_root" ]] && find "$raw_root" -mindepth 1 -maxdepth 1 | grep -q .; then fail PARTIAL_RAW_ROOT_PRESENT 21; fi
  install -d -m 0755 "$raw_root"
  tar -xzf "$raw_source/ta1-cadets-e3-official.json.tar.gz" -C "$raw_root"
  tar -xzf "$raw_source/ta1-cadets-e3-official-1.json.tar.gz" -C "$raw_root"
  tar -xzf "$raw_source/ta1-cadets-e3-official-2.json.tar.gz" -C "$raw_root"
  mapfile -t members < <(find "$raw_root" -maxdepth 1 -type f -printf '%f\n' | sort)
  expected=(ta1-cadets-e3-official-1.json ta1-cadets-e3-official-1.json.1 ta1-cadets-e3-official-1.json.2 ta1-cadets-e3-official-1.json.3 ta1-cadets-e3-official-1.json.4 ta1-cadets-e3-official-2.json ta1-cadets-e3-official-2.json.1 ta1-cadets-e3-official.json ta1-cadets-e3-official.json.1 ta1-cadets-e3-official.json.2)
  [[ ${#members[@]} -eq ${#expected[@]} ]] || fail RAW_MEMBER_COUNT_MISMATCH 22
  for i in "${!expected[@]}"; do [[ "${members[$i]}" = "${expected[$i]}" ]] || fail RAW_MEMBER_NAME_MISMATCH 23; done
  touch "$raw_root/.extracted_complete"
fi
find "$raw_root" -maxdepth 1 -type f ! -name '.extracted_complete' ! -name '.database_complete' -printf '%f\t%s\n' | sort > "$result_root/environment_preparation/raw_member_census.tsv"
test "$(wc -l < "$result_root/environment_preparation/raw_member_census.tsv")" -eq 10 || fail RAW_MEMBER_COUNT_AFTER_EXTRACT 24
du -sb "$raw_root" > "$result_root/environment_preparation/raw_root_du_bytes.txt"

phase 'NE3-G4_BIND_DATA_AND_HOSTNAME'
if [[ -L /data ]]; then
  test "$(readlink -f /data)" = "$raw_root" || fail DATA_LINK_TARGET_MISMATCH 31
elif [[ -e /data ]]; then
  fail UNREGISTERED_DATA_PATH_PRESENT 32
else
  ln -s "$raw_root" /data
fi
test "$(readlink -f /data)" = "$raw_root" || fail DATA_LINK_UNRESOLVED 33
if ! timeout 5 getent hosts postgres >/dev/null 2>&1; then
  printf '\n127.0.0.1 postgres # VESTA-NE3 official ORTHRUS hostname binding\n' >> /etc/hosts
fi
timeout 5 getent hosts postgres > "$result_root/environment_preparation/postgres_host_resolution.txt" || fail POSTGRES_HOSTNAME_UNRESOLVED 34
grep -Eq '(^|[[:space:]])127\.0\.0\.1([[:space:]]|$)' "$result_root/environment_preparation/postgres_host_resolution.txt" || fail POSTGRES_HOSTNAME_NOT_LOCALHOST 35

phase 'NE3-G5_START_LOCAL_POSTGRES_AND_CREATE_SCHEMA'
service postgresql start
listen_addresses="$(runuser -u postgres -- psql -Atqc 'show listen_addresses')"
case "$listen_addresses" in localhost|127.0.0.1|::1) ;; *) fail POSTGRES_NONLOCAL_LISTEN_ADDRESSES 41 ;; esac
{
  printf 'listen_addresses=%s\n' "$listen_addresses"
  printf 'port=%s\n' "$(runuser -u postgres -- psql -Atqc 'show port')"
  ss -ltnp | grep ':5432' || true
  find /etc/postgresql -name pg_hba.conf -exec sh -c 'echo FILE=$1; grep -v "^[[:space:]]*#\|^[[:space:]]*$" "$1"' _ {} \;
} > "$result_root/environment_preparation/postgres_security_surface.txt"
if ss -ltn | awk '$4 ~ /:5432$/ {print $4}' | grep -Ev '^(127\.0\.0\.1|\[::1\]|::1):5432$' | grep -q .; then fail POSTGRES_NONLOCAL_SOCKET_EXPOSED 42; fi
runuser -u postgres -- psql -v ON_ERROR_STOP=1 -c "ALTER USER postgres PASSWORD 'postgres';"
database_exists="$(runuser -u postgres -- psql -Atqc "SELECT 1 FROM pg_database WHERE datname='cadets_e3'")"
if [[ "$database_exists" != 1 ]]; then runuser -u postgres -- bash "$source_root/settings/scripts/create_database.sh" CADETS_E3; fi
table_count="$(runuser -u postgres -- psql -d cadets_e3 -Atqc "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('event_table','file_node_table','netflow_node_table','subject_node_table')")"
test "$table_count" -eq 4 || fail OFFICIAL_SCHEMA_TABLES_MISSING 43

phase 'NE3-G5_RUN_OFFICIAL_ORTHRUS_INGEST'
event_count="$(runuser -u postgres -- psql -d cadets_e3 -Atqc 'SELECT count(*) FROM event_table')"
if [[ "$event_count" -eq 0 ]]; then
  cd "$source_root"
  PYTHONHASHSEED=0 "$python" src/create_database.py CADETS_E3
fi

phase 'NE3-G5_G6_G7_POST_MATERIALIZATION_CENSUS'
: > "$result_root/environment_preparation/database_table_counts.tsv"
for table in subject_node_table file_node_table netflow_node_table event_table; do
  count="$(runuser -u postgres -- psql -d cadets_e3 -Atqc "SELECT count(*) FROM $table")"
  printf '%s\t%s\n' "$table" "$count" >> "$result_root/environment_preparation/database_table_counts.tsv"
  test "$count" -gt 0 || fail DATABASE_TABLE_EMPTY 51
done
touch "$raw_root/.database_complete"
test "$(git -C "$source_root" rev-parse HEAD)" = "$expected_commit" || fail ORTHRUS_COMMIT_DRIFT 52
python3 "$source_verifier" \
  --root "$source_root" \
  --manifest "$source_manifest" \
  --expected-manifest-sha256 "$expected_source_manifest_sha" \
  > "$result_root/environment_preparation/post_source_manifest_verification.json" \
  || fail ORTHRUS_SOURCE_DRIFT 53
{
  date --iso-8601=seconds
  df -B1 / /mnt/c
  du -sb "$raw_root"
  du -sb /var/lib/postgresql 2>/dev/null || true
  runuser -u postgres -- psql -d cadets_e3 -Atqc "SELECT pg_database_size('cadets_e3')"
  git -C "$source_root" rev-parse HEAD
} > "$result_root/environment_preparation/post_materialization_census.txt"

phase 'NE3_SUCCESS_A'
printf '%s\n' 'PASS_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZED'
