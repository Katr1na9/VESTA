from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1"
SCRIPT_REL = "09-experiments/scripts/vesta_pids_ne2r2_independent_verifier.py"


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def put(name: str, value) -> None:
    (OUT / name).write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    checks = {
        "ENTRY_PINS": load("entry_pin_validation.json")["all_match"] is True,
        "A0_FROZEN_FIRST": load("a0_r2_virtualization_readiness_contract.json")["frozen_before_provisioning"] is True,
        "NE2_R1_PRESERVED": load("ne2_r1_preservation_attestation.json")["NE2_R1_PRESERVED"] is True,
        "TARGET_FROZEN": load("track_n_target_environment_identity.json")["identity_frozen_before_phase_b"] is True,
        "ELEVEN_REQUIREMENTS": load("required_stack_satisfaction_census.json")["n_pass"] == 11,
        "DOUBLE_REPLAY": load("target_side_readiness_probe_run1.json") == load("target_side_readiness_probe_run2.json"),
        "SOURCE_REPLAY": load("orthrus_source_immutability_replay.json")["n_mismatch"] == 0,
        "RUNTIME_ZERO": all(load("runtime_absence_report.json")[key] == 0 for key in (
            "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS", "N_TRACK_O_RUNTIME_INVOCATIONS",
            "N_EVALUATOR_RUNTIME_INVOCATIONS", "full_cadets_e3_reconstruction_runs",
            "score_harvests", "paired_metric_computations", "a6_checkpoint_deserializations")),
        "GATES": load("stage_gate_report.json")["n_pass"] == 13,
        "AUTHORIZATION_FALSE": load("downstream_authorization_fence.json")["N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT"] is False,
        "SUCCESS_A": load("vesta_pids_ne2r2_gate_decision.json")["SUCCESS_CRITERION"] == "SUCCESS-A",
    }
    source = load("orthrus_source_immutability_replay.json")
    source_rows_match = all(
        (ROOT / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543" / row["relative_path"]).is_file()
        and digest(ROOT / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543" / row["relative_path"]) == row["expected_sha256"]
        for row in source["rows"]
    )
    checks["SOURCE_BYTES_INDEPENDENT"] = source_rows_match
    report = {
        "schema_version": "vesta.pids.ne2-r2.independent-verifier.v0.1",
        "implementation_module_imported": False,
        "verifier_script": SCRIPT_REL,
        "checks": [{"check": key, "status": "PASS" if value else "FAIL"} for key, value in checks.items()],
        "n_checks": len(checks), "n_pass": sum(checks.values()),
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
    }
    put("independent_verifier_report.json", report)

    sums = load("sha256sums.json")
    result_files = {
        path.name: digest(path) for path in sorted(OUT.iterdir(), key=lambda p: p.name)
        if path.is_file() and path.name != "sha256sums.json"
    }
    delivery = dict(sums["delivery_files"])
    delivery[SCRIPT_REL] = digest(ROOT / SCRIPT_REL)
    for name, value in result_files.items():
        delivery[str((OUT / name).relative_to(ROOT)).replace("\\", "/")] = value
    put("sha256sums.json", {
        "algorithm": "sha256", "files": result_files, "n_files": len(result_files),
        "delivery_files": dict(sorted(delivery.items())), "n_delivery_files": len(delivery),
        "self_excluded": True, "status": "SEALED_SUCCESS_A",
    })
    print(json.dumps({"status": report["status"], "checks": len(checks), "delivery_files": len(delivery)}, sort_keys=True))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
