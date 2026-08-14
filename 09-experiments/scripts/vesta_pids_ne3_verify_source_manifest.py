#!/usr/bin/env python3
"""Verify the accepted ORTHRUS non-GT source manifest byte-for-byte."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--expected-manifest-sha256", required=True)
    args = parser.parse_args()
    actual_manifest_sha = sha256(args.manifest)
    if actual_manifest_sha != args.expected_manifest_sha256:
        raise SystemExit(f"MANIFEST_SHA_MISMATCH expected={args.expected_manifest_sha256} actual={actual_manifest_sha}")
    payload = json.loads(args.manifest.read_text(encoding="utf-8"))
    rows = payload.get("files")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("MANIFEST_FILES_MISSING")
    mismatches = []
    for row in rows:
        path = args.root / row["relative_path"]
        actual = sha256(path) if path.is_file() else None
        if actual != row["sha256"]:
            mismatches.append({"relative_path": row["relative_path"], "expected_sha256": row["sha256"], "actual_sha256": actual})
    report = {"status": "MATCH" if not mismatches else "MISMATCH", "manifest_sha256": actual_manifest_sha, "n_files": len(rows), "n_mismatch": len(mismatches), "mismatches": mismatches}
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
