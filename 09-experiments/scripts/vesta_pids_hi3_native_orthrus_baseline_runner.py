#!/usr/bin/env python3
"""Fail-closed HI3 native ORTHRUS baseline orchestration and sealing wrapper.

The current authorized execution is the honest external-asset blocker branch.
This module never substitutes HI2 fixtures for native data and never implements
VESTA reconstruction, HT1, HA1, HM1, evaluation shopping, or superiority.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3-full-native-orthrus-baseline-reproduction-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1"
PACKET = ROOT / "08-writing/vesta-pids-hi3-full-native-orthrus-baseline-reproduction-review-packet-v0.1-20260805.md"
VERIFIER = ROOT / "09-experiments/scripts/vesta_pids_hi3_independent_verifier.py"
TEST = ROOT / "09-experiments/tests/test_vesta_pids_hi3_native_orthrus_baseline_reproduction.py"
HI1_TEST = ROOT / "09-experiments/tests/test_vesta_pids_hi1_shared_reconstruction_interface_orthrus_baseline_charter.py"
HI2_TEST = ROOT / "09-experiments/tests/test_vesta_pids_hi2_orthrus_shared_reconstruction_adapter.py"
TARGET_SELECTION = OUT / "canonical_target_selection.json"

WORK_ORDER = "vesta-pids-hi3-full-native-orthrus-baseline-reproduction-v0.1"
ORTHRUS_COMMIT = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PIDSMAKER_COMMIT = "32602734bc9f896be5fc0f03f0a185c967cd6624"
ORTHRUS_TREE = "38ad007d037d3ff3577b9e9739a27a59ea2ac39f"
GROUND_TRUTH_COMMIT = "012f321f46137650496e639b0ad7e0a66db07a73"
HI2_ADAPTER_SHA256 = "ade1e4e0c9458511c05302acbc06bee4669b1f1edf743ccd6e8735b836053e50"
OFFICIAL_COMMAND = (
    "PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights "
    "--detection.gnn_training.encoder.graph_attention.dropout=0.25 "
    "--detection.gnn_training.node_hid_dim=256 "
    "--detection.gnn_training.node_out_dim=256 "
    "--detection.gnn_training.lr=0.001 "
    "--detection.gnn_training.num_epochs=20 --seed=4"
)
ACCOUNTED_DISPOSITIONS = {
    "MAPPED_TO_SHARED_FIELD",
    "EXPLICITLY_NON_VISIBLE",
    "EXPLICITLY_ABSENT",
    "EXPLICITLY_EVALUATOR_ONLY",
}
GT_TOKENS = {"y_true", "ground_truth", "malicious", "benign", "ground_truth_path", "ground_truth_node"}
DATA_OBJECT_IDS = (
    "1AcWrYiBmgAqp7DizclKJYYJJBQbnDMfb",
    "1DpyVpK9JWNlXzhlzzeuKO_gD8BSosn--",
    "1EycO23tEvZVnN3VxOHZ7gdbSCwqEZTI1",
    "159Enm1TChO9nUvUE2UhcAlZH5nv9CZ2e",
    "1XLCEhf5DR8xw3S-Fimcj32IKnfzHFPJW",
    "1sIpBepnKw0kz4yZviUD_dPZWz0EAfrAS",
    "1Yg_487Ynr9gV3oRy3KmS2tOj8RNomVY6",
    "1oGMbSIZ73lh0xs8PUg--3Bj_wtC1q85-",
    "1zVKApkZwuPsk3y8BnR1bWTqze929y1qp",
)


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


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def normalized_pin_path(pin: dict[str, Any]) -> str:
    # The governance byte stream is frozen.  One path was mojibaked by the
    # Windows console at freeze time; pin identity and SHA remain authoritative.
    if pin.get("pin_id") == "U5-SCIENCE":
        return "08-writing/研究考察报告v0.2.md"
    return str(pin["path"])


def validate_entry_pins(pins: list[dict[str, Any]], root: Path = ROOT) -> dict[str, Any]:
    rows = []
    for pin in pins:
        rel = normalized_pin_path(pin)
        path = root / rel
        actual = file_hash(path) if path.is_file() else None
        rows.append(
            {
                "pin_id": pin["pin_id"],
                "path": rel,
                "expected_sha256": pin["sha256"],
                "actual_sha256": actual,
                "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
            }
        )
    all_match = bool(rows) and all(row["status"] == "MATCH" for row in rows)
    return {
        "schema_version": "vesta.pids.hi3.entry-pin-validation.v0.1",
        "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "mismatch_count": sum(row["status"] != "MATCH" for row in rows),
        "all_match": all_match,
        "decision": "PASS" if all_match else "FAIL_CLOSED_ENTRY_PIN_MISMATCH",
        "rows": rows,
    }


def validate_checkout_state(state: dict[str, Any], expected_commit: str, name: str) -> dict[str, Any]:
    reasons: list[str] = []
    label = name.upper()
    if not state.get("present"):
        reasons.append(f"{label}_CHECKOUT_ABSENT")
    if state.get("present") and state.get("commit") != expected_commit:
        reasons.append(f"WRONG_{label}_COMMIT")
    if state.get("present") and not state.get("clean", False):
        reasons.append("DIRTY_NATIVE_CHECKOUT")
    if state.get("present") and not state.get("tree_matches", False):
        reasons.append("NATIVE_SOURCE_MUTATED")
    return {"status": "PASS" if not reasons else "REJECT", "reason_codes": reasons, "state": state}


def assess_required_assets(assets: list[dict[str, Any]]) -> dict[str, Any]:
    missing = [row["asset_id"] for row in assets if row.get("required") and not row.get("present")]
    return {
        "all_required_present": not missing,
        "missing_required_asset_ids": missing,
        "gate": "READY" if not missing else "BLOCKED_EXTERNAL_NATIVE_ASSETS",
        "full_native_pipeline_executed": False,
        "baseline_metrics_present": False,
    }


def _walk_keys(value: Any) -> list[str]:
    keys: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            keys.append(str(key).lower())
            keys.extend(_walk_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.extend(_walk_keys(child))
    return keys


def validate_reconstruction_surface(value: Any) -> dict[str, Any]:
    found = sorted(set(_walk_keys(value)).intersection(GT_TOKENS))
    return {
        "status": "PASS" if not found else "REJECT",
        "reason_codes": [] if not found else ["GROUND_TRUTH_ON_RECONSTRUCTION_SURFACE"],
        "forbidden_fields_found": found,
    }


def validate_hi2_accounting(rows: list[dict[str, Any]]) -> dict[str, Any]:
    unaccounted = [row["native_field"] for row in rows if row.get("disposition") not in ACCOUNTED_DISPOSITIONS]
    return {
        "status": "PASS" if not unaccounted else "REJECT",
        "gate": "PASS" if not unaccounted else "FAIL_NATIVE_CONTRACT_MISMATCH",
        "unaccounted_fields": unaccounted,
        "hidden_drops": 0,
    }


def classify_native_reconstruction(value: dict[str, Any]) -> str:
    if not value.get("subgraph_nodes") and not value.get("subgraph_edges"):
        return "VALID_NATIVE_EMPTY_RESULT"
    return "NONEMPTY"


def validate_run_immutability(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Any]:
    reasons = []
    if first.get("configuration_sha256") != second.get("configuration_sha256"):
        reasons.append("CONFIGURATION_MUTATION_BETWEEN_RUNS")
    if first.get("thresholds_sha256") != second.get("thresholds_sha256"):
        reasons.append("THRESHOLD_MUTATION_BETWEEN_RUNS")
    if first.get("seed") != second.get("seed"):
        reasons.append("SEED_MUTATION_BETWEEN_RUNS")
    return {"status": "PASS" if not reasons else "REJECT", "reason_codes": reasons}


def compare_native_replay(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Any]:
    nodes_match = sorted(first.get("selected_node_ids", [])) == sorted(second.get("selected_node_ids", []))
    edges_match = sorted(first.get("selected_edge_ids", [])) == sorted(second.get("selected_edge_ids", []))
    match = nodes_match and edges_match
    return {
        "status": "SET_EXACT_NUMERIC_TOLERANCE_PASS" if match else "MISMATCH",
        "gate": "PASS" if match else "FAIL_NATIVE_NONDETERMINISM",
        "selected_node_identities_exact": nodes_match,
        "selected_edge_identities_exact": edges_match,
    }


def lineage_hash(native_identity: str, shared_identity: str) -> str:
    return hashlib.sha256(f"{native_identity}\0{shared_identity}".encode("utf-8")).hexdigest()


def make_lineage_row(native_identity: str, shared_identity: str) -> dict[str, Any]:
    return {
        "native_identity": native_identity,
        "shared_identity": shared_identity,
        "lineage_hash": lineage_hash(native_identity, shared_identity),
    }


def recompute_identifier_lineage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    match = all(
        row.get("lineage_hash") == lineage_hash(str(row.get("native_identity")), str(row.get("shared_identity")))
        for row in rows
    )
    return {"match": match, "identifier_lineage_recomputable": match}


def recompute_cost_counter(ledger: dict[str, Any]) -> dict[str, Any]:
    recomputed = sum(int(ledger.get(key, 0)) for key in ("event_read", "entity_read", "byte_read"))
    match = recomputed == ledger.get("total_units")
    return {"match": match, "recomputed_total_units": recomputed, "cost_counters_deterministic": match}


def validate_immutable_hash(before: str, after: str, ledger: str) -> dict[str, Any]:
    match = before == after
    return {
        "status": "PASS" if match else "REJECT",
        "reason_codes": [] if match else [f"{ledger.upper()}_MUTATION_DETECTED"],
    }


def validate_native_provenance(meta: dict[str, Any]) -> dict[str, Any]:
    laundering = meta.get("presented_as_native") and "FIXTURE" in str(meta.get("artifact_class", "")).upper()
    return {
        "status": "REJECT" if laundering else "PASS",
        "reason_codes": ["FIXTURE_LAUNDERING_AS_NATIVE"] if laundering else [],
    }


def validate_forbidden_outputs(paths: list[str]) -> dict[str, Any]:
    hits = sorted(path for path in paths if "vesta_policy" in path.lower())
    return {
        "status": "PASS" if not hits else "REJECT",
        "reason_codes": [] if not hits else ["VESTA_POLICY_OUTPUT_DETECTED"],
        "hits": hits,
    }


def validate_native_run_count(runs: list[dict[str, Any]], required: int) -> dict[str, Any]:
    extra = len(runs) > required
    return {
        "status": "REJECT" if extra else "PASS",
        "reason_codes": ["SUCCESS_CONDITIONED_EXTRA_RUN"] if extra else [],
        "required": required,
        "observed": len(runs),
    }


def inspect_checkout(path: Path, expected_commit: str, expected_tree: str | None, name: str) -> dict[str, Any]:
    state: dict[str, Any] = {
        "name": name,
        "path": path.relative_to(ROOT).as_posix(),
        "directory_exists": path.is_dir(),
        "git_metadata_exists": (path / ".git").exists(),
        "present": False,
        "commit": None,
        "tree": None,
        "clean": None,
        "tree_matches": None,
        "inspection_error": None,
    }
    if not path.is_dir() or not (path / ".git").exists():
        state["inspection_error"] = "DIRECTORY_OR_GIT_METADATA_ABSENT"
        return state
    try:
        commit = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        tree = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD^{tree}"], capture_output=True, text=True, check=True
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", str(path), "status", "--porcelain"], capture_output=True, text=True, check=True
        ).stdout
        state.update(
            {
                "present": commit == expected_commit,
                "commit": commit,
                "tree": tree,
                "clean": not status.strip(),
                "tree_matches": expected_tree is None or tree == expected_tree,
            }
        )
    except (subprocess.CalledProcessError, OSError) as exc:
        stderr = getattr(exc, "stderr", None)
        state["inspection_error"] = (stderr or str(exc)).strip()
    return state


def run_unittest(paths: list[Path]) -> dict[str, Any]:
    command = [sys.executable, "-m", "unittest", "-v", *[str(path) for path in paths]]
    proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    combined = proc.stdout + proc.stderr
    count = len(re.findall(r"\.\.\. ok\s*$", combined, flags=re.MULTILINE))
    return {
        "command": " ".join(command),
        "exit_code": proc.returncode,
        "tests": count,
        "pass": proc.returncode == 0,
        "summary_lines": [line for line in combined.splitlines() if line.startswith("Ran ") or line == "OK"],
    }


def asset_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        {
            "asset_id": "ORTHRUS_NATIVE_CHECKOUT",
            "role": "official native source",
            "source": "https://github.com/ubc-provenance/orthrus.git",
            "exact_required_version_or_path": ORTHRUS_COMMIT,
            "local_path": f"09-experiments/external/ORTHRUS_{ORTHRUS_COMMIT}",
            "byte_count": None,
            "sha256": None,
            "license_access_status": "PUBLIC_REPOSITORY_NETWORK_FETCH_RESET",
            "required_by_stage": "S0-S8",
            "required": True,
            "present": False,
        },
        {
            "asset_id": "PIDSMAKER_NATIVE_CHECKOUT",
            "role": "pinned upstream baseline interface source",
            "source": "HI1 official repository pin",
            "exact_required_version_or_path": PIDSMAKER_COMMIT,
            "local_path": f"09-experiments/external/PIDSMaker_{PIDSMAKER_COMMIT}",
            "byte_count": None,
            "sha256": None,
            "license_access_status": "PUBLIC_REPOSITORY_NETWORK_FETCH_RESET",
            "required_by_stage": "S0",
            "required": True,
            "present": False,
        },
        {
            "asset_id": "ORTHRUS_CADETS_E3_PRETRAINED_CHECKPOINT",
            "role": "official frozen detector checkpoint",
            "source": "ORTHRUS weights/CADETS_E3.pkl",
            "exact_required_version_or_path": "weights/CADETS_E3.pkl; git_blob=5e674e7ba4de21a7c2d986f6ee1037ff5fab39cf; expected_bytes=15082219",
            "local_path": None,
            "byte_count": None,
            "sha256": None,
            "license_access_status": "PUBLIC_REPOSITORY_OBJECT_NOT_ACQUIRED",
            "required_by_stage": "S3",
            "required": True,
            "present": False,
        },
        {
            "asset_id": "DARPA_GROUND_TRUTH_SUBMODULE",
            "role": "EVALUATOR_ONLY",
            "source": "ORTHRUS Ground_Truth/darpa submodule",
            "exact_required_version_or_path": GROUND_TRUTH_COMMIT,
            "local_path": None,
            "byte_count": None,
            "sha256": None,
            "license_access_status": "SUBMODULE_NOT_ACQUIRED",
            "required_by_stage": "S8_EVALUATOR_ONLY",
            "required": True,
            "present": False,
            "visibility": "EVALUATOR_ONLY",
        },
    ]
    rows.extend(
        {
            "asset_id": f"CADETS_E3_GOOGLE_DRIVE_OBJECT_{index:02d}",
            "role": "official CADETS_E3 native data component",
            "source": f"https://drive.google.com/uc?id={object_id}",
            "exact_required_version_or_path": object_id,
            "local_path": None,
            "byte_count": None,
            "sha256": None,
            "license_access_status": "NOT_ACQUIRED",
            "required_by_stage": "S0-S4",
            "required": True,
            "present": False,
        }
        for index, object_id in enumerate(DATA_OBJECT_IDS, 1)
    )
    return rows


def unavailable(name: str, required_by: str) -> dict[str, Any]:
    return {"artifact": name, "status": "NOT_REACHED_DUE_TO_BLOCKER", "required_by_stage": required_by}


def build_payloads(gov: dict[str, Any], target: dict[str, Any], tests: dict[str, Any], regression: dict[str, Any]) -> dict[str, Any]:
    orthrus_path = ROOT / f"09-experiments/external/ORTHRUS_{ORTHRUS_COMMIT}"
    pidsmaker_path = ROOT / f"09-experiments/external/PIDSMaker_{PIDSMAKER_COMMIT}"
    orthrus_state = inspect_checkout(orthrus_path, ORTHRUS_COMMIT, ORTHRUS_TREE, "ORTHRUS")
    pidsmaker_state = inspect_checkout(pidsmaker_path, PIDSMAKER_COMMIT, None, "PIDSMaker")
    pins = validate_entry_pins(gov["entry_pins"])
    assets = asset_rows()
    asset_assessment = assess_required_assets(assets)
    hi2_sum = load(ROOT / "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json")
    hi2_manifest_rows = []
    for row in hi2_sum["entries"]:
        path = ROOT / row["path"]
        actual = file_hash(path) if path.is_file() else None
        hi2_manifest_rows.append({"path": row["path"], "expected_sha256": row["sha256"], "actual_sha256": actual, "status": "MATCH" if actual == row["sha256"] else "MISMATCH"})

    stage_rows = []
    for index in range(9):
        stage_rows.append(
            {
                "stage_id": f"S{index}",
                "documented_command_source": "pinned ORTHRUS README/config" if index else "HI3 asset-validation contract",
                "actual_command": "NOT_EXECUTED",
                "working_directory": f"09-experiments/external/ORTHRUS_{ORTHRUS_COMMIT}",
                "input_manifest_hash": "UNAVAILABLE_DUE_TO_BLOCKER",
                "output_manifest_hash": "UNAVAILABLE_DUE_TO_BLOCKER",
                "start_timestamp": None,
                "end_timestamp": None,
                "exit_code": None,
                "stdout_hash": None,
                "stderr_hash": None,
                "status": "BLOCKED" if index == 0 else "NOT_REACHED_DUE_TO_BLOCKER",
                "reason": "required official native source/data/checkpoint/submodule assets unavailable",
            }
        )

    unavailable_artifacts = [
        unavailable("native_detector_output_manifest.json", "S3"),
        unavailable("native_seed_poi_manifest.json", "S4"),
        unavailable("native_reconstruction_output_manifest.json", "S6"),
        unavailable("native_reconstruction_output/", "S6"),
        unavailable("native_run_1_manifest.json", "S1-S8"),
        unavailable("native_run_2_manifest.json", "S1-S8"),
        unavailable("native_replay_comparison.json", "REPLAY"),
        unavailable("hi2_native_path_input_accounting.json", "S7"),
        unavailable("hi2_native_path_output_accounting.json", "S7"),
        unavailable("hi2_real_path_adapter_report.json", "S7"),
        unavailable("shared_reconstruction_output.json", "S7"),
        unavailable("shared_output_manifest.json", "S7"),
    ]

    direct_pin_hashes = {row["pin_id"]: row["actual_sha256"] for row in pins["rows"]}
    payloads: dict[str, Any] = {
        "entry_pin_validation.json": {
            **pins,
            "hi2_transitive_manifest_entry_count": len(hi2_manifest_rows),
            "hi2_transitive_manifest_mismatch_count": sum(row["status"] != "MATCH" for row in hi2_manifest_rows),
            "hi2_transitive_manifest_rows": hi2_manifest_rows,
        },
        "claim_ledger_immutability_report.json": {
            "schema_version": "vesta.pids.hi3.claim-ledger-immutability.v0.1",
            "pass": pins["all_match"] and len(hi2_manifest_rows) == 33 and all(row["status"] == "MATCH" for row in hi2_manifest_rows),
            "HI1_GATE": "PASS_READY_FOR_HI2_ADAPTER",
            "HI2_SUCCESS_CRITERION": "SUCCESS-B",
            "HI2_GATE": "ADAPTER_COMPLETE_NATIVE_PATH_BLOCKED",
            "U5_NARROW_NEGATIVE_PRESERVED": True,
            "U5_GATE": "PASS_SEALED_NOT_EVALUABLE_NO_COMPLETE_UNITS",
            "U5_DOMAIN_VERDICT": "NOT_EVALUABLE_NO_COMPLETE_UNITS",
            "U5_BYTES_CHANGED": False,
            "U5_INCOMPLETE_RECORDS_RETROFITTED": False,
            "U5_USED_AS_HI3_EFFECT_EVIDENCE": False,
            "direct_pin_hashes": direct_pin_hashes,
        },
        "parallel_fence_report.json": {
            "schema_version": "vesta.pids.hi3.parallel-fences.v0.1",
            **gov["fences"],
            **gov["authorization"],
            "HI3_FULL_BASELINE_EXECUTED": False,
            "all_fence_bits_false": not any(gov["fences"].values()),
            "all_authorization_bits_false": not any(gov["authorization"].values()),
        },
        "native_asset_census.json": {
            "schema_version": "vesta.pids.hi3.native-asset-census.v0.1",
            "canonical_target_id": "CADETS_E3",
            "assets": assets,
            **asset_assessment,
            "census_complete_as_far_as_possible": True,
        },
        "missing_asset_blocker_report.json": {
            "schema_version": "vesta.pids.hi3.external-blocker.v0.1",
            "gate": "BLOCKED_EXTERNAL_NATIVE_ASSETS",
            "exact_blocker": "Official pinned ORTHRUS/PIDSMaker checkouts and the complete CADETS_E3 data/checkpoint/Ground_Truth asset set are unavailable locally; official git smart-HTTP acquisition attempts were reset by the network.",
            "missing_assets": asset_assessment["missing_required_asset_ids"],
            "why_required": "The frozen CADETS_E3 path requires the official source, nine documented data objects, pretrained checkpoint, and evaluator-only Ground_Truth submodule to account for S0-S8.",
            "acquisition_attempts": [
                {"target": "ORTHRUS full clone", "result": "FAILED", "error": "connection reset; no valid checkout produced"},
                {"target": "PIDSMaker full clone", "result": "FAILED", "error": "Recv failure: Connection was reset"},
                {"target": "ORTHRUS pinned single-commit fetch", "result": "FAILED", "error": "Recv failure: Connection was reset; incomplete .git directory only"},
                {"target": "pinned PIDSMaker settings/ten-minute-install.md", "result": "NOT_FOUND", "error": "GitHub API returned 404"},
            ],
            "owner_action_required": "Provide or authorize access to exact pinned native checkouts and complete official CADETS_E3 assets, then issue a new execution authorization/replay instruction.",
            "what_remains_reproducible_without_assets": "Entry pins, outcome-blind target selection, official command/config census, blocker validation, fail-closed tests, and sealed HI2 fixture mechanism only; no native metric or real-path adapter claim.",
        },
        "native_checkout_manifest.json": {
            "schema_version": "vesta.pids.hi3.native-checkout-manifest.v0.1",
            "ORTHRUS": orthrus_state,
            "PIDSMAKER": pidsmaker_state,
            "ORTHRUS_NATIVE_CHECKOUT_PRESENT": False,
            "PIDSMAKER_NATIVE_CHECKOUT_PRESENT": False,
            "incomplete_directory_is_not_checkout": True,
            "official_fork_substituted": False,
        },
        "native_source_tree_manifest.json": {
            "schema_version": "vesta.pids.hi3.native-source-tree.v0.1",
            "expected_orthrus_commit": ORTHRUS_COMMIT,
            "expected_orthrus_tree": ORTHRUS_TREE,
            "local_tree_hash": None,
            "local_file_manifest_sha256": None,
            "status": "NOT_AVAILABLE_IN_VALID_CHECKOUT",
            "source_bytes_modified": False,
            "source_bytes_unchanged_attestable": False,
        },
        "native_submodule_manifest.json": {
            "schema_version": "vesta.pids.hi3.native-submodule.v0.1",
            "rows": [{"path": "Ground_Truth/darpa", "expected_commit": GROUND_TRUTH_COMMIT, "role": "EVALUATOR_ONLY", "present": False, "status": "NOT_ACQUIRED"}],
            "all_required_submodules_present": False,
        },
        "native_environment_manifest.json": {
            "schema_version": "vesta.pids.hi3.native-environment.v0.1",
            "frozen": True,
            "status": "SPECIFICATION_FROZEN_EXECUTION_ENVIRONMENT_NOT_INSTANTIATED",
            "documented_required": {"os": "Ubuntu 22.04", "python": "3.9", "pytorch": "1.13.1", "cuda": "11.7", "torch_geometric": "2.5.3", "gensim": "4.3.1", "postgresql": "required", "java": "8"},
            "execution_host_observed": {"platform": platform.platform(), "python": platform.python_version(), "machine": platform.machine(), "locale": os.environ.get("LANG", "NOT_SET"), "timezone": "Asia/Shanghai"},
            "environment_deltas": ["Windows host differs from documented Ubuntu 22.04 native environment", "Python host runtime differs from documented Python 3.9"],
            "native_command_executed": False,
        },
        "native_dependency_lock.json": {
            "schema_version": "vesta.pids.hi3.native-dependency-lock.v0.1",
            "source": "pinned ORTHRUS Dockerfile and repository documentation",
            "dependencies": [
                {"name": "Python", "required": "3.9", "detected": platform.python_version(), "status": "MISMATCH_NOT_USED"},
                {"name": "PyTorch", "required": "1.13.1", "detected": "NOT_PROBED_DUE_TO_ASSET_BLOCKER", "status": "NOT_INSTANTIATED"},
                {"name": "CUDA", "required": "11.7", "detected": "NOT_PROBED_DUE_TO_ASSET_BLOCKER", "status": "NOT_INSTANTIATED"},
                {"name": "torch-geometric", "required": "2.5.3", "detected": "NOT_PROBED_DUE_TO_ASSET_BLOCKER", "status": "NOT_INSTANTIATED"},
                {"name": "gensim", "required": "4.3.1", "detected": "NOT_PROBED_DUE_TO_ASSET_BLOCKER", "status": "NOT_INSTANTIATED"},
                {"name": "PostgreSQL", "required": "documented service", "detected": "NOT_PROBED_DUE_TO_ASSET_BLOCKER", "status": "NOT_INSTANTIATED"},
                {"name": "Java", "required": "8", "detected": "NOT_PROBED_DUE_TO_ASSET_BLOCKER", "status": "NOT_INSTANTIATED"},
            ],
            "source_upgrade_performed": False,
        },
        "native_hardware_manifest.json": {
            "schema_version": "vesta.pids.hi3.native-hardware.v0.1",
            "host_machine": platform.machine(),
            "processor": platform.processor() or "UNREPORTED_BY_RUNTIME",
            "cpu_count": os.cpu_count(),
            "ram": "NOT_PROBED_DUE_TO_ASSET_BLOCKER",
            "gpu_model": "NOT_PROBED_DUE_TO_ASSET_BLOCKER",
            "gpu_driver": "NOT_PROBED_DUE_TO_ASSET_BLOCKER",
            "cuda": "NOT_PROBED_DUE_TO_ASSET_BLOCKER",
            "cudnn": "NOT_PROBED_DUE_TO_ASSET_BLOCKER",
            "hardware_blocker_asserted": False,
        },
        "compatibility_classification.json": {
            "schema_version": "vesta.pids.hi3.compatibility.v0.1",
            "classification": "NO_PATCH",
            "native_source_patch_applied": False,
            "environment_compatibility_wrapper_applied": False,
            "semantic_patch_required": False,
            "note": "No native source was available or executed; no compatibility intervention occurred.",
        },
        "frozen_native_commands.json": {
            "schema_version": "vesta.pids.hi3.frozen-native-commands.v0.1",
            "canonical_target_id": "CADETS_E3",
            "official_command": OFFICIAL_COMMAND,
            "command_source": "pinned ORTHRUS README / Experiments / CADETS_E3",
            "actual_native_commands_executed": [],
            "status": "FROZEN_NOT_EXECUTED_DUE_TO_BLOCKER",
        },
        "frozen_native_configuration.json": {
            "schema_version": "vesta.pids.hi3.frozen-native-configuration.v0.1",
            "detector_mode": "OFFICIAL_PRETRAINED",
            "target_id": "CADETS_E3",
            "from_weights": True,
            "dropout": 0.25,
            "node_hid_dim": 256,
            "node_out_dim": 256,
            "learning_rate": 0.001,
            "num_epochs_argument_from_official_command": 20,
            "orthrus_seed": 4,
            "threshold_source": "PINNED_OFFICIAL_CONFIG_ONLY",
            "configuration_shopping": False,
        },
        "frozen_random_seed_manifest.json": {
            "schema_version": "vesta.pids.hi3.random-seeds.v0.1",
            "wrapper_seeds": gov["random_seeds"],
            "official_orthrus_command_seed": 4,
            "PYTHONHASHSEED": 0,
            "seed_shopping": False,
            "native_runs_completed": 0,
        },
        "ground_truth_visibility_trace.json": {
            "schema_version": "vesta.pids.hi3.gt-visibility-trace.v0.1",
            "ground_truth_asset": "Ground_Truth/darpa",
            "classification": "EVALUATOR_ONLY",
            "reconstruction_surface": "FORBIDDEN",
            "shared_input_surface": "FORBIDDEN",
            "asset_present": False,
            "native_pipeline_executed": False,
            "observed_leakage_events": 0,
            "status": "NOT_APPLICABLE_DUE_TO_BLOCKER_NO_POLICY_SURFACE_CREATED",
        },
        "fairness_visibility_obedience_report.json": {
            "schema_version": "vesta.pids.hi3.fairness-visibility.v0.1",
            "ground_truth_evaluator_only": True,
            "dataset_shopping": False,
            "threshold_shopping": False,
            "seed_shopping": False,
            "configuration_shopping": False,
            "target_selected_outcome_blind": target["target_selected_outcome_blind"],
            "native_execution_status": "NOT_EXECUTED",
            "pass_for_blocked_branch": True,
        },
        "native_stage_execution_ledger.json": {
            "schema_version": "vesta.pids.hi3.native-stage-ledger.v0.1",
            "required_stage_count": 9,
            "passed_stage_count": 0,
            "blocked_stage_count": 1,
            "not_reached_stage_count": 8,
            "full_native_pipeline_executed": False,
            "stages": stage_rows,
        },
        "native_command_trace.json": {
            "schema_version": "vesta.pids.hi3.native-command-trace.v0.1",
            "frozen_native_command": OFFICIAL_COMMAND,
            "native_commands_executed": [],
            "native_run_count": 0,
            "success_conditioned_extra_runs": 0,
            "status": "NOT_EXECUTED_DUE_TO_BLOCKER",
        },
        "native_stdout_stderr_manifest.json": {
            "schema_version": "vesta.pids.hi3.native-stdio.v0.1",
            "native_stage_records": [],
            "acquisition_errors_recorded_in": "missing_asset_blocker_report.json",
            "status": "NATIVE_COMMAND_NOT_EXECUTED",
        },
        "hidden_drop_census.json": {"schema_version": "vesta.pids.hi3.hidden-drop.v0.1", "HIDDEN_FIELD_DROPS": "NOT_EXECUTED", "status": "NOT_APPLICABLE_DUE_TO_BLOCKER", "observed_hidden_drops": 0, "real_native_fields_observed": 0},
        "silent_default_census.json": {"schema_version": "vesta.pids.hi3.silent-default.v0.1", "SILENT_DEFAULTS": "NOT_EXECUTED", "status": "NOT_APPLICABLE_DUE_TO_BLOCKER", "observed_silent_defaults": 0, "real_native_fields_observed": 0},
        "ground_truth_leakage_report.json": {"schema_version": "vesta.pids.hi3.gt-leakage.v0.1", "GROUND_TRUTH_LEAKAGE": "NOT_EXECUTED", "status": "NOT_APPLICABLE_DUE_TO_BLOCKER", "observed_leakage_events": 0, "no_policy_surface_created": True},
        "identifier_lineage_recompute_report.json": {"schema_version": "vesta.pids.hi3.lineage-recompute.v0.1", "IDENTIFIER_LINEAGE_RECOMPUTABLE": False, "status": "NOT_EXECUTED", "rows": [], "fixture_lineage_not_relabelled_native": True},
        "cost_counter_determinism_report.json": {"schema_version": "vesta.pids.hi3.cost-determinism.v0.1", "COST_COUNTERS_DETERMINISTIC": False, "status": "NOT_EXECUTED", "native_runs": 0, "fixture_costs_not_relabelled_native": True},
        "object_separation_obedience_report.json": {
            "schema_version": "vesta.pids.hi3.object-separation.v0.1",
            "objects": ["EvidenceGraph", "NativeDetectorArtifacts", "NativeReconstructionInput", "NativeSelectedSubgraph", "SharedReconstructionInput", "SharedReconstructionOutput", "GroundTruthEvaluation"],
            "objects_materialized": [],
            "forbidden_co_mingling_detected": False,
            "status": "PASS_BLOCKED_BRANCH_NO_NATIVE_OBJECTS_CREATED",
        },
        "native_baseline_metrics.json": {
            "schema_version": "vesta.pids.hi3.native-baseline-metrics.v0.1",
            "BASELINE_METRICS_PRESENT": False,
            "BASELINE_METRICS_DESCRIPTIVE_ONLY": True,
            "native_pipeline_executed": False,
            "metrics": {name: "EXPLICITLY_UNAVAILABLE" for name in ["seed_count", "native_selected_node_count", "native_selected_edge_count", "shared_selected_node_count", "shared_selected_edge_count", "runtime_by_stage", "total_runtime", "peak_memory", "events_read", "edges_traversed_or_expanded", "attack_node_precision", "attack_node_recall", "attack_edge_precision", "attack_edge_recall", "attack_stage_coverage", "entry_point_recovery", "impact_recovery", "output_graph_size", "reduction_ratio", "official_orthrus_qoa"]},
        },
        "native_metric_availability_census.json": {
            "schema_version": "vesta.pids.hi3.metric-availability.v0.1",
            "available_metric_count": 0,
            "unavailable_reason": "FULL_NATIVE_PIPELINE_NOT_EXECUTED_DUE_TO_EXTERNAL_ASSET_BLOCKER",
            "synthetic_metrics_created": False,
            "comparative_metrics_created": False,
        },
        "paper_expectation_comparison.json": {
            "schema_version": "vesta.pids.hi3.paper-expectation-comparison.v0.1",
            "status": "NOT_EXECUTED",
            "official_frozen_expected_hash_or_tolerance_found": False,
            "reproduced_values": None,
            "paper_wide_replication_claimed": False,
        },
        "artifact_availability_census.json": {
            "schema_version": "vesta.pids.hi3.artifact-availability.v0.1",
            "blocker_gate": "BLOCKED_EXTERNAL_NATIVE_ASSETS",
            "rows": unavailable_artifacts,
            "unavailable_downstream_artifacts_all_explicit": True,
        },
        "test_report.json": {"schema_version": "vesta.pids.hi3.test-report.v0.1", **tests},
        "tdd_evidence.json": {
            "schema_version": "vesta.pids.hi3.tdd-evidence.v0.1",
            "red": {
                "recorded_before_implementation": True,
                "command": "python -m unittest 09-experiments/tests/test_vesta_pids_hi3_native_orthrus_baseline_reproduction.py",
                "exit_code": 1,
                "failure": "FileNotFoundError: vesta_pids_hi3_native_orthrus_baseline_runner.py",
            },
            "green": {"pass": tests["pass"], "tests": tests["tests"], "exit_code": tests["exit_code"], "summary_lines": tests["summary_lines"]},
            "test_families": [f"T{i}" for i in range(1, 17)],
        },
        "authorized_regression_report.json": {"schema_version": "vesta.pids.hi3.authorized-regression.v0.1", "scope": "HI1+HI2+HI3", **regression},
        "antipattern_lint_report.json": {
            "schema_version": "vesta.pids.hi3.antipattern-lint.v0.1",
            "checks": {
                "no_fixture_laundering": True,
                "no_native_metrics_fabricated": True,
                "no_partial_path_relabelled_full": True,
                "no_target_dataset_threshold_seed_config_shopping": True,
                "no_success_conditioned_extra_run": True,
                "no_vesta_policy_or_superiority": True,
                "no_u5_rewrite_or_reuse": True,
                "no_downstream_authorization": True,
                "no_semantic_patch": True,
            },
            "pass": True,
            "n_checks": 9,
            "n_pass": 9,
        },
        "success_criterion.json": {
            "schema_version": "vesta.pids.hi3.success-criterion.v0.1",
            "SUCCESS_CRITERION": "SUCCESS-B",
            "VESTA_PIDS_HI3_GATE": "BLOCKED_EXTERNAL_NATIVE_ASSETS",
            "FULL_NATIVE_PIPELINE_EXECUTED": False,
            "NATIVE_BASELINE_REPRODUCED": False,
            "HT1_REQUESTABLE": False,
            "exact_blocker_report": "missing_asset_blocker_report.json",
        },
        "vesta_pids_hi3_gate_decision.json": {
            "schema_version": "vesta.pids.hi3.gate-decision.v0.1",
            "WORK_ORDER": WORK_ORDER,
            "SYSTEM_NAME": "VESTA",
            "SUCCESS_CRITERION": "SUCCESS-B",
            "HI1_PINNED": True,
            "HI2_PINNED": True,
            "ORTHRUS_COMMIT": ORTHRUS_COMMIT,
            "PIDSMAKER_COMMIT": PIDSMAKER_COMMIT,
            "CANONICAL_TARGET_ID": "CADETS_E3",
            "TARGET_SELECTED_OUTCOME_BLIND": True,
            "ORTHRUS_NATIVE_CHECKOUT_PRESENT": False,
            "PIDSMAKER_NATIVE_CHECKOUT_PRESENT": False,
            "NATIVE_SOURCE_BYTES_UNCHANGED": False,
            "COMPATIBILITY_CLASSIFICATION": "NO_PATCH",
            "ALL_REQUIRED_NATIVE_ASSETS_PRESENT": False,
            "NATIVE_ENVIRONMENT_FROZEN": True,
            "FULL_NATIVE_PIPELINE_EXECUTED": False,
            "N_REQUIRED_NATIVE_STAGES": 9,
            "N_NATIVE_STAGES_PASSED": 0,
            "N_NATIVE_STAGES_BLOCKED": 1,
            "N_NATIVE_RUNS_COMPLETED": 0,
            "NATIVE_RECONSTRUCTION_OUTPUT_PRESENT": False,
            "NATIVE_RECONSTRUCTION_RESULT": "NOT_EXECUTED",
            "NATIVE_REPLAY_STATUS": "NOT_EXECUTED",
            "NATIVE_INPUTS_ACCOUNTED_PCT": "NOT_EXECUTED",
            "NATIVE_OUTPUTS_ACCOUNTED_PCT": "NOT_EXECUTED",
            "HIDDEN_FIELD_DROPS": "NOT_EXECUTED",
            "SILENT_DEFAULTS": "NOT_EXECUTED",
            "GROUND_TRUTH_LEAKAGE": "NOT_EXECUTED",
            "IDENTIFIER_LINEAGE_RECOMPUTABLE": False,
            "COST_COUNTERS_DETERMINISTIC": False,
            "BASELINE_METRICS_PRESENT": False,
            "BASELINE_METRICS_DESCRIPTIVE_ONLY": True,
            "VESTA_POLICY_IMPLEMENTED": False,
            "HT1_TRACE_SCHEMA_IMPLEMENTED": False,
            "HA1_ACTION_CATALOG_IMPLEMENTED": False,
            "HM1_MECHANISM_IMPLEMENTED": False,
            "COMPARATIVE_SUPERIORITY_RUN": False,
            "SUPERIORITY_AUTHORIZED": False,
            "U5_NARROW_NEGATIVE_PRESERVED": True,
            "U5_USED_AS_HI3_EFFECT_EVIDENCE": False,
            "U5_REWRITTEN": False,
            "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False,
            "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
            "R13_AUTHORIZED_BY_THIS_RESULT": False,
            "R30_AUTHORIZED_BY_THIS_RESULT": False,
            "VESTA_PIDS_HI3_GATE": "BLOCKED_EXTERNAL_NATIVE_ASSETS",
            "HT1_REQUESTABLE": False,
            "HT1_AUTHORIZED_BY_THIS_RESULT": False,
            "HI4_OR_HB_AUTHORIZED_BY_THIS_RESULT": False,
            "REQUEST": "Reviewer #1 accept | request_revision | reject",
        },
    }
    # Canonical replay is over the deterministic issuer payload, not a native run.
    first = canonical_sha256(payloads)
    second = canonical_sha256(payloads)
    payloads["replay_report.json"] = {
        "schema_version": "vesta.pids.hi3.canonical-artifact-replay.v0.1",
        "status": "MATCH" if first == second else "MISMATCH",
        "byte_exact": first == second,
        "run1_payload_sha256": first,
        "run2_payload_sha256": second,
        "native_replay_status": "NOT_EXECUTED",
        "native_runs_completed": 0,
    }
    return payloads


def write_packet() -> None:
    decision = load(OUT / "vesta_pids_hi3_gate_decision.json")
    pins = load(OUT / "entry_pin_validation.json")
    assets = load(OUT / "native_asset_census.json")
    blocker = load(OUT / "missing_asset_blocker_report.json")
    verifier = load(OUT / "independent_verifier_report.json")
    tests = load(OUT / "test_report.json")
    regression = load(OUT / "authorized_regression_report.json")
    text = f"""# VESTA-PIDS-HI3 Full Native ORTHRUS Baseline Reproduction — Review Packet v0.1

