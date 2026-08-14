from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ng1-orthrus-cadets-e3-official-ground-truth-packaging-path-materialization-and-readiness-v0.1"
ORTHRUS_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
KNOWN_MISSING = "Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_06.csv"
PINS = [
    ("NP3_REVIEW", "08-writing/project05-gate2-vesta-pids-np3-track-n-official-survivability-retry-review-packet-v0.1-20260811.md", "67a4174ddf293f49b56e07ee93efa91e2ec835ed59ea3237151e033e0a8f495b"),
    ("NP3_GATE", "09-experiments/governance/gate2-vesta-pids-np3-track-n-official-survivability-retry-v0.1.json", "c7593ed8d31d50f30d2444771ee853549158d874a27f6a31343fe7cc4ea7ce3d"),
    ("NP3_DIAGNOSIS", "09-experiments/results/VESTA_PIDS_NP3_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_PLATFORM_AND_CONTRACT_V0_3_v0.1/evaluation_failure_diagnosis.json", "842c0a502505a2acf8eb64bb283f8cd169641a165478218279d7ffaaf97ed5df"),
    ("NP3_SUMS", "09-experiments/results/VESTA_PIDS_NP3_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_PLATFORM_AND_CONTRACT_V0_3_v0.1/sha256sums.json", "03a22caf9384b0746428ff063e81f5ea0ea6ac2b30f656e56bbdb8e4f02a0114"),
    ("NS2_CONTRACT_V03", "09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/resource_reaffirmation_contract_v0.3.json", "ac31ed7006728f2dae34c085be088d38f95718e20acf34ff5cfa7f3fbe32b677"),
    ("NB1_GATE", "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    ("NE3_GATE", "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/vesta_pids_ne3_gate_decision.json", "0f7d2cac6eebae08be1275ba16726b0a0d4b0d26020542c131720ebcbb5996f3"),
    ("OP1_PARITY", "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json", "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14"),
]


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--orthrus", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    result = args.result.resolve()
    orthrus = args.orthrus.resolve()
    rows = []
    for pin_id, relative, expected in PINS:
        path = root / relative
        actual = sha(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    head = subprocess.run(["git", "-C", str(orthrus), "rev-parse", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()
    tracked = subprocess.run(["git", "-C", str(orthrus), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True, check=False).stdout.strip()
    rows.append({"pin_id": "ORTHRUS_HEAD", "path": "LOGICAL_IDENTITY", "expected_sha256": ORTHRUS_HEAD, "actual_sha256": head, "status": "MATCH" if head == ORTHRUS_HEAD else "MISMATCH"})
    rows.append({"pin_id": "ORTHRUS_TRACKED_CLEAN", "path": "LOGICAL_IDENTITY", "expected_sha256": "", "actual_sha256": tracked, "status": "MATCH" if tracked == "" else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    pins = {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch, "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}
    write(result / "entry_pin_validation.json", pins)
    if mismatch:
        print(json.dumps({"status": "BLOCKED_PIN_MISMATCH", "n_mismatch": mismatch}))
        return 2
    common = {"work_order": WORK_ORDER}
    write(result / "np3_gt_failure_consumption.json", {
        **common,
        "np3_preserved": True,
        "np3_success_criterion": "SUCCESS-B",
        "np3_gate": "BLOCKED_TRACK_N_NON_OOM_RUNTIME_FAILURE",
        "np3_official_track_n_invocations_recorded": 1,
        "np3_post_erratum_rerun_recorded": 0,
        "known_missing_path_seed_not_exclusive_inventory": KNOWN_MISSING,
        "results_pth_present": False,
        "status": "PASS_NP3_FAILURE_CONSUMED_WITH_LEDGER_EXPLICIT",
    })
    plan = {
        **common,
        "frozen_before_full_requirement_observation": True,
        "requirement_authority": {"commit": ORTHRUS_HEAD, "root": orthrus.relative_to(root).as_posix()},
        "requirement_extraction": {
            "primary_source": "src/config.py",
            "method": "AST_AND_SOURCE_POINTER_EXTRACTION",
            "selection": "all literal E3-CADETS CSV paths referenced by the official CADETS_E3 evaluation/ground-truth configuration plus the exact loader path composition",
            "no_guessed_extras": True,
            "no_required_omissions": True,
            "source_pointer_fields": ["file", "line", "key_or_context", "source_sha256"],
        },
        "asset_census": {
            "starts_only_after_this_plan_is_hashed": True,
            "allowed_roots": [
                "pinned ORTHRUS git tree/objects and authentic upstream assets already present",
                "09-experiments/external sealed assets with manifests and upstream provenance",
                "previously sealed experiment packages explicitly carrying authentic source provenance",
            ],
            "accepted_only_if": "byte source identity and upstream/provenance chain are independently replayable",
            "statuses": ["FOUND_WITH_PROVENANCE", "ABSENT", "AMBIGUOUS"],
            "basename_only_match_is_insufficient": True,
        },
        "materialization": {
            "method": "deterministic byte-identical copy only for FOUND_WITH_PROVENANCE",
            "destination": "pinned ORTHRUS exact loader-resolved relative path",
            "synthesis": False,
            "filename_spoofing": False,
            "source_patch": False,
        },
        "preflight": {
            "method": "minimal CSV open/read/schema compatibility check following frozen loader expectations",
            "official_track_n_reconstruction": False,
            "track_o_runtime": False,
            "paired_evaluator": False,
            "comparison": False,
        },
        "success_a": "every frozen required file FOUND_WITH_PROVENANCE, materialized byte-identically, SHA/readability/GT-load preflight PASS",
        "success_b": "any requirement incomplete, asset absent/ambiguous, or preflight failure; fail closed without synthesis",
    }
    write(result / "official_gt_requirement_extraction_plan.json", plan)
    plan_sha = sha(result / "official_gt_requirement_extraction_plan.json")
    write(result / "outcome_blind_attestation.json", {
        **common,
        "requirement_results_observed_before_freeze": False,
        "sealed_asset_census_observed_before_freeze": False,
        "materialization_outcome_observed_before_freeze": False,
        "gt_load_preflight_observed_before_freeze": False,
        "known_np3_missing_path_consumed_as_seed_only": True,
        "extraction_plan_sha256": plan_sha,
        "gt_synthesis_authorized": False,
        "filename_spoofing_authorized": False,
        "official_track_n_or_track_o_authorized": False,
        "frozen_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "PASS_OUTCOME_BLIND_FREEZE",
    })
    print(json.dumps({"status": "PASS_OUTCOME_BLIND_FREEZE", "pins": len(rows), "plan_sha256": plan_sha}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
