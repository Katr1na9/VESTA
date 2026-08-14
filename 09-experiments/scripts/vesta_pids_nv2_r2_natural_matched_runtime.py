from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping


WORK_ORDER = (
    "vesta-pids-nv2-r2-track-n-vs-track-o-cadets-e3-natural-privileged-"
    "matched-runtime-comparison-after-ne3-v0.1"
)
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
PARTITIONS = ["graph_6", "graph_11", "graph_12", "graph_13"]
OFFICIAL_TRACK_N_COMMAND = (
    "PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights "
    "--detection.gnn_training.encoder.graph_attention.dropout=0.25 "
    "--detection.gnn_training.node_hid_dim=256 "
    "--detection.gnn_training.node_out_dim=256 "
    "--detection.gnn_training.lr=0.001 "
    "--detection.gnn_training.num_epochs=20 --seed=4"
)

EXPECTED_TABLE_COUNTS = {
    "subject_node_table": 224146,
    "file_node_table": 316878,
    "netflow_node_table": 2143601,
    "event_table": 36484667,
}

DEFAULT_PINS: dict[str, tuple[str, str]] = {
    "NE3_REVIEW": (
        "08-writing/vesta-pids-ne3-orthrus-cadets-e3-materialization-review-packet-v0.1-20260811.md",
        "83d6e6dd48e5d51af837846c344a29b98310f26f0e93c9616beb558c5a793ff3",
    ),
    "NE3_GATE": (
        "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/vesta_pids_ne3_gate_decision.json",
        "0f7d2cac6eebae08be1275ba16726b0a0d4b0d26020542c131720ebcbb5996f3",
    ),
    "NE3_SUMS": (
        "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/sha256sums.json",
        "7fa51ee34139f4033ed516c5c6d6017dc8211ac3eed6a5094be4f5bc53a825f9",
    ),
    "NE3_DB": (
        "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/cadets_e3_database_population_report.json",
        "b5090744ba15a96d249619e37ff275830a3056ca1f2b9ab76bd71f37643d61f3",
    ),
    "NE3_SECURITY": (
        "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/security_exposure_fence.json",
        "fcf0d41bec9c80692d561f297cd424d392b0362f8846d42b0e6e128dc2d551f7",
    ),
    "TO1_GATE": (
        "09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/vesta_pids_to1_gate_decision.json",
        "4291ac09eba2a3893ec1a311e28c63373f3edcd01773ade399f676e060a7da13",
    ),
    "TO1_ADAPTER": (
        "09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/track_o_cadets_e3_natural_adapter_executable_attestation.json",
        "20d263ab67c4c313d436c50be7a70dd038daef251a676876e0a834f786764e59",
    ),
    "NB1_GATE": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json",
        "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e",
    ),
    "NB1_UNIT": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/comparison_unit_registry.json",
        "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd",
    ),
    "NB1_EVALUATOR": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/common_evaluator_contract.json",
        "de0c85b47f42b7883c1fcc55ef5fffee78c6a4910b1e767d86bd7746ce582d52",
    ),
    "NB1_JOIN": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/output_join_contract.json",
        "e3d261af0e73acc3e800b7cd263cb906cf1c8f9bdd9013fcf3bad0135099fb57",
    ),
    "NE2_R2_GATE": (
        "09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/vesta_pids_ne2r2_gate_decision.json",
        "0e2714d30864a455d885decff1cffa963bd8c99f69952f62f2ea6931cd5e8f89",
    ),
    "NE2_R2_TARGET": (
        "09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/track_n_target_environment_identity.json",
        "52fd9fd525a0bceda229d64efdf35db305cc42265b49eef7bfb48d0746aece08",
    ),
    "OP1_PARITY": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json",
        "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14",
    ),
    "OP1_GT_MANIFEST": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/orthrus_gt_visibility_manifest.json",
        "8c10cf41d314bddeb78e0c349901d035f4839debb18afdfa05df7f6bc2eeddbd",
    ),
    "SCIENCE_CONTRACT": (
        "08-writing/研究考察报告v0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
}


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_pins(
    root: Path, pins: Mapping[str, tuple[str, str]] = DEFAULT_PINS
) -> dict[str, Any]:
    rows = []
    for pin_id, (relative_path, expected_sha256) in sorted(pins.items()):
        path = root / relative_path
        actual_sha256 = sha256_file(path) if path.is_file() else None
        rows.append(
            {
                "pin_id": pin_id,
                "path": relative_path.replace("\\", "/"),
                "expected_sha256": expected_sha256,
                "actual_sha256": actual_sha256,
                "status": "MATCH" if actual_sha256 == expected_sha256 else "MISMATCH",
            }
        )
    n_mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {
        "n_pins": len(rows),
        "n_mismatch": n_mismatch,
        "rows": rows,
        "status": "MATCH" if n_mismatch == 0 else "MISMATCH",
    }


