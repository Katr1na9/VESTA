#!/usr/bin/env python3
"""Filter-aware launcher for the independent HI3A-R1 verifier.

This launcher keeps the verifier independent of issuer/core/runtime modules and
uses only local Git object metadata for checkout-filter-aware identity checks.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import vesta_pids_hi3a_r1_independent_verifier_impl as impl


def normalized_blob_id(repo: Path, relative_path: str) -> str:
    return impl.git(
        repo, ["hash-object", f"--path={relative_path}", relative_path]
    ).decode("ascii").strip()


def source_manifest(repo: Path, gt_roots: list[Path]) -> dict[str, Any]:
    state = impl.git_state(repo)
    entries = impl.tree_entries(repo)
    rows = []
    excluded = mismatch = total = 0
    for entry in entries:
        path = repo / entry["relative_path"]
        if any(impl.inside(path, root) for root in gt_roots):
            excluded += 1
            continue
        if entry["object_type"] == "commit":
            rows.append({**entry, "identity_status": "SUBMODULE_METADATA_ONLY"})
            continue
        if entry["file_mode"] == "120000":
            actual = impl.blob_id(path, True)
            size = len(os.readlink(path).encode("utf-8", "surrogateescape"))
            sha = None
        else:
            size, sha = impl.hash_file(path)
            actual = normalized_blob_id(repo, entry["relative_path"])
        total += size
        identity = "MATCH" if actual == entry["git_object_id"] else "MISMATCH"
        mismatch += identity == "MISMATCH"
        rows.append({**entry, "byte_count": size, "sha256": sha,
                     "actual_git_blob_id": actual, "identity_status": identity})
    return {"repository": repo.name, "commit": state["commit"], "tree": state["tree"],
            "clean": state["clean"], "tracked_entry_count": len(entries),
            "manifested_non_gt_entries": len(rows),
            "excluded_ground_truth_entries": excluded,
            "git_blob_mismatch_count": mismatch, "total_non_gt_bytes": total,
            "manifest_sha256": impl.csha(rows), "rows": rows}


def opaque_manifest(root: Path) -> dict[str, Any]:
    expected = {r["relative_path"]: r for r in impl.tree_entries(root)
                if r["object_type"] == "blob"}
    observed: dict[str, dict[str, Any]] = {}
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in sorted(files):
            path = Path(current) / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                continue
            size, sha = impl.hash_file(path)
            observed[rel] = {"byte_count": size, "sha256": sha,
                             "git_blob_id": normalized_blob_id(root, rel)}
    rows = []
    for rel, meta in sorted(expected.items()):
        obs = observed.get(rel)
        actual = obs.get("git_blob_id") if obs else None
        identity = "MATCH" if actual == meta["git_object_id"] else "MISMATCH"
        rows.append({"asset_id": "GROUND_TRUTH", "relative_path": rel,
                     "file_mode": meta["file_mode"],
                     "byte_count": obs.get("byte_count") if obs else None,
                     "sha256": obs.get("sha256") if obs else None,
                     "git_blob_id": actual, "identity_status": identity,
                     "qualification_status": "REQUALIFIED" if identity == "MATCH" else "BLOCKED"})
    state = impl.git_state(root)
    missing = set(expected).difference(observed)
    extra = set(observed).difference(expected)
    mismatch = sum(r["identity_status"] != "MATCH" for r in rows)
    qualified = (state["commit"] == impl.GT_COMMIT and state["tree"] == impl.GT_TREE
                 and state["clean"] and not missing and not extra and mismatch == 0)
    return {"state": state, "rows": rows, "manifest_sha256": impl.csha(rows),
            "qualified": qualified, "missing": len(missing),
            "extra": len(extra), "mismatch": mismatch}


impl.source_manifest = source_manifest
impl.opaque_manifest = opaque_manifest

if __name__ == "__main__":
    raise SystemExit(impl.main())
