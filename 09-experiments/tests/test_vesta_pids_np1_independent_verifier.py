from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_np1_independent_verifier.py"
SPEC = importlib.util.spec_from_file_location("np1_verifier", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


def fixture(tmp_path: Path) -> Path:
    write(tmp_path / "entry_pin_validation.json", {"status": "MATCH", "n_mismatch": 0})
    write(tmp_path / "command_identity_attestation.json", {"official_command_sha256": MODULE.EXPECTED_COMMAND_SHA, "byte_identical": True})
    write(tmp_path / "unit_identity_attestation.json", {"nb1_unit_unchanged": True, "status": "MATCH"})
    write(tmp_path / "provisioning_plan.json", {"target_wsl_memory_bytes": 24 * 1024**3, "target_wsl_swap_bytes": 8 * 1024**3, "deterministic_sufficiency_claimed_before_run": False})
    write(tmp_path / "provisioning_application_report.json", {"status": "PASS", "allowed_resource_surface_only": True, "restart_evidenced_by_boot_id_change": True})
    write(tmp_path / "post_provisioning_capacity_reaffirmation.json", {"swap_match": True, "memory_match": False, "observed_memory_bytes": 25198997504, "provisioning_reaffirmed": False, "status": MODULE.EXPECTED_GATE})
    write(tmp_path / "runtime_state_reset_report.json", {"status": "PASS", "files_deleted": 0, "files_in_archive_after": 2004})
    write(tmp_path / "runtime_invocation_fence.json", {"track_n_runtime_invocations": 0, "track_o_runtime_invocations": 0, "paired_evaluator_runtime_invocations": 0, "n_vs_o_comparison_executed": False})
    decision = {"success_criterion": "SUCCESS-B", "vesta_pids_np1_gate": MODULE.EXPECTED_GATE, "superiority_authorized": False}
    decision.update({k: True for k in ["nv2_r2_preserved", "nc1_preserved", "ne3_preserved", "ne2_r2_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"]})
    write(tmp_path / "vesta_pids_np1_gate_decision.json", decision)
    return tmp_path


def test_green_fixture_matches(tmp_path: Path) -> None:
    report = MODULE.verify(fixture(tmp_path))
    assert report["status"] == "MATCH"
    assert report["n_mismatch"] == 0


def test_runtime_marker_fails_closed(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    (root / "track_n_arm").mkdir()
    report = MODULE.verify(root)
    assert report["status"] == "MISMATCH"


def test_reaffirmed_true_fails_blocked_fixture(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    write(root / "post_provisioning_capacity_reaffirmation.json", {"swap_match": True, "memory_match": True, "observed_memory_bytes": 25769803776, "provisioning_reaffirmed": True, "status": "PASS"})
    report = MODULE.verify(root)
    assert report["status"] == "MISMATCH"
