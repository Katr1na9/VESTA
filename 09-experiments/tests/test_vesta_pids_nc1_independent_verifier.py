from __future__ import annotations

import json
from pathlib import Path

from vesta_pids_nc1_independent_verifier import verify_nc1


def _write(root: Path, name: str, value: object) -> None:
    (root / name).write_text(json.dumps(value), encoding="utf-8")


def test_independent_verifier_matches_proven_oom_fail_closed_delivery(tmp_path: Path) -> None:
    _write(tmp_path, "entry_pin_validation.json", {"status": "MATCH", "n_mismatch": 0})
    _write(tmp_path, "nv2_r2_failure_forensic_extract.json", {"exit_code": 137, "terminating_signal": 9, "maximum_resident_set_kbytes": 15764940, "sealable_reconstruction_observed": False})
    _write(tmp_path, "oom_killer_journal_extract.json", {"journal_verify_status": "PASS", "lines": ["oom-kill: global_oom task=python pid=724", "Out of memory: Killed process 724 (python) anon-rss:15764576kB"]})
    _write(tmp_path, "sigkill_attribution_report.json", {"sigkill_attribution_class": "KERNEL_PROVEN_OOM", "kernel_proven_oom": True, "global_oom": True, "killed_process": "python", "killed_pid": 724, "kernel_free_swap_kbytes": 0})
    _write(tmp_path, "windows_host_memory_swap_census.json", {"characterized": True})
    _write(tmp_path, "wsl_memory_swap_quota_census.json", {"characterized": True, "incident_swap_exhausted": True})
    _write(tmp_path, "postgres_memory_footprint_census.json", {"characterized": True, "postgres_footprint_dominant": False})
    _write(tmp_path, "deterministic_capacity_requirement.json", {"status": "EXPLICITLY_UNDETERMINED"})
    _write(tmp_path, "resource_only_remedy_candidate.json", {"resource_only_remedy_candidate": True, "guaranteed_sufficient": False})
    _write(tmp_path, "provisioning_delta_recommendation.json", {"resource_provisioning_applied": False, "advisory_only": True})
    _write(tmp_path, "diagnostic_rerun_skipped.json", {"diagnostic_rerun_invoked": False})
    _write(tmp_path, "nc1_non_claims.json", {"n_vs_o_comparison_executed": False, "track_o_executed": False, "superiority_authorized": False})
    _write(tmp_path, "vesta_pids_nc1_gate_decision.json", {"success_criterion": "SUCCESS-A", "vesta_pids_nc1_gate": "PASS_TRACK_N_OFFICIAL_NATURAL_RUNTIME_CAPACITY_SURVIVABILITY_QUALIFIED", "n_track_o_runtime_invocations": 0, "n_evaluator_paired_runtime_invocations": 0, "resource_provisioning_applied": False})

    report = verify_nc1(tmp_path)

    assert report["status"] == "MATCH"
    assert report["n_mismatch"] == 0
    assert report["n_checks"] >= 25
    assert report["generator_imported"] is False
