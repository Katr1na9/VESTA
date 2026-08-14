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
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--governance", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    args = parser.parse_args()
    files = [p for p in args.result.rglob("*") if p.is_file() and p.name != "sha256sums.json"] + [args.governance, args.review]
    rows = [{"path": p.resolve().relative_to(args.root.resolve()).as_posix(), "bytes": p.stat().st_size, "sha256": sha256(p)} for p in sorted(files)]
    manifest = {"work_order": "vesta-pids-nr1-wsl-live-memory-ceiling-semantics-and-resource-reaffirmation-contract-v0.1", "n_files": len(rows), "files": rows, "status": "SEALED"}
    (args.result / "sha256sums.json").write_text(json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"status": "SEALED", "n_files": len(rows)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
