from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent
ROOT = SCRIPT_ROOT.parents[1]
sys.path.insert(0, str(SCRIPT_ROOT))

from vesta_pids_hi4f_t_r1.canonical_json import canonical_bytes, file_sha256, write_canonical
from vesta_pids_hi4f_t_r1.integrated_pipeline import preflight_registered_fixtures


def run_once(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    preflight = preflight_registered_fixtures(ROOT)
    write_canonical(output / "fixture_preflight.json", preflight)
    write_canonical(output / "stage_ledger.json", preflight["stage_ledger"])
    rows = []
    for path in sorted(output.glob("*.json")):
        rows.append({"path": path.name, "bytes": path.stat().st_size, "sha256": file_sha256(path)})
    manifest = {"status": preflight["gate"], "success_criterion": preflight["success_criterion"], "rows": rows}
    write_canonical(output / "run_manifest.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    output = Path(args.output_dir)
    if output.exists():
        print("OUTPUT_DIRECTORY_MUST_BE_FRESH", file=sys.stderr)
        return 2
    output.mkdir(parents=True)
    run_a = run_once(output / "run_a")
    run_b = run_once(output / "run_b")
    equality = {}
    for relative in ("fixture_preflight.json", "stage_ledger.json", "run_manifest.json"):
        equality[relative] = (output / "run_a" / relative).read_bytes() == (output / "run_b" / relative).read_bytes()
    replay = {"status": "BYTE_EXACT_MATCH" if all(equality.values()) else "MISMATCH", "all_equal": all(equality.values()), "files": equality}
    write_canonical(output / "run_a_manifest.json", run_a)
    write_canonical(output / "run_b_manifest.json", run_b)
    write_canonical(output / "replay_report.json", replay)
    return 0 if replay["all_equal"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

