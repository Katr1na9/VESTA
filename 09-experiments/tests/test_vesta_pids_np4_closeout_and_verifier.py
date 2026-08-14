from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1"
ORTHRUS = ROOT / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"


def load_module(name: str, relative: str):
    path = ROOT / relative
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def load(name: str) -> dict:
    return json.loads((RESULT / name).read_text(encoding="utf-8"))


CLOSEOUT = load_module("np4_closeout", "09-experiments/scripts/vesta_pids_np4_closeout.py")
VERIFIER = load_module("np4_verifier", "09-experiments/scripts/vesta_pids_np4_independent_verifier.py")


def test_pins_command_p1_and_ng1_are_reaffirmed() -> None:
    pins = load("pins_attestation.json")
    command = load("command_identity_attestation.json")
    p1 = load("p1_reaffirmation_decision.json")
    ng1 = load("ng1_gt_reaffirmation.json")
    assert pins["status"] == "MATCH" and pins["n_pins"] == 19 and pins["n_mismatch"] == 0
    assert command["official_command_sha256"] == CLOSEOUT.COMMAND_SHA
    assert command["byte_identical"] is True
    assert p1["status"] == "PASS"
    assert all(p1[key] is True for key in ["contract_v0_3_reaffirmed", "ns2_platform_reaffirmed", "ng1_gt_reaffirmed"])
    assert len(ng1["rows"]) == 3 and all(row["status"] == "MATCH" for row in ng1["rows"])


def test_exactly_one_runtime_and_wrapper_finalized_zero() -> None:
    fence = load("runtime_invocation_fence.json")
    complete = load("monitor_completeness_report.json")
    arm = RESULT / "track_n_arm"
    assert (arm / "runtime_invocation_count.txt").read_text().strip() == "1"
    assert (arm / "exit_code.txt").read_text().strip() == "0"
    assert fence["exactly_one_track_n_runtime"] is True
    assert fence["second_track_n_invocation_forbidden_and_not_performed"] is True
    assert complete["wrapper_finalized"] is True and complete["monitor_exit_code"] == 0


def test_boot_continuity_and_monitor_recomputation() -> None:
    summary = CLOSEOUT.summarize(RESULT / "track_n_arm")
    sealed = load("monitor_summary.json")
    assert summary["boot_match_all_samples"] is True and len(summary["boot_ids_observed"]) == 1
    assert summary["peak_orthrus_rss_kbytes"] == sealed["peak_orthrus_rss_kbytes"]
    assert summary["peak_system_swap_used_kbytes"] == sealed["peak_system_swap_used_kbytes"]
    assert summary["minimum_mem_available_kbytes"] == sealed["minimum_mem_available_kbytes"]
    assert summary["training_progress_max"] == 1 and summary["max_node"] == 2_684_625


def test_training_validation_test_evaluation_and_tracing_completed() -> None:
    stdout = (RESULT / "track_n_arm/stdout.log").read_text(encoding="utf-8", errors="replace")
    stderr = (RESULT / "track_n_arm/stderr.log").read_text(encoding="utf-8", errors="replace")
    report = load("gt_runtime_load_report.json")
    assert "Training: 100%" in stderr
    assert re.search(r"val set with model_epoch_1:\s+100%.*22/22", stderr)
    assert re.search(r"test set with model_epoch_1:\s+100%.*333/333", stderr)
    assert "Found 4887/4889 edge labels." in stdout
    assert "After attack_reconstruction" in stdout and "Run finished." in stdout
    assert report["gt_load_succeeded"] is True and report["tracing_completed"] is True


