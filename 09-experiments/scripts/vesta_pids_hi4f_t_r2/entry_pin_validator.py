from __future__ import annotations

from pathlib import Path

from .canonical_json import file_sha256, load_json
from .result_types import R2ContractError


DIRECT_PINS = {
    "fx1_r1_review_packet_sha256": ("08-writing/vesta-pids-hi4f-fx1-r1-j02-j20-synthetic-fixture-materialization-retry-review-packet-v0.1-20260807.md", "cb73df648ef38f574808cf9f6ae7714886974cff11b3c98c1496b515b750683b"),
    "fx1_r1_governance_sha256": ("09-experiments/governance/gate2-vesta-pids-hi4f-fx1-r1-j02-j20-synthetic-fixture-materialization-retry-v0.1.json", "76c5c7092e1acd1d13ed7ecb8cd7043e7f79c22ae8a3a18d270d48db1b03fb04"),
    "a1_review_packet_sha256": ("08-writing/vesta-pids-hi4f-fx1-a1-j16-j17-action-stage-authority-freeze-review-packet-v0.1-20260807.md", "7e09d068c8e8420a0f1a4aac86d33f8f8e7c1101ca56cfc66b0e36f4b950ed6d"),
    "a1_gate_decision_sha256": ("09-experiments/results/VESTA_PIDS_HI4F_FX1_A1_J16_J17_ACTION_STAGE_AUTHORITY_FREEZE_v0.1/vesta_pids_hi4f_fx1_a1_gate_decision.json", "393005fd2d8c5cef885905becd47bd4ef05fea0635a4295326387ab5961c6ff3"),
    "fx1_review_packet_sha256": ("08-writing/vesta-pids-hi4f-fx1-j02-j20-synthetic-fixture-materialization-charter-review-packet-v0.1-20260807.md", "171b4140a7fc9ff4ab9456b9c20833799e02b9ea759f941e838fae2f8cba2f15"),
    "fx1_gate_decision_sha256": ("09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1/vesta_pids_hi4f_fx1_gate_decision.json", "3dfa0d0893135556b35cdad46ffe1383a86deea104f41398fbafbe317ba6370b"),
    "track_f_stack_manifest_sha256": ("09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json", "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c"),
    "c1_stack_manifest_sha256": ("09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/f6_ht2_alignment_stack_manifest.json", "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9"),
    "ht2_stack_manifest_sha256": ("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json", "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"),
    "hi3r_gate_sha256": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json", "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f"),
}

INVENTORIES = (
    ("FX1_R1", "09-experiments/results/VESTA_PIDS_HI4F_FX1_R1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_RETRY_v0.1/sha256sums.json", "0899cb0bbc46b3f14d2de8fb9d31197c04e041db61dbc09646166b8f481f2b2f", 372),
    ("A1", "09-experiments/results/VESTA_PIDS_HI4F_FX1_A1_J16_J17_ACTION_STAGE_AUTHORITY_FREEZE_v0.1/sha256sums.json", "377a016fd15b014abcb8e6be93d9fb353e703a2fd3bd242bfd814edd12dc5764", 62),
    ("FX1", "09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1/sha256sums.json", "606ffa0843317787391062e4ff705693131fad582bac2f92802fb987e3368590", 85),
    ("HIST_R1", "09-experiments/results/VESTA_PIDS_HI4F_T_R1_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/sha256sums.json", None, 134),
    ("C1", "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1/sha256sums.json", None, 117),
    ("HI4F_I", "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1/sha256sums.json", "6a2216b6f9411c94473c880e500326b5bbbd564117db20cf178061e1b9740a8d", 210),
    ("HT2", "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json", "22a2093fda014ef8e0f3b4b2e9f7b61cff6016c46f761e8c8ca3e5910907025b", 140),
    ("HI4F", "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json", "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af", 118),
    ("HT1", "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json", "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304", None),
    ("HI4", "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json", "90061c9c66e4c9d8e8707b006a72b6916ce7b64b8717b500536c858c915e3c98", None),
    ("HI3R", "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json", "3083c21dd5cafe4cf833f87802d8289fc350fb3997928d123c97304922e68a17", None),
)


def _validate_inventory(root: Path, item: tuple[str, str, str | None, int | None]) -> dict:
    identity, relative, pin, expected_count = item
    path = root / relative
    if not path.is_file() or (pin and file_sha256(path) != pin):
        raise R2ContractError("FAIL_ENTRY_PIN_MISMATCH", detail=relative)
    rows = load_json(path).get("rows", [])
    if expected_count is not None and len(rows) != expected_count:
        raise R2ContractError("FAIL_ENTRY_PIN_MISMATCH", detail=f"{identity}:entry_count")
    missing = mismatch = 0
    for row in rows:
        target = root / row["path"]
        if not target.is_file():
            missing += 1
        elif file_sha256(target) != row["sha256"]:
            mismatch += 1
    if missing or mismatch:
        raise R2ContractError("FAIL_ENTRY_PIN_MISMATCH", detail=f"{identity}:{missing}:{mismatch}")
    return {"id": identity, "entries": len(rows), "missing": missing, "mismatch": mismatch, "inventory_sha256": file_sha256(path)}


def validate_entry_pins(root: Path, *, overrides: dict[str, str] | None = None) -> dict:
    overrides = overrides or {}
    direct = []
    for name, (relative, expected) in DIRECT_PINS.items():
        expected = overrides.get(name, expected)
        path = root / relative
        actual = file_sha256(path) if path.is_file() else None
        if actual != expected:
            raise R2ContractError("FAIL_ENTRY_PIN_MISMATCH", detail=relative)
        direct.append({"id": name, "path": relative, "expected": expected, "actual": actual, "status": "MATCH"})
    inventories = [_validate_inventory(root, item) for item in INVENTORIES]
    return {
        "status": "MATCH",
        "direct_pins": direct,
        "inventories": inventories,
        "historical_states": {
            "HI4F_T": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH",
            "HI4F_T_R1": "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS",
            "FX1": "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS",
            "HI3R": "BLOCKED_SEMANTIC_PATCH_REQUIRED",
        },
    }
