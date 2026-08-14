from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_np2_independent_verifier.py"
SPEC = importlib.util.spec_from_file_location("np2_verifier", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def fixture(root: Path) -> Path:
    write(root / "entry_pin_validation.json", {"status": "MATCH", "n_mismatch": 0})
    write(root / "command_identity_attestation.json", {"official_command_sha256": MODULE.EXPECTED_COMMAND_SHA, "byte_identical": True})
    write(root / "unit_identity_attestation.json", {"nb1_unit_unchanged": True, "status": "MATCH"})
    write(root / "v0_2_reaffirmation_decision.json", {"contract_v0_2_reaffirmed": True, "status": "PASS"})
    write(root / "monitor_summary.json", {"peak_orthrus_python_rss_kbytes": 20, "peak_system_swap_used_kbytes": 300, "minimum_mem_available_kbytes": 50})
    write(root / "monitor_completeness_report.json", {"exit_code_recorded": False, "finished_marker_recorded": False, "capacity_monitors_complete": False, "status": "INCOMPLETE_WRAPPER_FINALIZATION"})
    write(root / "kernel_journal_attribution.json", {"kernel_proven_oom": False, "dxg_kernel_warning": True, "dxg_causal_attribution_claimed": False, "causal_conclusion": "OOM_NOT_PROVEN"})
    write(root / "post_run_artifact_manifest.json", {"results_pth_count": 0, "sealable_reconstruction_output": False, "files": []})
    write(root / "track_n_survivability_verdict.json", {"verdict": "OTHER_FAIL", "kernel_proven_oom_this_run": False})
    write(root / "runtime_invocation_fence.json", {"track_n_runtime_invocations": 1, "exactly_one_track_n_runtime": True, "track_o_runtime_invocations": 0, "paired_evaluator_runtime_invocations": 0, "n_vs_o_comparison_executed": False})
    write(root / "np2_non_claims.json", {"superiority_authorized": False})
    decision = {"success_criterion": "SUCCESS-B", "vesta_pids_np2_gate": MODULE.EXPECTED_GATE}
    decision.update({key: True for key in ["np1_preserved", "nr1_preserved", "nc1_preserved", "nv2_r2_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"]})
    write(root / "vesta_pids_np2_gate_decision.json", decision)
    arm = root / "track_n_arm"
    arm.mkdir()
    (arm / "orthrus_rss_trajectory.jsonl").write_text(json.dumps({"processes": [{"name": "python", "cmdline": "python src/orthrus.py", "vmrss": 20}]}) + "\n", encoding="utf-8")
    (arm / "system_memory_swap_timeseries.jsonl").write_text(json.dumps({"mem_available_kbytes": 50, "swap_total_kbytes": 1000, "swap_free_kbytes": 700}) + "\n", encoding="utf-8")
    (arm / "kernel_journal_previous_boot.txt").write_text("WARNING: CPU: 2 Comm: python dxgvmb_send_wait_sync_object_gpu Operation canceled @p9io.cpp", encoding="utf-8")
    return root


def test_green_fixture_matches(tmp_path: Path) -> None:
    report = MODULE.verify(fixture(tmp_path))
    assert report["status"] == "MATCH"
    assert report["n_mismatch"] == 0


def test_oom_uplift_mutation_fails(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    write(root / "kernel_journal_attribution.json", {"kernel_proven_oom": True, "dxg_kernel_warning": True, "dxg_causal_attribution_claimed": False})
    report = MODULE.verify(root)
    assert report["status"] == "MISMATCH"


def test_second_runtime_mutation_fails(tmp_path: Path) -> None:
    root = fixture(tmp_path)
    write(root / "runtime_invocation_fence.json", {"track_n_runtime_invocations": 2, "exactly_one_track_n_runtime": False, "track_o_runtime_invocations": 0, "paired_evaluator_runtime_invocations": 0, "n_vs_o_comparison_executed": False})
    report = MODULE.verify(root)
    assert report["status"] == "MISMATCH"
