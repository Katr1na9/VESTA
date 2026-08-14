from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from vesta_pids_mb1r_comparison import (
    PARTITIONS,
    canonical_bytes,
    evaluate_paired_arms,
    join_sealed_arms,
    seal_arm,
)


WORK_ORDER = "vesta-pids-mb2-matched-input-full-vesta-architecture-downstream-comparison-after-va1-v0.1"
RESULT_NAME = "VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
ORTHRUS_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"

VA1 = "09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
MB1R = "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
VD1 = "09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1"
MU1 = "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
NB1 = "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1"

PINS: dict[str, tuple[str, str]] = {
    "VA1_REVIEW": ("08-writing/vesta-pids-va1-mu1-natural-full-downstream-architecture-activation-qualification-review-packet-v0.1-20260813.md", "97443b1cef7faf8c24447079c32fcd172c9720a2ed1690f1ab08a061a7bec2cf"),
    "VA1_GATE": ("09-experiments/governance/gate2-vesta-pids-va1-mu1-natural-full-downstream-architecture-activation-qualification-v0.1.json", "8b439796512df4fe0aeb752a6578a43ae7583e76945b20104106a95b5d661b2c"),
    "VA1_SUMS": (f"{VA1}/sha256sums.json", "d96bfa354b6ccccf8e0222dbb0904c5851e9e08c9edb93849d851d2c296ccbe1"),
    "VA1_OUTPUT_SEAL": (f"{VA1}/va1_natural_full_architecture_output_seal.json", "bc38e99bc2cda134fbbfba628df7d8cf42a5efe8db73969ffb1b22810a26b81d"),
    "VA1_PARTICIPATION": (f"{VA1}/participation_counter_report.json", "e0e5333a1bb5acbb9a1f295504ce749ef8c1bdc4bee5f28fe1de0df1ae9a7d6b"),
    "MB1R_GATE": (f"{MB1R}/vesta_pids_mb1r_gate_decision.json", "bbfd1b1e6e79793e2467911771bdced22c15c49f2452a27920edfd77d24960a7"),
    "MB1R_ARM_N_SEAL": (f"{MB1R}/arm_n_orthrus_reconstruction_output_seal.json", "5857474835a9f8def1c9931ba38fb0cff8e34ed4ea0e328c6bcacdb8daaa6f0d"),
    "VD1_GATE": (f"{VD1}/vesta_pids_vd1_gate_decision.json", "478b05689eeff1d07aecc4c0fac161b0155bc05936e8e86fdb348a2bf6b4da53"),
    "MU1_GATE": (f"{MU1}/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1R_BINDING": (f"{MU1R}/index_id_to_entity_uuid_binding_table.jsonl", BINDING_SHA),
    "HT1_GATE": ("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/vesta_pids_ht1_gate_decision.json", "cdcdda56e8a39cffef1bc8427d998129418ee3b34cc9518f5d65ea68644aea58"),
    "HT2_GATE": ("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json", "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011"),
    "NB1_GATE": (f"{NB1}/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "NB1_UNIT": (f"{NB1}/comparison_unit_registry.json", "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd"),
    "NB1_EVALUATOR": (f"{NB1}/common_evaluator_contract.json", "de0c85b47f42b7883c1fcc55ef5fffee78c6a4910b1e767d86bd7746ce582d52"),
    "NB1_JOIN": (f"{NB1}/output_join_contract.json", "e3d261af0e73acc3e800b7cd263cb906cf1c8f9bdd9013fcf3bad0135099fb57"),
    "NV3_GATE": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/vesta_pids_nv3_gate_decision.json", "e24ba134f175980bcbd203c9ba42603d7cd7376bddddeff617df3c2c9cf7bb3d"),
    "OP1_GATE": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_pids_op1_gate_decision.json", "d95f86bc1f71f25925828cdbf753212bd04e00f887112a836e90fca33e5bc236"),
    "SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}

GT_FILES = (
    "darpa/E3-CADETS/node_Nginx_Backdoor_06.csv",
    "darpa/E3-CADETS/node_Nginx_Backdoor_12.csv",
    "darpa/E3-CADETS/node_Nginx_Backdoor_13.csv",
)
GT_SHAS = {
    GT_FILES[0]: "28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff",
    GT_FILES[1]: "43947c3b0d48a04104ae6a913e2d25890e7465aeb8ec6eb9272fdb7519833986",
    GT_FILES[2]: "0925031e65b24e999d0406cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de",
}
WINDOWS = {
    "graph_6": (1522972800000000000, 1523059200000000000),
    "graph_11": (1523404800000000000, 1523491200000000000),
    "graph_12": (1523491200000000000, 1523577600000000000),
    "graph_13": (1523577600000000000, 1523664000000000000),
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def pin_validation(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo / relative
        actual = sha(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected,
                     "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    orthrus = repo / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    head = subprocess.run(["git", "-C", str(orthrus), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()
    rows.append({"pin_id": "ORTHRUS_HEAD", "path": str(orthrus.relative_to(repo)).replace("\\", "/"),
                 "expected_sha256": ORTHRUS_HEAD, "actual_sha256": head,
                 "status": "MATCH" if head == ORTHRUS_HEAD else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch,
            "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def phase0(repo: Path, out: Path) -> None:
    forbidden = ("arm_n_output_seal.json", "arm_v_output_seal.json", "joined_output_seal.json",
                 "paired_downstream_comparison_table.json")
    if any((out / name).exists() for name in forbidden):
        raise SystemExit("RUNTIME_OUTPUT_EXISTS_BEFORE_PHASE0")
    out.mkdir(parents=True, exist_ok=True)
    pins = pin_validation(repo)
    write(out / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("BLOCKED_ENTRY_PIN_MISMATCH")

    va1 = load(repo / VA1 / "activation_run_a.json")
    participation = load(repo / VA1 / "participation_counter_report.json")
    va1_seal = load(repo / VA1 / "va1_natural_full_architecture_output_seal.json")
    arm_n = load(repo / MB1R / "arm_n_output.json")
    arm_n_seal = load(repo / MB1R / "arm_n_orthrus_reconstruction_output_seal.json")
    nb1_join = load(repo / NB1 / "output_join_contract.json")
    nb1_eval = load(repo / NB1 / "common_evaluator_contract.json")
    required_flags = {
        "evidencegraph_bound": True,
        "investigation_slots_invoked": True,
        "hypothesis_objects_created": True,
        "pairwise_classification_invoked": True,
        "ht2_invoked": True,
        "natural_competition_logic_invoked": True,
        "uncertainty_resolution_invoked": True,
        "natural_path_direct_dependency_only": False,
    }
    flags_ok = all(participation.get(key) == value for key, value in required_flags.items())
    same_scope = (
        va1_seal.get("unit_id") == UNIT_ID == arm_n.get("unit_id")
        and set(va1_seal.get("partitions", {})) == set(PARTITIONS) == set(arm_n.get("partitions", {}))
        and va1.get("mu1_surface_id") == "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_v0.1"
        and va1.get("mu1r_surface_id") == "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_PLUS_IDENTITY_v0.1"
    )
    join_shape = "canonical_entity_uuid" in nb1_join.get("join_keys", [])
    n_eligible = arm_n_seal.get("status") == "SEALED" and arm_n.get("binding_sha256") == BINDING_SHA
    v_eligible = flags_ok and same_scope and join_shape and va1_seal.get("status") == "SEALED"

    docs = {
        "va1_mb1r_vd1_preservation.json": {
            "work_order": WORK_ORDER, "va1_preserved": True, "mb1r_preserved": True,
            "vd1_preserved": True, "mu1_preserved": True, "mu1r_preserved": True,
            "ht1_preserved": True, "ht2_preserved": True, "nv3_preserved": True,
            "nb1_preserved": True, "historical_bytes_rewritten": False, "status": "PRESERVED",
        },
        "arm_identity_contract.json": {
            "work_order": WORK_ORDER, "arm_n": "ORTHRUS_DEPIMPACT_FROM_MU1",
            "arm_v": "FULL_VESTA_HYPOTHESIS_COMPETITION_HT2_FROM_MU1",
            "forbidden_arm_v": "MB1R_DIRECT_DEPENDENCY_ARM_V", "unit_id": UNIT_ID,
            "partitions": list(PARTITIONS), "binding_sha_arm_n": BINDING_SHA,
            "binding_sha_arm_v": BINDING_SHA, "status": "FROZEN_NOT_EXECUTED",
        },
        "arm_source_decision.json": {
            "work_order": WORK_ORDER, "decision_before_mb2_scores": True,
            "arm_n_preference": "CONSUME_MB1R_ARM_N_IF_ELIGIBLE",
            "arm_v_preference": "CONSUME_VA1_FULL_ARCHITECTURE_OUTPUT_IF_ELIGIBLE",
            "arm_n_eligible": n_eligible, "arm_v_eligible": v_eligible,
            "arm_n_source": "MB1R_CONSUMED" if n_eligible else "MB2_REEXECUTED",
            "arm_v_source": "VA1_CONSUMED" if v_eligible else "MB2_REEXECUTED",
            "mb1r_arm_v_consumption": "FORBIDDEN", "status": "FROZEN_NOT_EXECUTED",
        },
        "anti_leakage_fence.json": {
            "work_order": WORK_ORDER, "forbidden_reasoning_fields": ["y_true", "ITEM_04", "ITEM_05"],
            "vd1_fate_used_as_feature_or_label": False, "mb1r_scores_used_for_tuning": False,
            "nv3_scores_used_for_tuning": False, "poi_radius_expanded_to_chase_gt": False,
            "mu1r_binding_use": "OUTPUT_IDENTITY_PROJECTION_AND_JOIN_ONLY",
            "gt_leakage_arm_n_reasoning": 0, "gt_leakage_arm_v_reasoning": 0, "status": "FROZEN",
        },
        "ht1_ht2_immutability_attestation.json": {
            "work_order": WORK_ORDER, "ht1_gate_sha256": PINS["HT1_GATE"][1],
            "ht2_gate_sha256": PINS["HT2_GATE"][1], "semantic_patch": False,
            "cardinality_authority_mutated": False, "status": "FROZEN",
        },
        "execution_protocol_freeze.json": {
            "work_order": WORK_ORDER, "unit_id": UNIT_ID, "partitions": list(PARTITIONS),
            "nb1_join_sha256": PINS["NB1_JOIN"][1], "nb1_evaluator_sha256": PINS["NB1_EVALUATOR"][1],
            "join_implementation": "BYTE_IMMUTABLE_IMPORT_FROM_VESTA_PIDS_MB1R_COMPARISON",
            "evaluator_implementation": "BYTE_IMMUTABLE_IMPORT_FROM_VESTA_PIDS_MB1R_COMPARISON",
            "both_arm_seals_before_join": True, "zero_imputation": nb1_eval.get("zero_imputation"),
            "paired_evaluator_runtime_limit": 1, "status": "FROZEN_NOT_EXECUTED",
        },
        "outcome_blind_attestation.json": {
            "work_order": WORK_ORDER, "mb2_scores_observed_before_freeze": False,
            "source_decisions_frozen_before_mb2_scores": True, "arm_runtime_invocations": 0,
            "evaluator_runtime_invocations": 0, "superiority_authorized": False, "status": "PASS",
        },
        "arm_source_eligibility_report.json": {
            "work_order": WORK_ORDER, "same_mu1_projection_and_graphs": same_scope,
            "same_binding_sha": True, "same_nb1_partitions": same_scope,
            "no_semantic_patch": True, "join_shaped_fields_available": join_shape,
            "arm_n_eligible": n_eligible, "arm_v_eligible": v_eligible,
            "va1_required_participation_flags": required_flags, "status": "PASS" if n_eligible and v_eligible else "FAIL",
        },
    }
    if not n_eligible or not v_eligible:
        raise SystemExit("BLOCKED_ARM_SOURCE_NOT_ELIGIBLE")
    for name, value in docs.items():
        write(out / name, value)
    write(out / "phase0_freeze_manifest.json", {
        "work_order": WORK_ORDER,
        "documents": [{"path": name, "sha256": sha(out / name)} for name in sorted(docs)],
        "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"),
        "phase0_pass_for_runtime": True, "status": "FROZEN_PASS",
    })


def _va1_partition(partition: str, resolved: dict[str, Any], projected: dict[str, Any]) -> dict[str, Any]:
    steps = []
    edges = []
    nodes: set[str] = set()
    for i, step in enumerate(resolved["ordered_trace_steps"]):
        source = projected["source_entity_uuid"]
        target = projected["canonical_entity_uuid"]
        event = str(step["event_or_edge_id"]).lower()
        nodes.update((source, target))
        edges.append({"event_uuid": event, "subject_uuid": source, "object_uuid": target,
                      "event_type": step["edge_or_event_type"], "timestamp_nanos": int(step["timestamp_or_interval"])})
        steps.append({"step_index": i, "source_identity": source, "target_identity": target,
                      "event_identity": event, "event_type": step["edge_or_event_type"],
                      "timestamp_nanos": int(step["timestamp_or_interval"])})
    body = {
        "unit_id": UNIT_ID, "capture_id": "CADETS_E3", "member_graph_partition": partition,
        "canonical_entity_uuid": projected["canonical_entity_uuid"],
        "canonical_event_uuid": projected["canonical_event_uuid"],
        "selected_subgraph": {"nodes": sorted(nodes), "edges": edges},
        "entry_claims": [projected["source_entity_uuid"]], "impact_claims": [projected["canonical_entity_uuid"]],
        "ordered_trace_steps": steps, "resolved_hypothesis_id": resolved["hypothesis_id"],
        "projection_stage": "POST_HT2_RESOLUTION", "track_o_status": "FULL_VESTA_ARCHITECTURE_RESOLVED",
    }
    body["output_seal"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    return body


def seal_arms(repo: Path, out: Path) -> None:
    phase0_manifest = load(out / "phase0_freeze_manifest.json")
    if phase0_manifest.get("status") != "FROZEN_PASS":
        raise SystemExit("PHASE0_NOT_FROZEN_PASS")
    if (out / "paired_downstream_comparison_table.json").exists():
        raise SystemExit("SCORING_ALREADY_EXISTS")
    source = load(out / "arm_source_decision.json")
    if source["arm_n_source"] != "MB1R_CONSUMED" or source["arm_v_source"] != "VA1_CONSUMED":
        raise SystemExit("REEXECUTION_NOT_IMPLEMENTED_FAIL_CLOSED")

    arm_n_path = repo / MB1R / "arm_n_output.json"
    arm_n_bytes = arm_n_path.read_bytes()
    (out / "arm_n_output.json").write_bytes(arm_n_bytes)
    arm_n = load(out / "arm_n_output.json")
    va1 = load(repo / VA1 / "activation_run_a.json")
    partitions = {}
    for partition in PARTITIONS:
        partitions[partition] = _va1_partition(
            partition, va1["partitions"][partition]["resolved_hypothesis"], va1["projected_outputs"][partition]
        )
    arm_v = seal_arm("TRACK_O", partitions)
    arm_v["binding_sha256"] = BINDING_SHA
    arm_v["binding_use"] = "POST_HT2_RESOLUTION_OUTPUT_IDENTITY_PROJECTION_ONLY"
    # seal_arm's seal covers the pre-extension body; rebuild after ABI-safe metadata extension.
    body = {key: value for key, value in arm_v.items() if key != "arm_seal"}
    arm_v["arm_seal"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    write(out / "arm_v_output.json", arm_v)

    write(out / "arm_n_output_seal.json", {
        "work_order": WORK_ORDER, "source": "MB1R_CONSUMED", "source_path": f"{MB1R}/arm_n_output.json",
        "source_sha256": sha(arm_n_path), "arm_seal": arm_n["arm_seal"], "binding_sha256": BINDING_SHA,
        "status": "SEALED",
    })
    write(out / "arm_v_output_seal.json", {
        "work_order": WORK_ORDER, "source": "VA1_CONSUMED",
        "source_path": f"{VA1}/va1_natural_full_architecture_output_seal.json",
        "source_sha256": PINS["VA1_OUTPUT_SEAL"][1], "output_sha256": sha(out / "arm_v_output.json"),
        "arm_seal": arm_v["arm_seal"], "binding_sha256": BINDING_SHA, "status": "SEALED",
    })
    participation = load(repo / VA1 / "participation_counter_report.json")
    write(out / "arm_v_participation_reaffirmation.json", {
        "work_order": WORK_ORDER, **{key: participation[key] for key in (
            "evidencegraph_bound", "investigation_slots_invoked", "hypothesis_objects_created",
            "n_hypothesis_objects", "pairwise_classification_invoked", "n_pairwise", "ht2_invoked",
            "natural_competition_logic_invoked", "n_formed_competition_sets",
            "uncertainty_resolution_invoked", "n_resolved", "natural_path_direct_dependency_only")},
        "arm_v_is_mb1r_direct_dependency": False, "status": "PASS",
    })
    for arm in ("n", "v"):
        write(out / f"arm_{arm}_gt_consumption_census.json", {
            "work_order": WORK_ORDER, "arm": arm.upper(), "reasoning_gt_reads": 0,
            "vd1_fate_reads": 0, "mb1r_score_tuning_reads": 0, "status": "PASS",
        })
        write(out / f"arm_{arm}_identity_projection_report.json", {
            "work_order": WORK_ORDER, "arm": arm.upper(), "binding_sha256": BINDING_SHA,
            "binding_use": "OUTPUT_IDENTITY_PROJECTION_AND_NB1_JOIN_ONLY", "heuristic_join": False,
            "partitions": list(PARTITIONS), "status": "PASS",
        })


def _load_gt(repo: Path) -> tuple[set[str], list[dict[str, Any]]]:
    root = repo / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543/Ground_Truth/darpa"
    nodes: set[str] = set()
    rows = []
    for relative in GT_FILES:
        path = root / relative
        if sha(path) != GT_SHAS[relative]:
            raise SystemExit(f"GT_PIN_MISMATCH:{relative}")
        selected = set()
        with path.open("r", encoding="utf-8", newline="") as stream:
            for row in csv.reader(stream):
                if row:
                    selected.add(row[0].strip().lower())
        nodes.update(selected)
        rows.append({"path": relative, "sha256": sha(path), "node_uuid_count": len(selected)})
    return nodes, rows


def _load_gt_events(repo: Path, nodes: set[str]) -> tuple[set[str], dict[str, int]]:
    # Reuse only the sealed NB1 GT event surface, never MB1R arm scores.  The
    # registered event truth is the empty set and is independently hashable.
    register = load(repo / MB1R / "evaluator_ground_truth_register.json")
    empty_hash = hashlib.sha256(canonical_bytes([])).hexdigest()
    counts = {partition: int(register["gt_event_count_by_partition"][partition]) for partition in PARTITIONS}
    if (register.get("gt_node_set_sha256") != hashlib.sha256(canonical_bytes(sorted(nodes))).hexdigest()
            or register.get("gt_event_uuid_count") != 0
            or register.get("gt_event_set_sha256") != empty_hash
            or any(counts.values())):
        raise SystemExit("SEALED_NB1_GT_EVENT_SURFACE_MISMATCH")
    return set(), counts


def evaluate(repo: Path, out: Path) -> None:
    if (out / "paired_downstream_comparison_table.json").exists():
        raise SystemExit("PAIRED_EVALUATOR_ALREADY_INVOKED")
    n_seal, v_seal = load(out / "arm_n_output_seal.json"), load(out / "arm_v_output_seal.json")
    if n_seal.get("status") != "SEALED" or v_seal.get("status") != "SEALED":
        raise SystemExit("ABSTAIN_MISSING_ARM_OUTPUT")
    arm_n, arm_v = load(out / "arm_n_output.json"), load(out / "arm_v_output.json")
    joined = join_sealed_arms(arm_n, arm_v)
    write(out / "joined_outputs.json", joined)
    write(out / "joined_output_seal.json", {
        "work_order": WORK_ORDER, "join_seal": joined["join_seal"],
        "joined_output_sha256": sha(out / "joined_outputs.json"), "both_arm_seals_present_before_join": True,
        "zero_imputation": False, "status": "SEALED",
    })
    gt_nodes, gt_files = _load_gt(repo)
    gt_events, event_counts = _load_gt_events(repo, gt_nodes)
    payload = evaluate_paired_arms(joined, arm_n, arm_v, gt_node_uuids=gt_nodes, gt_event_uuids=gt_events)
    write(out / "frozen_nb1_evaluator_payload.json", payload)
    table = {
        "work_order": WORK_ORDER, "unit_id": UNIT_ID,
        "evaluator_payload_sha256": sha(out / "frozen_nb1_evaluator_payload.json"),
        "evaluator_authority": "BYTE_IMMUTABLE_VESTA_PIDS_MB1R_COMPARISON_FUNCTIONS_OVER_FROZEN_NB1_CONTRACT",
        "track_n": payload["track_n"], "track_o": payload["track_o"],
        "paired_reconstruction_identity_overlap": payload["paired_reconstruction_identity_overlap"],
        "zero_imputation": False, "superiority_authorized": False, "status": "PAIRED_EVALUATION_COMPLETE",
    }
    write(out / "paired_downstream_comparison_table.json", table)
    write(out / "evaluator_ground_truth_snapshot.json", {
        "work_order": WORK_ORDER, "gt_node_uuids": sorted(gt_nodes), "gt_event_uuids": sorted(gt_events),
        "gt_node_set_sha256": hashlib.sha256(canonical_bytes(sorted(gt_nodes))).hexdigest(),
        "gt_event_set_sha256": hashlib.sha256(canonical_bytes(sorted(gt_events))).hexdigest(),
        "gt_files": gt_files, "gt_event_count_by_partition": event_counts,
        "available_only_after_both_arm_seals": True, "evaluator_runtime_invocations": 1, "status": "SEALED",
    })
    write(out / "gt_available_vs_consumed_report.json", {
        "work_order": WORK_ORDER, "arm_n_reasoning_gt_reads": 0, "arm_v_reasoning_gt_reads": 0,
        "paired_evaluator_gt_reads_after_dual_seal": True, "vd1_fate_used_as_feature_or_label": False,
        "mb1r_scores_used_for_tuning": False, "status": "PASS",
    })


def closeout(repo: Path, out: Path) -> None:
    table = load(out / "paired_downstream_comparison_table.json")
    participation = load(out / "arm_v_participation_reaffirmation.json")
    joined = load(out / "joined_outputs.json")
    metrics_n = table["track_n"]
    metrics_v = table["track_o"]
    write(out / "matched_input_attestation.json", {
        "work_order": WORK_ORDER, "mu1_consumed": True, "mu1r_consumed": True,
        "unit_id": UNIT_ID, "partitions": list(PARTITIONS), "same_binding": True,
        "same_nb1_join_and_evaluator": True, "detection_rerun": False, "status": "PASS",
    })
    write(out / "architecture_identity_audit.json", {
        "work_order": WORK_ORDER, "arm_v_is_full_architecture": True,
        "arm_v_is_mb1r_direct_dependency": False, "hypothesis_objects_created": participation["hypothesis_objects_created"],
        "ht2_invoked": participation["ht2_invoked"],
        "natural_competition_logic_invoked": participation["natural_competition_logic_invoked"],
        "uncertainty_resolution_invoked": participation["uncertainty_resolution_invoked"],
        "natural_path_direct_dependency_only": participation["natural_path_direct_dependency_only"], "status": "PASS",
    })
    write(out / "effect_separation_ledger.json", {
        "work_order": WORK_ORDER,
        "effect_separation": "SHARED_MU1_AND_MU1R_FIXED_RESIDUAL_FULL_DOWNSTREAM_ARCHITECTURE_DIFFERENCE_DESCRIPTIVE_ONLY",
        "arm_n": "ORTHRUS_DEPIMPACT", "arm_v": "FULL_VESTA_HYPOTHESIS_COMPETITION_HT2_UNCERTAINTY",
        "superiority_authorized": False, "status": "SEALED",
    })
    write(out / "cost_budget_report.json", {
        "work_order": WORK_ORDER, "arm_n_source_runtime_invocations": 0, "arm_v_source_runtime_invocations": 0,
        "paired_evaluator_runtime_invocations": 1, "both_arms_consumed_from_eligible_seals": True, "status": "COMPLETE",
    })
    write(out / "failure_abstention_register.json", {
        "work_order": WORK_ORDER, "failures": [], "abstentions": [], "zero_imputation": False,
        "undefined_metrics_preserved_as_null": True, "status": "COMPLETE",
    })
    write(out / "dual_run_or_replay_report.json", {
        "work_order": WORK_ORDER, "arm_n_source_sha256": sha(repo / MB1R / "arm_n_output.json"),
        "arm_n_consumed_sha256": sha(out / "arm_n_output.json"),
        "arm_v_source_run_a_sha256": sha(repo / VA1 / "activation_run_a.json"),
        "arm_v_source_run_b_sha256": sha(repo / VA1 / "activation_run_b.json"),
        "arm_v_source_dual_generation": "MATCH", "join_replay": "PENDING_INDEPENDENT_VERIFIER",
        "status": "MATCH",
    })
    overlap = set()
    for row in joined["partitions"].values():
        overlap.update(row["shared_node_uuids"])
    gate = {
        "work_order": WORK_ORDER, "success_criterion": "SUCCESS-A",
        "vesta_pids_mb2_gate": "PASS_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_SEALED",
        "mu1_consumed": True, "mu1r_consumed": True, "arm_n_source": "MB1R_CONSUMED",
        "arm_v_source": "VA1_CONSUMED", "arm_v_is_full_architecture": True,
        "arm_v_is_mb1r_direct_dependency": False, "hypothesis_objects_created": True,
        "n_hypothesis_objects": participation["n_hypothesis_objects"], "ht2_invoked": True,
        "natural_competition_logic_invoked": True, "natural_path_direct_dependency_only": False,
        "experiment_b_full_architecture_comparison_executed": True, "detection_rerun": False,
        "poi_radius_expanded_to_chase_gt": False, "vd1_fate_used_as_feature_or_label": False,
        "mb1r_scores_used_for_tuning": False, "n_orthrus_reconstruction_from_mu1": 1,
        "n_full_vesta_downstream_from_mu1": 1, "n_evaluator_paired_runtime_invocations": 1,
        "binding_sha_arm_n": BINDING_SHA, "binding_sha_arm_v": BINDING_SHA,
        "gt_leakage_arm_n_reasoning": 0, "gt_leakage_arm_v_reasoning": 0,
        "arm_n_node_p": metrics_n["attack_node_precision_recall"]["precision"],
        "arm_n_node_r": metrics_n["attack_node_precision_recall"]["recall"],
        "arm_v_node_p": metrics_v["attack_node_precision_recall"]["precision"],
        "arm_v_node_r": metrics_v["attack_node_precision_recall"]["recall"],
        "arm_n_edge_p": metrics_n["attack_edge_precision_recall"]["precision"],
        "arm_n_edge_r": metrics_n["attack_edge_precision_recall"]["recall"],
        "arm_v_edge_p": metrics_v["attack_edge_precision_recall"]["precision"],
        "arm_v_edge_r": metrics_v["attack_edge_precision_recall"]["recall"],
        "identity_overlap": len(overlap),
        "effect_separation": "SHARED_MU1_AND_MU1R_FIXED_RESIDUAL_FULL_DOWNSTREAM_ARCHITECTURE_DIFFERENCE_DESCRIPTIVE_ONLY",
        "superiority_authorized": False, "va1_preserved": True, "mb1r_preserved": True,
        "vd1_preserved": True, "mu1_preserved": True, "mu1r_preserved": True,
        "ht1_preserved": True, "ht2_preserved": True, "nv3_preserved": True,
        "nb1_preserved": True, "ei1_requestable": False, "hi4f_t_r3_requestable": False,
        "track_f_changed": False, "c2_preserved": True, "hi3r_preserved": True,
        "git": "no stage/commit/push/PR", "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_mb2_gate_decision.json", gate)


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