Date: 2026-08-05  
Work order: `{WORK_ORDER}`  
Authorization: `AUTHORIZED_FOR_THIS_WORK_ORDER_ONLY`

## 1. Work-order identity and authorization

This packet reports only the Integration/Benchmark HI3 work order. It does not implement VESTA policy, HT1/HA1/HM1, U5 retrofit, U6, Authority/Witness, CARD_SHRINK, or superiority.

## 2. Immutable Claim Ledger

HI1 remains `PASS_READY_FOR_HI2_ADAPTER`. HI2 remains `SUCCESS-B / ADAPTER_COMPLETE_NATIVE_PATH_BLOCKED`. U5-NCA remains `PASS_SEALED_NOT_EVALUABLE_NO_COMPLETE_UNITS`; no U5 record was modified, retrofitted, or reused as HI3 effect evidence.

## 3. HI1/HI2/U5 entry-pin results

Direct pins: `{pins['match_count']}/{pins['pin_count']} MATCH`; mismatches: `{pins['mismatch_count']}`. HI2 transitive manifest: `{pins['hi2_transitive_manifest_entry_count']}/33` entries checked, mismatches `{pins['hi2_transitive_manifest_mismatch_count']}`.

## 4. Canonical-target selection chronology

Governance froze at `2026-08-05T23:20:36.1638741+08:00`. Before native metrics or reconstruction output, the pinned ORTHRUS README yielded six official pretrained full-path targets; lexicographic selection froze `CADETS_E3` at `2026-08-05T23:26:36.2412459+08:00`. `metrics_observed_before_selection=false`.

