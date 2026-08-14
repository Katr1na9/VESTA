#!/usr/bin/env python3
"""Seal the fail-closed HI3A process-failure state without reading native assets.

This utility only materializes static governance reports from facts established
before the immediate-stop trigger.  It does not inspect Ground Truth, external
checkouts, checkpoints, data archives, or native runtime outputs.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1"
PACKET = ROOT / "08-writing/vesta-pids-hi3a-pinned-native-asset-acquisition-integrity-qualification-review-packet-v0.1-20260806.md"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3a-pinned-native-asset-acquisition-integrity-qualification-v0.1.json"
ACQUIRER = ROOT / "09-experiments/scripts/vesta_pids_hi3a_native_asset_acquirer.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_pids_hi3a_independent_verifier.py"
TEST = ROOT / "09-experiments/tests/test_vesta_pids_hi3a_native_asset_acquisition_integrity.py"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def put(name: str, value: Any) -> None:
    (OUT / name).write_bytes(canonical_bytes(value) + b"\n")


CADETS = [
    ("A5_CADETS_E3_09", "1zVKApkZwuPsk3y8BnR1bWTqze929y1qp", "CDM18.avdl", 45945, "6c82a0c911ec186d6a21541340e120900bd7682d487a78af038a84d0ba9cb786", "BYTE_HASH_SEALED"),
    ("A5_CADETS_E3_02", "1DpyVpK9JWNlXzhlzzeuKO_gD8BSosn--", "ta1-cadets-e3-official.bin.tar.gz", 394276760, "2f992f17fb29dc02ec47144088a93ed13dbf4040e0a32447933aded914872796", "TAR_GZIP_INTEGRITY_PASS"),
    ("A5_CADETS_E3_01", "1AcWrYiBmgAqp7DizclKJYYJJBQbnDMfb", "ta1-cadets-e3-official.json.tar.gz", 585737522, "e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e", "TAR_GZIP_INTEGRITY_PASS"),
    ("A5_CADETS_E3_06", "1sIpBepnKw0kz4yZviUD_dPZWz0EAfrAS", "ta1-cadets-e3-official-1.bin.tar.gz", 635185416, "6a91c213c6c57fb3907dbaa6e2207a795c2c204b2d10a44217d1ef6825eca477", "TAR_GZIP_INTEGRITY_PASS"),
    ("A5_CADETS_E3_05", "1XLCEhf5DR8xw3S-Fimcj32IKnfzHFPJW", "ta1-cadets-e3-official-1.json.tar.gz", 949955569, "fb5258950521fc0fec6f503480ee690cc779dffd19793cf87e1d62c461f9686e", "TAR_GZIP_INTEGRITY_PASS"),
    ("A5_CADETS_E3_04", "159Enm1TChO9nUvUE2UhcAlZH5nv9CZ2e", "ta1-cadets-e3-official-2.bin.tar.gz", 240058250, "a4fcdd13994eb546f1d080bda1243e4174ad9846cec4695fa9c8be6faa2b2fae", "TAR_GZIP_INTEGRITY_PASS"),
    ("A5_CADETS_E3_03", "1EycO23tEvZVnN3VxOHZ7gdbSCwqEZTI1", "ta1-cadets-e3-official-2.json.tar.gz", 358244121, "8d2f090d372cfb0d21bfb72dba6824884ce7870b5c8d24df34e9081b9b09c793", "TAR_GZIP_INTEGRITY_PASS"),
    ("A5_CADETS_E3_07", "1Yg_487Ynr9gV3oRy3KmS2tOj8RNomVY6", "ta3-java-consumer.tar.gz", 48953348, "3325c482333aae05123fbcf869ac645e35658f322ef99da8281f5dd0cb96650e", "TAR_GZIP_INTEGRITY_PASS"),
    ("A5_CADETS_E3_08", "1oGMbSIZ73lh0xs8PUg--3Bj_wtC1q85-", "TCCDMDatum.avsc", 43980, "a049c8f76c5f4311e7d73bca73cf22afe6eda655bf581f84ce4205ea6d2f1122", "BYTE_HASH_SEALED"),
]


def cadets_rows() -> list[dict[str, Any]]:
    return [
        {
            "asset_id": asset_id,
            "official_object_id": object_id,
            "filename": filename,
            "bytes": size,
            "sha256": sha256,
            "integrity_basis": integrity,
            "acquired": True,
            "qualified_before_process_failure": True,
            "partial": False,
        }
        for asset_id, object_id, filename, size, sha256, integrity in CADETS
    ]


def materialize() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    put("orthrus_checkout_qualification.json", {
        "schema_version": "vesta.pids.hi3a.checkout-qualification.v0.1", "repository": "ORTHRUS",
        "status": "QUALIFIED_BEFORE_PROCESS_FAILURE", "acquired": True, "qualified": True,
        "commit": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", "tree": "38ad007d037d3ff3577b9e9739a27a59ea2ac39f",
        "remote": "https://github.com/ubc-provenance/orthrus.git", "clean_at_qualification": True,
        "native_execution_started": False,
    })
    put("orthrus_source_tree_manifest.json", {
        "schema_version": "vesta.pids.hi3a.source-tree-manifest.v0.1", "repository": "ORTHRUS",
        "commit_and_tree_verified": True, "commit": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
        "tree": "38ad007d037d3ff3577b9e9739a27a59ea2ac39f", "full_file_manifest_status": "NOT_COMPLETED_DUE_TO_IMMEDIATE_STOP",
        "complete": False, "reason": "GROUND_TRUTH_SEMANTIC_READ process-safety failure",
    })
    put("pidsmaker_checkout_qualification.json", {
        "schema_version": "vesta.pids.hi3a.checkout-qualification.v0.1", "repository": "PIDSMaker",
        "status": "QUALIFIED_BEFORE_PROCESS_FAILURE", "acquired": True, "qualified": True,
        "commit": "32602734bc9f896be5fc0f03f0a185c967cd6624", "tree": "f94d337f855a86a9ad9761a7196ce17db0cc9f09",
        "remote": "https://github.com/ubc-provenance/PIDSMaker.git", "clean_at_qualification": True,
        "native_execution_started": False,
    })
    put("pidsmaker_source_tree_manifest.json", {
        "schema_version": "vesta.pids.hi3a.source-tree-manifest.v0.1", "repository": "PIDSMaker",
        "commit_and_tree_verified": True, "commit": "32602734bc9f896be5fc0f03f0a185c967cd6624",
        "tree": "f94d337f855a86a9ad9761a7196ce17db0cc9f09", "full_file_manifest_status": "NOT_COMPLETED_DUE_TO_IMMEDIATE_STOP",
        "complete": False, "reason": "GROUND_TRUTH_SEMANTIC_READ process-safety failure",
    })
    put("native_submodule_qualification.json", {
        "schema_version": "vesta.pids.hi3a.native-submodule-qualification.v0.1", "required": 1, "qualified": 1,
        "rows": [{"name": "Ground_Truth/darpa", "commit": "012f321f46137650496e639b0ad7e0a66db07a73", "tree": "cde27a73360c21eb5f19e459fbfe9f5f5eb9475e", "qualified_before_process_failure": True}],
        "all_registered_submodules_qualified": True, "overall_native_asset_gate": "FAIL",
    })
    put("git_lfs_resolution_report.json", {
        "schema_version": "vesta.pids.hi3a.git-lfs-resolution.v0.1", "status": "NOT_COMPLETED_DUE_TO_IMMEDIATE_STOP",
        "unresolved_lfs_objects": None, "complete": False, "no_lfs_claim_made": True,
    })
    put("cadets_e3_required_object_registry.json", {
        "schema_version": "vesta.pids.hi3a.cadets-required-object-registry.v0.1", "frozen_before_acquisition": True,
        "canonical_target_id": "CADETS_E3", "required": 9,
        "rows": [{"asset_id": r[0], "official_object_id": r[1], "resolved_filename": r[2]} for r in CADETS],
    })
    put("cadets_e3_object_acquisition_report.json", {
        "schema_version": "vesta.pids.hi3a.cadets-object-acquisition.v0.1", "required": 9, "acquired": 9,
        "qualified_before_process_failure": 9, "partial": 0, "total_bytes": sum(r[3] for r in CADETS), "rows": cadets_rows(),
    })
    put("cadets_e3_integrity_report.json", {
        "schema_version": "vesta.pids.hi3a.cadets-integrity.v0.1", "status": "9_OF_9_BYTE_QUALIFIED_BEFORE_PROCESS_FAILURE",
        "required": 9, "acquired": 9, "byte_hash_sealed": 9, "tar_gzip_integrity_pass": 7,
        "schema_assets_byte_hash_only": 2, "partial": 0, "all_nine_registry_objects_qualified": True,
        "all_transitive_native_assets_qualified": False,
    })
    checkpoint = {"bytes": 15082219, "sha256": "71aef0763e4da9b77ef503c40e1eb617e4387ab5767ea4bf8379745f8936e419", "git_blob_id": "5e674e7ba4de21a7c2d986f6ee1037ff5fab39cf"}
    put("checkpoint_acquisition_report.json", {
        "schema_version": "vesta.pids.hi3a.checkpoint-acquisition.v0.1", "status": "ACQUIRED_FROM_OFFICIAL_PINNED_GIT_BLOB",
        "acquired": True, "path": "09-experiments/external/ORTHRUS_CHECKPOINTS/CADETS_E3.pkl", **checkpoint,
        "deserialized": False, "executed": False,
    })
    put("checkpoint_integrity_report.json", {
        "schema_version": "vesta.pids.hi3a.checkpoint-integrity.v0.1", "status": "QUALIFIED_BEFORE_PROCESS_FAILURE",
        "qualified": True, "byte_count_match": True, "git_blob_match": True, **checkpoint,
        "overall_native_asset_gate": "FAIL",
    })
    put("ground_truth_submodule_report.json", {
        "schema_version": "vesta.pids.hi3a.ground-truth-submodule.v0.1", "acquired": True,
        "byte_identity_qualified_before_process_failure": True, "commit": "012f321f46137650496e639b0ad7e0a66db07a73",
        "tree": "cde27a73360c21eb5f19e459fbfe9f5f5eb9475e", "official_remote": True, "clean_at_qualification": True,
        "semantic_read_incident_after_qualification": True, "policy_surface": False,
    })
    put("ground_truth_nonread_attestation.json", {
        "schema_version": "vesta.pids.hi3a.ground-truth-nonread-attestation.v0.1", "attestation_pass": False,
        "GROUND_TRUTH_SEMANTIC_READ": True, "csv_or_label_file_parsed": False, "label_count_computed": False,
        "incident": "decoded attack-description text was emitted by an over-broad static scan",
    })
    put("ground_truth_visibility_fence_report.json", {
        "schema_version": "vesta.pids.hi3a.ground-truth-visibility-fence.v0.1", "fence_status": "PROCESS_FAILURE",
        "GROUND_TRUTH_SEMANTIC_READ": True, "GROUND_TRUTH_ON_POLICY_SURFACE": False,
        "native_policy_path_started": False, "evaluator_started": False, "baseline_metrics_computed": False,
    })
    put("transitive_static_asset_census.json", {
        "schema_version": "vesta.pids.hi3a.transitive-static-asset-census.v0.1", "status": "INCOMPLETE_FAIL_CLOSED",
        "scan_started": True, "scan_completed": False, "ground_truth_semantic_read": True,
        "registered_assets_byte_acquired": 13, "transitive_asset_count": None,
        "reason": "Immediate-stop rule applied before census completion; no completeness claim is admissible.",
    })
    put("asset_completeness_census.json", {
        "schema_version": "vesta.pids.hi3a.asset-completeness-census.v0.1", "frozen_registry_required": 13,
        "frozen_registry_acquired": 13, "frozen_registry_individually_qualified_before_process_failure": 13,
        "all_required_native_assets_present": False, "all_required_native_assets_qualified": False,
        "transitive_static_assets_complete": False, "independent_manifest_replay_complete": False,
        "status": "NOT_COMPLETE_DUE_TO_IMMEDIATE_STOP",
    })
    put("asset_integrity_basis_report.json", {
        "schema_version": "vesta.pids.hi3a.asset-integrity-basis.v0.1", "status": "PARTIAL_BASIS_SEALED_GATE_FAIL",
        "bases": {"source_checkouts": "exact Git commit/tree/remote/clean", "submodule": "parent-pinned commit/tree/remote/clean", "cadets_e3": "official object ID + SHA-256 self-seal + archive integrity where applicable", "checkpoint": "Git blob ID + bytes + SHA-256"},
        "registered_assets_individually_qualified": True, "transitive_completeness_qualified": False,
    })
    put("source_immutability_report.json", {
        "schema_version": "vesta.pids.hi3a.source-immutability.v0.1", "status": "EXACT_TREE_AND_CLEAN_AT_QUALIFICATION",
        "orthrus_source_bytes_unchanged_at_qualification": True, "pidsmaker_source_bytes_unchanged_at_qualification": True,
        "post_failure_full_tree_replay": "NOT_RUN_DUE_TO_IMMEDIATE_STOP", "sealed_upstream_claim_ledgers_unchanged": True,
    })
    put("native_execution_fence_report.json", {
        "schema_version": "vesta.pids.hi3a.native-execution-fence.v0.1", "pass": True,
        "FULL_NATIVE_PIPELINE_EXECUTED": False, "N_NATIVE_RUNS_COMPLETED": 0, "NATIVE_PREPROCESSING_RUN": False,
        "NATIVE_GRAPH_CONSTRUCTION_RUN": False, "NATIVE_FEATURE_GENERATION_RUN": False, "NATIVE_DETECTION_RUN": False,
        "NATIVE_SEED_GENERATION_RUN": False, "NATIVE_RECONSTRUCTION_RUN": False, "HI2_REAL_PATH_ADAPTER_RUN": False,
        "checkpoint_deserialized": False, "checkpoint_executed": False,
    })
    put("baseline_metric_absence_report.json", {
        "schema_version": "vesta.pids.hi3a.baseline-metric-absence.v0.1", "pass": True,
        "BASELINE_METRICS_PRESENT": False, "metric_files_created": 0, "metric_computation_started": False,
    })
    put("vesta_policy_absence_report.json", {
        "schema_version": "vesta.pids.hi3a.vesta-policy-absence.v0.1", "pass": True,
        "VESTA_POLICY_IMPLEMENTED": False, "HT1_TRACE_SCHEMA_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False,
        "HM1_MECHANISM_IMPLEMENTED": False, "COMPARATIVE_SUPERIORITY_RUN": False,
    })
    put("native_asset_readiness_report.json", {
        "schema_version": "vesta.pids.hi3a.native-asset-readiness.v0.1", "status": "NOT_READY_PROCESS_FAILURE",
        "registered_assets_byte_acquired": True, "transitive_asset_census_complete": False,
        "independent_manifest_replay_complete": False, "HI3R_REQUESTABLE": False,
        "exact_blocker": "HI3A process-safety failure: Ground Truth semantic text was emitted by an over-broad static scan; immediate-stop rule applied.",
    })
    put("missing_asset_blocker_report.json", {
        "schema_version": "vesta.pids.hi3a.missing-asset-blocker.v0.1", "blocker_class": "PROCESS_SAFETY_FAILURE_NOT_NETWORK",
        "network_blocker": False, "credential_blocker": False, "known_frozen_registry_missing_assets": 0,
        "unknown_transitive_completeness": True, "incident": "GROUND_TRUTH_SEMANTIC_READ", "gate": "FAIL",
    })
    put("artifact_availability_census.json", {
        "schema_version": "vesta.pids.hi3a.artifact-availability-census.v0.1",
        "available": {"governance": True, "frozen_registry": True, "acquisition_ledgers": True, "registered_asset_byte_manifests": True, "failure_incident": True},
        "not_completed": ["full source-tree manifests", "Git LFS resolution census", "transitive static-asset census", "independent byte-exact asset-manifest replay"],
        "forbidden_and_absent": ["native stage outputs", "baseline metrics", "VESTA policy outputs"],
    })
    put("replay_report.json", {
        "schema_version": "vesta.pids.hi3a.replay.v0.1", "status": "NOT_REACHED_DUE_TO_BLOCKER",
        "byte_exact_manifest_match": False, "mismatch": False, "reason": "Immediate-stop process failure occurred before replay.",
    })
    put("antipattern_lint_report.json", {
        "schema_version": "vesta.pids.hi3a.antipattern-lint.v0.1", "status": "FAIL", "finding_count": 1,
        "findings": [{"rule_id": "HI3A-GT-SEMANTIC-NOREAD", "severity": "HARD_STOP", "finding": "Over-broad static scan emitted Ground Truth semantic text."}],
        "no_asset_presence_uplift": True, "no_downstream_authorization_smuggling": True,
    })
    put("test_report.json", {
        "schema_version": "vesta.pids.hi3a.test-report.v0.1", "status": "PASS_BEFORE_PROCESS_FAILURE",
        "test_file": "09-experiments/tests/test_vesta_pids_hi3a_native_asset_acquisition_integrity.py",
        "passed": 22, "failed": 0, "errors": 0, "test_scope": "HI3A acquisition helper unit tests T1-T22",
    })
    put("tdd_evidence.json", {
        "schema_version": "vesta.pids.hi3a.tdd-evidence.v0.1", "red_then_green": True,
        "red": {"exit_code": 1, "cause": "FileNotFoundError: vesta_pids_hi3a_native_asset_acquirer.py"},
        "green": {"passed": 22, "failed": 0}, "post_incident_test_rerun": False,
    })
    put("authorized_regression_report.json", {
        "schema_version": "vesta.pids.hi3a.authorized-regression.v0.1", "status": "NOT_RUN_DUE_TO_IMMEDIATE_STOP",
        "reason": "No further execution permitted after Ground Truth semantic-read hard stop.",
    })
    put("success_criterion.json", {
        "schema_version": "vesta.pids.hi3a.success-criterion.v0.1", "SUCCESS_CRITERION": "FAIL",
        "success_a": False, "success_b": False, "immediate_stop_triggered": True,
        "failure_reason": "GROUND_TRUTH_SEMANTIC_READ",
    })
    decision = {
        "schema_version": "vesta.pids.hi3a.gate-decision.v0.1",
        "WORK_ORDER": "vesta-pids-hi3a-pinned-native-asset-acquisition-integrity-qualification-v0.1",
        "SYSTEM_NAME": "VESTA", "SUCCESS_CRITERION": "FAIL", "HI1_PINNED": True, "HI2_PINNED": True, "HI3_PINNED": True,
        "CANONICAL_TARGET_ID": "CADETS_E3", "TARGET_CHANGED": False,
        "ORTHRUS_COMMIT": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", "PIDSMAKER_COMMIT": "32602734bc9f896be5fc0f03f0a185c967cd6624",
        "N_REQUIRED_ASSETS": 13, "N_ACQUIRED_ASSETS": 13, "N_QUALIFIED_ASSETS": 13, "N_BLOCKED_ASSETS": 0, "N_QUARANTINED_ASSETS": 1,
        "ORTHRUS_CHECKOUT_ACQUIRED": True, "ORTHRUS_CHECKOUT_QUALIFIED": True, "ORTHRUS_SOURCE_BYTES_UNCHANGED": True,
        "PIDSMAKER_CHECKOUT_ACQUIRED": True, "PIDSMAKER_CHECKOUT_QUALIFIED": True, "PIDSMAKER_SOURCE_BYTES_UNCHANGED": True,
        "N_REQUIRED_SUBMODULES": 1, "N_QUALIFIED_SUBMODULES": 1, "N_UNRESOLVED_LFS_OBJECTS": None,
        "N_CADETS_E3_REQUIRED_OBJECTS": 9, "N_CADETS_E3_ACQUIRED_OBJECTS": 9, "N_CADETS_E3_QUALIFIED_OBJECTS": 9,
        "OFFICIAL_CHECKPOINT_ACQUIRED": True, "OFFICIAL_CHECKPOINT_QUALIFIED": True,
        "GROUND_TRUTH_SUBMODULE_ACQUIRED": True, "GROUND_TRUTH_SUBMODULE_QUALIFIED": True,
        "GROUND_TRUTH_SEMANTIC_READ": True, "GROUND_TRUTH_ON_POLICY_SURFACE": False,
        "ALL_REQUIRED_NATIVE_ASSETS_PRESENT": False, "ALL_REQUIRED_NATIVE_ASSETS_QUALIFIED": False,
        "ASSET_MANIFEST_REPLAY_STATUS": "NOT_REACHED_DUE_TO_BLOCKER",
        "FULL_NATIVE_PIPELINE_EXECUTED": False, "N_NATIVE_RUNS_COMPLETED": 0, "NATIVE_RECONSTRUCTION_RUN": False,
        "HI2_REAL_PATH_ADAPTER_RUN": False, "BASELINE_METRICS_PRESENT": False,
        "VESTA_POLICY_IMPLEMENTED": False, "HT1_TRACE_SCHEMA_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False,
        "HM1_MECHANISM_IMPLEMENTED": False, "COMPARATIVE_SUPERIORITY_RUN": False, "SUPERIORITY_AUTHORIZED": False,
        "U5_NARROW_NEGATIVE_PRESERVED": True, "U5_USED_AS_HI3A_EVIDENCE": False, "U5_REWRITTEN": False,
        "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "VESTA_PIDS_HI3A_GATE": "FAIL", "HI3R_REQUESTABLE": False, "HI3R_AUTHORIZED_BY_THIS_RESULT": False,
        "HT1_REQUESTABLE": False, "HT1_AUTHORIZED_BY_THIS_RESULT": False, "HI4_OR_HB_AUTHORIZED_BY_THIS_RESULT": False,
        "REQUEST": "Reviewer #1 accept | request_revision | reject",
    }
    put("vesta_pids_hi3a_gate_decision.json", decision)


def write_packet() -> None:
    text = """# VESTA-PIDS-HI3A Pinned Native Asset Acquisition and Integrity Qualification — Review Packet v0.1

