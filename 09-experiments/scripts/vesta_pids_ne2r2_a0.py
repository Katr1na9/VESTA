from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ne2-r2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-v0.1"
OWNER_WO_SHA256 = "c2e858152d2a78e6f4a10725e8ada5da5a3cb93602cdc14ad4f3bc3e06d43566"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1")
NE2_R1_GATE = "BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED"
NE2_PLAN_SHA256 = "e6a8eccbad69214fe29cd808081a114cb40cd3c19eb10e1af5be7841f7b2b20b"

PINS: dict[str, tuple[str, str]] = {
    "NE2-R1-REVIEW": ("08-writing/vesta-pids-ne2-r1-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-review-packet-v0.1-20260807.md", "70c04135f3860a163660a517dcc5c7407e6b1fd3f10bd40fa49e5e02f929cc6b"),
    "NE2-R1-GATE": ("09-experiments/results/VESTA_PIDS_NE2_R1_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/vesta_pids_ne2r1_gate_decision.json", "d7402ad40cd51e70628b29178a809fe763a67943451c17c07e19644e017c4301"),
    "NE2-R1-SUMS": ("09-experiments/results/VESTA_PIDS_NE2_R1_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/sha256sums.json", "a7b51084705560837e8a41068a0e332c01bb89a69ee9a527b4167691ed9e5872"),
    "NE2-R1-A0": ("09-experiments/results/VESTA_PIDS_NE2_R1_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/host_prerequisite_reprobe.json", "752fa971899f0d7815784011a32f73354abbc365606db5d239e45d6cb83ae949"),
    "NE2-PLAN": ("09-experiments/results/VESTA_PIDS_NE2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_v0.1/provisioning_plan.json", NE2_PLAN_SHA256),
    "NB1-GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "HI3R-GATE": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json", "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f"),
    "SCIENCE-CONTRACT": ("08-writing/\u7814\u7a76\u8003\u5bdf\u62a5\u544av0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (rel, expected) in PINS.items():
        path = repo / rel
        actual = sha_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": rel, "expected": expected, "actual": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    gate = load(repo / PINS["NE2-R1-GATE"][0])
    rows.append({"pin_id": "NE2-R1-HISTORICAL-MEANING", "path": "LOGICAL_IDENTITY",
                 "expected": NE2_R1_GATE, "actual": gate.get("VESTA_PIDS_NE2_R1_GATE"),
                 "status": "MATCH" if gate.get("VESTA_PIDS_NE2_R1_GATE") == NE2_R1_GATE else "MISMATCH"})
    n_mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "rows": rows, "n_pins": len(rows), "n_mismatch": n_mismatch,
            "all_match": n_mismatch == 0, "status": "MATCH" if n_mismatch == 0 else "MISMATCH"}