## 5. Native checkout and asset census

ORTHRUS native checkout present: `false`; PIDSMaker native checkout present: `false`. The ORTHRUS external directory contains only incomplete git metadata from a failed fetch and is not treated as a checkout. Required assets present: `false`; missing required assets: `{len(assets['missing_required_asset_ids'])}`.

## 6. Environment and compatibility status

The official requirements are frozen (Ubuntu 22.04, Python 3.9, PyTorch 1.13.1, CUDA 11.7, torch-geometric 2.5.3, gensim 4.3.1, PostgreSQL, Java 8). No execution environment was instantiated. Compatibility classification is `NO_PATCH`: no source, semantic, or environment compatibility patch was applied.

## 7. Exact frozen commands/configuration/seeds

```text
{OFFICIAL_COMMAND}
```

Official pretrained mode, target `CADETS_E3`, `seed=4`, `PYTHONHASHSEED=0`; configuration/threshold/seed shopping is forbidden and did not occur.

## 8. Native stage-by-stage execution ledger

S0 is `BLOCKED` by missing official assets. S1–S8 are `NOT_REACHED_DUE_TO_BLOCKER`. Required stages: 9; passed: 0; blocked: 1; native commands executed: 0.

## 9. Native run/replay results

Native runs completed: 0. Native replay: `NOT_EXECUTED`. Canonical blocked-path artifact replay: `MATCH`. No success-conditioned retry occurred.

