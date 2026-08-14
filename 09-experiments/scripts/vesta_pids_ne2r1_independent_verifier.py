from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ne2-r1-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-v0.1"
BLOCK_GATE = "BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE2_R1_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1")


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

    attestation = load(out / "owner_bios_attempt_attestation.json")
    continuity = load(out / "provisioning_plan_continuity_report.json")
    pins = load(out / "entry_pin_validation.json")
    a0 = load(out / "host_prerequisite_reprobe.json")
    resolution = load(out / "owner_attestation_resolution_report.json")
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

    check("NE2R1-V-01", attestation["frozen_before_a0_reprobe"] is True
          and attestation["attestation_is_not_evidence_of_firmware_success"] is True
          and attestation["owner_attempt_timestamp"] == "NOT_PROVIDED_IN_WORK_ORDER",
          "Owner attempt is frozen before A0 and is not treated as success evidence")
    check("NE2R1-V-02", continuity["status"] == "MATCH"
          and continuity["expected_sha256"] == continuity["actual_sha256"]
          and continuity["plan_rewritten"] is False,
          "accepted NE2 provisioning plan remains byte-identical")
    check("NE2R1-V-03", pins["all_match"] is True and pins["n_mismatch"] == 0,
          "NE2/NE1/NB1/HI3R/science pins and logical identities match")
    check("NE2R1-V-04", freeze["irreversible_steps_executed_before_freeze"] == 0
          and freeze["source"] == "BYTE_IDENTICAL_ACCEPTED_NE2_PLAN",
          "plan was fixed before any irreversible step")
    check("NE2R1-V-05", a0["cpu"]["VirtualizationFirmwareEnabled"] is False
          and a0["computer_system"]["HypervisorPresent"] is False
          and a0["current_admin_token_available"] is False
          and a0["decision"] == BLOCK_GATE,
          "read-only A0 reprobe triggers the firmware stop rule")
    check("NE2R1-V-06", a0["windows"]["owner_attempt_precedes_boot"] == "NOT_PROBEABLE_NO_OWNER_ATTEMPT_TIMESTAMP"
          and a0["wsl_optional_component"]["status"] == "NOT_PROBEABLE"
          and resolution["frozen_attestation_rewritten"] is False
          and resolution["reboot_after_owner_attempt"] == "NOT_PROBEABLE_NO_OWNER_ATTEMPT_TIMESTAMP"
          and resolution["status"] == "RESOLVED_FAIL_CLOSED",
          "unknown reboot ordering and unprivileged feature state are not inflated")
    check("NE2R1-V-07", len(log) == 6 and [row["sequence"] for row in log] == list(range(1, 7))
          and all(row["mutation"] is False for row in log)
          and all(row["network"] is False for row in log),
          "execution log is ordered and contains no mutation or network action")
    check("NE2R1-V-08", summary["phase_a_status"] == "NOT_STARTED_A0_FIRMWARE_GATE"
          and summary["host_changes_applied"] is False
          and summary["network_install_performed"] is False
          and summary["phase_b_started"] is False,
          "firmware failure stops before Phase A and Phase B")
    check("NE2R1-V-09", target["target_distro_name"] == "Ubuntu-22.04"
          and target["target_wsl_version"] == 2
          and target["target_instance_id"] == "NOT_INSTANTIATED"
          and target["alternate_target_attempted"] is False,
          "single frozen target is retained without environment shopping")
    statuses = [row["status"] for row in census["rows"]]
    check("NE2R1-V-10", census["n_requirements"] == 11 and census["n_pass"] == 0
          and statuses.count("UNSATISFIED") == 1 and statuses.count("NOT_PROBEABLE") == 10
          and set(statuses) <= {"PASS", "UNSATISFIED", "NOT_PROBEABLE"},
          "11-row census uses the required three-state vocabulary")
    check("NE2R1-V-11", probes["target_side_probes_executed"] == 0
          and probes["host_probes_counted_as_target_satisfaction"] is False
          and probes["full_native_run_started"] is False,
          "host tools are not counted as target readiness and Phase B is absent")
    check("NE2R1-V-12", lock["network_install_performed"] is False
          and lock["apt_commands_executed"] == [] and lock["pip_commands_executed"] == []
          and lock["cuda_install_commands_executed"] == [],
          "dependency lock records zero installation")
    check("NE2R1-V-13", semantic["semantic_patch_applied"] is False
          and semantic["gt_stripping_applied"] is False
          and semantic["orthrus_source_tree_sha_unchanged"] is True
          and semantic["nb1_contracts_changed"] is False,
          "ORTHRUS and semantic contracts remain unchanged")
    check("NE2R1-V-14", binding["TRACK_N_ENVIRONMENT_READY"] is False
          and binding["N_VS_O_RUNTIME_REQUESTABLE"] is False
          and binding["N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT"] is False,
          "readiness, requestability, and authorization remain false")
    check("NE2R1-V-15", runtime["N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS"] == 0
          and runtime["N_TRACK_O_RUNTIME_INVOCATIONS"] == 0
          and runtime["N_EVALUATOR_RUNTIME_INVOCATIONS"] == 0
          and runtime["paired_metrics_computed"] is False,
          "Track N/O/evaluator runtime and metrics remain zero")
    check("NE2R1-V-16", history["ne2_preserved"] is True and history["ne1_preserved"] is True
          and history["nb1_preserved"] is True and history["nv1_preserved"] is True
          and history["hi3r_preserved"] is True and history["track_f_changed"] is False
          and history["c2_preserved"] is True,
          "NE2/NE1/NB1/NV1/HI3R/C2/Track F are preserved")
    check("NE2R1-V-17", replay["match"] is True and replay["status"] == "MATCH"
          and replay["scientific_runtime_replays"] == 0,
          "sealed A0 rule replay matches without scientific runtime")
    check("NE2R1-V-18", fence["n_vs_o_runtime_requestable"] is False
          and fence["n_vs_o_runtime_authorized"] is False
          and fence["superiority_authorized"] is False,
          "downstream authorization fence remains closed")
    check("NE2R1-V-19", stages["n_fail"] == 0 and stages["status"] == "PASS"
          and len(stages["gates"]) == 12,
          "all twelve NE2-R1 stage gates close fail-closed")

    return {
        "work_order": WORK_ORDER,
        "verifier_independent": True,
        "issuer_module_imported": False,
        "ne2_builder_module_imported": False,
        "orthrus_module_imported": False,
        "track_o_module_imported": False,
        "evaluator_module_imported": False,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(row["status"] == "PASS" for row in checks),
        "n_fail": sum(row["status"] == "FAIL" for row in checks),
        "status": "MATCH" if all(row["status"] == "PASS" for row in checks) else "MISMATCH",
    }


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

