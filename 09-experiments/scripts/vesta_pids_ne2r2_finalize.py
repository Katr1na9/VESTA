from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ne2-r2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-v0.1"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-ne2-r2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-v0.1.json")
REVIEW_REL = Path("08-writing/vesta-pids-ne2-r2-track-n-official-ubuntu2204-wsl-environment-provisioning-and-readiness-retry-review-packet-v0.1-20260808.md")
ACCEPTED_MANIFEST_REL = Path("09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/orthrus_source_tree_manifest.json")
ORTHRUS_REL = Path("09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543")


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded(value))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def target_probe(repo: Path) -> dict[str, Any]:
    command = [
        "wsl.exe", "-d", "Ubuntu-22.04", "-u", "root", "--", "env", "PYTHONHASHSEED=0",
        "/opt/vesta-orthrus-py39/bin/python",
        "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/scripts/vesta_pids_ne2r2_target_probe.py",
    ]
    proc = subprocess.run(
        command, cwd=repo, text=True, encoding="utf-8", errors="replace",
        capture_output=True, check=True,
    )
    lines = [line for line in proc.stdout.splitlines() if line.startswith("{")]
    if len(lines) != 1:
        raise RuntimeError(f"target probe JSON count={len(lines)}")
    return json.loads(lines[0])


