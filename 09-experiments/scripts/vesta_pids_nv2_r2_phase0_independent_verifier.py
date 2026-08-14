from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping


REQUIRED_DOCUMENTS = [
    "environment_reaffirmation.json",
    "execution_protocol_freeze.json",
    "arm_identity_contract.json",
    "nv2_r1_continuity_attestation.json",
    "outcome_blind_attestation.json",
]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_phase0(
    root: Path,
    output_dir: Path,
    *,
    pins: Mapping[str, tuple[str, str]],
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    failure_codes: list[str] = []

    def check(check_id: str, passed: bool, failure_code: str) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if passed else "MISMATCH"})
        if not passed:
            failure_codes.append(failure_code)

    for pin_id, (relative_path, expected) in sorted(pins.items()):
        path = root / relative_path
        check(
            f"PIN_{pin_id}",
            path.is_file() and _sha256(path) == expected,
            "ENTRY_PIN_MISMATCH",
        )

    for name in REQUIRED_DOCUMENTS:
        check(f"DOC_{name}", (output_dir / name).is_file(), "PHASE0_DOCUMENT_MISSING")
    manifest_path = output_dir / "phase0_freeze_manifest.json"
    check("FREEZE_MANIFEST", manifest_path.is_file(), "PHASE0_FREEZE_MANIFEST_MISSING")
    if manifest_path.is_file():
        manifest = _load(manifest_path)
        rows = manifest.get("documents", [])
        expected_rows = {row.get("path"): row.get("sha256") for row in rows}
        for name in REQUIRED_DOCUMENTS:
            path = output_dir / name
            check(
                f"HASH_{name}",
                path.is_file() and expected_rows.get(name) == _sha256(path),
                "PHASE0_DOCUMENT_HASH_MISMATCH",
            )

    if all((output_dir / name).is_file() for name in REQUIRED_DOCUMENTS):
        environment = _load(output_dir / "environment_reaffirmation.json")
        protocol = _load(output_dir / "execution_protocol_freeze.json")
        arms = _load(output_dir / "arm_identity_contract.json")
        continuity = _load(output_dir / "nv2_r1_continuity_attestation.json")
        blind = _load(output_dir / "outcome_blind_attestation.json")
        check(
            "ENVIRONMENT_READY",
            environment.get("status") == "PASS_PHASE0_ENVIRONMENT_REAFFIRMED"
            and environment.get("arms_authorized") is True,
            "PHASE0_ENVIRONMENT_NOT_REAFFIRMED",
        )
        check(
            "WHOLE_UNIT",
            protocol.get("unit_id") == "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
            and protocol.get("member_graph_partitions")
            == ["graph_6", "graph_11", "graph_12", "graph_13"]
            and protocol.get("synthetic_substitution_allowed") is False,
            "WHOLE_UNIT_PROTOCOL_MISMATCH",
        )
        check(
            "BUDGET_AND_ORDER",
            protocol.get("wall_clock_seconds_per_arm") == 86400
            and protocol.get("zero_imputation") == "FORBIDDEN"
            and protocol.get("seal_order")
            == [
                "TRACK_N_OUTPUT_SEAL",
                "TRACK_O_OUTPUT_SEAL",
                "NB1_OUTPUT_JOIN",
                "NB1_PAIRED_COMMON_EVALUATOR",
            ],
            "PROTOCOL_BUDGET_OR_ORDER_MISMATCH",
        )
        track_n = arms.get("track_n", {})
        track_o = arms.get("track_o", {})
        check(
            "TRACK_N_IDENTITY",
            track_n.get("source_commit") == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
            and track_n.get("semantic_patch_applied") is False
            and track_n.get("gt_strip_applied") is False,
            "TRACK_N_IDENTITY_MISMATCH",
        )
        check(
            "TRACK_O_IDENTITY",
            track_o.get("runtime_identity")
            == "VESTA_OWN_NATURAL_DIRECT_DEPENDENCY_RECONSTRUCTION"
            and track_o.get("post_freeze_upgrade_allowed") is False,
            "TRACK_O_IDENTITY_MISMATCH",
        )
        check(
            "NV2_R1_CONTINUITY",
            continuity.get("nv2_r1_historical_status") == "STOPPED_BEFORE_PHASE_0"
            and continuity.get("nv2_r1_rewritten") is False,
            "NV2_R1_CONTINUITY_MISMATCH",
        )
        check(
            "OUTCOME_BLIND",
            blind.get("comparative_scores_observed_before_freeze") is False
            and blind.get("track_n_runtime_invocations_before_freeze") == 0
            and blind.get("track_o_runtime_invocations_before_freeze") == 0
            and blind.get("paired_evaluator_runtime_invocations_before_freeze") == 0,
            "OUTCOME_BLIND_ATTESTATION_MISMATCH",
        )

    arm_paths = [output_dir / "track_n_arm", output_dir / "track_o_arm"]
    check(
        "NO_ARMS_BEFORE_PHASE0_VERIFICATION",
        not any(path.exists() for path in arm_paths),
        "ARM_OUTPUT_PRESENT_BEFORE_PHASE0_VERIFICATION",
    )
    unique_failures = sorted(set(failure_codes))
    return {
        "n_checks": len(checks),
        "n_mismatch": sum(row["status"] != "MATCH" for row in checks),
        "checks": checks,
        "failure_codes": unique_failures,
        "status": "MATCH" if not unique_failures else "MISMATCH",
    }