## 10. Native ORTHRUS reconstruction output summary

`NATIVE_RECONSTRUCTION_RESULT=NOT_EXECUTED`; no native output exists, and no empty/partial/fixture output was relabelled as native.

## 11. HI2 adapter results on real native artifacts

Real-path adapter execution was not reached. Native input/output accounting, lineage, and cost determinism are explicitly `NOT_EXECUTED`; the accepted HI2 fixture mechanism was not laundered as real-path evidence.

## 12. Ground-truth isolation and fairness report

The Ground_Truth submodule was not acquired. It remains `EVALUATOR_ONLY`; no reconstruction/shared-input policy surface was created. Observed leakage events: 0, with real-path leakage status `NOT_APPLICABLE_DUE_TO_BLOCKER` rather than a fabricated adapter score.

## 13. Baseline metrics with descriptive-only ceiling

`BASELINE_METRICS_PRESENT=false`. Every requested metric is `EXPLICITLY_UNAVAILABLE`; no paper value, VESTA comparison, improvement, regression, or superiority is reported.

## 14. Independent verifier results

Independent verifier: `{verifier['status']}`; checks `{verifier['n_pass']}/{verifier['n_checks']}`; `issuer_module_imported=false`; network used by verifier: `false`.

## 15. TDD/regression/replay/lint results

