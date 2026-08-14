from __future__ import annotations

import ast
import csv
import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_NG1_ORTHRUS_CADETS_E3_OFFICIAL_GROUND_TRUTH_PACKAGING_PATH_MATERIALIZATION_AND_READINESS_v0.1"
ORTHRUS = ROOT / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
SUBMODULE = ORTHRUS / "Ground_Truth/darpa"
EXPECTED = ["E3-CADETS/node_Nginx_Backdoor_06.csv", "E3-CADETS/node_Nginx_Backdoor_12.csv", "E3-CADETS/node_Nginx_Backdoor_13.csv"]
EXPECTED_SHA = {
    "node_Nginx_Backdoor_06.csv": "28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff",
    "node_Nginx_Backdoor_12.csv": "43947c3b0d48a04104ae6a913e2d25890e7465aeb8ec6eb9272fdb7519833986",
    "node_Nginx_Backdoor_13.csv": "0925031e65b24e999d0406cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de",
}


def load(name: str) -> dict:
    return json.loads((RESULT / name).read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(path: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, check=False).stdout.strip()


def extract_requirements() -> list[str]:
    tree = ast.parse((ORTHRUS / "src/config.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "DATASET_DEFAULT_CONFIG" for target in node.targets):
            return list(ast.literal_eval(node.value)["CADETS_E3"]["ground_truth_relative_path"])
    raise AssertionError("CADETS_E3 config missing")


def test_entry_pins_and_outcome_blind_freeze() -> None:
    pins = load("entry_pin_validation.json")
    freeze = load("outcome_blind_attestation.json")
    assert pins["status"] == "MATCH" and pins["n_pins"] == 10 and pins["n_mismatch"] == 0
    assert freeze["status"] == "PASS_OUTCOME_BLIND_FREEZE"
    assert freeze["requirement_results_observed_before_freeze"] is False
    assert freeze["sealed_asset_census_observed_before_freeze"] is False


def test_exact_three_requirements_from_pinned_config() -> None:
    assert extract_requirements() == EXPECTED
    manifest = load("official_gt_requirement_manifest.json")
    assert manifest["n_required_gt_files"] == 3
    assert [row["config_relative_path"] for row in manifest["requirements"]] == EXPECTED


def test_manifest_has_replayable_source_pointers() -> None:
    manifest = load("official_gt_requirement_manifest.json")
    for requirement in manifest["requirements"]:
        pointers = requirement["source_pointers"]
        assert {pointer["file"] for pointer in pointers} == {"src/config.py", "src/labelling.py", "config/orthrus.yml"}
        assert all(pointer["line"] > 0 and len(pointer["source_sha256"]) == 64 for pointer in pointers)


def test_official_submodule_identity_and_cleanliness() -> None:
    assert git(ORTHRUS, "rev-parse", "HEAD") == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    assert git(ORTHRUS, "ls-tree", "HEAD", "Ground_Truth/darpa").startswith("160000 commit 012f321f46137650496e639b0ad7e0a66db07a73")
    assert git(SUBMODULE, "rev-parse", "HEAD") == "012f321f46137650496e639b0ad7e0a66db07a73"
    assert git(ORTHRUS, "status", "--porcelain", "--untracked-files=no") == ""
    assert git(SUBMODULE, "status", "--porcelain", "--untracked-files=no") == ""


def test_all_required_assets_have_official_provenance() -> None:
    table = load("per_file_provenance_table.json")
    assert len(table["rows"]) == 3
    assert all(row["status"] == "FOUND_WITH_PROVENANCE" for row in table["rows"])
    assert all(row["submodule_url"] == "https://github.com/ProvenanceAnalytics/ground-truth.git" for row in table["rows"])
    assert all(row["tracked_at_pinned_commit"] is True and row["basename_only_match_used"] is False for row in table["rows"])


def test_required_asset_hashes_are_exact() -> None:
    for relative in EXPECTED:
        path = SUBMODULE / "darpa" / relative
        assert sha(path) == EXPECTED_SHA[path.name]
    inventory = load("gt_sha256_inventory.json")
    assert inventory["status"] == "SEALED" and inventory["n_files"] == 3


def test_minimal_loader_contract_reads_all_rows() -> None:
    expected_rows = {"node_Nginx_Backdoor_06.csv": 8, "node_Nginx_Backdoor_12.csv": 43, "node_Nginx_Backdoor_13.csv": 24}
    for relative in EXPECTED:
        with (SUBMODULE / "darpa" / relative).open("r", encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        assert len(rows) == expected_rows[Path(relative).name]
        assert all(len(row) >= 3 and all(row[index] for index in range(3)) for row in rows)
    assert load("official_gt_load_preflight_report.json")["status"] == "PASS"


def test_materialization_has_no_synthesis_spoof_or_source_patch() -> None:
    report = load("gt_materialization_report.json")
    assert report["files_copied_or_renamed"] == 0
    assert report["gt_synthesis_used"] is False
    assert report["filename_spoofing_used"] is False
    assert report["orthrus_source_patched"] is False


def test_np3_one_plus_zero_ledger_is_preserved() -> None:
    consumption = load("np3_gt_failure_consumption.json")
    requestability = load("track_n_survivability_retry_requestability.json")
    assert consumption["np3_official_track_n_invocations_recorded"] == 1
    assert consumption["np3_post_erratum_rerun_recorded"] == 0
    assert requestability["np3_official_track_n_invocations_recorded"] == 1
    assert requestability["np3_post_erratum_rerun_recorded"] == 0


def test_zero_runtime_fence_and_requestable_not_survival() -> None:
    fence = load("runtime_invocation_fence.json")
    requestability = load("track_n_survivability_retry_requestability.json")
    assert fence["n_official_track_n_survivability_invocations"] == 0
    assert fence["n_track_o_runtime_invocations"] == 0
    assert fence["n_evaluator_paired_runtime_invocations"] == 0
    assert fence["n_vs_o_comparison_executed"] is False
    assert requestability["requestable"] is True
    assert requestability["survivability_established"] is False


def test_success_a_gate_and_claim_ceiling() -> None:
    decision = load("vesta_pids_ng1_gate_decision.json")
    nonclaims = load("ng1_non_claims.json")
    assert decision["success_criterion"] == "SUCCESS-A"
    assert decision["n_required_gt_files_materialized"] == 3
    assert decision["n_required_gt_files_absent"] == 0
    assert decision["node_nginx_backdoor_06_csv_status"] == "MATERIALIZED"
    assert decision["superiority_authorized"] is False
    assert nonclaims["track_n_survivability_claimed"] is False
    assert nonclaims["op1_ground_truth_package_equated"] is False


def test_independent_verifier_and_static_no_runtime() -> None:
    report = load("independent_verifier_report.json")
    assert report["status"] == "MATCH" and report["n_checks"] == 24 and report["n_mismatch"] == 0
    sources = "\n".join((ROOT / relative).read_text(encoding="utf-8") for relative in ["09-experiments/scripts/vesta_pids_ng1_outcome_blind_freeze.py", "09-experiments/scripts/vesta_pids_ng1_gt_materialization.py"])
    assert "python src/orthrus.py" not in sources
    assert "PYTHONHASHSEED=0 python" not in sources
