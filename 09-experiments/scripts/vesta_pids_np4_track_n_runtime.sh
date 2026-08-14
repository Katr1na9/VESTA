#!/usr/bin/env bash
set -uo pipefail

if [[ $# -ne 3 ]]; then
  echo "usage: $0 RESULT_ROOT ORTHRUS_ROOT MONITOR_SCRIPT" >&2
  exit 64
fi

result_root="$1"
orthrus_root="$2"
monitor_script="$3"
decision="$result_root/p1_reaffirmation_decision.json"
arm_dir="$result_root/track_n_arm"
monitor_stop="$arm_dir/monitor.stop"
official_command='PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights --detection.gnn_training.encoder.graph_attention.dropout=0.25 --detection.gnn_training.node_hid_dim=256 --detection.gnn_training.node_out_dim=256 --detection.gnn_training.lr=0.001 --detection.gnn_training.num_epochs=20 --seed=4'
official_sha='c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0'
# Match the accepted NP1/NP2/NP3 runtime convention without changing the
# registered command string or ORTHRUS argv.
export PATH="/opt/vesta-orthrus-py39/bin:${PATH}"

fail_preflight() {
  printf '%s\n' "$1" >&2
  exit 65
}

[[ -f "$decision" ]] || fail_preflight "P1 decision missing"
python - "$decision" <<'PY' || fail_preflight "NP4 P1 decision does not authorize Track N"
import json
import sys

value = json.load(open(sys.argv[1], encoding="utf-8"))
expected = {
    "status": "PASS",
    "contract_v0_3_reaffirmed": True,
    "ns2_platform_reaffirmed": True,
    "ng1_gt_reaffirmed": True,
    "track_n_authorized_after_p1": True,
    "official_track_n_invocations_so_far": 0,
}
raise SystemExit(0 if all(value.get(k) == v for k, v in expected.items()) else 1)
PY

[[ ! -e "$arm_dir" ]] || fail_preflight "track_n_arm already exists; refusing a second invocation"
[[ -d "$orthrus_root" ]] || fail_preflight "ORTHRUS root missing"
[[ -f "$orthrus_root/src/orthrus.py" ]] || fail_preflight "ORTHRUS entry point missing"
[[ -f "$monitor_script" ]] || fail_preflight "NP4 monitor missing"
[[ "$(git -C "$orthrus_root" rev-parse HEAD)" == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543" ]] || fail_preflight "ORTHRUS HEAD drift"
[[ "$(git -C "$orthrus_root/Ground_Truth/darpa" rev-parse HEAD)" == "012f321f46137650496e639b0ad7e0a66db07a73" ]] || fail_preflight "GT submodule drift"
printf '%s  %s\n' \
  '28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff' "$orthrus_root/Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_06.csv" \
  '43947c3b0d48a04104ae6a913e2d25890e7465aeb8ec6eb9272fdb7519833986' "$orthrus_root/Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_12.csv" \
  '0925031e65b24e999d0406cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de' "$orthrus_root/Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_13.csv" \
  | sha256sum --check --status || fail_preflight "NG1 GT SHA drift"
mkdir -p "$orthrus_root/artifacts"
if find "$orthrus_root/artifacts" -type f -print -quit | grep -q .; then
  fail_preflight "ORTHRUS artifact cache is not empty"
fi
if pgrep -af '[s]rc/orthrus.py.*CADETS_E3' >/dev/null; then
  fail_preflight "an ORTHRUS CADETS_E3 process already exists"
fi
observed_sha="$(printf '%s\n' "$official_command" | sha256sum | awk '{print $1}')"
[[ "$observed_sha" == "$official_sha" ]] || fail_preflight "official command SHA mismatch"

# Atomic, persistent one-shot arm. Its existence forbids any later retry.
mkdir "$arm_dir" || fail_preflight "could not atomically create track_n_arm"
started_utc="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
boot_start="$(cat /proc/sys/kernel/random/boot_id)"
printf '%s\n' "$started_utc" > "$arm_dir/started_utc.txt"
printf '%s\n' "$boot_start" > "$arm_dir/boot_id.txt"
printf '%s\n' "$official_command" > "$arm_dir/official_command.txt"
printf '1\n' > "$arm_dir/runtime_invocation_count.txt"

python - "$arm_dir/pre_run_gpu_cuda.json" <<'PY'
import json
import subprocess
import sys
from datetime import datetime, timezone

try:
    p = subprocess.run(["nvidia-smi"], capture_output=True, text=True, timeout=15)
    value = {"utc": datetime.now(timezone.utc).isoformat(), "exit_code": p.returncode,
             "stdout": p.stdout, "stderr": p.stderr}
except Exception as exc:
    value = {"utc": datetime.now(timezone.utc).isoformat(), "exit_code": None,
             "error": type(exc).__name__, "detail": str(exc)}
open(sys.argv[1], "w", encoding="utf-8").write(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
PY
sync

python "$monitor_script" --output-dir "$arm_dir" --stop-file "$monitor_stop" --interval 1 \
  > "$arm_dir/monitor_stdout.log" 2> "$arm_dir/monitor_stderr.log" &
monitor_pid=$!
printf '%s\n' "$monitor_pid" > "$arm_dir/monitor_pid.txt"
sync

cd "$orthrus_root" || exit 66
set +e
/usr/bin/time -v -o "$arm_dir/usr_bin_time_v.txt" \
  env PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights \
  --detection.gnn_training.encoder.graph_attention.dropout=0.25 \
  --detection.gnn_training.node_hid_dim=256 \
  --detection.gnn_training.node_out_dim=256 \
  --detection.gnn_training.lr=0.001 \
  --detection.gnn_training.num_epochs=20 \
  --seed=4 \
  > >(tee "$arm_dir/stdout.log") 2> >(tee "$arm_dir/stderr.log" >&2)
runtime_exit=$?
set -e

printf '%s\n' "$runtime_exit" > "$arm_dir/exit_code.txt"
printf '%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$arm_dir/ended_utc.txt"
boot_end="$(cat /proc/sys/kernel/random/boot_id)"
printf '%s\n' "$boot_end" > "$arm_dir/boot_id_end.txt"
printf '%s\n' "$([[ "$boot_start" == "$boot_end" ]] && echo true || echo false)" > "$arm_dir/boot_id_continuous.txt"

python - "$arm_dir/post_run_gpu_cuda.json" <<'PY'
import json
import subprocess
import sys
from datetime import datetime, timezone

try:
    p = subprocess.run(["nvidia-smi"], capture_output=True, text=True, timeout=15)
    value = {"utc": datetime.now(timezone.utc).isoformat(), "exit_code": p.returncode,
             "stdout": p.stdout, "stderr": p.stderr}
except Exception as exc:
    value = {"utc": datetime.now(timezone.utc).isoformat(), "exit_code": None,
             "error": type(exc).__name__, "detail": str(exc)}
open(sys.argv[1], "w", encoding="utf-8").write(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
PY

touch "$monitor_stop"
set +e
wait "$monitor_pid"
monitor_exit=$?
set -e
printf '%s\n' "$monitor_exit" > "$arm_dir/monitor_exit_code.txt"

journalctl --since "$started_utc" --no-pager > "$arm_dir/journal_window.log" 2>&1 || true
journalctl -k --since "$started_utc" --no-pager > "$arm_dir/kernel_journal_window.log" 2>&1 || true

python - "$orthrus_root/artifacts" "$arm_dir/artifact_inventory.json" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
rows = []
for path in sorted((p for p in root.rglob("*") if p.is_file()), key=lambda p: p.as_posix()):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    rows.append({"path": path.relative_to(root).as_posix(), "size_bytes": path.stat().st_size,
                 "sha256": h.hexdigest(), "is_results_pth": path.name == "results.pth"})
value = {"artifact_root": str(root), "file_count": len(rows),
         "results_pth_count": sum(row["is_results_pth"] for row in rows), "files": rows}
Path(sys.argv[2]).write_text(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
PY

touch "$arm_dir/finished.marker"
sync
exit "$runtime_exit"
