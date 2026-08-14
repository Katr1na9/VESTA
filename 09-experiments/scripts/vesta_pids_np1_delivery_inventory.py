from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--governance", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    args = parser.parse_args()
    files = [p for p in args.result.rglob("*") if p.is_file() and p.name != "sha256sums.json"] + [args.governance, args.review]
    rows = []
    for path in sorted(files):
        rows.append({"path": path.resolve().relative_to(args.root.resolve()).as_posix(), "bytes": path.stat().st_size, "sha256": sha256(path)})
    manifest = {"work_order": "vesta-pids-np1-track-n-official-natural-runtime-resource-only-provisioning-experiment-v0.1", "n_files": len(rows), "files": rows, "status": "SEALED"}
    (args.result / "sha256sums.json").write_text(json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"status": "SEALED", "n_files": len(rows)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
