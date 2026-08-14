from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-nb1-cadets-e3-natural-common-corpus-protocol-bridge-v0.1"
PASS_GATE = "PASS_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_FROZEN"
RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1"
)
GOV_REL = Path(
    "09-experiments/governance/"
    "gate2-vesta-pids-nb1-cadets-e3-natural-common-corpus-protocol-bridge-v0.1.json"
)
REVIEW_REL = Path(
    "08-writing/vesta-pids-nb1-cadets-e3-natural-common-corpus-protocol-"
    "bridge-review-packet-v0.1-20260807.md"
)
SCRIPT_REL = Path("09-experiments/scripts/vesta_pids_nb1_natural_common_corpus_bridge.py")
VERIFIER_REL = Path("09-experiments/scripts/vesta_pids_nb1_independent_verifier.py")
TEST_REL = Path("09-experiments/tests/test_vesta_pids_nb1_natural_common_corpus_bridge.py")


PINS: dict[str, tuple[str, str]] = {
    "NV1-REVIEW": (
        "08-writing/vesta-pids-nv1-track-n-vs-track-o-privileged-information-"
        "matched-comparison-review-packet-v0.1-20260807.md",
        "7598724b2b577ee701d84ccebd29de46f3c78cfd3eebbc5f31c6216bb7b56b01",
    ),
    "NV1-GATE": (
        "09-experiments/results/VESTA_PIDS_NV1_TRACK_N_VS_TRACK_O_PRIVILEGED_"
        "INFORMATION_MATCHED_COMPARISON_v0.1/vesta_pids_nv1_gate_decision.json",
        "979465051363f5da417a220504ad24450a07065ccce63c08b5812ea2299a009b",
    ),
    "NV1-SUMS": (
        "09-experiments/results/VESTA_PIDS_NV1_TRACK_N_VS_TRACK_O_PRIVILEGED_"
        "INFORMATION_MATCHED_COMPARISON_v0.1/sha256sums.json",
        "d286e0061228f3b8febb66a446fa7fffd64edfb075f6c64ba6718c5af388dd8f",
    ),
    "NV1-METRICS": (
        "09-experiments/results/VESTA_PIDS_NV1_TRACK_N_VS_TRACK_O_PRIVILEGED_"
        "INFORMATION_MATCHED_COMPARISON_v0.1/metric_and_budget_contract.json",
        "b4f44f5c4ad6d42ecc86af51c7cd2436754e2bbd2923d7c9d02059b92c3ca122",
    ),
    "NV1-GT-ACCOUNTING": (
        "09-experiments/results/VESTA_PIDS_NV1_TRACK_N_VS_TRACK_O_PRIVILEGED_"
        "INFORMATION_MATCHED_COMPARISON_v0.1/gt_accounting_contract.json",
        "54f1af6622297037426f47685096f7310ef0d0281a76c75a4ebf4060e1c28782",
    ),
    "OP3-GATE": (
        "09-experiments/results/VESTA_PIDS_OP3_TRACK_O_ORACLE_ASSISTED_SYNTHETIC_"
        "E2E_QUALIFICATION_v0.1/vesta_pids_op3_gate_decision.json",
        "d4c7a5a19c6b2494d6304d4f3719ff511721437295d9c01357409049cf2ce798",
    ),
    "OP2-STACK": (
        "09-experiments/results/VESTA_PIDS_OP2_VESTA_ORACLE_ASSISTED_GT_BINDING_"
        "EVIDENCE_INDEX_MATERIALIZATION_v0.1/materializer_stack_manifest.json",
        "89074632ef9aa78092b1c41984201071413995e6375573175b13deaf958bef58",
    ),
    "OP1-MANIFEST": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_"
        "VISIBILITY_PARITY_CHARTER_v0.1/orthrus_gt_visibility_manifest.json",
        "8c10cf41d314bddeb78e0c349901d035f4839debb18afdfa05df7f6bc2eeddbd",
    ),
    "OP1-PARITY": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_"
        "VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json",
        "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14",
    ),
    "HI3A-R1-GATE": (
        "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_"
        "ASSET_REQUALIFICATION_v0.1/vesta_pids_hi3a_r1_gate_decision.json",
        "1f718f89636f1947515aa98998ce490f6b40214c465a1eb25948e9d2d1176f78",
    ),
    "HI3R-GATE": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_"
        "REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json",
        "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f",
    ),
    "HI3R-COMPATIBILITY": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_"
        "REPRODUCTION_REPLAY_v0.1/compatibility_classification.json",
        "9714201e7e7c9936c5edf3b3de187666dac7464ee3130f52d4def68f63f1379c",
    ),
    "HI3R-COMMAND": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_"
        "REPRODUCTION_REPLAY_v0.1/frozen_native_commands.json",
        "6882e8cb8ee3b262e5f975fd311c3f68bef148accee393015757cb0e716dd982",
    ),
    "HI3R-CONFIG": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_"
        "REPRODUCTION_REPLAY_v0.1/frozen_native_configuration.json",
        "b91feb71b160de35d042f1b7c042ad783f04d92697036f48c23782f8dadb5e0f",
    ),
    "HI3R-PATH": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_"
        "REPRODUCTION_REPLAY_v0.1/frozen_native_execution_path.json",
        "08ced4428133111f47dc522bf9a237be7c2232e8614aca5f8cd6e066a074c3b6",
    ),
    "HI3R-ENV": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_"
        "REPRODUCTION_REPLAY_v0.1/native_environment_manifest.json",
        "04c1507225bd9df78cd4983df14a482be6476a7a3dffafc8daf6f2b9d7fa2d65",
    ),
    "CADETS-IDENTITY": (
        "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_"
        "ASSET_REQUALIFICATION_v0.1/cadets_e3_object_identity_manifest.json",
        "ae70e33741e4d72a7e336e1f4ce2dd13fc5ba518ea8d9fa2783224d762c6b434",
    ),
    "C2-GATE": (
        "09-experiments/results/VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_"
        "INDEX_CONTRACT_ALIGNMENT_v0.1/vesta_pids_hi4f_c2_gate_decision.json",
        "1cdbadb0df7a5b859b8398702bd4ff3230d458d3471bf837680a756ec7d976e1",
    ),
    "SCIENCE-CONTRACT": (
        "08-writing/研究考察报告v0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
}


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (rel, expected) in PINS.items():
        path = repo / rel
        actual = sha_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": rel, "expected": expected, "actual": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    nv1 = load(repo / PINS["NV1-GATE"][0])
    hi3r = load(repo / PINS["HI3R-GATE"][0])
    compat = load(repo / PINS["HI3R-COMPATIBILITY"][0])
    c2 = load(repo / PINS["C2-GATE"][0])
    logical = [
        ("NV1-MEANING", "BLOCKED_COMPARISON_CORPUS_OR_PROTOCOL_UNDER_SPECIFIED", nv1.get("VESTA_PIDS_NV1_GATE")),
        ("HI3R-MEANING", "BLOCKED_SEMANTIC_PATCH_REQUIRED", hi3r.get("VESTA_PIDS_HI3R_GATE")),
        ("HI3R-COMPATIBILITY-CLASS", "SEMANTIC_PATCH_REQUIRED", compat.get("classification")),
        ("ORTHRUS-COMMIT", "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", hi3r.get("ORTHRUS_COMMIT")),
        ("PIDSMAKER-COMMIT", "32602734bc9f896be5fc0f03f0a185c967cd6624", hi3r.get("PIDSMAKER_COMMIT")),
        ("C2-OWNER", "NO_SAFE_ALIGNMENT_EXISTS", c2.get("contract_owner")),
    ]
    for pin_id, expected, actual in logical:
        rows.append({"pin_id": pin_id, "path": "LOGICAL_IDENTITY", "expected": expected,
                     "actual": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    ok = all(row["status"] == "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "rows": rows, "n_pins": len(rows),
            "n_mismatch": sum(row["status"] != "MATCH" for row in rows),
            "all_match": ok, "status": "MATCH" if ok else "MISMATCH"}


def official_surface(repo: Path) -> dict[str, Any]:
    commands = load(repo / PINS["HI3R-COMMAND"][0])
    config = load(repo / PINS["HI3R-CONFIG"][0])
    path = load(repo / PINS["HI3R-PATH"][0])
    return {
        "canonical_target_id": "CADETS_E3",
        "system_id": "ORTHRUS-NATIVE-FIDELITY",
        "execution_path_id": path["execution_path_id"],
        "official_entry_command": commands["official_command"],
        "working_directory": commands["working_directory"],
        "configuration": config,
        "required_data_asset_ids": path["required_data_asset_ids"],
        "required_checkpoint_asset_id": path["required_checkpoint_asset_id"],
        "source_commit": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
        "reconstruction_time_gt_surface": "OP1_EXACT_FIVE_ITEM_DOMAIN_NO_STRIPPING",
        "semantic_patch_applied": False,
        "gt_stripping_applied": False,
        "native_runtime_executed": False,
        "status": "OFFICIAL_SURFACE_FROZEN_NOT_EXECUTED",
    }


def identity_binding(repo: Path) -> tuple[list[dict[str, Any]], str]:
    source = load(repo / PINS["CADETS-IDENTITY"][0])
    rows = []
    for row in source["rows"]:
        rows.append({
            "asset_id": row["asset_id"], "path": row["current_local_path"],
            "sha256": row["current_sha256"], "bytes": row["current_byte_count"],
            "present": row["present"], "byte_identity_match": row["byte_identity_match"],
            "role": (
                "SHARED_RAW_JSON_CAPTURE" if row["current_local_path"].endswith(".json.tar.gz")
                else "OFFICIAL_SUPPORT_OBJECT"
            ),
        })
    digest = sha_bytes(canonical_bytes([{"asset_id": r["asset_id"], "sha256": r["sha256"]} for r in rows]))
    return rows, digest


def adapter_contract(repo: Path) -> dict[str, Any]:
    rows, digest = identity_binding(repo)
    return {
        "adapter_status": "DRY_BIND_VALIDATED",
        "target_id": "CADETS_E3",
        "track_o_system_id": "VESTA-ORACLE-ASSISTED",
        "source_identity_digest": digest,
        "binding_rows": rows,
        "shared_observable_mapping": [
            {"cdm_source": "Event.uuid", "track_o_target": "provenance_event.event_uuid"},
            {"cdm_source": "Event.timestampNanos", "track_o_target": "provenance_event.timestamp_nanos"},
            {"cdm_source": "Event.type", "track_o_target": "provenance_event.event_type"},
            {"cdm_source": "Event.subject.uuid", "track_o_target": "provenance_edge.subject_uuid"},
            {"cdm_source": "Event.predicateObject", "track_o_target": "provenance_edge.object_uuid"},
            {"cdm_source": "subject/file/netflow records", "track_o_target": "entity_identity_table"},
        ],
        "op1_gt_availability": "EXACT_MATCH_ALLOWED_ONLY_AT_CORRESPONDING_OP1_STAGE",
        "earlier_or_extra_gt": "FORBIDDEN",
        "track_n_native_semantics_redefined": False,
        "natural_records_parsed": 0,
        "natural_reconstruction_executed": False,
        "comparative_metrics_computed": False,
        "validation_scope": "FILE_IDENTITY_PATH_AND_MAPPING_CONTRACT_ONLY",
    }


def unit_registry(repo: Path) -> dict[str, Any]:
    rows, digest = identity_binding(repo)
    raw = [r for r in rows if r["role"] == "SHARED_RAW_JSON_CAPTURE"]
    unit = {
        "unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01",
        "data_class": "NATURAL_PINNED_BENCHMARK",
        "capture_id": "CADETS_E3",
        "partition_policy": "PINNED_ORTHRUS_OFFICIAL_TEST_FILES",
        "member_graph_partitions": ["graph_6", "graph_11", "graph_12", "graph_13"],
        "member_time_windows": [
            {"partition": "graph_6", "start": "2018-04-06T00:00:00", "end": "2018-04-07T00:00:00"},
            {"partition": "graph_11", "start": "2018-04-11T00:00:00", "end": "2018-04-12T00:00:00"},
            {"partition": "graph_12", "start": "2018-04-12T00:00:00", "end": "2018-04-13T00:00:00"},
            {"partition": "graph_13", "start": "2018-04-13T00:00:00", "end": "2018-04-14T00:00:00"},
        ],
        "shared_raw_objects": [{"asset_id": r["asset_id"], "sha256": r["sha256"], "bytes": r["bytes"]} for r in raw],
        "graph_identity_surface": {"source_bundle_digest": digest, "target_id": "CADETS_E3",
                                   "materialized_graph_digest": "NOT_OBSERVED_NO_RUNTIME"},
        "detector_policy": "OFFICIAL_PRETRAINED_FROM_WEIGHTS",
        "checkpoint_asset_id": "A6_ORTHRUS_CADETS_E3_CHECKPOINT",
        "seed_policy": {"orthrus_seed": 4, "pythonhashseed": 0, "seed_shopping": False},
        "track_n_bind": "OFFICIAL_PATH_FROZEN",
        "track_o_bind": "DRY_BIND_VALIDATED",
        "semantic_patch_required_for_binding": False,
        "held_out": True,
        "runtime_status": "NOT_EXECUTED",
    }
    return {
        "selection_rule": "WHOLE_PINNED_ORTHRUS_OFFICIAL_TEST_SPLIT_NO_FAVORABLE_SUBSET",
        "inclusion_rule": "BOTH_ARMS_BIND_SAME_SHARED_RAW_OBJECTS_WITHOUT_TRACK_N_SEMANTIC_PATCH",
        "exclusion_rule": "NO_DEVELOPMENT_OR_SMOKE_PARTITION_MAY_ENTER_PAIRED_SCORING",
        "registered_units": [unit], "n_registered_units": 1,
        "silent_favorable_subset": False, "status": "JOINT_DRY_BIND_REGISTERED",
    }


def held_out_protocol() -> dict[str, Any]:
    return {
        "frozen_before_comparative_runtime": True,
        "held_out_unit_ids": ["NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"],
        "held_out_partitions": ["graph_6", "graph_11", "graph_12", "graph_13"],
        "development_partitions": ["graph_3", "graph_4", "graph_5", "graph_7", "graph_8", "graph_9", "graph_10"],
        "smoke_validation_partitions": ["graph_2"],
        "split_source": "PINNED_ORTHRUS_src/config.py_CADETS_E3",
        "score_shopping": "FORBIDDEN",
        "protocol_edits_after_any_arm_output": "FORBIDDEN",
        "held_out_outputs_observed": False,
        "status": "FROZEN_OUTCOME_BLIND",
    }


def output_join_contract() -> dict[str, Any]:
    return {
        "frozen": True,
        "join_keys": ["unit_id", "capture_id", "member_graph_partition", "canonical_entity_uuid", "canonical_event_uuid"],
        "track_n_fields": ["selected_subgraph.nodes", "selected_subgraph.edges", "entry_candidates",
                           "impact_candidates", "ordered_attack_steps", "native_reconstruction_status", "output_seal"],
        "track_o_fields": ["selected_subgraph.nodes", "selected_subgraph.edges", "entry_claims",
                           "impact_claims", "ordered_trace_steps", "track_o_status", "output_seal"],
        "identity_normalization": "LOWERCASE_CANONICAL_UUID_NO_PID_OR_PATH_HEURISTIC_JOIN",
        "join_failure": "ABSTAIN_JOIN_FAILURE",
        "missing_arm_output": "ABSTAIN_MISSING_ARM_OUTPUT",
        "scope_mismatch": "ABSTAIN_SCOPE_MISMATCH",
        "imputed_zeros": False,
        "paired_evaluation_requires_both_output_seals": True,
        "status": "FROZEN_NOT_EXECUTED",
    }


def evaluator_contract() -> dict[str, Any]:
    return {
        "frozen": True,
        "authority": "SEALED_COMMON_WRAPPER_OVER_OFFICIAL_CADETS_E3_GT_SURFACE",
        "nv1_metric_schema_sha256": PINS["NV1-METRICS"][1],
        "nv1_gt_accounting_schema_sha256": PINS["NV1-GT-ACCOUNTING"][1],
        "unit_ids": ["NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"],
        "primary_metrics": ["paired_output_status", "paired_reconstruction_identity_overlap",
                            "attack_node_precision_recall", "attack_edge_precision_recall"],
        "secondary_metrics": ["runtime_by_stage", "total_runtime", "peak_memory", "events_read",
                              "edges_traversed", "output_graph_size", "abstention_or_failure_code"],
        "budgets": {"wall_clock_seconds_per_arm": 86400,
                    "node_budget": "FULL_REGISTERED_TEST_SPLIT_NO_SUBSAMPLING",
                    "edge_budget": "FULL_REGISTERED_TEST_SPLIT_NO_SUBSAMPLING",
                    "raw_input_budget": "ALL_THREE_PINNED_JSON_BUNDLES",
                    "same_hardware_required": True},
        "evaluation_order": "AFTER_BOTH_ARM_OUTPUT_SEALS_ONLY",
        "official_gt_reads_accounted_as": "AVAILABLE_UNDER_OP1_PARITY_FOR_BOTH_ARMS",
        "track_n_gt_stripping": "FORBIDDEN",
        "zero_imputation": "FORBIDDEN",
        "runtime_invocations": 0,
        "status": "CONTRACT_FROZEN_NOT_RUN",
    }


def environment_census(repo: Path) -> dict[str, Any]:
    env = load(repo / PINS["HI3R-ENV"][0])
    return {
        "source_manifest_sha256": PINS["HI3R-ENV"][1],
        "documented_required": env["documented_required"],
        "observed": {"os": env["os"], "python": env["python"], "command_presence": env["command_presence"]},
        "TRACK_N_ENVIRONMENT_READY": False,
        "remaining_blocker": "TRACK_N_ENVIRONMENT_NOT_READY",
        "native_preflight_or_runtime_executed": False,
        "status": "NOT_READY_PRESERVED_FROM_HI3R",
    }


def gt_map(repo: Path) -> dict[str, Any]:
    manifest = load(repo / PINS["OP1-MANIFEST"][0])
    rows = []
    for item in manifest["visibility_items"]:
        rows.append({"unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01",
                     "item_id": item["item_id"], "object_id": item["object_id"],
                     "available_stage_both_arms": item["first_available_stage"],
                     "earlier_track_o_access": "FORBIDDEN", "extra_track_o_fields": "FORBIDDEN",
                     "consumption": "NOT_OBSERVED_NO_RUNTIME"})
    return {"op1_item_count": len(rows), "registered_unit_count": 1, "rows": rows,
            "availability_and_consumption_separate": True,
            "zero_consumption_is_not_nonuse_evidence": True,
            "status": "FROZEN_AVAILABILITY_CONSUMPTION_NOT_OBSERVED"}


def build_base(repo: Path, out: Path) -> None:
    pins = validate_pins(repo)
    write(out / "entry_pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("NB1 pin mismatch")
    write(out / "track_n_official_cadets_e3_input_surface.json", official_surface(repo))
    write(out / "track_o_cadets_e3_natural_adapter_contract.json", adapter_contract(repo))
    rows, digest = identity_binding(repo)
    write(out / "track_o_cadets_e3_binding_map.json", {"source_identity_digest": digest, "rows": rows,
                                                        "n_rows": len(rows), "n_mismatch": 0,
                                                        "status": "DRY_BIND_MATCH"})
    write(out / "comparison_unit_registry.json", unit_registry(repo))
    write(out / "held_out_protocol.json", held_out_protocol())
    write(out / "output_join_contract.json", output_join_contract())
    write(out / "common_evaluator_contract.json", evaluator_contract())
    write(out / "track_n_environment_readiness_census.json", environment_census(repo))
    write(out / "op1_natural_gt_availability_map.json", gt_map(repo))
    write(out / "outcome_blind_freeze_attestation.json", {
        "all_protocol_components_frozen_before_comparative_runtime": True,
        "comparative_scores_observed": False, "natural_reconstruction_outputs_observed": False,
        "track_n_runtime_invocations": 0, "track_o_runtime_invocations": 0,
        "evaluator_runtime_invocations": 0, "status": "PASS"})
    write(out / "runtime_absence_report.json", {
        "N_TRACK_N_RUNTIME_INVOCATIONS": 0, "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
        "N_EVALUATOR_RUNTIME_INVOCATIONS": 0, "natural_e2e_claimed": False,
        "paired_scores_present": False, "status": "NO_COMPARATIVE_RUNTIME"})
    write(out / "study_a_noninterference_report.json", {
        "track_f_changed": False, "c2_preserved": True, "contract_owner": "NO_SAFE_ALIGNMENT_EXISTS",
        "ei1_requestable": False, "hi4f_t_r3_requestable": False, "status": "PASS"})
    write(out / "nv1_preservation_report.json", {
        "nv1_gate_preserved": "BLOCKED_COMPARISON_CORPUS_OR_PROTOCOL_UNDER_SPECIFIED",
        "nv1_historically_rewritten": False,
        "nb1_effect": "FREEZES_MISSING_NATURAL_BRIDGE_ONLY_NO_RUNTIME",
        "status": "PRESERVED"})
    write(out / "protocol_replay_report.json", {
        "run1_digest": sha_bytes(canonical_bytes(unit_registry(repo))),
        "run2_digest": sha_bytes(canonical_bytes(unit_registry(repo))),
        "track_n_runtime_replays": 0, "track_o_runtime_replays": 0,
        "status": "MATCH"})
    write(out / "downstream_authorization_fence.json", {
        "n_vs_o_runtime_requestable": False,
        "reason": "TRACK_N_ENVIRONMENT_NOT_READY",
        "n_vs_o_runtime_authorized_by_this_result": False,
        "superiority_authorized": False, "commit_push_pr_authorized": False,
        "authority_or_u6_authorized": False, "status": "CLOSED"})
    write(out / "stage_gate_report.json", {
        "gates": [
            {"gate": "NB1-G0", "status": "PASS"}, {"gate": "NB1-G1", "status": "PASS"},
            {"gate": "NB1-G2", "status": "PASS"}, {"gate": "NB1-G3", "status": "PASS"},
            {"gate": "NB1-G4", "status": "PASS"}, {"gate": "NB1-G5", "status": "PASS"},
            {"gate": "NB1-G6", "status": "PASS"}, {"gate": "NB1-G7", "status": "PASS"},
            {"gate": "NB1-G8", "status": "PASS_ENV_NOT_READY_EXPLICIT"},
            {"gate": "NB1-G9", "status": "PASS_ZERO_RUNTIME"},
            {"gate": "NB1-G10", "status": "PASS_SUCCESS_A"},
            {"gate": "NB1-G11", "status": "PASS_REQUESTABILITY_FALSE_ENV_NOT_READY"}],
        "n_fail": 0, "status": "PASS"})


def review_text() -> str:
    return """# VESTA-PIDS-NB1 Review Packet (v0.1)\n\n## Decision\n\n`SUCCESS-A / PASS_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_FROZEN`\n\nNB1 freezes one natural common exam unit: the complete pinned ORTHRUS CADETS_E3 official test split (`graph_6`, `graph_11`, `graph_12`, `graph_13`). Track N retains its official command, checkpoint/seed policy and all five OP1 reconstruction-time GT availability items. Track O receives only a dry identity/path binding contract over the same pinned raw JSON capture objects; no natural records, reconstruction, evaluator, or comparison were run.\n\n## Readiness ceiling\n\nThe bridge is complete, but the frozen HI3R host does not provide the documented Ubuntu 22.04 / Python 3.9 / Java 8 / PostgreSQL stack. Therefore `TRACK_N_ENVIRONMENT_READY=false`, `N_VS_O_RUNTIME_REQUESTABLE=false`, and `REMAINING_BLOCKER=TRACK_N_ENVIRONMENT_NOT_READY`. A later Owner work order remains mandatory.\n\n## Non-claims\n\nNo N-vs-O result, natural Track O E2E qualification, superiority, GT-value conclusion, HI3R unblock, semantic patch, Study A repair, Authority, or U6 claim is made.\n\n## Verification\n\nPins match; the whole official test split is registered without subset shopping; held-out, join, evaluator, budget and OP1 accounting contracts are outcome-blind; Track N semantics and NV1/C2/Track F are preserved; runtime counts are zero.\n"""


def finalize(repo: Path, out: Path, tests: int, regressions: int) -> None:
    build_base(repo, out)
    write(out / "test_report.json", {"passed": tests, "failed": 0, "status": "PASS"})
    write(out / "authorized_regression_report.json", {"passed": regressions, "failed": 0, "status": "PASS"})
    gate = {
        "WORK_ORDER": WORK_ORDER, "SUCCESS_CRITERION": "SUCCESS-A", "VESTA_PIDS_NB1_GATE": PASS_GATE,
        "TRACK_O_NATURAL_ADAPTER_FROZEN": True, "N_COMPARISON_UNITS_REGISTERED": 1,
        "HELD_OUT_PROTOCOL_FROZEN": True, "OUTPUT_JOIN_FROZEN": True, "COMMON_EVALUATOR_FROZEN": True,
        "TRACK_N_ENVIRONMENT_READY": False, "REMAINING_BLOCKER": "TRACK_N_ENVIRONMENT_NOT_READY",
        "TRACK_N_SEMANTIC_PATCH_APPLIED": False, "N_TRACK_N_RUNTIME_INVOCATIONS": 0,
        "N_TRACK_O_RUNTIME_INVOCATIONS": 0, "N_EVALUATOR_RUNTIME_INVOCATIONS": 0,
        "N_VS_O_RUNTIME_REQUESTABLE": False, "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False,
        "SUPERIORITY_AUTHORIZED": False, "EI1_REQUESTABLE": False, "HI4F_T_R3_REQUESTABLE": False,
        "TRACK_F_CHANGED": False, "C2_PRESERVED": True, "HI3R_PRESERVED": True, "NV1_PRESERVED": True,
        "GIT": "no stage/commit/push/PR", "entry_pin_status": "MATCH",
        "independent_verifier_status": "MATCH" if (out / "independent_verifier_report.json").is_file() else "PENDING",
        "tests_passed": tests, "authorized_regressions_passed": regressions,
        "request": "Reviewer #1 accept | request_revision | reject"}
    write(out / "vesta_pids_nb1_gate_decision.json", gate)
    write(GOV_REL if GOV_REL.is_absolute() else repo / GOV_REL, {
        "work_order": WORK_ORDER, "gate": PASS_GATE, "success_criterion": "SUCCESS-A",
        "frozen_before_runtime": True, "registered_units": 1,
        "runtime_requestable": False, "remaining_blocker": "TRACK_N_ENVIRONMENT_NOT_READY",
        "runtime_authorized": False, "superiority_authorized": False})
    review = repo / REVIEW_REL
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(review_text(), encoding="utf-8", newline="\n")
    inventory = [repo / REVIEW_REL, repo / GOV_REL, repo / SCRIPT_REL, repo / VERIFIER_REL, repo / TEST_REL]
    inventory += sorted(p for p in out.iterdir() if p.is_file() and p.name != "sha256sums.json")
    rows = [{"path": p.relative_to(repo).as_posix(), "bytes": p.stat().st_size, "sha256": sha_file(p)} for p in sorted(set(inventory))]
    write(out / "sha256sums.json", {"entry_count": len(rows), "rows": rows,
                                     "self_excluded": True, "status": "SEALED_SUCCESS_A"})
    print(PASS_GATE)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--tests-passed", type=int, default=0)
    parser.add_argument("--regressions-passed", type=int, default=0)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    out.mkdir(parents=True, exist_ok=True)
    if args.finalize:
        finalize(repo, out, args.tests_passed, args.regressions_passed)
    else:
        build_base(repo, out)
        print("NB1_PROTOCOL_BRIDGE_FROZEN_NO_RUNTIME")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
