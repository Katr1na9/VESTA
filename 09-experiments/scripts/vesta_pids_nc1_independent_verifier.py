from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


PASS_GATE = "PASS_TRACK_N_OFFICIAL_NATURAL_RUNTIME_CAPACITY_SURVIVABILITY_QUALIFIED"


def _read(root: Path, name: str) -> dict[str, Any]:
    return json.loads((root / name).read_text(encoding="utf-8"))


def verify_nc1(root: Path) -> dict[str, Any]:
    pins = _read(root, "entry_pin_validation.json")
    forensic = _read(root, "nv2_r2_failure_forensic_extract.json")
    extract = _read(root, "oom_killer_journal_extract.json")
    attribution = _read(root, "sigkill_attribution_report.json")
    host = _read(root, "windows_host_memory_swap_census.json")
    wsl = _read(root, "wsl_memory_swap_quota_census.json")
    postgres = _read(root, "postgres_memory_footprint_census.json")
    deterministic = _read(root, "deterministic_capacity_requirement.json")
    remedy = _read(root, "resource_only_remedy_candidate.json")
    recommendation = _read(root, "provisioning_delta_recommendation.json")
    skipped = _read(root, "diagnostic_rerun_skipped.json")
    nonclaims = _read(root, "nc1_non_claims.json")
    decision = _read(root, "vesta_pids_nc1_gate_decision.json")
    rows: list[dict[str, Any]] = []

    def check(check_id: str, observed: Any, expected: Any) -> None:
        rows.append({"check_id": check_id, "observed": observed, "expected": expected, "status": "MATCH" if observed == expected else "MISMATCH"})

    check("PINS_STATUS", pins.get("status"), "MATCH")
    check("PINS_MISMATCH", pins.get("n_mismatch"), 0)
    check("FORENSIC_EXIT", forensic.get("exit_code"), 137)
    check("FORENSIC_SIGNAL", forensic.get("terminating_signal"), 9)
    check("FORENSIC_PEAK", forensic.get("maximum_resident_set_kbytes"), 15_764_940)
    check("FORENSIC_NO_SEAL", forensic.get("sealable_reconstruction_observed"), False)
    lines = "\n".join(str(line) for line in extract.get("lines", []))
    check("JOURNAL_VERIFY", extract.get("journal_verify_status"), "PASS")
    check("JOURNAL_GLOBAL_OOM", "global_oom" in lines, True)
    check("JOURNAL_KILLED_PYTHON", "Killed process 724 (python)" in lines, True)
    check("ATTRIBUTION_CLASS", attribution.get("sigkill_attribution_class"), "KERNEL_PROVEN_OOM")
    check("KERNEL_PROVEN", attribution.get("kernel_proven_oom"), True)
    check("GLOBAL_OOM", attribution.get("global_oom"), True)
    check("KILLED_PROCESS", attribution.get("killed_process"), "python")
    check("KILLED_PID", attribution.get("killed_pid"), 724)
    check("SWAP_EXHAUSTED_ATTRIBUTION", attribution.get("kernel_free_swap_kbytes"), 0)
    check("HOST_CHARACTERIZED", host.get("characterized"), True)
    check("WSL_CHARACTERIZED", wsl.get("characterized"), True)
    check("WSL_SWAP_EXHAUSTED", wsl.get("incident_swap_exhausted"), True)
    check("POSTGRES_CHARACTERIZED", postgres.get("characterized"), True)
    check("POSTGRES_NOT_DOMINANT", postgres.get("postgres_footprint_dominant"), False)
    check("DETERMINISTIC_REQUIREMENT", deterministic.get("status"), "EXPLICITLY_UNDETERMINED")
    check("RESOURCE_CANDIDATE", remedy.get("resource_only_remedy_candidate"), True)
    check("RESOURCE_NOT_GUARANTEED", remedy.get("guaranteed_sufficient"), False)
    check("PROVISIONING_NOT_APPLIED", recommendation.get("resource_provisioning_applied"), False)
    check("RECOMMENDATION_ADVISORY", recommendation.get("advisory_only"), True)
    check("DIAGNOSTIC_NOT_RUN", skipped.get("diagnostic_rerun_invoked"), False)
    check("NO_COMPARISON", nonclaims.get("n_vs_o_comparison_executed"), False)
    check("NO_TRACK_O", nonclaims.get("track_o_executed"), False)
    check("NO_SUPERIORITY", nonclaims.get("superiority_authorized"), False)
    check("SUCCESS_CRITERION", decision.get("success_criterion"), "SUCCESS-A")
    check("GATE", decision.get("vesta_pids_nc1_gate"), PASS_GATE)
    check("TRACK_O_INVOCATIONS", decision.get("n_track_o_runtime_invocations"), 0)
    check("EVALUATOR_INVOCATIONS", decision.get("n_evaluator_paired_runtime_invocations"), 0)
    check("DECISION_NO_PROVISIONING", decision.get("resource_provisioning_applied"), False)
    n_mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {
        "schema_version": "vesta-pids-nc1-independent-verifier-v0.1",
        "n_checks": len(rows),
        "n_match": len(rows) - n_mismatch,
        "n_mismatch": n_mismatch,
        "rows": rows,
        "generator_imported": False,
        "status": "MATCH" if n_mismatch == 0 else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    report = verify_nc1(args.result_root)
    (args.result_root / "independent_verifier_report.json").write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": report["status"], "checks": report["n_checks"]}))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