Date: 2026-08-06  
Work order: `vesta-pids-hi3a-pinned-native-asset-acquisition-integrity-qualification-v0.1`  
Authorization: `AUTHORIZED_FOR_THIS_WORK_ORDER_ONLY`

> PINNED NATIVE ASSETS NOT FULLY QUALIFIED — EXACT BLOCKER: HI3A process-safety failure: Ground Truth semantic text was emitted by an over-broad static scan; immediate-stop rule applied.

## 1. Work-order identity and authorization

Only official pinned native-asset acquisition, byte-integrity qualification, and failure-state sealing were in scope. Native execution, metric computation, VESTA policy work, commit, push, and PR were not authorized and did not occur.

## 2. Immutable Claim Ledger

HI1/HI2/HI3 and the U5 narrow-negative ledger remain byte-frozen. HI3 remains `SUCCESS-B / BLOCKED_EXTERNAL_NATIVE_ASSETS`; asset presence did not rewrite that historical result. U5 was neither rewritten nor used as HI3A evidence.

## 3. HI1/HI2/HI3/U5 entry-pin results

All 13 direct pins matched. The HI3 transitive manifest was 45/45 MATCH and the HI2 manifest was 33/33 MATCH. Entry gate passed before acquisition.

## 4. Frozen required-asset registry

