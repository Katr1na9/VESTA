from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


WORK = "vesta-pids-va2r-qs1-exact-identity-natural-full-downstream-architecture-activation-qualification-after-qr1-v0.1"
RESULT = "VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1"
QTYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
MECHANISM = "VESTA_QS1_QUESTION_SURFACE_v0.1"
STACK_ID = "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
VISIBILITY_ID = "MU1_GT_BLIND_NATURAL_RECONSTRUCTION_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
QR1 = "09-experiments/results/VESTA_PIDS_QR1_PROSPECTIVE_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTRATION_EXTENSION_v0.1"
QS1 = "09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1"
HT1 = "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"

PINS: dict[str, tuple[str, str]] = {
    "VA2R_DESIGN": ("docs/superpowers/specs/2026-08-14-vesta-pids-va2r-exact-identity-ht2e-activation-design.md", "d5ba2a8f5de233c6a382c19d898b4e4de4754339035fa20aee450011dad7798c"),
    "QR1_GATE": ("09-experiments/governance/gate2-vesta-pids-qr1-prospective-provenance-aware-route-surface-question-type-registration-extension-v0.1.json", "79b196041fc3578c211ef05a4a5a2e76921e3ef1d302f607ac4aa2d4e23b779f"),
    "QR1_REVIEW": ("08-writing/vesta-pids-qr1-prospective-provenance-aware-route-surface-question-type-registration-extension-review-packet-v0.1-20260813.md", "70f94e4387944055a015ebce32a3c2e4be65ce79f3731246484c08781253dd19"),
    "QR1_REGISTRY": (f"{QR1}/qr1_investigation_question_type_registry.json", "e30bfc3b83ac2c57cef8e6abab5964d258753aab58d5285d38a268814ba4e4a8"),
    "QR1_RUNTIME": (f"{QR1}/qr1_question_registry_runtime_contract.json", "7e42d9ac6e6faa1e5245acab81b783fbdd0eb45209a5c498d1fd981472257803"),
    "VA2_GATE": ("09-experiments/governance/gate2-vesta-pids-va2-qs1-natural-full-downstream-architecture-activation-qualification-v0.1.json", "2f77c3a649613e4913f8c0f43baa55eaf8464bec7f0929abf8b0c6109e619f6b"),
    "QS1_GATE": (f"{QS1}/vesta_pids_qs1_gate_decision.json", "56dfef510131798670188f0fdd7e7c336e8f4680430b5f12f9df6d26518d16e7"),
    "QS1_CENSUS": (f"{QS1}/qs1_aggregate_surface_census.json", "3fa690b34ca5847cdb604bfc6db0dd223826780f71d0b92f775d743abc231241"),
    "HT2_GATE": ("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json", "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011"),
    "VA1_AUTHORITY": ("09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1/query_scoped_cardinality_authority.json", "3e703c0d60e3410ff1a2e5ccffa2671f5d0fd5c2278fc2b06079a69e78119498"),
    "MU1_GATE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1R_BINDING": ("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl", "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"),
    "IS1_GATE": ("09-experiments/results/VESTA_PIDS_IS1_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_MECHANISM_AUDIT_v0.1/vesta_pids_is1_gate_decision.json", "a118af73f44524d9294b7f1a58385d00783859281ba7976307c23c4e6ed26b4c"),
    "MB2_GATE": ("09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1/vesta_pids_mb2_gate_decision.json", "44f1354a021e574c0a54e884e29925c6d7494766c92dc1b93d0dbb55a731fe21"),
    "VD2_GATE": ("09-experiments/results/VESTA_PIDS_VD2_MB2_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTION_DIAGNOSIS_v0.1/vesta_pids_vd2_gate_decision.json", "df1954ee2419ce97ff43bb7a91043ad8701058cf07a7fab899fa5d098378a192"),
    "VD1_GATE": ("09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1/vesta_pids_vd1_gate_decision.json", "478b05689eeff1d07aecc4c0fac161b0155bc05936e8e86fdb348a2bf6b4da53"),
    "HT1_REGISTRY": (f"{HT1}/investigation_question_type_registry.json", "de0343cc8d1732cc4280fbae22af049cfc39bc30edb3a84a36b9e18c55fa3158"),
    "NB1_GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def package_hashes(path: Path) -> dict[str, str]:
    return {p.name: sha(p) for p in sorted(path.glob("*.py"))}


def phase0(repo: Path, out: Path) -> None:
    runtime_names = ("activation_run_a.json", "activation_run_b.json", "architecture_invocation_report.json")
    if any((out / name).exists() for name in runtime_names):
        raise SystemExit("RUNTIME_OUTPUT_EXISTS_BEFORE_PHASE0")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo / relative
        actual = sha(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatches = sum(row["status"] != "MATCH" for row in rows)
    write(out / "entry_pin_validation.json", {"work_order": WORK, "n_pins": len(rows), "n_mismatch": mismatches,
                                               "rows": rows, "status": "MATCH" if not mismatches else "MISMATCH"})
    if mismatches:
        raise SystemExit("BLOCKED_VA2R_ENTRY_PIN_MISMATCH")
    historical = {
        "vesta_pids_ht2": package_hashes(repo / "09-experiments/scripts/vesta_pids_ht2"),
        "vesta_pids_ht2e": package_hashes(repo / "09-experiments/scripts/vesta_pids_ht2e"),
    }
    docs = {
        "qr1_qs1_va2_preservation.json": {"work_order": WORK, "qr1_preserved": True, "qs1_preserved": True,
            "va2_preserved": True, "va1_preserved": True, "mb2_preserved": True, "historical_source_sha256": historical,
            "n_qs1_admission_rule_edits": 0, "n_declaration_surface_rewrites": 0, "n_qr1_registry_edits": 0, "status": "FROZEN"},
        "activation_plan.json": {"work_order": WORK, "design": "ISOLATED_VA2R_ADAPTER", "partitions": list(PARTITIONS),
            "candidate_source": "SEALED_QS1_PROVENANCE_RECORDS_ONLY", "activation_stack_id": STACK_ID,
            "resolution_policy": "min(first_step_timestamp, canonical_hypothesis_hash)",
            "projection_policy": "MU1R_LOAD_AFTER_ALL_RESOLUTIONS_ONLY", "historical_ht2_activation": False,
            "stages": ["EvidenceGraph", "InvestigationSlot", "TraceHypothesis", "pairwise", "NaturalCompetitionSet", "uncertainty resolution", "final projection"],
            "status": "FROZEN_BEFORE_RUNTIME"},
        "anti_laundering_anti_gt_fence.json": {"work_order": WORK, "exact_question_type": QTYPE,
            "forbidden_aliases": ["CAUSAL_ROUTE", "OTHER_DECLARED"], "gt_reads": 0, "fate_reads": 0,
            "score_tuning_reads": 0, "poi_expansion": False, "status": "FROZEN"},
        "no_mb3_attestation.json": {"work_order": WORK, "paired_evaluator_executed": False, "mb3_executed": False,
            "orthrus_comparison_executed": False, "nb1_join_executed": False, "status": "FROZEN"},
        "outcome_blind_attestation.json": {"work_order": WORK, "results_observed_before_freeze": False,
            "surface_and_stack_selected_from_accepted_qs1_qr1_only": True, "gt_visible": False,
            "evaluator_visible": False, "score_visible": False, "status": "PASS"},
    }
    for name, value in docs.items():
        write(out / name, value)
    write(out / "phase0_freeze_manifest.json", {"work_order": WORK,
        "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"),
        "documents": [{"path": name, "sha256": sha(out / name)} for name in sorted(docs)],
        "runtime_outputs_present_at_freeze": False, "status": "FROZEN_PASS"})


def _authority(repo: Path) -> dict[str, Any]:
    return load(repo / PINS["VA1_AUTHORITY"][0])


def _raw_slot(row: dict[str, Any], authority: dict[str, Any]) -> dict[str, Any]:
    timestamps = [record["timestamp_nanos"] for record in row["provenance_records"]]
    return {
        "investigation_slot_id": row["slot_id"], "question_type": QTYPE,
        "scope_id": f"MU1-QS1:{row['partition']}:POI:{row['focal_index_id']}",
        "evidence_graph_id": f"QS1:{row['slot_sha256']}",
        "focal_object": {"focal_object_type": "ENTITY", "focal_object_id": str(row["focal_index_id"])},
        "time_scope": {"start_timestamp": min(timestamps), "end_timestamp": max(timestamps), "timezone_or_clock_basis": "CDM_NANOSECONDS"},
        "boundary_scope": {"host_boundary": "CADETS_E3_CAPTURE", "process_boundary": "MU1_DECLARED_GRAPH",
            "dataset_partition": row["partition"], "provenance_window_id": "MU1_333_WINDOW_MANIFEST"},
        "answer_role": "PRIMARY_EXPLANATION", "required_answer_signature_fields": ["question_specific_semantic_answer"],
        "answer_cardinality": "AT_MOST_ONE",
        "cardinality_basis": {"authority_type": authority["authority_type"],
            "authority_reference": "va1://phase0/query_scoped_cardinality_authority",
            "authority_hash": authority["authority_hash"], "scope_of_authority": authority["scope_of_authority"],
            "cardinality_statement": authority["cardinality_statement"], "result_blind": True, "ground_truth_independent": True},
        "visibility_contract_id": VISIBILITY_ID, "canonicalization_version": "ht1.slot.v0.1",
        "detector_seed_ref": row["detector_seed_ref"],
    }


def _compile_partition(row: dict[str, Any], authority: dict[str, Any], registry: dict[str, Any], ht2e: Any, exact_entrypoint: Any) -> dict[str, Any]:
    raw_slot = _raw_slot(row, authority)
    visibility = {"visibility_contract_id": VISIBILITY_ID, "ground_truth_visible": False, "evaluator_output_visible": False}
    slot = exact_entrypoint(raw_slot, declared_mechanism_question_type=QTYPE, question_registry=registry,
                            visibility_contract=visibility, authority_registry={})
    if slot["slot_status"] != "VALID_SLOT" or not slot["cardinality_authority_valid"]:
        raise SystemExit("BLOCKED_VA2R_EXACT_SLOT_INVALID")
    records = row["provenance_records"]
    graph_id = raw_slot["evidence_graph_id"]
    evidence_index = {
        "evidence_graph_id": graph_id,
        "node_ids": sorted({str(value) for record in records for value in (record["source_index_id"], record["focal_index_id"])}),
        "edge_ids": [], "event_ids": sorted({record["event_uuid"] for record in records}), "identity_alias_map": {},
        "timestamp_records": {record["event_uuid"]: record["timestamp_nanos"] for record in records},
        "edge_event_types": {record["event_uuid"]: record["event_type"] for record in records},
        "host_process_file_identity_records": {}, "visibility_contract_id": VISIBILITY_ID,
        "manifest_hash": hashlib.sha256(canonical(records)).hexdigest(), "synthetic_or_contract_only": True,
    }
    raw_hypotheses, hypotheses = [], []
    for index, record in enumerate(records, start=1):
        source, focal = str(record["source_index_id"]), str(record["focal_index_id"])
        witness = f"QS1-WITNESS-{record['event_uuid']}"
        raw = {
            "hypothesis_id": f"{row['slot_id']}-H{index:02d}", "investigation_slot_id": row["slot_id"],
            "question_type": QTYPE, "generator_system_id": "VESTA-VA2R-QS1-HT2E-NATURAL-ADAPTER",
            "generator_version": "v0.1", "evidence_graph_id": graph_id,
            "selected_subgraph_ref": f"qs1://{row['partition']}/{record['graph_sha256']}/{record['event_uuid']}",
            "focal_claim": {"focal_object_type": "ENTITY", "focal_object_id": focal, "claim_role": "EXPLAINS"},
            "answer_signature": {"question_specific_semantic_answer": {"route_node_ids": [source, focal],
                "event_uuid": record["event_uuid"], "event_type": record["event_type"], "direction": "FORWARD"}},
            "trace_scope": {"start_timestamp": record["timestamp_nanos"], "end_timestamp": record["timestamp_nanos"],
                "host_boundary": "CADETS_E3_CAPTURE", "process_boundary": "MU1_DECLARED_GRAPH", "provenance_boundary": row["partition"]},
            "entry_claims": [{"role": "ENTRY", "identity": source}],
            "ordered_trace_steps": [{"step_index": 0, "step_role": "COMMUNICATION", "subject_id": source,
                "event_or_edge_id": record["event_uuid"], "object_id": focal, "timestamp_or_interval": record["timestamp_nanos"],
                "edge_or_event_type": record["event_type"], "support_witness_refs": [witness], "lineage_status": "RESOLVED"}],
            "impact_claims": [{"role": "IMPACT", "identity": focal}],
            "support_witnesses": [{"witness_id": witness, "evidence_graph_id": graph_id, "ground_truth": False,
                "source_graph_sha256": record["graph_sha256"]}], "assumptions": [],
            "visibility_provenance": {"reconstruction_input_manifest_hash": evidence_index["manifest_hash"],
                "visibility_contract_id": VISIBILITY_ID, "ground_truth_visible": False, "evaluator_output_visible": False},
            "identity_lineage": {"node_ids": [source, focal], "edge_ids": [], "event_ids": [record["event_uuid"]],
                "source_identity_mapping": "SEALED_QS1_INDEX_ID_DIRECT", "recomputable": True},
            "completeness_checklist": {"all_required_fields": True, "continuity": True, "lineage": True, "visibility": True},
            "track_n_private_state_imported": False,
        }
        raw_hypotheses.append(raw)
        hypotheses.append(ht2e.compile_trace_hypothesis(raw, compiled_slot=slot, evidence_index=evidence_index,
            question_registry=registry, visibility_contract=visibility))
    if not all(hypothesis["completeness_status"] == "COMPLETE" for hypothesis in hypotheses):
        raise SystemExit("BLOCKED_VA2R_INCOMPLETE_HYPOTHESIS")
    slot_registry = {slot["investigation_slot_id"]: slot, slot["slot_key"]: slot}
    relations = [ht2e.classify_hypothesis_pair(hypotheses[i], hypotheses[j], compiled_slot_registry=slot_registry)
                 for i in range(len(hypotheses)) for j in range(i + 1, len(hypotheses))]
    competition = ht2e.build_natural_competition_sets(hypotheses, relations, compiled_slot_registry=slot_registry)
    if len(competition["formed_sets"]) != 1:
        raise SystemExit("BLOCKED_VA2R_NO_FORMED_COMPETITION")
    member_ids = set(competition["formed_sets"][0]["member_hypothesis_ids"])
    members = [hypothesis for hypothesis in hypotheses if hypothesis["hypothesis_id"] in member_ids]
    resolved = min(members, key=lambda hypothesis: (hypothesis["ordered_trace_steps"][0]["timestamp_or_interval"], hypothesis["canonical_hypothesis_hash"]))
    return {"partition": row["partition"], "question_type": QTYPE, "mechanism_version_id": MECHANISM,
        "raw_slot": raw_slot, "compiled_slot": slot, "evidence_index": evidence_index,
        "raw_hypotheses": raw_hypotheses, "hypotheses": hypotheses, "relations": relations,
        "competition_sets": competition["competition_sets"], "resolved_hypothesis_id": resolved["hypothesis_id"],
        "resolved_hypothesis": resolved, "status": "FORMED_AND_RESOLVED"}


def _load_binding(path: Path) -> dict[int, str]:
    if sha(path) != PINS["MU1R_BINDING"][1]:
        raise SystemExit("MU1R_BINDING_SHA_MISMATCH")
    result: dict[int, str] = {}
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"index_id", "canonical_entity_uuid"}:
                raise SystemExit("MU1R_BINDING_SCHEMA_VIOLATION")
            result[int(row["index_id"])] = str(row["canonical_entity_uuid"])
    return result