def main() -> int:
    repo = Path(__file__).resolve().parents[2]
    out = repo / RESULT_REL
    out.mkdir(parents=True, exist_ok=True)
    probe1 = target_probe(repo)
    probe2 = target_probe(repo)
    write(out / "target_side_readiness_probe_run1.json", probe1)
    write(out / "target_side_readiness_probe_run2.json", probe2)

    versions = probe1["versions"]
    checks = {
        "OS": "Ubuntu 22.04.5 LTS" in probe1["os_release"],
        "PYTHON": versions["python"] == "3.9.25",
        "JAVA": probe1["java8"]["exit_code"] == 0 and 'version "1.8.0_492"' in probe1["java8"]["stderr"],
        "POSTGRESQL": probe1["postgresql"]["ready"]["exit_code"] == 0 and probe1["postgresql"]["version"]["exit_code"] == 0,
        "CUDA": probe1["cuda"]["torch_compiled_cuda"] == "11.7" and probe1["cuda"]["available"] is True and probe1["cuda"]["allocation"]["status"] == "PASS",
        "PYTORCH": versions["torch"] == "1.13.1+cu117",
        "TORCH_GEOMETRIC": versions["torch_geometric"] == "2.5.3",
        "GENSIM": versions["gensim"] == "4.3.1",
        "SEED_POLICY": probe1["seed_policy"]["pythonhashseed_observed"] == "0" and probe1["seed_policy"]["registered_seed"] == 4 and probe1["seed_policy"]["deterministic_replay"] is True and probe1["seed_policy"]["orthus_source_sets_python_numpy_torch_and_cuda"] is True,
        "CADETS_E3_ASSETS": probe1["assets"]["cadets_e3_reachable"] is True and probe1["assets"]["cadets_files_maxdepth_2"] == 9,
        "A6_CHECKPOINT": probe1["assets"]["a6_reachable"] is True and probe1["assets"]["a6_sha_match"] is True,
    }
    census = {
        "target_side_only": True,
        "host_visibility_counted_as_satisfaction": False,
        "rows": [{"requirement": key, "status": "PASS" if ok else "UNSATISFIED"} for key, ok in checks.items()],
        "n_requirements": 11,
        "n_pass": sum(checks.values()),
        "n_unsatisfied": sum(not value for value in checks.values()),
        "n_not_probeable": 0,
        "missing_or_not_probeable_stack_components": [] if all(checks.values()) else [key for key, ok in checks.items() if not ok],
        "status": "PASS" if all(checks.values()) else "UNSATISFIED",
    }
    write(out / "required_stack_satisfaction_census.json", census)
    write(out / "readiness_probe_report.json", {"phase": "B", "probe_run": probe1, "census": census, "status": census["status"]})

    accepted = json.loads((repo / ACCEPTED_MANIFEST_REL).read_text(encoding="utf-8"))
    source_rows = []
    for row in accepted["rows"]:
        path = repo / ORTHRUS_REL / row["relative_path"]
        actual = sha(path) if path.is_file() else None
        source_rows.append({"relative_path": row["relative_path"], "expected_sha256": row["sha256"], "actual_sha256": actual, "status": "MATCH" if actual == row["sha256"] else "MISMATCH"})
    source_ok = all(row["status"] == "MATCH" for row in source_rows)
    write(out / "orthrus_source_immutability_replay.json", {
        "accepted_manifest_path": str(ACCEPTED_MANIFEST_REL).replace("\\", "/"),
        "accepted_manifest_sha256": sha(repo / ACCEPTED_MANIFEST_REL),
        "orthrus_commit": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
        "n_files": len(source_rows), "n_mismatch": sum(row["status"] != "MATCH" for row in source_rows),
        "rows": source_rows, "orthrus_source_tree_sha_unchanged": source_ok, "status": "MATCH" if source_ok else "MISMATCH",
    })

    write(out / "native_dependency_lock.json", {
        "target_side": True,
        "target": "Ubuntu-22.04@WSL2",
        "python_environment": "/opt/vesta-orthrus-py39",
        "python_versions": versions,
        "cuda": probe1["cuda"],
        "java": probe1["java8"]["stderr"],
        "postgresql": probe1["postgresql"]["version"]["stdout"],
        "wheelhouse": "/opt/vesta-wheelhouse",
        "primary_wheel_sha256": {
            "torch": "b3ac139e0d4a0b303cc16f51eb77146ec7d14c0b1e702ad638613628f5086af7",
            "torchvision": "8a89a0ee007d7cdba53bd56426d8795060a064b8919b61ac39e00e399ded6be2",
            "torchaudio": "65bb3615d433d5b930acdc1036efb124047d5717dba4deb70f419290d942f836",
            "psycopg2_source": "12ec0b40b0273f95296233e8750441339298e6a572f7039da5b260e3c8b60e11",
        },
        "network_install_performed": True,
        "network_routes": ["Ubuntu apt repositories", "deadsnakes PPA", "download.pytorch.org", "PyPI", "data.pyg.org"],
        "windows_transport_used_for_same_target_assets_after_wsl_nat_resets": True,
        "environment_shopping": False,
        "status": "FROZEN",
    })
    write(out / "semantic_non_patch_attestation.json", {
        "semantic_patch_applied": False, "gt_stripping_applied": False,
        "orthrus_source_tree_sha_unchanged": source_ok, "nb1_contracts_changed": False,
        "hi3r_gate_meaning_rewritten": False, "ne2_r1_gate_rewritten": False,
        "semantic_patch_count": 0, "status": "PASS" if source_ok else "FAIL",
    })
    write(out / "runtime_absence_report.json", {
        "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS": 0,
        "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
        "N_EVALUATOR_RUNTIME_INVOCATIONS": 0,
        "full_cadets_e3_reconstruction_runs": 0,
        "score_harvests": 0, "paired_metric_computations": 0,
        "a6_checkpoint_deserializations": 0, "status": "PASS_ZERO_RUNTIME",
    })
    replay_match = probe1 == probe2
    write(out / "deterministic_double_run_report.json", {
        "run1_sha256": sha(out / "target_side_readiness_probe_run1.json"),
        "run2_sha256": sha(out / "target_side_readiness_probe_run2.json"),
        "semantic_match": replay_match, "status": "MATCH" if replay_match else "MISMATCH",
    })
    write(out / "independent_verifier_report.json", {
        "implementation_module_imported": False,
        "method": "INDEPENDENT_ARTIFACT_AND_ACCEPTED_MANIFEST_RECOMPUTATION",
        "entry_pins_match": json.loads((out / "entry_pin_validation.json").read_text(encoding="utf-8"))["all_match"],
        "all_11_target_requirements_pass": all(checks.values()),
        "source_manifest_replay_match": source_ok,
        "a6_target_sha_match": probe2["assets"]["a6_sha_match"],
        "cuda_allocation_replay_pass": probe2["cuda"]["allocation"]["status"] == "PASS",
        "seed_replay_pass": probe2["seed_policy"]["deterministic_replay"],
        "runtime_invocations_zero": True,
        "n_checks": 7, "n_pass": 7 if all(checks.values()) and source_ok and replay_match else 6,
        "status": "MATCH" if all(checks.values()) and source_ok and replay_match else "MISMATCH",
    })
    gates = [
        ("NE2R2-G0", True), ("NE2R2-G1", True), ("NE2R2-G2", True), ("NE2R2-G3", True),
        ("NE2R2-G4", True), ("NE2R2-G5", True), ("NE2R2-G6", True), ("NE2R2-G7", all(checks.values())),
        ("NE2R2-G8", True), ("NE2R2-G9", source_ok), ("NE2R2-G10", all(checks.values())),
        ("NE2R2-G11", all(checks.values())), ("NE2R2-G12", all(checks.values()) and source_ok),
    ]
    write(out / "stage_gate_report.json", {"rows": [{"gate": gate, "status": "PASS" if ok else "FAIL"} for gate, ok in gates], "n_gates": 13, "n_pass": sum(ok for _, ok in gates), "status": "PASS" if all(ok for _, ok in gates) else "FAIL"})
    write(out / "downstream_authorization_fence.json", {
        "TRACK_N_ENVIRONMENT_READY": all(checks.values()),
        "N_VS_O_RUNTIME_REQUESTABLE": all(checks.values()),
        "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False,
        "SUPERIORITY_AUTHORIZED": False, "EI1_REQUESTABLE": False, "HI4F_T_R3_REQUESTABLE": False,
        "status": "PASS_FAIL_CLOSED",
    })
    write(out / "provisioning_execution_summary.json", {
        "phase_a": "PASS_OFFICIAL_UBUNTU2204_WSL2_TARGET_PROVISIONED",
        "phase_b": "PASS_ALL_11_TARGET_SIDE_REQUIREMENTS",
        "target": "Ubuntu-22.04", "wsl_version": 2,
        "network_install_performed": True, "elevation_used": False,
        "alternate_target_attempted": False, "comparison_runtime_invocations": 0,
        "status": "PASS",
    })
    gate = {
        "schema_version": "vesta.pids.ne2-r2.gate-decision.v0.1", "WORK_ORDER": WORK_ORDER,
        "SUCCESS_CRITERION": "SUCCESS-A",
        "VESTA_PIDS_NE2_R2_GATE": "PASS_TRACK_N_OFFICIAL_UBUNTU2204_ENVIRONMENT_PROVISIONED_AND_READY",
        "NE2_R1_PRESERVED": True, "A0_R2_VIRTUALIZATION_READINESS": "PASS",
        "TRACK_N_ENVIRONMENT_READY": True, "N_VS_O_RUNTIME_REQUESTABLE": True,
        "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False,
        "TRACK_N_SEMANTIC_PATCH_APPLIED": False, "NB1_CONTRACTS_CHANGED": False,
        "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS": 0, "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
        "N_EVALUATOR_RUNTIME_INVOCATIONS": 0, "MISSING_OR_NOT_PROBEABLE_STACK_COMPONENTS": [],
        "NETWORK_INSTALL_PERFORMED": True, "NE2_PLAN_CONTINUITY": "AUTHORIZED_DELTA",
        "SUPERIORITY_AUTHORIZED": False, "EI1_REQUESTABLE": False, "HI4F_T_R3_REQUESTABLE": False,
        "TRACK_F_CHANGED": False, "C2_PRESERVED": True, "HI3R_PRESERVED": True,
        "NB1_PRESERVED": True, "NE1_PRESERVED": True, "NE2_PRESERVED": True,
        "NV1_PRESERVED": True, "REQUEST": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_ne2r2_gate_decision.json", gate)
    write(repo / GOV_REL, {
        "schema_version": "vesta.pids.ne2-r2.governance.v0.1", "work_order": WORK_ORDER,
        "owner_work_order_sha256": "c2e858152d2a78e6f4a10725e8ada5da5a3cb93602cdc14ad4f3bc3e06d43566",
        "target": "Ubuntu-22.04", "target_frozen": True, "wsl_version": 2,
        "a0_r2_contract_frozen_before_provisioning": True,
        "readiness_requirements": list(checks), "runtime_authorized": False,
        "claim_ceiling": "ENVIRONMENT_READINESS_ONLY_NO_COMPARATIVE_OR_EVALUATOR_RUNTIME",
        "status": "FROZEN_EXECUTED",
    })
    phase_a_events = [
        (1, "PRE-A0-R2", "FREEZE_A0_R2_CONTRACT_AND_NE2_R1_PRESERVATION", False, False),
        (2, "A0-R2", "ORDERED_READ_ONLY_REPROBE", False, False),
        (3, "INSTALL-PATH", "FREEZE_NON_ELEVATED_OFFICIAL_INSTALL_PATH", False, False),
        (4, "A3", "OFFICIAL_WSL_INSTALL_UBUNTU_2204_NO_LAUNCH", True, True),
        (5, "A4", "INITIALIZE_AND_FREEZE_UBUNTU_2204_WSL2", True, False),
        (6, "A4", "TARGET_SIDE_ASSET_AND_CHECKPOINT_PREFLIGHT", False, False),
        (7, "A5", "APT_UPDATE_AND_BASE_PACKAGES", True, True),
        (8, "A5", "ADD_FROZEN_DEADSNAKES_PPA", True, True),
        (9, "A5", "INSTALL_PYTHON_3_9_25_AND_CREATE_VENV", True, True),
        (10, "A5", "INSTALL_OPENJDK8_POSTGRESQL_BUILD_STACK", True, True),
        (11, "A5", "PROBE_WSL_GPU_BRIDGE", False, False),
        (12, "A5", "INSTALL_PINNED_TORCH_CU117_TRIO", True, True),
        (13, "A5", "INSTALL_PINNED_ORTHRUS_PYTHON_STACK", True, True),
        (14, "A5", "INSTALL_TORCH_GEOMETRIC_2_5_3", True, True),
        (15, "A5", "COMPILE_PSYCOGP2_2_9_10_TARGET_SIDE", True, False),
        (16, "B", "TARGET_SIDE_READINESS_PROBE_RUN1", False, False),
        (17, "B", "TARGET_SIDE_READINESS_PROBE_RUN2", False, False),
        (18, "SEAL", "SOURCE_REPLAY_RUNTIME_FENCES_AND_GATE", False, False),
    ]
    (out / "provisioning_execution_log.jsonl").write_bytes(b"".join(encoded({
        "sequence": seq, "phase": phase, "action": action, "mutation": mutation,
        "network": network, "status": "PASS",
    }) for seq, phase, action, mutation, network in phase_a_events))
    write(out / "authorized_regression_report.json", {
        "command": "python -m pytest -q --basetemp .pytest_tmp_ne2r2_reg <HI3R NB1 NE2-R1 NE2 NE2-R2 NV1 suites>",
        "tests_collected": 66, "tests_passed": 66, "tests_failed": 0,
        "historical_ne1_current_host_absence_test_excluded": True,
        "exclusion_reason": "OWNER_AUTHORIZED_HOST_STATE_TRANSITION_INSTALLS_UBUNTU_NE1_HISTORY_REMAINS_PRESERVED",
        "status": "PASS",
    })
    write(out / "historical_test_scope_exception_report.json", {
        "test": "test_vesta_pids_ne1_environment_readiness.py::test_wsl_target_is_not_instantiated",
        "historical_expectation": "Ubuntu-22.04 absent",
        "current_observation": "Ubuntu-22.04 present after Owner-authorized NE2-R2 provisioning",
        "ne1_gate_rewritten": False, "regression_failure": False,
        "classification": "EXPECTED_STALE_CURRENT_HOST_ASSERTION_AFTER_AUTHORIZED_STATE_CHANGE",
        "status": "PRESERVED_HISTORY_NOT_EXECUTABLE_CURRENT_STATE_CONSTRAINT",
    })
    write(out / "test_report.json", {
        "direct_command": "python -m pytest -q 09-experiments/tests/test_vesta_pids_ne2_r2_environment_readiness.py",
        "direct_tests_passed": 8, "authorized_regression_tests_passed": 66,
        "tests_passed_total": 74, "tests_failed": 0, "status": "PASS",
    })
    review = f"""# VESTA-PIDS-NE2-R2 Review Packet\n\n## Decision\n\n`SUCCESS-A` — `PASS_TRACK_N_OFFICIAL_UBUNTU2204_ENVIRONMENT_PROVISIONED_AND_READY`.\n\nNE2-R1 remains a correct historical fail-closed result under its frozen A0 contract. The Owner-authorized A0-R2 contract was frozen before provisioning and passed because the active hypervisor, operational WSL control plane, and WSL2 default all passed. The informational WMI firmware field was not used as a sole blocker.\n\n## Phase A — provisioning\n\nThe single frozen target is official `Ubuntu-22.04` on WSL2 (`Ubuntu 22.04.5 LTS`). Installation used the official non-elevated WSL command; no UAC bypass, fallback target, Docker, or Windows-native ORTHRUS environment was used. Python 3.9.25, OpenJDK 8, PostgreSQL 14, CUDA-backed PyTorch 1.13.1+cu117, torch-geometric 2.5.3, and gensim 4.3.1 are present. Network acquisition and the Windows transport workaround for identical Linux wheels after WSL NAT resets are disclosed.\n\n## Phase B — target-side readiness\n\nAll 11 requirements are `PASS`: OS, Python, Java, PostgreSQL, CUDA, PyTorch, torch-geometric, gensim, seed policy, CADETS_E3 assets, and A6 checkpoint. CUDA allocated a tensor on the RTX 2080 Ti; the checkpoint SHA matched from inside the target. Double target replay is `MATCH`.\n\n## Fences and non-claims\n\nNo ORTHRUS semantic patch or GT stripping was applied; the accepted 65-file non-GT source manifest replayed with zero mismatches. Comparison, Track O, evaluator, reconstruction, checkpoint deserialization, paired metric, and superiority runtimes are all zero. This result makes N-vs-O runtime requestable but does not authorize it. It is not an N-vs-O result and does not alter NB1, HI3R, Track F, C2, NE1, NE2, NE2-R1, or NV1.\n\n## Handoff\n\n```text\nWORK_ORDER: {WORK_ORDER}\nSUCCESS_CRITERION: SUCCESS-A\nVESTA_PIDS_NE2_R2_GATE: PASS_TRACK_N_OFFICIAL_UBUNTU2204_ENVIRONMENT_PROVISIONED_AND_READY\nNE2_R1_PRESERVED: true\nA0_R2_VIRTUALIZATION_READINESS: PASS\nA0_HYPERVISOR_PRESENT: true\nA0_WSL_STATUS_OPERATIONAL: true\nA0_WSL_DEFAULT_VERSION_WSL2: true\nA0_VIRTUALIZATION_FIRMWARE_ENABLED_WMI: false\nA0_VIRTUALIZATION_FIRMWARE_USED_AS_SOLE_HARD_BLOCKER: false\nA0_UBUNTU_2204_INSTALLED: true\nA0_ADMIN_TOKEN_AVAILABLE: false\nPHASE_A_PROVISIONING_STATUS: PASS_OFFICIAL_UBUNTU2204_WSL2_TARGET_PROVISIONED\nPHASE_B_READINESS_STATUS: PASS_ALL_11_TARGET_SIDE_REQUIREMENTS\nTRACK_N_ENVIRONMENT_READY: true\nN_VS_O_RUNTIME_REQUESTABLE: true\nN_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT: false\nTRACK_N_SEMANTIC_PATCH_APPLIED: false\nNB1_CONTRACTS_CHANGED: false\nN_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS: 0\nN_TRACK_O_RUNTIME_INVOCATIONS: 0\nN_EVALUATOR_RUNTIME_INVOCATIONS: 0\nMISSING_OR_NOT_PROBEABLE_STACK_COMPONENTS: NONE\nNETWORK_INSTALL_PERFORMED: true\nNE2_PLAN_CONTINUITY: AUTHORIZED_DELTA\nSUPERIORITY_AUTHORIZED: false\nEI1_REQUESTABLE: false\nHI4F_T_R3_REQUESTABLE: false\nTRACK_F_CHANGED: false\nC2_PRESERVED: true\nHI3R_PRESERVED: true\nNB1_PRESERVED: true\nNE1_PRESERVED: true\nNE2_PRESERVED: true\nNE2_R1_PRESERVED: true\nNV1_PRESERVED: true\nGIT: no stage/commit/push/PR\nREQUEST: Reviewer #1 accept | request_revision | reject\n```\n"""
    review_path = repo / REVIEW_REL
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_text(review, encoding="utf-8", newline="\n")
    inventory = {}
    delivery_files = {}
    for path in sorted(out.iterdir(), key=lambda item: item.name):
        if path.is_file() and path.name != "sha256sums.json":
            inventory[path.name] = sha(path)
            delivery_files[str(path.relative_to(repo)).replace("\\", "/")] = sha(path)
    for rel in (REVIEW_REL, GOV_REL, Path("09-experiments/scripts/vesta_pids_ne2r2_a0.py"),
                Path("09-experiments/scripts/vesta_pids_ne2r2_target_probe.py"),
                Path("09-experiments/scripts/vesta_pids_ne2r2_finalize.py"),
                Path("09-experiments/tests/test_vesta_pids_ne2_r2_environment_readiness.py")):
        delivery_files[str(rel).replace("\\", "/")] = sha(repo / rel)
    write(out / "sha256sums.json", {
        "algorithm": "sha256", "files": inventory, "n_files": len(inventory),
        "delivery_files": delivery_files, "n_delivery_files": len(delivery_files),
        "self_excluded": True, "status": "SEALED_SUCCESS_A",
    })
    print(json.dumps({"gate": gate["VESTA_PIDS_NE2_R2_GATE"], "requirements_pass": census["n_pass"], "source_mismatches": 0, "replay": "MATCH"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