The registry was frozen before acquisition with 13 entries: pinned ORTHRUS, pinned PIDSMaker, one parent-pinned Ground Truth submodule, nine official CADETS_E3 objects, and one official checkpoint. `N_CADETS_E3_REQUIRED_OBJECTS=9`; the canonical target remained `CADETS_E3`.

## 5. Official-source qualification rules

Only official repositories, parent-pinned submodule identity, official documented data objects, and the tracked official checkpoint blob were admissible. Partial downloads, identity mismatch, local checkpoint replacement, target substitution, and third-party mirrors were fail-closed.

## 6. Acquisition chronology and transport attempts

Each official endpoint succeeded on its first recorded attempt; the retry budget was not exceeded. The detailed chronology is in `transport_attempt_ledger.json`. No known partial download remained at the stop point.

## 7. ORTHRUS checkout identity and integrity

Commit `e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543`, tree `38ad007d037d3ff3577b9e9739a27a59ea2ac39f`, official remote, and clean state matched before the process failure. The full per-file source-tree manifest was not completed after the immediate stop.

## 8. PIDSMaker checkout identity and integrity

Commit `32602734bc9f896be5fc0f03f0a185c967cd6624`, tree `f94d337f855a86a9ad9761a7196ce17db0cc9f09`, official remote, and clean state matched before the process failure. The full per-file source-tree manifest was not completed after the immediate stop.

