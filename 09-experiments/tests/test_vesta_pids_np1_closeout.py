from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_np1_closeout.py"
SPEC = importlib.util.spec_from_file_location("np1_closeout", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def evidence() -> dict:
    return {
        "command": {"official_command_sha256": MODULE.OFFICIAL_COMMAND_SHA256, "byte_identical": True},
        "unit": {"nb1_unit_unchanged": True},
        "application": {"status": "PASS", "restart_evidenced_by_boot_id_change": True},
        "reaffirmation": {"provisioning_reaffirmed": False, "observed_memory_bytes": 25198997504, "target_memory_bytes": 25769803776, "memory_tolerance_bytes": 268435456, "observed_swap_bytes": 8589934592},
        "cache_reset": {"status": "PASS", "files_deleted": 0},
        "pins": {"status": "MATCH"},
    }


def test_blocked_gate_is_success_b() -> None:
    docs = MODULE.build_documents(evidence(), 10)
    decision = docs["vesta_pids_np1_gate_decision.json"]
    assert decision["success_criterion"] == "SUCCESS-B"
    assert decision["vesta_pids_np1_gate"] == "BLOCKED_PROVISIONING_NOT_REAFFIRMED"


def test_no_runtime_after_failed_p1() -> None:
    docs = MODULE.build_documents(evidence(), 10)
    fence = docs["runtime_invocation_fence.json"]
    assert fence["track_n_runtime_invocations"] == 0
    assert fence["track_o_runtime_invocations"] == 0
    assert fence["paired_evaluator_runtime_invocations"] == 0


def test_no_survivability_claim() -> None:
    docs = MODULE.build_documents(evidence(), 10)
    assert docs["track_n_survivability_verdict.json"]["track_n_sealable_output"] is False
    assert docs["np1_non_claims.json"]["twenty_four_plus_eight_sufficient_claimed"] is False


def test_resource_only_surface() -> None:
    docs = MODULE.build_documents(evidence(), 10)
    effect = docs["resource_only_effect_attestation.json"]
    assert effect["resource_only_scientific_surface_unchanged"] is True
    assert effect["runtime_state_cache_files_deleted"] == 0


def test_memory_delta_exceeds_tolerance() -> None:
    docs = MODULE.build_documents(evidence(), 10)
    verdict = docs["track_n_survivability_verdict.json"]
    assert verdict["absolute_delta_bytes"] > verdict["tolerance_bytes"]
