from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
INVENTORY = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_FX1_R1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_RETRY_v0.1/sha256sums.json"
CONFTEST = ROOT / "09-experiments/tests/conftest.py"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    data = json.loads(INVENTORY.read_text(encoding="utf-8"))
    path = CONFTEST.relative_to(ROOT).as_posix()
    row = {"path": path, "bytes": CONFTEST.stat().st_size, "sha256": sha(CONFTEST)}
    rows = [item for item in data["rows"] if item["path"] != path]
    rows.append(row)
    rows.sort(key=lambda item: item["path"])
    data["rows"] = rows
    data["entry_count"] = len(rows)
    INVENTORY.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"entry_count": len(rows), "conftest_sha256": row["sha256"], "inventory_sha256": sha(INVENTORY)}, sort_keys=True))


if __name__ == "__main__":
    main()