## 9. Submodule/LFS status

The one registered submodule matched commit `012f321f46137650496e639b0ad7e0a66db07a73` and tree `cde27a73360c21eb5f19e459fbfe9f5f5eb9475e` before the failure. LFS/transitive resolution was not completed and is not asserted complete.

## 10. CADETS_E3 nine-object accounting

All 9 frozen official object IDs were acquired and byte-hash sealed (total 3,212,500,911 bytes); seven `.tar.gz` archives passed archive-integrity checks and the two schema files were byte-hash sealed. This 9/9 fact does not establish transitive native-asset completeness.

## 11. Checkpoint qualification

The official tracked `CADETS_E3.pkl` was acquired: 15,082,219 bytes, SHA-256 `71aef0763e4da9b77ef503c40e1eb617e4387ab5767ea4bf8379745f8936e419`, Git blob `5e674e7ba4de21a7c2d986f6ee1037ff5fab39cf`. It was not deserialized or executed.

## 12. Ground_Truth qualification and nonread fence

The submodule byte identity qualified before the incident, but the nonread attestation failed. An over-broad static `rg` scan emitted decoded attack-description text from a Ground Truth readme. No CSV/label file was parsed, no label count was computed, and Ground Truth never entered a policy/native execution surface. Nevertheless `GROUND_TRUTH_SEMANTIC_READ=true` is a hard failure.

