#!/usr/bin/env bash
set -euo pipefail

repo=/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero
source_root="$repo/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
raw_source="$repo/09-experiments/external/CADETS_E3"
raw_root=/opt/vesta-cadets-e3-raw-v0.1
python=/opt/vesta-orthrus-py39/bin/python

echo 'NV2R1-PREP-0 verify pinned inputs'
printf '%s  %s\n' \
  e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e \
  "$raw_source/ta1-cadets-e3-official.json.tar.gz" | sha256sum -c -
printf '%s  %s\n' \
  fb5258950521fc0fec6f503480ee690cc779dffd19793cf87e1d62c461f9686e \
  "$raw_source/ta1-cadets-e3-official-1.json.tar.gz" | sha256sum -c -
printf '%s  %s\n' \
  8d2f090d372cfb0d21bfb72dba6824884ce7870b5c8d24df34e9081b9b09c793 \
  "$raw_source/ta1-cadets-e3-official-2.json.tar.gz" | sha256sum -c -
test "$(git -C "$source_root" rev-parse HEAD)" = e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543

echo 'NV2R1-PREP-1 materialize all ten natural JSON members'
if [[ ! -f "$raw_root/.extracted_complete" ]]; then
  if [[ -d "$raw_root" ]] && find "$raw_root" -mindepth 1 -maxdepth 1 | grep -q .; then
    echo 'PARTIAL_RAW_ROOT_PRESENT_FAIL_CLOSED' >&2
    exit 21
  fi
  install -d -m 0755 "$raw_root"
  tar -xzf "$raw_source/ta1-cadets-e3-official.json.tar.gz" -C "$raw_root"
  tar -xzf "$raw_source/ta1-cadets-e3-official-1.json.tar.gz" -C "$raw_root"
  tar -xzf "$raw_source/ta1-cadets-e3-official-2.json.tar.gz" -C "$raw_root"
  test "$(find "$raw_root" -maxdepth 1 -type f | wc -l)" -eq 10
  touch "$raw_root/.extracted_complete"
fi
echo "RAW_MEMBER_COUNT=$(find "$raw_root" -maxdepth 1 -type f ! -name '.extracted_complete' | wc -l)"
du -sb "$raw_root"

echo 'NV2R1-PREP-2 bind official /data and postgres host surface'
if [[ -L /data ]]; then
  test "$(readlink -f /data)" = "$raw_root"
elif [[ -e /data ]]; then
  echo 'UNREGISTERED_DATA_BINDING_PRESENT_FAIL_CLOSED' >&2
  exit 22
else
  ln -s "$raw_root" /data
fi
if ! getent hosts postgres >/dev/null; then
  printf '\n127.0.0.1 postgres # VESTA-NV2R1 official-compose hostname binding\n' >> /etc/hosts
fi
getent hosts postgres

echo 'NV2R1-PREP-3 initialize official PostgreSQL schema if absent'
service postgresql start >/dev/null
runuser -u postgres -- psql -v ON_ERROR_STOP=1 -c "ALTER USER postgres PASSWORD 'postgres';"
database_exists="$(runuser -u postgres -- psql -Atqc "SELECT 1 FROM pg_database WHERE datname='cadets_e3'")"
if [[ "$database_exists" != 1 ]]; then
  runuser -u postgres -- bash "$source_root/settings/scripts/create_database.sh" CADETS_E3
fi
table_count="$(runuser -u postgres -- psql -d cadets_e3 -Atqc "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('event_table','file_node_table','netflow_node_table','subject_node_table')")"
test "$table_count" -eq 4

echo 'NV2R1-PREP-4 populate official database from pinned raw data if empty'
event_count="$(runuser -u postgres -- psql -d cadets_e3 -Atqc 'SELECT count(*) FROM event_table')"
if [[ "$event_count" -eq 0 ]]; then
  cd "$source_root"
  PYTHONHASHSEED=0 "$python" src/create_database.py CADETS_E3
fi

echo 'NV2R1-PREP-5 post-materialization census'
for table in subject_node_table file_node_table netflow_node_table event_table; do
  count="$(runuser -u postgres -- psql -d cadets_e3 -Atqc "SELECT count(*) FROM $table")"
  echo "$table=$count"
  test "$count" -gt 0
done
touch "$raw_root/.database_complete"
echo 'NV2R1_TRACK_N_ENVIRONMENT_MATERIALIZED'
