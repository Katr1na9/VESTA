from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ne2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-v0.1"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_v0.1")


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def freeze_plan(repo: Path) -> None:
    out = repo / RESULT_REL
    plan = {
        "work_order": WORK_ORDER,
        "frozen_before_irreversible_steps": True,
        "target_selection_rule": "ONE_OWNER_PROVISIONED_UBUNTU_22_04_WSL2_NO_FALLBACK",
        "target_distro_name": "Ubuntu-22.04",
        "target_wsl_version": 2,
        "environment_shopping_allowed": False,
        "phases": [
            {"phase": "A0", "purpose": "positive host firmware and Windows-feature preflight", "mutation": False},
            {"phase": "A1", "purpose": "enable Microsoft-Windows-Subsystem-Linux", "command": "dism.exe /Online /Enable-Feature /FeatureName:Microsoft-Windows-Subsystem-Linux /All /NoRestart", "network": False},
            {"phase": "A2", "purpose": "enable VirtualMachinePlatform", "command": "dism.exe /Online /Enable-Feature /FeatureName:VirtualMachinePlatform /All /NoRestart", "network": False},
            {"phase": "A3", "purpose": "install fixed Ubuntu 22.04 WSL2 distro", "command": "wsl.exe --install -d Ubuntu-22.04 --no-launch", "network": True},
            {"phase": "A4", "purpose": "initialize fixed distro and bind repository paths", "network": False},
            {"phase": "A5", "purpose": "apt install Python 3.9, Java 8, PostgreSQL client/server and build prerequisites", "network": True},
            {"phase": "A6", "purpose": "install CUDA 11.7 and pinned Python packages", "network": True},
            {"phase": "B", "purpose": "target-side readiness probes only", "mutation": False},
        ],
        "package_sources": {
            "ubuntu": "Ubuntu 22.04 official apt repositories",
            "python39": "deadsnakes PPA only if Ubuntu official repositories lack Python 3.9",
            "cuda117": "NVIDIA CUDA Ubuntu 22.04 repository",
            "pytorch1131": "https://download.pytorch.org/whl/cu117",
            "torch_geometric253": "PyPI plus matching PyG wheel index if required",
            "gensim431": "PyPI",
        },
        "required_versions": {"os": "Ubuntu 22.04", "python": "3.9", "java": "8", "postgresql": "reachable server + client", "cuda": "11.7", "pytorch": "1.13.1", "torch_geometric": "2.5.3", "gensim": "4.3.1"},
        "target_paths": {
            "orthrus": "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
            "cadets_e3": "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/CADETS_E3",
            "checkpoint": "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/ORTHRUS_CHECKPOINTS/CADETS_E3.pkl",
        },
        "stop_rules": ["firmware virtualization disabled => BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED", "reboot required before target can instantiate => stop and record", "any hard requirement fail/not-probeable => SUCCESS-B", "never run ORTHRUS CADETS_E3 reconstruction"],
        "runtime_authorized": False,
    }
    write(out / "provisioning_plan.json", plan)
    write(out / "provisioning_plan_freeze_attestation.json", {
        "plan_sha256": __import__("hashlib").sha256(canonical_bytes(plan)).hexdigest(),
        "results_observed_before_freeze": False,
        "irreversible_steps_executed_before_freeze": 0,
        "status": "FROZEN",
    })
    (out / "provisioning_execution_log.jsonl").write_bytes(canonical_bytes({
        "sequence": 1, "phase": "PLAN", "command_class": "FREEZE_PLAN", "network": False,
        "mutation": False, "status": "PASS", "detail": "Provisioning plan frozen before host mutation."
    }))
    print("NE2_PROVISIONING_PLAN_FROZEN")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--freeze-plan", action="store_true")
    args = parser.parse_args()
    if args.freeze_plan:
        freeze_plan(args.repo.resolve())
        return 0
    raise SystemExit("--freeze-plan required")


if __name__ == "__main__":
    raise SystemExit(main())
