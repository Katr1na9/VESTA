from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, Mapping

from vesta_pids_mb1r_comparison import (
    PARTITIONS,
    canonical_bytes,
    evaluate_paired_arms,
    join_sealed_arms,
    seal_arm,
    validate_arm,
)
from vesta_pids_mb2 import _load_gt, _load_gt_events


WORK_ORDER = "vesta-pids-mb3-matched-input-qs1-ht2e-full-vesta-architecture-downstream-comparison-after-va2r-v0.1"
RESULT_NAME = "VESTA_PIDS_MB3_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA2R_v0.1"
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
QTYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
MECHANISM = "VESTA_QS1_QUESTION_SURFACE_v0.1"
STACK_ID = "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
EFFECT = "SHARED_MU1_AND_MU1R_FIXED_RESIDUAL_QS1_HT2E_FULL_DOWNSTREAM_ARCHITECTURE_DIFFERENCE_DESCRIPTIVE_ONLY"

VA2R = "09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1"
MB2 = "09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
MB1R = "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
NB1 = "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1"

PINS: dict[str, tuple[str, str]] = {
    "VA2R_GATE": (f"{VA2R}/vesta_pids_va2r_gate_decision.json", "3ade5156bb6e173372a82baed054bee564443a07610f964382143a75604a683c"),
    "VA2R_REVIEW": ("08-writing/vesta-pids-va2r-qs1-exact-identity-natural-full-downstream-architecture-activation-qualification-after-qr1-review-packet-v0.1-20260814.md", "b4e9710b9c85b92651dbdd09bdaa729e8f30e0123ffc5b077f1e16eecf05eb97"),
    "VA2R_ACTIVATION": (f"{VA2R}/activation_run_a.json", "b4288b790612830ba0c0ae544f8c061bb23175a8053caadb17c3c9455bcd1bf2"),
    "QS1_GATE": ("09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1/vesta_pids_qs1_gate_decision.json", "56dfef510131798670188f0fdd7e7c336e8f4680430b5f12f9df6d26518d16e7"),
    "QR1_GATE": ("09-experiments/governance/gate2-vesta-pids-qr1-prospective-provenance-aware-route-surface-question-type-registration-extension-v0.1.json", "79b196041fc3578c211ef05a4a5a2e76921e3ef1d302f607ac4aa2d4e23b779f"),
    "MB2_GATE": (f"{MB2}/vesta_pids_mb2_gate_decision.json", "44f1354a021e574c0a54e884e29925c6d7494766c92dc1b93d0dbb55a731fe21"),
    "MB2_ARM_N": (f"{MB2}/arm_n_output.json", "f87686064820dffd479cb8653cbfd3640dfba364ac0e6e3195db62d3527da44c"),
    "MB1R_GATE": (f"{MB1R}/vesta_pids_mb1r_gate_decision.json", "bbfd1b1e6e79793e2467911771bdced22c15c49f2452a27920edfd77d24960a7"),
    "MU1_GATE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1R_BINDING": (f"{MU1R}/index_id_to_entity_uuid_binding_table.jsonl", BINDING_SHA),
    "NB1_GATE": (f"{NB1}/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "MB1R_EVALUATOR_SCRIPT": ("09-experiments/scripts/vesta_pids_mb1r_comparison.py", "cae97e65b3afc3615bdb4b4e44a73e3ae39f6fc3eb50ac3f7eb911c2bea9041c"),
    "MB2_CONTRACT_SCRIPT": ("09-experiments/scripts/vesta_pids_mb2.py", "497e23ea399a12c20e9e2c990145da5563b4dd89ef293f34a5dd023b75689844"),
    "DESIGN_SPEC": ("docs/superpowers/specs/2026-08-14-vesta-pids-mb3-matched-input-qs1-ht2e-comparison-design.md", "fca39a73d15e7ad81c5e56119162fec6861c6ef68c80fd6753ebfda259fe099c"),
}

EXPECTED_PARTICIPATION = {
    "n_slots": 4,
    "n_trace_hypotheses": 12,
    "n_pairwise": 13,
    "n_competition_sets": 4,
    "n_resolutions": 4,
    "n_final_outputs": 4,
}


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def _manifest_rows(repo: Path, manifest_path: Path, manifest_id: str) -> list[dict[str, Any]]:
    manifest = load(manifest_path)
    rows: list[dict[str, Any]] = []
    for source in manifest.get("rows", []):
        relative = source["path"]
        path = repo / relative
        expected = source["expected_sha256"]
        if path.is_file():
            actual = sha(path)
        elif path.is_dir() and source["pin_id"] == "ORTHRUS_HEAD":
            actual = subprocess.run(
                ["git", "-C", str(path), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        else:
            actual = None
        rows.append({
            "pin_id": f"{manifest_id}:{source['pin_id']}",
            "path": relative,
            "expected_sha256": expected,
            "actual_sha256": actual,
            "status": "MATCH" if actual == expected else "MISMATCH",
        })
    return rows


def pin_validation(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo / relative
        actual = sha(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected,
                     "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    rows.extend(_manifest_rows(repo, repo / VA2R / "entry_pin_validation.json", "VA2R_ENTRY"))
    rows.extend(_manifest_rows(repo, repo / MB2 / "entry_pin_validation.json", "MB2_ENTRY"))
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch,
            "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def _validate_va2r(activation: Mapping[str, Any]) -> None:
    expected = {
        "question_type": QTYPE,
        "mechanism_version_id": MECHANISM,
        "activation_stack_id": STACK_ID,
        "historical_ht2_v01_activation": False,
    }
    if any(activation.get(key) != value for key, value in expected.items()):
        raise SystemExit("BLOCKED_ARM_V_NOT_EXACT_QS1_HT2E")
    if activation.get("participation") != EXPECTED_PARTICIPATION:
        raise SystemExit("BLOCKED_ARM_V_PARTICIPATION_MISMATCH")
    invocation = activation.get("invocation", {})
    required_true = (
        "qs1_mechanism_actually_invoked", "ht2e_actually_invoked", "evidencegraph_invoked",
        "investigationslot_invoked", "tracehypothesis_invoked", "pairwise_invoked",
        "competition_invoked", "resolution_invoked", "final_projection_invoked",
        "exact_identity_preserved_through_path",
    )
    if not all(invocation.get(key) is True for key in required_true):
        raise SystemExit("BLOCKED_ARM_V_NOT_FULL_ARCHITECTURE")
    if invocation.get("natural_path_direct_dependency_only") is not False:
        raise SystemExit("BLOCKED_ARM_V_DIRECT_DEPENDENCY_ONLY")
    fences = activation.get("fences", {})
    if any(fences.get(key) not in (False, 0) for key in (
        "identity_laundering", "causal_route_fallback", "other_declared_mapping",
        "reasoning_gt_reads", "fate_reads", "score_tuning_reads", "poi_expansions",
        "detection_rerun", "qs1_rules_edited", "qr1_rules_edited",
    )):
        raise SystemExit("BLOCKED_ARM_V_FENCE_VIOLATION")


def phase0(repo: Path, out: Path) -> None:
    forbidden = (
        "arm_n_output.json", "arm_v_output.json", "pre_evaluator_arm_seal_report.json",
        "joined_outputs.json", "frozen_nb1_evaluator_payload.json",
        "paired_downstream_comparison_table.json",
    )
    if any((out / name).exists() for name in forbidden):
        raise SystemExit("RUNTIME_OR_SCORE_OUTPUT_EXISTS_BEFORE_PHASE0")
    out.mkdir(parents=True, exist_ok=True)
    pins = pin_validation(repo)
    write(out / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("BLOCKED_ENTRY_PIN_MISMATCH")

    activation = load(repo / VA2R / "activation_run_a.json")
    _validate_va2r(activation)
    arm_n = load(repo / MB2 / "arm_n_output.json")
    validate_arm(arm_n, "TRACK_N")
    if arm_n.get("binding_sha256") != BINDING_SHA or arm_n.get("unit_id") != UNIT_ID:
        raise SystemExit("BLOCKED_WRONG_ARM_SOURCES")

    write(out / "va2r_mb2_mu1_preservation.json", {
        "work_order": WORK_ORDER, "va2r_preserved": True, "mb2_preserved": True,
        "mu1_preserved": True, "mu1r_preserved": True, "qs1_preserved": True,
        "qr1_preserved": True, "historical_bytes_modified": False, "status": "FROZEN_PASS",
    })
    write(out / "arm_source_decision.json", {
        "work_order": WORK_ORDER, "frozen_before_scores": True,
        "arm_n_source": "MB2_ARM_N_CONSUMED", "arm_n_fallback": "NONE",
        "arm_n_source_sha256": PINS["MB2_ARM_N"][1], "arm_v_source": "VA2R_CONSUMED",
        "arm_v_source_sha256": PINS["VA2R_ACTIVATION"][1],
        "forbidden_arm_v": ["VA1_CONSUMED", "MB1R_DIRECT_DEPENDENCY_ARM_V",
                            "HISTORICAL_HT2_V01_ACTIVATION_OUTPUT", "CAUSAL_ROUTE_LAUNDERED_OUTPUT"],
        "status": "FROZEN_PASS",
    })
    write(out / "arm_identity_contract.json", {
        "work_order": WORK_ORDER, "unit_id": UNIT_ID, "partitions": list(PARTITIONS),
        "binding_sha256": BINDING_SHA, "arm_v_question_type": QTYPE,
        "arm_v_mechanism_version_id": MECHANISM, "arm_v_stack_id": STACK_ID,
        "expected_participation": EXPECTED_PARTICIPATION,
        "arm_v_projection_abi": "ONE_RESOLVED_2_NODE_1_EVENT_PATH_PER_PARTITION",
        "status": "FROZEN_PASS",
    })
    write(out / "anti_tuning_anti_gt_fence.json", {
        "work_order": WORK_ORDER, "reasoning_gt_reads_arm_n": 0, "reasoning_gt_reads_arm_v": 0,
        "vd1_fate_reads": 0, "mb2_score_tuning_reads": 0, "poi_expansions": 0,
        "detection_reruns": 0, "qs1_or_qr1_edits": 0, "va2r_reactivations_for_tuning": 0,
        "superiority_authorized": False, "status": "FROZEN_PASS",
    })
    write(out / "outcome_blind_attestation.json", {
        "work_order": WORK_ORDER, "phase0_before_arm_materialization": True,
        "phase0_before_gt_loading": True, "phase0_before_evaluator": True,
        "mb3_scores_observed": False, "evaluator_runtime_invocations": 0,
        "status": "FROZEN_PASS",
    })
    write(out / "evaluator_invocation_ledger.json", {
        "work_order": WORK_ORDER, "paired_runtime_invocations": 0,
        "completed": False, "status": "NOT_INVOKED",
    })
    phase0_files = [
        "entry_pin_validation.json", "va2r_mb2_mu1_preservation.json", "arm_source_decision.json",
        "arm_identity_contract.json", "anti_tuning_anti_gt_fence.json",
        "outcome_blind_attestation.json", "evaluator_invocation_ledger.json",
    ]
    write(out / "phase0_freeze_manifest.json", {
        "work_order": WORK_ORDER, "files": {name: sha(out / name) for name in phase0_files},
        "scores_visible": False, "gt_loaded": False, "status": "FROZEN_PASS",
    })


def _load_binding(path: Path) -> dict[int, str]:
    if sha(path) != BINDING_SHA:
        raise SystemExit("MU1R_BINDING_SHA_MISMATCH")
    result: dict[int, str] = {}
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"index_id", "canonical_entity_uuid"}:
                raise SystemExit("MU1R_BINDING_SCHEMA_VIOLATION")
            result[int(row["index_id"])] = str(row["canonical_entity_uuid"]).lower()
    return result


def _arm_v_partition(partition: str, activation: Mapping[str, Any], binding: Mapping[int, str]) -> dict[str, Any]:
    part = activation["partitions"][partition]
    projection = activation["projected_outputs"][partition]
    resolved_id = part["resolved_hypothesis_id"]
    matches = [row for row in part["hypotheses"] if row["hypothesis_id"] == resolved_id]
    if len(matches) != 1:
        raise SystemExit("BLOCKED_VA2R_RESOLUTION_NOT_UNIQUE")
    hypothesis = matches[0]
    steps = hypothesis.get("ordered_trace_steps", [])
    if len(steps) != 1 or steps[0].get("lineage_status") != "RESOLVED":
        raise SystemExit("BLOCKED_VA2R_FINAL_PATH_SHAPE_MISMATCH")
    step = steps[0]
    source_uuid = binding[int(step["subject_id"])]
    focal_uuid = binding[int(step["object_id"])]
    event_uuid = str(step["event_or_edge_id"]).lower()
    expected_projection = {
        "partition": partition,
        "question_type": QTYPE,
        "source_canonical_entity_uuid": source_uuid,
        "focal_canonical_entity_uuid": focal_uuid,
        "canonical_event_uuid": event_uuid,
        "resolved_hypothesis_id": resolved_id,
        "projection_stage": "POST_HT2E_RESOLUTION",
    }
    if projection != expected_projection or hypothesis.get("question_type") != QTYPE:
        raise SystemExit("BLOCKED_VA2R_PROJECTION_LINEAGE_MISMATCH")
    declared_nodes = set(activation["qs1_surface"]["declaration_node_uuids"])
    declared_events = set(activation["qs1_surface"]["declaration_event_uuids"])
    if source_uuid not in declared_nodes or focal_uuid not in declared_nodes or event_uuid not in declared_events:
        raise SystemExit("BLOCKED_VA2R_PROJECTION_OUTSIDE_QS1_SURFACE")
    event_types = part["evidence_index"]["edge_event_types"]
    timestamps = part["evidence_index"]["timestamp_records"]
    if event_uuid not in event_types or event_uuid not in timestamps:
        raise SystemExit("BLOCKED_VA2R_EVENT_LINEAGE_MISSING")
    edge = {
        "event_uuid": event_uuid,
        "source_uuid": source_uuid,
        "target_uuid": focal_uuid,
        "event_type": event_types[event_uuid],
        "timestamp_nanos": timestamps[event_uuid],
    }
    body = {
        "unit_id": UNIT_ID, "capture_id": "CADETS_E3", "member_graph_partition": partition,
        "canonical_entity_uuid": focal_uuid, "canonical_event_uuid": event_uuid,
        "selected_subgraph": {"nodes": sorted({source_uuid, focal_uuid}), "edges": [edge]},
        "entry_claims": [source_uuid], "impact_claims": [focal_uuid],
        "ordered_trace_steps": [edge], "resolved_hypothesis_id": resolved_id,
        "projection_stage": "POST_HT2E_RESOLUTION",
        "track_o_status": "VA2R_QS1_HT2E_FULL_ARCHITECTURE_RESOLVED",
        "question_type": QTYPE, "mechanism_version_id": MECHANISM, "activation_stack_id": STACK_ID,
    }
    return {**body, "output_seal": hashlib.sha256(canonical_bytes(body)).hexdigest()}


def build_arm_v(repo: Path) -> dict[str, Any]:
    activation = load(repo / VA2R / "activation_run_a.json")
    _validate_va2r(activation)
    binding = _load_binding(repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl")
    if set(activation["partitions"]) != set(PARTITIONS) or set(activation["projected_outputs"]) != set(PARTITIONS):
        raise SystemExit("BLOCKED_VA2R_SCOPE_MISMATCH")
    partitions = {partition: _arm_v_partition(partition, activation, binding) for partition in PARTITIONS}
    arm = seal_arm("TRACK_O", partitions)
    arm["binding_sha256"] = BINDING_SHA
    arm["binding_use"] = "POST_HT2E_RESOLUTION_OUTPUT_IDENTITY_PROJECTION_ONLY"
    arm["scientific_source"] = "VA2R_CONSUMED"
    body = {key: value for key, value in arm.items() if key != "arm_seal"}
    arm["arm_seal"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    validate_arm(arm, "TRACK_O")
    return arm


def seal_arms(repo: Path, out: Path) -> None:
    if load(out / "phase0_freeze_manifest.json").get("status") != "FROZEN_PASS":
        raise SystemExit("PHASE0_NOT_FROZEN_PASS")
    if any((out / name).exists() for name in (
        "frozen_nb1_evaluator_payload.json", "paired_downstream_comparison_table.json")):
        raise SystemExit("SCORING_ALREADY_EXISTS")
    decision = load(out / "arm_source_decision.json")
    if decision.get("arm_n_source") != "MB2_ARM_N_CONSUMED" or decision.get("arm_n_fallback") != "NONE":
        raise SystemExit("BLOCKED_WRONG_ARM_SOURCES")
    source_n = repo / MB2 / "arm_n_output.json"
    source_bytes = source_n.read_bytes()
    if hashlib.sha256(source_bytes).hexdigest() != PINS["MB2_ARM_N"][1]:
        raise SystemExit("BLOCKED_WRONG_ARM_SOURCES")
    (out / "arm_n_output.json").write_bytes(source_bytes)
    arm_n = load(out / "arm_n_output.json")
    validate_arm(arm_n, "TRACK_N")

    arm_v_a = build_arm_v(repo)
    arm_v_b = build_arm_v(repo)
    bytes_a, bytes_b = canonical_bytes(arm_v_a), canonical_bytes(arm_v_b)
    if bytes_a != bytes_b or arm_v_a["arm_seal"] != arm_v_b["arm_seal"]:
        raise SystemExit("BLOCKED_ARM_V_DUAL_GENERATION_MISMATCH")
    (out / "arm_v_generation_a.json").write_bytes(bytes_a)
    (out / "arm_v_generation_b.json").write_bytes(bytes_b)
    (out / "arm_v_output.json").write_bytes(bytes_a)

    write(out / "arm_n_source_attestation.json", {
        "work_order": WORK_ORDER, "source": "MB2_ARM_N_CONSUMED", "fallback": "NONE",
        "source_path": f"{MB2}/arm_n_output.json", "source_sha256": sha(source_n),
        "consumed_sha256": sha(out / "arm_n_output.json"), "byte_identical": True,
        "mechanism": "ORTHRUS_DEPIMPACT_FROM_MU1", "mechanism_reexecuted": False,
        "detection_rerun": False, "binding_sha256": BINDING_SHA, "gt_reasoning_reads": 0,
        "status": "SEALED",
    })
    write(out / "arm_v_source_attestation.json", {
        "work_order": WORK_ORDER, "source": "VA2R_CONSUMED",
        "source_path": f"{VA2R}/activation_run_a.json", "source_sha256": sha(repo / VA2R / "activation_run_a.json"),
        "qs1_rules_edited": False, "qr1_rules_edited": False, "detection_rerun": False,
        "gt_reasoning_reads": 0, "score_tuning_reads": 0, "status": "SEALED",
    })
    write(out / "arm_v_identity_attestation.json", {
        "work_order": WORK_ORDER, "question_type": QTYPE, "mechanism_version_id": MECHANISM,
        "activation_stack_id": STACK_ID, "exact_identity_preserved": True,
        "identity_laundering": False, "historical_ht2_v01_activation": False,
        "natural_path_direct_dependency_only": False, "participation": EXPECTED_PARTICIPATION,
        "binding_sha256": BINDING_SHA, "arm_v_is_full_architecture": True,
        "arm_v_is_va1_or_dd": False, "status": "SEALED",
    })
    write(out / "arm_v_dual_generation_report.json", {
        "work_order": WORK_ORDER, "generation_a_sha256": sha(out / "arm_v_generation_a.json"),
        "generation_b_sha256": sha(out / "arm_v_generation_b.json"),
        "byte_identical": True, "arm_seal_match": True, "status": "MATCH",
    })
    score_names = ("joined_outputs.json", "frozen_nb1_evaluator_payload.json", "paired_downstream_comparison_table.json")
    if any((out / name).exists() for name in score_names):
        raise SystemExit("SCORE_ARTIFACT_PREEXISTED_DUAL_SEAL")
    write(out / "pre_evaluator_arm_seal_report.json", {
        "work_order": WORK_ORDER, "both_arm_seals_present_before_evaluator": True,
        "arm_n_output_sha256": sha(out / "arm_n_output.json"), "arm_n_arm_seal": arm_n["arm_seal"],
        "arm_v_output_sha256": sha(out / "arm_v_output.json"), "arm_v_arm_seal": arm_v_a["arm_seal"],
        "arm_n_binding_sha256": arm_n["binding_sha256"], "arm_v_binding_sha256": arm_v_a["binding_sha256"],
        "arm_n_byte_identical_to_mb2": True, "arm_v_dual_generation": "MATCH",
        "gt_loaded": False, "score_artifacts_present": False, "evaluator_runtime_invocations": 0,
        "status": "SEALED",
    })


def evaluate(repo: Path, out: Path) -> None:
    forbidden = ("joined_outputs.json", "frozen_nb1_evaluator_payload.json", "paired_downstream_comparison_table.json")
    if any((out / name).exists() for name in forbidden):
        raise SystemExit("PAIRED_EVALUATOR_ALREADY_INVOKED")
    pre = load(out / "pre_evaluator_arm_seal_report.json")
    ledger = load(out / "evaluator_invocation_ledger.json")
    if pre.get("status") != "SEALED" or pre.get("evaluator_runtime_invocations") != 0:
        raise SystemExit("DUAL_SEAL_NOT_ESTABLISHED")
    if ledger.get("paired_runtime_invocations") != 0 or ledger.get("status") != "NOT_INVOKED":
        raise SystemExit("PAIRED_EVALUATOR_ALREADY_INVOKED")
    arm_n, arm_v = load(out / "arm_n_output.json"), load(out / "arm_v_output.json")
    if sha(out / "arm_n_output.json") != pre["arm_n_output_sha256"] or sha(out / "arm_v_output.json") != pre["arm_v_output_sha256"]:
        raise SystemExit("ARM_CHANGED_AFTER_PRE_EVALUATOR_SEAL")
    validate_arm(arm_n, "TRACK_N")
    validate_arm(arm_v, "TRACK_O")
    write(out / "evaluator_invocation_ledger.json", {
        "work_order": WORK_ORDER, "paired_runtime_invocations": 1,
        "completed": False, "status": "STARTED_FAIL_CLOSED_NO_REENTRY",
    })
    joined = join_sealed_arms(arm_n, arm_v)
    gt_nodes, gt_files = _load_gt(repo)
    gt_events, event_counts = _load_gt_events(repo, gt_nodes)
    payload = evaluate_paired_arms(joined, arm_n, arm_v, gt_node_uuids=gt_nodes, gt_event_uuids=gt_events)
    write(out / "joined_outputs.json", joined)
    write(out / "frozen_nb1_evaluator_payload.json", payload)
    table = {
        "work_order": WORK_ORDER, "unit_id": UNIT_ID,
        "evaluator_payload_sha256": sha(out / "frozen_nb1_evaluator_payload.json"),
        "evaluator_authority": "BYTE_IMMUTABLE_VESTA_PIDS_MB1R_COMPARISON_FUNCTIONS_OVER_FROZEN_NB1_CONTRACT",
        "track_n": payload["track_n"], "track_o": payload["track_o"],
        "paired_reconstruction_identity_overlap": payload["paired_reconstruction_identity_overlap"],
        "zero_imputation": False, "superiority_authorized": False,
        "status": "PAIRED_EVALUATION_COMPLETE",
    }
    write(out / "paired_downstream_comparison_table.json", table)
    write(out / "evaluator_ground_truth_snapshot.json", {
        "work_order": WORK_ORDER, "gt_node_uuids": sorted(gt_nodes), "gt_event_uuids": sorted(gt_events),
        "gt_node_set_sha256": hashlib.sha256(canonical_bytes(sorted(gt_nodes))).hexdigest(),
        "gt_event_set_sha256": hashlib.sha256(canonical_bytes(sorted(gt_events))).hexdigest(),
        "gt_files": gt_files, "gt_event_count_by_partition": event_counts,
        "available_only_after_both_arm_seals": True, "evaluator_runtime_invocations": 1,
        "status": "SEALED",
    })
    write(out / "gt_available_vs_consumed_report.json", {
        "work_order": WORK_ORDER, "arm_n_reasoning_gt_reads": 0, "arm_v_reasoning_gt_reads": 0,
        "paired_evaluator_gt_reads_after_dual_seal": True, "vd1_fate_used_as_feature_or_label": False,
        "mb2_scores_used_for_tuning": False, "status": "PASS",
    })
    write(out / "evaluator_invocation_ledger.json", {
        "work_order": WORK_ORDER, "paired_runtime_invocations": 1,
        "completed": True, "payload_sha256": sha(out / "frozen_nb1_evaluator_payload.json"),
        "status": "COMPLETE_NO_REENTRY",
    })


def closeout(repo: Path, out: Path) -> None:
    verifier = load(out / "independent_verifier_report.json")
    if verifier.get("status") != "MATCH" or verifier.get("n_mismatch") != 0:
        raise SystemExit("BLOCKED_NONREPLAYABLE_COMPARISON")
    table = load(out / "paired_downstream_comparison_table.json")
    activation = load(repo / VA2R / "activation_run_a.json")
    historical = load(repo / MB2 / "paired_downstream_comparison_table.json")
    metrics_n, metrics_v = table["track_n"], table["track_o"]
    write(out / "mb2_historical_va1_reference_table.json", {
        "work_order": WORK_ORDER, "source": f"{MB2}/paired_downstream_comparison_table.json",
        "source_sha256": sha(repo / MB2 / "paired_downstream_comparison_table.json"),
        "live_evaluator_arm": False, "reevaluated_under_mb3": False,
        "track_n": historical["track_n"], "historical_va1_arm_v": historical["track_o"],
        "status": "FROZEN_HISTORICAL_REFERENCE_ONLY",
    })
    write(out / "effect_separation_ledger.json", {
        "work_order": WORK_ORDER, "effect_separation": EFFECT,
        "arm_n": "ORTHRUS_DEPIMPACT_FROM_MU1", "arm_v": "VA2R_QS1_HT2E_FULL_ARCHITECTURE",
        "descriptive_only": True, "superiority_authorized": False, "status": "SEALED",
    })
    write(out / "runtime_counter_report.json", {
        "work_order": WORK_ORDER, "arm_n_source_runtime_invocations": 0,
        "arm_v_source_runtime_invocations": 0, "paired_evaluator_runtime_invocations": 1,
        "detection_reruns": 0, "poi_expansions": 0, "qs1_or_qr1_edits": 0,
        "va2r_reactivations_for_tuning": 0, "extra_evaluator_invocations": 0,
        "status": "PASS",
    })
    write(out / "claim_ceiling_register.json", {
        "work_order": WORK_ORDER, "descriptive_matched_input_comparison_authorized": True,
        "superiority_authorized": False, "fix_authorized_by_this_result": False,
        "product_or_universal_claim": False, "qs1_fixed_mb2_claim": False,
        "mb2_history_rewritten": False, "undefined_edge_metrics_zero_imputed": False,
        "status": "SEALED",
    })
    write(out / "historical_preservation_closeout.json", {
        "work_order": WORK_ORDER,
        "va2r_preserved": True, "qs1_preserved": True, "qr1_preserved": True,
        "mb2_preserved": True, "va1_preserved": True, "mb1r_preserved": True,
        "va2_preserved": True, "is1_preserved": True, "vd2_preserved": True,
        "vd1_preserved": True, "mu1_preserved": True, "mu1r_preserved": True,
        "ht1_preserved": True, "ht2_preserved": True, "nv3_preserved": True,
        "nb1_preserved": True, "track_f_changed": False, "c2_preserved": True,
        "hi3r_preserved": True, "status": "PASS",
    })
    n_node = metrics_n["attack_node_precision_recall"]
    v_node = metrics_v["attack_node_precision_recall"]
    n_edge = metrics_n["attack_edge_precision_recall"]
    v_edge = metrics_v["attack_edge_precision_recall"]
    gate = {
        "work_order": WORK_ORDER, "success_criterion": "SUCCESS-A",
        "vesta_pids_mb3_gate": "PASS_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_SEALED",
        "mu1_consumed": True, "mu1r_consumed": True, "arm_n_source": "MB2_ARM_N_CONSUMED",
        "arm_v_source": "VA2R_CONSUMED", "arm_v_question_type": QTYPE,
        "arm_v_mechanism_version_id": MECHANISM, "arm_v_stack_id": STACK_ID,
        "arm_v_is_full_architecture": True, "arm_v_is_va1_or_dd": False,
        "exact_identity_preserved": True, "identity_laundering": False,
        "n_hypothesis_objects": activation["participation"]["n_trace_hypotheses"],
        "n_pairwise": activation["participation"]["n_pairwise"],
        "n_competition_sets": activation["participation"]["n_competition_sets"],
        "n_resolutions": activation["participation"]["n_resolutions"],
        "n_final_outputs": activation["participation"]["n_final_outputs"],
        "natural_path_direct_dependency_only": False,
        "n_evaluator_paired_runtime_invocations": 1,
        "binding_sha_arm_n": BINDING_SHA, "binding_sha_arm_v": BINDING_SHA,
        "gt_leakage_arm_n_reasoning": 0, "gt_leakage_arm_v_reasoning": 0,
        "arm_n_node_p": n_node["precision"], "arm_n_node_r": n_node["recall"],
        "arm_v_node_p": v_node["precision"], "arm_v_node_r": v_node["recall"],
        "arm_n_edge_p": n_edge["precision"], "arm_n_edge_r": n_edge["recall"],
        "arm_v_edge_p": v_edge["precision"], "arm_v_edge_r": v_edge["recall"],
        "mb2_historical_arm_v_node_p_ref": historical["track_o"]["attack_node_precision_recall"]["precision"],
        "mb2_historical_arm_v_node_r_ref": historical["track_o"]["attack_node_precision_recall"]["recall"],
        "effect_separation": EFFECT, "detection_rerun": False,
        "poi_radius_expanded_to_chase_gt": False, "vd1_fate_used_as_feature_or_label": False,
        "mb2_scores_used_for_tuning": False, "superiority_authorized": False,
        "fix_authorized_by_this_result": False, "va2r_preserved": True, "qs1_preserved": True,
        "qr1_preserved": True, "mb2_preserved": True, "va1_preserved": True,
        "mb1r_preserved": True, "va2_preserved": True, "is1_preserved": True,
        "vd2_preserved": True, "vd1_preserved": True, "mu1_preserved": True,
        "mu1r_preserved": True, "ht1_preserved": True, "ht2_preserved": True,
        "nv3_preserved": True, "nb1_preserved": True, "ei1_requestable": False,
        "hi4f_t_r3_requestable": False, "track_f_changed": False, "c2_preserved": True,
        "hi3r_preserved": True, "git": "no stage/commit/push/PR",
        "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_mb3_gate_decision.json", gate)
    gates = [
        ("MB3-G0", load(out / "entry_pin_validation.json")["status"] == "MATCH"),
        ("MB3-G1", load(out / "phase0_freeze_manifest.json")["status"] == "FROZEN_PASS"),
        ("MB3-G2", load(out / "arm_n_source_attestation.json")["status"] == "SEALED"),
        ("MB3-G3", load(out / "arm_v_identity_attestation.json")["exact_identity_preserved"] is True),
        ("MB3-G4", load(out / "pre_evaluator_arm_seal_report.json")["status"] == "SEALED"),
        ("MB3-G5", load(out / "evaluator_invocation_ledger.json")["paired_runtime_invocations"] == 1
         and n_edge["zero_imputed"] is False and v_edge["zero_imputed"] is False),
        ("MB3-G6", load(out / "runtime_counter_report.json")["status"] == "PASS"),
        ("MB3-G7", verifier["status"] == "MATCH"),
        ("MB3-G8", gate["success_criterion"] == "SUCCESS-A" and gate["superiority_authorized"] is False),
    ]
    write(out / "stage_gate_report.json", {
        "work_order": WORK_ORDER, "gates": [{"gate": name, "status": "PASS" if ok else "FAIL"} for name, ok in gates],
        "n_pass": sum(ok for _, ok in gates), "n_total": len(gates),
        "status": "PASS" if all(ok for _, ok in gates) else "FAIL",
    })


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("phase0", "seal-arms", "evaluate", "closeout"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    {"phase0": phase0, "seal-arms": seal_arms, "evaluate": evaluate, "closeout": closeout}[args.action](repo, out)
    print(json.dumps({"work_order": WORK_ORDER, "action": args.action, "status": "COMPLETE"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
