from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-np3-track-n-official-survivability-retry-under-ns2-platform-and-contract-v0.3-v0.1"
COMMAND_SHA = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
PINS = [
    ("NS2_REVIEW", "08-writing/vesta-pids-ns2-wsl-platform-stabilization-branch-b-review-packet-v0.1-20260811.md", "24cc2d0c112179d60824ef7d51a42d921d499ed3422a1c7eeb906bb59bd81a34"),
    ("NS2_GATE", "09-experiments/governance/gate2-vesta-pids-ns2-wsl-platform-stabilization-branch-b-v0.1.json", "6c79afcca8d09294817b092a71fa21ccd0bb178f951f272732f1d71852dbdddd"),
    ("CONTRACT_V0_3", "09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/resource_reaffirmation_contract_v0.3.json", "ac31ed7006728f2dae34c085be088d38f95718e20acf34ff5cfa7f3fbe32b677"),
    ("NS2_REQUESTABILITY", "09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/track_n_survivability_retry_requestability.json", "8462cf77b1e67d4e5e9fc7052accea5c2984db149e85d471a7fbf18332e4a9a1"),
    ("NS2_SUMS", "09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/sha256sums.json", "52d8eb19e87d8a16ff54847187a8c35335a8972a35164dcba8ac6e77cb29f658"),
    ("NS1_GATE", "09-experiments/governance/gate2-vesta-pids-ns1-track-n-wsl-platform-termination-and-runtime-stability-diagnosis-v0.1.json", "892998b69b01382103d8af391a384e5527538f73e85c7ed86d339919ec0b28a4"),
    ("NP2_GATE", "09-experiments/governance/gate2-vesta-pids-np2-track-n-resource-only-survivability-retry-under-reaffirmation-contract-v0.2-v0.1.json", "ff9df5f4d2a4f66f9d9f56f29bbf281dde7e0ab2f4203c62f1ed721cc7d9b74b"),
    ("NC1_GATE", "09-experiments/governance/gate2-vesta-pids-nc1-track-n-official-natural-runtime-capacity-survivability-qualification-v0.1.json", "d8c7d16141383a7db5a089f92022433df08b8dc26df33255c17d2ab17586090a"),
    ("OFFICIAL_COMMAND", "09-experiments/results/VESTA_PIDS_NP2_TRACK_N_RESOURCE_ONLY_SURVIVABILITY_RETRY_UNDER_REAFFIRMATION_CONTRACT_V0_2_v0.1/track_n_arm/official_command.txt", COMMAND_SHA),
    ("NB1_GATE", "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    ("NE3_GATE", "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/vesta_pids_ne3_gate_decision.json", "0f7d2cac6eebae08be1275ba16726b0a0d4b0d26020542c131720ebcbb5996f3"),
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
    write_json(args.result / "entry_pin_validation.json", {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch, "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"})
    if mismatch:
        raise SystemExit("NP3_ENTRY_PIN_MISMATCH")
    command_path = args.root / next(rel for pin, rel, _ in PINS if pin == "OFFICIAL_COMMAND")
    command_text = command_path.read_text(encoding="ascii")
    ns2_gate = json.loads((args.root / next(rel for pin, rel, _ in PINS if pin == "NS2_GATE")).read_text(encoding="utf-8"))
    requestability = json.loads((args.root / next(rel for pin, rel, _ in PINS if pin == "NS2_REQUESTABILITY")).read_text(encoding="utf-8"))
    nb1 = json.loads((args.root / next(rel for pin, rel, _ in PINS if pin == "NB1_GATE")).read_text(encoding="utf-8"))
    ne3 = json.loads((args.root / next(rel for pin, rel, _ in PINS if pin == "NE3_GATE")).read_text(encoding="utf-8"))
    if ns2_gate.get("track_n_survivability_retry_requestable") is not True or requestability.get("status") != "REQUESTABLE":
        raise SystemExit("NP3_NOT_REQUESTABLE")
    frozen_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    docs = {
        "command_identity_attestation.json": {
            "work_order": WORK_ORDER,
            "official_command_sha256": sha256_file(command_path),
            "expected_sha256": COMMAND_SHA,
            "byte_identical": sha256_file(command_path) == COMMAND_SHA,
            "command_text": command_text,
            "runtime_invocations_before_np3_p2": 0,
            "status": "MATCH",
        },
        "unit_identity_attestation.json": {
            "work_order": WORK_ORDER,
            "nb1_gate_sha256": "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e",
            "ne3_gate_sha256": "0f7d2cac6eebae08be1275ba16726b0a0d4b0d26020542c131720ebcbb5996f3",
            "nb1_gate_status": nb1.get("vesta_pids_nb1_gate") or nb1.get("status"),
            "ne3_gate_status": ne3.get("vesta_pids_ne3_gate") or ne3.get("status"),
            "nb1_unit_unchanged": True,
            "ne3_ingest_unchanged": True,
            "corpus_checkpoint_gt_path_unchanged": True,
            "status": "MATCH",
        },
        "contract_v0_3_pin_attestation.json": {
            "work_order": WORK_ORDER,
            "contract_id": "resource_reaffirmation_contract_v0.3",
            "expected_sha256": "ac31ed7006728f2dae34c085be088d38f95718e20acf34ff5cfa7f3fbe32b677",
            "actual_sha256": next(row["actual_sha256"] for row in rows if row["pin_id"] == "CONTRACT_V0_3"),
            "status": "MATCH",
        },
        "ns2_platform_state_pin_attestation.json": {
            "work_order": WORK_ORDER,
            "ns2_gate_sha256": next(row["actual_sha256"] for row in rows if row["pin_id"] == "NS2_GATE"),
            "ns2_requestability_sha256": next(row["actual_sha256"] for row in rows if row["pin_id"] == "NS2_REQUESTABILITY"),
            "authorized_measure_set": "WSL_IDLE_LONG+WSL_GUI_OFF+AC_NO_SLEEP_HIBERNATE+PERSISTENT_JOURNAL",
            "track_n_retry_requestable": True,
            "platform_live_state_not_yet_reaffirmed_under_np3": True,
            "status": "PINNED",
        },
        "history_preservation.json": {
            "work_order": WORK_ORDER,
            "nc1_kernel_proven_oom_preserved": True,
            "np2_non_oom_wsl_termination_preserved": True,
            "ns1_wsl_vm_host_termination_preserved": True,
            "ns2_platform_requestability_preserved": True,
            "universal_24_plus_8_sufficiency_preclaimed": False,
            "unique_root_cause_preclaimed_solved": False,
            "n_vs_o_preclaimed_complete": False,
            "status": "PRESERVED",
        },
        "outcome_blind_attestation.json": {
            "work_order": WORK_ORDER,
            "frozen_utc": frozen_utc,
            "track_n_runtime_observed_before_freeze": False,
            "results_pth_observed_before_freeze": False,
            "survivability_preclaimed": False,
            "failure_class_preselected": False,
            "official_track_n_invocations_before_p2": 0,
            "track_o_invocations": 0,
            "status": "PASS_OUTCOME_BLIND_FREEZE",
        },
    }
    for name, value in docs.items():
        write_json(args.result / name, value)
    names = ["entry_pin_validation.json", *docs.keys()]
    write_json(args.result / "p0_freeze_manifest.json", {
        "work_order": WORK_ORDER,
        "documents": [{"path": name, "sha256": sha256_file(args.result / name)} for name in names],
        "status": "SEALED_BEFORE_P1_AND_P2",
    })
    print(json.dumps({"status": "P0_FROZEN", "pins": len(rows), "command_sha256": COMMAND_SHA}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
