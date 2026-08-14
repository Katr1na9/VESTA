from __future__ import annotations

import json
from pathlib import Path

from vesta_pids_nv2_r2_natural_matched_runtime import (
    OFFICIAL_TRACK_N_COMMAND,
    build_phase0_documents,
    freeze_phase0,
    validate_pins,
)
from vesta_pids_nv2_r2_phase0_independent_verifier import verify_phase0


PARTITIONS = ["graph_6", "graph_11", "graph_12", "graph_13"]


def ready_environment() -> dict:
    return {
        "ne2_r2_stack": {
            "status": "READY",
            "requirements_pass": 11,
            "requirements_total": 11,
            "cuda_available": True,
            "cuda_device_count": 1,
        },
        "ne3_ingest": {
            "status": "READY",
            "data_target": "/opt/vesta-cadets-e3-raw-v0.1",
            "raw_json_member_count": 10,
            "postgres_host": "127.0.0.1",
            "credential_smoke": "cadets_e3|postgres",
            "listen_addresses": "localhost",
            "table_counts": {
                "subject_node_table": 224146,
                "file_node_table": 316878,
                "netflow_node_table": 2143601,
                "event_table": 36484667,
            },
            "source_manifest_status": "MATCH",
            "source_manifest_files": 65,
            "source_manifest_mismatch": 0,
            "orthrus_commit": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
            "checkpoint_sha256": "71aef0763e4da9b77ef503c40e1eb617e4387ab5767ea4bf8379745f8936e419",
        },
        "to1_pipeline": {
            "status": "NATURAL_EXECUTABLE",
            "core_script_sha256": "d5ca5666041165ebeed398f6a206135b13566092ee4749e84473314c5c4a26ec",
            "adapter_attestation_sha256": "20d263ab67c4c313d436c50be7a70dd038daef251a676876e0a834f786764e59",
        },
    }


def test_validate_pins_reports_one_byte_drift(tmp_path: Path) -> None:
    pinned = tmp_path / "pinned.json"
    pinned.write_bytes(b'{"fixed":true}\n')
    expected = "0027917754475286b2ee85f5483fb4fab8bd6f0f622dbec546d731ef561d3b45"

    assert validate_pins(tmp_path, {"PIN": ("pinned.json", expected)})["status"] == "MATCH"
    pinned.write_bytes(b'{"fixed":false}\n')
    report = validate_pins(tmp_path, {"PIN": ("pinned.json", expected)})
    assert report["status"] == "MISMATCH"
    assert report["n_mismatch"] == 1


def test_phase0_freezes_whole_unit_and_exact_arm_identities() -> None:
    documents = build_phase0_documents(ready_environment(), pin_report={"status": "MATCH", "n_mismatch": 0})
    assert set(documents) == {
        "environment_reaffirmation.json",
        "execution_protocol_freeze.json",
        "arm_identity_contract.json",
        "nv2_r1_continuity_attestation.json",
        "outcome_blind_attestation.json",
    }
    environment = documents["environment_reaffirmation.json"]
    protocol = documents["execution_protocol_freeze.json"]
    arms = documents["arm_identity_contract.json"]
    blind = documents["outcome_blind_attestation.json"]
    assert environment["status"] == "PASS_PHASE0_ENVIRONMENT_REAFFIRMED"
    assert environment["arms_authorized"] is True
    assert protocol["unit_id"] == "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
    assert protocol["member_graph_partitions"] == PARTITIONS
    assert protocol["wall_clock_seconds_per_arm"] == 86400
    assert protocol["primary_metrics"] == [
        "paired_output_status",
        "paired_reconstruction_identity_overlap",
        "attack_node_precision_recall",
        "attack_edge_precision_recall",
    ]
    assert arms["track_n"]["official_command"] == OFFICIAL_TRACK_N_COMMAND
    assert arms["track_n"]["semantic_patch_applied"] is False
    assert arms["track_n"]["gt_strip_applied"] is False
    assert arms["track_o"]["runtime_identity"] == "VESTA_OWN_NATURAL_DIRECT_DEPENDENCY_RECONSTRUCTION"
    assert arms["track_o"]["post_freeze_upgrade_allowed"] is False
    assert blind["comparative_scores_observed_before_freeze"] is False
    assert blind["track_n_runtime_invocations_before_freeze"] == 0
    assert blind["track_o_runtime_invocations_before_freeze"] == 0


def test_phase0_fails_closed_when_ingest_is_not_ready() -> None:
    evidence = ready_environment()
    evidence["ne3_ingest"]["status"] = "NOT_READY"
    documents = build_phase0_documents(evidence, pin_report={"status": "MATCH", "n_mismatch": 0})
    environment = documents["environment_reaffirmation.json"]
    assert environment["status"] == "BLOCKED_PHASE0_ENVIRONMENT_NOT_REAFFIRMED"
    assert environment["arms_authorized"] is False


def test_independent_verifier_detects_phase0_byte_drift(tmp_path: Path) -> None:
    pin_file = tmp_path / "pin.json"
    pin_file.write_bytes(b'{"fixed":true}\n')
    expected = "0027917754475286b2ee85f5483fb4fab8bd6f0f622dbec546d731ef561d3b45"
    output = tmp_path / "phase0"
    freeze_phase0(tmp_path, output, ready_environment(), pins={"PIN": ("pin.json", expected)})
    assert verify_phase0(tmp_path, output, pins={"PIN": ("pin.json", expected)})["status"] == "MATCH"
    protocol_path = output / "execution_protocol_freeze.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol["wall_clock_seconds_per_arm"] = 1
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
    report = verify_phase0(tmp_path, output, pins={"PIN": ("pin.json", expected)})
    assert report["status"] == "MISMATCH"
    assert "PHASE0_DOCUMENT_HASH_MISMATCH" in report["failure_codes"]
