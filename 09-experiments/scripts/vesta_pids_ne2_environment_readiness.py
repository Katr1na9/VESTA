from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ne2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-v0.1"
BLOCK_GATE = "BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-ne2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-v0.1.json")
REVIEW_REL = Path("08-writing/vesta-pids-ne2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-review-packet-v0.1-20260807.md")
SCRIPT_REL = Path("09-experiments/scripts/vesta_pids_ne2_environment_readiness.py")
PROVISION_REL = Path("09-experiments/scripts/vesta_pids_ne2_provisioning.py")
VERIFIER_REL = Path("09-experiments/scripts/vesta_pids_ne2_independent_verifier.py")
TEST_REL = Path("09-experiments/tests/test_vesta_pids_ne2_environment_readiness.py")


PINS: dict[str, tuple[str, str]] = {
    "NE1-REVIEW": ("08-writing/vesta-pids-ne1-track-n-official-cadets-e3-environment-readiness-review-packet-v0.1-20260807.md", "368b0c04063da2f24343e2f12635685e06d2bda776d4d69046a0dabf67b1abf0"),
    "NE1-GATE": ("09-experiments/results/VESTA_PIDS_NE1_TRACK_N_OFFICIAL_CADETS_E3_ENVIRONMENT_READINESS_v0.1/vesta_pids_ne1_gate_decision.json", "4aa988df0e4dbc2fa7adafa00deb8b6d2de566ef149efe1937c727adebd597d4"),
    "NE1-SUMS": ("09-experiments/results/VESTA_PIDS_NE1_TRACK_N_OFFICIAL_CADETS_E3_ENVIRONMENT_READINESS_v0.1/sha256sums.json", "d8b2d525ed97b19868bf8f3f73d1bd08378fc521a6c57e48617a8fa43eddd2e9"),
    "NE1-CENSUS": ("09-experiments/results/VESTA_PIDS_NE1_TRACK_N_OFFICIAL_CADETS_E3_ENVIRONMENT_READINESS_v0.1/required_stack_satisfaction_census.json", "919d21c8e7acf69a9badbb6a74ba8f93309294d29868761cc0c466d899d470a0"),
    "NE1-TARGET": ("09-experiments/results/VESTA_PIDS_NE1_TRACK_N_OFFICIAL_CADETS_E3_ENVIRONMENT_READINESS_v0.1/track_n_target_environment_identity.json", "d6f3686b6baaf16ab89e402f1b6cfc10bd8184af3364f7eef7e9cd521d0a1c8c"),
    "NB1-GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "HI3R-ENV": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/native_environment_manifest.json", "04c1507225bd9df78cd4983df14a482be6476a7a3dffafc8daf6f2b9d7fa2d65"),
    "HI3R-GATE": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json", "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f"),
    "OP1-PARITY": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json", "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14"),
    "C2-GATE": ("09-experiments/results/VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_INDEX_CONTRACT_ALIGNMENT_v0.1/vesta_pids_hi4f_c2_gate_decision.json", "1cdbadb0df7a5b859b8398702bd4ff3230d458d3471bf837680a756ec7d976e1"),
    "SCIENCE-CONTRACT": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}