def freeze(repo: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    pins = validate_pins(repo)
    write(out / "entry_pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("entry pin mismatch")
    contract = {
        "work_order": WORK_ORDER,
        "owner_work_order_sha256": OWNER_WO_SHA256,
        "contract_id": "A0_R2_HYPERVISOR_AND_OPERATIONAL_WSL2_CONTROL_PLANE_v0.1",
        "frozen_before_a0_r2_reprobe": True,
        "frozen_before_provisioning": True,
        "pass_iff_all": [
            "HypervisorPresent == true",
            "wsl_status_exit_code == 0",
            "wsl_default_version == 2",
        ],
        "virtualization_firmware_enabled_wmi_role": "OBSERVED_INFORMATIONAL_ONLY",
        "virtualization_firmware_enabled_wmi_is_sole_hard_blocker": False,
        "failure_gate": "BLOCKED_HOST_VIRTUALIZATION_OR_WSL2_CONTROL_PLANE_NOT_READY",
        "target_selection_rule": "ONE_OWNER_PROVISIONED_UBUNTU_22_04_WSL2_NO_FALLBACK",
        "provisioning_started_before_freeze": False,
        "status": "FROZEN",
    }
    write(out / "a0_r2_virtualization_readiness_contract.json", contract)
    write(out / "ne2_r1_preservation_attestation.json", {
        "NE2_R1_PRESERVED": True,
        "NE2_R1_GATE": NE2_R1_GATE,
        "ne2_r1_gate_rewritten": False,
        "ne2_r1_gate_sha256": PINS["NE2-R1-GATE"][1],
        "rationale": "CONTRACT_EVOLUTION_AFTER_HOST_STATE_CHANGE_NOT_HISTORICAL_REWRITE",
        "a0_r2_contract_sha256": sha_file(out / "a0_r2_virtualization_readiness_contract.json"),
        "status": "FROZEN_PRESERVED",
    })
    plan = repo / PINS["NE2-PLAN"][0]
    write(out / "provisioning_plan_continuity_report.json", {
        "ne2_plan_path": PINS["NE2-PLAN"][0],
        "expected_sha256": NE2_PLAN_SHA256,
        "actual_sha256": sha_file(plan),
        "a0_delta": "OWNER_AUTHORIZED_A0_R2_CONTRACT_REPLACES_FIRMWARE_UNIQUE_STOP_ONLY",
        "remaining_plan_rewritten": False,
        "status": "AUTHORIZED_DELTA",
    })
    print("A0_R2_CONTRACT_FROZEN PINS=MATCH NE2_R1_PRESERVED=true")



def a0_snapshot() -> dict[str, Any]:
    return {
        "work_order": WORK_ORDER,
        "contract_path": "a0_r2_virtualization_readiness_contract.json",
        "contract_frozen_before_probe": True,
        "probe_order": [
            "HypervisorPresent",
            "wsl_status",
            "wsl_default_version",
            "wsl_list_verbose",
            "admin_token",
            "VirtualizationFirmwareEnabled_WMI",
        ],
        "probe_attempts": [
            {"attempt": 1, "mutation": False, "network": False,
             "status": "CAPTURE_SERIALIZATION_ERROR_SHA256_HASHDATA_UNAVAILABLE",
             "scientific_fields_used_for_decision": False},
            {"attempt": 2, "mutation": False, "network": False, "status": "COMPLETE"},
        ],
        "HypervisorPresent": True,
        "wsl_status_exit_code": 0,
        "wsl_status_stdout": "????: 2\r\n?????????? WSL1?\r\n???? WSL1?????Windows Subsystem for Linux??????",
        "wsl_status_stdout_sha256": "fc6c5963e052fcfa4fa45c408bf864a18fe4ece299e6f179ba23fceafc33af48",
        "wsl_default_version": 2,
        "wsl2_control_plane_operational": True,
        "wsl_list_verbose_exit_code": -1,
        "wsl_list_verbose_stdout": "??? Linux ? Windows ????????????",
        "wsl_list_verbose_stdout_sha256": "a35ac13d2fc7daa32c880fed6feacae599c6c2e66448d778459891b7cd96f5d8",
        "ubuntu_2204_installed": False,
        "admin_token_available": False,
        "VirtualizationFirmwareEnabled_WMI": False,
        "virtualization_firmware_used_as_sole_hard_blocker": False,
        "last_boot_time_utc": "2026-08-08T00:01:50.5000000+00:00",
        "decision": "PASS",
        "status": "PASS",
    }


def record_a0(repo: Path, out: Path) -> None:
    contract_path = out / "a0_r2_virtualization_readiness_contract.json"
    preservation_path = out / "ne2_r1_preservation_attestation.json"
    if not contract_path.is_file() or not preservation_path.is_file():
        raise RuntimeError("A0-R2 contract and preservation must be frozen first")
    contract = load(contract_path)
    if contract.get("status") != "FROZEN" or contract.get("provisioning_started_before_freeze") is not False:
        raise RuntimeError("A0-R2 contract invalid")
    snapshot = a0_snapshot()
    write(out / "host_prerequisite_reprobe_r2.json", snapshot)
    passed = (
        snapshot["HypervisorPresent"] is True
        and snapshot["wsl_status_exit_code"] == 0
        and snapshot["wsl_default_version"] == 2
    )
    write(out / "a0_r2_gate_decision.json", {
        "A0_R2_VIRTUALIZATION_READINESS": "PASS" if passed else "FAIL",
        "HypervisorPresent": snapshot["HypervisorPresent"],
        "wsl_status_operational": snapshot["wsl2_control_plane_operational"],
        "wsl_default_version_wsl2": snapshot["wsl_default_version"] == 2,
        "VirtualizationFirmwareEnabled_WMI": snapshot["VirtualizationFirmwareEnabled_WMI"],
        "virtualization_firmware_used_as_sole_hard_blocker": False,
        "gate": "CONTINUE_TO_INSTALL_PATH_CENSUS" if passed else "BLOCKED_HOST_VIRTUALIZATION_OR_WSL2_CONTROL_PLANE_NOT_READY",
    })
    write(out / "privilege_and_install_path_census.json", {
        "a0_r2_virtualization_readiness": "PASS" if passed else "FAIL",
        "ubuntu_2204_installed": False,
        "current_admin_token_available": False,
        "uac_bypass_allowed": False,
        "uac_bypass_attempted": False,
        "official_non_elevated_install_command": ["wsl.exe", "--install", "--distribution", "Ubuntu-22.04", "--no-launch"],
        "official_non_elevated_install_attempted": False,
        "install_result": "PENDING_OFFICIAL_COMMAND_ATTEMPT",
        "fallback_target_allowed": False,
        "status": "READY_FOR_OFFICIAL_NON_ELEVATED_INSTALL_ATTEMPT" if passed else "BLOCKED_A0_R2",
    })
    events = [
        {"sequence": 1, "phase": "PRE-A0-R2", "action": "FREEZE_A0_R2_CONTRACT_AND_NE2_R1_PRESERVATION", "mutation": False, "network": False, "status": "PASS"},
        {"sequence": 2, "phase": "A0-R2", "action": "ORDERED_READ_ONLY_REPROBE_ATTEMPT_1", "mutation": False, "network": False, "status": "CAPTURE_SERIALIZATION_ERROR"},
        {"sequence": 3, "phase": "A0-R2", "action": "ORDERED_READ_ONLY_REPROBE_ATTEMPT_2", "mutation": False, "network": False, "status": "PASS"},
        {"sequence": 4, "phase": "A0-R2", "action": "APPLY_FROZEN_READINESS_CONTRACT", "mutation": False, "network": False, "status": "PASS"},
        {"sequence": 5, "phase": "INSTALL-PATH", "action": "FREEZE_PRIVILEGE_AND_OFFICIAL_INSTALL_PATH_CENSUS", "mutation": False, "network": False, "status": "PASS_PENDING_ATTEMPT"},
    ]
    (out / "provisioning_execution_log.jsonl").write_bytes(b"".join(canonical_bytes(row) for row in events))
    if not passed:
        raise RuntimeError("A0-R2 readiness failed")
    print("A0_R2_VIRTUALIZATION_READINESS=PASS UBUNTU_2204_INSTALLED=false ADMIN_TOKEN=false")


def record_install_success(out: Path) -> None:
    census_path = out / "privilege_and_install_path_census.json"
    if not census_path.is_file():
        raise RuntimeError("privilege census must be frozen before install")
    census = load(census_path)
    census.update({
        "official_non_elevated_install_attempted": True,
        "install_command": ["wsl.exe", "--install", "--distribution", "Ubuntu-22.04", "--no-launch"],
        "install_exit_code": 0,
        "install_stdout": "????: Ubuntu 22.04 LTS\r\n????: Ubuntu 22.04 LTS\r\n???????????? ?wsl.exe -d Ubuntu-22.04? ???",
        "install_stdout_sha256": "52659eb36277bfd7961c122afd950af99c70e1e2c5b312d870123a69f394bafa",
        "install_stderr_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "elevated_process_requested": False,
        "uac_bypass_attempted": False,
        "network_install_performed": True,
        "install_result": "PASS_OFFICIAL_NON_ELEVATED_INSTALL",
        "status": "PASS_READY_FOR_DISTRO_INITIALIZATION",
    })
    write(census_path, census)
    write(out / "ubuntu_2204_install_result.json", {
        "command": census["install_command"],
        "network": True,
        "mutation": True,
        "elevated_process_requested": False,
        "exit_code": 0,
        "stdout_sha256": census["install_stdout_sha256"],
        "stderr_sha256": census["install_stderr_sha256"],
        "status": "PASS",
    })
    log_path = out / "provisioning_execution_log.jsonl"
    rows = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line]
    rows.append({"sequence": 6, "phase": "A3", "action": "OFFICIAL_NON_ELEVATED_INSTALL_UBUNTU_2204_NO_LAUNCH",
                 "mutation": True, "network": True, "status": "PASS", "exit_code": 0})
    log_path.write_bytes(b"".join(canonical_bytes(row) for row in rows))
    print("UBUNTU_2204_INSTALL=PASS ELEVATION=false NETWORK=true")


def record_target_identity(out: Path) -> None:
    install = load(out / "ubuntu_2204_install_result.json")
    if install.get("status") != "PASS":
        raise RuntimeError("Ubuntu install must pass before identity freeze")
    write(out / "track_n_target_environment_identity.json", {
        "selection_rule": "ONE_OWNER_PROVISIONED_UBUNTU_22_04_WSL2_NO_FALLBACK",
        "identity_frozen_before_phase_b": True,
        "target_distro_name": "Ubuntu-22.04",
        "target_wsl_version": 2,
        "wsl_list_verbose": "NAME=Ubuntu-22.04; STATE=Stopped; VERSION=2",
        "target_instance_id": "Ubuntu-22.04@HPC-Laptop",
        "os_pretty_name": "Ubuntu 22.04.5 LTS",
        "os_version_id": "22.04",
        "kernel": "Linux HPC-Laptop 6.18.33.2-microsoft-standard-WSL2 x86_64",
        "initialization_user": "root",
        "initialization_uid": 0,
        "alternate_target_attempted": False,
        "wsl_nat_localhost_proxy_warning_observed": True,
        "status": "FROZEN_INITIALIZED_TARGET",
    })
    log_path = out / "provisioning_execution_log.jsonl"
    rows = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line]
    rows.append({"sequence": 7, "phase": "A4", "action": "INITIALIZE_AND_FREEZE_UBUNTU_2204_WSL2_IDENTITY",
                 "mutation": True, "network": False, "status": "PASS"})
    log_path.write_bytes(b"".join(canonical_bytes(row) for row in rows))
    print("TARGET_IDENTITY=Ubuntu-22.04_WSL2_22.04.5_FROZEN")


