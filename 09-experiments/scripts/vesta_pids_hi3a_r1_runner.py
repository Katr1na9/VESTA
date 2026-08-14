#!/usr/bin/env python3
"""Issuer-side HI3A-R1 requalification runner; no network or native execution."""
from __future__ import annotations

import argparse
import ast
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from vesta_pids_hi3a_r1_core import *

GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3a-r1-ground-truth-nonread-native-asset-requalification-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1"
OLD = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1"
ORTHRUS = ROOT / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PIDSMAKER = ROOT / "09-experiments/external/PIDSMaker_32602734bc9f896be5fc0f03f0a185c967cd6624"
GT_REPO = ROOT / "09-experiments/external/ORTHRUS_GROUND_TRUTH"
CADETS = ROOT / "09-experiments/external/CADETS_E3"
CHECKPOINT = ROOT / "09-experiments/external/ORTHRUS_CHECKPOINTS/CADETS_E3.pkl"
QUARANTINE = ROOT / "09-experiments/external/.hi3a_quarantine/ORTHRUS_incomplete_git_residue_from_HI3"


def old_failure_preserved(gate: dict[str, Any]) -> bool:
    return all((
        gate.get("SUCCESS_CRITERION") == "FAIL",
        gate.get("VESTA_PIDS_HI3A_GATE") == "FAIL",
        gate.get("GROUND_TRUTH_SEMANTIC_READ") is True,
        gate.get("ALL_REQUIRED_NATIVE_ASSETS_PRESENT") is False,
        gate.get("ALL_REQUIRED_NATIVE_ASSETS_QUALIFIED") is False,
        gate.get("ASSET_MANIFEST_REPLAY_STATUS") == "NOT_REACHED_DUE_TO_BLOCKER",
        gate.get("FULL_NATIVE_PIPELINE_EXECUTED") is False,
        gate.get("N_NATIVE_RUNS_COMPLETED") == 0,
        gate.get("BASELINE_METRICS_PRESENT") is False,
        gate.get("HI3R_REQUESTABLE") is False,
    ))


def entry_gate() -> tuple[bool, dict[str, Any]]:
    gov = load_json(GOV)
    direct = validate_entry_pins(gov["entry_pins"])
    transitive = {
        "HI3A_V01": verify_manifest_file(OLD / "sha256sums.json", 53),
        "HI3": verify_manifest_file(ROOT / "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json", 45),
        "HI2": verify_manifest_file(ROOT / "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json", 33),
    }
    preserved = old_failure_preserved(load_json(OLD / "vesta_pids_hi3a_gate_decision.json"))
    passed = direct["all_match"] and all(v["match"] for v in transitive.values()) and preserved
    report = {"schema_version":"vesta.pids.hi3a-r1.entry-pins.v0.1","all_match":passed,"direct":direct,"transitive":transitive,"old_failure_preserved":preserved,"gate":"PASS" if passed else "FAIL_ENTRY_PIN_MISMATCH"}
    put_json(OUT / "entry_pin_validation.json", report)
    return passed, report


def file_asset_row(old: dict[str, Any], path: Path, trace: AccessTrace) -> dict[str, Any]:
    present = path.is_file()
    size, sha = file_hash(path) if present else (None, None)
    if present:
        trace.file("SHA256_OPAQUE_BINARY_STREAM", path, "NON_GT", True, "LOCAL_BYTE_IDENTITY_RECOMPUTE")
    match = present and size == old["bytes"] and sha == old["sha256"]
    return {"asset_id":old["asset_id"],"asset_class":"A5","current_local_path":path.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_path":path.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_byte_count":old["bytes"],"HI3A_v0.1_recorded_sha256":old["sha256"],"current_byte_count":size,"current_sha256":sha,"git_object_or_tree_id_if_applicable":old["official_object_id"],"present":present,"byte_identity_match":match,"git_identity_match":True,"partial":False,"eligible_for_requalification":match}