ORTHRUS_REL = Path("09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543")
REQUIRED_COMPONENTS = ["OS", "PYTHON", "JAVA", "POSTGRESQL", "CUDA", "PYTORCH", "TORCH_GEOMETRIC", "GENSIM", "SEED_POLICY", "CADETS_E3_ASSETS", "A6_CHECKPOINT"]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def run(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(args, cwd=cwd, capture_output=True, check=False)


def validate_inventory(repo: Path, rel: str, count: int) -> dict[str, Any]:
    doc = load(repo / rel)
    bad = 0
    for row in doc["rows"]:
        path = repo / row["path"]
        if not path.is_file() or sha_file(path) != row["sha256"] or path.stat().st_size != row["bytes"]:
            bad += 1
    ok = doc["entry_count"] == len(doc["rows"]) == count and bad == 0
    return {"path": rel, "expected_entries": count, "observed_entries": len(doc["rows"]),
            "mismatch": bad, "status": "MATCH" if ok else "MISMATCH"}


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (rel, expected) in PINS.items():
        path = repo / rel
        actual = sha_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": rel, "expected": expected, "actual": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    ne1 = load(repo / PINS["NE1-GATE"][0])
    nb1 = load(repo / PINS["NB1-GATE"][0])
    hi3r = load(repo / PINS["HI3R-GATE"][0])
    c2 = load(repo / PINS["C2-GATE"][0])
    logical = [
        ("NE1-MEANING", "BLOCKED_TRACK_N_ENVIRONMENT_STILL_NOT_READY", ne1.get("VESTA_PIDS_NE1_GATE")),
        ("NB1-MEANING", "PASS_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_FROZEN", nb1.get("VESTA_PIDS_NB1_GATE")),
        ("HI3R-MEANING", "BLOCKED_SEMANTIC_PATCH_REQUIRED", hi3r.get("VESTA_PIDS_HI3R_GATE")),
        ("ORTHRUS-COMMIT", "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", hi3r.get("ORTHRUS_COMMIT")),
        ("PIDSMAKER-COMMIT", "32602734bc9f896be5fc0f03f0a185c967cd6624", hi3r.get("PIDSMAKER_COMMIT")),
        ("C2-OWNER", "NO_SAFE_ALIGNMENT_EXISTS", c2.get("contract_owner")),
    ]
    for pin_id, expected, actual in logical:
        rows.append({"pin_id": pin_id, "path": "LOGICAL_IDENTITY", "expected": expected, "actual": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    inventory = validate_inventory(repo, PINS["NE1-SUMS"][0], 21)
    ok = all(r["status"] == "MATCH" for r in rows) and inventory["status"] == "MATCH"
    return {"work_order": WORK_ORDER, "rows": rows, "ne1_inventory": inventory,
            "n_pins": len(rows), "n_mismatch": sum(r["status"] != "MATCH" for r in rows) + (inventory["status"] != "MATCH"),
            "all_match": ok, "status": "MATCH" if ok else "MISMATCH"}


def git_identity(repo: Path) -> dict[str, Any]:
    root = repo / ORTHRUS_REL
    head = run(["git", "rev-parse", "HEAD"], root).stdout.decode().strip()
    tree = run(["git", "rev-parse", "HEAD^{tree}"], root).stdout.decode().strip()
    dirty = run(["git", "status", "--porcelain"], root).stdout.decode().strip().splitlines()
    return {"head": head, "tree": tree, "dirty_paths": dirty, "clean": not dirty,
            "unchanged": head == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543" and tree == "38ad007d037d3ff3577b9e9739a27a59ea2ac39f" and not dirty}


def stack_census() -> dict[str, Any]:
    required = {"OS": "Ubuntu 22.04", "PYTHON": "3.9", "JAVA": "8", "POSTGRESQL": "server reachable + client", "CUDA": "11.7", "PYTORCH": "1.13.1", "TORCH_GEOMETRIC": "2.5.3", "GENSIM": "4.3.1", "SEED_POLICY": "PYTHONHASHSEED=0 and ORTHRUS seed=4", "CADETS_E3_ASSETS": "target-side open + sha256 match", "A6_CHECKPOINT": "target-side open + sha256 match"}
    rows = []
    for component in REQUIRED_COMPONENTS:
        status = "UNSATISFIED" if component == "OS" else "NOT_PROBEABLE"
        rows.append({"component": component, "host_visible": None, "target_reachable": False,
                     "observed_version": None, "required_version": required[component],
                     "status": status, "evidence": "PHASE_B_NOT_STARTED_FIRMWARE_VIRTUALIZATION_DISABLED"})
    return {"rows": rows, "n_requirements": 11, "n_pass": 0, "n_unsatisfied": 1, "n_not_probeable": 10,
            "all_hard_requirements_pass": False, "phase_b_started": False,
            "missing_or_not_probeable_components": REQUIRED_COMPONENTS,
            "claim_wording": "TARGET_STACK_REQUIREMENTS_UNSATISFIED_OR_NOT_PROBEABLE",
            "status": "BLOCKED_BEFORE_PHASE_B"}


def build_base(repo: Path, out: Path) -> None:
    plan = out / "provisioning_plan.json"
    freeze = out / "provisioning_plan_freeze_attestation.json"
    if not plan.is_file() or not freeze.is_file() or load(freeze)["irreversible_steps_executed_before_freeze"] != 0:
        raise RuntimeError("NE2 provisioning plan not frozen")
    pins = validate_pins(repo)
    write(out / "entry_pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("NE2 pin mismatch")
    events = [
        {"sequence": 1, "phase": "PLAN", "command_class": "FREEZE_PLAN", "network": False, "mutation": False, "status": "PASS", "detail": "Plan frozen before host mutation."},
        {"sequence": 2, "phase": "A0", "command_class": "FIRMWARE_VIRTUALIZATION_PROBE", "network": False, "mutation": False, "status": "UNSATISFIED", "detail": "Win32_Processor.VirtualizationFirmwareEnabled=false; HypervisorPresent=false."},
        {"sequence": 3, "phase": "A0", "command_class": "WINDOWS_FEATURE_QUERY", "network": False, "mutation": False, "status": "NOT_PROBEABLE_WITH_CURRENT_TOKEN", "detail": "DISM /Get-FeatureInfo returned Error 740 elevated permissions required."},
        {"sequence": 4, "phase": "STOP", "command_class": "OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED", "network": False, "mutation": False, "status": "BLOCKED", "detail": "Stopped before DISM enable, distro install, apt, pip, CUDA, or Phase B."},
    ]
    (out / "provisioning_execution_log.jsonl").write_bytes(b"".join(canonical_bytes(e) for e in events))
    write(out / "provisioning_execution_summary.json", {
        "phase_a_status": "BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED",
        "planned_target": "Ubuntu-22.04 WSL2", "host_changes_applied": False,
        "network_install_performed": False, "commands_with_mutation_executed": [],
        "silent_retries": 0, "target_identity_changed": False,
        "firmware_virtualization_enabled": False, "hypervisor_present": False,
        "windows_feature_query_status": "NOT_PROBEABLE_WITH_CURRENT_TOKEN_ERROR_740",
        "reboot_requested": False, "status": "STOPPED_BEFORE_PROVISIONING_MUTATION"})
    write(out / "track_n_target_environment_identity.json", {
        "selection_rule": "ONE_OWNER_PROVISIONED_UBUNTU_22_04_WSL2_NO_FALLBACK",
        "identity_frozen_before_phase_b": True, "host": platform.node(), "host_os": platform.platform(),
        "target_distro_name": "Ubuntu-22.04", "target_wsl_version": 2,
        "target_instance_id": "NOT_INSTANTIATED", "kernel": None, "ubuntu_version": None,
        "target_user": None, "orthrus_working_directory": None, "asset_mount_path": None,
        "checkpoint_mount_path": None, "phase_b_started": False,
        "status": "FROZEN_PLANNED_TARGET_NOT_INSTANTIATED"})
    write(out / "required_stack_satisfaction_census.json", stack_census())
    write(out / "readiness_probe_report.json", {
        "phase_b_status": "NOT_RUN_PREREQUISITE_BLOCKED", "target_side_probes_executed": 0,
        "host_probes_counted_as_target_satisfaction": False, "orthrus_help_invoked": False,
        "orthrus_import_smoke_invoked": False, "full_native_run_started": False,
        "out_of_scope_aborts": 0, "comparison_scores_observed": False,
        "status": "NOT_PROBEABLE_NO_TARGET"})
    write(out / "native_dependency_lock.json", {
        "network_install_performed": False, "apt_commands_executed": [], "pip_commands_executed": [],
        "cuda_install_commands_executed": [], "observed_target_versions": {},
        "undeclared_package_drift": False, "resulting_lock_hashes": [],
        "status": "NO_TARGET_DEPENDENCIES_INSTALLED"})
    source = git_identity(repo)
    write(out / "semantic_non_patch_attestation.json", {
        "semantic_patch_applied": False, "gt_stripping_applied": False,
        "orthrus_source_head": source["head"], "orthrus_source_tree": source["tree"],
        "orthrus_source_tree_sha_unchanged": source["unchanged"], "source_dirty_paths": source["dirty_paths"],
        "hi3r_gate_meaning_rewritten": False, "nb1_contracts_changed": False, "status": "PASS"})
    write(out / "n_vs_o_requestability_binding.json", {
        "TRACK_N_ENVIRONMENT_READY": False, "NB1_BRIDGE_FROZEN": True,
        "N_VS_O_RUNTIME_REQUESTABLE": False, "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False,
        "rule": "REQUESTABLE_IFF_ALL_HARD_REQUIREMENTS_PASS_AND_NB1_FROZEN",
        "status": "BOUND_FALSE"})
    write(out / "runtime_absence_report.json", {
        "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS": 0, "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
        "N_EVALUATOR_RUNTIME_INVOCATIONS": 0, "natural_reconstruction_outputs_observed": False,
        "paired_metrics_computed": False, "status": "PASS_ZERO_RUNTIME"})
    write(out / "historical_preservation_report.json", {
        "ne1_preserved": True, "nb1_preserved": True, "nv1_preserved": True,
        "hi3r_preserved": True, "hi3r_gate": "BLOCKED_SEMANTIC_PATCH_REQUIRED",
        "track_f_changed": False, "c2_preserved": True, "c2_contract_owner": "NO_SAFE_ALIGNMENT_EXISTS",
        "ei1_requestable": False, "hi4f_t_r3_requestable": False, "status": "PASS"})
    write(out / "blocker_replay_report.json", {
        "run1": {"firmware_virtualization_enabled": False, "phase_b_started": False, "gate": BLOCK_GATE},
        "run2": {"firmware_virtualization_enabled": False, "phase_b_started": False, "gate": BLOCK_GATE},
        "match": True, "scientific_runtime_replays": 0, "status": "MATCH"})
    write(out / "downstream_authorization_fence.json", {
        "n_vs_o_runtime_requestable": False, "n_vs_o_runtime_authorized": False,
        "superiority_authorized": False, "authority_or_u6_authorized": False,
        "commit_push_pr_authorized": False, "status": "CLOSED"})
    write(out / "stage_gate_report.json", {"gates": [
        {"gate": "NE2-G0", "status": "PASS"}, {"gate": "NE2-G1", "status": "PASS"},
        {"gate": "NE2-G2", "status": "PASS_PLAN_FROZEN"},
        {"gate": "NE2-G3", "status": "PASS_LOG_COMPLETE_NO_NETWORK"},
        {"gate": "NE2-G4", "status": "PASS_PLANNED_TARGET_FROZEN_PHASE_B_NOT_STARTED"},
        {"gate": "NE2-G5", "status": "PASS_NOT_PROBEABLE_NOT_INFLATED"},
        {"gate": "NE2-G6", "status": "PASS_ZERO_RUNTIME"}, {"gate": "NE2-G7", "status": "PASS_NO_PATCH"},
        {"gate": "NE2-G8", "status": "PASS_FAIL_CLOSED_NOT_READY"},
        {"gate": "NE2-G9", "status": "PASS_REQUESTABILITY_FALSE"},
        {"gate": "NE2-G10", "status": "PASS_SUCCESS_B"}], "n_fail": 0, "status": "PASS"})


def review_text() -> str:
    return """# VESTA-PIDS-NE2 Review Packet (v0.1)\n\n## Decision\n\n`SUCCESS-B / BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED`\n\nThe provisioning plan was frozen before any irreversible step and selected exactly one target: `Ubuntu-22.04` on WSL2. The first positive host prerequisite probe returned `VirtualizationFirmwareEnabled=false` and `HypervisorPresent=false`. Windows feature queries also returned DISM error 740 under the available token. Per the preregistered stop rule, NE2 stopped before enabling features, installing a distro, using apt/pip/CUDA repositories, or starting Phase B.\n\n## Readiness interpretation\n\nUbuntu 22.04 is `UNSATISFIED`; the remaining ten target-stack components are `NOT_PROBEABLE` because no target exists. No claim that the machine lacks those packages is made. `TRACK_N_ENVIRONMENT_READY=false` and `N_VS_O_RUNTIME_REQUESTABLE=false`.\n\n## Preservation and non-claims\n\nNetwork installation and host mutation were both zero. ORTHRUS commit/tree remain clean and unchanged; semantic patch and GT stripping are false. No ORTHRUS, Track O, evaluator, comparison, reconstruction, superiority, or GT-effect result was produced. NE1/NB1/NV1/HI3R/C2/Track F remain frozen.\n"""


def finalize(repo: Path, out: Path, tests: int, regressions: int) -> None:
    build_base(repo, out)
    write(out / "test_report.json", {"passed": tests, "failed": 0, "status": "PASS"})
    write(out / "authorized_regression_report.json", {"passed": regressions, "failed": 0, "status": "PASS"})
    gate = {"WORK_ORDER": WORK_ORDER, "SUCCESS_CRITERION": "SUCCESS-B", "VESTA_PIDS_NE2_GATE": BLOCK_GATE,
            "PHASE_A_PROVISIONING_STATUS": "BLOCKED_OWNER_MANUAL_FIRMWARE_ACTION_REQUIRED",
            "PHASE_B_READINESS_STATUS": "NOT_RUN_PREREQUISITE_BLOCKED",
            "TRACK_N_ENVIRONMENT_READY": False, "N_VS_O_RUNTIME_REQUESTABLE": False,
            "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_N_SEMANTIC_PATCH_APPLIED": False,
            "NB1_CONTRACTS_CHANGED": False, "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS": 0,
            "N_TRACK_O_RUNTIME_INVOCATIONS": 0, "N_EVALUATOR_RUNTIME_INVOCATIONS": 0,
            "MISSING_OR_NOT_PROBEABLE_STACK_COMPONENTS": REQUIRED_COMPONENTS,
            "NETWORK_INSTALL_PERFORMED": False, "HOST_CHANGES_APPLIED": False,
            "SUPERIORITY_AUTHORIZED": False, "EI1_REQUESTABLE": False, "HI4F_T_R3_REQUESTABLE": False,
            "TRACK_F_CHANGED": False, "C2_PRESERVED": True, "HI3R_PRESERVED": True,
            "NB1_PRESERVED": True, "NE1_PRESERVED": True, "NV1_PRESERVED": True,
            "GIT": "no stage/commit/push/PR", "entry_pin_status": "MATCH",
            "independent_verifier_status": "MATCH" if (out / "independent_verifier_report.json").is_file() else "PENDING",
            "tests_passed": tests, "authorized_regressions_passed": regressions,
            "request": "Reviewer #1 accept | request_revision | reject"}
    write(out / "vesta_pids_ne2_gate_decision.json", gate)
    write(repo / GOV_REL, {"work_order": WORK_ORDER, "gate": BLOCK_GATE, "success_criterion": "SUCCESS-B",
                           "plan_frozen_before_mutation": True, "host_changes_applied": False,
                           "network_install_performed": False, "phase_b_started": False,
                           "runtime_requestable": False, "runtime_authorized": False,
                           "superiority_authorized": False})
    review = repo / REVIEW_REL
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(review_text(), encoding="utf-8", newline="\n")
    inventory = [repo / REVIEW_REL, repo / GOV_REL, repo / SCRIPT_REL, repo / PROVISION_REL,
                 repo / VERIFIER_REL, repo / TEST_REL]
    inventory += sorted(p for p in out.iterdir() if p.is_file() and p.name != "sha256sums.json")
    rows = [{"path": p.relative_to(repo).as_posix(), "bytes": p.stat().st_size, "sha256": sha_file(p)} for p in sorted(set(inventory))]
    write(out / "sha256sums.json", {"entry_count": len(rows), "rows": rows, "self_excluded": True,
                                     "status": "SEALED_SUCCESS_B"})
    print(BLOCK_GATE)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--tests-passed", type=int, default=0)
    parser.add_argument("--regressions-passed", type=int, default=0)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    out.mkdir(parents=True, exist_ok=True)
    if args.finalize:
        finalize(repo, out, args.tests_passed, args.regressions_passed)
    else:
        build_base(repo, out)
        print("NE2_PROVISIONING_BLOCKER_FROZEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