def _environment_ready(evidence: Mapping[str, Any], pin_report: Mapping[str, Any]) -> bool:
    stack = evidence.get("ne2_r2_stack", {})
    ingest = evidence.get("ne3_ingest", {})
    to1 = evidence.get("to1_pipeline", {})
    return all(
        [
            pin_report.get("status") == "MATCH",
            pin_report.get("n_mismatch") == 0,
            stack.get("status") == "READY",
            stack.get("requirements_pass") == 11,
            stack.get("requirements_total") == 11,
            stack.get("cuda_available") is True,
            int(stack.get("cuda_device_count", 0)) >= 1,
            ingest.get("status") == "READY",
            ingest.get("data_target") == "/opt/vesta-cadets-e3-raw-v0.1",
            ingest.get("raw_json_member_count") == 10,
            ingest.get("postgres_host") == "127.0.0.1",
            ingest.get("credential_smoke") == "cadets_e3|postgres",
            ingest.get("listen_addresses") == "localhost",
            ingest.get("table_counts") == EXPECTED_TABLE_COUNTS,
            ingest.get("source_manifest_status") == "MATCH",
            ingest.get("source_manifest_files") == 65,
            ingest.get("source_manifest_mismatch") == 0,
            ingest.get("orthrus_commit") == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
            ingest.get("checkpoint_sha256")
            == "71aef0763e4da9b77ef503c40e1eb617e4387ab5767ea4bf8379745f8936e419",
            to1.get("status") == "NATURAL_EXECUTABLE",
            to1.get("core_script_sha256")
            == "d5ca5666041165ebeed398f6a206135b13566092ee4749e84473314c5c4a26ec",
            to1.get("adapter_attestation_sha256")
            == "20d263ab67c4c313d436c50be7a70dd038daef251a676876e0a834f786764e59",
        ]
    )


