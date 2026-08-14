from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ns2-wsl-platform-stabilization-branch-b-v0.1"
PINS = [
    ("NS1_REVIEW", "08-writing/vesta-pids-ns1-track-n-wsl-platform-termination-and-runtime-stability-diagnosis-review-packet-v0.1-20260811.md", "7be498edbb28bb34b8e6347767cc2c2ebc4e69015ef96ea2f4d919ba32c4e771"),
    ("NS1_GATE", "09-experiments/governance/gate2-vesta-pids-ns1-track-n-wsl-platform-termination-and-runtime-stability-diagnosis-v0.1.json", "892998b69b01382103d8af391a384e5527538f73e85c7ed86d339919ec0b28a4"),
    ("NS1_SUMS", "09-experiments/results/VESTA_PIDS_NS1_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSIS_v0.1/sha256sums.json", "42795464bf6966ed0d441eb1a3bfe48943077ae43dc8c1507d9a798d2297f59e"),
    ("NS1_ATTRIBUTION", "09-experiments/results/VESTA_PIDS_NS1_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSIS_v0.1/termination_attribution_report.json", "732b145277cce7d8d99f60fe9a02ee156464e661ea5dc04531a2d9f50688ed03"),
    ("NS1_BRANCH", "09-experiments/results/VESTA_PIDS_NS1_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSIS_v0.1/next_branch_recommendation.json", "a967bca89d470f19de6bdca729be6097c9792675f826406fcaec10fb905fefff"),
    ("NP2_GATE", "09-experiments/governance/gate2-vesta-pids-np2-track-n-resource-only-survivability-retry-under-reaffirmation-contract-v0.2-v0.1.json", "ff9df5f4d2a4f66f9d9f56f29bbf281dde7e0ab2f4203c62f1ed721cc7d9b74b"),
    ("CONTRACT_V0_2", "09-experiments/results/VESTA_PIDS_NR1_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_RESOURCE_REAFFIRMATION_CONTRACT_v0.1/resource_reaffirmation_contract_v0.2.json", "ed1a5d753712a5f94e5e052c7e1f69f51adb60a85d52b93a76c61c86b0d22969"),
    ("OFFICIAL_COMMAND", "09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1/track_n_arm/official_command.txt", "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"),
]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    args = parser.parse_args()
    rows = []
    for pin_id, rel, expected in PINS:
        path = args.root / rel
        actual = sha256_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": rel, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    write_json(args.result / "entry_pin_validation.json", {
        "work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch, "rows": rows,
        "status": "MATCH" if mismatch == 0 else "MISMATCH",
    })
    if mismatch:
        raise SystemExit("NS2_ENTRY_PIN_MISMATCH")
    ns1_root = args.root / "09-experiments/results/VESTA_PIDS_NS1_TRACK_N_WSL_PLATFORM_TERMINATION_AND_RUNTIME_STABILITY_DIAGNOSIS_v0.1"
    attribution = json.loads((ns1_root / "termination_attribution_report.json").read_text(encoding="utf-8"))
    branch = json.loads((ns1_root / "next_branch_recommendation.json").read_text(encoding="utf-8"))
    gate = json.loads((ns1_root / "vesta_pids_ns1_gate_decision.json").read_text(encoding="utf-8"))
    if attribution.get("termination_attribution_class") != "WSL_VM_HOST_TERMINATION_PROVEN" or branch.get("recommendation") != "B":
        raise SystemExit("NS2_BRANCH_B_AUTHORITY_MISMATCH")
    frozen_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    docs = {
        "ns1_consumption_attestation.json": {
            "work_order": WORK_ORDER,
            "ns1_success_a_consumed": gate.get("success_criterion") == "SUCCESS-A",
            "ns1_attribution_consumed": attribution.get("termination_attribution_class"),
            "ns1_unique_root_cause_established": False,
            "ns1_next_branch_consumed": branch.get("recommendation"),
            "branch_b_remedies_previously_applied": False,
            "np2_reclassified_as_oom": False,
            "status": "PASS_BRANCH_B_AUTHORITY",
        },
        "platform_stabilization_measure_menu.json": {
            "work_order": WORK_ORDER,
            "frozen_utc": frozen_utc,
            "candidate_measures": [
                {"measure_id": "NS2-M1-WSL-IDLE-LONG", "class": "WSL_CONFIG", "candidate": True, "rationale": "REDUCE_PLATFORM_IDLE_REAP_RISK_WITHOUT_CHANGING_MEMORY_OR_SWAP_CAPACITY"},
                {"measure_id": "NS2-M2-WSL-GUI-OFF", "class": "WSL_CONFIG", "candidate": True, "rationale": "HEADLESS_ORTHRUS_DOES_NOT_REQUIRE_WSLG; REDUCE_UNUSED_GRAPHICS_SURFACE_WHILE_RETAINING_CUDA_COMPUTE"},
                {"measure_id": "NS2-M3-HOST-AC-NOSLEEP", "class": "WINDOWS_POWER", "candidate": True, "rationale": "PREVENT_AC_SLEEP_OR_HIBERNATE_FROM_TEARING_DOWN_LONG_WSL_RUNS"},
                {"measure_id": "NS2-M4-JOURNAL-PERSIST", "class": "WSL_LOGGING", "candidate": True, "rationale": "PRESERVE_GUEST_DIAGNOSTICS_ACROSS_WSL_BOOT_CHANGES"},
                {"measure_id": "REJECT-GPU-DISABLE", "class": "GPU_WSL", "candidate": False, "rationale": "WOULD_INVALIDATE_OFFICIAL_CUDA_SCIENTIFIC_PATH"},
                {"measure_id": "REJECT-MEMORY-SWAP-INCREASE", "class": "BRANCH_A", "candidate": False, "rationale": "EXPLICITLY_FORBIDDEN_PRIMARY_CAPACITY_GAMBLE"},
                {"measure_id": "REJECT-AUTO-MEMORY-RECLAIM-CHANGE", "class": "MEMORY_SEMANTICS", "candidate": False, "rationale": "UNNECESSARY_MEMORY_SEMANTICS_CHANGE_UNDER_BRANCH_B"},
                {"measure_id": "REJECT-ORTHRUS-OR-EXAM-CHANGE", "class": "SCIENTIFIC_SURFACE", "candidate": False, "rationale": "FORBIDDEN"},
            ],
            "results_observed_before_freeze": False,
            "status": "FROZEN_BEFORE_PLATFORM_CONFIGURATION_OBSERVATION",
        },
        "selected_measure_set_freeze.json": {
            "work_order": WORK_ORDER,
            "frozen_utc": frozen_utc,
            "results_observed_before_freeze": False,
            "selected_measures": [
                {"measure_id": "NS2-M1-WSL-IDLE-LONG", "target": "%USERPROFILE%/.wslconfig", "section": "wsl2", "key": "vmIdleTimeout", "value": "2147483647", "preserve_unselected_keys": True},
                {"measure_id": "NS2-M2-WSL-GUI-OFF", "target": "%USERPROFILE%/.wslconfig", "section": "wsl2", "key": "guiApplications", "value": "false", "preserve_unselected_keys": True},
                {"measure_id": "NS2-M3-HOST-AC-NOSLEEP", "target": "ACTIVE_WINDOWS_POWER_SCHEME", "changes": {"standby-timeout-ac": 0, "hibernate-timeout-ac": 0}, "dc_policy_unchanged": True},
                {"measure_id": "NS2-M4-JOURNAL-PERSIST", "target": "/etc/systemd/journald.conf.d/90-vesta-ns2-persistence.conf", "content": "[Journal]\\nStorage=persistent\\n", "restart_service": "systemd-journald"},
            ],
            "application_order": ["CAPTURE_BEFORE", "MERGE_WSL_CONFIG", "APPLY_AC_POWER_POLICY", "INSTALL_JOURNAL_DROPIN", "WSL_SHUTDOWN_APPLY_BOUNDARY", "CAPTURE_AFTER_AND_REAFFIRM"],
            "memory_key_change_allowed": False,
            "swap_key_change_allowed": False,
            "branch_a_memory_swap_increase_applied": False,
            "official_track_n_execution_allowed": False,
            "rollback_required_on_partial_failure": True,
            "status": "FROZEN",
        },
        "scientific_surface_non_mutation_plan.json": {
            "work_order": WORK_ORDER,
            "orthrus_code_weights_hyperparameters_command_immutable": True,
            "cadets_e3_database_and_corpus_immutable": True,
            "nb1_unit_immutable": True,
            "checkpoint_immutable": True,
            "gt_evaluator_join_immutable": True,
            "exam_subset_or_graph_deletion_forbidden": True,
            "gpu_compute_must_remain_available": True,
            "resource_contract_target": "resource_reaffirmation_contract_v0.2",
            "official_track_n_survivability_invocations": 0,
            "track_o_invocations": 0,
            "status": "FROZEN",
        },
        "outcome_blind_attestation.json": {
            "work_order": WORK_ORDER,
            "frozen_utc": frozen_utc,
            "current_wslconfig_observed_before_freeze": False,
            "current_power_policy_observed_before_freeze": False,
            "current_journald_config_observed_before_freeze": False,
            "platform_apply_outcome_observed_before_freeze": False,
            "track_n_outcome_observed_under_ns2": False,
            "selection_based_only_on_ns1_sealed_evidence_and_owner_authority": True,
            "status": "PASS_OUTCOME_BLIND_FREEZE",
        },
    }
    for name, value in docs.items():
        write_json(args.result / name, value)
    freeze_files = ["entry_pin_validation.json", *docs.keys()]
    write_json(args.result / "s0_freeze_manifest.json", {
        "work_order": WORK_ORDER,
        "documents": [{"path": name, "sha256": sha256_file(args.result / name)} for name in freeze_files],
        "status": "SEALED_BEFORE_PLATFORM_CONFIGURATION_OBSERVATION",
    })
    print(json.dumps({"status": "S0_FROZEN", "pins": len(rows), "measures": 4}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
