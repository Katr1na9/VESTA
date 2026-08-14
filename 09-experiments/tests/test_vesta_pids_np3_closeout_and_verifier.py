from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_NP3_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_PLATFORM_AND_CONTRACT_V0_3_v0.1"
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


CLOSEOUT = load_module("np3_closeout", "09-experiments/scripts/vesta_pids_np3_closeout.py")
VERIFIER = load_module("np3_verifier", "09-experiments/scripts/vesta_pids_np3_independent_verifier.py")


def test_exact_command_pin_and_p1_reaffirmation() -> None:
    command = load("command_identity_attestation.json")
    p1 = load("v0_3_and_ns2_reaffirmation_decision.json")
    pins = load("entry_pin_validation.json")
    assert pins["status"] == "MATCH" and pins["n_mismatch"] == 0
    assert command["official_command_sha256"] == CLOSEOUT.COMMAND_SHA
    assert command["byte_identical"] is True
    assert p1["status"] == "PASS"
    assert p1["contract_v0_3_reaffirmed"] is True
    assert p1["ns2_platform_reaffirmed"] is True
    probe = load("p1_v0_3_and_ns2_probe.json")
    decision = load("vesta_pids_np3_gate_decision.json")
    assert decision["observed_memtotal_bytes"] == probe["observed_memtotal_bytes"] == 25_198_985_216
    assert decision["observed_swaptotal_bytes"] == probe["observed_swaptotal_bytes"] == 8_589_934_592
    assert decision["observed_delta_requested_minus_memtotal_bytes"] == probe["observed_delta_requested_minus_memtotal_bytes"] == 570_818_560


def test_exactly_one_runtime_and_wrapper_finalization() -> None:
    fence = load("runtime_invocation_fence.json")
    complete = load("monitor_completeness_report.json")
    assert fence["track_n_runtime_invocations"] == 1
    assert fence["exactly_one_track_n_runtime"] is True
    assert fence["second_track_n_invocation_forbidden_and_not_performed"] is True
    assert complete["wrapper_finalized"] is True
    assert complete["monitor_exit_code"] == 0
    assert complete["capacity_monitors_complete"] is True


def test_boot_continuity_and_monitor_recomputation() -> None:
    summary = CLOSEOUT.summarize(RESULT / "track_n_arm")
    sealed = load("monitor_summary.json")
    assert summary["boot_match_all_samples"] is True
    assert len(summary["boot_ids_observed"]) == 1
    assert summary["peak_orthrus_rss_kbytes"] == sealed["peak_orthrus_rss_kbytes"] == 24_133_684
    assert summary["peak_system_swap_used_kbytes"] == sealed["peak_system_swap_used_kbytes"]
    assert summary["minimum_mem_available_kbytes"] == sealed["minimum_mem_available_kbytes"]


def test_training_validation_and_test_completed_before_failure() -> None:
    diagnosis = load("evaluation_failure_diagnosis.json")
    verdict = load("track_n_survivability_verdict.json")
    assert diagnosis["training_completed"] is True
    assert diagnosis["validation_completed"] is True
    assert diagnosis["test_completed"] is True
    assert verdict["last_completed_stage"] == "GNN_TEST_333_OF_333"
    assert verdict["failed_stage"] == "EVALUATION_GROUND_TRUTH_LOAD"


def test_missing_gt_path_matches_orthrus_source_and_traceback() -> None:
    config = (ORTHRUS / "src/config.py").read_text(encoding="utf-8")
    stderr = (RESULT / "track_n_arm/stderr.log").read_text(encoding="utf-8", errors="replace")
    diagnosis = load("evaluation_failure_diagnosis.json")
    assert CLOSEOUT.MISSING_GT.endswith("node_Nginx_Backdoor_06.csv")
    assert "E3-CADETS/node_Nginx_Backdoor_06.csv" in config
    assert CLOSEOUT.MISSING_GT in CLOSEOUT.compact_stderr(stderr)
    assert diagnosis["missing_frozen_gt_path"] == CLOSEOUT.MISSING_GT
    assert diagnosis["missing_path_observed_in_stderr"] is True


def test_stderr_compaction_handles_tty_ansi_and_wrapping() -> None:
    wrapped = "Ground_Truth/darpa/\x1b[31m\n darpa/E3-CADETS/node_Nginx_Backdoor_06.csv\x1b[0m"
    assert CLOSEOUT.MISSING_GT in CLOSEOUT.compact_stderr(wrapped)
    assert VERIFIER.MISSING_GT in VERIFIER.compact_stderr(wrapped)


def test_drvfs_private_use_colon_normalization() -> None:
    projected = "model_E3-CADETS_node_Nginx_Backdoor_06.csv_epoch\uf03a1.pt"
    assert VERIFIER.normalize_drvfs_artifact_path(projected) == "model_E3-CADETS_node_Nginx_Backdoor_06.csv_epoch:1.pt"


def test_non_oom_failure_and_no_sealable_results() -> None:
    kernel = load("kernel_journal_attribution.json")
    verdict = load("track_n_survivability_verdict.json")
    artifacts = load("post_run_artifact_manifest.json")
    assert kernel["kernel_proven_oom"] is False
    assert kernel["wsl_vm_host_termination"] is False
    assert verdict["failure_class"] == "NON_OOM_RUNTIME_FAILURE"
    assert verdict["results_pth_present"] is False
    assert artifacts["results_pth_count"] == 0
    assert artifacts["sealable_reconstruction_output"] is False


def test_zero_track_o_evaluator_comparison_and_requestability() -> None:
    fence = load("runtime_invocation_fence.json")
    requestability = load("n_vs_o_requestability.json")
    assert fence["track_o_runtime_invocations"] == 0
    assert fence["paired_evaluator_runtime_invocations"] == 0
    assert fence["n_vs_o_comparison_executed"] is False
    assert requestability["n_vs_o_requestable"] is False
    assert requestability["status"] == "NOT_REQUESTABLE"


def test_success_b_claim_ceiling_and_history() -> None:
    decision = load("vesta_pids_np3_gate_decision.json")
    nonclaims = load("np3_non_claims.json")
    assert decision["success_criterion"] == "SUCCESS-B"
    assert decision["vesta_pids_np3_gate"] == CLOSEOUT.GATE
    assert decision["superiority_authorized"] is False
    assert decision["unique_root_cause_claimed_solved"] is False
    assert decision["branch_a_memory_swap_increase_applied"] is False
    assert all(decision[key] is True for key in ["ns2_preserved", "ns1_preserved", "np2_preserved", "nr1_preserved", "nc1_preserved", "ne3_preserved", "nb1_preserved", "to1_preserved", "c2_preserved"])
    assert nonclaims["universal_24_plus_8_sufficiency_claimed"] is False


def test_independent_verifier_is_35_of_35_match() -> None:
    report = load("independent_verifier_report.json")
    assert report["status"] == "MATCH"
    assert report["n_checks"] == 35
    assert report["n_match"] == 35
    assert report["n_mismatch"] == 0
    assert report["generator_imported"] is False


def test_closeout_and_verifier_cannot_launch_orthrus() -> None:
    closeout_source = (ROOT / "09-experiments/scripts/vesta_pids_np3_closeout.py").read_text(encoding="utf-8")
    verifier_source = (ROOT / "09-experiments/scripts/vesta_pids_np3_independent_verifier.py").read_text(encoding="utf-8")
    assert "python src/orthrus.py" not in closeout_source
    assert not re.search(r"subprocess\.run\([^\n]*orthrus\.py", verifier_source)
