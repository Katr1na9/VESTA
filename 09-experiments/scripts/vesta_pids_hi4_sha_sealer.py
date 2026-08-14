from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def main() -> int:
    paths = [
        ROOT / "08-writing/vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-review-packet-v0.1-20260806.md",
        ROOT / "09-experiments/governance/gate2-vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-v0.1.json",
        ROOT / "09-experiments/tests/test_vesta_pids_hi4_baseline_comparator_bifurcation_charter.py",
    ]
    paths.extend(sorted((ROOT / "09-experiments/scripts").glob("vesta_pids_hi4*.py")))
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    unique = sorted(set(paths), key=lambda path: path.relative_to(ROOT).as_posix())
    rows = [
        {
            "path": path.relative_to(ROOT).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": digest(path),
        }
        for path in unique
    ]
    manifest = {
        "schema_version": "vesta.pids.hi4.sha256sums.v0.1",
        "entry_count": len(rows),
        "self_excluded": True,
        "rows": rows,
        "status": "SUCCESS_A_PACKAGE_SEALED",
    }
    (OUT / "sha256sums.json").write_text(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({"entry_count": len(rows), "status": manifest["status"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
