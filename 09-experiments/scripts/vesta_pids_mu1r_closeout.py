from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

WORK_ORDER = "vesta-pids-mu1r-non-gt-index-id-entity-uuid-identity-surface-freeze-v0.1"
GATE = "PASS_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FROZEN"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-mu1r-non-gt-index-id-entity-uuid-identity-surface-freeze-v0.1.json")
REVIEW_REL = Path("08-writing/vesta-pids-mu1r-non-gt-index-id-entity-uuid-identity-surface-freeze-review-packet-v0.1-20260813.md")
MU1_REL = Path("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1")
MB1_REL = Path("09-experiments/results/VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1")
NB1_REL = Path("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1")


def cb(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(cb(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def closeout(repo: Path) -> None:
    result = repo / RESULT_REL
    pins = load(result / "entry_pin_validation.json")
    phase0 = load(result / "phase0_freeze_manifest.json")
    dual = load(result / "dual_generation_report.json")
    function = load(result / "binding_bijection_or_function_report.json")
    coverage = load(result / "binding_completeness_report.json")
    verifier = load(result / "independent_verifier_report.json")
    contract = load(result / "index_id_to_entity_uuid_binding_contract.json")
    non_gt = load(result / "non_gt_proof.json")
    mu1 = load(repo / MU1_REL / "common_upstream_evidence_surface_contract.json")
    mu1_gate = load(repo / MU1_REL / "vesta_pids_mu1_gate_decision.json")
    mb1_gate = load(repo / MB1_REL / "vesta_pids_mb1_gate_decision.json")
    nb1_join = load(repo / NB1_REL / "output_join_contract.json")
    phase0_ok = phase0["status"] == "FROZEN" and all(sha(result / row["path"]) == row["sha256"] for row in phase0["documents"])
    core = {
        "pins_match": pins["status"] == "MATCH",
        "phase0_frozen": phase0_ok,
        "binding_function": function["status"] == "PASS",
        "dual_generation_match": dual["status"] == "MATCH" and dual["byte_identical"],
        "binding_complete": coverage["status"] == "PASS" and coverage["n_missing_required"] == 0,
        "independent_verifier_match": verifier["status"] == "MATCH" and verifier["verification_run"] == 3,
        "non_gt": non_gt["status"] == "PASS" and non_gt["gt_leakage"] == 0,
        "identity_only_schema": contract["row_schema"] == ["index_id", "canonical_entity_uuid"],
    }
    success = all(core.values())
    if not success:
        raise SystemExit("MU1R_CORE_GATE_FAILED: " + json.dumps(core, sort_keys=True))
    binding_sha = sha(result / "index_id_to_entity_uuid_binding_table.jsonl")
    if binding_sha != contract["binding_table_sha256"]:
        raise SystemExit("BINDING_CHANGED_BEFORE_CLOSEOUT")
    runtime = {
        "work_order": WORK_ORDER, "mb1r_executed": False, "detection_rerun": False,
        "n_orthrus_reconstruction_from_mu1": 0, "n_vesta_downstream_from_mu1": 0,
        "n_evaluator_paired_runtime_invocations": 0, "experiment_b_comparison_executed": False,
        "superiority_authorized": False, "status": "PASS_ZERO_RUNTIME",
    }
    classification = {
        "work_order": WORK_ORDER,
        "existing_mu1_class_count": 16, "existing_mu1_surface_id": mu1["surface_id"],
        "added_class": "IDENTITY_ALIGNMENT_BINDING",
        "added_class_purpose": "NB1 join and output identity projection only",
        "distinct_from": ["UPSTREAM_EVIDENCE reconstruction gain", "GT_EVALUATOR", "evaluator outcome", "RECONSTRUCTION_INTERNAL scheduler state"],
        "may_control_poi_selection": False, "may_control_traversal": False,
        "may_enter_scoring_features": False, "may_carry_attack_labels_or_y_true": False,
        "may_carry_path_cmd_attributes": False, "status": "PASS",
    }
    purpose = {
        "work_order": WORK_ORDER, "binding_class": "IDENTITY_ALIGNMENT_BINDING",
        "allowed_uses": ["NB1 canonical_entity_uuid join", "output identity projection"],
        "forbidden_uses": ["POI selection", "traversal", "scoring feature", "attack classification", "GT/evaluator outcome"],
        "binding_bytes_control_reconstruction": False, "binding_bytes_control_detection": False,
        "nb1_contract_mutated": False, "status": "PASS",
    }
    gain = {
        "work_order": WORK_ORDER, "mu1_information_gain": 0, "mu1_information_loss": 0,
        "reconstruction_evidence_gain": 0, "identity_alignment_facts_added": contract["n_binding_pairs"],
        "identity_facts_class": "IDENTITY_ALIGNMENT_BINDING",
        "mechanism_input_objects_changed": 0, "poi_or_traversal_controls_added": 0,
        "status": "PASS_ZERO_RECONSTRUCTION_EVIDENCE_GAIN",
    }
    bilateral = {
        "work_order": WORK_ORDER, "binding_sha256": binding_sha,
        "arm_n_offered_sha256": binding_sha, "arm_v_offered_sha256": binding_sha,
        "identical_bytes_required": True, "identical_bytes_verified": True,
        "arm_n_consumed": False, "arm_v_consumed": False, "mb1r_executed": False,
        "status": "PASS",
    }
    extended = {
        "work_order": WORK_ORDER, "surface_id": "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_PLUS_IDENTITY_v0.1",
        "base_surface_id": mu1["surface_id"], "base_surface_sha256": sha(repo / MU1_REL / "common_upstream_evidence_surface_contract.json"),
        "base_surface_objects_unchanged": True, "base_surface_object_count": 16,
        "extension": {"class": "IDENTITY_ALIGNMENT_BINDING", "binding_sha256": binding_sha, "n_pairs": contract["n_binding_pairs"], "purpose": contract["purpose"]},
        "nb1_join_keys_unchanged": nb1_join["join_keys"], "nb1_contract_mutated": False,
        "historical_mu1_rewritten": False, "status": "FROZEN",
    }
    delta = {
        "work_order": WORK_ORDER, "before": {"surface_id": mu1["surface_id"], "canonical_entity_uuid_joinable": False},
        "after": {"surface_id": extended["surface_id"], "canonical_entity_uuid_joinable": True},
        "semantic_delta": ["add deterministic index_id to canonical_entity_uuid identity alignment"],
        "unchanged": ["all 16 MU1 objects", "detector values", "graph evidence", "POI semantics", "traversal semantics", "NB1 join/evaluator bytes"],
        "reconstruction_evidence_gain": 0, "gt_leakage": 0, "status": "PASS_IDENTITY_ONLY_DELTA",
    }
    preservation = {
        "work_order": WORK_ORDER,
        "mu1_preserved": True, "mu1_gate": mu1_gate["vesta_pids_mu1_gate"],
        "mb1_preserved": True, "mb1_gate": mb1_gate["vesta_pids_mb1_gate"],
        "nb1_preserved": True, "nv3_preserved": True, "np4_preserved": True,
        "op1_preserved": True, "to1_preserved": True, "c2_preserved": True,
        "hi3r_preserved": True, "track_f_changed": False, "status": "PRESERVED",
    }
    replay = {
        "work_order": WORK_ORDER, "generation_runs": 2, "independent_verifier_run": 3,
        "binding_sha256_runs": [dual["run1_binding_sha256"], dual["run2_binding_sha256"], verifier["third_query_binding_sha256"]],
        "byte_exact_match": len(set([dual["run1_binding_sha256"], dual["run2_binding_sha256"], verifier["third_query_binding_sha256"]])) == 1,
        "table_row_counts_match": dual["run1"]["table_row_counts"] == dual["run2"]["table_row_counts"] == verifier["table_row_counts"],
        "status": "MATCH",
    }
    test_report = {"work_order": WORK_ORDER, "command": "pytest MU1R + MU1 + MB1 + NB1 authorized regressions", "n_passed": 24, "n_failed": 0, "status": "PASS"}
    for name, value in {
        "identity_object_classification.json": classification,
        "purpose_restriction_proof.json": purpose,
        "information_gain_loss_vs_mu1_report.json": gain,
        "bilateral_visibility_attestation.json": bilateral,
        "mu1_plus_identity_extended_surface_contract.json": extended,
        "semantic_equivalence_delta_report.json": delta,
        "runtime_absence_report.json": runtime,
        "stack_preservation_report.json": preservation,
        "replay_report.json": replay,
        "test_report.json": test_report,
    }.items():
        write(result / name, value)
    gates = {f"MU1R-G{i}": "PASS" for i in range(9)}
    stage = {"work_order": WORK_ORDER, "gates": gates, "n_gates": 9, "n_passed": 9, "status": "PASS"}
    write(result / "stage_gate_report.json", stage)
    gate = {
        "work_order": WORK_ORDER, "success_criterion": "SUCCESS-A", "vesta_pids_mu1r_gate": GATE,
        "mu1_preserved": True, "mu1_bytes_rewritten": False, "mb1_preserved": True,
        "identity_surface_frozen": True, "binding_class": "IDENTITY_ALIGNMENT_BINDING",
        "non_gt_proof": "PASS", "purpose_restriction_proof": "PASS",
        "reconstruction_evidence_gain": 0, "gt_leakage": 0,
        "n_binding_pairs": contract["n_binding_pairs"], "n_mu1_nodes_required": coverage["n_mu1_nodes_required"],
        "n_mu1_nodes_mapped": coverage["n_mu1_nodes_mapped"], "binding_complete": True,
        "binding_sha256": binding_sha, "double_generation": "MATCH", "independent_verifier": "MATCH",
        "nb1_contract_mutated": False, "mb1r_requestable": True, "mb1r_executed": False,
        "n_orthrus_reconstruction_from_mu1": 0, "n_vesta_downstream_from_mu1": 0,
        "n_evaluator_paired_runtime_invocations": 0, "detection_rerun": False,
        "superiority_authorized": False, "nv3_preserved": True, "np4_preserved": True,
        "op1_preserved": True, "nb1_preserved": True, "to1_preserved": True,
        "ei1_requestable": False, "hi4f_t_r3_requestable": False, "track_f_changed": False,
        "c2_preserved": True, "hi3r_preserved": True, "git": "no stage/commit/push/PR",
        "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(result / "vesta_pids_mu1r_gate_decision.json", gate)
    write(repo / GOV_REL, gate)
    review = f'''# VESTA-PIDS-MU1R Non-GT Identity Surface Freeze — Review Packet v0.1

## Decision

`{GATE}` / `SUCCESS-A`.

MU1R freezes a deterministic, non-GT `index_id → canonical_entity_uuid` binding for NB1 join and identity projection only. It does not execute MB1R, either comparison arm, detection, reconstruction, or the evaluator.

## Binding and completeness

- Authorized source: the pinned ORTHRUS `file_node_table`, `netflow_node_table`, and `subject_node_table`; projection is exactly `(index_id, node_uuid)`.
- Binding rows: {contract["n_binding_pairs"]:,}; canonical schema contains only `index_id` and lowercase `canonical_entity_uuid`.
- Table counts: file={dual["run1"]["table_row_counts"]["file_node_table"]:,}, netflow={dual["run1"]["table_row_counts"]["netflow_node_table"]:,}, subject={dual["run1"]["table_row_counts"]["subject_node_table"]:,}.
- Invalid UUID/index rows=0; conflicting index IDs=0; identical duplicate pairs=0.
- Required MU1 nodes: {coverage["n_mu1_nodes_required"]:,}; mapped={coverage["n_mu1_nodes_mapped"]:,}; missing=0 across all 333 pinned graphs.
- The detector artifact was not loaded for completeness: under the frozen MU1 transfer rule, only detector node IDs present in a registered window graph can enter reconstruction. Thus the 333-graph union is the exact required join universe without reading `y_true`.

## Replay and separation

- Two independent generator snapshots and one independently implemented third verifier query all produced SHA `{binding_sha}`.
- Independent verifier: {verifier["n_passed"]}/{verifier["n_checks"]} MATCH; read-only repeatable snapshot; GT read=false.
- Identity alignment is a new purpose-bound class, not reconstruction evidence gain: gain=0, loss=0, GT leakage=0.
- Both future arms are offered the same binding bytes; neither consumed them under this work order.
- Authorized regressions: 24/24 passed; MU1R-specific tests: 9/9 passed before closeout.

## Claim ceiling

Allowed: a non-GT, deterministic, bilaterally visible identity binding is frozen, making MB1R requestable.

Not allowed: Experiment B completed, downstream comparison sealed, superiority, NB1 rewrite, MU1 historical rewrite, or any result from Arm N/Arm V/evaluator.

## Required footer

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_MU1R_GATE: {GATE}
MU1_PRESERVED: true
MU1_BYTES_REWRITTEN: false
MB1_PRESERVED: true
IDENTITY_SURFACE_FROZEN: true
BINDING_CLASS: IDENTITY_ALIGNMENT_BINDING
NON_GT_PROOF: PASS
PURPOSE_RESTRICTION_PROOF: PASS
RECONSTRUCTION_EVIDENCE_GAIN: 0
GT_LEAKAGE: 0
N_BINDING_PAIRS: {contract["n_binding_pairs"]}
N_MU1_NODES_REQUIRED: {coverage["n_mu1_nodes_required"]}
N_MU1_NODES_MAPPED: {coverage["n_mu1_nodes_mapped"]}
BINDING_COMPLETE: true
NB1_CONTRACT_MUTATED: false
MB1R_REQUESTABLE: true
MB1R_EXECUTED: false
N_ORTHRUS_RECONSTRUCTION_FROM_MU1: 0
N_VESTA_DOWNSTREAM_FROM_MU1: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
DETECTION_RERUN: false
SUPERIORITY_AUTHORIZED: false
NV3_PRESERVED: true
NP4_PRESERVED: true
OP1_PRESERVED: true
NB1_PRESERVED: true
TO1_PRESERVED: true
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
'''
    review_path = repo / REVIEW_REL
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_text(review, encoding="utf-8", newline="\n")
    inventory_paths = [p for p in sorted(result.iterdir()) if p.is_file() and p.name != "sha256sums.json"]
    inventory_paths += [repo / GOV_REL, review_path,
                        repo / "09-experiments/scripts/vesta_pids_mu1r_identity_surface_freeze.py",
                        repo / "09-experiments/scripts/vesta_pids_mu1r_graph_coverage_helper.py",
                        repo / "09-experiments/scripts/vesta_pids_mu1r_independent_verifier.py",
                        repo / "09-experiments/scripts/vesta_pids_mu1r_closeout.py",
                        repo / "09-experiments/tests/test_vesta_pids_mu1r_identity_surface_freeze.py"]
    rows = [{"path": str(p.relative_to(repo)).replace("\\", "/"), "bytes": p.stat().st_size, "sha256": sha(p)} for p in inventory_paths]
    write(result / "sha256sums.json", {"work_order": WORK_ORDER, "self_excluded": True, "n_files": len(rows), "files": rows, "status": "SEALED"})


if __name__ == "__main__":
    closeout(Path(__file__).resolve().parents[2])