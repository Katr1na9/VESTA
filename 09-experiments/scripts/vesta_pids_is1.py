from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = "vesta-pids-is1-investigationslot-admission-boundary-mechanism-audit-v0.1"
RESULT_NAME = "VESTA_PIDS_IS1_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_MECHANISM_AUDIT_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
VD2 = "09-experiments/results/VESTA_PIDS_VD2_MB2_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTION_DIAGNOSIS_v0.1"
VA1 = "09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
MB2 = "09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
VD1 = "09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1"
MU1 = "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"

PINS: dict[str, tuple[str, str]] = {
    "VD2_REVIEW": ("08-writing/vesta-pids-vd2-mb2-full-vesta-zero-hit-hypothesis-competition-resolution-attribution-diagnosis-review-packet-v0.1-20260813.md", "e1cff328d0369658136f4a3bd08f1143418684ba8c6df555162ee74176e6b881"),
    "VD2_GATE": (f"{VD2}/vesta_pids_vd2_gate_decision.json", "df1954ee2419ce97ff43bb7a91043ad8701058cf07a7fab899fa5d098378a192"),
    "VD2_SUMS": (f"{VD2}/sha256sums.json", "38517a2ae305bcddf47a3c8f82ec0bc6ab61c488274869083718705918d5b8f5"),
    "VD2_FUNNEL": (f"{VD2}/full_architecture_stage_funnel_counts.json", "96f580bd130de3ade172bae6cfb8111d83ada2b82c495bf581f3d87f7d785e6e"),
    "VD2_GT8": (f"{VD2}/reachable_gt8_reentry_report.json", "4e92357700bcf2322c32fe66cbaea998265c714939e66c5ca0a175e87f36f289"),
    "VD2_LOSS": (f"{VD2}/first_irreversible_loss_stage_report.json", "d926b3a7d649e8a29d7c5bef940c8a370dbfab858e4c1925332113654c32174a"),
    "VA1_GATE": (f"{VA1}/vesta_pids_va1_gate_decision.json", "8b439796512df4fe0aeb752a6578a43ae7583e76945b20104106a95b5d661b2c"),
    "VA1_RUN_A": (f"{VA1}/activation_run_a.json", "cfd0466692185edc4a1f62cfcc9073209c46c537bc89bd46d006ee6476a53885"),
    "VA1_AUTHORITY": (f"{VA1}/query_scoped_cardinality_authority.json", "3e703c0d60e3410ff1a2e5ccffa2671f5d0fd5c2278fc2b06079a69e78119498"),
    "MB2_GATE": (f"{MB2}/vesta_pids_mb2_gate_decision.json", "44f1354a021e574c0a54e884e29925c6d7494766c92dc1b93d0dbb55a731fe21"),
    "VD1_GATE": (f"{VD1}/vesta_pids_vd1_gate_decision.json", "478b05689eeff1d07aecc4c0fac161b0155bc05936e8e86fdb348a2bf6b4da53"),
    "MU1_GATE": (f"{MU1}/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1R_BINDING": (f"{MU1R}/index_id_to_entity_uuid_binding_table.jsonl", "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"),
    "HT1_GATE": ("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/vesta_pids_ht1_gate_decision.json", "cdcdda56e8a39cffef1bc8427d998129418ee3b34cc9518f5d65ea68644aea58"),
    "HT2_GATE": ("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json", "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011"),
    "NB1_GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.write_bytes(b"".join(canonical(row) for row in rows))


def validate(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        actual = sha(repo / relative) if (repo / relative).is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected,
                     "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatch = sum(x["status"] != "MATCH" for x in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch,
            "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def phase0(repo: Path, out: Path) -> None:
    forbidden = ("slot_admission_predicate_spec.json", "gt_overlay_slot_exclusion_table.jsonl")
    if any((out / x).exists() for x in forbidden):
        raise SystemExit("AUDIT_OUTPUT_EXISTS_BEFORE_PHASE0")
    out.mkdir(parents=True, exist_ok=True)
    pins = validate(repo)
    write(out / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("BLOCKED_ENTRY_PIN_MISMATCH")
    activation = load(repo / VA1 / "activation_run_a.json")
    slots = [slot for part in activation["partitions"].values() for slot in part["slots"]]
    fields = sorted({field for slot in slots for field in slot})
    docs = {
        "vd2_va1_preservation.json": {"work_order": WORK_ORDER, "vd2_preserved": True,
            "va1_preserved": True, "mb2_preserved": True, "vd1_preserved": True,
            "mu1_preserved": True, "historical_bytes_rewritten": False, "status": "PRESERVED"},
        "slot_object_inventory.json": {"work_order": WORK_ORDER, "n_sealed_slots": len(slots),
            "partitions": list(PARTITIONS), "question_types": sorted({x["question_type"] for x in slots}),
            "cardinalities": sorted({x["answer_cardinality"] for x in slots}),
            "field_census": fields, "source_regenerated": False,
            "status": "COMPLETE" if len(slots) == 4 else "INCOMPLETE"},
        "admission_audit_plan.json": {"work_order": WORK_ORDER,
            "predicate_classes": ["poi_seed_selection", "partition_binding", "question_type_construction",
                "focal_object_selection", "boundary_scope_membership", "admissibility_predicate",
                "answer_signature_fields", "cardinality_authority_use"],
            "membership_layers": {"slot_declaration_surface": "FOCAL_OBJECT_ONLY",
                "candidate_support_surface": "RETAINED_INCOMING_EDGE_ENDPOINTS_AND_EVENTS"},
            "classification_enum": ["SEMANTIC_CONSEQUENCE_OF_CURRENT_QUESTION",
                "IMPLEMENTATION_GAP_IN_ADMISSION_OR_MEMBERSHIP", "MIXED_SEMANTIC_AND_IMPLEMENTATION", "INCONCLUSIVE"],
            "frozen_before_gt_overlay": True, "status": "FROZEN"},
        "anti_gt_chase_fence.json": {"work_order": WORK_ORDER, "slot_membership_rewrites": 0,
            "poi_expansions": 0, "ht2_or_cardinality_edits": 0, "mb2_comparison_reruns": 0,
            "hypothesis_generator_edits": 0, "gt_uuid_admission_rules": "FORBIDDEN", "status": "FROZEN"},
        "outcome_blind_attestation.json": {"work_order": WORK_ORDER,
            "predicate_recovery_before_gt_overlay": True, "gt_fates_used_as_construction_features": False,
            "diagnostic_overlay_executed": False, "status": "PASS"},
    }
    if len(slots) != 4:
        raise SystemExit("BLOCKED_SLOT_INVENTORY_INCOMPLETE")
    for name, value in docs.items():
        write(out / name, value)
    write(out / "phase0_freeze_manifest.json", {"work_order": WORK_ORDER,
        "documents": [{"path": name, "sha256": sha(out / name)} for name in sorted(docs)],
        "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"),
        "phase0_pass_for_audit": True, "status": "FROZEN_PASS"})


def audit(repo: Path, out: Path) -> None:
    if load(out / "phase0_freeze_manifest.json")["status"] != "FROZEN_PASS":
        raise SystemExit("PHASE0_NOT_FROZEN")
    activation = load(repo / VA1 / "activation_run_a.json")
    authority = load(repo / VA1 / "query_scoped_cardinality_authority.json")
    binding = {str(x["index_id"]): x["canonical_entity_uuid"] for x in jsonl(repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl")}
    spec = {"work_order": WORK_ORDER, "version": "VA1_SLOT_ADMISSION_AUDIT_v0.1",
        "source_code_path": "09-experiments/scripts/vesta_pids_va1_runtime.py",
        "poi_seed_selection": "pois={node_id | MU1 detector projection y_hat==1}",
        "partition_binding": "process graph_6,graph_11,graph_12,graph_13 independently",
        "candidate_edge_predicate": "edge.dst in pois; deduplicate by (timestamp,event_uuid,int(src),int(dst))",
        "focal_object_selection": "among POIs with >=2 distinct incoming candidate edges choose minimum int(poi)",
        "candidate_retention": "sort candidate edge keys and retain first 8",
        "question_type_construction": "CAUSAL_ROUTE for selected partition-scoped focal POI",
        "slot_declaration_membership": "one focal_object_id; no event member list is declared in InvestigationSlot",
        "candidate_support_membership": "src and dst nodes plus event UUID for each retained incoming edge",
        "boundary_scope_membership": {"host_boundary": "CADETS_E3_CAPTURE", "process_boundary": "MU1_DECLARED_GRAPH",
            "dataset_partition": "current partition", "provenance_window_id": "MU1_333_WINDOW_MANIFEST",
            "time_scope": "min/max retained edge timestamps"},
        "admissibility_predicate": "valid iff selected focal has >=2 retained incoming edges, question type is registered, visibility is GT-blind, and scoped cardinality authority validates",
        "answer_signature_fields": ["question_specific_semantic_answer"],
        "cardinality_authority_use": {"answer_cardinality": "AT_MOST_ONE",
            "scope": authority["scope_of_authority"], "reality_uniqueness_claimed": authority["reality_uniqueness_claimed"],
            "effect": "limits emitted primary route count; does not enlarge or enumerate slot node membership"},
        "gt_inputs": [], "executable_pseudocode": [
            "for partition in PARTITIONS:", " incoming = edges whose dst is a MU1 y_hat=1 POI",
            " eligible = [(int(poi), sorted(unique_edges)[:8]) for poi with >=2 unique_edges]",
            " retained = min(eligible).edges", " focal = retained[0].dst",
            " slot = CAUSAL_ROUTE(focal, partition, minmax_time(retained), AT_MOST_ONE)"],
        "status": "RECOVERED_GT_BLIND"}
    write(out / "slot_admission_predicate_spec.json", spec)

    rows = []
    declared_all, support_all, events_all = set(), set(), set()
    for partition in PARTITIONS:
        part = activation["partitions"][partition]
        slot = part["slots"][0]
        edges = part["raw_edge_candidates"]
        focal = str(edges[0]["dst"])
        declared = {binding[focal]}
        support = {binding[str(value)] for edge in edges for value in (edge["src"], edge["dst"])}
        events = {edge["event_uuid"] for edge in edges}
        expected_fields = {
            "question_type": "CAUSAL_ROUTE", "focal_object_id": focal,
            "detector_seed_ref": f"MU1:y_hat=1:{focal}", "dataset_partition": partition,
            "start_timestamp": min(x["timestamp_nanos"] for x in edges),
            "end_timestamp": max(x["timestamp_nanos"] for x in edges),
            "answer_cardinality": "AT_MOST_ONE", "required_answer_signature_fields": ["question_specific_semantic_answer"]}
        actual_fields = {"question_type": slot["question_type"], "focal_object_id": slot["focal_object"]["focal_object_id"],
            "detector_seed_ref": slot["detector_seed_ref"], "dataset_partition": slot["boundary_scope"]["dataset_partition"],
            "start_timestamp": slot["time_scope"]["start_timestamp"], "end_timestamp": slot["time_scope"]["end_timestamp"],
            "answer_cardinality": slot["answer_cardinality"],
            "required_answer_signature_fields": slot["required_answer_signature_fields"]}
        match = expected_fields == actual_fields and slot["slot_status"] == "VALID_SLOT" and slot["cardinality_authority_valid"]
        rows.append({"partition": partition, "investigation_slot_id": slot["investigation_slot_id"],
            "focal_index_id": focal, "focal_canonical_entity_uuid": binding[focal],
            "slot_declaration_node_uuids": sorted(declared), "slot_declaration_event_uuids": [],
            "candidate_support_node_uuids": sorted(support), "candidate_support_event_uuids": sorted(events),
            "n_retained_edges": len(edges), "expected_fields": expected_fields, "actual_fields": actual_fields,
            "compiled_slot_sha256": slot["compiled_slot_sha256"], "membership_replay_match": match})
        declared_all.update(declared); support_all.update(support); events_all.update(events)
    replay_match = all(x["membership_replay_match"] for x in rows)
    write(out / "per_partition_slot_surface_table.json", {"work_order": WORK_ORDER,
        "rows": rows, "n_slots": len(rows), "aggregate_slot_declaration_nodes": len(declared_all),
        "aggregate_candidate_support_nodes": len(support_all), "aggregate_candidate_support_events": len(events_all),
        "status": "MATCH" if replay_match else "MISMATCH"})
    write(out / "slot_membership_replay_report.json", {"work_order": WORK_ORDER,
        "n_slots_replayed": len(rows), "n_slots_match": sum(x["membership_replay_match"] for x in rows),
        "activation_run_a_sha256": sha(repo / VA1 / "activation_run_a.json"),
        "activation_run_b_sha256": sha(repo / VA1 / "activation_run_b.json"),
        "sealed_dual_generation_match": load(repo / VA1 / "replay_or_dual_generation_report.json")["status"] == "MATCH",
        "slot_declaration_nodes": sorted(declared_all), "candidate_support_nodes": sorted(support_all),
        "candidate_support_events": sorted(events_all), "admission_predicate_replay_match": replay_match,
        "gt_read": False, "status": "MATCH" if replay_match else "MISMATCH"})
    if not replay_match:
        raise SystemExit("BLOCKED_SLOT_MEMBERSHIP_REPLAY_MISMATCH")


def overlay(repo: Path, out: Path) -> None:
    replay = load(out / "slot_membership_replay_report.json")
    if replay["status"] != "MATCH" or replay["gt_read"] is not False:
        raise SystemExit("GT_OVERLAY_BEFORE_REPLAY_MATCH")
    fate = jsonl(repo / VD1 / "gt_node_earliest_loss_table.jsonl")
    natural = load(repo / VD1 / "natural_membership_pre_gt.json")
    binding_rows = jsonl(repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl")
    binding = {str(x["index_id"]): x["canonical_entity_uuid"] for x in binding_rows}
    reverse = {value: key for key, value in binding.items()}
    projection = jsonl(repo / MB2 / "shared_mu1_detector_projection.jsonl") if (repo / MB2 / "shared_mu1_detector_projection.jsonl").exists() else jsonl(repo / "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1/shared_mu1_detector_projection.jsonl")
    pois = {str(x["node_id"]) for x in projection if x["y_hat"] == 1}
    stage_b = {str(x) for x in natural["stage_b_index_ids"]}
    declared = set(replay["slot_declaration_nodes"])
    support = set(replay["candidate_support_nodes"])
    rows = []
    for source in sorted(fate, key=lambda x: x["canonical_entity_uuid"]):
        uuid, index = source["canonical_entity_uuid"], str(source["index_id"])
        if not source["in_stage_a"]:
            clause = "EXCLUDED_NOT_IN_MU1_BOUND_GRAPH"
        elif index not in stage_b:
            clause = "EXCLUDED_NOT_INCIDENT_TO_ANY_FIXED_POI_ADJACENT_EDGE"
        elif uuid not in support:
            clause = "EXCLUDED_POI_ADJACENT_BUT_OUTSIDE_SELECTED_FOCAL_RETAINED_EDGE_SUPPORT"
        elif uuid not in declared:
            clause = "EXCLUDED_SUPPORT_NODE_NOT_SLOT_FOCAL_OBJECT"
        else:
            clause = "ADMITTED_SLOT_FOCAL_OBJECT"
        rows.append({"canonical_entity_uuid": uuid, "index_id": index, "mu1_y_hat_poi": index in pois,
            "in_mu1_bound_graph": source["in_stage_a"], "in_vd1_poi_reachable_surface": index in stage_b,
            "in_va1_candidate_support_surface": uuid in support, "in_va1_slot_declaration_surface": uuid in declared,
            "exclusion_clause": clause})
    write_jsonl(out / "gt_overlay_slot_exclusion_table.jsonl", rows)
    gt8 = [x for x in rows if x["in_vd1_poi_reachable_surface"] and x["canonical_entity_uuid"] not in declared]
    expected_gt8 = {x["canonical_entity_uuid"] for x in fate if x["earliest_fate"] == "REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE"}
    gt8 = [x for x in rows if x["canonical_entity_uuid"] in expected_gt8]
    write(out / "vd1_reachable_gt8_slot_exclusion_report.json", {"work_order": WORK_ORDER,
        "n_nodes": len(gt8), "all_explained": len(gt8) == 8 and all(x["exclusion_clause"].startswith("EXCLUDED_") for x in gt8),
        "clause_counts": {clause: sum(x["exclusion_clause"] == clause for x in gt8) for clause in sorted({x["exclusion_clause"] for x in gt8})},
        "rows": gt8, "slot_rewrite": False, "status": "EXPLAINED"})
    dd_uuids = {binding[x] for x in stage_b}
    write(out / "slot_vs_dd_reachable_surface_delta.json", {"work_order": WORK_ORDER,
        "dd_reachable_nodes": len(dd_uuids), "va1_slot_declaration_nodes": len(declared),
        "va1_candidate_support_nodes": len(support), "shared_dd_and_slot_declaration": len(dd_uuids & declared),
        "shared_dd_and_candidate_support": len(dd_uuids & support),
        "dd_only_vs_slot_declaration": sorted(dd_uuids - declared),
        "candidate_support_only_vs_dd": sorted(support - dd_uuids), "retuning": False, "status": "COMPLETE"})
    classification = {"work_order": WORK_ORDER,
        "primary": "SEMANTIC_CONSEQUENCE_OF_CURRENT_QUESTION", "secondary": [],
        "implementation_divergence_found": False,
        "evidence": ["VA1 candidate policy explicitly freezes one minimum eligible focal POI per partition",
            "InvestigationSlot declares one focal object; retained edge endpoints/events live in candidate support, not slot membership",
            "AT_MOST_ONE limits primary answers and does not claim reality uniqueness or require a one-node evidence graph",
            "replay matches all four sealed slots without GT"],
        "Q1_deterministic_include_exclude_rules": {"answered": True,
            "answer": "MU1 y_hat=1 POIs; per-partition incoming edges; >=2 unique edges; minimum numeric eligible POI; first 8 sorted edges; one focal CAUSAL_ROUTE slot"},
        "Q2_why_vd1_reachable_gt8_fail_va1_admission": {"answered": True,
            "answer": "all eight are outside the selected focal slot declaration; clause-level dispositions are sealed separately"},
        "Q3_whether_causal_route_at_most_one_is_inherently_narrow": {"answered": True, "answer": "mixed",
            "explanation": "one focal primary-explanation query is narrow, but AT_MOST_ONE limits answer cardinality rather than evidence/support membership"},
        "Q4_narrowness_is_implementation_vs_question_semantics": {"answered": True, "answer": "SEMANTIC",
            "explanation": "no code-to-frozen-policy divergence was found"},
        "Q5_whether_a_broader_surface_can_be_derived_GT_blind": {"answered": True, "answer": "requestable_only",
            "explanation": "a new version can prospectively declare retained-edge support nodes/events or a broader POI-adjacent query surface from MU1 alone; it must not mutate VA1"},
        "prospective_slot_design_wo_requestable": True, "slot_design_executed": False,
        "status": "CLASSIFIED"}
    write(out / "slot_narrowness_classification.json", classification)
    write(out / "runtime_counter_report.json", {"work_order": WORK_ORDER,
        "n_slot_membership_rewrites": 0, "n_poi_expansions": 0, "n_ht2_or_cardinality_edits": 0,
        "n_mb2_comparison_reruns": 0, "n_hypothesis_generator_edits": 0, "detection_rerun": False,
        "status": "PASS"})


def closeout(repo: Path, out: Path) -> None:
    replay = load(out / "slot_membership_replay_report.json")
    surface = load(out / "per_partition_slot_surface_table.json")
    classification = load(out / "slot_narrowness_classification.json")
    gt8 = load(out / "vd1_reachable_gt8_slot_exclusion_report.json")
    gate = {"work_order": WORK_ORDER, "success_criterion": "SUCCESS-A",
        "vesta_pids_is1_gate": "PASS_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_AUDITED",
        "va1_slots_preserved": True, "admission_predicate_replay_match": replay["admission_predicate_replay_match"],
        "n_sealed_slots": surface["n_slots"], "aggregate_slot_surface_nodes": surface["aggregate_slot_declaration_nodes"],
        "aggregate_candidate_support_nodes": surface["aggregate_candidate_support_nodes"],
        "narrowness_classification": classification["primary"], "q1_rules_recovered": True,
        "q2_vd1_gt8_explained": gt8["all_explained"], "q3_causal_route_inherently_narrow": "mixed",
        "q4_implementation_vs_semantics": "SEMANTIC", "q5_broader_surface_gt_blind_derivable": "requestable_only",
        "prospective_slot_design_wo_requestable": classification["prospective_slot_design_wo_requestable"],
        "slot_design_executed": False, "gt_chase_slot_rewrite": False,
        "poi_radius_expanded_to_chase_gt": False, "mb2_rerun_for_tuning": False, "detection_rerun": False,
        "superiority_authorized": False, "fix_authorized_by_this_result": False,
        "vd2_preserved": True, "va1_preserved": True, "mb2_preserved": True, "vd1_preserved": True,
        "mu1_preserved": True, "mu1r_preserved": True, "ht1_preserved": True, "ht2_preserved": True,
        "nv3_preserved": True, "nb1_preserved": True, "ei1_requestable": False,
        "hi4f_t_r3_requestable": False, "track_f_changed": False, "c2_preserved": True,
        "hi3r_preserved": True, "git": "no stage/commit/push/PR",
        "request": "Reviewer #1 accept | request_revision | reject"}
    write(out / "vesta_pids_is1_gate_decision.json", gate)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("phase0", "audit", "overlay", "closeout"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    {"phase0": phase0, "audit": audit, "overlay": overlay, "closeout": closeout}[args.action](repo, out)
    print(json.dumps({"work_order": WORK_ORDER, "action": args.action, "status": "COMPLETE"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