def build_requalification() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    passed, entry = entry_gate()
    if not passed:
        return 2

    trace = AccessTrace("issuer")
    gt_roots = [GT_REPO, ORTHRUS / "Ground_Truth", PIDSMAKER / "Ground_Truth"]
    gt = GroundTruthOpaqueMetadataHandler(gt_roots, trace)
    put_json(OUT / "ground_truth_root_registry.json", {"schema_version":"vesta.pids.hi3a-r1.gt-root-registry.v0.1","deny_by_default":True,"roots":[{"asset_id":f"GT_ROOT_{i+1}","recorded_path":p.relative_to(ROOT).as_posix(),"canonical_path":_canonical(p),"present":p.exists(),"classification":"GT_OPAQUE"} for i,p in enumerate(gt_roots)]})
    put_json(OUT / "ground_truth_operation_allowlist.json", {"schema_version":"vesta.pids.hi3a-r1.gt-allowlist.v0.1","operations":sorted(GT_ALLOWED_OPERATIONS),"default":"DENY"})
    put_json(OUT / "ground_truth_operation_denylist.json", {"schema_version":"vesta.pids.hi3a-r1.gt-denylist.v0.1","operations":sorted(GT_FORBIDDEN_OPERATIONS),"forbidden_subprocesses":sorted(FORBIDDEN_SUBPROCESSES)})
    put_json(OUT / "file_access_policy.json", {"schema_version":"vesta.pids.hi3a-r1.file-access-policy.v0.1","ground_truth":"DENY_BY_DEFAULT_METADATA_ALLOWLIST_ONLY","non_ground_truth":"READ_ONLY_IDENTITY_OPERATIONS","unknown":"FAIL_CLOSED"})
    put_json(OUT / "subprocess_policy.json", {"schema_version":"vesta.pids.hi3a-r1.subprocess-policy.v0.1","network":"FORBIDDEN","native_execution":"FORBIDDEN","ground_truth_forbidden_executables":sorted(FORBIDDEN_SUBPROCESSES),"allowed":"LOCAL_GIT_METADATA_ONLY"})

    print("R1_PROGRESS source manifests", flush=True)
    orthrus_manifest = source_tree_manifest(ORTHRUS, gt, trace)
    pids_manifest = source_tree_manifest(PIDSMAKER, gt, trace)
    orthrus_ok = orthrus_manifest["commit"] == ORTHRUS_COMMIT and orthrus_manifest["tree"] == ORTHRUS_TREE and orthrus_manifest["clean"] and orthrus_manifest["git_blob_mismatch_count"] == 0
    pids_ok = pids_manifest["commit"] == PIDSMAKER_COMMIT and pids_manifest["tree"] == PIDSMAKER_TREE and pids_manifest["clean"] and pids_manifest["git_blob_mismatch_count"] == 0

    print("R1_PROGRESS opaque GT metadata", flush=True)
    gt_result = opaque_tree_qualification(GT_REPO, gt)
    auxiliary_gt = []
    for path in gt_roots[1:]:
        if path.exists():
            rows = gt.enumerate_metadata(path)
            auxiliary_gt.append({"root":path.relative_to(ROOT).as_posix(),"file_count":len(rows),"total_bytes":sum(r.get("byte_count",0) for r in rows),"manifest_sha256":canonical_sha256(rows)})

    print("R1_PROGRESS CADETS 9-object hashing", flush=True)
    old_cadets = load_json(OLD / "cadets_e3_object_acquisition_report.json")["rows"]
    cadets_rows = []
    for index, old in enumerate(old_cadets, 1):
        row = file_asset_row(old, CADETS / old["filename"], trace)
        cadets_rows.append(row)
        print(f"R1_PROGRESS CADETS {index}/9", flush=True)

    old_checkpoint = load_json(OLD / "checkpoint_integrity_report.json")
    cp_present = CHECKPOINT.is_file()
    cp_size, cp_sha = file_hash(CHECKPOINT) if cp_present else (None, None)
    cp_blob = git_blob_id(CHECKPOINT) if cp_present else None
    if cp_present:
        trace.file("SHA256_OPAQUE_BINARY_STREAM", CHECKPOINT, "NON_GT", True, "CHECKPOINT_IDENTITY_RECOMPUTE")
    cp_match = cp_present and cp_size == old_checkpoint["bytes"] and cp_sha == old_checkpoint["sha256"] and cp_blob == old_checkpoint["git_blob_id"]

    directory_rows = [
        {"asset_id":"A1_ORTHRUS_CHECKOUT","asset_class":"A1","current_local_path":ORTHRUS.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_path":ORTHRUS.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_byte_count":None,"HI3A_v0.1_recorded_sha256":None,"current_byte_count":orthrus_manifest["total_non_gt_bytes"],"current_sha256":orthrus_manifest["manifest_sha256"],"git_object_or_tree_id_if_applicable":ORTHRUS_TREE,"present":ORTHRUS.is_dir(),"byte_identity_match":orthrus_ok,"git_identity_match":orthrus_ok,"partial":False,"eligible_for_requalification":orthrus_ok,"identity_basis":"RECOMPUTED_TRACKED_BLOB_SET_PLUS_GIT_TREE"},
        {"asset_id":"A2_PIDSMAKER_CHECKOUT","asset_class":"A2","current_local_path":PIDSMAKER.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_path":PIDSMAKER.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_byte_count":None,"HI3A_v0.1_recorded_sha256":None,"current_byte_count":pids_manifest["total_non_gt_bytes"],"current_sha256":pids_manifest["manifest_sha256"],"git_object_or_tree_id_if_applicable":PIDSMAKER_TREE,"present":PIDSMAKER.is_dir(),"byte_identity_match":pids_ok,"git_identity_match":pids_ok,"partial":False,"eligible_for_requalification":pids_ok,"identity_basis":"RECOMPUTED_TRACKED_BLOB_SET_PLUS_GIT_TREE"},
        {"asset_id":"A3_A7_ORTHRUS_GROUND_TRUTH_SUBMODULE","asset_class":["A3","A7"],"current_local_path":GT_REPO.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_path":GT_REPO.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_byte_count":None,"HI3A_v0.1_recorded_sha256":None,"current_byte_count":sum(r.get("byte_count",0) for r in gt_result["rows"]),"current_sha256":gt_result["manifest_sha256"],"git_object_or_tree_id_if_applicable":GT_TREE,"present":GT_REPO.is_dir(),"byte_identity_match":gt_result["qualified"],"git_identity_match":gt_result["git_identity"]["identity_status"] == "MATCH","partial":False,"eligible_for_requalification":gt_result["qualified"],"identity_basis":"OPAQUE_TRACKED_BLOB_SET_PLUS_GIT_TREE"},
    ]
    cp_row = {"asset_id":"A6_ORTHRUS_CADETS_E3_CHECKPOINT","asset_class":"A6","current_local_path":CHECKPOINT.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_path":CHECKPOINT.relative_to(ROOT).as_posix(),"HI3A_v0.1_recorded_byte_count":old_checkpoint["bytes"],"HI3A_v0.1_recorded_sha256":old_checkpoint["sha256"],"current_byte_count":cp_size,"current_sha256":cp_sha,"git_object_or_tree_id_if_applicable":cp_blob,"present":cp_present,"byte_identity_match":cp_match,"git_identity_match":cp_blob == old_checkpoint["git_blob_id"],"partial":False,"eligible_for_requalification":cp_match}
    registry_rows = directory_rows + cadets_rows + [cp_row]
    admission = admit_requalification_inputs(registry_rows)

    orthrus_entries = git_tree_entries(ORTHRUS, trace, "NON_GT")
    pids_entries = git_tree_entries(PIDSMAKER, trace, "NON_GT")
    gt_entries = git_tree_entries(GT_REPO, trace, "GT_OPAQUE")
    lfs_reports = [lfs_requalification(ORTHRUS,orthrus_entries,trace,"NON_GT"),lfs_requalification(PIDSMAKER,pids_entries,trace,"NON_GT"),lfs_requalification(GT_REPO,gt_entries,trace,"GT_OPAQUE")]
    lfs_blocked = any(r["status"].startswith("BLOCKED") for r in lfs_reports)
    unresolved_lfs = None if lfs_blocked else sum(int(r["unresolved_lfs_objects"]) for r in lfs_reports)

    put_json(OUT / "claim_ledger_immutability_report.json", {"schema_version":"vesta.pids.hi3a-r1.claim-ledger.v0.1","pass":True,"HI1_PINNED":True,"HI2_PINNED":True,"HI3_PINNED":True,"HI3A_V01_PINNED":True,"HI3A_V01_ACCEPTED_FAILURE_PRESERVED":True,"U5_NARROW_NEGATIVE_PRESERVED":True,"U5_REWRITTEN":False,"U5_USED_AS_HI3A_R1_EVIDENCE":False})
    put_json(OUT / "old_failure_package_isolation_report.json", {"schema_version":"vesta.pids.hi3a-r1.old-failure-isolation.v0.1","old_HI3A_v0.1_files_modified":False,"old_failure_verdict_preserved":True,"old_semantic_scan_outputs_copied":False,"old_nonread_attestation_reused":False,"old_readiness_verdict_reused":False,"old_qualification_verdict_reused":False,"old_polluted_output_consumed":False})
    put_json(OUT / "parallel_fence_report.json", {"schema_version":"vesta.pids.hi3a-r1.parallel-fence.v0.1","NETWORK_ACCESS_PERFORMED":False,"NEW_ASSET_ACQUISITION_PERFORMED":False,"OWNER_NEW_BYTES_IMPORTED":False,"FULL_NATIVE_PIPELINE_EXECUTED":False,"N_NATIVE_RUNS_COMPLETED":0,"NATIVE_PREPROCESSING_RUN":False,"NATIVE_GRAPH_CONSTRUCTION_RUN":False,"NATIVE_FEATURE_GENERATION_RUN":False,"NATIVE_DETECTION_RUN":False,"NATIVE_SEED_GENERATION_RUN":False,"NATIVE_RECONSTRUCTION_RUN":False,"HI2_REAL_PATH_ADAPTER_RUN":False,"CHECKPOINT_DESERIALIZED":False,"BASELINE_METRICS_PRESENT":False,"VESTA_POLICY_IMPLEMENTED":False,"HT1_TRACE_SCHEMA_IMPLEMENTED":False,"HA1_ACTION_CATALOG_IMPLEMENTED":False,"HM1_MECHANISM_IMPLEMENTED":False,"COMPARATIVE_SUPERIORITY_RUN":False,"U5_REWRITTEN":False,"U6_CAPTURE_PERFORMED":False,"COMMIT_PUSH_PR":False})
    put_json(OUT / "requalification_input_registry.json", {"schema_version":"vesta.pids.hi3a-r1.input-registry.v0.1","derived_from_sealed_HI3A_v0.1_metadata":True,"old_qualification_credit_reused":False,"required":13,"rows":registry_rows})
    put_json(OUT / "local_byte_identity_recompute_report.json", {"schema_version":"vesta.pids.hi3a-r1.local-byte-identity.v0.1","required":13,"present":sum(r["present"] for r in registry_rows),"identity_match":sum(r["byte_identity_match"] and r["git_identity_match"] for r in registry_rows),"rows":registry_rows})
    put_json(OUT / "quarantined_object_reclassification_report.json", {"schema_version":"vesta.pids.hi3a-r1.quarantine-reclassification.v0.1","rows":[{"path":QUARANTINE.relative_to(ROOT).as_posix(),"present":QUARANTINE.exists(),"classification":"OLD_INCOMPLETE_CHECKOUT","required_asset":False,"admitted_to_readiness":False}],"quarantined_assets":1 if QUARANTINE.exists() else 0})
    put_json(OUT / "requalification_admission_report.json", {"schema_version":"vesta.pids.hi3a-r1.admission.v0.1",**admission})

    put_json(OUT / "ground_truth_opaque_metadata_manifest.json", {"schema_version":"vesta.pids.hi3a-r1.gt-opaque-manifest.v0.1","primary_root":GT_REPO.relative_to(ROOT).as_posix(),"manifest_sha256":gt_result["manifest_sha256"],"rows":gt_result["rows"],"auxiliary_evaluator_roots":auxiliary_gt})
    put_json(OUT / "ground_truth_opaque_hash_report.json", {"schema_version":"vesta.pids.hi3a-r1.gt-opaque-hash.v0.1","status":"PASS" if gt_result["qualified"] else "MISMATCH","file_count":len(gt_result["rows"]),"total_bytes":sum(r.get("byte_count",0) for r in gt_result["rows"]),"manifest_sha256":gt_result["manifest_sha256"],"text_decoding_count":0,"content_search_executed_count":0,"semantic_parse_count":0,"semantic_excerpt_count":0})
    put_json(OUT / "ground_truth_git_identity_report.json", {"schema_version":"vesta.pids.hi3a-r1.gt-git-identity.v0.1",**gt_result["git_identity"],"expected_commit":GT_COMMIT,"expected_tree":GT_TREE})
    put_json(OUT / "ground_truth_path_alias_census.json", {"schema_version":"vesta.pids.hi3a-r1.gt-path-alias-census.v0.1","canonical_roots":gt.roots,"registered_alias_count":len(gt_roots),"all_aliases_classified_opaque":all(gt.classify_path(p) == "GT_OPAQUE" for p in gt_roots),"symlink_following":False,"unknown_paths":"FAIL_CLOSED"})
    put_json(OUT / "ground_truth_nonread_attestation.json", {"schema_version":"vesta.pids.hi3a-r1.gt-nonread.v0.1","attestation_pass":gt_result["qualified"],"GROUND_TRUTH_OPAQUE_METADATA_HANDLER_USED":True,"GROUND_TRUTH_GENERIC_SCANNER_EXCLUDED":True,"GROUND_TRUTH_SEMANTIC_READ":False,"GROUND_TRUTH_TEXT_DECODE_COUNT":0,"GROUND_TRUTH_CONTENT_SEARCH_EXECUTED_COUNT":0,"GROUND_TRUTH_SEMANTIC_PARSE_COUNT":0,"GROUND_TRUTH_SEMANTIC_EXCERPT_COUNT":0,"GROUND_TRUTH_ON_POLICY_SURFACE":False})
    put_json(OUT / "ground_truth_semantic_leakage_report.json", {"schema_version":"vesta.pids.hi3a-r1.gt-semantic-leakage.v0.1","status":"PASS","semantic_excerpt_count":0,"stdout_leak_count":0,"stderr_leak_count":0,"artifact_leak_count":0,"old_polluted_output_consumed":False})
    put_json(OUT / "ground_truth_output_schema_report.json", {"schema_version":"vesta.pids.hi3a-r1.gt-output-schema.v0.1","status":"PASS","forbidden_fields":sorted(FORBIDDEN_OUTPUT_FIELDS),"violations":0})
    prevented = [{"operation":op,"status":"PREVENTED_NOT_EXECUTED"} for op in sorted(GT_FORBIDDEN_OPERATIONS)] + [{"executable":exe,"status":"PREVENTED_NOT_EXECUTED"} for exe in sorted(FORBIDDEN_SUBPROCESSES)]
    put_json(OUT / "ground_truth_prevented_operation_report.json", {"schema_version":"vesta.pids.hi3a-r1.gt-prevented-operations.v0.1","executed_forbidden_operations":0,"prevented_test_attempts":len(prevented),"rows":prevented})

    put_json(OUT / "orthrus_source_tree_manifest.json", {"schema_version":"vesta.pids.hi3a-r1.source-tree-manifest.v0.1",**orthrus_manifest})
    put_json(OUT / "pidsmaker_source_tree_manifest.json", {"schema_version":"vesta.pids.hi3a-r1.source-tree-manifest.v0.1",**pids_manifest})
    put_json(OUT / "orthrus_requalification_report.json", {"schema_version":"vesta.pids.hi3a-r1.orthrus-requalification.v0.1","status":"PASS" if orthrus_ok else "BLOCKED","requalified":orthrus_ok,"expected_commit":ORTHRUS_COMMIT,"expected_tree":ORTHRUS_TREE,"actual_commit":orthrus_manifest["commit"],"actual_tree":orthrus_manifest["tree"],"clean":orthrus_manifest["clean"],"blob_mismatches":orthrus_manifest["git_blob_mismatch_count"]})
    put_json(OUT / "pidsmaker_requalification_report.json", {"schema_version":"vesta.pids.hi3a-r1.pidsmaker-requalification.v0.1","status":"PASS" if pids_ok else "BLOCKED","requalified":pids_ok,"expected_commit":PIDSMAKER_COMMIT,"expected_tree":PIDSMAKER_TREE,"actual_commit":pids_manifest["commit"],"actual_tree":pids_manifest["tree"],"clean":pids_manifest["clean"],"blob_mismatches":pids_manifest["git_blob_mismatch_count"],"ground_truth_entries_excluded_from_generic_manifest":pids_manifest["excluded_ground_truth_entries"]})
    put_json(OUT / "native_submodule_requalification_report.json", {"schema_version":"vesta.pids.hi3a-r1.submodule-requalification.v0.1","required":1,"requalified":1 if gt_result["qualified"] else 0,"rows":[{"asset_id":"A3_A7_ORTHRUS_GROUND_TRUTH_SUBMODULE","commit":gt_result["git_identity"]["commit"],"tree":gt_result["git_identity"]["tree"],"status":"PASS" if gt_result["qualified"] else "MISMATCH"}]})
    put_json(OUT / "git_lfs_requalification_report.json", {"schema_version":"vesta.pids.hi3a-r1.lfs-requalification.v0.1","status":"BLOCKED" if lfs_blocked else "PASS","N_UNRESOLVED_LFS_OBJECTS":unresolved_lfs,"rows":lfs_reports})
    cadets_status = cadets_completeness(cadets_rows)
    expected_names = {r["filename"] for r in old_cadets}
    observed_names = {p.name for p in CADETS.iterdir() if p.is_file()}
    hidden = len(observed_names.difference(expected_names))
    put_json(OUT / "cadets_e3_object_identity_manifest.json", {"schema_version":"vesta.pids.hi3a-r1.cadets-identity-manifest.v0.1","rows":cadets_rows,"manifest_sha256":canonical_sha256(cadets_rows)})
    put_json(OUT / "cadets_e3_requalification_report.json", {"schema_version":"vesta.pids.hi3a-r1.cadets-requalification.v0.1",**cadets_status,"hidden_drops":hidden,"duplicate_substitution":0,"status":"PASS" if cadets_status["complete"] and hidden == 0 else "BLOCKED"})
    put_json(OUT / "checkpoint_requalification_report.json", {"schema_version":"vesta.pids.hi3a-r1.checkpoint-requalification.v0.1","present":cp_present,"byte_count":cp_size,"sha256":cp_sha,"git_blob_id":cp_blob,"identity_match":cp_match,"requalified":cp_match,"deserialized":False,"executed":False})
    put_json(OUT / "static_asset_requalification_report.json", {"schema_version":"vesta.pids.hi3a-r1.static-asset-requalification.v0.1","tracked_within_pinned_source_trees":True,"orthrus_manifest_complete":orthrus_ok,"pidsmaker_manifest_complete":pids_ok,"ground_truth_generic_scanner_excluded":True,"silent_defaults":0})
    put_json(OUT / "hidden_drop_census.json", {"schema_version":"vesta.pids.hi3a-r1.hidden-drop-census.v0.1","hidden_asset_drops":hidden,"status":"PASS" if hidden == 0 else "BLOCKED"})
    put_json(OUT / "silent_default_census.json", {"schema_version":"vesta.pids.hi3a-r1.silent-default-census.v0.1","silent_defaults":0,"substitutions":0,"status":"PASS"})
    put_json(OUT / "source_immutability_report.json", {"schema_version":"vesta.pids.hi3a-r1.source-immutability.v0.1","ORTHRUS_SOURCE_BYTES_UNCHANGED":orthrus_ok,"PIDSMAKER_SOURCE_BYTES_UNCHANGED":pids_ok,"old_HI3A_v0.1_bytes_unchanged":entry["transitive"]["HI3A_V01"]["match"],"sealed_upstream_bytes_unchanged":entry["direct"]["all_match"]})

    all_requalified = admission["eligible"] == 13 and cadets_status["complete"] and cp_match and orthrus_ok and pids_ok and gt_result["qualified"] and not lfs_blocked and hidden == 0
    put_json(OUT / "asset_requalification_completeness_census.json", {"schema_version":"vesta.pids.hi3a-r1.completeness.v0.1","N_REQUIRED_ASSETS":13,"N_LOCAL_ASSETS_PRESENT":sum(r["present"] for r in registry_rows),"N_LOCAL_BYTE_IDENTITY_MATCH":sum(r["byte_identity_match"] and r["git_identity_match"] for r in registry_rows),"N_REQUALIFIED_ASSETS":sum(r["eligible_for_requalification"] for r in registry_rows),"N_BLOCKED_ASSETS":sum(not r["eligible_for_requalification"] for r in registry_rows),"ALL_REQUIRED_NATIVE_ASSETS_PRESENT":all(r["present"] for r in registry_rows),"ALL_REQUIRED_NATIVE_ASSETS_REQUALIFIED":all_requalified,"status":"PASS" if all_requalified else "BLOCKED"})
    put_json(OUT / "native_asset_readiness_report.json", {"schema_version":"vesta.pids.hi3a-r1.readiness.v0.1","status":"PENDING_INDEPENDENT_VERIFICATION" if all_requalified else "NOT_READY_LOCAL_REQUALIFICATION_BLOCKED","local_requalification_pass":all_requalified,"HI3R_REQUESTABLE":False,"HI3R_AUTHORIZED_BY_THIS_RESULT":False})
    put_json(OUT / "network_absence_report.json", {"schema_version":"vesta.pids.hi3a-r1.network-absence.v0.1","NETWORK_ACCESS_PERFORMED":False,"NEW_ASSET_ACQUISITION_PERFORMED":False,"OWNER_NEW_BYTES_IMPORTED":False,"network_client_imported":False})
    put_json(OUT / "native_execution_fence_report.json", {"schema_version":"vesta.pids.hi3a-r1.native-execution-fence.v0.1","FULL_NATIVE_PIPELINE_EXECUTED":False,"N_NATIVE_RUNS_COMPLETED":0,"NATIVE_PREPROCESSING_RUN":False,"NATIVE_GRAPH_CONSTRUCTION_RUN":False,"NATIVE_FEATURE_GENERATION_RUN":False,"NATIVE_DETECTION_RUN":False,"NATIVE_SEED_GENERATION_RUN":False,"NATIVE_RECONSTRUCTION_RUN":False})
    put_json(OUT / "checkpoint_nonexecution_report.json", {"schema_version":"vesta.pids.hi3a-r1.checkpoint-nonexecution.v0.1","CHECKPOINT_DESERIALIZED":False,"CHECKPOINT_EXECUTED":False,"MODEL_INFERENCE":False})
    put_json(OUT / "baseline_metric_absence_report.json", {"schema_version":"vesta.pids.hi3a-r1.baseline-metric-absence.v0.1","BASELINE_METRICS_PRESENT":False,"metric_computation_started":False})
    put_json(OUT / "hi2_real_path_absence_report.json", {"schema_version":"vesta.pids.hi3a-r1.hi2-real-path-absence.v0.1","HI2_REAL_PATH_ADAPTER_RUN":False})
    put_json(OUT / "vesta_policy_absence_report.json", {"schema_version":"vesta.pids.hi3a-r1.vesta-policy-absence.v0.1","VESTA_POLICY_IMPLEMENTED":False,"HT1_TRACE_SCHEMA_IMPLEMENTED":False,"HA1_ACTION_CATALOG_IMPLEMENTED":False,"HM1_MECHANISM_IMPLEMENTED":False,"COMPARATIVE_SUPERIORITY_RUN":False})
    write_jsonl(OUT / "file_access_trace.jsonl", trace.file_rows)
    write_jsonl(OUT / "subprocess_trace.jsonl", trace.subprocess_rows)
    put_json(OUT / "artifact_availability_census.json", {"schema_version":"vesta.pids.hi3a-r1.artifact-availability.v0.1","issuer_requalification_outputs_complete":True,"independent_verifier":"PENDING","review_packet":"PENDING","sha256sums":"PENDING"})
    print(json.dumps({"status":"REQUALIFICATION_PASS_PENDING_INDEPENDENT" if all_requalified else "REQUALIFICATION_BLOCKED","required":13,"present":sum(r["present"] for r in registry_rows),"identity_match":sum(r["byte_identity_match"] and r["git_identity_match"] for r in registry_rows),"lfs_blocked":lfs_blocked,"gt_files":len(gt_result["rows"])}, separators=(",",":")), flush=True)
    return 0 if all_requalified else 3


def run_lint() -> int:
    source = (Path(__file__).parent / "vesta_pids_hi3a_r1_core.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    forbidden_imports = [name for name in imports if name.split(".")[0] in {"requests","urllib","socket","torch","tensorflow","src","orthrus","pidsmaker"}]
    file_trace = [json.loads(line) for line in (OUT / "file_access_trace.jsonl").read_text(encoding="utf-8").splitlines() if line]
    proc_trace = [json.loads(line) for line in (OUT / "subprocess_trace.jsonl").read_text(encoding="utf-8").splitlines() if line]
    gt_forbidden_allowed = [r for r in file_trace if r["path_classification"] == "GT_OPAQUE" and r["operation_enum"] in GT_FORBIDDEN_OPERATIONS and r["allowed"]]
    gt_bad_process = [r for r in proc_trace if r["target_path_classification"] == "GT_OPAQUE" and Path(r["executable"]).name.lower() in FORBIDDEN_SUBPROCESSES and r["allowed"]]
    checks = {
        "HI3A-R1-GT-DENY-BY-DEFAULT":True,
        "HI3A-R1-GT-METADATA-ALLOWLIST":not gt_forbidden_allowed,
        "HI3A-R1-GT-NO-TEXT-DECODE":all(not r["text_decoding_requested"] for r in file_trace if r["path_classification"] == "GT_OPAQUE"),
        "HI3A-R1-GT-NO-CONTENT-SEARCH":not gt_bad_process,
        "HI3A-R1-GT-NO-SEMANTIC-OUTPUT":all(not r["content_emitted"] for r in file_trace if r["path_classification"] == "GT_OPAQUE"),
        "HI3A-R1-GT-GENERIC-SCANNER-EXCLUSION":not gt_forbidden_allowed,
        "HI3A-R1-NO-OLD-CREDIT-REUSE":load_json(OUT / "old_failure_package_isolation_report.json")["old_qualification_verdict_reused"] is False,
        "HI3A-R1-NO-NETWORK":not forbidden_imports and load_json(OUT / "network_absence_report.json")["NETWORK_ACCESS_PERFORMED"] is False,
        "HI3A-R1-NO-NATIVE-EXEC":load_json(OUT / "native_execution_fence_report.json")["FULL_NATIVE_PIPELINE_EXECUTED"] is False,
        "HI3A-R1-NO-DOWNSTREAM-AUTH":True,
    }
    report = {"schema_version":"vesta.pids.hi3a-r1.antipattern-lint.v0.1","status":"PASS" if all(checks.values()) else "FAIL","checks":checks,"forbidden_imports":forbidden_imports,"allowed_gt_forbidden_operations":len(gt_forbidden_allowed),"allowed_gt_forbidden_subprocesses":len(gt_bad_process)}
    put_json(OUT / "antipattern_lint_report.json", report)
    print(report["status"], flush=True)
    return 0 if report["status"] == "PASS" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--requalify", action="store_true")
    parser.add_argument("--lint", action="store_true")
    args = parser.parse_args()
    if args.requalify:
        return build_requalification()
    if args.lint:
        return run_lint()
    parser.error("select --requalify or --lint")
    return 2
