from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from vesta_pids_nv3_comparison import PARTITIONS, WORK_ORDER, canonical_bytes, seal_arm
from vesta_pids_to1_track_o_natural_runtime import (
    NATURAL_SOURCE_CLASS,
    build_reconstruction_outputs,
    parse_natural_archives,
    validate_gt_consumption,
)


EXPECTED_ARCHIVES = (
    (
        "09-experiments/external/CADETS_E3/ta1-cadets-e3-official.json.tar.gz",
        "e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e",
    ),
    (
        "09-experiments/external/CADETS_E3/ta1-cadets-e3-official-1.json.tar.gz",
        "fb5258950521fc0fec6f503480ee690cc779dffd19793cf87e1d62c461f9686e",
    ),
    (
        "09-experiments/external/CADETS_E3/ta1-cadets-e3-official-2.json.tar.gz",
        "8d2f090d372cfb0d21bfb72dba6824884ce7870b5c8d24df34e9081b9b09c793",
    ),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_bytes(canonical_bytes(value))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    args = parser.parse_args()
    repo_root, result_root = args.repo_root.resolve(), args.result_root.resolve()
    phase0 = json.loads((result_root / "phase0_independent_verifier_report.json").read_text())
    n_seal = json.loads((result_root / "track_n_arm_output_seal.json").read_text())
    if phase0.get("status") != "MATCH" or n_seal.get("status") != "SEALED":
        raise SystemExit("PHASE0_OR_TRACK_N_ARM_NOT_SEALED")
    arm_root = result_root / "track_o_arm"
    if arm_root.exists():
        raise SystemExit("TRACK_O_ARM_ROOT_ALREADY_EXISTS")
    arm_root.mkdir(parents=True)

    archives, rows = [], []
    for relative_path, expected_sha256 in EXPECTED_ARCHIVES:
        path = repo_root / relative_path
        actual = sha256_file(path)
        if actual != expected_sha256:
            raise SystemExit(f"TRACK_O_ARCHIVE_PIN_MISMATCH:{relative_path}")
        archives.append(path)
        rows.append({"path": relative_path, "bytes": path.stat().st_size, "sha256": actual})

    started = time.time()
    parsed = parse_natural_archives(archives, source_class=NATURAL_SOURCE_CLASS)
    to1_output = build_reconstruction_outputs(parsed)
    elapsed = time.time() - started
    if set(to1_output["partition_outputs"]) != set(PARTITIONS):
        raise SystemExit("TRACK_O_SCOPE_MISMATCH")
    arm = seal_arm("TRACK_O", to1_output["partition_outputs"])
    output_path = arm_root / "track_o_output.json"
    write_json(output_path, arm)
    write_json(
        arm_root / "track_o_artifact_manifest.json",
        {
            "source_archives": rows,
            "to1_semantic_output_sha256": to1_output["semantic_output_sha256"],
            "track_o_output_sha256": sha256_file(output_path),
            "arm_seal": arm["arm_seal"],
            "status": "SEALED",
        },
    )
    runtime_report = {
        "work_order": WORK_ORDER,
        "runtime_invocations": 1,
        "runtime_identity": "VESTA_OWN_NATURAL_DIRECT_DEPENDENCY_RECONSTRUCTION",
        "natural_records_parsed": parsed["natural_records_parsed"],
        "event_records_parsed": parsed["event_records_parsed"],
        "eligible_event_count_by_partition": parsed["eligible_event_count_by_partition"],
        "compressed_input_bytes": sum(row["bytes"] for row in rows),
        "wall_clock_seconds": elapsed,
        "op1_gt": validate_gt_consumption([]),
        "n_op1_gt_items_available": 5,
        "n_op1_gt_items_consumed": 0,
        "earlier_or_extra_gt": False,
        "post_freeze_upgrade": False,
        "op3_synthetic_substitute": False,
        "status": "SEALED_FROZEN_TO1_RUNTIME_OUTPUT",
    }
    write_json(arm_root / "track_o_runtime_report.json", runtime_report)
    write_json(
        result_root / "track_o_arm_output_seal.json",
        {
            "arm_seal": arm["arm_seal"],
            "output_sha256": sha256_file(output_path),
            "partitions": list(PARTITIONS),
            "runtime_invocations_in_nv3": 1,
            "op1_gt_items_consumed": 0,
            "status": "SEALED",
        },
    )
    print(json.dumps({"status": "SEALED", "arm_seal": arm["arm_seal"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