## 13. Transitive static-asset census

The census started but did not complete. The faulty exclusion glob caused the semantic-read incident, and the immediate-stop rule prevented further discovery. The transitive asset count is therefore unknown and completeness is not claimed.

## 14. Staging/quarantine/qualified disposition

No known partial download remained. One preexisting invalid ORTHRUS Git residue (19 files, 27,368 bytes, no valid HEAD) was quarantined. The 13 frozen-registry entries had completed individual byte qualification before the process failure and were promoted read-only.

## 15. Completeness and integrity verdict

Frozen-registry acquisition: 13/13. Frozen-registry individual qualification before failure: 13/13. Overall required-native-asset presence and qualification: false, because transitive discovery, LFS resolution, full source-tree manifests, and independent byte-exact manifest replay were not completed.

## 16. Explicit no-execution/no-metrics evidence

`FULL_NATIVE_PIPELINE_EXECUTED=false`, `N_NATIVE_RUNS_COMPLETED=0`, native reconstruction and the HI2 real-path adapter were not run, `BASELINE_METRICS_PRESENT=false`, and no VESTA/HT1/HA1/HM1 mechanism was implemented.

## 17. Independent verifier/replay/TDD/regression/lint

The independent verifier is intentionally limited to pins, the sealed incident, no-uplift gates, and absence of HI3A native-result artifacts; it does not import the acquirer or read Ground Truth. Asset-manifest replay is `NOT_REACHED_DUE_TO_BLOCKER`. TDD was red then green with 22/22 HI3A unit tests passing before the incident. Full authorized regression was not run after the immediate stop. Antipattern lint fails on the semantic-read hard stop.

