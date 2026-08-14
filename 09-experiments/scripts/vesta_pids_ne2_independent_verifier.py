from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ne2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-v0.1"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_v0.1")


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def verify(out: Path) -> dict[str, Any]:
    checks: list[dict[str, str]] = []

    def check(check_id: str, condition: bool, detail: str) -> None:
        checks.append({"check_id": check_id, "detail": detail, "status": "PASS" if condition else "FAIL"})

    pins = load(out / "entry_pin_validation.json")
    plan = load(out / "provisioning_plan.json")
    freeze = load(out / "provisioning_plan_freeze_attestation.json")
    log = load_jsonl(out / "provisioning_execution_log.jsonl")
    summary = load(out / "provisioning_execution_summary.json")
    target = load(out / "track_n_target_environment_identity.json")
    census = load(out / "required_stack_satisfaction_census.json")
    probes = load(out / "readiness_probe_report.json")
    lock = load(out / "native_dependency_lock.json")
    semantic = load(out / "semantic_non_patch_attestation.json")
    binding = load(out / "n_vs_o_requestability_binding.json")
    runtime = load(out / "runtime_absence_report.json")
    history = load(out / "historical_preservation_report.json")
    replay = load(out / "blocker_replay_report.json")
    fence = load(out / "downstream_authorization_fence.json")
    stages = load(out / "stage_gate_report.json")

    check("NE2-V-01", pins["all_match"] is True and pins["n_mismatch"] == 0
          and pins["ne1_inventory"]["status"] == "MATCH", "NE1/NB1/HI3R/OP1/C2 pins and NE1 inventory match")
    check("NE2-V-02", plan["frozen_before_irreversible_steps"] is True
          and plan["target_selection_rule"] == "ONE_OWNER_PROVISIONED_UBUNTU_22_04_WSL2_NO_FALLBACK"
          and plan["target_distro_name"] == "Ubuntu-22.04"
          and freeze["irreversible_steps_executed_before_freeze"] == 0, "provisioning plan and one target frozen before mutation")
    check("NE2-V-03", len(log) == 4 and [row["sequence"] for row in log] == [1, 2, 3, 4]
          and all(row["network"] is False for row in log)
          and all(row["mutation"] is False for row in log), "Phase A execution log is complete with zero mutation/network")
    check("NE2-V-04", summary["phase_a_status"] == "BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED"
          and summary["firmware_virtualization_enabled"] is False
          and summary["hypervisor_present"] is False
          and summary["host_changes_applied"] is False
          and summary["network_install_performed"] is False, "positive firmware probe triggers preregistered stop")
    check("NE2-V-05", target["identity_frozen_before_phase_b"] is True
          and target["target_distro_name"] == "Ubuntu-22.04"
          and target["target_instance_id"] == "NOT_INSTANTIATED"
          and target["phase_b_started"] is False, "planned target identity remains singular and Phase B never starts")
    statuses = [row["status"] for row in census["rows"]]
    check("NE2-V-06", census["n_requirements"] == 11 and census["n_pass"] == 0
          and census["n_unsatisfied"] == 1 and census["n_not_probeable"] == 10
          and statuses.count("UNSATISFIED") == 1 and statuses.count("NOT_PROBEABLE") == 10,
          "all requirements use PASS/UNSATISFIED/NOT_PROBEABLE without inflation")
    check("NE2-V-07", census["claim_wording"] == "TARGET_STACK_REQUIREMENTS_UNSATISFIED_OR_NOT_PROBEABLE"
          and census["phase_b_started"] is False
          and census["all_hard_requirements_pass"] is False, "claim wording respects unprobed target state")
    check("NE2-V-08", probes["target_side_probes_executed"] == 0
          and probes["host_probes_counted_as_target_satisfaction"] is False
          and probes["full_native_run_started"] is False
          and probes["comparison_scores_observed"] is False, "Phase B and scientific runtime remain absent")
    check("NE2-V-09", lock["network_install_performed"] is False and lock["apt_commands_executed"] == []
          and lock["pip_commands_executed"] == [] and lock["cuda_install_commands_executed"] == []
          and lock["undeclared_package_drift"] is False, "dependency lock discloses no installs or drift")
    check("NE2-V-10", semantic["semantic_patch_applied"] is False
          and semantic["gt_stripping_applied"] is False
          and semantic["orthrus_source_tree_sha_unchanged"] is True
          and semantic["hi3r_gate_meaning_rewritten"] is False
          and semantic["nb1_contracts_changed"] is False, "ORTHRUS and science contracts remain unchanged")
    check("NE2-V-11", binding["TRACK_N_ENVIRONMENT_READY"] is False
          and binding["N_VS_O_RUNTIME_REQUESTABLE"] is False
          and binding["N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT"] is False, "requestability binding remains false")
    check("NE2-V-12", runtime["N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS"] == 0
          and runtime["N_TRACK_O_RUNTIME_INVOCATIONS"] == 0
          and runtime["N_EVALUATOR_RUNTIME_INVOCATIONS"] == 0
          and runtime["paired_metrics_computed"] is False, "no N/O/evaluator runtime or metrics")
    check("NE2-V-13", history["ne1_preserved"] is True and history["nb1_preserved"] is True
          and history["nv1_preserved"] is True and history["hi3r_preserved"] is True
          and history["track_f_changed"] is False and history["c2_preserved"] is True,
          "NE1/NB1/NV1/HI3R/C2/Track F histories preserved")
    check("NE2-V-14", replay["match"] is True and replay["status"] == "MATCH"
          and replay["scientific_runtime_replays"] == 0, "firmware blocker replay matches")
    check("NE2-V-15", fence["n_vs_o_runtime_requestable"] is False
          and fence["n_vs_o_runtime_authorized"] is False
          and fence["superiority_authorized"] is False, "downstream authorization remains closed")
    check("NE2-V-16", stages["n_fail"] == 0 and stages["status"] == "PASS"
          and len(stages["gates"]) == 11, "all NE2 gates close with honest SUCCESS-B")
    gate_path = out / "vesta_pids_ne2_gate_decision.json"
    if gate_path.is_file():
        gate = load(gate_path)
        check("NE2-V-17", gate["SUCCESS_CRITERION"] == "SUCCESS-B"
              and gate["VESTA_PIDS_NE2_GATE"] == "BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED"
              and gate["PHASE_B_READINESS_STATUS"] == "NOT_RUN_PREREQUISITE_BLOCKED"
              and gate["TRACK_N_ENVIRONMENT_READY"] is False
              and len(gate["MISSING_OR_NOT_PROBEABLE_STACK_COMPONENTS"]) == 11,
              "final gate matches Phase A blocker and Phase B non-execution")

    return {"work_order": WORK_ORDER, "verifier_independent": True, "issuer_module_imported": False,
            "provisioner_module_imported": False, "orthrus_module_imported": False,
            "track_o_module_imported": False, "evaluator_module_imported": False,
            "checks": checks, "n_checks": len(checks), "n_pass": sum(r["status"] == "PASS" for r in checks),
            "n_fail": sum(r["status"] == "FAIL" for r in checks),
            "status": "MATCH" if all(r["status"] == "PASS" for r in checks) else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    report = args.report.resolve() if args.report else out / "independent_verifier_report.json"
    result = verify(out)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes(canonical_bytes(result))
    print(result["status"])
    return 0 if result["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
