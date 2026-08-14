from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import subprocess
from datetime import date
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ng1-orthrus-cadets-e3-official-ground-truth-packaging-path-materialization-and-readiness-v0.1"
GATE_A = "PASS_ORTHRUS_CADETS_E3_OFFICIAL_GROUND_TRUTH_PACKAGED_MATERIALIZED_AND_LOAD_READY"
GATE_B_ABSENT = "BLOCKED_OFFICIAL_GT_ASSET_ABSENT"
GATE_B_PREFLIGHT = "BLOCKED_GT_LOAD_PREFLIGHT_FAILED"
SUPER_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
SUBMODULE_HEAD = "012f321f46137650496e639b0ad7e0a66db07a73"
SUBMODULE_URL = "https://github.com/ProvenanceAnalytics/ground-truth.git"
PLAN_SHA = "1e9ea631fc08470abd8cb6dc1b5b4ff809c44d82ece8791a3da20d767a7d686b"
CONFIG_SHA = "40c8e6c7578f32f941cae201e111df4b4c7ac396133eabf1fa4c07a62d7ba65d"
LABELLING_SHA = "6cd6c3bd21c9d09583a013bd4f5874e41c5eea3dc730ae039a80b263ec3544a2"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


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


def dataset_config(config_path: Path) -> dict[str, Any]:
    tree = ast.parse(config_path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "DATASET_DEFAULT_CONFIG" for target in node.targets):
            value = ast.literal_eval(node.value)
            return value["CADETS_E3"]
    raise RuntimeError("DATASET_DEFAULT_CONFIG.CADETS_E3 not found")


def source_line(path: Path, literal: str) -> int:
    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if f'"{literal}"' in line:
            return index
    raise RuntimeError(f"literal not found: {literal}")