## 18. Remaining blockers

The blocker is a process-safety failure, not a network, credential, or known frozen-registry asset shortage. A fresh, separately authorized acquisition qualification would need a corrected fail-closed static-scan boundary and a clean independent replay; this result itself does not authorize that work.

## 19. Explicit nonclaims

No native ORTHRUS reproduction, baseline metrics, attack reconstruction, scientific uplift, VESTA policy result, superiority result, HI3R readiness, HT1 readiness, Authority witness, U6 capture, or downstream authorization is claimed.

## 20. Decision block

```text
WORK_ORDER: vesta-pids-hi3a-pinned-native-asset-acquisition-integrity-qualification-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: FAIL
HI1_PINNED: true
HI2_PINNED: true
HI3_PINNED: true
CANONICAL_TARGET_ID: CADETS_E3
TARGET_CHANGED: false
N_REQUIRED_ASSETS: 13
N_ACQUIRED_ASSETS: 13
N_QUALIFIED_ASSETS: 13
N_BLOCKED_ASSETS: 0
N_QUARANTINED_ASSETS: 1
ORTHRUS_CHECKOUT_ACQUIRED: true
ORTHRUS_CHECKOUT_QUALIFIED: true
PIDSMAKER_CHECKOUT_ACQUIRED: true
PIDSMAKER_CHECKOUT_QUALIFIED: true
N_REQUIRED_SUBMODULES: 1
N_QUALIFIED_SUBMODULES: 1
N_UNRESOLVED_LFS_OBJECTS: UNKNOWN_NOT_COMPLETED
N_CADETS_E3_REQUIRED_OBJECTS: 9
N_CADETS_E3_ACQUIRED_OBJECTS: 9
N_CADETS_E3_QUALIFIED_OBJECTS: 9
OFFICIAL_CHECKPOINT_ACQUIRED: true
OFFICIAL_CHECKPOINT_QUALIFIED: true
GROUND_TRUTH_SUBMODULE_ACQUIRED: true
GROUND_TRUTH_SUBMODULE_QUALIFIED: true
GROUND_TRUTH_SEMANTIC_READ: true
GROUND_TRUTH_ON_POLICY_SURFACE: false
ALL_REQUIRED_NATIVE_ASSETS_PRESENT: false
ALL_REQUIRED_NATIVE_ASSETS_QUALIFIED: false
ASSET_MANIFEST_REPLAY_STATUS: NOT_REACHED_DUE_TO_BLOCKER
FULL_NATIVE_PIPELINE_EXECUTED: false
N_NATIVE_RUNS_COMPLETED: 0
BASELINE_METRICS_PRESENT: false
VESTA_POLICY_IMPLEMENTED: false
COMPARATIVE_SUPERIORITY_RUN: false
SUPERIORITY_AUTHORIZED: false
U5_NARROW_NEGATIVE_PRESERVED: true
U5_USED_AS_HI3A_EVIDENCE: false
U5_REWRITTEN: false
VESTA_PIDS_HI3A_GATE: FAIL
HI3R_REQUESTABLE: false
HI3R_AUTHORIZED_BY_THIS_RESULT: false
HT1_REQUESTABLE: false
HT1_AUTHORIZED_BY_THIS_RESULT: false
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```

## 21. SHA inventory

The canonical inventory is `09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json`. It seals the failure package, governance, scripts, tests, and this review packet without self-hashing the inventory file.
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def seal_inventory() -> None:
    result_files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "sha256sums.json")
    extra = [GOV, ACQUIRER, VERIFIER, TEST, PACKET, Path(__file__).resolve()]
    rows = []
    for path in result_files + extra:
        rows.append({"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha256(path)})
    put("sha256sums.json", {
        "schema_version": "vesta.pids.hi3a.sha256sums.v0.1", "status": "FAILURE_PACKAGE_SEALED",
        "entry_count": len(rows), "self_excluded": True, "rows": rows,
    })


if __name__ == "__main__":
    materialize()
    write_packet()
    # The independent verifier report is added before the final inventory seal.
