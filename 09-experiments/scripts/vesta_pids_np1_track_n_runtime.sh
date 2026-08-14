#!/usr/bin/env bash
set -u

if [ "$#" -ne 3 ]; then
  echo "usage: $0 RESULT_ROOT ORTHRUS_ROOT MONITOR_SCRIPT" >&2
  exit 64
fi

result_root="$1"
orthrus_root="$2"
monitor_script="$3"
arm_root="${result_root}/track_n_arm"
official_command_file="${result_root}/command_identity_attestation.json"

if [ ! -f "${result_root}/post_provisioning_capacity_reaffirmation.json" ]; then
  echo "PROVISIONING_REAFFIRMATION_MISSING" >&2
  exit 65
fi
if ! /opt/vesta-orthrus-py39/bin/python -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get("status")=="PASS" and d.get("provisioning_reaffirmed") is True else 1)' "${result_root}/post_provisioning_capacity_reaffirmation.json"; then
  echo "PROVISIONING_NOT_REAFFIRMED" >&2
  exit 66
fi
if [ -e "${arm_root}" ]; then
  echo "TRACK_N_ARM_ALREADY_EXISTS" >&2
  exit 67
fi
if find "${orthrus_root}/artifacts" -type f -print -quit | grep -q .; then
  echo "ORTHRUS_ARTIFACT_CACHE_NOT_EMPTY" >&2
  exit 68
fi

mkdir -p "${arm_root}"
date --utc +%Y-%m-%dT%H:%M:%SZ > "${arm_root}/started_utc.txt"
cat /proc/sys/kernel/random/boot_id > "${arm_root}/boot_id.txt"
printf '%s\n' 'PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights --detection.gnn_training.encoder.graph_attention.dropout=0.25 --detection.gnn_training.node_hid_dim=256 --detection.gnn_training.node_out_dim=256 --detection.gnn_training.lr=0.001 --detection.gnn_training.num_epochs=20 --seed=4' > "${arm_root}/official_command.txt"
printf '%s\n' '1' > "${arm_root}/runtime_invocation_count.txt"

stop_file="${arm_root}/monitor.stop"
/opt/vesta-orthrus-py39/bin/python "${monitor_script}" --output-dir "${arm_root}" --stop-file "${stop_file}" --interval 1.0 > "${arm_root}/monitor.stdout.log" 2> "${arm_root}/monitor.stderr.log" &
monitor_pid=$!
printf '%s\n' "${monitor_pid}" > "${arm_root}/monitor_pid.txt"
sleep 2

cd "${orthrus_root}" || exit 69
export PATH="/opt/vesta-orthrus-py39/bin:${PATH}"
PYTHONHASHSEED=0 /usr/bin/time -v -o "${arm_root}/resource_usage.txt" \
  python src/orthrus.py CADETS_E3 --from_weights \
  --detection.gnn_training.encoder.graph_attention.dropout=0.25 \
  --detection.gnn_training.node_hid_dim=256 \
  --detection.gnn_training.node_out_dim=256 \
  --detection.gnn_training.lr=0.001 \
  --detection.gnn_training.num_epochs=20 --seed=4 \
  > "${arm_root}/stdout.log" 2> "${arm_root}/stderr.log"
exit_code=$?

printf '%s\n' "${exit_code}" > "${arm_root}/exit_code.txt"
date --utc +%Y-%m-%dT%H:%M:%SZ > "${arm_root}/ended_utc.txt"
touch "${stop_file}"
wait "${monitor_pid}"
monitor_exit=$?
printf '%s\n' "${monitor_exit}" > "${arm_root}/monitor_exit_code.txt"
journalctl -k --boot "$(cat "${arm_root}/boot_id.txt")" --since "$(cat "${arm_root}/started_utc.txt")" --until "$(cat "${arm_root}/ended_utc.txt")" --no-pager > "${arm_root}/kernel_journal_window.txt" 2> "${arm_root}/kernel_journal_stderr.txt"
find "${orthrus_root}/artifacts" -type f -printf '%P\t%s\n' | LC_ALL=C sort > "${arm_root}/post_run_artifact_inventory.tsv"
printf '%s\n' 'FINISHED' > "${arm_root}/finished.marker"
exit "${exit_code}"