def test_results_pth_is_unique_nonempty_and_sealed() -> None:
    artifacts = load("post_run_artifact_manifest.json")
    rows = [row for row in artifacts["files"] if row["is_results_pth"]]
    assert artifacts["results_pth_count"] == 1 and len(rows) == 1
    assert rows[0]["size_bytes"] > 0
    assert rows[0]["sha256"] == CLOSEOUT.RESULTS_PTH_SHA == VERIFIER.EXPECTED_RESULTS_SHA
    path = ORTHRUS / "artifacts" / Path(rows[0]["path"].replace(":", "\uf03a"))
    if not path.exists():
        path = ORTHRUS / "artifacts" / rows[0]["path"]
    assert path.exists()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == CLOSEOUT.RESULTS_PTH_SHA


def test_success_a_gate_and_no_failure_class() -> None:
    decision = load("vesta_pids_np4_gate_decision.json")
    verdict = load("track_n_survivability_verdict.json")
    assert decision["success_criterion"] == "SUCCESS-A"
    assert decision["vesta_pids_np4_gate"] == CLOSEOUT.GATE
    assert decision["exit_code"] == 0 and decision["failure_class_if_any"] == "none"
    assert verdict["status"] == CLOSEOUT.GATE and verdict["track_n_sealable_output"] is True


def test_no_oom_and_capacity_monitors_complete() -> None:
    kernel = load("kernel_journal_attribution.json")
    decision = load("vesta_pids_np4_gate_decision.json")
    assert kernel["kernel_proven_oom"] is False and kernel["wsl_vm_host_termination"] is False
    assert decision["capacity_monitors_complete"] is True
    assert decision["wsl_boot_id_continuous_through_run"] is True


def test_zero_track_o_evaluator_comparison_but_requestable() -> None:
    fence = load("runtime_invocation_fence.json")
    requestability = load("n_vs_o_requestability.json")
    assert fence["track_o_runtime_invocations"] == 0
    assert fence["paired_evaluator_runtime_invocations"] == 0
    assert fence["n_vs_o_comparison_executed"] is False
    assert requestability["n_vs_o_requestable"] is True
    assert requestability["separate_owner_work_order_required"] is True
    assert requestability["status"] == "REQUESTABLE_NOT_EXECUTED"


def test_claim_ceiling_and_history_preserved() -> None:
    decision = load("vesta_pids_np4_gate_decision.json")
    nonclaims = load("np4_non_claims.json")
    np3 = load("np3_history_preservation.json")
    assert decision["superiority_authorized"] is False
    assert decision["gt_synthesis_used"] is False
    assert decision["branch_a_memory_swap_increase_applied"] is False
    assert all(decision[key] is True for key in ["np3_preserved", "ng1_preserved", "ns2_preserved", "ns1_preserved", "np2_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"])
    assert nonclaims["universal_24_plus_8_sufficiency_claimed"] is False
    assert np3["np3_success_criterion"] == "SUCCESS-B" and np3["status"] == "PRESERVED"


def test_independent_verifier_is_43_of_43_match() -> None:
    report = load("independent_verifier_report.json")
    assert report["status"] == "MATCH"
    assert report["n_checks"] == report["n_match"] == 43
    assert report["n_mismatch"] == 0 and report["generator_imported"] is False


def test_wrapper_contains_fail_closed_one_shot_and_gt_gates() -> None:
    source = (ROOT / "09-experiments/scripts/vesta_pids_np4_track_n_runtime.sh").read_text(encoding="utf-8")
    assert 'mkdir "$arm_dir" || fail_preflight' in source
    assert "NG1 GT SHA drift" in source and "ORTHRUS artifact cache is not empty" in source
    assert "track_n_arm already exists; refusing a second invocation" in source
    assert CLOSEOUT.COMMAND_SHA in source


def test_closeout_and_verifier_cannot_launch_orthrus() -> None:
    closeout_source = (ROOT / "09-experiments/scripts/vesta_pids_np4_closeout.py").read_text(encoding="utf-8")
    verifier_source = (ROOT / "09-experiments/scripts/vesta_pids_np4_independent_verifier.py").read_text(encoding="utf-8")
    assert "python src/orthrus.py" not in closeout_source
    assert not re.search(r"subprocess\.run\([^\n]*orthrus\.py", verifier_source)
