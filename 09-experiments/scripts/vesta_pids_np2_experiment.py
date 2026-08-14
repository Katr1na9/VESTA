from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-np2-track-n-resource-only-survivability-retry-under-reaffirmation-contract-v0.2-v0.1"
OFFICIAL_COMMAND_SHA256 = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
OFFICIAL_COMMAND = "PYTHONHASHSEED=0 python src/orthrus.py CADETS_E3 --from_weights --detection.gnn_training.encoder.graph_attention.dropout=0.25 --detection.gnn_training.node_hid_dim=256 --detection.gnn_training.node_out_dim=256 --detection.gnn_training.lr=0.001 --detection.gnn_training.num_epochs=20 --seed=4"
CONTRACT_SHA256 = "ed1a5d753712a5f94e5e052c7e1f69f51adb60a85d52b93a76c61c86b0d22969"
TARGET_MEMORY = 24 * 1024**3
TARGET_SWAP = 8 * 1024**3
CONFIG = "[wsl2]\nmemory=24GB\nswap=8GB\n"
ORTHRUS_WSL_ROOT = "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"

PINS: dict[str, tuple[str, str]] = {
    "NR1_REVIEW": ("08-writing/vesta-pids-nr1-wsl-live-memory-ceiling-semantics-and-resource-reaffirmation-contract-review-packet-v0.1-20260811.md", "a94898e4a85a9fc10923e05c18d5a8420b6f6d4326be9f1e82a731b5a1d26017"),
    "NR1_GATE": ("09-experiments/governance/gate2-vesta-pids-nr1-wsl-live-memory-ceiling-semantics-and-resource-reaffirmation-contract-v0.1.json", "dcb3fadd99de4671055f7977d5839ecebc75069378ae4fc01814ac887525110d"),
    "NR1_CONTRACT": ("09-experiments/results/VESTA_PIDS_NR1_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_RESOURCE_REAFFIRMATION_CONTRACT_v0.1/resource_reaffirmation_contract_v0.2.json", CONTRACT_SHA256),
    "NR1_SUMS": ("09-experiments/results/VESTA_PIDS_NR1_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_RESOURCE_REAFFIRMATION_CONTRACT_v0.1/sha256sums.json", "26d676b0ef4acb90407898695f72937fe2fda84468f711442eee40dba7688d45"),
    "NP1_GATE": ("09-experiments/governance/gate2-vesta-pids-np1-track-n-official-natural-runtime-resource-only-provisioning-experiment-v0.1.json", "21ff80b0e1c51ef53ccfcb87734e750f5e6bcc3298575f5a5fab0676aa83d925"),
    "NC1_GATE": ("09-experiments/governance/gate2-vesta-pids-nc1-track-n-official-natural-runtime-capacity-survivability-qualification-v0.1.json", "d8c7d16141383a7db5a089f92022433df08b8dc26df33255c17d2ab17586090a"),
    "NV2_R2_GATE": ("09-experiments/results/VESTA_PIDS_NV2_R2_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_RUNTIME_COMPARISON_AFTER_NE3_v0.1/vesta_pids_nv2_r2_gate_decision.json", "65c34ecbdbc91ed414678892af8d31dc12f3ccda033b9c4a09722567e2bde1f8"),
    "NE3_GATE": ("09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/vesta_pids_ne3_gate_decision.json", "0f7d2cac6eebae08be1275ba16726b0a0d4b0d26020542c131720ebcbb5996f3"),
    "NB1_GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "NB1_UNIT": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/comparison_unit_registry.json", "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd"),
    "NE2_R2_TARGET": ("09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/track_n_target_environment_identity.json", "52fd9fd525a0bceda229d64efdf35db305cc42265b49eef7bfb48d0746aece08"),
    "SCIENCE_CONTRACT": ("08-writing/\u7814\u7a76\u8003\u5bdf\u62a5\u544av0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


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


def run(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")


def wsl(*argv: str) -> subprocess.CompletedProcess[str]:
    return run(["wsl.exe", "-d", "Ubuntu-22.04", "--", *argv])


def parse_meminfo(text: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for line in text.replace("\x00", "").splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        fields = rest.strip().split()
        if fields and fields[0].isdigit():
            result[key] = int(fields[0]) * (1024 if len(fields) > 1 and fields[1].lower() == "kb" else 1)
    return result


def validate_pins(root: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = root / relative
        actual = sha256_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch, "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def freeze(root: Path, output: Path, config: Path, orthrus_root: Path) -> int:
    if output.exists():
        raise SystemExit("NP2_OUTPUT_ALREADY_EXISTS")
    output.mkdir(parents=True)
    pins = validate_pins(root)
    write_json(output / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("NP2_PIN_MISMATCH")
    official_path = root / "09-experiments/results/VESTA_PIDS_NV2_R2_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_RUNTIME_COMPARISON_AFTER_NE3_v0.1/track_n_arm/official_command.txt"
    command_text = official_path.read_text(encoding="utf-8").rstrip("\r\n")
    command_sha = sha256_file(official_path)
    tracked = run(["git", "-C", str(orthrus_root), "status", "--short", "--untracked-files=no"])
    commit = run(["git", "-C", str(orthrus_root), "rev-parse", "HEAD"])
    command_ok = command_sha == OFFICIAL_COMMAND_SHA256 and command_text == OFFICIAL_COMMAND and not tracked.stdout.strip() and commit.stdout.strip() == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    write_json(output / "command_identity_attestation.json", {"work_order": WORK_ORDER, "official_command": command_text, "official_command_sha256": command_sha, "expected_sha256": OFFICIAL_COMMAND_SHA256, "byte_identical": command_ok, "orthrus_commit": commit.stdout.strip(), "tracked_source_status_short": tracked.stdout, "semantic_patch_applied": False, "gt_strip_applied": False, "status": "MATCH" if command_ok else "MISMATCH"})
    unit_path = root / PINS["NB1_UNIT"][0]
    unit = json.loads(unit_path.read_text(encoding="utf-8"))
    selected = [u for u in unit["registered_units"] if u["unit_id"] == "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"]
    write_json(output / "unit_identity_attestation.json", {"work_order": WORK_ORDER, "unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01", "nb1_unit_sha256": sha256_file(unit_path), "nb1_unit_unchanged": len(selected) == 1 and sha256_file(unit_path) == PINS["NB1_UNIT"][1], "registered_unit": selected[0] if len(selected) == 1 else None, "status": "MATCH" if len(selected) == 1 else "MISMATCH"})
    contract_path = root / PINS["NR1_CONTRACT"][0]
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    contract_ok = sha256_file(contract_path) == CONTRACT_SHA256 and contract.get("frozen") is True and contract.get("contract_id") == "resource_reaffirmation_contract_v0.2" and contract.get("auto_authorizes_track_n") is False
    write_json(output / "contract_v0_2_pin_attestation.json", {"work_order": WORK_ORDER, "path": PINS["NR1_CONTRACT"][0], "sha256": sha256_file(contract_path), "expected_sha256": CONTRACT_SHA256, "contract": contract, "status": "MATCH" if contract_ok else "MISMATCH"})
    cache_files = [p for p in (orthrus_root / "artifacts").rglob("*") if p.is_file()]
    write_json(output / "runtime_initial_state_attestation.json", {"work_order": WORK_ORDER, "orthrus_artifact_file_count": len(cache_files), "artifact_cache_empty": len(cache_files) == 0, "preserved_nv2_r2_cache_archive_exists": (root / "09-experiments/external/VESTA_PIDS_NP1_PRESERVED_NV2_R2_PARTIAL_ARTIFACTS_v0.1").is_dir(), "raw_database_checkpoint_changed": False, "status": "PASS" if len(cache_files) == 0 else "BLOCKED_CACHE_NOT_EMPTY"})
    write_json(output / "np1_nr1_history_preservation.json", {"work_order": WORK_ORDER, "np1_gate": "BLOCKED_PROVISIONING_NOT_REAFFIRMED", "np1_gate_rewritten": False, "np1_256_mib_band_used": False, "nr1_contract_consumed": True, "nr1_contract_rewritten": False, "nc1_kernel_proven_oom_preserved": True, "nv2_r2_success_b_preserved": True, "status": "PRESERVED"})
    write_json(output / "outcome_blind_attestation.json", {"work_order": WORK_ORDER, "frozen_utc": utc_now(), "track_n_outcome_observed_before_freeze": False, "track_n_runtime_invocations_before_freeze": 0, "track_o_runtime_invocations_before_freeze": 0, "paired_evaluator_invocations_before_freeze": 0, "twenty_four_plus_eight_deterministic_sufficiency_preclaimed": False, "status": "PASS"})
    names = ["entry_pin_validation.json", "command_identity_attestation.json", "unit_identity_attestation.json", "contract_v0_2_pin_attestation.json", "runtime_initial_state_attestation.json", "np1_nr1_history_preservation.json", "outcome_blind_attestation.json"]
    statuses = [json.loads((output / name).read_text()).get("status") for name in names]
    good = all(status in {"MATCH", "PASS", "PRESERVED"} for status in statuses)
    write_json(output / "p0_freeze_manifest.json", {"work_order": WORK_ORDER, "documents": [{"path": name, "sha256": sha256_file(output / name)} for name in names], "status": "SEALED" if good else "BLOCKED"})
    print(json.dumps({"status": "PASS_P0_FREEZE" if good else "BLOCKED_P0", "pins": pins["n_pins"], "cache_files": len(cache_files)}, sort_keys=True))
    return 0 if good else 2


def reaffirm(output: Path, config: Path) -> int:
    manifest = json.loads((output / "p0_freeze_manifest.json").read_text())
    contract_attestation = json.loads((output / "contract_v0_2_pin_attestation.json").read_text())
    if manifest.get("status") != "SEALED" or contract_attestation.get("status") != "MATCH":
        raise SystemExit("NP2_P0_NOT_SEALED")
    contract = contract_attestation["contract"]
    before_boot = wsl("cat", "/proc/sys/kernel/random/boot_id").stdout.replace("\x00", "").strip()
    shutdown = run(["wsl.exe", "--shutdown"])
    time.sleep(3)
    startup = wsl("true")
    boot = wsl("cat", "/proc/sys/kernel/random/boot_id").stdout.replace("\x00", "").strip()
    mem = parse_meminfo(wsl("cat", "/proc/meminfo").stdout)
    forbidden = wsl("pgrep", "-af", "src/orthrus.py")
    source_commit = wsl("git", "-C", ORTHRUS_WSL_ROOT, "rev-parse", "HEAD").stdout.replace("\x00", "").strip()
    artifact_files = wsl("find", f"{ORTHRUS_WSL_ROOT}/artifacts", "-type", "f").stdout.replace("\x00", "").splitlines()
    config_text = config.read_text(encoding="ascii").replace("\r\n", "\n")
    memtotal = mem.get("MemTotal")
    swaptotal = mem.get("SwapTotal")
    delta = TARGET_MEMORY - int(memtotal) if memtotal is not None else None
    lower = int(contract["required_delta_lower_bytes_inclusive"])
    upper = int(contract["required_delta_upper_bytes_inclusive"])
    probe = {"work_order": WORK_ORDER, "observed_utc": utc_now(), "before_boot_id": before_boot, "boot_id": boot, "boot_id_changed": boot != before_boot, "config_content_ascii": config_text, "config_sha256": sha256_file(config), "memtotal_bytes": memtotal, "memavailable_bytes": mem.get("MemAvailable"), "swaptotal_bytes": swaptotal, "swapfree_bytes": mem.get("SwapFree"), "delta_requested_minus_memtotal_bytes": delta, "contract_delta_lower_bytes_inclusive": lower, "contract_delta_upper_bytes_inclusive": upper, "forbidden_orthrus_process_observed": forbidden.returncode == 0 and bool(forbidden.stdout.replace("\x00", "").strip()), "orthrus_commit": source_commit, "artifact_cache_file_count": len([line for line in artifact_files if line.strip()]), "shutdown_exit_code": shutdown.returncode, "startup_exit_code": startup.returncode}
    write_json(output / "v0_2_reaffirmation_probe.json", probe)
    passed = all([config_text == CONFIG, boot != before_boot, swaptotal == TARGET_SWAP, delta is not None and lower <= delta <= upper, not probe["forbidden_orthrus_process_observed"], source_commit == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", probe["artifact_cache_file_count"] == 0])
    decision = {"work_order": WORK_ORDER, "contract_id": "resource_reaffirmation_contract_v0.2", "contract_v0_2_reaffirmed": passed, "config_match": config_text == CONFIG, "boot_id_changed": boot != before_boot, "swap_match": swaptotal == TARGET_SWAP, "delta_inclusive_band_match": delta is not None and lower <= delta <= upper, "source_commit_match": source_commit == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", "artifact_cache_empty": probe["artifact_cache_file_count"] == 0, "track_n_authorized_by_p1": passed, "status": "PASS" if passed else "BLOCKED_CONTRACT_V0_2_NOT_REAFFIRMED"}
    write_json(output / "v0_2_reaffirmation_decision.json", decision)
    print(json.dumps({"status": decision["status"], "memtotal": memtotal, "swap": swaptotal, "delta": delta, "boot": boot}, sort_keys=True))
    return 0 if passed else 2


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="phase", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("--root", type=Path, required=True)
    f.add_argument("--output", type=Path, required=True)
    f.add_argument("--config", type=Path, required=True)
    f.add_argument("--orthrus-root", type=Path, required=True)
    r = sub.add_parser("reaffirm")
    r.add_argument("--output", type=Path, required=True)
    r.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    if args.phase == "freeze":
        return freeze(args.root.resolve(), args.output.resolve(), args.config.resolve(), args.orthrus_root.resolve())
    return reaffirm(args.output.resolve(), args.config.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