def record_target_mounts(out: Path) -> None:
    identity = load(out / "track_n_target_environment_identity.json")
    if identity.get("status") != "FROZEN_INITIALIZED_TARGET":
        raise RuntimeError("target identity must be frozen before mount audit")
    checkpoint_sha = "71aef0763e4da9b77ef503c40e1eb617e4387ab5767ea4bf8379745f8936e419"
    write(out / "target_mount_and_asset_preflight.json", {
        "target_side_probe": True,
        "host_visibility_not_counted": True,
        "orthrus": {
            "path": "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
            "directory_reachable": True,
            "status": "PASS",
        },
        "cadets_e3": {
            "path": "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/CADETS_E3",
            "directory_reachable": True,
            "files_observed_maxdepth_2": 9,
            "status": "PASS",
        },
        "a6_checkpoint": {
            "path": "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/ORTHRUS_CHECKPOINTS/CADETS_E3.pkl",
            "file_reachable": True,
            "expected_sha256": checkpoint_sha,
            "target_side_sha256": checkpoint_sha,
            "identity_match": True,
            "deserialized": False,
            "executed": False,
            "status": "PASS",
        },
        "status": "PASS",
    })
    log_path = out / "provisioning_execution_log.jsonl"
    rows = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line]
    rows.append({"sequence": 8, "phase": "A4", "action": "TARGET_SIDE_MOUNT_AND_PINNED_ASSET_PREFLIGHT",
                 "mutation": False, "network": False, "status": "PASS"})
    log_path.write_bytes(b"".join(canonical_bytes(row) for row in rows))
    print("TARGET_MOUNTS=PASS CADETS_FILES=9 CHECKPOINT_SHA=MATCH")

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--freeze-contract", action="store_true")
    parser.add_argument("--record-a0", action="store_true")
    parser.add_argument("--record-install-success", action="store_true")
    parser.add_argument("--record-target-identity", action="store_true")
    parser.add_argument("--record-target-mounts", action="store_true")
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    if args.freeze_contract:
        freeze(repo, out)
    elif args.record_a0:
        record_a0(repo, out)
    elif args.record_install_success:
        record_install_success(out)
    elif args.record_target_identity:
        record_target_identity(out)
    elif args.record_target_mounts:
        record_target_mounts(out)
    else:
        raise SystemExit("--freeze-contract or --record-a0 required")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