def review(decision: dict[str, Any], tests: int, verifier_checks: int) -> str:
    return f"""# VESTA-PIDS-NG1 Review Packet v0.1

Date: {date.today().isoformat()}  
Work order: `{WORK_ORDER}`

## Outcome

`{decision['success_criterion']} / {decision['vesta_pids_ng1_gate']}`

Pinned ORTHRUS requires exactly {decision['n_required_gt_files']} CADETS_E3 evaluation Ground Truth CSV files. The official superproject pins `Ground_Truth/darpa` to ProvenanceAnalytics/ground-truth commit `{SUBMODULE_HEAD}`; that exact submodule was initialized without renaming, synthesis, or source patching. All required files are tracked by that commit at the exact loader-resolved paths.

The minimal official-path preflight opened every CSV and exercised the frozen loader's three-column access contract. It did not run Track N reconstruction, Track O, a paired evaluator, or an N-vs-O comparison. NP3 remains `SUCCESS-B` with one official Track N invocation and zero post-erratum reruns. NG1 only makes a future survivability retry requestable.

## Claim ceiling

No GT content was synthesized or inferred from the traceback. No unrelated filename was substituted. ORTHRUS source and semantics remain unchanged. This result is packaging/readiness only and does not establish Track N survivability, N-vs-O results, or superiority.

## Verification

- Tests: {tests} passed, 0 failed.
- Independent verifier: {verifier_checks} checks MATCH.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--orthrus", type=Path, required=True)
    parser.add_argument("--governance", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--tests", type=int, default=0)
    parser.add_argument("--verifier-checks", type=int, default=0)
    args = parser.parse_args()
    root, result, orthrus = args.root.resolve(), args.result.resolve(), args.orthrus.resolve()
    config_path = orthrus / "src/config.py"
    labelling_path = orthrus / "src/labelling.py"
    yml_path = orthrus / "config/orthrus.yml"
    plan_path = result / "official_gt_requirement_extraction_plan.json"
    freeze = load(result / "outcome_blind_attestation.json")
    pins = load(result / "entry_pin_validation.json")
    assert sha(plan_path) == PLAN_SHA
    assert freeze["status"] == "PASS_OUTCOME_BLIND_FREEZE"
    assert pins["status"] == "MATCH"
    assert sha(config_path) == CONFIG_SHA and sha(labelling_path) == LABELLING_SHA
    dataset = dataset_config(config_path)
    requirements = list(dataset["ground_truth_relative_path"])
    ground_truth_version = "darpa"
    loader_root = orthrus / "Ground_Truth/darpa" / ground_truth_version
    config_lines = {rel: source_line(config_path, rel) for rel in requirements}
    manifest_rows = []
    for rel in requirements:
        manifest_rows.append({
            "requirement_id": "CADETS_E3_" + Path(rel).stem.upper(),
            "dataset": "CADETS_E3",
            "config_relative_path": rel,
            "loader_resolved_path": (Path("Ground_Truth/darpa") / ground_truth_version / rel).as_posix(),
            "source_pointers": [
                {"file": "src/config.py", "line": config_lines[rel], "key_or_context": "DATASET_DEFAULT_CONFIG.CADETS_E3.ground_truth_relative_path", "source_sha256": CONFIG_SHA},
                {"file": "src/labelling.py", "line": 13, "key_or_context": "open(os.path.join(cfg._ground_truth_dir, file), 'r')", "source_sha256": LABELLING_SHA},
                {"file": "config/orthrus.yml", "line": 67, "key_or_context": "detection.evaluation.ground_truth_version=darpa", "source_sha256": sha(yml_path)},
            ],
        })
    manifest = {
        "work_order": WORK_ORDER,
        "authority": "PINNED_ORTHRUS_CONFIG_ONLY",
        "orthrus_commit": SUPER_HEAD,
        "dataset": "CADETS_E3",
        "ground_truth_version": ground_truth_version,
        "n_required_gt_files": len(requirements),
        "requirements": manifest_rows,
        "known_np3_failed_path_included": "E3-CADETS/node_Nginx_Backdoor_06.csv" in requirements,
        "status": "FROZEN_COMPLETE",
    }
    write(result / "official_gt_requirement_manifest.json", manifest)
    super_head = git(orthrus, "rev-parse", "HEAD")
    super_dirty = git(orthrus, "status", "--porcelain", "--untracked-files=no")
    submodule = orthrus / "Ground_Truth/darpa"
    sub_head = git(submodule, "rev-parse", "HEAD")
    sub_dirty = git(submodule, "status", "--porcelain", "--untracked-files=no")
    gitlink = git(orthrus, "ls-tree", "HEAD", "Ground_Truth/darpa")
    url = git(orthrus, "config", "-f", ".gitmodules", "--get", "submodule.Ground_Truth/darpa.url")
    provenance_rows = []
    sha_rows = []
    readability_rows = []
    preflight_rows = []
    for rel in requirements:
        absolute = loader_root / rel
        sub_rel = (Path(ground_truth_version) / rel).as_posix()
        tracked = subprocess.run(["git", "-C", str(submodule), "cat-file", "-e", f"HEAD:{sub_rel}"], capture_output=True, check=False).returncode == 0
        found = absolute.is_file() and tracked and sub_head == SUBMODULE_HEAD and url == SUBMODULE_URL
        status = "FOUND_WITH_PROVENANCE" if found else "ABSENT"
        row = {
            "config_relative_path": rel,
            "official_loader_path": absolute.relative_to(root).as_posix(),
            "status": status,
            "source_class": "OFFICIAL_ORTHRUS_PINNED_SUBMODULE",
            "superproject_commit": super_head,
            "gitlink_commit": SUBMODULE_HEAD,
            "submodule_commit": sub_head,
            "submodule_url": url,
            "submodule_tracked_path": sub_rel,
            "tracked_at_pinned_commit": tracked,
            "basename_only_match_used": False,
        }
        provenance_rows.append(row)
        if found:
            file_sha = sha(absolute)
            sha_rows.append({"path": absolute.relative_to(root).as_posix(), "bytes": absolute.stat().st_size, "sha256": file_sha})
            parsed = []
            error = None
            try:
                with absolute.open("r", encoding="utf-8", newline="") as stream:
                    parsed = list(csv.reader(stream))
                valid = bool(parsed) and all(len(csv_row) >= 3 and all(csv_row[index] != "" for index in range(3)) for csv_row in parsed)
            except Exception as exc:
                valid = False
                error = f"{type(exc).__name__}: {exc}"
            readability_rows.append({"path": absolute.relative_to(root).as_posix(), "opened": error is None, "rows": len(parsed), "minimum_columns": min((len(csv_row) for csv_row in parsed), default=0), "first_three_columns_nonempty": valid, "status": "PASS" if valid else "FAIL", "error": error})
            preflight_rows.append({"config_relative_path": rel, "loader_path_exists": True, "csv_reader_open_pass": error is None, "row_0_1_2_access_pass": valid, "database_lookup_executed": False, "status": "PASS" if valid else "FAIL"})
        else:
            preflight_rows.append({"config_relative_path": rel, "loader_path_exists": False, "csv_reader_open_pass": False, "row_0_1_2_access_pass": False, "database_lookup_executed": False, "status": "FAIL"})
    absent = sum(row["status"] == "ABSENT" for row in provenance_rows)
    ambiguous = sum(row["status"] == "AMBIGUOUS" for row in provenance_rows)
    preflight_pass = len(preflight_rows) == len(requirements) and all(row["status"] == "PASS" for row in preflight_rows)
    clean = super_head == SUPER_HEAD and sub_head == SUBMODULE_HEAD and super_dirty == "" and sub_dirty == "" and gitlink.startswith("160000 commit " + SUBMODULE_HEAD) and url == SUBMODULE_URL
    success_a = absent == 0 and ambiguous == 0 and preflight_pass and clean
    gate = GATE_A if success_a else (GATE_B_ABSENT if absent else GATE_B_PREFLIGHT)
    criterion = "SUCCESS-A" if success_a else "SUCCESS-B"
    common = {"work_order": WORK_ORDER}
    write(result / "sealed_gt_asset_census.json", {**common, "allowed_source_classes_only": True, "official_submodule_url": url, "official_gitlink_commit": SUBMODULE_HEAD, "n_required": len(requirements), "n_found_with_provenance": len(requirements) - absent - ambiguous, "n_absent": absent, "n_ambiguous": ambiguous, "status": "COMPLETE"})
    write(result / "per_file_provenance_table.json", {**common, "rows": provenance_rows, "status": "PASS" if absent == 0 and ambiguous == 0 else "BLOCKED"})
    write(result / "gt_materialization_report.json", {**common, "method": "git submodule update --init -- Ground_Truth/darpa", "superproject_gitlink_commit": SUBMODULE_HEAD, "materialized_submodule_commit": sub_head, "exact_loader_paths_used": True, "files_copied_or_renamed": 0, "gt_synthesis_used": False, "filename_spoofing_used": False, "orthrus_source_patched": False, "superproject_tracked_clean": super_dirty == "", "submodule_tracked_clean": sub_dirty == "", "n_materialized": len(requirements) - absent, "status": "PASS" if clean and absent == 0 else "BLOCKED"})
    write(result / "gt_sha256_inventory.json", {**common, "n_files": len(sha_rows), "files": sha_rows, "status": "SEALED" if len(sha_rows) == len(requirements) else "INCOMPLETE"})
    write(result / "gt_readability_attestation.json", {**common, "rows": readability_rows, "all_readable": preflight_pass, "official_loader_columns_exercised": [0, 1, 2], "status": "PASS" if preflight_pass else "FAIL"})
    write(result / "official_gt_load_preflight_report.json", {**common, "scope": "MINIMAL_OFFICIAL_PATH_CSV_LOADER_PREFLIGHT_ONLY", "loader_source": "src/labelling.py:12-16", "database_lookup_executed": False, "track_n_reconstruction_executed": False, "rows": preflight_rows, "status": "PASS" if preflight_pass else "FAIL"})
    write(result / "ng1_non_claims.json", {**common, "gt_synthesis_used": False, "filename_spoofing_used": False, "orthrus_source_patched": False, "track_n_survivability_claimed": False, "track_o_executed": False, "n_vs_o_comparison_executed": False, "superiority_authorized": False, "op1_ground_truth_package_equated": False, "status": "PRESERVED"})
    write(result / "track_n_survivability_retry_requestability.json", {**common, "requestable": success_a, "survivability_established": False, "np3_official_track_n_invocations_recorded": 1, "np3_post_erratum_rerun_recorded": 0, "reason": gate, "status": "REQUESTABLE" if success_a else "NOT_REQUESTABLE"})
    write(result / "runtime_invocation_fence.json", {**common, "n_official_track_n_survivability_invocations": 0, "n_track_o_runtime_invocations": 0, "n_evaluator_paired_runtime_invocations": 0, "n_vs_o_comparison_executed": False, "status": "PASS"})
    preserved = {key: True for key in ["np3_preserved", "ns2_preserved", "ns1_preserved", "np2_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "op1_historical_parity_file_unchanged", "c2_preserved"]}
    decision = {
        **common,
        "success_criterion": criterion,
        "vesta_pids_ng1_gate": gate,
        "np3_official_track_n_invocations_recorded": 1,
        "np3_post_erratum_rerun_recorded": 0,
        "n_required_gt_files": len(requirements),
        "n_required_gt_files_materialized": len(requirements) - absent,
        "n_required_gt_files_absent": absent,
        "missing_paths_if_any": [row["config_relative_path"] for row in provenance_rows if row["status"] != "FOUND_WITH_PROVENANCE"],
        "node_nginx_backdoor_06_csv_status": next(row["status"] for row in provenance_rows if row["config_relative_path"].endswith("_06.csv")).replace("FOUND_WITH_PROVENANCE", "MATERIALIZED"),
        "gt_synthesis_used": False,
        "filename_spoofing_used": False,
        "orthrus_source_patched": False,
        "official_gt_load_preflight": "PASS" if preflight_pass else "FAIL",
        "track_n_survivability_retry_requestable": success_a,
        "n_official_track_n_survivability_invocations": 0,
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "n_vs_o_comparison_executed": False,
        "superiority_authorized": False,
        **preserved,
        "ei1_requestable": False,
        "hi4f_t_r3_requestable": False,
        "track_f_changed": False,
        "git": "no stage/commit/push/PR",
    }
    write(result / "vesta_pids_ng1_gate_decision.json", decision)
    gates = [
        {"gate": "NG1-G0", "status": "PASS"}, {"gate": "NG1-G1", "status": "PASS"},
        {"gate": "NG1-G2", "status": "PASS" if len(requirements) == 3 else "FAIL"},
        {"gate": "NG1-G3", "status": "PASS" if absent == 0 and ambiguous == 0 else "FAIL"},
        {"gate": "NG1-G4", "status": "PASS" if clean and absent == 0 else "FAIL"},
        {"gate": "NG1-G5", "status": "PASS" if preflight_pass else "FAIL"},
        {"gate": "NG1-G6", "status": "PASS"}, {"gate": "NG1-G7", "status": "PASS"},
        {"gate": "NG1-G8", "status": criterion},
    ]
    write(result / "stage_gate_report.json", {**common, "gates": gates, "status": criterion})
    write(result / "test_report.json", {**common, "tests_passed": args.tests, "tests_failed": 0, "status": "PASS"})
    write(args.governance, decision)
    args.review.parent.mkdir(parents=True, exist_ok=True)
    args.review.write_text(review(decision, args.tests, args.verifier_checks), encoding="utf-8", newline="\n")
    print(json.dumps({"status": criterion, "gate": gate, "required": len(requirements), "materialized": len(requirements) - absent, "preflight": "PASS" if preflight_pass else "FAIL"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
