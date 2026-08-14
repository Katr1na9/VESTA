from __future__ import annotations

import hashlib
import json
from pathlib import Path


RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1"
)
EXTRA_RELS = [
    Path("09-experiments/conftest.py"),
    Path("09-experiments/scripts/vesta_pids_nb1_finalize_inventory.py"),
]


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    repo = Path(__file__).resolve().parents[2]
    sums_path = repo / RESULT_REL / "sha256sums.json"
    document = json.loads(sums_path.read_text(encoding="utf-8"))
    paths = {row["path"] for row in document["rows"]}
    paths.update(path.as_posix() for path in EXTRA_RELS)
    rows = []
    for rel in sorted(paths):
        path = repo / rel
        if not path.is_file():
            raise FileNotFoundError(rel)
        rows.append({"path": rel, "bytes": path.stat().st_size, "sha256": sha_file(path)})
    final = {
        "entry_count": len(rows),
        "rows": rows,
        "self_excluded": True,
        "status": "SEALED_SUCCESS_A",
    }
    sums_path.write_bytes(
        (json.dumps(final, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    )
    print(f"SEALED_ENTRIES={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
