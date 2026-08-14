from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


EXPECTED_GATE = "PASS_ORTHRUS_CADETS_E3_OFFICIAL_GROUND_TRUTH_PACKAGED_MATERIALIZED_AND_LOAD_READY"
SUPER_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
SUBMODULE_HEAD = "012f321f46137650496e639b0ad7e0a66db07a73"
SUBMODULE_URL = "https://github.com/ProvenanceAnalytics/ground-truth.git"
PLAN_SHA = "1e9ea631fc08470abd8cb6dc1b5b4ff809c44d82ece8791a3da20d767a7d686b"
EXPECTED = [
    "E3-CADETS/node_Nginx_Backdoor_06.csv",
    "E3-CADETS/node_Nginx_Backdoor_12.csv",
    "E3-CADETS/node_Nginx_Backdoor_13.csv",
]


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False).stdout.strip()


def extract(config: Path) -> list[str]:
    tree = ast.parse(config.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "DATASET_DEFAULT_CONFIG" for target in node.targets):
            return list(ast.literal_eval(node.value)["CADETS_E3"]["ground_truth_relative_path"])
    raise RuntimeError("CADETS_E3 requirements unavailable")


def verify(root: Path, result: Path, orthrus: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})
    pins = load(result / "entry_pin_validation.json")
    freeze = load(result / "outcome_blind_attestation.json")
    consumption = load(result / "np3_gt_failure_consumption.json")
    manifest = load(result / "official_gt_requirement_manifest.json")
    census = load(result / "sealed_gt_asset_census.json")
    provenance = load(result / "per_file_provenance_table.json")
    materialization = load(result / "gt_materialization_report.json")
    inventory = load(result / "gt_sha256_inventory.json")
    readability = load(result / "gt_readability_attestation.json")
    preflight = load(result / "official_gt_load_preflight_report.json")
    nonclaims = load(result / "ng1_non_claims.json")
    requestability = load(result / "track_n_survivability_retry_requestability.json")
    fence = load(result / "runtime_invocation_fence.json")
    decision = load(result / "vesta_pids_ng1_gate_decision.json")
    requirements = extract(orthrus / "src/config.py")
    submodule = orthrus / "Ground_Truth/darpa"
    loader_root = submodule / "darpa"
    check("ENTRY_PINS_10_OF_10", pins.get("status") == "MATCH" and pins.get("n_pins") == 10 and pins.get("n_mismatch") == 0, [pins.get("n_pins"), pins.get("n_mismatch")])
    check("PLAN_SHA_FROZEN", sha(result / "official_gt_requirement_extraction_plan.json") == PLAN_SHA, sha(result / "official_gt_requirement_extraction_plan.json"))
    check("OUTCOME_BLIND_FREEZE", freeze.get("status") == "PASS_OUTCOME_BLIND_FREEZE" and freeze.get("requirement_results_observed_before_freeze") is False, freeze.get("status"))
    check("NP3_LEDGER_ONE_PLUS_ZERO", consumption.get("np3_official_track_n_invocations_recorded") == 1 and consumption.get("np3_post_erratum_rerun_recorded") == 0, [consumption.get("np3_official_track_n_invocations_recorded"), consumption.get("np3_post_erratum_rerun_recorded")])
    check("REQUIREMENTS_EXACTLY_THREE", requirements == EXPECTED, requirements)
    manifest_paths = [row["config_relative_path"] for row in manifest.get("requirements", [])]
    check("MANIFEST_REPLAYS_CONFIG", manifest_paths == requirements and manifest.get("n_required_gt_files") == 3 and manifest.get("known_np3_failed_path_included") is True, manifest_paths)
    check("SUPERPROJECT_HEAD", git(orthrus, "rev-parse", "HEAD") == SUPER_HEAD, git(orthrus, "rev-parse", "HEAD"))
    check("SUPERPROJECT_TRACKED_CLEAN", git(orthrus, "status", "--porcelain", "--untracked-files=no") == "", git(orthrus, "status", "--porcelain", "--untracked-files=no"))
    check("GITLINK_EXACT", git(orthrus, "ls-tree", "HEAD", "Ground_Truth/darpa").startswith("160000 commit " + SUBMODULE_HEAD), git(orthrus, "ls-tree", "HEAD", "Ground_Truth/darpa"))
    check("SUBMODULE_HEAD", git(submodule, "rev-parse", "HEAD") == SUBMODULE_HEAD, git(submodule, "rev-parse", "HEAD"))
    check("SUBMODULE_TRACKED_CLEAN", git(submodule, "status", "--porcelain", "--untracked-files=no") == "", git(submodule, "status", "--porcelain", "--untracked-files=no"))
    url = git(orthrus, "config", "-f", ".gitmodules", "--get", "submodule.Ground_Truth/darpa.url")
    check("OFFICIAL_SUBMODULE_URL", url == SUBMODULE_URL, url)
    provenance_by_path = {row["config_relative_path"]: row for row in provenance.get("rows", [])}
    check("PROVENANCE_ALL_FOUND", set(provenance_by_path) == set(EXPECTED) and all(row.get("status") == "FOUND_WITH_PROVENANCE" and row.get("tracked_at_pinned_commit") is True for row in provenance_by_path.values()), census.get("n_found_with_provenance"))
    raw_hashes = {}
    raw_readability = {}
    for relative in EXPECTED:
        path = loader_root / relative
        raw_hashes[path.relative_to(root).as_posix()] = {"bytes": path.stat().st_size, "sha256": sha(path)}
        with path.open("r", encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        raw_readability[relative] = {"rows": len(rows), "minimum_columns": min(len(row) for row in rows), "valid": bool(rows) and all(len(row) >= 3 and all(row[index] != "" for index in range(3)) for row in rows)}
    declared_hashes = {row["path"]: {"bytes": row["bytes"], "sha256": row["sha256"]} for row in inventory.get("files", [])}
    check("GT_SHA_INVENTORY_REPLAY", declared_hashes == raw_hashes and inventory.get("n_files") == 3, sorted(raw_hashes))
    check("GT_READABILITY_REPLAY", all(value["valid"] for value in raw_readability.values()) and readability.get("all_readable") is True, raw_readability)
    check("PREFLIGHT_PASS", preflight.get("status") == "PASS" and preflight.get("track_n_reconstruction_executed") is False and all(row.get("status") == "PASS" for row in preflight.get("rows", [])), preflight.get("status"))
    check("NO_COPY_RENAME_SYNTHESIS", materialization.get("files_copied_or_renamed") == 0 and materialization.get("gt_synthesis_used") is False and materialization.get("filename_spoofing_used") is False, [materialization.get("files_copied_or_renamed"), materialization.get("gt_synthesis_used")])
    check("NO_SOURCE_PATCH", materialization.get("orthrus_source_patched") is False and materialization.get("superproject_tracked_clean") is True and materialization.get("submodule_tracked_clean") is True, materialization.get("orthrus_source_patched"))
    check("ZERO_FORBIDDEN_RUNTIMES", fence.get("n_official_track_n_survivability_invocations") == 0 and fence.get("n_track_o_runtime_invocations") == 0 and fence.get("n_evaluator_paired_runtime_invocations") == 0 and fence.get("n_vs_o_comparison_executed") is False, fence)
    check("REQUESTABLE_NOT_SURVIVAL", requestability.get("status") == "REQUESTABLE" and requestability.get("requestable") is True and requestability.get("survivability_established") is False, requestability.get("status"))
    check("NONCLAIMS", nonclaims.get("gt_synthesis_used") is False and nonclaims.get("track_n_survivability_claimed") is False and nonclaims.get("superiority_authorized") is False and nonclaims.get("op1_ground_truth_package_equated") is False, nonclaims.get("status"))
    check("SUCCESS_A_GATE", decision.get("success_criterion") == "SUCCESS-A" and decision.get("vesta_pids_ng1_gate") == EXPECTED_GATE and decision.get("n_required_gt_files_materialized") == 3 and decision.get("n_required_gt_files_absent") == 0, decision.get("vesta_pids_ng1_gate"))
    preserved = ["np3_preserved", "ns2_preserved", "ns1_preserved", "np2_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "op1_historical_parity_file_unchanged", "c2_preserved"]
    check("HISTORY_PRESERVED", all(decision.get(key) is True for key in preserved), preserved)
    sources = "\n".join((root / rel).read_text(encoding="utf-8") for rel in ["09-experiments/scripts/vesta_pids_ng1_outcome_blind_freeze.py", "09-experiments/scripts/vesta_pids_ng1_gt_materialization.py"])
    check("STATIC_NO_ORTHRUS_RUNTIME", "python src/orthrus.py" not in sources and "PYTHONHASHSEED=0 python" not in sources, "static_source_scan")
    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {"schema_version": "vesta-pids-ng1-independent-verifier-v0.1", "n_checks": len(checks), "n_match": len(checks)-mismatch, "n_mismatch": mismatch, "checks": checks, "generator_imported": False, "official_track_n_or_track_o_invoked_by_verifier": False, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--orthrus", type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.root.resolve(), args.result.resolve(), args.orthrus.resolve())
    (args.result / "independent_verifier_report.json").write_bytes((json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"))
    print(json.dumps({"status": report["status"], "checks": report["n_checks"], "mismatch": report["n_mismatch"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
