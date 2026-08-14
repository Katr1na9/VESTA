#!/usr/bin/env python3
"""Independent second-pass verifier for HI3A-R1.

This module does not import the issuer, its core, ORTHRUS, PIDSMaker, or any
project runtime. Ground Truth files are opened only as opaque binary streams.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1"
OLD = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3a-r1-ground-truth-nonread-native-asset-requalification-v0.1.json"
ORTHRUS = ROOT / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PIDSMAKER = ROOT / "09-experiments/external/PIDSMaker_32602734bc9f896be5fc0f03f0a185c967cd6624"
GT_REPO = ROOT / "09-experiments/external/ORTHRUS_GROUND_TRUTH"
CADETS = ROOT / "09-experiments/external/CADETS_E3"
CHECKPOINT = ROOT / "09-experiments/external/ORTHRUS_CHECKPOINTS/CADETS_E3.pkl"
GT_COMMIT = "012f321f46137650496e639b0ad7e0a66db07a73"
GT_TREE = "cde27a73360c21eb5f19e459fbfe9f5f5eb9475e"
FORBIDDEN_FIELDS = {"content","text","line","excerpt","preview","sample","match","keyword","label","attack_description","scenario_description","decoded_value","parsed_value"}
FORBIDDEN_EXECUTABLES = {"rg","grep","findstr","select-string","cat","type","get-content","head","tail","more","less","strings"}


def cbytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def csha(value: Any) -> str:
    return hashlib.sha256(cbytes(value)).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.write_bytes(cbytes(value) + b"\n")


def hash_file(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def blob_id(path: Path, symlink: bool = False) -> str:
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


def canon(path: str | Path) -> str:
    raw = str(path).replace("/", os.sep).replace("\\", os.sep)
    return os.path.normcase(os.path.realpath(os.path.abspath(raw)))


def inside(path: str | Path, root: str | Path) -> bool:
    try:
        return os.path.commonpath([canon(path), canon(root)]) == canon(root)
    except ValueError:
        return False


def git(repo: Path, args: list[str]) -> bytes:
    proc = subprocess.run(["git","-C",str(repo),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if proc.returncode:
        raise RuntimeError(f"LOCAL_GIT_METADATA_FAILURE:{args[0]}")
    return proc.stdout


def git_state(repo: Path) -> dict[str, Any]:
    return {"commit":git(repo,["rev-parse","HEAD"]).decode("ascii").strip(),"tree":git(repo,["rev-parse","HEAD^{tree}"]).decode("ascii").strip(),"clean":not bool(git(repo,["status","--porcelain","--untracked-files=all"]).strip())}


def tree_entries(repo: Path) -> list[dict[str, str]]:
    rows = []
    for item in git(repo,["ls-tree","-r","-z","HEAD"]).split(b"\0"):
        if not item:
            continue
        meta, name = item.split(b"\t",1)
        mode, kind, object_id = meta.decode("ascii").split(" ")
        rows.append({"file_mode":mode,"object_type":kind,"git_object_id":object_id,"relative_path":name.decode("utf-8","surrogateescape")})
    return rows


def source_manifest(repo: Path, gt_roots: list[Path]) -> dict[str, Any]:
    state = git_state(repo)
    entries = tree_entries(repo)
    rows = []
    excluded = mismatch = total = 0
    for entry in entries:
        path = repo / entry["relative_path"]
        if any(inside(path, root) for root in gt_roots):
            excluded += 1
            continue
        if entry["object_type"] == "commit":
            rows.append({**entry,"identity_status":"SUBMODULE_METADATA_ONLY"})
            continue
        if entry["file_mode"] == "120000":
            actual = blob_id(path, True)
            size = len(os.readlink(path).encode("utf-8","surrogateescape"))
            sha = None
        else:
            size, sha = hash_file(path)
            actual = blob_id(path)
        total += size
        identity = "MATCH" if actual == entry["git_object_id"] else "MISMATCH"
        mismatch += identity == "MISMATCH"
        rows.append({**entry,"byte_count":size,"sha256":sha,"actual_git_blob_id":actual,"identity_status":identity})
    return {"repository":repo.name,"commit":state["commit"],"tree":state["tree"],"clean":state["clean"],"tracked_entry_count":len(entries),"manifested_non_gt_entries":len(rows),"excluded_ground_truth_entries":excluded,"git_blob_mismatch_count":mismatch,"total_non_gt_bytes":total,"manifest_sha256":csha(rows),"rows":rows}


def opaque_manifest(root: Path) -> dict[str, Any]:
    expected = {r["relative_path"]:r for r in tree_entries(root) if r["object_type"] == "blob"}
    observed: dict[str, dict[str, Any]] = {}
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in sorted(files):
            path = Path(current) / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                continue
            size, sha = hash_file(path)
            observed[rel] = {"byte_count":size,"sha256":sha,"git_blob_id":blob_id(path)}
    rows = []
    for rel, meta in sorted(expected.items()):
        obs = observed.get(rel)
        actual = obs.get("git_blob_id") if obs else None
        identity = "MATCH" if actual == meta["git_object_id"] else "MISMATCH"
        rows.append({"asset_id":"GROUND_TRUTH","relative_path":rel,"file_mode":meta["file_mode"],"byte_count":obs.get("byte_count") if obs else None,"sha256":obs.get("sha256") if obs else None,"git_blob_id":actual,"identity_status":identity,"qualification_status":"REQUALIFIED" if identity == "MATCH" else "BLOCKED"})
    state = git_state(root)
    missing = set(expected).difference(observed)
    extra = set(observed).difference(expected)
    mismatch = sum(r["identity_status"] != "MATCH" for r in rows)
    qualified = state["commit"] == GT_COMMIT and state["tree"] == GT_TREE and state["clean"] and not missing and not extra and mismatch == 0
    return {"state":state,"rows":rows,"manifest_sha256":csha(rows),"qualified":qualified,"missing":len(missing),"extra":len(extra),"mismatch":mismatch}


def verify_pins() -> bool:
    gov = load(GOV)
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        if not path.is_file() or hash_file(path)[1] != pin["sha256"]:
            return False
    return True


def main() -> int:
    issuer_registry = load(OUT / "requalification_input_registry.json")["rows"]
    issuer_orthrus = load(OUT / "orthrus_source_tree_manifest.json")
    issuer_pids = load(OUT / "pidsmaker_source_tree_manifest.json")
    issuer_gt = load(OUT / "ground_truth_opaque_metadata_manifest.json")
    gt_roots = [GT_REPO, ORTHRUS / "Ground_Truth", PIDSMAKER / "Ground_Truth"]

    print("R1_REPLAY source manifests", flush=True)
    replay_orthrus = source_manifest(ORTHRUS, gt_roots)
    replay_pids = source_manifest(PIDSMAKER, gt_roots)
    print("R1_REPLAY opaque GT metadata", flush=True)
    replay_gt = opaque_manifest(GT_REPO)

    replay_rows = []
    by_id = {r["asset_id"]:r for r in issuer_registry}
    for asset_id, manifest in [("A1_ORTHRUS_CHECKOUT",replay_orthrus),("A2_PIDSMAKER_CHECKOUT",replay_pids)]:
        old = by_id[asset_id]
        replay_rows.append({"asset_id":asset_id,"current_local_path":old["current_local_path"],"current_byte_count":manifest["total_non_gt_bytes"],"current_sha256":manifest["manifest_sha256"],"git_object_or_tree_id_if_applicable":manifest["tree"],"present":True,"byte_identity_match":manifest["clean"] and manifest["git_blob_mismatch_count"] == 0,"git_identity_match":manifest["tree"] == old["git_object_or_tree_id_if_applicable"],"partial":False})
    old_gt = by_id["A3_A7_ORTHRUS_GROUND_TRUTH_SUBMODULE"]
    replay_rows.append({"asset_id":old_gt["asset_id"],"current_local_path":old_gt["current_local_path"],"current_byte_count":sum(r.get("byte_count",0) for r in replay_gt["rows"]),"current_sha256":replay_gt["manifest_sha256"],"git_object_or_tree_id_if_applicable":replay_gt["state"]["tree"],"present":True,"byte_identity_match":replay_gt["qualified"],"git_identity_match":replay_gt["state"]["tree"] == GT_TREE,"partial":False})

    cadets_issuer = [r for r in issuer_registry if str(r["asset_id"]).startswith("A5_")]
    for index, old in enumerate(cadets_issuer, 1):
        path = ROOT / old["current_local_path"]
        size, sha = hash_file(path) if path.is_file() else (None,None)
        replay_rows.append({"asset_id":old["asset_id"],"current_local_path":old["current_local_path"],"current_byte_count":size,"current_sha256":sha,"git_object_or_tree_id_if_applicable":old["git_object_or_tree_id_if_applicable"],"present":path.is_file(),"byte_identity_match":size == old["HI3A_v0.1_recorded_byte_count"] and sha == old["HI3A_v0.1_recorded_sha256"],"git_identity_match":True,"partial":False})
        print(f"R1_REPLAY CADETS {index}/9", flush=True)
    old_cp = by_id["A6_ORTHRUS_CADETS_E3_CHECKPOINT"]
    cp_size, cp_sha = hash_file(CHECKPOINT) if CHECKPOINT.is_file() else (None,None)
    cp_blob = blob_id(CHECKPOINT) if CHECKPOINT.is_file() else None
    replay_rows.append({"asset_id":old_cp["asset_id"],"current_local_path":old_cp["current_local_path"],"current_byte_count":cp_size,"current_sha256":cp_sha,"git_object_or_tree_id_if_applicable":cp_blob,"present":CHECKPOINT.is_file(),"byte_identity_match":cp_size == old_cp["HI3A_v0.1_recorded_byte_count"] and cp_sha == old_cp["HI3A_v0.1_recorded_sha256"],"git_identity_match":cp_blob == old_cp["git_object_or_tree_id_if_applicable"],"partial":False})

    issuer_compact = [{k:r.get(k) for k in ["asset_id","current_local_path","current_byte_count","current_sha256","git_object_or_tree_id_if_applicable","present","byte_identity_match","git_identity_match","partial"]} for r in issuer_registry]
    replay_compact = sorted(replay_rows,key=lambda r:r["asset_id"])
    issuer_compact = sorted(issuer_compact,key=lambda r:r["asset_id"])
    manifest_match = cbytes(issuer_compact) == cbytes(replay_compact)
    source_match = issuer_orthrus["manifest_sha256"] == replay_orthrus["manifest_sha256"] and issuer_pids["manifest_sha256"] == replay_pids["manifest_sha256"]
    gt_match = issuer_gt["manifest_sha256"] == replay_gt["manifest_sha256"] and cbytes(issuer_gt["rows"]) == cbytes(replay_gt["rows"])

    file_trace = [json.loads(line) for line in (OUT / "file_access_trace.jsonl").read_text(encoding="utf-8").splitlines() if line]
    proc_trace = [json.loads(line) for line in (OUT / "subprocess_trace.jsonl").read_text(encoding="utf-8").splitlines() if line]
    forbidden_trace = [r for r in proc_trace if r["target_path_classification"] == "GT_OPAQUE" and Path(r["executable"]).name.lower() in FORBIDDEN_EXECUTABLES and r["allowed"]]
    gt_artifacts = [OUT / name for name in ["ground_truth_opaque_metadata_manifest.json","ground_truth_opaque_hash_report.json","ground_truth_git_identity_report.json","ground_truth_nonread_attestation.json","ground_truth_semantic_leakage_report.json","ground_truth_output_schema_report.json"]]
    forbidden_field_hits = []
    for path in gt_artifacts:
        data = load(path)
        stack = [data]
        while stack:
            value = stack.pop()
            if isinstance(value,dict):
                forbidden_field_hits.extend(f"{path.name}:{key}" for key in value if key in FORBIDDEN_FIELDS)
                stack.extend(value.values())
            elif isinstance(value,list):
                stack.extend(value)
    absent_native = all(not (OUT / name).exists() for name in ["native_baseline_metrics.json","native_reconstruction_output.json","hi2_real_path_adapter_output.json","vesta_policy_output.json"])
    checks = {"entry_pins_match":verify_pins(),"asset_manifest_match":manifest_match,"source_manifest_match":source_match,"ground_truth_manifest_match":gt_match,"ground_truth_qualified_opaque":replay_gt["qualified"],"no_forbidden_gt_subprocess":not forbidden_trace,"no_forbidden_gt_output_field":not forbidden_field_hits,"no_native_output":absent_native,"old_failure_package_immutable":verify_pins()}
    passed = all(checks.values())
    replay = {"schema_version":"vesta.pids.hi3a-r1.replay.v0.1","status":"BYTE_EXACT_MANIFEST_MATCH" if passed else "MISMATCH","issuer_manifest_sha256":csha(issuer_compact),"replay_manifest_sha256":csha(replay_compact),"asset_rows":replay_compact,"source_manifest_match":source_match,"ground_truth_manifest_match":gt_match}
    report = {"schema_version":"vesta.pids.hi3a-r1.independent-verifier.v0.1","status":"MATCH" if passed else "MISMATCH","issuer_module_imported":False,"project_runtime_module_imported":False,"old_polluted_output_consumed":False,"network_access_performed":False,"ground_truth_semantic_read":False,"ground_truth_semantic_excerpt_count":0,"checks":checks,"forbidden_trace_count":len(forbidden_trace),"forbidden_output_field_hits":forbidden_field_hits}
    put(OUT / "replay_report.json", replay)
    put(OUT / "independent_verifier_report.json", report)
    print("MATCH" if passed else "MISMATCH", flush=True)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
