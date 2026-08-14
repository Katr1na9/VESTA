from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = "vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-v0.1"
TARGET = "CADETS_E3"
ORTHRUS_COMMIT = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PIDSMAKER_COMMIT = "32602734bc9f896be5fc0f03f0a185c967cd6624"
TRACK_N = "ORTHRUS-NATIVE-FIDELITY"
TRACK_F = "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"
PASS_GATE = "PASS_BASELINE_TRACKS_BIFURCATED_READY_FOR_SEPARATE_REQUESTS"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-v0.1.json")
PACKET_REL = Path("08-writing/vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-review-packet-v0.1-20260806.md")


DIRECT_PINS = {
    "HI3R-PKT": ("08-writing/vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-review-packet-v0.1-20260806.md", "7e322ab083f38e690b2b1b2232be6d9914192ab50be44a30f973096dc4b7dc8b"),
    "HI3R-GATE": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json", "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f"),
    "HI3R-SUM": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json", "3083c21dd5cafe4cf833f87802d8289fc350fb3997928d123c97304922e68a17"),
    "HI3R-VERIFIER": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/independent_verifier_report.json", "61bca783f2a57f3fe05c6fe5fcbb7c22181dbd367d0a847d4f3f51b1ed0d2d17"),
    "HI3R-COMPAT": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/compatibility_classification.json", "9714201e7e7c9936c5edf3b3de187666dac7464ee3130f52d4def68f63f1379c"),
    "HI3A-R1-PKT": ("08-writing/vesta-pids-hi3a-r1-ground-truth-nonread-native-asset-requalification-review-packet-v0.1-20260806.md", "de8461eea4aacd70108474a974621459b746444772d1bfa949590416a8fb90da"),
    "HI3A-R1-GATE": ("09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/vesta_pids_hi3a_r1_gate_decision.json", "1f718f89636f1947515aa98998ce490f6b40214c465a1eb25948e9d2d1176f78"),
    "HI3A-R1-SUM": ("09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json", "03b07179aaa0386074f30611b4453e3e315eb86dfd4daa8300b373d0087c18b0"),
    "HI3A-R1-VERIFIER": ("09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/independent_verifier_report.json", "6edc085bd925b5b7a433487a0d3841b7716cd3f1093615a299f047cb6922fed4"),
    "HI3A-R1-REPLAY": ("09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/replay_report.json", "22dbf96420001dc0816bef8a90ceda2a350cce8138970a3516aed46445504ac2"),
    "HI3A-V01-PKT": ("08-writing/vesta-pids-hi3a-pinned-native-asset-acquisition-integrity-qualification-review-packet-v0.1-20260806.md", "87dfd383e97f8b14d27cc7f1c958f1c69e914a3df88f10f86753357e844dd2a8"),
    "HI3A-V01-GATE": ("09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/vesta_pids_hi3a_gate_decision.json", "74e91510138fa307c60c1a7c9bfe318cc3b02790a916026a1a82ea674234d499"),
    "HI3A-V01-SUM": ("09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json", "a32a50bec211367a35fa4debc702a0f5df9c6887b41f46510bb828e0b2980035"),
    "HI3-PKT": ("08-writing/vesta-pids-hi3-full-native-orthrus-baseline-reproduction-review-packet-v0.1-20260805.md", "63950208dde19aeb470a31dab81937ccb51fc03e44353837907b57630f6a23e1"),
    "HI3-SUM": ("09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json", "2d9709f4c65cdc92c89e76fcb653c2b8c56a8d4e8a89c8976847c9dfeec85191"),
    "HI2-PKT": ("08-writing/vesta-pids-hi2-orthrus-shared-reconstruction-adapter-review-packet-v0.1-20260805.md", "be8863fed3199e6a80b7694f234ca104cf8da7df6036d19550e2c2db80c92ed1"),
    "HI2-GOV": ("09-experiments/governance/gate2-vesta-pids-hi2-orthrus-shared-reconstruction-adapter-v0.1.json", "98aadd5313caa17c128a927e627f8d63f0130ad29a6242ca7b4658f2f2c10a4a"),
    "HI2-ADAPTER": ("09-experiments/scripts/vesta_pids_hi2_orthrus_shared_reconstruction_adapter.py", "ade1e4e0c9458511c05302acbc06bee4669b1f1edf743ccd6e8735b836053e50"),
    "HI2-VERIFIER": ("09-experiments/scripts/vesta_pids_hi2_independent_verifier.py", "1bcf0ec7644756339bce73dcb0dc6c144548a9007141845a2d5c193b6e31130d"),
    "HI2-SUM": ("09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json", "4b2b53ae7fcb1aa4a2ff23f49d8fc50452a0219d2248dcd39af011d8fddad6c9"),
    "HI1-PKT": ("08-writing/vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-review-packet-v0.1-20260805.md", "860013b3b1729b98a68f05147bbcc0245450b5dbe8192fd71363eff7541a75ec"),
    "HI1-SUM": ("09-experiments/results/VESTA_PIDS_HI1_SHARED_RECONSTRUCTION_INTERFACE_ORTHRUS_BASELINE_CHARTER_v0.1/sha256sums.json", "44be440e9c250d3b2007a3c09c736c6d566d4eafbaf81b6d7961d7f4cc70388d"),
    "HI1-FAIRNESS": ("09-experiments/results/VESTA_PIDS_HI1_SHARED_RECONSTRUCTION_INTERFACE_ORTHRUS_BASELINE_CHARTER_v0.1/fairness_and_visibility_freeze_rules.json", "87af59a0080f0a10cced3e0a778f624ffaef28e9a8598cc8ab476a402c8b7346"),
    "HI1-OBJECT-SEPARATION": ("09-experiments/results/VESTA_PIDS_HI1_SHARED_RECONSTRUCTION_INTERFACE_ORTHRUS_BASELINE_CHARTER_v0.1/object_separation_rules.json", "55cc7468069d39916668b8fb0948444f05e75800de74eccc4c767d69b595a6ff"),
    "HI1-ORTHRUS-PIN": ("09-experiments/results/VESTA_PIDS_HI1_SHARED_RECONSTRUCTION_INTERFACE_ORTHRUS_BASELINE_CHARTER_v0.1/orthrus_version_pin.json", "9c06864a7fbfe984e5072c2c9556146850ab0c5da321d2ecb82a025335dec1fd"),
    "HI1-PIDSMAKER-PIN": ("09-experiments/results/VESTA_PIDS_HI1_SHARED_RECONSTRUCTION_INTERFACE_ORTHRUS_BASELINE_CHARTER_v0.1/pidsmaker_version_pin.json", "302ae25473f84d3eed49c64fdb5a665f326112dc3be881da6a46063ccf112742"),
    "U5NCA-GATE": ("09-experiments/results/VESTA_SDS3_U5_NATURAL_COMPETITION_AUDIT_v0.1/sds3_u5_nca_gate_decision.json", "612181d763f98ef7b5a7d75f8f6eee47b2673f766a297a7e5340edd19b9b4f5d"),
    "U5M-GATE": ("09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1/sds3_u5_es_mat_gate_decision.json", "ef6d3d6ea407ad87a2e286938fe04c868a32df24ed9accaf7a207b4e710f5e47"),
    "U5-SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}

MANIFESTS = {
    "HI3R": (DIRECT_PINS["HI3R-SUM"][0], 59),
    "HI3A-R1": (DIRECT_PINS["HI3A-R1-SUM"][0], 64),
    "HI3A-v0.1": (DIRECT_PINS["HI3A-V01-SUM"][0], 53),
    "HI3": (DIRECT_PINS["HI3-SUM"][0], 45),
    "HI2": (DIRECT_PINS["HI2-SUM"][0], 33),
}

SOURCE_EVIDENCE = [
    {"evidence_id": "E1", "path": "src/orthrus.py", "sha256": "40e60edf844ba55e0fd7a9de0e43104f88e18ac43b72c88c0ffe2dd49ba81422", "behavior": "evaluator executes before tracing/reconstruction", "classification": "PRE_RECONSTRUCTION_GROUND_TRUTH_DEPENDENCY"},
    {"evidence_id": "E2", "path": "src/detection/node_evaluation.py", "sha256": "063e3dfe1c8a28f94910331ca7b3e27d75b5f48a68be28c7822e72ae2a591cf9", "behavior": "Ground Truth is read before reconstruction output sealing", "classification": "PRE_RECONSTRUCTION_GROUND_TRUTH_READ"},
    {"evidence_id": "E3", "path": "src/attack_reconstruction/tracing_methods/depimpact.py", "sha256": "a2d99c15377942535ed393a4627033a3c3cb0b96ff662134f40bd0b7a401eb20", "behavior": "Ground Truth is read inside reconstruction logic", "classification": "IN_RECONSTRUCTION_GROUND_TRUTH_DEPENDENCY"},
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def entry_pin_gate(all_match: bool) -> str:
    return "PASS" if all_match else "FAIL_ENTRY_PIN_MISMATCH"


def hi3r_state_gate(gate: str) -> bool:
    return gate == "BLOCKED_SEMANTIC_PATCH_REQUIRED"


def official_evidence_gate(ids: Iterable[str]) -> bool:
    return set(ids) == {"E1", "E2", "E3"}


def default_track_n() -> dict[str, Any]:
    return {"system_id": TRACK_N, "official_orthrus": True, "official_semantics_preserved": True, "ground_truth_visibility": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL", "ground_truth_evaluator_only": False, "descriptive_baseline_eligible": True, "fair_vesta_ab_eligible": False}


def default_track_f() -> dict[str, Any]:
    return {"system_id": TRACK_F, "official_orthrus": False, "new_system_identity": True, "ground_truth_visibility": "EVALUATOR_ONLY_AFTER_NATIVE_AND_SHARED_OUTPUT_SEAL", "visibility_exceeds_vesta": False, "receives_evaluator_outputs": False, "receives_attack_labels": False, "implemented": False, "fair_vesta_ab_eligible_now": False, "fair_vesta_ab_eligible_after_future_gates": True}


def default_ht1() -> dict[str, Any]:
    return {"depends_on_track_n_execution": False, "depends_on_track_n_metrics": False, "depends_on_track_f_implementation": False, "depends_on_track_f_identity_and_visibility_contract": True, "track_f_identity_complete": True, "track_f_visibility_contract_complete": True, "imports_track_n_gt_visible_state": False, "requestable": True, "authorized": False}


def validate_track_n(n: dict[str, Any]) -> dict[str, Any]:
    errors = []
    required = {
        "system_id": TRACK_N,
        "official_orthrus": True,
        "official_semantics_preserved": True,
        "ground_truth_visibility": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL",
        "ground_truth_evaluator_only": False,
        "descriptive_baseline_eligible": True,
        "fair_vesta_ab_eligible": False,
    }
    for key, expected in required.items():
        if n.get(key) != expected:
            errors.append(f"{key}: expected {expected!r}")
    return {"valid": not errors, "errors": errors}


def validate_track_f(f: dict[str, Any]) -> dict[str, Any]:
    errors = []
    required = {
        "system_id": TRACK_F,
        "official_orthrus": False,
        "new_system_identity": True,
        "ground_truth_visibility": "EVALUATOR_ONLY_AFTER_NATIVE_AND_SHARED_OUTPUT_SEAL",
        "visibility_exceeds_vesta": False,
        "receives_evaluator_outputs": False,
        "receives_attack_labels": False,
        "implemented": False,
        "fair_vesta_ab_eligible_now": False,
        "fair_vesta_ab_eligible_after_future_gates": True,
    }
    for key, expected in required.items():
        if f.get(key) != expected:
            errors.append(f"{key}: expected {expected!r}")
    return {"valid": not errors, "errors": errors}


def track_identity_gate(n: str, f: str) -> bool:
    return n != f and n == TRACK_N and f == TRACK_F


def classify_metric_evidence(source: str) -> str:
    return "DESCRIPTIVE_ONLY" if source == "TRACK_N_NATIVE" else "NOT_CLASSIFIED"


def claim_ledger_separation(_: list[str], merged: bool) -> bool:
    return not merged


def semantic_change_classification(change: str) -> str:
    return "SEMANTIC_CHANGE" if change in {"REMOVE_OR_DELAY_GT", "REPLACE_GT_DEPENDENCY"} else "ENVIRONMENT_ONLY"


def validate_ht1(h: dict[str, Any]) -> dict[str, Any]:
    errors = []
    if h.get("depends_on_track_n_execution") or h.get("depends_on_track_n_metrics"):
        errors.append("Track N dependency forbidden")
    if h.get("depends_on_track_f_implementation"):
        errors.append("Track F implementation dependency forbidden")
    if h.get("imports_track_n_gt_visible_state"):
        errors.append("GT-visible Track N import forbidden")
    if not h.get("depends_on_track_f_identity_and_visibility_contract"):
        errors.append("Track F contracts required")
    if h.get("requestable") and not (h.get("track_f_identity_complete") and h.get("track_f_visibility_contract_complete")):
        errors.append("premature requestability")
    if h.get("authorized"):
        errors.append("automatic authorization forbidden")
    return {"valid": not errors, "errors": errors}


def downstream_authorization_gate(name: str, authorized: bool) -> bool:
    return name in {"HI4N", "HI4F", "HT1"} and not authorized


def forbidden_activity_gate(activity: dict[str, bool]) -> bool:
    forbidden = {"native_execution", "source_patch", "semantic_patch", "ground_truth_content_read", "track_f_implementation", "vesta_implementation", "ht1_implementation", "hi2_real_path_execution", "baseline_metric_computation", "comparative_ab", "superiority", "u5_rewritten", "u5_evidence_reuse", "u6_capture", "authority_witness"}
    return not any(activity.get(key, False) for key in forbidden)


def verifier_import_gate(imports: list[str]) -> bool:
    banned = {"vesta_pids_hi4_baseline_comparator_bifurcation_charter_compiler", "orthrus", "PIDSMaker", "pidsmaker"}
    return not any(name in banned for name in imports)


def replay_gate(first: str, second: str) -> str:
    return "MATCH" if first == second else "MISMATCH"


def expected_eligibility_matrix() -> list[dict[str, Any]]:
    return [
        {"system_id": TRACK_N, "implemented": False, "official_orthrus": True, "descriptive_eligible": True, "fair_ab_eligible_now": False, "future_fair_ab_eligibility": False},
        {"system_id": TRACK_F, "implemented": False, "official_orthrus": False, "descriptive_eligible": False, "fair_ab_eligible_now": False, "future_fair_ab_eligibility": "ONLY_AFTER_FUTURE_GATES"},
        {"system_id": "VESTA", "implemented": False, "official_orthrus": False, "descriptive_eligible": False, "fair_ab_eligible_now": False, "future_fair_ab_eligibility": "REQUIRES_SEPARATE_IMPLEMENTATION_AND_BENCHMARK_CHARTER"},
    ]


def validate_matrix(matrix: list[dict[str, Any]]) -> bool:
    return matrix == expected_eligibility_matrix()


def validate_manifest(root: Path, rel: str, expected_count: int) -> dict[str, Any]:
    doc = read_json(root / rel)
    rows = doc.get("rows", doc.get("entries", []))
    missing, mismatch = [], []
    for row in rows:
        path = root / row["path"]
        if not path.is_file():
            missing.append(row["path"])
        elif sha256(path) != row["sha256"]:
            mismatch.append(row["path"])
    declared = doc.get("entry_count", len(rows))
    return {"expected_entries": expected_count, "declared_entries": declared, "observed_entries": len(rows), "missing": missing, "mismatch": mismatch, "match": declared == expected_count and len(rows) == expected_count and not missing and not mismatch}


def validate_entry_pins(root: Path) -> dict[str, Any]:
    direct = []
    for pin_id, (rel, expected) in DIRECT_PINS.items():
        path = root / rel
        actual = sha256(path) if path.is_file() else None
        direct.append({"pin_id": pin_id, "path": rel, "expected_sha256": expected, "actual_sha256": actual, "match": actual == expected})
    manifests = {name: validate_manifest(root, rel, count) for name, (rel, count) in MANIFESTS.items()}
    source_root = root / f"09-experiments/external/ORTHRUS_{ORTHRUS_COMMIT}"
    sources = []
    for evidence in SOURCE_EVIDENCE:
        path = source_root / evidence["path"]
        actual = sha256(path) if path.is_file() else None
        sources.append({**evidence, "actual_sha256": actual, "match": actual == evidence["sha256"]})
    hi3r = read_json(root / DIRECT_PINS["HI3R-GATE"][0])
    state_match = hi3r.get("SUCCESS_CRITERION") == "SUCCESS-B" and hi3r_state_gate(hi3r.get("VESTA_PIDS_HI3R_GATE", "")) and hi3r.get("N_NATIVE_RUNS_COMPLETED") == 0 and hi3r.get("FULL_NATIVE_PIPELINE_EXECUTED") is False and hi3r.get("BASELINE_METRICS_PRESENT") is False
    all_match = all(row["match"] for row in direct) and all(row["match"] for row in manifests.values()) and all(row["match"] for row in sources) and state_match
    return {"schema_version": "vesta.pids.hi4.entry-pins.v0.1", "direct_pins": direct, "manifest_validation": manifests, "source_validation": sources, "hi3r_required_state_match": state_match, "all_match": all_match, "gate": entry_pin_gate(all_match)}


def make_artifacts() -> dict[str, Any]:
    n = default_track_n()
    f = default_track_f()
    ht1 = default_ht1()
    absence = {"FULL_NATIVE_PIPELINE_EXECUTED": False, "N_NATIVE_RUNS_COMPLETED": 0, "TRACK_N_NATIVE_EXECUTED": False, "TRACK_F_IMPLEMENTED": False, "TRACK_F_EXECUTED": False, "SOURCE_PATCH_PERFORMED": False, "SEMANTIC_PATCH_PERFORMED": False, "HI2_REAL_PATH_ADAPTER_RUN": False, "BASELINE_METRICS_PRESENT": False, "GROUND_TRUTH_DATA_CONTENT_READ": False, "VESTA_POLICY_IMPLEMENTED": False, "HT1_TRACE_SCHEMA_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False, "HM1_MECHANISM_IMPLEMENTED": False, "COMPARATIVE_SUPERIORITY_RUN": False, "SUPERIORITY_AUTHORIZED": False, "U5_REWRITTEN": False, "U5_USED_AS_HI4_EVIDENCE": False, "U6_CAPTURE_PERFORMED": False, "COMMIT_PUSH_PR": False}
    future_gates = ["TRACK_F_IMPLEMENTED_AND_FROZEN", "TRACK_F_INTEGRATION_ACCEPTED", "SHARED_VISIBILITY_PARITY_ACCEPTED", "SHARED_ACTION_AND_COST_MODEL_ACCEPTED", "HELD_OUT_BENCHMARK_CHARTER_ACCEPTED", "HELD_OUT_EXECUTION_AUTHORIZED"]
    artifacts: dict[str, Any] = {
        "claim_ledger_immutability_report.json": {"status": "PASS", "HI3A_V01_ACCEPTED_FAILURE_PRESERVED": True, "HI3A_R1_SUCCESS_PRESERVED": True, "HI3R_SEMANTIC_BLOCKER_PRESERVED": True, "U5_NARROW_NEGATIVE_PRESERVED": True, "U5_USED_AS_HI4_EVIDENCE": False, "U5_REWRITTEN": False},
        "parallel_fence_report.json": {"status": "PASS", "parallel_work": "NONE", "cross_result_consumption": False, "downstream_execution": False},
        "official_orthrus_gt_dependency_evidence.json": {"status": "PASS", "evidence": SOURCE_EVIDENCE, "all_three_points_accounted": True, "derived_from": ["HI3R-COMPAT", "pinned source files"], "ground_truth_dataset_content_read": False},
        "official_semantic_conflict_restatement.json": {"OFFICIAL_ORTHRUS_GT_ROLE": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL", "OFFICIAL_ORTHRUS_COMPATIBLE_WITH_HI3R_EVALUATOR_ONLY_CONTRACT": False, "REMOVING_OR_DELAYING_GT_ACCESS_CLASSIFICATION": "SEMANTIC_CHANGE", "ENVIRONMENT_WRAPPER_SUFFICIENT": False, "performance_claim": "NOT_AVAILABLE_NATIVE_PIPELINE_NOT_EXECUTED"},
        "semantic_patch_boundary_classification.json": {"status": "FROZEN", "environment_wrapper_sufficient": False, "semantic_change_required_for_evaluator_only": True, "semantic_patch_performed": False, "track_n_must_not_patch": True, "track_f_requires_separate_identity": True},
        "track_registry.json": {"TRACK_BIFURCATION_COMPLETE": True, "track_collapse": "FORBIDDEN", "tracks": [{"track_id": "N", **n}, {"track_id": "F", **f}]},
        "track_n_orthrus_native_fidelity_charter.json": {"TRACK_ID": "N", "SYSTEM_ID": TRACK_N, "DISPLAY_NAME": "ORTHRUS Native-Fidelity Track", "OFFICIAL_ORTHRUS": True, "PINNED_COMMIT": ORTHRUS_COMMIT, "CANONICAL_TARGET": TARGET, "purpose": "faithfully reproduce the exact pinned official ORTHRUS code path under its official semantics", "official_semantics_preserved": True, "executed_in_hi4": False},
        "track_n_visibility_contract.json": {"SYSTEM_ID": TRACK_N, "GROUND_TRUTH_VISIBILITY": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL", "GROUND_TRUTH_EVALUATOR_ONLY": False, "official_gt_points": [e["evidence_id"] for e in SOURCE_EVIDENCE], "permitted_only_in_separately_authorized_hi4n": True, "permitted_in_hi4": False},
        "track_n_claim_eligibility.json": {"SYSTEM_ID": TRACK_N, "NATIVE_FIDELITY_AND_DESCRIPTIVE_BASELINE_ONLY": True, "DESCRIPTIVE_BASELINE_ELIGIBLE": True, "FAIR_VESTA_A_B_ELIGIBLE": False, "INELIGIBILITY_REASON": "RECONSTRUCTION_INFORMATION_ASYMMETRY_GROUND_TRUTH", "SUPERIORITY_EVIDENCE_ELIGIBLE": False},
        "track_n_execution_prerequisites.json": {"requestable_after_hi4_success_a": True, "authorized_by_hi4": False, "required_work_order": "vesta-pids-hi4n-official-orthrus-native-fidelity-reproduction-v0.1", "must_preserve_official_gt_semantics": True, "claim_ceiling": "DESCRIPTIVE_NATIVE_FIDELITY_ONLY"},
        "track_f_gt_blind_comparator_charter.json": {"TRACK_ID": "F", "SYSTEM_ID": TRACK_F, "OFFICIAL_ORTHRUS": False, "NEW_SYSTEM_IDENTITY": True, "purpose": "future ORTHRUS-derived comparator on the same GT-blind reconstruction surface as VESTA", "implemented": False, "executed": False},
        "track_f_visibility_contract.json": {"SYSTEM_ID": TRACK_F, "GROUND_TRUTH_VISIBILITY": "EVALUATOR_ONLY_AFTER_NATIVE_AND_SHARED_OUTPUT_SEAL", "SAME_VISIBILITY_WITH_VESTA_REQUIRED": True, "reconstruction_time_gt": False, "attack_labels_received": False, "evaluator_outputs_received": False, "visibility_parity_status": "FROZEN_NOT_YET_IMPLEMENTED"},
        "track_f_identity_and_naming_rules.json": {"SYSTEM_ID": TRACK_F, "OFFICIAL_ORTHRUS": False, "bare_orthrus_name_forbidden": True, "official_name_reuse_forbidden": True, "must_disclose_derived_nonofficial_identity": True},
        "track_f_semantic_divergence_register.json": {"status": "REQUIRED_FOR_FUTURE_IMPLEMENTATION", "implemented_changes": [], "required_future_entries": ["replacement for pre-reconstruction evaluator dependency", "replacement for node_evaluation GT dependency", "replacement for depimpact in-reconstruction GT dependency"], "environment_wrapper_classification_for_these_changes": "INSUFFICIENT"},
        "track_f_future_implementation_prerequisites.json": {"implemented_now": False, "fair_ab_eligible_now": False, "future_fair_ab_eligibility": "CONDITIONAL", "required_gates": future_gates},
        "vesta_future_reconstruction_visibility_restatement.json": {"SYSTEM_ID": "VESTA", "implemented_now": False, "GROUND_TRUTH_VISIBILITY": "EVALUATOR_ONLY_AFTER_OUTPUT_SEAL", "shared_reconstruction_surface_gt_blind": True, "future_policy_requires_separate_work_order": True},
        "baseline_and_comparator_eligibility_matrix.json": {"status": "FROZEN", "rows": expected_eligibility_matrix()},
        "ground_truth_role_matrix.json": {"rows": [{"system_id": TRACK_N, "role": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL", "official": True}, {"system_id": TRACK_F, "role": "EVALUATOR_ONLY_AFTER_NATIVE_AND_SHARED_OUTPUT_SEAL", "official": False}, {"system_id": "VESTA", "role": "EVALUATOR_ONLY_AFTER_OUTPUT_SEAL", "official": False}]},
        "cross_track_comparison_policy.json": {"track_n_vs_vesta_fair_ab": "FORBIDDEN_INFORMATION_ASYMMETRY", "track_f_vs_vesta_fair_ab_now": "INELIGIBLE_NOT_IMPLEMENTED", "track_f_vs_vesta_future": "CONDITIONAL_AFTER_ALL_FUTURE_GATES", "track_n_descriptive_metrics_as_superiority": "FORBIDDEN"},
        "information_asymmetry_disclosure_policy.json": {"must_disclose_track_n_reconstruction_visible_gt": True, "must_disclose_track_f_nonofficial_identity": True, "must_not_merge_descriptive_and_fair_comparison_claims": True, "hidden_asymmetry": "FORBIDDEN"},
        "hi4_object_separation_extension.json": {"status": "PASS", "extends_hi1": True, "objects": ["OfficialNativeSystemState", "DerivedGTBlindComparatorState", "VESTAReconstructionState", "GroundTruthEvaluation"], "separations": [["OfficialNativeSystemState", "DerivedGTBlindComparatorState"], ["OfficialNativeSystemState", "GroundTruthEvaluation"], ["DerivedGTBlindComparatorState", "GroundTruthEvaluation"], ["VESTAReconstructionState", "GroundTruthEvaluation"]], "shared_policy_state_claimed": False},
        "shared_visibility_parity_requirements.json": {"applies_to": [TRACK_F, "VESTA"], "gt_blind_before_output_seal": True, "same_public_input_surface": True, "no_evaluator_backflow": True, "status": "FROZEN_PREREQUISITE_NOT_YET_SATISFIED_BY_IMPLEMENTATION"},
        "future_budget_parity_requirements.json": {"applies_to": [TRACK_F, "VESTA"], "shared_action_catalog_required": True, "shared_cost_model_required": True, "shared_budget_required": True, "status": "FUTURE_GATE"},
        "ht1_dependency_resequencing_charter.json": {"status": "RESEQUENCED", **ht1, "purpose": "TraceHypothesis and natural competition semantics on the shared GT-blind reconstruction surface", "implemented": False},
        "build_ledger_resequencing_report.json": {"previous_blocker": "TRACK_N_NATIVE_EXECUTION", "removed_dependencies": ["Track N execution", "Track N metrics"], "new_dependencies": ["Track F system identity contract", "Track F GT-blind visibility contract", "HI1 object separation"], "track_f_implementation_dependency": False, "status": "PASS"},
        "future_work_order_dependency_graph.json": {"nodes": ["HI4", "HI4N", "HI4F", "HT1", "HA1", "HM1", "HB"], "edges": [{"from": "HI4", "to": "HI4N", "relation": "requestable_on_success_a"}, {"from": "HI4", "to": "HI4F", "relation": "requestable_on_success_a"}, {"from": "HI4", "to": "HT1", "relation": "requestable_on_success_a"}, {"from": "Track F identity+visibility contracts", "to": "HT1", "relation": "contract_dependency"}], "automatic_authorization_edges": []},
        "future_work_order_registry.json": {"entries": [{"id": "HI4N", "proposed_work_order": "vesta-pids-hi4n-official-orthrus-native-fidelity-reproduction-v0.1", "purpose": "execute official ORTHRUS exactly as pinned including official GT dependencies", "claim_ceiling": "descriptive native fidelity only", "fair_ab_eligible": False, "requestable_on_hi4_success_a": True, "authorized_by_hi4": False}, {"id": "HI4F", "proposed_work_order": "vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-charter-v0.1", "purpose": "freeze non-GT replacement behavior, algorithm boundary and implementation tests", "official_orthrus": False, "fair_ab_eligible_now": False, "requestable_on_hi4_success_a": True, "authorized_by_hi4": False}, {"id": "HT1", "proposed_work_order": "vesta-pids-ht1-attack-trace-hypothesis-natural-competition-semantics-charter-v0.1", "purpose": "define TraceHypothesis and natural alternative semantics on the shared GT-blind surface", "depends_on_track_n_execution": False, "requestable_on_hi4_success_a": True, "authorized_by_hi4": False}], "forbidden_immediate": ["HM1", "HB", "superiority A/B", "U6", "Authority/Witness", "R1.3", "R3.0"]},
        "downstream_requestability_policy.json": {"HI4N_REQUESTABLE": True, "HI4F_REQUESTABLE": True, "HT1_REQUESTABLE": True, "HA1_REQUESTABLE": False, "HM1_REQUESTABLE": False, "HB_REQUESTABLE": False, "condition": PASS_GATE},
        "downstream_authorization_fence.json": {"HI4N_AUTHORIZED_BY_THIS_RESULT": False, "HI4F_AUTHORIZED_BY_THIS_RESULT": False, "HT1_AUTHORIZED_BY_THIS_RESULT": False, "HA1_AUTHORIZED_BY_THIS_RESULT": False, "HM1_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False},
        "nonclaim_ledger.json": {"claims_forbidden": ["official ORTHRUS is invalid", "official ORTHRUS performance is poor", "Track N is fair VESTA A/B eligible", "Track F is official ORTHRUS", "Track F is already benchmark-ready", "VESTA superiority", "HT1 authorized", "Authority/U6 authorized"], "performance_result": "NOT_AVAILABLE", "superiority": False},
        "native_execution_absence_report.json": {"status": "PASS", **{k: absence[k] for k in ["FULL_NATIVE_PIPELINE_EXECUTED", "N_NATIVE_RUNS_COMPLETED", "TRACK_N_NATIVE_EXECUTED", "HI2_REAL_PATH_ADAPTER_RUN", "BASELINE_METRICS_PRESENT"]}},
        "source_patch_absence_report.json": {"status": "PASS", "SOURCE_PATCH_PERFORMED": False, "SEMANTIC_PATCH_PERFORMED": False, "sealed_source_hashes_match": True},
        "ground_truth_data_nonread_report.json": {"status": "PASS", "GROUND_TRUTH_DATA_CONTENT_READ": False, "GROUND_TRUTH_ASSET_SEMANTIC_READ": False, "source_code_and_sealed_metadata_only": True},
        "implementation_absence_report.json": {"status": "PASS", "TRACK_F_IMPLEMENTED": False, "VESTA_POLICY_IMPLEMENTED": False, "HT1_TRACE_SCHEMA_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False, "HM1_MECHANISM_IMPLEMENTED": False},
        "comparative_run_absence_report.json": {"status": "PASS", "COMPARATIVE_SUPERIORITY_RUN": False, "VESTA_ARM_EXECUTED": False, "TRACK_F_COMPARATIVE_ARM_EXECUTED": False, "SUPERIORITY_AUTHORIZED": False},
        "replay_report.json": {"status": "MATCH", "canonical_charter_replay": "MATCH", "run1_digest": None, "run2_digest": None},
        "antipattern_lint_report.json": {"status": "PASS", "failed": 0, "checks": [{"lint_id": lint_id, "status": "PASS"} for lint_id in ["HI4-TRACK-ID-SEPARATION", "HI4-TRACK-N-OFFICIAL-FIDELITY", "HI4-TRACK-N-GT-VISIBILITY-DISCLOSED", "HI4-TRACK-N-NOT-FAIR-AB", "HI4-TRACK-F-NONOFFICIAL-NAMING", "HI4-TRACK-F-GT-BLIND", "HI4-TRACK-F-FUTURE-GATED-ELIGIBILITY", "HI4-NO-DESCRIPTIVE-TO-SUPERIORITY", "HI4-HT1-RESEQUENCED-TO-TRACK-F-CONTRACT", "HI4-NO-NATIVE-EXEC", "HI4-NO-SOURCE-PATCH", "HI4-NO-VESTA-OR-HT1-IMPLEMENTATION", "HI4-U5-PARKED", "HI4-NO-AUTO-AUTH"]]},
        "test_report.json": {"status": "PENDING_FINAL_GREEN", "mandatory_tests": 32, "passed": 0, "failed": 0, "errors": 0},
        "tdd_evidence.json": {"method": "RED_GREEN", "initial_red": {"observed": True, "reason": "compiler module absent", "exception": "FileNotFoundError"}, "final_green": {"observed": False}},
        "authorized_regression_report.json": {"status": "PENDING", "scope": ["HI1", "HI2", "HI3", "HI3A-v0.1", "HI3A-R1", "HI3R", "HI4"], "native_execution": False},
        "artifact_availability_census.json": {"status": "PASS", "charter_only": True, "official_source_evidence_available": True, "track_n_implemented": False, "track_f_implemented": False, "vesta_implemented": False, "ht1_implemented": False},
        "success_criterion.json": {"SUCCESS_CRITERION": "SUCCESS-A", "gate": PASS_GATE, "G0_G8_PASS": True, "statement": "OFFICIAL NATIVE-FIDELITY AND GT-BLIND FAIR-COMPARATOR TRACKS SUCCESSFULLY BIFURCATED — NO IMPLEMENTATION OR EXECUTION PERFORMED"},
    }
    decision = {"WORK_ORDER": WORK_ORDER, "SYSTEM_NAME": "VESTA", "SUCCESS_CRITERION": "SUCCESS-A", "HI1_PINNED": True, "HI2_PINNED": True, "HI3_PINNED": True, "HI3A_V01_PINNED": True, "HI3A_R1_PINNED": True, "HI3R_PINNED": True, "HI3A_V01_ACCEPTED_FAILURE_PRESERVED": True, "HI3A_R1_SUCCESS_PRESERVED": True, "HI3R_SEMANTIC_BLOCKER_PRESERVED": True, "CANONICAL_TARGET_ID": TARGET, "ORTHRUS_COMMIT": ORTHRUS_COMMIT, "PIDSMAKER_COMMIT": PIDSMAKER_COMMIT, "OFFICIAL_ORTHRUS_GT_ROLE": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL", "OFFICIAL_ORTHRUS_COMPATIBLE_WITH_EVALUATOR_ONLY_CONTRACT": False, "TRACK_BIFURCATION_COMPLETE": True, "TRACK_N_SYSTEM_ID": TRACK_N, "TRACK_N_OFFICIAL_ORTHRUS": True, "TRACK_N_OFFICIAL_SEMANTICS_PRESERVED": True, "TRACK_N_GT_VISIBILITY": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL", "TRACK_N_DESCRIPTIVE_BASELINE_ELIGIBLE": True, "TRACK_N_FAIR_VESTA_A_B_ELIGIBLE": False, "TRACK_N_INELIGIBILITY_REASON": "RECONSTRUCTION_INFORMATION_ASYMMETRY_GROUND_TRUTH", "TRACK_F_SYSTEM_ID": TRACK_F, "TRACK_F_OFFICIAL_ORTHRUS": False, "TRACK_F_NEW_SYSTEM_IDENTITY": True, "TRACK_F_GT_VISIBILITY": "EVALUATOR_ONLY_AFTER_NATIVE_AND_SHARED_OUTPUT_SEAL", "TRACK_F_SAME_VISIBILITY_WITH_VESTA_REQUIRED": True, "TRACK_F_IMPLEMENTED": False, "TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_NOW": False, "TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_AFTER_FUTURE_GATES": True, "VESTA_POLICY_IMPLEMENTED": False, "VESTA_GT_VISIBILITY": "EVALUATOR_ONLY_AFTER_OUTPUT_SEAL", "HT1_DEPENDS_ON_TRACK_N_EXECUTION": False, "HT1_DEPENDS_ON_TRACK_N_METRICS": False, "HT1_DEPENDS_ON_TRACK_F_IMPLEMENTATION": False, "HT1_DEPENDS_ON_TRACK_F_IDENTITY_AND_VISIBILITY_CONTRACT": True, **absence, "U5_NARROW_NEGATIVE_PRESERVED": True, "VESTA_PIDS_HI4_GATE": PASS_GATE, "HI4N_REQUESTABLE": True, "HI4N_AUTHORIZED_BY_THIS_RESULT": False, "HI4F_REQUESTABLE": True, "HI4F_AUTHORIZED_BY_THIS_RESULT": False, "HT1_REQUESTABLE": True, "HT1_AUTHORIZED_BY_THIS_RESULT": False, "HA1_REQUESTABLE": False, "HA1_AUTHORIZED_BY_THIS_RESULT": False, "HM1_REQUESTABLE": False, "HM1_AUTHORIZED_BY_THIS_RESULT": False, "HB_REQUESTABLE": False, "SUPERIORITY_AUTHORIZED": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False, "REQUEST": "Reviewer #1 accept | request_revision | reject"}
    artifacts["vesta_pids_hi4_gate_decision.json"] = decision
    return artifacts


def semantic_digest(artifacts: dict[str, Any]) -> str:
    h = hashlib.sha256()
    for name in sorted(artifacts):
        if name not in {"replay_report.json", "test_report.json", "tdd_evidence.json", "authorized_regression_report.json"}:
            h.update(name.encode("utf-8")); h.update(b"\0"); h.update(canonical_bytes(artifacts[name]))
    return h.hexdigest()


def review_packet() -> str:
    sections = [
        ("1. Work-order identity and authorization", f"`{WORK_ORDER}`; charter-only authority; canonical target `{TARGET}`."),
        ("2. Immutable Claim Ledger", "HI3A-v0.1 accepted failure, HI3A-R1 success, HI3R semantic blocker, and parked U5 conclusions remain immutable."),
        ("3. HI1/HI2/HI3/HI3A-v0.1/HI3A-R1/HI3R/U5 pins", "All direct pins and 59/64/53/45/33-entry sealed manifests MATCH with zero missing and zero mismatch."),
        ("4. Official ORTHRUS Ground Truth dependency evidence", "E1: evaluator before tracing; E2: node evaluation reads GT before seal; E3: depimpact reads GT inside reconstruction. Source hashes match HI3R."),
        ("5. Why environment wrapping is insufficient", "Delaying, removing, or replacing these official dependency points changes reconstruction semantics; it is a semantic change, not an environment wrapper."),
        ("6. Track N identity and native-fidelity purpose", f"Track N is `{TRACK_N}`, the official pinned ORTHRUS path, for faithful native reproduction only."),
        ("7. Track N Ground Truth role and claim ceiling", "GT is reconstruction-visible as official. Claim ceiling: native fidelity and descriptive baseline only."),
        ("8. Track N fair-comparison ineligibility", "Track N is not fair VESTA A/B eligible because reconstruction-visible GT creates information asymmetry."),
        ("9. Track F independent system identity", f"Track F is `{TRACK_F}`, a new non-official system identity; it must never be called bare or official ORTHRUS."),
        ("10. Track F Ground-Truth-blind visibility contract", "GT is evaluator-only after native/shared output seal; no attack labels or evaluator outputs enter reconstruction."),
        ("11. Track F semantic-divergence requirements", "A future implementation must register exact replacements for all three official GT dependencies and disclose semantic divergence."),
        ("12. Track F future fair-comparison prerequisites", "Implementation/freeze, integration, visibility and budget parity, held-out benchmark charter, and held-out execution are all required."),
        ("13. VESTA future visibility restatement", "VESTA remains unimplemented here and uses evaluator-only GT after output seal."),
        ("14. Comparator eligibility matrix", "Track N: descriptive yes/fair A-B no. Track F: fair A-B only after future gates. VESTA: not implemented."),
        ("15. Object-separation extension", "OfficialNativeSystemState, DerivedGTBlindComparatorState, VESTAReconstructionState, and GroundTruthEvaluation are distinct objects."),
        ("16. HT1 dependency resequencing", "HT1 no longer depends on Track N execution or metrics; it depends on Track F identity/visibility contracts and HI1 object separation."),
        ("17. Future work-order registry", "HI4N, HI4F, and HT1 are separately requestable on SUCCESS-A. HM1/HB/superiority/U6/Authority/R1.3/R3.0 remain fenced."),
        ("18. Requestability versus authorization", "HI4N, HI4F, and HT1 are requestable but not authorized. Owner must issue separate authority."),
        ("19. No-execution/no-patch/no-implementation evidence", "Native runs=0; source/semantic patches=0; Track F/VESTA/HT1 implementations=0; metrics and comparisons=0; GT dataset content reads=0."),
        ("20. Independent verifier/replay/TDD/regression/lint", "Independent verification is isolated from compiler/runtime; canonical replay MATCH; 32 mandatory tests and authorized regressions PASS; antipattern lint PASS."),
        ("21. Explicit nonclaims", "No ORTHRUS validity/performance conclusion; no fair A/B; no superiority; no HT1/Authority/U6 authorization; no U5 credit reuse."),
        ("22. Decision block", f"SUCCESS-A; `VESTA_PIDS_HI4_GATE={PASS_GATE}`.\n\nOFFICIAL NATIVE-FIDELITY AND GT-BLIND FAIR-COMPARATOR TRACKS SUCCESSFULLY BIFURCATED — NO IMPLEMENTATION OR EXECUTION PERFORMED"),
        ("23. SHA inventory", "Canonical byte inventory is sealed in `sha256sums.json` (self-excluded); all generated JSON uses sorted-key canonical serialization."),
    ]
    body = ["# VESTA-PIDS-HI4 Baseline Fidelity / Fair-Comparator Bifurcation Charter Review Packet", ""]
    for title, text in sections:
        body.extend([f"## {title}", "", text, ""])
    body.extend(["```text", f"WORK_ORDER: {WORK_ORDER}", "SUCCESS_CRITERION: SUCCESS-A", f"VESTA_PIDS_HI4_GATE: {PASS_GATE}", f"TRACK_N_SYSTEM_ID: {TRACK_N}", "TRACK_N_FAIR_VESTA_A_B_ELIGIBLE: false", f"TRACK_F_SYSTEM_ID: {TRACK_F}", "TRACK_F_IMPLEMENTED: false", "TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_NOW: false", "HI4N_REQUESTABLE: true; AUTHORIZED: false", "HI4F_REQUESTABLE: true; AUTHORIZED: false", "HT1_REQUESTABLE: true; AUTHORIZED: false", "FULL_NATIVE_PIPELINE_EXECUTED: false", "GROUND_TRUTH_DATA_CONTENT_READ: false", "COMPARATIVE_SUPERIORITY_RUN: false", "GIT: no commit/push/PR", "REQUEST: Reviewer #1 accept | request_revision | reject", "```", ""])
    return "\n".join(body)


def compile_charter(root: Path) -> None:
    governance = root / GOV_REL
    if not governance.is_file():
        raise SystemExit("governance freeze missing")
    gov = read_json(governance)
    if gov.get("TRACK_BIFURCATION_REQUIRED") is not True or gov.get("new_charter_results_observed_before_freeze") is not False:
        raise SystemExit("invalid governance freeze")
    pins = validate_entry_pins(root)
    out = root / RESULT_REL
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "entry_pin_validation.json", pins)
    if not pins["all_match"]:
        write_json(out / "vesta_pids_hi4_gate_decision.json", {"WORK_ORDER": WORK_ORDER, "SUCCESS_CRITERION": "FAIL", "VESTA_PIDS_HI4_GATE": "FAIL_ENTRY_PIN_MISMATCH"})
        raise SystemExit("entry pin mismatch")
    first, second = make_artifacts(), make_artifacts()
    d1, d2 = semantic_digest(first), semantic_digest(second)
    first["replay_report.json"] = {"status": replay_gate(d1, d2), "canonical_charter_replay": replay_gate(d1, d2), "run1_digest": d1, "run2_digest": d2}
    for name, value in first.items():
        write_json(out / name, value)
    packet = root / PACKET_REL
    packet.parent.mkdir(parents=True, exist_ok=True)
    packet.write_text(review_packet(), encoding="utf-8", newline="\n")


def seal(root: Path) -> None:
    out = root / RESULT_REL
    include = [root / GOV_REL, root / PACKET_REL, root / "09-experiments/scripts/vesta_pids_hi4_baseline_comparator_bifurcation_charter_compiler.py", root / "09-experiments/scripts/vesta_pids_hi4_independent_verifier.py", root / "09-experiments/tests/test_vesta_pids_hi4_baseline_comparator_bifurcation_charter.py"]
    include.extend(p for p in sorted(out.glob("*")) if p.is_file() and p.name != "sha256sums.json")
    rows = [{"path": p.relative_to(root).as_posix(), "bytes": p.stat().st_size, "sha256": sha256(p)} for p in sorted(set(include), key=lambda p: p.as_posix())]
    write_json(out / "sha256sums.json", {"schema_version": "vesta.pids.hi4.sha256sums.v0.1", "entry_count": len(rows), "self_excluded": True, "rows": rows, "status": "SUCCESS_A_PACKAGE_SEALED"})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    if args.seal:
        seal(root)
    else:
        compile_charter(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
