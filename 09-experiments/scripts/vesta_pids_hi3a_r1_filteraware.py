#!/usr/bin/env python3
"""Git checkout-filter-aware identity helpers for HI3A-R1.

Only local ``git hash-object --path`` is used; it emits object IDs, never file
content. Ground Truth remains an opaque binary/metadata surface.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any


def normalized_blob_id(repo: Path, path: Path, relative_path: str, classification: str, trace: Any | None) -> str:
    args = ["hash-object", f"--path={relative_path}", relative_path]
    proc = subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if trace:
        trace.process("git", args, repo, classification, True, "LOCAL_FILTER_AWARE_OBJECT_ID_LOOKUP", len(proc.stdout), len(proc.stderr))
    if proc.returncode:
        raise RuntimeError("GIT_FILTER_AWARE_OBJECT_ID_FAILURE")
    return proc.stdout.decode("ascii").strip()


def source_tree_manifest(repo: Path, gt: Any, trace: Any, core: Any) -> dict[str, Any]:
    state = core.inspect_git(repo, trace, "NON_GT")
    entries = core.git_tree_entries(repo, trace, "NON_GT")
    rows = []
    excluded_gt = mismatch = total_bytes = 0
    for entry in entries:
        path = repo / entry["relative_path"]
        if gt.classify_path(path) == "GT_OPAQUE":
            excluded_gt += 1
            continue
        if entry["object_type"] == "commit":
            rows.append({**entry,"identity_status":"SUBMODULE_METADATA_ONLY"})
            continue
        if entry["file_mode"] == "120000":
            actual_blob = core.git_blob_id(path, symlink=True)
            size = len(os.readlink(path).encode("utf-8","surrogateescape"))
            sha = None
        else:
            size, sha = core.file_hash(path)
            actual_blob = normalized_blob_id(repo, path, entry["relative_path"], "NON_GT", trace)
        total_bytes += size
        identity = "MATCH" if actual_blob == entry["git_object_id"] else "MISMATCH"
        mismatch += identity == "MISMATCH"
        rows.append({**entry,"byte_count":size,"sha256":sha,"actual_git_blob_id":actual_blob,"identity_status":identity})
        trace.file("SHA256_OPAQUE_BINARY_STREAM", path, "NON_GT", True, "SOURCE_IDENTITY_RECOMPUTE")
    return {"repository":repo.name,"commit":state["commit"],"tree":state["tree"],"clean":state["clean"],"tracked_entry_count":len(entries),"manifested_non_gt_entries":len(rows),"excluded_ground_truth_entries":excluded_gt,"git_blob_mismatch_count":mismatch,"total_non_gt_bytes":total_bytes,"manifest_sha256":core.canonical_sha256(rows),"rows":rows}


def opaque_tree_qualification(root: Path, handler: Any, core: Any) -> dict[str, Any]:
    state = handler.verify_git_identity(root)
    expected = {r["relative_path"]:r for r in core.git_tree_entries(root,handler.trace,"GT_OPAQUE") if r["object_type"] == "blob"}
    observed = handler.enumerate_metadata(root)
    observed_map = {r["relative_path"]:r for r in observed if r.get("file_type_metadata") == "REGULAR_FILE"}
    rows = []
    for rel, meta in sorted(expected.items()):
        obs = observed_map.get(rel)
        actual = normalized_blob_id(root, root / rel, rel, "GT_OPAQUE", handler.trace) if obs else None
        identity = "MATCH" if actual == meta["git_object_id"] else "MISMATCH"
        rows.append({"asset_id":"GROUND_TRUTH","relative_path":rel,"file_mode":meta["file_mode"],"byte_count":obs.get("byte_count") if obs else None,"sha256":obs.get("sha256") if obs else None,"git_blob_id":actual,"identity_status":identity,"qualification_status":"REQUALIFIED" if identity == "MATCH" else "BLOCKED"})
    missing = sorted(set(expected).difference(observed_map))
    extra = sorted(set(observed_map).difference(expected))
    mismatch = sum(r["identity_status"] != "MATCH" for r in rows)
    return {"git_identity":state,"tracked_file_count":len(expected),"observed_file_count":len(observed_map),"missing_count":len(missing),"extra_count":len(extra),"blob_mismatch_count":mismatch,"manifest_sha256":core.canonical_sha256(rows),"qualified":state["identity_status"] == "MATCH" and not missing and not extra and mismatch == 0,"rows":rows}
