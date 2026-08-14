from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Iterable


WORK_ORDER = (
    "vesta-pids-np3-track-n-official-survivability-retry-under-ns2-platform-"
    "and-contract-v0.3-v0.1"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_inventory(root: Path, files: Iterable[Path]) -> dict:
    root = root.resolve()
    unique = {
        path.resolve()
        for path in files
        if path.is_file() and path.name != "sha256sums.json"
    }
    rows = [
        {
            "path": path.relative_to(root).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        for path in sorted(unique)
    ]
    return {
        "schema_version": "vesta-pids-np3-sha256-inventory-v0.1",
        "work_order": WORK_ORDER,
        "n_files": len(rows),
        "files": rows,
        "external_artifact_bytes_rehashed": False,
        "external_artifacts_sealed_by": "post_run_artifact_manifest.json",
        "self_excluded": True,
        "status": "SEALED",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--include", action="append", default=[], type=Path)
    args = parser.parse_args()
    files = [path for path in args.result.rglob("*") if path.is_file()]
    files.extend(args.include)
    value = build_inventory(args.root, files)
    (args.result / "sha256sums.json").write_bytes(
        (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    )
    print(json.dumps({"status": "SEALED", "n_files": value["n_files"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