def build_phase0_documents(
    environment_evidence: Mapping[str, Any], *, pin_report: Mapping[str, Any]
) -> dict[str, dict[str, Any]]:
    ready = _environment_ready(environment_evidence, pin_report)
    environment_status = (
        "PASS_PHASE0_ENVIRONMENT_REAFFIRMED"
        if ready
        else "BLOCKED_PHASE0_ENVIRONMENT_NOT_REAFFIRMED"
    )
    return {
        "environment_reaffirmation.json": {
            "work_order": WORK_ORDER,
            "phase": "PHASE_0",
            "entry_pin_validation": dict(pin_report),
            "layers": dict(environment_evidence),
            "arms_authorized": ready,
            "status": environment_status,
        },
        "execution_protocol_freeze.json": {
            "work_order": WORK_ORDER,
            "unit_id": UNIT_ID,
            "capture_id": "CADETS_E3",
            "member_graph_partitions": PARTITIONS,
            "selection_rule": "WHOLE_PINNED_ORTHRUS_OFFICIAL_TEST_SPLIT_NO_FAVORABLE_SUBSET",
            "synthetic_substitution_allowed": False,
            "wall_clock_seconds_per_arm": 86400,
            "raw_input_budget": "ALL_THREE_PINNED_JSON_BUNDLES",
            "edge_budget": "FULL_REGISTERED_TEST_SPLIT_NO_SUBSAMPLING",
            "node_budget": "FULL_REGISTERED_TEST_SPLIT_NO_SUBSAMPLING",
            "primary_metrics": [
                "paired_output_status",
                "paired_reconstruction_identity_overlap",
                "attack_node_precision_recall",
                "attack_edge_precision_recall",
            ],
            "secondary_metrics": [
                "runtime_by_stage",
                "total_runtime",
                "peak_memory",
                "events_read",
                "edges_traversed",
                "output_graph_size",
                "abstention_or_failure_code",
            ],
            "seal_order": [
                "TRACK_N_OUTPUT_SEAL",
                "TRACK_O_OUTPUT_SEAL",
                "NB1_OUTPUT_JOIN",
                "NB1_PAIRED_COMMON_EVALUATOR",
            ],
            "zero_imputation": "FORBIDDEN",
            "same_hardware_required": True,
            "superiority_authorized": False,
            "frozen": True,
            "status": "FROZEN_OUTCOME_BLIND",
        },
        "arm_identity_contract.json": {
            "work_order": WORK_ORDER,
            "track_n": {
                "system_id": "ORTHRUS-NATIVE-FIDELITY",
                "execution_path_id": "ORTHRUS_CADETS_E3_OFFICIAL_PRETRAINED_FULL_PATH",
                "official_command": OFFICIAL_TRACK_N_COMMAND,
                "source_commit": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
                "semantic_patch_applied": False,
                "gt_strip_applied": False,
            },
            "track_o": {
                "system_id": "VESTA-ORACLE-ASSISTED",
                "runtime_identity": "VESTA_OWN_NATURAL_DIRECT_DEPENDENCY_RECONSTRUCTION",
                "core_script": "09-experiments/scripts/vesta_pids_to1_track_o_natural_runtime.py",
                "core_script_sha256": "d5ca5666041165ebeed398f6a206135b13566092ee4749e84473314c5c4a26ec",
                "op1_items_available": 5,
                "op1_items_consumed_by_frozen_mechanism": 0,
                "post_freeze_upgrade_allowed": False,
            },
            "same_hardware": "Ubuntu-22.04@HPC-Laptop",
            "track_n_may_not_consume_track_o_output": True,
            "track_o_may_not_consume_track_n_output": True,
            "status": "FROZEN",
        },
        "nv2_r1_continuity_attestation.json": {
            "work_order": WORK_ORDER,
            "nv2_r1_historical_status": "STOPPED_BEFORE_PHASE_0",
            "nv2_r1_blocker": "ORTHRUS_INGEST_SURFACE_NOT_REAFFIRMABLE",
            "ne3_effect": "CLOSED_INGEST_READINESS_GAP_ONLY",
            "nv2_r1_rewritten": False,
            "comparison_result_inherited_from_ne3": False,
            "status": "CONTINUITY_PRESERVED",
        },
        "outcome_blind_attestation.json": {
            "work_order": WORK_ORDER,
            "phase0_frozen_before_any_nv2_r2_arm": True,
            "comparative_scores_observed_before_freeze": False,
            "track_n_runtime_invocations_before_freeze": 0,
            "track_o_runtime_invocations_before_freeze": 0,
            "paired_evaluator_runtime_invocations_before_freeze": 0,
            "protocol_mutation_after_arm_output": "FORBIDDEN",
            "favorable_subset_shopping": False,
            "status": "PASS",
        },
    }


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def freeze_phase0(
    root: Path,
    output_dir: Path,
    environment_evidence: Mapping[str, Any],
    *,
    pins: Mapping[str, tuple[str, str]] = DEFAULT_PINS,
) -> dict[str, Any]:
    pin_report = validate_pins(root, pins)
    documents = build_phase0_documents(environment_evidence, pin_report=pin_report)
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(output_dir / "entry_pin_validation.json", pin_report)
    for name, value in documents.items():
        _write_json(output_dir / name, value)
    rows = [
        {"path": name, "sha256": sha256_file(output_dir / name)}
        for name in sorted(documents)
    ]
    manifest = {
        "work_order": WORK_ORDER,
        "document_count": len(rows),
        "documents": rows,
        "status": "SEALED",
    }
    _write_json(output_dir / "phase0_freeze_manifest.json", manifest)
    return {
        "phase0_environment_reaffirmed": documents["environment_reaffirmation.json"][
            "arms_authorized"
        ],
        "status": documents["environment_reaffirmation.json"]["status"],
        "manifest": manifest,
    }

