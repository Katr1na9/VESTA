#!/usr/bin/env bash
set -euo pipefail

result_root=/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1
erratum="$result_root/hostname_persistence_erratum.json"
expected_erratum_sha=6f4f34ec29efce86ee9d53a4cc531965a07e2ccfe4c32bddf15f4aad5767a5fe

printf '%s  %s\n' "$expected_erratum_sha" "$erratum" | sha256sum -c -
if ! grep -Eq '^\[network\][[:space:]]*$' /etc/wsl.conf; then
  printf '\n[network]\ngenerateHosts=false\n' >> /etc/wsl.conf
elif ! awk '/^\[network\][[:space:]]*$/{in_network=1;next} /^\[/{in_network=0} in_network && /^generateHosts=false[[:space:]]*$/{found=1} END{exit found?0:1}' /etc/wsl.conf; then
  printf 'generateHosts=false\n' >> /etc/wsl.conf
fi
if ! grep -Eq '^[[:space:]]*127\.0\.0\.1[[:space:]]+postgres([[:space:]]|$)' /etc/hosts; then
  printf '\n127.0.0.1 postgres # VESTA-NE3 official ORTHRUS hostname binding\n' >> /etc/hosts
fi
{
  printf 'WSL_CONF\n'
  cat /etc/wsl.conf
  printf 'HOSTS_TAIL\n'
  tail -n 12 /etc/hosts
} > "$result_root/environment_preparation/hostname_persistence_pre_restart.txt"
