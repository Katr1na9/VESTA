#!/usr/bin/env bash
set -u

if [ "$#" -ne 2 ]; then
  echo "usage: $0 RESULT_ROOT ORTHRUS_ROOT" >&2
  exit 64
fi

result_root="$1"
orthrus_root="$2"
phase0_report="${result_root}/phase0_independent_verifier_report.json"
arm_root="${result_root}/track_n_arm"

if ! /opt/vesta-orthrus-py39/bin/python -c 'import json,sys;sys.exit(0 if json.load(open(sys.argv[1],encoding="utf-8"))["status"]=="MATCH" else 1)' "${phase0_report}"; then
  echo "PHASE0_NOT_INDEPENDENTLY_VERIFIED" >&2
  exit 65
fi

if [ -e "${arm_root}" ]; then
  echo "TRACK_N_ARM_ROOT_ALREADY_EXISTS" >&2
  exit 66
fi

if find "${orthrus_root}/artifacts" -type f -print -quit | grep -q .; then
  echo "ORTHRUS_ARTIFACT_CACHE_NOT_EMPTY" >&2
  exit 67
fi

mkdir -p "${arm_root}"
date --utc +%Y-%m-%dT%H:%M:%SZ > "${arm_root}/started_utc.txt"
printf '%s\n' 'PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights --detection.gnn_training.encoder.graph_attention.dropout=0.25 --detection.gnn_training.node_hid_dim=256 --detection.gnn_training.node_out_dim=256 --detection.gnn_training.lr=0.001 --detection.gnn_training.num_epochs=20 --seed=4' > "${arm_root}/official_command.txt"

cd "${orthrus_root}" || exit 68
PYTHONHASHSEED=0 /usr/bin/time -v -o "${arm_root}/resource_usage.txt" \
  /opt/vesta-orthrus-py39/bin/python src/orthrus.py CADETS_E3 --from_weights \
  --detection.gnn_training.encoder.graph_attention.dropout=0.25 \
  --detection.gnn_training.node_hid_dim=256 \
  --detection.gnn_training.node_out_dim=256 \
  --detection.gnn_training.lr=0.001 \
  --detection.gnn_training.num_epochs=20 --seed=4 \
  > "${arm_root}/stdout.log" 2> "${arm_root}/stderr.log"
exit_code=$?

printf '%s\n' "${exit_code}" > "${arm_root}/exit_code.txt"
date --utc +%Y-%m-%dT%H:%M:%SZ > "${arm_root}/ended_utc.txt"
printf '%s\n' 'FINISHED' > "${arm_root}/finished.marker"
exit "${exit_code}"
