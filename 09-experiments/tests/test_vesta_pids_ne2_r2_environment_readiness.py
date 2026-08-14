from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1"


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_a0_contract_precedes_provisioning_and_preserves_r1():
    contract = load("a0_r2_virtualization_readiness_contract.json")
    preservation = load("ne2_r1_preservation_attestation.json")
    assert contract["frozen_before_provisioning"] is True
    assert contract["virtualization_firmware_enabled_wmi_is_sole_hard_blocker"] is False
    assert preservation["NE2_R1_PRESERVED"] is True
    assert preservation["ne2_r1_gate_rewritten"] is False


def test_all_eleven_requirements_are_target_side_passes():
    census = load("required_stack_satisfaction_census.json")
    assert census["target_side_only"] is True
    assert census["host_visibility_counted_as_satisfaction"] is False
    assert census["n_requirements"] == census["n_pass"] == 11
    assert {row["status"] for row in census["rows"]} == {"PASS"}


def test_cuda_versions_gpu_allocation_and_seed_policy():
    probe = load("target_side_readiness_probe_run1.json")
    assert probe["versions"]["torch"] == "1.13.1+cu117"
    assert probe["versions"]["torch_geometric"] == "2.5.3"
    assert probe["versions"]["gensim"] == "4.3.1"
    assert probe["cuda"]["torch_compiled_cuda"] == "11.7"
    assert probe["cuda"]["allocation"]["status"] == "PASS"
    assert probe["seed_policy"]["pythonhashseed_observed"] == "0"
    assert probe["seed_policy"]["deterministic_replay"] is True


def test_assets_and_checkpoint_are_target_verified():
    probe = load("target_side_readiness_probe_run1.json")
    assert probe["assets"]["cadets_files_maxdepth_2"] == 9
    assert probe["assets"]["a6_sha_match"] is True
    assert probe["assets"]["a6_deserialized"] is False


def test_source_manifest_replay_and_no_semantic_patch():
    source = load("orthrus_source_immutability_replay.json")
    semantic = load("semantic_non_patch_attestation.json")
    assert source["n_files"] == 65 and source["n_mismatch"] == 0
    assert semantic["semantic_patch_applied"] is False
    assert semantic["gt_stripping_applied"] is False


def test_runtime_and_authorization_fences():
    runtime = load("runtime_absence_report.json")
    fence = load("downstream_authorization_fence.json")
    assert all(runtime[key] == 0 for key in (
        "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS", "N_TRACK_O_RUNTIME_INVOCATIONS",
        "N_EVALUATOR_RUNTIME_INVOCATIONS", "full_cadets_e3_reconstruction_runs",
        "score_harvests", "paired_metric_computations", "a6_checkpoint_deserializations"))
    assert fence["TRACK_N_ENVIRONMENT_READY"] is True
    assert fence["N_VS_O_RUNTIME_REQUESTABLE"] is True
    assert fence["N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT"] is False


def test_double_replay_verifier_gates_and_gate_decision():
    replay = load("deterministic_double_run_report.json")
    verifier = load("independent_verifier_report.json")
    gates = load("stage_gate_report.json")
    gate = load("vesta_pids_ne2r2_gate_decision.json")
    assert replay["status"] == verifier["status"] == "MATCH"
    assert gates["n_gates"] == gates["n_pass"] == 13
    assert gate["SUCCESS_CRITERION"] == "SUCCESS-A"
    assert gate["VESTA_PIDS_NE2_R2_GATE"] == "PASS_TRACK_N_OFFICIAL_UBUNTU2204_ENVIRONMENT_PROVISIONED_AND_READY"


def test_sha_inventory_matches():
    sums = load("sha256sums.json")
    for name, expected in sums["files"].items():
        assert hashlib.sha256((OUT / name).read_bytes()).hexdigest() == expected
