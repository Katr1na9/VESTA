from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from vesta_pids_nv2_r2_comparison import canonical_bytes, seal_arm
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
    repo_root = args.repo_root.resolve()
    result_root = args.result_root.resolve()
    phase0 = json.loads(
        (result_root / "phase0_independent_verifier_report.json").read_text(encoding="utf-8")
    )
    if phase0.get("status") != "MATCH":
        raise SystemExit("PHASE0_NOT_INDEPENDENTLY_VERIFIED")
    arm_root = result_root / "track_o_arm"
    if arm_root.exists():
        raise SystemExit("TRACK_O_ARM_ROOT_ALREADY_EXISTS")
    arm_root.mkdir(parents=True)

    archives = []
    archive_rows = []
    for relative_path, expected_sha256 in EXPECTED_ARCHIVES:
        path = repo_root / relative_path
        actual_sha256 = sha256_file(path)
        if actual_sha256 != expected_sha256:
            raise SystemExit(f"TRACK_O_ARCHIVE_PIN_MISMATCH:{relative_path}")
        archives.append(path)
        archive_rows.append(
            {
                "path": relative_path,
                "bytes": path.stat().st_size,
                "sha256": actual_sha256,
                "status": "MATCH",
            }
        )

    started = time.time()
    parsed = parse_natural_archives(archives, source_class=NATURAL_SOURCE_CLASS)
    to1_output = build_reconstruction_outputs(parsed)
    elapsed = time.time() - started
    arm = seal_arm("TRACK_O", to1_output["partition_outputs"])
    write_json(arm_root / "track_o_output.json", arm)
    write_json(
        arm_root / "track_o_artifact_manifest.json",
        {
            "source_archives": archive_rows,
            "to1_semantic_output_sha256": to1_output["semantic_output_sha256"],
            "track_o_output_sha256": sha256_file(arm_root / "track_o_output.json"),
            "arm_seal": arm["arm_seal"],
            "status": "SEALED",
        },
    )
    write_json(
        arm_root / "track_o_runtime_report.json",
        {
            "runtime_invocations": 1,
            "runtime_identity": "VESTA_OWN_NATURAL_DIRECT_DEPENDENCY_RECONSTRUCTION",
            "natural_records_parsed": parsed["natural_records_parsed"],
            "event_records_parsed": parsed["event_records_parsed"],
            "eligible_event_count_by_partition": parsed["eligible_event_count_by_partition"],
            "compressed_input_bytes": sum(row["bytes"] for row in archive_rows),
            "wall_clock_seconds": elapsed,
            "op1_gt": validate_gt_consumption([]),
            "earlier_or_extra_gt": False,
            "post_freeze_upgrade": False,
            "status": "SEALED_FROZEN_TO1_RUNTIME_OUTPUT",
        },
    )
    print(json.dumps({"status": "SEALED", "arm_seal": arm["arm_seal"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
