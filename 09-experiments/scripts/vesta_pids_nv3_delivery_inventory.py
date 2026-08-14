from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


EXTRA_FILES = (
    "08-writing/vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-matched-comparison-after-np4-review-packet-v0.1-20260811.md",
    "09-experiments/governance/gate2-vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-matched-comparison-after-np4-v0.1.json",
    "09-experiments/scripts/vesta_pids_nv3_comparison.py",
    "09-experiments/scripts/vesta_pids_nv3_phase0.py",
    "09-experiments/scripts/vesta_pids_nv3_track_n_consume.py",
    "09-experiments/scripts/vesta_pids_nv3_track_o_runtime.py",
    "09-experiments/scripts/vesta_pids_nv3_join_and_evaluate.py",
    "09-experiments/scripts/vesta_pids_nv3_independent_verifier.py",
    "09-experiments/scripts/vesta_pids_nv3_lineage_smoke.py",
    "09-experiments/scripts/vesta_pids_nv3_closeout.py",
    "09-experiments/scripts/vesta_pids_nv3_delivery_inventory.py",
    "09-experiments/tests/test_vesta_pids_nv3_comparison.py",
)


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    repo, result = args.repo_root.resolve(), args.result_root.resolve()
    inventory_path = result / "sha256sums.json"
    paths = [path for path in result.rglob("*") if path.is_file() and path != inventory_path]
    paths.extend(repo / relative for relative in EXTRA_FILES)
    unique = sorted(set(paths), key=lambda path: path.relative_to(repo).as_posix())
    rows = [
        {"path": path.relative_to(repo).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)}
        for path in unique
    ]
    value = {
        "schema_version": "vesta-pids-nv3-sha256-inventory-v0.1",
        "n_files": len(rows),
        "self_excluded": True,
        "files": rows,
    }
    inventory_path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": "SEALED", "files": len(rows)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
