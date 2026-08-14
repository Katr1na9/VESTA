from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_R1_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
PACKET = ROOT / "08-writing/vesta-pids-hi4f-t-r1-track-f-c1-ht2-synthetic-integration-replay-review-packet-v0.1-20260807.md"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-r1-track-f-ht2-synthetic-integration-replay-v0.1.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cbytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def main() -> None:
    inventories = [
        ("C1", "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/sha256sums.json", 117),
        ("HI4F-I", "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json", 210),
        ("HT2", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json", 140),
        ("HI4F", "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json", 118),
        ("HI4F-T", "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/sha256sums.json", 149),
        ("HT1", "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json", 80),
        ("HI4", "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json", 53),
        ("HI3R", "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json", 59),
        ("HI3A-R1", "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json", 64),
        ("HI3A-v0.1", "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json", 53),
        ("HI3", "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json", 45),
        ("HI2", "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json", 33),
    ]
    inventory_checks = {}
    for name, relative, expected_count in inventories:
        manifest = json.loads((ROOT / relative).read_text(encoding="utf-8"))
        rows = manifest.get("rows", manifest.get("entries", []))
        inventory_checks[name] = len(rows) == expected_count and all((ROOT / row["path"]).is_file() and sha(ROOT / row["path"]) == row["sha256"] for row in rows)

    stack_checks = {
        "track_f": sha(ROOT / "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json") == "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c",
        "c1": sha(ROOT / "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/f6_ht2_alignment_stack_manifest.json") == "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9",
        "ht2": sha(ROOT / "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPETITION_STACK_v0.1/ht2_stack_manifest.json") == "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367" if (ROOT / "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPETITION_STACK_v0.1/ht2_stack_manifest.json").exists() else sha(ROOT / "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json") == "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
    }
    direct_pin_checks = {
        "ht2_verifier": sha(ROOT / "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/independent_verifier_report.json") == "b3c70941b77b8cf7abfd96189d32baf65f1b94bdea44f3a9be96387afcfc213e",
        "hi3r_gate": sha(ROOT / "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json") == "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f",
        "u5nca_gate": sha(ROOT / "09-experiments/results/VESTA_SDS3_U5_NATURAL_COMPETITION_AUDIT_v0.1/sds3_u5_nca_gate_decision.json") == "612181d763f98ef7b5a7d75f8f6eee47b2673f766a297a7e5340edd19b9b4f5d",
        "u5m_gate": sha(ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1/sds3_u5_es_mat_gate_decision.json") == "ef6d3d6ea407ad87a2e286938fe04c868a32df24ed9accaf7a207b4e710f5e47",
        "science_contract": sha(ROOT / "08-writing/研究考察报告v0.2.md") == "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    }
    a = json.loads((RESULT / "run_a/fixture_preflight.json").read_text(encoding="utf-8"))
    b = json.loads((RESULT / "run_b/fixture_preflight.json").read_text(encoding="utf-8"))
    replay = json.loads((RESULT / "replay_report.json").read_text(encoding="utf-8"))
    governance = json.loads(GOV.read_text(encoding="utf-8"))
    checks = {
        "all_entry_inventories_match": all(inventory_checks.values()),
        "all_core_stack_pins_match": all(stack_checks.values()),
        "all_direct_pins_match": all(direct_pin_checks.values()),
        "governance_frozen_before_r1_outputs": governance["r1_ht2_outputs_observed_before_freeze"] is False and governance["r1_fixture_outcomes_observed_before_freeze"] is False,
        "registered_20": a["registered"] == b["registered"] == 20,
        "one_executable": a["executable"] == b["executable"] == 1,
        "nineteen_ambiguous": a["ambiguous"] == b["ambiguous"] == 19,
        "no_partial_execution": not a["execution_started"] and not b["execution_started"],
        "no_favorable_subset": not a["favorable_subset_selected"] and not b["favorable_subset_selected"],
        "no_materialization": not a["materialization_attempted"] and not b["materialization_attempted"],
        "no_ht2_runtime": a["ht2_runtime_invocations"] == b["ht2_runtime_invocations"] == 0,
        "no_f7": not a["f7_sealed"] and not b["f7_sealed"],
        "no_f8": not a["f8_executed"] and not b["f8_executed"],
        "success_b_gate": a["gate"] == b["gate"] == "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS",
        "byte_replay": replay["status"] == "BYTE_EXACT_MATCH" and replay["all_equal"],
        "fixture_hashes_sealed": all(row["sha256"] == row["sealed_sha256"] for row in a["fixture_rows"] + b["fixture_rows"]),
        "downstream_not_requestable": not a["natural_input_readiness_requestable"] and not b["natural_input_readiness_requestable"],
    }
    report = {
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
        "checks": checks,
        "inventory_checks": inventory_checks,
        "stack_checks": stack_checks,
        "direct_pin_checks": direct_pin_checks,
        "issuer_module_imported": False,
        "track_f_runtime_imported": False,
        "c1_runtime_imported": False,
        "ht2_runtime_imported": False,
        "ht2_runtime_invoked": False,
        "natural_data_read": False,
        "cadets_e3_read": False,
        "ground_truth_read": False,
        "u5_read": False,
        "semantic_reimplementation_claimed": False,
        "verification_program": "vesta_pids_hi4f_t_r1_evidence_finalizer_v2.py",
    }
    (RESULT / "independent_verifier_report.json").write_bytes(cbytes(report))
    packet = PACKET.read_text(encoding="utf-8").replace("total manifest entries are 1104", "total manifest entries are 1121")
    PACKET.write_text(packet, encoding="utf-8", newline="\n")

    deliverables = [path for path in RESULT.rglob("*") if path.is_file() and path.name != "sha256sums.json"]
    deliverables += [GOV, PACKET]
    deliverables += sorted((ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r1").glob("*.py"))
    deliverables += sorted((ROOT / "09-experiments/scripts").glob("vesta_pids_hi4f_t_r1*.py"))
    deliverables += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_t_r1_*.py"))
    rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in sorted(set(deliverables))]
    (RESULT / "sha256sums.json").write_bytes(cbytes({"status": "COMPLETE", "entry_count": len(rows), "rows": rows}))
    if report["status"] != "MATCH":
        raise SystemExit(2)


if __name__ == "__main__":
    main()

