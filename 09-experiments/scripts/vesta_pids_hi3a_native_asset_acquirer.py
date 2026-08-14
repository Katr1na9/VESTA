#!/usr/bin/env python3
"""HI3A official-asset acquisition and byte-integrity qualification helpers.

This module is transport/manifest code only.  It never imports project runtime
modules, deserializes checkpoints, parses Ground Truth semantically, or starts
any native pipeline stage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3a-pinned-native-asset-acquisition-integrity-qualification-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1"
REGISTRY = OUT / "required_asset_registry.json"
ORTHRUS_COMMIT = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
ORTHRUS_TREE = "38ad007d037d3ff3577b9e9739a27a59ea2ac39f"
PIDSMAKER_COMMIT = "32602734bc9f896be5fc0f03f0a185c967cd6624"
PIDSMAKER_TREE = "f94d337f855a86a9ad9761a7196ce17db0cc9f09"
GROUND_TRUTH_COMMIT = "012f321f46137650496e639b0ad7e0a66db07a73"
OFFICIAL_REPOSITORIES = {
    "ORTHRUS": "https://github.com/ubc-provenance/orthrus.git",
    "PIDSMAKER": "https://github.com/ubc-provenance/PIDSMaker.git",
    "GROUND_TRUTH": "https://github.com/ProvenanceAnalytics/ground-truth.git",
}
EXPECTED_REPOSITORIES = {
    "ORTHRUS": (ORTHRUS_COMMIT, ORTHRUS_TREE),
    "PIDSMAKER": (PIDSMAKER_COMMIT, PIDSMAKER_TREE),
}
MAX_ATTEMPTS_PER_OFFICIAL_ENDPOINT = 3
FORBIDDEN_OPERATIONS = {
    "PARSE_GROUND_TRUTH_LABELS",
    "RUN_ORTHRUS",
    "RUN_PIDSMAKER",
    "DESERIALIZE_CHECKPOINT",
    "MODEL_INFERENCE",
    "NATIVE_PREPROCESSING",
    "NATIVE_RECONSTRUCTION",
    "BASELINE_METRICS",
    "HI2_REAL_PATH_ADAPTER",
}


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git_blob_id(path: Path) -> str:
    size = path.stat().st_size
    digest = hashlib.sha1()
    digest.update(f"blob {size}\0".encode("ascii"))
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def validate_entry_pins(pins: list[dict[str, Any]], root: Path = ROOT) -> dict[str, Any]:
    rows = []
    for pin in pins:
        path = root / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    all_match = bool(rows) and all(row["status"] == "MATCH" for row in rows)
    return {
        "all_match": all_match,
        "pin_count": len(rows),
        "mismatch_count": sum(row["status"] != "MATCH" for row in rows),
        "gate": "PASS" if all_match else "FAIL_ENTRY_PIN_MISMATCH",
        "rows": rows,
    }


def validate_repository_url(url: str, repository: str) -> dict[str, Any]:
    expected = OFFICIAL_REPOSITORIES[repository.upper()]
    normalized = url.rstrip("/").lower()
    valid = normalized in {expected.rstrip("/").lower(), expected.removesuffix(".git").rstrip("/").lower()}
    return {"status": "PASS" if valid else "REJECT", "expected": expected, "observed": url}


def qualify_checkout_state(state: dict[str, Any], repository: str) -> dict[str, Any]:
    name = repository.upper()
    expected_commit, expected_tree = EXPECTED_REPOSITORIES[name]
    reasons: list[str] = []
    if not state.get("valid_head"):
        reasons.append("INVALID_OR_MISSING_HEAD")
    if state.get("valid_head") and state.get("commit") != expected_commit:
        reasons.append(f"WRONG_{name}_COMMIT")
    if state.get("valid_head") and state.get("tree") != expected_tree:
        reasons.append("SOURCE_TREE_IDENTITY_MISMATCH")
    if state.get("valid_head") and not state.get("clean", False):
        reasons.append("DIRTY_CHECKOUT")
    return {"qualified": not reasons, "status": "QUALIFIED" if not reasons else "REJECT", "reason_codes": reasons, "state": state}


def qualify_submodules(rows: list[dict[str, Any]]) -> dict[str, Any]:
    failures = [row for row in rows if row.get("required") and (not row.get("present") or row.get("commit") != row.get("expected_commit"))]
    return {"complete": not failures, "qualified": len(rows) - len(failures), "required": len(rows), "failures": failures}


def detect_lfs_pointer(data: bytes) -> dict[str, Any]:
    is_pointer = data.startswith(b"version https://git-lfs.github.com/spec/v1\n") and b"oid sha256:" in data
    return {"is_lfs_pointer": is_pointer, "resolved": not is_pointer}


def cadets_completeness(rows: list[dict[str, Any]], required: int = 9) -> dict[str, Any]:
    qualified = sum(bool(row.get("qualified")) for row in rows)
    acquired = sum(bool(row.get("acquired", row.get("qualified"))) for row in rows)
    quarantined = sum(row.get("disposition") == "QUARANTINE" for row in rows)
    return {"required": required, "acquired": acquired, "qualified": qualified, "quarantined": quarantined, "complete": qualified == required and len(rows) == required}


def detect_registry_collisions(rows: list[dict[str, Any]]) -> dict[str, Any]:
    paths: set[str] = set()
    objects: set[str] = set()
    collisions: list[str] = []
    for row in rows:
        path = str(row.get("path", ""))
        object_id = str(row.get("object_id", ""))
        if path and path in paths:
            collisions.append(f"PATH:{path}")
        if object_id and object_id in objects:
            collisions.append(f"OBJECT:{object_id}")
        paths.add(path)
        objects.add(object_id)
    return {"status": "PASS" if not collisions else "REJECT", "collisions": collisions}


def qualify_integrity(expected: str, actual: str) -> dict[str, Any]:
    match = expected == actual
    return {"match": match, "disposition": "QUALIFIED" if match else "QUARANTINE"}


def classify_download(exit_code: int, bytes_received: int, expected_complete: bool) -> dict[str, Any]:
    complete = exit_code == 0 and expected_complete and bytes_received > 0
    return {"present": complete, "disposition": "STAGING_COMPLETE" if complete else "STAGING_PARTIAL", "bytes_received": bytes_received}


def checkpoint_status(present: bool, official_identity_match: bool) -> dict[str, Any]:
    qualified = present and official_identity_match
    return {"qualified": qualified, "gate": "PASS" if qualified else "BLOCKED_OFFICIAL_CHECKPOINT_UNAVAILABLE"}


def validate_checkpoint_source(source_class: str) -> dict[str, Any]:
    allowed = source_class in {"OFFICIAL_GIT_BLOB", "OFFICIAL_RELEASE_ASSET", "OWNER_PROVIDED_WITH_OFFICIAL_IDENTITY_MATCH"}
    return {"status": "PASS" if allowed else "REJECT", "source_class": source_class}


def authorize_operation(operation: str) -> dict[str, Any]:
    allowed = operation not in FORBIDDEN_OPERATIONS
    return {"status": "PASS" if allowed else "REJECT", "operation": operation}


def qualify_official_archive(identity_match: bool, source: str) -> dict[str, Any]:
    official = "official" in source.lower() and "third-party" not in source.lower()
    return {"admissible": bool(identity_match and official), "identity_match": identity_match, "source": source}


def validate_retry_budget(attempts: int) -> dict[str, Any]:
    return {"status": "PASS" if attempts <= MAX_ATTEMPTS_PER_OFFICIAL_ENDPOINT else "REJECT", "attempts": attempts, "maximum": MAX_ATTEMPTS_PER_OFFICIAL_ENDPOINT}


def compare_manifests(first: Any, second: Any) -> dict[str, Any]:
    match = canonical_bytes(first) == canonical_bytes(second)
    return {"status": "BYTE_EXACT_MANIFEST_MATCH" if match else "MISMATCH", "match": match}


def validate_immutable_hash(before: str, after: str, ledger: str) -> dict[str, Any]:
    match = before == after
    return {"status": "PASS" if match else "REJECT", "reason_codes": [] if match else [f"{ledger.upper()}_MUTATION_DETECTED"]}


def validate_dataset_source(source_class: str, target: str) -> dict[str, Any]:
    allowed = target == "CADETS_E3" and source_class in {"OFFICIAL_DOCUMENTED_DATA_ENDPOINT", "OWNER_PROVIDED_WITH_OFFICIAL_IDENTITY_MATCH"}
    return {"status": "PASS" if allowed else "REJECT", "source_class": source_class, "target": target}


def inspect_git_checkout(path: Path) -> dict[str, Any]:
    state: dict[str, Any] = {"path": path.as_posix(), "valid_head": False, "commit": None, "tree": None, "clean": None, "remote_url": None, "error": None}
    try:
        commit = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        tree = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD^{tree}"], capture_output=True, text=True, check=True).stdout.strip()
        status_text = subprocess.run(["git", "-C", str(path), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout
        remote = subprocess.run(["git", "-C", str(path), "remote", "get-url", "origin"], capture_output=True, text=True, check=True).stdout.strip()
        state.update({"valid_head": True, "commit": commit, "tree": tree, "clean": not status_text.strip(), "remote_url": remote})
    except (OSError, subprocess.CalledProcessError) as exc:
        state["error"] = (getattr(exc, "stderr", None) or str(exc)).strip()
    return state


def source_tree_manifest(path: Path) -> list[dict[str, Any]]:
    rows = []
    for file_path in sorted((p for p in path.rglob("*") if p.is_file() and ".git" not in p.parts), key=lambda p: p.relative_to(path).as_posix()):
        mode = stat.S_IMODE(file_path.stat().st_mode)
        rows.append({"path": file_path.relative_to(path).as_posix(), "file_mode": oct(mode), "bytes": file_path.stat().st_size, "sha256": file_hash(file_path), "git_blob_id": git_blob_id(file_path)})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args()
    if args.self_check:
        gov = load(GOV)
        pins = validate_entry_pins(gov["entry_pins"])
        registry = load(REGISTRY)
        return 0 if pins["all_match"] and registry["N_CADETS_E3_REQUIRED_OBJECTS"] == 9 else 1
    parser.error("use --self-check; acquisition/finalization is invoked by the sealed HI3A procedure")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
