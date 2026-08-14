from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Iterable


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_inventory(root: Path, paths: Iterable[Path]) -> dict[str, object]:
    root = root.resolve()
    unique: dict[str, Path] = {}
    for source in paths:
        path = source.resolve()
        if not path.is_file() or path.name == "sha256sums.json":
            continue
        relative = path.relative_to(root).as_posix()
        unique[relative] = path
    rows = [
        {
            "path": relative,
            "bytes": unique[relative].stat().st_size,
            "sha256": sha256_file(unique[relative]),
        }
        for relative in sorted(unique)
    ]
    return {
        "schema_version": "vesta-pids-nv2-r2-sha256-inventory-v0.1",
        "n_files": len(rows),
        "self_excluded": True,
        "files": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    parser.add_argument("--include", action="append", default=[], type=Path)
    args = parser.parse_args()
    paths = list(args.result_root.rglob("*")) + list(args.include)
    value = build_inventory(args.root, paths)
    (args.result_root / "sha256sums.json").write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": "SEALED", "n_files": value["n_files"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
