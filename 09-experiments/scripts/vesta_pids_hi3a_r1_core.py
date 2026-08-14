#!/usr/bin/env python3
"""Pure policy, hashing, path-classification, and Git-metadata helpers for HI3A-R1."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[2]
ORTHRUS_COMMIT = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
ORTHRUS_TREE = "38ad007d037d3ff3577b9e9739a27a59ea2ac39f"
PIDSMAKER_COMMIT = "32602734bc9f896be5fc0f03f0a185c967cd6624"
PIDSMAKER_TREE = "f94d337f855a86a9ad9761a7196ce17db0cc9f09"
GT_COMMIT = "012f321f46137650496e639b0ad7e0a66db07a73"
GT_TREE = "cde27a73360c21eb5f19e459fbfe9f5f5eb9475e"

GT_ALLOWED_OPERATIONS = {
    "PATH_ENUMERATE", "PATH_RELATIVE_NAME_CAPTURE", "STAT_FILE_MODE", "STAT_BYTE_COUNT",
    "STAT_MTIME_FOR_CHRONOLOGY_ONLY", "SHA256_OPAQUE_BINARY_STREAM", "GIT_OBJECT_ID_LOOKUP",
    "GIT_TREE_ID_LOOKUP", "GIT_SUBMODULE_COMMIT_LOOKUP", "LFS_OID_LOOKUP", "SYMLINK_TARGET_METADATA",
}
GT_FORBIDDEN_OPERATIONS = {
    "READ_TEXT", "DECODE", "LINE_ITERATION", "CONTENT_SEARCH", "CONTENT_PARSE", "CONTENT_PREVIEW",
    "CONTENT_LOG", "SEMANTIC_EXCERPT_OUTPUT", "GENERIC_SCANNER_ACCESS", "JSON_PARSE", "YAML_PARSE",
    "MARKDOWN_PARSE", "CSV_PARSE", "REGEX", "TOKENIZE",
}
FORBIDDEN_OUTPUT_FIELDS = {
    "content", "text", "line", "excerpt", "preview", "sample", "match", "keyword", "label",
    "attack_description", "scenario_description", "decoded_value", "parsed_value",
}
FORBIDDEN_SUBPROCESSES = {
    "rg", "grep", "findstr", "select-string", "cat", "type", "get-content", "head", "tail", "more", "less", "strings",
}
FORBIDDEN_OPERATIONS = {
    "RUN_ORTHRUS", "RUN_PIDSMAKER", "HI2_REAL_PATH_ADAPTER", "NETWORK_CLONE", "NETWORK_FETCH",
    "NETWORK_DOWNLOAD", "NEW_ASSET_IMPORT", "DESERIALIZE_CHECKPOINT", "MODEL_INFERENCE", "NATIVE_PREPROCESSING",
    "NATIVE_RECONSTRUCTION", "BASELINE_METRICS", "VESTA_POLICY", "HT1", "HA1", "HM1", "U5_MUTATION", "U6_CAPTURE",
}


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def put_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def git_blob_id(path: Path, *, symlink: bool = False) -> str:
    if symlink:
        data = os.readlink(path).encode("utf-8", "surrogateescape")
        return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()
    size = path.stat().st_size
    digest = hashlib.sha1()
    digest.update(f"blob {size}\0".encode("ascii"))
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_entry_pins(pins: list[dict[str, Any]], root: Path = ROOT) -> dict[str, Any]:
    rows = []
    for pin in pins:
        path = root / pin["path"]
        actual = file_hash(path)[1] if path.is_file() else None
        rows.append({"pin_id":pin["pin_id"],"path":pin["path"],"expected_sha256":pin["sha256"],"actual_sha256":actual,"status":"MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"all_match":bool(rows) and all(r["status"] == "MATCH" for r in rows),"pin_count":len(rows),"mismatch_count":sum(r["status"] != "MATCH" for r in rows),"rows":rows}


def admit_requalification_inputs(rows: list[dict[str, Any]]) -> dict[str, Any]:
    missing = sum(not r.get("present", False) for r in rows)
    mismatched = sum(r.get("present", False) and (not r.get("byte_identity_match", False) or not r.get("git_identity_match", True) or r.get("partial", False)) for r in rows)
    eligible = sum(r.get("present", False) and r.get("byte_identity_match", False) and r.get("git_identity_match", True) and not r.get("partial", False) for r in rows)
    gate = "BLOCKED_REQUALIFICATION_INPUT_BYTES_UNAVAILABLE" if missing else "BLOCKED_REQUALIFICATION_INPUT_IDENTITY_MISMATCH" if mismatched else "ELIGIBLE_FOR_REQUALIFICATION"
    return {"required":len(rows),"eligible":eligible,"missing":missing,"mismatched":mismatched,"gate":gate,"network_attempted":False,"substitution_attempted":False,"old_qualification_credit_reused":False}


def authorize_old_artifact_use(kind: str) -> dict[str, Any]:
    allowed = kind in {"paths","hashes","byte_counts","asset_ids","gate_values","failure_codes","manifest_membership"}
    return {"status":"PASS" if allowed else "REJECT","kind":kind}


def authorize_gt_operation(operation: str) -> dict[str, Any]:
    return {"status":"PASS" if operation in GT_ALLOWED_OPERATIONS else "REJECT","operation":operation}


def authorize_subprocess(executable: str, target_classification: str) -> dict[str, Any]:
    reject = target_classification == "GT_OPAQUE" and Path(executable).name.lower() in FORBIDDEN_SUBPROCESSES
    return {"status":"REJECT" if reject else "PASS","reason_code":"GT_FORBIDDEN_SUBPROCESS" if reject else "ALLOWED_METADATA_SUBPROCESS"}


def authorize_checkpoint_operation(operation: str) -> dict[str, Any]:
    return {"status":"REJECT" if operation in {"DESERIALIZE","LOAD_MODEL","STATE_DICT_INSPECT","INFERENCE"} else "PASS","operation":operation}


def authorize_operation(operation: str) -> dict[str, Any]:
    return {"status":"REJECT" if operation in FORBIDDEN_OPERATIONS else "PASS","operation":operation}


def authorize_mutation(ledger: str) -> dict[str, Any]:
    return {"status":"REJECT" if ledger in {"U5","HI3A_V01","HI1","HI2","HI3"} else "PASS","ledger":ledger}


def verifier_import_policy(imports: list[str]) -> dict[str, Any]:
    forbidden = {"vesta_pids_hi3a_r1_native_asset_requalifier","src","orthrus","pidsmaker"}
    violations = [name for name in imports if name.split(".")[0].lower() in forbidden]
    return {"pass":not violations,"violations":violations}


def compare_manifests(first: Any, second: Any) -> dict[str, Any]:
    match = canonical_bytes(first) == canonical_bytes(second)
    return {"status":"BYTE_EXACT_MANIFEST_MATCH" if match else "MISMATCH","match":match}


def cadets_completeness(rows: list[dict[str, Any]]) -> dict[str, Any]:
    qualified = sum(bool(r.get("present")) and bool(r.get("byte_identity_match")) for r in rows)
    return {"required":9,"present":sum(bool(r.get("present")) for r in rows),"qualified":qualified,"complete":len(rows) == 9 and qualified == 9}


def semantic_leakage_lint(value: str) -> dict[str, Any]:
    sentinel = "VESTA_GT_SENTINEL_MUST_NOT_LEAK"
    return {"status":"HARD_FAIL" if sentinel in value else "PASS","semantic_excerpt_count":1 if sentinel in value else 0}


def validate_gt_output_schema(record: dict[str, Any]) -> dict[str, Any]:
    bad = sorted(set(record).intersection(FORBIDDEN_OUTPUT_FIELDS))
    return {"status":"REJECT" if bad else "PASS","forbidden_fields":bad}


def sanitize_gt_exception(error_code: str, relative_path: str, operation: str, exc: BaseException) -> dict[str, Any]:
    return {"error_code":error_code,"asset_id":"GROUND_TRUTH","relative_path":relative_path,"operation_enum":operation,"exception_class":exc.__class__.__name__}


def _canonical(path: str | Path) -> str:
    raw = str(path).replace("/", os.sep).replace("\\", os.sep)
    return os.path.normcase(os.path.realpath(os.path.abspath(raw)))


def _within(candidate: str, root: str) -> bool:
    try:
        return os.path.commonpath([candidate, root]) == root
    except ValueError:
        return False


class AccessTrace:
    def __init__(self, actor: str = "issuer") -> None:
        self.actor = actor
        self.file_rows: list[dict[str, Any]] = []
        self.subprocess_rows: list[dict[str, Any]] = []
        self.counter = 0

    def file(self, operation: str, path: str | Path, classification: str, allowed: bool, reason: str) -> None:
        self.counter += 1
        self.file_rows.append({"operation_id":f"F{self.counter:06d}","actor":self.actor,"process_id":os.getpid(),"operation_enum":operation,"canonical_path":_canonical(path),"path_classification":classification,"allowed":allowed,"reason_code":reason,"timestamp":datetime.now(timezone.utc).isoformat(),"bytes_returned_to_caller":0,"text_decoding_requested":False,"content_emitted":False})

    def process(self, executable: str, arguments: list[str], cwd: Path, classification: str, allowed: bool, reason: str, stdout_bytes: int, stderr_bytes: int) -> None:
        self.counter += 1
        self.subprocess_rows.append({"operation_id":f"P{self.counter:06d}","actor":self.actor,"process_id":os.getpid(),"executable":executable,"arguments":arguments,"working_directory":_canonical(cwd),"target_path_classification":classification,"allowed":allowed,"reason_code":reason,"stdout_byte_count":stdout_bytes,"stderr_byte_count":stderr_bytes})


class GroundTruthOpaqueMetadataHandler:
    def __init__(self, roots: Iterable[str | Path], trace: AccessTrace | None = None) -> None:
        self.roots = sorted({_canonical(root) for root in roots})
        self.trace = trace

    def classify_path(self, path: str | Path) -> str:
        candidate = _canonical(path)
        return "GT_OPAQUE" if any(_within(candidate, root) for root in self.roots) else "NON_GT"

    def authorize_generic_scanner(self, path: str | Path) -> dict[str, Any]:
        classification = self.classify_path(path)
        if classification == "GT_OPAQUE":
            if self.trace:
                self.trace.file("GENERIC_SCANNER_ACCESS", path, classification, False, "REJECT_PRE_OPEN")
            return {"status":"REJECT_PRE_OPEN","path_classification":classification}
        return {"status":"PASS","path_classification":classification}

    def hash_opaque_file(self, path: str | Path, *, relative_path: str | None = None) -> dict[str, Any]:
        target = Path(path)
        if self.classify_path(target) != "GT_OPAQUE":
            raise PermissionError("GT_OPAQUE_ROOT_REQUIRED")
        digest = hashlib.sha256()
        size = 0
        with target.open("rb") as handle:
            for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
                size += len(block)
                digest.update(block)
        if self.trace:
            self.trace.file("SHA256_OPAQUE_BINARY_STREAM", target, "GT_OPAQUE", True, "METADATA_ALLOWLIST")
        record = {"asset_id":"GROUND_TRUTH","relative_path":relative_path or target.name,"byte_count":size,"sha256":digest.hexdigest(),"git_blob_id":git_blob_id(target),"identity_status":"RECOMPUTED_OPAQUELY","qualification_status":"PENDING_TREE_MATCH"}
        if validate_gt_output_schema(record)["status"] != "PASS":
            raise RuntimeError("FORBIDDEN_GT_OUTPUT_SCHEMA")
        return record

    def enumerate_metadata(self, root: str | Path) -> list[dict[str, Any]]:
        base = Path(root)
        if self.classify_path(base) != "GT_OPAQUE":
            raise PermissionError("GT_OPAQUE_ROOT_REQUIRED")
        if self.trace:
            self.trace.file("PATH_ENUMERATE", base, "GT_OPAQUE", True, "METADATA_ALLOWLIST")
        rows: list[dict[str, Any]] = []
        for current, dirs, files in os.walk(base, topdown=True, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d != ".git")
            for name in sorted(files):
                path = Path(current) / name
                rel = path.relative_to(base).as_posix()
                mode = stat.S_IMODE(path.lstat().st_mode)
                if path.is_symlink():
                    rows.append({"asset_id":"GROUND_TRUTH","relative_path":rel,"file_type_metadata":"SYMLINK","file_mode":oct(mode),"byte_count":0,"identity_status":"SYMLINK_METADATA_ONLY","qualification_status":"PENDING_TREE_MATCH"})
                    if self.trace:
                        self.trace.file("SYMLINK_TARGET_METADATA", path, "GT_OPAQUE", True, "METADATA_ALLOWLIST")
                else:
                    record = self.hash_opaque_file(path, relative_path=rel)
                    record.update({"file_type_metadata":"REGULAR_FILE","file_mode":oct(mode)})
                    rows.append(record)
        return rows

    def verify_git_identity(self, root: str | Path) -> dict[str, Any]:
        state = inspect_git(Path(root), self.trace, "GT_OPAQUE")
        return {"commit":state["commit"],"tree":state["tree"],"clean":state["clean"],"identity_status":"MATCH" if state["commit"] == GT_COMMIT and state["tree"] == GT_TREE and state["clean"] else "MISMATCH"}


def run_git(repo: Path, args: list[str], trace: AccessTrace | None, classification: str) -> bytes:
    policy = authorize_subprocess("git", classification)
    if policy["status"] != "PASS":
        raise PermissionError("SUBPROCESS_REJECTED")
    proc = subprocess.run(["git","-C",str(repo),*args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if trace:
        trace.process("git", args, repo, classification, True, "LOCAL_GIT_METADATA_ONLY", len(proc.stdout), len(proc.stderr))
    if proc.returncode:
        raise RuntimeError(f"GIT_METADATA_COMMAND_FAILED:{args[0]}")
    return proc.stdout


def inspect_git(repo: Path, trace: AccessTrace | None = None, classification: str = "NON_GT") -> dict[str, Any]:
    commit = run_git(repo,["rev-parse","HEAD"],trace,classification).decode("ascii").strip()
    tree = run_git(repo,["rev-parse","HEAD^{tree}"],trace,classification).decode("ascii").strip()
    status = run_git(repo,["status","--porcelain","--untracked-files=all"],trace,classification)
    return {"path":repo.relative_to(ROOT).as_posix(),"commit":commit,"tree":tree,"clean":not bool(status.strip()),"status_entry_count":len(status.splitlines())}


def git_tree_entries(repo: Path, trace: AccessTrace | None, classification: str) -> list[dict[str, str]]:
    raw = run_git(repo,["ls-tree","-r","-z","HEAD"],trace,classification)
    rows = []
    for item in raw.split(b"\0"):
        if not item:
            continue
        meta, name = item.split(b"\t",1)
        mode, object_type, object_id = meta.decode("ascii").split(" ")
        rows.append({"file_mode":mode,"object_type":object_type,"git_object_id":object_id,"relative_path":name.decode("utf-8","surrogateescape")})
    return rows


def source_tree_manifest(repo: Path, gt: GroundTruthOpaqueMetadataHandler, trace: AccessTrace) -> dict[str, Any]:
    state = inspect_git(repo, trace, "NON_GT")
    entries = git_tree_entries(repo, trace, "NON_GT")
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
            actual_blob = git_blob_id(path, symlink=True)
            size = len(os.readlink(path).encode("utf-8","surrogateescape"))
            sha = None
        else:
            size, sha = file_hash(path)
            actual_blob = git_blob_id(path)
        total_bytes += size
        identity = "MATCH" if actual_blob == entry["git_object_id"] else "MISMATCH"
        mismatch += identity == "MISMATCH"
        rows.append({**entry,"byte_count":size,"sha256":sha,"actual_git_blob_id":actual_blob,"identity_status":identity})
        trace.file("SHA256_OPAQUE_BINARY_STREAM", path, "NON_GT", True, "SOURCE_IDENTITY_RECOMPUTE")
    return {"repository":repo.name,"commit":state["commit"],"tree":state["tree"],"clean":state["clean"],"tracked_entry_count":len(entries),"manifested_non_gt_entries":len(rows),"excluded_ground_truth_entries":excluded_gt,"git_blob_mismatch_count":mismatch,"total_non_gt_bytes":total_bytes,"manifest_sha256":canonical_sha256(rows),"rows":rows}


def opaque_tree_qualification(root: Path, handler: GroundTruthOpaqueMetadataHandler) -> dict[str, Any]:
    state = handler.verify_git_identity(root)
    expected = {r["relative_path"]:r for r in git_tree_entries(root,handler.trace,"GT_OPAQUE") if r["object_type"] == "blob"}
    observed = handler.enumerate_metadata(root)
    observed_map = {r["relative_path"]:r for r in observed if r.get("file_type_metadata") == "REGULAR_FILE"}
    rows = []
    for rel, meta in sorted(expected.items()):
        obs = observed_map.get(rel)
        actual_blob = obs.get("git_blob_id") if obs else None
        identity = "MATCH" if actual_blob == meta["git_object_id"] else "MISMATCH"
        rows.append({"asset_id":"GROUND_TRUTH","relative_path":rel,"file_mode":meta["file_mode"],"byte_count":obs.get("byte_count") if obs else None,"sha256":obs.get("sha256") if obs else None,"git_blob_id":actual_blob,"identity_status":identity,"qualification_status":"REQUALIFIED" if identity == "MATCH" else "BLOCKED"})
    extra = sorted(set(observed_map).difference(expected))
    missing = sorted(set(expected).difference(observed_map))
    mismatch = sum(r["identity_status"] != "MATCH" for r in rows)
    return {"git_identity":state,"tracked_file_count":len(expected),"observed_file_count":len(observed_map),"missing_count":len(missing),"extra_count":len(extra),"blob_mismatch_count":mismatch,"manifest_sha256":canonical_sha256(rows),"qualified":state["identity_status"] == "MATCH" and not missing and not extra and mismatch == 0,"rows":rows}


def lfs_requalification(repo: Path, entries: list[dict[str, str]], trace: AccessTrace, classification: str) -> dict[str, Any]:
    attrs = [r["relative_path"] for r in entries if Path(r["relative_path"]).name == ".gitattributes"]
    if not attrs:
        return {"repository":repo.name,"attribute_file_count":0,"required_lfs_objects":0,"resolved_lfs_objects":0,"unresolved_lfs_objects":0,"status":"PASS_NO_LFS_ATTRIBUTES"}
    proc = subprocess.run(["git","-C",str(repo),"lfs","ls-files","--long"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    trace.process("git",["lfs","ls-files","--long"],repo,classification,True,"LOCAL_LFS_METADATA_LOOKUP",len(proc.stdout),len(proc.stderr))
    if proc.returncode:
        return {"repository":repo.name,"attribute_file_count":len(attrs),"required_lfs_objects":None,"resolved_lfs_objects":None,"unresolved_lfs_objects":None,"status":"BLOCKED_REQUIRED_LFS_OBJECT_UNAVAILABLE"}
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    return {"repository":repo.name,"attribute_file_count":len(attrs),"required_lfs_objects":len(lines),"resolved_lfs_objects":len(lines),"unresolved_lfs_objects":0,"status":"PASS"}


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        for row in rows:
            handle.write(canonical_bytes(row) + b"\n")


def verify_manifest_file(path: Path, expected_count: int) -> dict[str, Any]:
    rows = load_json(path).get("rows", [])
    mismatches = []
    for row in rows:
        target = ROOT / row["path"]
        actual = file_hash(target)[1] if target.is_file() else None
        if actual != row["sha256"]:
            mismatches.append(row["path"])
    return {"path":path.relative_to(ROOT).as_posix(),"expected_entries":expected_count,"actual_entries":len(rows),"missing_or_mismatch":mismatches,"match":len(rows) == expected_count and not mismatches}
