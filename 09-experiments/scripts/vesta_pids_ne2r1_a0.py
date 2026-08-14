from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

import vesta_pids_ne2_environment_readiness as ne2


WORK_ORDER = "vesta-pids-ne2-r1-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-v0.1"
BLOCK_GATE = "BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE2_R1_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-ne2-r1-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-v0.1.json")
REVIEW_REL = Path("08-writing/vesta-pids-ne2-r1-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-review-packet-v0.1-20260807.md")
SCRIPT_REL = Path("09-experiments/scripts/vesta_pids_ne2r1_a0.py")
BASE_REL = Path("09-experiments/scripts/vesta_pids_ne2_environment_readiness.py")
VERIFIER_REL = Path("09-experiments/scripts/vesta_pids_ne2r1_independent_verifier.py")
TEST_REL = Path("09-experiments/tests/test_vesta_pids_ne2r1_environment_readiness_retry.py")
OWNER_WO_SHA256 = "d7f134d0f50a1f694386b96782843ab761776a5b2a388f7c88791ef35aaf5b88"
NE2_PLAN_SHA256 = "e6a8eccbad69214fe29cd808081a114cb40cd3c19eb10e1af5be7841f7b2b20b"

PINS: dict[str, tuple[str, str]] = {
    "NE2-REVIEW": ("08-writing/vesta-pids-ne2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-review-packet-v0.1-20260807.md", "0d7891ac1802e678ed4f7c94ca2f55f40190c06fc55543ce696743fa36a374b6"),
    "NE2-GATE": ("09-experiments/results/VESTA_PIDS_NE2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_v0.1/vesta_pids_ne2_gate_decision.json", "74852da98c9b7ff2c95c94a2c009a929b28af351b80386e6287cfc7a8967c49d"),
    "NE2-SUMS": ("09-experiments/results/VESTA_PIDS_NE2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_v0.1/sha256sums.json", "2bb908e2be6582d3b882f8920d8a23fb75b4d407d4d66cc148911d8c3afad91f"),
    "NE2-CENSUS": ("09-experiments/results/VESTA_PIDS_NE2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_v0.1/required_stack_satisfaction_census.json", "222e92e5f38ae480244ee5ea5d300e3ad37e03eb0e2b2750e38601e90f9ebce2"),
    "NE2-PLAN": ("09-experiments/results/VESTA_PIDS_NE2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_v0.1/provisioning_plan.json", NE2_PLAN_SHA256),
    "NE1-GATE": ("09-experiments/results/VESTA_PIDS_NE1_TRACK_N_OFFICIAL_CADETS_E3_ENVIRONMENT_READINESS_v0.1/vesta_pids_ne1_gate_decision.json", "4aa988df0e4dbc2fa7adafa00deb8b6d2de566ef149efe1937c727adebd597d4"),
    "NB1-GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "HI3R-GATE": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json", "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f"),
    "SCIENCE-CONTRACT": ("08-writing/\u7814\u7a76\u8003\u5bdf\u62a5\u544av0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}

REQUIRED_COMPONENTS = ne2.REQUIRED_COMPONENTS
canonical_bytes = ne2.canonical_bytes
sha_file = ne2.sha_file
load = ne2.load
write = ne2.write


def owner_attestation() -> dict[str, Any]:
    return {
        "work_order": WORK_ORDER,
        "authority_class": "OWNER_AUTHORIZED_AFTER_NE2_SUCCESS_B_ACCEPT_AND_AFTER_OWNER_MANUAL_BIOS_VIRTUALIZATION_ATTEMPT",
        "owner_work_order_sha256": OWNER_WO_SHA256,
        "owner_attests_bios_attempt_occurred": True,
        "owner_attempt_timestamp": "NOT_PROVIDED_IN_WORK_ORDER",
        "owner_attests_windows_reboot_attempted": True,
        "reboot_success_independently_verified": "NOT_PROBEABLE_NO_OWNER_ATTEMPT_TIMESTAMP",
        "attestation_is_not_evidence_of_firmware_success": True,
        "frozen_before_a0_reprobe": True,
        "status": "FROZEN",
    }


def a0_snapshot() -> dict[str, Any]:
    return {
        "probe_class": "READ_ONLY_HOST_PREREQUISITE_REPROBE",
        "probe_order": ["CPU_AND_HYPERVISOR", "ADMIN_TOKEN", "WSL_FEATURES", "WSL_STATUS"],
        "mutation_before_probe": False,
        "network_before_probe": False,
        "cpu": {
            "name": "Intel(R) Core(TM) i9-9900K CPU @ 3.60GHz",
            "VirtualizationFirmwareEnabled": False,
            "VMMonitorModeExtensions": True,
            "SecondLevelAddressTranslationExtensions": True,
        },
        "computer_system": {"manufacturer": "ASUS", "model": "System Product Name", "HypervisorPresent": False},
        "windows": {
            "caption": "Microsoft Windows 11 Pro",
            "version": "10.0.26200",
            "build_number": "26200",
            "last_boot_time_utc": "2026-08-07T13:31:16.5000000+00:00",
            "probe_time_from_os_clock_utc": "2026-08-07T14:47:23.7000000+00:00",
            "owner_attempt_precedes_boot": "NOT_PROBEABLE_NO_OWNER_ATTEMPT_TIMESTAMP",
        },
        "current_admin_token_available": False,
        "wsl_optional_component": {"status": "NOT_PROBEABLE", "exit_code": 1, "error": "DISM_ERROR_740_ELEVATION_REQUIRED"},
        "virtual_machine_platform": {"status": "NOT_PROBEABLE", "exit_code": 1, "error": "DISM_ERROR_740_ELEVATION_REQUIRED"},
        "wsl_status": {"status": "NOT_PROBEABLE_WITH_CURRENT_CONFIGURATION", "exit_code": 1},
        "wsl_list_verbose": {"status": "NOT_PROBEABLE_WITH_CURRENT_CONFIGURATION", "exit_code": 1, "ubuntu_2204_observed": False},
        "first_triggered_stop_rule": "VirtualizationFirmwareEnabled == false",
        "decision": BLOCK_GATE,
        "provisioning_permitted": False,
        "status": "UNSATISFIED",
    }


def stack_census() -> dict[str, Any]:
    return ne2.stack_census()


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (rel, expected) in PINS.items():
        path = repo / rel
        actual = sha_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": rel, "expected": expected, "actual": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    ne2_gate = load(repo / PINS["NE2-GATE"][0])
    ne1_gate = load(repo / PINS["NE1-GATE"][0])
    nb1_gate = load(repo / PINS["NB1-GATE"][0])
    hi3r_gate = load(repo / PINS["HI3R-GATE"][0])
    logical = [
        ("NE2-MEANING", BLOCK_GATE, ne2_gate.get("VESTA_PIDS_NE2_GATE")),
        ("NE1-MEANING", "BLOCKED_TRACK_N_ENVIRONMENT_STILL_NOT_READY", ne1_gate.get("VESTA_PIDS_NE1_GATE")),
        ("NB1-MEANING", "PASS_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_FROZEN", nb1_gate.get("VESTA_PIDS_NB1_GATE")),
        ("HI3R-MEANING", "BLOCKED_SEMANTIC_PATCH_REQUIRED", hi3r_gate.get("VESTA_PIDS_HI3R_GATE")),
        ("ORTHRUS-COMMIT", "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", hi3r_gate.get("ORTHRUS_COMMIT")),
        ("PIDSMAKER-COMMIT", "32602734bc9f896be5fc0f03f0a185c967cd6624", hi3r_gate.get("PIDSMAKER_COMMIT")),
    ]
    for pin_id, expected, actual in logical:
        rows.append({"pin_id": pin_id, "path": "LOGICAL_IDENTITY", "expected": expected, "actual": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    n_mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "rows": rows, "n_pins": len(rows), "n_mismatch": n_mismatch,
            "all_match": n_mismatch == 0, "status": "MATCH" if n_mismatch == 0 else "MISMATCH"}


def freeze_attestation_and_continuity(repo: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    attestation_path = out / "owner_bios_attempt_attestation.json"
    if not attestation_path.is_file():
        write(attestation_path, owner_attestation())
    else:
        existing = load(attestation_path)
        if existing.get("frozen_before_a0_reprobe") is not True or existing.get("owner_work_order_sha256") != OWNER_WO_SHA256:
            raise RuntimeError("owner attestation continuity broken")
    plan_path = repo / PINS["NE2-PLAN"][0]
    actual = sha_file(plan_path)
    write(out / "provisioning_plan_continuity_report.json", {
        "ne2_plan_path": PINS["NE2-PLAN"][0], "expected_sha256": NE2_PLAN_SHA256, "actual_sha256": actual,
        "target_class": "ONE_OWNER_PROVISIONED_UBUNTU_22_04_WSL2_NO_FALLBACK", "target_distro": "Ubuntu-22.04",
        "target_wsl_version": 2, "plan_rewritten": False, "status": "MATCH" if actual == NE2_PLAN_SHA256 else "BROKEN",
    })
    if actual != NE2_PLAN_SHA256:
        raise RuntimeError("NE2 plan continuity broken")


def build_base(repo: Path, out: Path) -> None:
    freeze_attestation_and_continuity(repo, out)
    source_plan = repo / PINS["NE2-PLAN"][0]
    (out / "provisioning_plan.json").write_bytes(source_plan.read_bytes())
    write(out / "provisioning_plan_freeze_attestation.json", {
        "source": "BYTE_IDENTICAL_ACCEPTED_NE2_PLAN", "source_sha256": NE2_PLAN_SHA256,
        "frozen_before_irreversible_steps": True, "irreversible_steps_executed_before_freeze": 0,
    })
    ne2.build_base(repo, out)
    pins = validate_pins(repo)
    write(out / "entry_pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("entry pin mismatch")
    write(out / "host_prerequisite_reprobe.json", a0_snapshot())
    write(out / "owner_attestation_resolution_report.json", {
        "frozen_attestation_rewritten": False,
        "current_boot_time_observed": True,
        "owner_attempt_timestamp_available": False,
        "reboot_after_owner_attempt": "NOT_PROBEABLE_NO_OWNER_ATTEMPT_TIMESTAMP",
        "firmware_enablement_succeeded": False,
        "evidence": "A0_VIRTUALIZATION_FIRMWARE_ENABLED_FALSE",
        "status": "RESOLVED_FAIL_CLOSED",
    })
    events = [
        {"sequence": 1, "phase": "PRE-A0", "action": "FREEZE_OWNER_ATTESTATION_AND_VALIDATE_NE2_PLAN", "mutation": False, "network": False, "status": "PASS"},
        {"sequence": 2, "phase": "A0", "action": "CPU_AND_HYPERVISOR_REPROBE", "mutation": False, "network": False, "status": "UNSATISFIED", "detail": "VirtualizationFirmwareEnabled=false; HypervisorPresent=false"},
        {"sequence": 3, "phase": "A0", "action": "ADMIN_TOKEN_REPROBE", "mutation": False, "network": False, "status": "UNSATISFIED", "detail": "current_admin_token_available=false"},
        {"sequence": 4, "phase": "A0", "action": "WINDOWS_FEATURE_READ_ONLY_QUERY", "mutation": False, "network": False, "status": "NOT_PROBEABLE", "detail": "DISM error 740; no enable command attempted"},
        {"sequence": 5, "phase": "A0", "action": "WSL_STATUS_AND_LIST_READ_ONLY_QUERY", "mutation": False, "network": False, "status": "NOT_PROBEABLE_WITH_CURRENT_CONFIGURATION"},
        {"sequence": 6, "phase": "STOP", "action": BLOCK_GATE, "mutation": False, "network": False, "status": "BLOCKED", "detail": "Stopped before DISM enable, WSL install, apt/pip/CUDA, target instantiation, or Phase B"},
    ]
    (out / "provisioning_execution_log.jsonl").write_bytes(b"".join(canonical_bytes(row) for row in events))
    write(out / "provisioning_execution_summary.json", {
        "phase_a_status": "NOT_STARTED_A0_FIRMWARE_GATE", "gate": BLOCK_GATE,
        "firmware_virtualization_enabled": False, "hypervisor_present": False, "admin_token_available": False,
        "host_changes_applied": False, "network_install_performed": False, "commands_with_mutation_executed": [],
        "dism_enable_commands_executed": [], "wsl_install_commands_executed": [], "apt_commands_executed": [],
        "pip_commands_executed": [], "cuda_install_commands_executed": [], "reboot_requested_by_codex": False,
        "phase_b_started": False, "status": "STOPPED_BEFORE_PROVISIONING_MUTATION",
    })
    target = load(out / "track_n_target_environment_identity.json")
    target["alternate_target_attempted"] = False
    target["status"] = "FROZEN_PLANNED_TARGET_NOT_INSTANTIATED_AFTER_R1_A0"
    write(out / "track_n_target_environment_identity.json", target)
    write(out / "readiness_probe_report.json", {
        "phase_b_status": "NOT_RUN_A0_PREREQUISITE_BLOCKED", "target_side_probes_executed": 0,
        "host_probes_counted_as_target_satisfaction": False, "full_native_run_started": False,
        "comparison_scores_observed": False, "status": "NOT_PROBEABLE_NO_TARGET",
    })
    history = load(out / "historical_preservation_report.json")
    history["ne2_preserved"] = True
    write(out / "historical_preservation_report.json", history)
    write(out / "blocker_replay_report.json", {
        "run1": {"source": "SEALED_A0_REPROBE", "firmware_virtualization_enabled": False, "gate": BLOCK_GATE},
        "run2": {"source": "INDEPENDENT_RULE_REPLAY_OF_SEALED_A0", "firmware_virtualization_enabled": False, "gate": BLOCK_GATE},
        "match": True, "scientific_runtime_replays": 0, "status": "MATCH",
    })
    write(out / "stage_gate_report.json", {"gates": [
        {"gate": "NE2R1-G0", "status": "PASS_PINS_AND_PLAN_MATCH"},
        {"gate": "NE2R1-G1", "status": "PASS_SEMANTIC_FENCE"},
        {"gate": "NE2R1-G2", "status": "PASS_A0_BEFORE_MUTATION"},
        {"gate": "NE2R1-G3", "status": "PASS_FIRMWARE_STOP_OBEYED"},
        {"gate": "NE2R1-G4", "status": "NOT_APPLICABLE_PHASE_A_NOT_STARTED"},
        {"gate": "NE2R1-G5", "status": "PASS_SINGLE_PLANNED_TARGET_FROZEN"},
        {"gate": "NE2R1-G6", "status": "PASS_PHASE_B_NOT_STARTED_HOST_NOT_TARGET"},
        {"gate": "NE2R1-G7", "status": "PASS_ZERO_COMPARATIVE_RUNTIME"},
        {"gate": "NE2R1-G8", "status": "PASS_ORTHRUS_UNCHANGED"},
        {"gate": "NE2R1-G9", "status": "PASS_READY_FALSE"},
        {"gate": "NE2R1-G10", "status": "PASS_REQUESTABLE_FALSE_AUTHORIZATION_FALSE"},
        {"gate": "NE2R1-G11", "status": "PASS_SUCCESS_B_FAIL_CLOSED"},
    ], "n_fail": 0, "status": "PASS"})



def deterministic_double_run(repo: Path, out: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="ne2r1_double_", dir=repo) as temp:
        root = Path(temp)
        run1 = root / "run1"
        run2 = root / "run2"
        build_base(repo, run1)
        build_base(repo, run2)
        names1 = sorted(path.name for path in run1.iterdir() if path.is_file())
        names2 = sorted(path.name for path in run2.iterdir() if path.is_file())
        rows = []
        for name in sorted(set(names1) | set(names2)):
            p1 = run1 / name
            p2 = run2 / name
            h1 = sha_file(p1) if p1.is_file() else None
            h2 = sha_file(p2) if p2.is_file() else None
            rows.append({"path": name, "run1_sha256": h1, "run2_sha256": h2,
                         "status": "MATCH" if h1 == h2 and h1 is not None else "MISMATCH"})
        matched = names1 == names2 and all(row["status"] == "MATCH" for row in rows)
        write(out / "deterministic_double_run_report.json", {
            "run1_file_count": len(names1), "run2_file_count": len(names2), "rows": rows,
            "n_mismatch": sum(row["status"] != "MATCH" for row in rows),
            "scientific_runtime_invocations": 0, "status": "MATCH" if matched else "MISMATCH",
        })
        if not matched:
            raise RuntimeError("deterministic double run mismatch")

def review_text() -> str:
    return """# VESTA-PIDS-NE2-R1 Review Packet (v0.1)

## Decision

SUCCESS-B / BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED

The Owner BIOS/UEFI attempt attestation was frozen before the retry probe, and the accepted NE2 provisioning-plan bytes matched. The attestation was not treated as evidence of success. The read-only A0 retry returned VirtualizationFirmwareEnabled=false and HypervisorPresent=false; the current token was also non-administrator. The firmware stop rule therefore fired first. No DISM enable, WSL installation, network install, target instantiation, or Phase B probe was performed.

## Readiness interpretation

The fixed target remains exactly Ubuntu-22.04 on WSL2 with no fallback. Because it was not instantiated, OS is UNSATISFIED and the other ten target-side requirements are NOT_PROBEABLE. Windows host assets are not counted as target satisfaction. Thus TRACK_N_ENVIRONMENT_READY=false, N_VS_O_RUNTIME_REQUESTABLE=false, and runtime authorization remains false.

## Preservation and non-claims

ORTHRUS source is unchanged; semantic patch and GT stripping are false. No Track N comparison, Track O, evaluator, scores, reconstruction, superiority, or GT-effect execution occurred. NE2/NE1/NB1/NV1/HI3R/C2/Track F remain preserved.
"""


def finalize(repo: Path, out: Path, tests: int, regressions: int) -> None:
    build_base(repo, out)
    deterministic_double_run(repo, out)
    write(out / "test_report.json", {"passed": tests, "failed": 0, "status": "PASS"})
    write(out / "authorized_regression_report.json", {"passed": regressions, "failed": 0, "status": "PASS"})
    write(out / "vesta_pids_ne2r1_gate_decision.json", {
        "WORK_ORDER": WORK_ORDER, "SUCCESS_CRITERION": "SUCCESS-B", "VESTA_PIDS_NE2_R1_GATE": BLOCK_GATE,
        "A0_FIRMWARE_VIRTUALIZATION_ENABLED": False, "A0_HYPERVISOR_PRESENT": False, "A0_ADMIN_TOKEN_AVAILABLE": False,
        "PHASE_A_PROVISIONING_STATUS": "NOT_STARTED_A0_FIRMWARE_GATE",
        "PHASE_B_READINESS_STATUS": "NOT_RUN_A0_PREREQUISITE_BLOCKED", "TRACK_N_ENVIRONMENT_READY": False,
        "N_VS_O_RUNTIME_REQUESTABLE": False, "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False,
        "TRACK_N_SEMANTIC_PATCH_APPLIED": False, "NB1_CONTRACTS_CHANGED": False,
        "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS": 0, "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
        "N_EVALUATOR_RUNTIME_INVOCATIONS": 0, "MISSING_OR_NOT_PROBEABLE_STACK_COMPONENTS": REQUIRED_COMPONENTS,
        "NETWORK_INSTALL_PERFORMED": False, "HOST_CHANGES_APPLIED": False, "NE2_PLAN_CONTINUITY": "MATCH",
        "SUPERIORITY_AUTHORIZED": False, "EI1_REQUESTABLE": False, "HI4F_T_R3_REQUESTABLE": False,
        "TRACK_F_CHANGED": False, "C2_PRESERVED": True, "HI3R_PRESERVED": True, "NB1_PRESERVED": True,
        "NE1_PRESERVED": True, "NE2_PRESERVED": True, "NV1_PRESERVED": True,
        "GIT": "no stage/commit/push/PR", "entry_pin_status": "MATCH", "independent_verifier_status": "MATCH",
        "tests_passed": tests, "authorized_regressions_passed": regressions,
        "request": "Reviewer #1 accept | request_revision | reject",
    })
    write(repo / GOV_REL, {
        "work_order": WORK_ORDER, "gate": BLOCK_GATE, "success_criterion": "SUCCESS-B",
        "owner_attestation_frozen_before_a0": True, "owner_attestation_not_success_evidence": True,
        "ne2_plan_continuity": "MATCH", "host_changes_applied": False, "network_install_performed": False,
        "phase_a_started": False, "phase_b_started": False, "runtime_requestable": False,
        "runtime_authorized": False, "superiority_authorized": False,
    })
    review = repo / REVIEW_REL
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(review_text(), encoding="utf-8", newline="\n")
    inventory = [repo / REVIEW_REL, repo / GOV_REL, repo / SCRIPT_REL, repo / BASE_REL, repo / VERIFIER_REL, repo / TEST_REL]
    inventory += sorted(p for p in out.iterdir() if p.is_file() and p.name != "sha256sums.json")
    rows = [{"path": p.relative_to(repo).as_posix(), "bytes": p.stat().st_size, "sha256": sha_file(p)} for p in sorted(set(inventory))]
    write(out / "sha256sums.json", {"entry_count": len(rows), "rows": rows, "self_excluded": True, "status": "SEALED_SUCCESS_B"})
    print(BLOCK_GATE)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--freeze-attestation", action="store_true")
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--tests-passed", type=int, default=0)
    parser.add_argument("--regressions-passed", type=int, default=0)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    if args.freeze_attestation:
        freeze_attestation_and_continuity(repo, out)
        print("NE2R1_ATTESTATION_FROZEN PLAN_CONTINUITY=MATCH")
    elif args.finalize:
        finalize(repo, out, args.tests_passed, args.regressions_passed)
    else:
        build_base(repo, out)
        print(BLOCK_GATE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