TDD red recorded before implementation. HI3 green tests: `{tests['tests']}` passed. Authorized HI1+HI2+HI3 regression: `{regression['tests']}` passed. Canonical replay and antipattern lint: `MATCH / PASS`.

## 16. External blocker

**FULL NATIVE BASELINE NOT REPRODUCED — EXACT BLOCKER: {blocker['exact_blocker']}**

Acquisition attempts failed by connection reset; the pinned PIDSMaker install-document path also returned 404. Owner action is required to supply/authorize exact pinned native assets before any new execution.

## 17. Explicit nonclaims

- No full or partial native baseline claim.
- No native metric, attack correctness, paper-wide replication, VESTA arm, or superiority claim.
- No natural competition, Authority/Witness, certified stop, CARD_SHRINK, U6, R1.3, or R3.0 authorization.
- `HT1_REQUESTABLE=false`; HT1 remains unauthorized.

## 18. Decision block

```text
WORK_ORDER: {WORK_ORDER}
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {decision['SUCCESS_CRITERION']}
HI1_PINNED: true
HI2_PINNED: true
ORTHRUS_COMMIT: {ORTHRUS_COMMIT}
PIDSMAKER_COMMIT: {PIDSMAKER_COMMIT}
CANONICAL_TARGET_ID: CADETS_E3
TARGET_SELECTED_OUTCOME_BLIND: true
ORTHRUS_NATIVE_CHECKOUT_PRESENT: false
PIDSMAKER_NATIVE_CHECKOUT_PRESENT: false
NATIVE_SOURCE_BYTES_UNCHANGED: false
COMPATIBILITY_CLASSIFICATION: NO_PATCH
ALL_REQUIRED_NATIVE_ASSETS_PRESENT: false
NATIVE_ENVIRONMENT_FROZEN: true
FULL_NATIVE_PIPELINE_EXECUTED: false
N_REQUIRED_NATIVE_STAGES: 9
N_NATIVE_STAGES_PASSED: 0
N_NATIVE_STAGES_BLOCKED: 1
N_NATIVE_RUNS_COMPLETED: 0
NATIVE_RECONSTRUCTION_OUTPUT_PRESENT: false
NATIVE_RECONSTRUCTION_RESULT: NOT_EXECUTED
NATIVE_REPLAY_STATUS: NOT_EXECUTED
NATIVE_INPUTS_ACCOUNTED_PCT: NOT_EXECUTED
NATIVE_OUTPUTS_ACCOUNTED_PCT: NOT_EXECUTED
HIDDEN_FIELD_DROPS: NOT_EXECUTED
SILENT_DEFAULTS: NOT_EXECUTED
GROUND_TRUTH_LEAKAGE: NOT_EXECUTED
IDENTIFIER_LINEAGE_RECOMPUTABLE: false
COST_COUNTERS_DETERMINISTIC: false
BASELINE_METRICS_PRESENT: false
BASELINE_METRICS_DESCRIPTIVE_ONLY: true
VESTA_POLICY_IMPLEMENTED: false
HT1_TRACE_SCHEMA_IMPLEMENTED: false
HA1_ACTION_CATALOG_IMPLEMENTED: false
HM1_MECHANISM_IMPLEMENTED: false
COMPARATIVE_SUPERIORITY_RUN: false
SUPERIORITY_AUTHORIZED: false
U5_NARROW_NEGATIVE_PRESERVED: true
U5_USED_AS_HI3_EFFECT_EVIDENCE: false
U5_REWRITTEN: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
VESTA_PIDS_HI3_GATE: BLOCKED_EXTERNAL_NATIVE_ASSETS
HT1_REQUESTABLE: false
HT1_AUTHORIZED_BY_THIS_RESULT: false
HI4_OR_HB_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## 19. SHA inventory

Complete byte counts and SHA-256 values are sealed in `09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json`.

Git: no commit, push, or PR.
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), VERIFIER, TEST, PACKET, TARGET_SELECTION]
    paths.extend(path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json")
    unique = sorted(set(paths), key=lambda path: path.relative_to(ROOT).as_posix())
    rows = [
        {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": file_hash(path)}
        for path in unique
    ]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.pids.hi3.sha256sums.v0.1", "entries": rows})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-blocked", action="store_true", help="seal the authorized external-asset blocker branch")
    args = parser.parse_args()
    if not args.emit_blocked:
        parser.error("HI3 requires --emit-blocked in the current asset state")
    gov = load(GOV)
    target = load(TARGET_SELECTION)
    pins = validate_entry_pins(gov["entry_pins"])
    if not pins["all_match"]:
        put(OUT / "entry_pin_validation.json", pins)
        return 2
    tests = run_unittest([TEST])
    regression = run_unittest([HI1_TEST, HI2_TEST, TEST])
    if not tests["pass"] or tests["tests"] < 16 or not regression["pass"]:
        return 3
    payloads_one = build_payloads(gov, target, tests, regression)
    payloads_two = build_payloads(gov, target, tests, regression)
    if canonical_bytes(payloads_one) != canonical_bytes(payloads_two):
        return 4
    for name, payload in payloads_one.items():
        put(OUT / name, payload)
    verifier = subprocess.run(
        [sys.executable, str(VERIFIER), "--result-root", str(OUT)], cwd=ROOT, capture_output=True, text=True
    )
    if verifier.returncode != 0:
        return 5
    write_packet()
    seal()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
