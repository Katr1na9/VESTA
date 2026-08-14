from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-np3-track-n-official-survivability-retry-under-ns2-platform-and-contract-v0.3-v0.1"
EXPECTED_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tree_digest(rows: list[dict[str, Any]]) -> str:
    normalized = [{"path": row["path"], "bytes": int(row["bytes"]), "sha256": row["sha256"]} for row in sorted(rows, key=lambda row: row["path"])]
    return hashlib.sha256(canonical_bytes(normalized)).hexdigest()


def within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--orthrus-root", required=True, type=Path)
    parser.add_argument("--np2-manifest", required=True, type=Path)
    parser.add_argument("--archive", required=True, type=Path)
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    orthrus = args.orthrus_root.resolve()
    source = (orthrus / "artifacts").resolve()
    archive = args.archive.resolve()
    if not all(within(path, workspace) for path in [orthrus, source, archive, args.result.resolve()]):
        raise SystemExit("NP3_CACHE_PATH_OUTSIDE_WORKSPACE")
    if archive.exists():
        raise SystemExit("NP3_ARCHIVE_ALREADY_EXISTS")
    if not source.is_dir():
        raise SystemExit("NP3_SOURCE_ARTIFACT_CACHE_MISSING")
    head = subprocess.run(["git", "-C", str(orthrus), "rev-parse", "HEAD"], check=False, capture_output=True, text=True).stdout.strip()
    status = subprocess.run(["git", "-C", str(orthrus), "status", "--short", "--untracked-files=no"], check=False, capture_output=True, text=True).stdout
    process = subprocess.run(["wsl.exe", "-d", "Ubuntu-22.04", "--", "pgrep", "-af", "src/orthrus.py"], check=False, capture_output=True)
    if head != EXPECTED_HEAD or status.strip() or process.returncode == 0:
        raise SystemExit("NP3_SOURCE_OR_PROCESS_PREFLIGHT_FAILED")
    expected_doc = json.loads(args.np2_manifest.read_text(encoding="utf-8"))
    expected = {row["path"]: row for row in expected_doc["files"]}
    actual_rows = []
    mismatches = []
    files = sorted(path for path in source.rglob("*") if path.is_file())
    for index, path in enumerate(files, 1):
        rel = path.relative_to(source).as_posix()
        size = path.stat().st_size
        digest = sha256_file(path)
        row = {"path": rel, "bytes": size, "sha256": digest}
        actual_rows.append(row)
        expected_row = expected.get(rel)
        if expected_row is None or int(expected_row["bytes"]) != size or expected_row["sha256"] != digest:
            mismatches.append(rel)
        if index % 200 == 0:
            print(json.dumps({"phase": "CACHE_HASH", "files_hashed": index, "files_total": len(files)}, sort_keys=True), flush=True)
    expected_digest = tree_digest(expected_doc["files"])
    actual_digest = tree_digest(actual_rows)
    match = len(files) == expected_doc["n_files"] and not mismatches and expected_digest == actual_digest
    validation = {
        "work_order": WORK_ORDER,
        "np2_manifest_sha256": sha256_file(args.np2_manifest),
        "expected_file_count": expected_doc["n_files"],
        "actual_file_count": len(files),
        "expected_total_bytes": expected_doc["total_bytes"],
        "actual_total_bytes": sum(row["bytes"] for row in actual_rows),
        "expected_tree_digest": expected_digest,
        "actual_tree_digest": actual_digest,
        "n_mismatch": len(mismatches),
        "mismatch_paths": mismatches,
        "source_head": head,
        "windows_tracked_worktree_clean": not status.strip(),
        "orthrus_process_present": process.returncode == 0,
        "status": "MATCH" if match else "MISMATCH",
    }
    write_json(args.result / "preexisting_np2_artifact_cache_validation.json", validation)
    if not match:
        raise SystemExit("NP3_PREEXISTING_CACHE_MISMATCH")
    source.rename(archive)
    source.mkdir(parents=False)
    archived_files = [path for path in archive.rglob("*") if path.is_file()]
    disposition = {
        "work_order": WORK_ORDER,
        "source": str(source),
        "archive": str(archive),
        "operation": "ATOMIC_DIRECTORY_MOVE_THEN_EMPTY_CACHE_RECREATE",
        "prior_file_count": len(files),
        "prior_total_bytes": sum(row["bytes"] for row in actual_rows),
        "archive_file_count": len(archived_files),
        "fresh_artifact_cache_file_count": len([path for path in source.rglob("*") if path.is_file()]),
        "historical_files_deleted": False,
        "np2_history_preserved": True,
        "status": "PASS",
    }
    write_json(args.result / "preexisting_cache_disposition.json", disposition)
    print(json.dumps({"status": "PASS", "archived_files": len(archived_files), "fresh_cache_files": disposition["fresh_artifact_cache_file_count"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
