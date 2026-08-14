#!/usr/bin/env bash
set -euo pipefail

repo=/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero
real_python3="$(command -v python3)"
real_timeout="$(command -v timeout)"
legacy_verifier="$repo/09-experiments/scripts/vesta_pids_ne3_verify_source_manifest.py"
corrected_verifier="$repo/09-experiments/scripts/vesta_pids_ne3_verify_source_manifest_v2.py"

python3() {
  if [[ "${1:-}" = "$legacy_verifier" ]]; then
    shift
    "$real_python3" "$corrected_verifier" "$@"
  else
    "$real_python3" "$@"
  fi
}

timeout() {
  if [[ "${1:-}" = 5 && "${2:-}" = getent && "${3:-}" = hosts && "${4:-}" = postgres ]]; then
    shift
    "$real_timeout" 15 "$@"
  else
    "$real_timeout" "$@"
  fi
}

source "$repo/09-experiments/scripts/vesta_pids_ne3_execute_materialization.sh"
