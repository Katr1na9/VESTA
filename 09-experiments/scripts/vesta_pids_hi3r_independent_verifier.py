#!/usr/bin/env python3
"""Independent sealed-artifact verifier for blocked HI3R qualification."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1"
ORTHRUS = ROOT / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PIDS = ROOT / "09-experiments/external/PIDSMaker_32602734bc9f896be5fc0f03f0a185c967cd6624"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return proc.stdout.decode("utf-8", "replace").strip() if proc.returncode == 0 else "ERROR"


def verify_manifest(path: Path, expected: int) -> bool:
    data = load(path)
    rows = data.get("rows", data.get("entries", []))
    if len(rows) != expected:
        return False
    for row in rows:
        rel = row.get("path") or row.get("file") or row.get("relative_path")
        target = ROOT / rel
        if not target.is_file() or sha(target) != row["sha256"]:
            return False
        if row.get("bytes") is not None and target.stat().st_size != row["bytes"]:
            return False
    return True


def main() -> int:
    pre_source = load(OUT / "preexecution_source_immutability_report.json")
    compatibility = load(OUT / "compatibility_classification.json")
    stages = load(OUT / "native_stage_execution_ledger.json")
    chronology = load(OUT / "ground_truth_access_chronology.json")
    backflow = load(OUT / "ground_truth_backflow_report.json")
    leakage = load(OUT / "ground_truth_leakage_report.json")
    metrics = load(OUT / "native_baseline_metric_availability_census.json")
    availability = load(OUT / "artifact_availability_census.json")

    orthrus_main = (ORTHRUS / "src/orthrus.py").read_text(encoding="utf-8")
    node_eval = (ORTHRUS / "src/detection/node_evaluation.py").read_text(encoding="utf-8")
    depimpact = (ORTHRUS / "src/attack_reconstruction/tracing_methods/depimpact.py").read_text(encoding="utf-8")
    order_evidence = (orthrus_main.index("evaluation.main(cfg)") < orthrus_main.index("tracing.main(cfg)"))
    semantic_evidence = "get_ground_truth_nids(cfg)" in node_eval and "labelling.get_ground_truth(cfg)" in depimpact

    checks = {
        "HI3A_R1_manifest_64_match": verify_manifest(ROOT / "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json", 64),
        "HI3A_v01_manifest_53_match": verify_manifest(ROOT / "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json", 53),
        "HI3_manifest_45_match": verify_manifest(ROOT / "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json", 45),
        "HI2_manifest_33_match": verify_manifest(ROOT / "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json", 33),
        "ORTHRUS_commit_match": git(ORTHRUS, "rev-parse", "HEAD") == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
        "ORTHRUS_tree_match": git(ORTHRUS, "rev-parse", "HEAD^{tree}") == "38ad007d037d3ff3577b9e9739a27a59ea2ac39f",
        "ORTHRUS_clean": git(ORTHRUS, "status", "--porcelain", "--untracked-files=all") == "",
        "PIDSMaker_commit_match": git(PIDS, "rev-parse", "HEAD") == "32602734bc9f896be5fc0f03f0a185c967cd6624",
        "PIDSMaker_tree_match": git(PIDS, "rev-parse", "HEAD^{tree}") == "f94d337f855a86a9ad9761a7196ce17db0cc9f09",
        "PIDSMaker_clean": git(PIDS, "status", "--porcelain", "--untracked-files=all") == "",
        "source_evidence_hashes_match": all(sha(ORTHRUS / row["path"]) == row["sha256"] for row in pre_source["source_evidence"]),
        "official_order_requires_pre_reconstruction_evaluation": order_evidence,
        "GT_calls_exist_on_pinned_path": semantic_evidence,
        "compatibility_is_semantic_patch_required": compatibility["classification"] == "SEMANTIC_PATCH_REQUIRED",
        "semantic_patch_not_applied": compatibility["semantic_patch_applied"] is False,
        "native_runs_completed_zero": stages["native_runs_completed"] == 0,
        "no_actual_native_commands": load(OUT / "native_command_trace.json")["commands_executed"] == [],
        "no_native_run_roots": not (ROOT / "09-experiments/native-runs/HI3R/RUN-1").exists() and not (ROOT / "09-experiments/native-runs/HI3R/RUN-2").exists(),
        "GT_no_preseal_read": not chronology["GROUND_TRUTH_READ_BEFORE_NATIVE_OUTPUT_SEAL"] and not chronology["GROUND_TRUTH_READ_BEFORE_SHARED_OUTPUT_SEAL"],
        "GT_no_backflow": backflow["GROUND_TRUTH_BACKFLOW_EVENTS"] == 0,
        "GT_no_surface_leak": leakage["leakage_findings"] == 0,
        "metrics_not_synthesized": metrics["synthesized_metrics"] == 0 and metrics["N_AVAILABLE_BASELINE_METRICS"] == 0,
        "unavailable_artifacts_explicit": sum(row["status"] == "NOT_REACHED_DUE_TO_BLOCKER" for row in availability["rows"]) == 28,
        "no_fabricated_native_outputs": availability["fabricated_native_outputs"] == 0,
    }
    passed = all(checks.values())
    replay = {"schema_version":"vesta.pids.hi3r.blocker-replay.v0.1","status":"BLOCKER_REPLAY_MATCH" if passed else "MISMATCH",
        "source_evidence_sha256": {row["path"]: sha(ORTHRUS / row["path"]) for row in pre_source["source_evidence"]},
        "semantic_patch_required_recomputed": order_evidence and semantic_evidence,
        "native_runs_recomputed": 0 if checks["no_native_run_roots"] else None}
    report = {"schema_version":"vesta.pids.hi3r.independent-verifier.v0.1","status":"MATCH" if passed else "MISMATCH",
        "issuer_module_imported":False,"native_runtime_module_imported":False,"network_access_performed":False,
        "ground_truth_semantic_content_read":False,"checks":checks}
    put(OUT / "replay_report.json", replay)
    put(OUT / "independent_verifier_report.json", report)
    print(report["status"])
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