def activate(repo: Path, out: Path, target_name: str) -> None:
    if load(out / "phase0_freeze_manifest.json")["status"] != "FROZEN_PASS":
        raise SystemExit("PHASE0_NOT_FROZEN_PASS")
    sys.path.insert(0, str(repo / "09-experiments/scripts"))
    import vesta_pids_ht2 as historical_ht2
    import vesta_pids_ht2e as ht2e
    from vesta_pids_ht2.constants import HT2_STACK_ID as historical_stack_id
    from vesta_pids_ht2e.constants import HT2_IMPLEMENTATION_VERSION, HT2_STACK_ID
    from vesta_pids_qr1_entrypoint import compile_exact_qr1_slot
    if HT2_STACK_ID != STACK_ID or HT2_IMPLEMENTATION_VERSION != "vesta.pids.ht2e.v0.1":
        raise SystemExit("BLOCKED_HT2E_NOT_INVOKED")
    registry = load(repo / f"{QR1}/qr1_investigation_question_type_registry.json")
    table = load(repo / f"{QS1}/qs1_per_partition_slot_surface_table.json")
    census = load(repo / f"{QS1}/qs1_aggregate_surface_census.json")
    rows = table["rows"]
    declaration_nodes = sorted({node for row in rows for node in row["declaration_node_uuids"]})
    declaration_events = sorted({event for row in rows for event in row["declaration_event_uuids"]})
    surface_ok = (table["mechanism_version_id"] == MECHANISM and table["question_type"] == QTYPE
        and [row["partition"] for row in rows] == list(PARTITIONS)
        and declaration_nodes == census["declaration_node_uuids"] and declaration_events == census["declaration_event_uuids"]
        and len(declaration_nodes) == 6 and len(declaration_events) == 12)
    if not surface_ok:
        raise SystemExit("BLOCKED_QS1_SURFACE_NOT_PRESERVED")
    authority = _authority(repo)
    partitions = {row["partition"]: _compile_partition(row, authority, registry, ht2e, compile_exact_qr1_slot) for row in rows}
    historical_rows = []
    old_registry = load(repo / f"{HT1}/investigation_question_type_registry.json")
    visibility = {"visibility_contract_id": VISIBILITY_ID, "ground_truth_visible": False, "evaluator_output_visible": False}
    for row in rows:
        raw = _raw_slot(row, authority)
        compiled = historical_ht2.compile_investigation_slot(raw, question_registry=old_registry,
            visibility_contract=visibility, authority_registry={})
        historical_rows.append({"partition": row["partition"], "slot_status": compiled["slot_status"],
            "diagnostic_codes": [diagnostic["diagnostic_code"] for diagnostic in compiled["diagnostics"]]})
    if not all(row["slot_status"] == "INVALID_SLOT" and row["diagnostic_codes"] == ["UNREGISTERED_QUESTION_TYPE"] for row in historical_rows):
        raise SystemExit("BLOCKED_HISTORICAL_CONTRAST_UNEXPECTED")
    resolved = [partition["resolved_hypothesis"] for partition in partitions.values()]
    binding = _load_binding(repo / PINS["MU1R_BINDING"][0])
    projected = {}
    sealed_by_partition = {row["partition"]: row for row in rows}
    for hypothesis in resolved:
        partition = hypothesis["trace_scope"]["provenance_boundary"]
        step = hypothesis["ordered_trace_steps"][0]
        source_uuid, focal_uuid = binding[int(step["subject_id"])], binding[int(step["object_id"])]
        sealed = sealed_by_partition[partition]
        if source_uuid not in sealed["declaration_node_uuids"] or focal_uuid != sealed["focal_canonical_entity_uuid"]:
            raise SystemExit("BLOCKED_MU1R_PROJECTION_NOT_IN_SEALED_QS1")
        projected[partition] = {"partition": partition, "question_type": QTYPE,
            "source_canonical_entity_uuid": source_uuid, "focal_canonical_entity_uuid": focal_uuid,
            "canonical_event_uuid": step["event_or_edge_id"], "resolved_hypothesis_id": hypothesis["hypothesis_id"],
            "projection_stage": "POST_HT2E_RESOLUTION"}
    all_objects = [p["compiled_slot"] for p in partitions.values()] + [h for p in partitions.values() for h in p["hypotheses"]] + [c for p in partitions.values() for c in p["competition_sets"]] + list(projected.values())
    identity_ok = all(obj.get("question_type") == QTYPE for obj in all_objects)
    if not identity_ok:
        raise SystemExit("BLOCKED_IDENTITY_LAUNDERING")
    participation = {"n_slots": len(partitions), "n_trace_hypotheses": sum(len(p["hypotheses"]) for p in partitions.values()),
        "n_pairwise": sum(len(p["relations"]) for p in partitions.values()),
        "n_competition_sets": sum(len(p["competition_sets"]) for p in partitions.values()),
        "n_resolutions": len(resolved), "n_final_outputs": len(projected)}
    result = {"work_order": WORK, "question_type": QTYPE, "mechanism_version_id": MECHANISM,
        "activation_stack_id": HT2_STACK_ID, "activation_implementation_version": HT2_IMPLEMENTATION_VERSION,
        "historical_stack_id": historical_stack_id, "historical_ht2_v01_activation": False,
        "qr1_registry_sha256": sha(repo / f"{QR1}/qr1_investigation_question_type_registry.json"),
        "qs1_surface": {"declaration_nodes": 6, "declaration_events": 12,
            "declaration_node_uuids": declaration_nodes, "declaration_event_uuids": declaration_events, "status": "MATCH"},
        "partitions": partitions, "historical_rejection_contrast": historical_rows,
        "projected_outputs": projected, "participation": participation,
        "invocation": {"qs1_mechanism_actually_invoked": True, "ht2e_actually_invoked": True,
            "historical_ht2_v01_activation": False, "evidencegraph_invoked": True, "investigationslot_invoked": True,
            "tracehypothesis_invoked": True, "pairwise_invoked": True, "competition_invoked": True,
            "resolution_invoked": True, "final_projection_invoked": True,
            "exact_identity_preserved_through_path": identity_ok, "natural_path_direct_dependency_only": False},
        "fences": {"identity_laundering": False, "causal_route_fallback": False, "other_declared_mapping": False,
            "reasoning_gt_reads": 0, "fate_reads": 0, "score_tuning_reads": 0, "mu1r_loaded_after_all_resolutions": True,
            "paired_evaluator_executed": False, "mb3_executed": False, "orthrus_comparison_executed": False,
            "poi_expansions": 0, "detection_rerun": False, "qs1_rules_edited": False, "qr1_rules_edited": False,
            "at_most_one_rewritten": False}}
    result["activation_sha256"] = hashlib.sha256(canonical(result)).hexdigest()
    write(out / target_name, result)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("phase0", "activate"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--target", default="activation_run_a.json")
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT).resolve()
    if args.action == "phase0":
        phase0(repo, out)
    else:
        activate(repo, out, args.target)
    print(json.dumps({"action": args.action, "status": "COMPLETE", "work_order": WORK}, sort_keys=True))


if __name__ == "__main__":
    main()
