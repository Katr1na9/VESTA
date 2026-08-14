from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK = "vesta-pids-as1-prospective-tracehypothesis-answer-and-projection-semantics-design-freeze-v0.1"
MECHANISM = "VESTA_AS1_ANSWER_SEMANTICS_v0.1"
QUESTION_TYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
ANSWER_TYPE = "TypedMultiNodeReconstructionExplanation"
SELECTED_FAMILY = "FAMILY_TYPED_MULTI_NODE_RECONSTRUCTION_EXPLANATION"
VISIBILITY_CONTRACT = "MU1_GT_BLIND_NATURAL_RECONSTRUCTION_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
EXPECTED_RELATIONS = {"graph_6": 2, "graph_11": 3, "graph_12": 4, "graph_13": 3}
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_AS1_PROSPECTIVE_TRACEHYPOTHESIS_ANSWER_AND_PROJECTION_SEMANTICS_DESIGN_FREEZE_v0.1")
QS1_REL = Path("09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1")
VA2R_REL = Path("09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1")

PHASE0_FILES = (
    "anti_gt_label_fence.json",
    "design_motivation_register.json",
    "design_space_plan.json",
    "outcome_blind_attestation.json",
    "vd3_qs1_va2r_preservation.json",
)

CORE_ARTIFACTS = (
    "candidate_family_specs.json",
    "selection_rubric.json",
    "selected_family_decision.json",
    "candidate_selection_audit.json",
    "as1_answer_semantics_charter.json",
    "as1_answer_membership_predicate_spec.json",
    "as1_final_projection_abi.json",
    "as1_cardinality_authority.json",
    "as1_mechanism_version_id.txt",
    "as1_answer_objects.jsonl",
    "as1_final_projection_outputs.json",
    "as1_per_partition_answer_space_table.json",
    "as1_aggregate_answer_space_census.json",
    "as1_vs_va2r_answer_space_delta.json",
    "gt_characterization_status.json",
)


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha_bytes(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) + b"\n" for row in rows))


def validate_phase0(phase0_root: Path) -> None:
    manifest = load_json(phase0_root / "phase0_freeze_manifest.json")
    if manifest.get("phase0_status") != "FROZEN_PASS":
        raise SystemExit("BLOCKED_AS1_PHASE0_NOT_FROZEN_PASS")
    if manifest.get("answer_materialization_started_at_freeze") is not False:
        raise SystemExit("BLOCKED_AS1_PHASE0_LATE")
    rows = {row["path"]: row for row in manifest["core_phase0_artifacts"]}
    if set(rows) != set(PHASE0_FILES):
        raise SystemExit("BLOCKED_AS1_PHASE0_FILE_SET")
    for name in PHASE0_FILES:
        path = phase0_root / name
        if not path.is_file() or sha_file(path) != rows[name]["sha256"]:
            raise SystemExit(f"BLOCKED_AS1_PHASE0_SHA:{name}")
    pins = load_json(phase0_root / "entry_pin_validation.json")
    if pins.get("status") != "MATCH" or pins.get("n_direct_mismatch") != 0:
        raise SystemExit("BLOCKED_AS1_ENTRY_PINS")
    if pins.get("transitive", {}).get("status") != "MATCH":
        raise SystemExit("BLOCKED_AS1_TRANSITIVE_PINS")


def family_artifacts() -> dict[str, Any]:
    families = [
        {
            "answer_object_type": "SourcePlusFocalRouteEndpoints",
            "cardinality_interaction": "HISTORICAL_AT_MOST_ONE_REFERENCE_ONLY",
            "family_id": "FAMILY_VA2R_SOURCE_PLUS_FOCAL_ROUTE_ENDPOINTS",
            "membership_predicate": "one resolved VA2R route event represented by its source and focal endpoint identities",
            "non_goals": ["new AS1 mechanism", "broader reconstruction answer", "historical rewrite"],
            "projection_abi": "source UUID, focal UUID, selected event reference",
            "reconstruction_answer_statement": "one selected source-to-focal route endpoint pair answers the slot",
            "relation_to_declaration_surface": "EQUAL_NODE_SET_NARROW_ENDPOINT_ANSWER",
            "role": "HISTORICAL_BASELINE_ONLY",
        },
        {
            "answer_object_type": "RouteInternalProvenanceParticipants",
            "cardinality_interaction": "KEEP_AT_MOST_ONE",
            "family_id": "FAMILY_ROUTE_INTERNAL_PROVENANCE_PARTICIPANTS",
            "membership_predicate": "typed participants of one selected sealed QS1 event",
            "non_goals": ["node dump", "GT chase", "multi-event reconstruction"],
            "projection_abi": "typed source/focal participant roles plus one event relation",
            "reconstruction_answer_statement": "the participants of one route event explain the focal request",
            "relation_to_declaration_surface": "NO_MEDIATOR_AND_SEMANTICALLY_EQUIVALENT_TO_EXISTING_SINGLE_EVENT_ANSWER",
            "role": "PROSPECTIVE_REJECTED",
        },
        {
            "answer_object_type": ANSWER_TYPE,
            "cardinality_interaction": "KEEP_AT_MOST_ONE_PRIMARY_BUNDLED_EXPLANATION",
            "family_id": SELECTED_FAMILY,
            "membership_predicate": "all and only sealed QS1 provenance records satisfying exact event/entity/scope/lineage checks",
            "non_goals": ["residual node dump", "reality uniqueness", "GT coverage optimization", "competition rewrite"],
            "projection_abi": "full participants, ordered answer-bearing relations, scope, lineage, and canonical answer hash",
            "reconstruction_answer_statement": "one typed ordered reconstruction explanation binds every eligible provenance relation in the slot",
            "relation_to_declaration_surface": "STRICT_TYPED_ANSWER_ATOM_EXTENSION_WITH_SAME_SIX_UNIQUE_ENTITY_UUIDS",
            "role": "PROSPECTIVE_SELECTED",
        },
    ]
    rubric = {
        "criteria": [
            {"criterion_id": "S1", "statement": "explicit reconstruction meaning; not residual aggregation"},
            {"criterion_id": "S2", "statement": "deterministic from sealed QS1 evidence only"},
            {"criterion_id": "S3", "statement": "strictly broader emit-able typed answer space than VA2R endpoints"},
            {"criterion_id": "S4", "statement": "partition, seed, event, time, graph, and visibility provenance retained"},
            {"criterion_id": "S5", "statement": "no competition rewrite required"},
            {"criterion_id": "S6", "statement": "dual-generation replayable with explicit full-payload projection ABI"},
        ],
        "frozen_before_gt_characterization": True,
        "frozen_before_materialization": True,
        "gt_or_fate_features": [],
        "status": "FROZEN_GT_BLIND",
        "work_order": WORK,
    }
    score_rows = [
        {"family_id": families[0]["family_id"], "results": {"S1": "PASS_NARROW", "S2": "PASS", "S3": "FAIL_BASELINE", "S4": "PASS", "S5": "PASS", "S6": "PASS"}, "selected": False},
        {"family_id": families[1]["family_id"], "results": {"S1": "PASS_WEAK", "S2": "PASS", "S3": "FAIL_REENCODING_ONLY", "S4": "PASS", "S5": "PASS", "S6": "PASS"}, "selected": False},
        {"family_id": families[2]["family_id"], "results": {"S1": "PASS", "S2": "PASS", "S3": "PASS", "S4": "PASS", "S5": "PASS", "S6": "PASS"}, "selected": True},
    ]
    return {
        "candidate_family_specs.json": {"families": families, "gt_features": [], "n_candidate_families": 3, "status": "FROZEN_GT_BLIND", "work_order": WORK},
        "selection_rubric.json": rubric,
        "selected_family_decision.json": {"decision_basis": "S1-S6_RUBRIC_ONLY", "fate_table_used": False, "gt_read": False, "mb3_scores_used": False, "mechanism_version_id": MECHANISM, "selected_family": SELECTED_FAMILY, "status": "SELECTED_GT_BLIND", "work_order": WORK},
        "candidate_selection_audit.json": {"n_families": 3, "rows": score_rows, "selected_family": SELECTED_FAMILY, "selection_before_gt_characterization": True, "status": "PASS", "work_order": WORK},
    }


def validate_row(row: dict[str, Any]) -> list[dict[str, Any]]:
    required_row = {
        "answer_cardinality", "declaration_event_uuids", "declaration_node_uuids", "detector_seed_ref",
        "focal_canonical_entity_uuid", "focal_index_id", "gt_read", "mechanism_version_id", "partition",
        "provenance_records", "question_type", "selected_family", "slot_id", "slot_sha256",
        "support_event_uuids", "support_node_uuids",
    }
    if set(row) != required_row:
        raise SystemExit(f"BLOCKED_AS1_QS1_ROW_SCHEMA:{row.get('partition')}")
    if row["partition"] not in PARTITIONS or row["question_type"] != QUESTION_TYPE:
        raise SystemExit("BLOCKED_AS1_SCOPE_OR_QUESTION")
    if row["mechanism_version_id"] != "VESTA_QS1_QUESTION_SURFACE_v0.1" or row["gt_read"] is not False:
        raise SystemExit("BLOCKED_AS1_QS1_IDENTITY_OR_GT_FENCE")
    if row["answer_cardinality"] != "AT_MOST_ONE":
        raise SystemExit("BLOCKED_AS1_CARDINALITY_DRIFT")
    declaration_events = set(row["declaration_event_uuids"])
    support_events = set(row["support_event_uuids"])
    declaration_nodes = set(row["declaration_node_uuids"])
    support_nodes = set(row["support_node_uuids"])
    if declaration_events != support_events or declaration_nodes != support_nodes:
        raise SystemExit("BLOCKED_AS1_DECLARATION_SUPPORT_MISMATCH")
    records = row["provenance_records"]
    if {record["event_uuid"] for record in records} != declaration_events:
        raise SystemExit("BLOCKED_AS1_EVENT_MEMBERSHIP_MISMATCH")
    if len(records) != EXPECTED_RELATIONS[row["partition"]]:
        raise SystemExit("BLOCKED_AS1_RELATION_COUNT_MISMATCH")
    required_record = {
        "event_type", "event_uuid", "focal_canonical_entity_uuid", "focal_index_id", "graph_sha256",
        "source_canonical_entity_uuid", "source_index_id", "time_window", "timestamp_nanos",
    }
    for record in records:
        if set(record) != required_record:
            raise SystemExit("BLOCKED_AS1_PROVENANCE_RECORD_SCHEMA")
        if record["event_uuid"] not in declaration_events:
            raise SystemExit("BLOCKED_AS1_EVENT_OUTSIDE_SCOPE")
        if record["focal_canonical_entity_uuid"] != row["focal_canonical_entity_uuid"]:
            raise SystemExit("BLOCKED_AS1_FOCAL_MISMATCH")
        if record["source_canonical_entity_uuid"] not in declaration_nodes:
            raise SystemExit("BLOCKED_AS1_SOURCE_OUTSIDE_SCOPE")
        if record["focal_canonical_entity_uuid"] not in declaration_nodes:
            raise SystemExit("BLOCKED_AS1_FOCAL_OUTSIDE_SCOPE")
        if record["focal_index_id"] != row["focal_index_id"]:
            raise SystemExit("BLOCKED_AS1_FOCAL_INDEX_MISMATCH")
        if not isinstance(record["timestamp_nanos"], int) or not isinstance(record["time_window"], int):
            raise SystemExit("BLOCKED_AS1_TIME_SCHEMA")
    return sorted(records, key=lambda record: (record["timestamp_nanos"], record["event_uuid"], record["graph_sha256"]))


def build_answer(row: dict[str, Any]) -> dict[str, Any]:
    records = validate_row(row)
    source = records[0]
    participants = [
        {"canonical_entity_uuid": source["source_canonical_entity_uuid"], "index_id": str(source["source_index_id"]), "roles": ["ENTRY", "PROVENANCE_SOURCE"]},
        {"canonical_entity_uuid": row["focal_canonical_entity_uuid"], "index_id": str(row["focal_index_id"]), "roles": ["IMPACT", "RECONSTRUCTION_TARGET"]},
    ]
    participants.sort(key=lambda participant: (participant["canonical_entity_uuid"], participant["index_id"]))
    relations = []
    for index, record in enumerate(records):
        relations.append({
            "direction": "FORWARD",
            "event_type": record["event_type"],
            "event_uuid": record["event_uuid"],
            "graph_sha256": record["graph_sha256"],
            "object_canonical_entity_uuid": record["focal_canonical_entity_uuid"],
            "object_index_id": str(record["focal_index_id"]),
            "relation_index": index,
            "semantic_role": "PROVENANCE_RELATION",
            "subject_canonical_entity_uuid": record["source_canonical_entity_uuid"],
            "subject_index_id": str(record["source_index_id"]),
            "time_window": record["time_window"],
            "timestamp_nanos": record["timestamp_nanos"],
            "witness_ref": f"QS1-WITNESS-{record['event_uuid']}",
        })
    answer = {
        "answer_cardinality": "AT_MOST_ONE",
        "answer_object_type": ANSWER_TYPE,
        "mechanism_version_id": MECHANISM,
        "ordered_relations": relations,
        "participants": participants,
        "partition": row["partition"],
        "projection_stage": "AS1_DESIGN_MATERIALIZATION",
        "question_type": QUESTION_TYPE,
        "scope_and_lineage": {
            "detector_seed_ref": row["detector_seed_ref"],
            "ground_truth_visible": False,
            "qs1_mechanism_version_id": row["mechanism_version_id"],
            "qs1_slot_sha256": row["slot_sha256"],
            "source_identity_mapping": "SEALED_QS1_INDEX_ID_DIRECT",
            "visibility_contract_id": VISIBILITY_CONTRACT,
        },
        "slot_id": row["slot_id"],
    }
    answer["canonical_answer_sha256"] = sha_bytes(answer)
    return answer


def atom_key(atom: dict[str, Any]) -> str:
    return canonical_bytes(atom).decode("utf-8")


def build_atoms(answers: list[dict[str, Any]], va2r: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    projected = va2r.get("projected_outputs", {})
    if set(projected) != set(PARTITIONS):
        raise SystemExit("BLOCKED_AS1_VA2R_PROJECTION_SCOPE")
    baseline = []
    for partition in PARTITIONS:
        row = projected[partition]
        if row.get("question_type") != QUESTION_TYPE:
            raise SystemExit("BLOCKED_AS1_VA2R_QUESTION_IDENTITY")
        baseline.extend([
            {"atom_type": "ENTITY_ROLE", "canonical_entity_uuid": row["source_canonical_entity_uuid"], "partition": partition, "semantic_role": "PROVENANCE_SOURCE"},
            {"atom_type": "ENTITY_ROLE", "canonical_entity_uuid": row["focal_canonical_entity_uuid"], "partition": partition, "semantic_role": "RECONSTRUCTION_TARGET"},
        ])
    relation_atoms = []
    for answer in answers:
        for relation in answer["ordered_relations"]:
            relation_atoms.append({
                "atom_type": "PROVENANCE_RELATION",
                "direction": relation["direction"],
                "event_type": relation["event_type"],
                "event_uuid": relation["event_uuid"],
                "object_canonical_entity_uuid": relation["object_canonical_entity_uuid"],
                "partition": answer["partition"],
                "semantic_role": relation["semantic_role"],
                "subject_canonical_entity_uuid": relation["subject_canonical_entity_uuid"],
            })
    baseline = sorted(baseline, key=atom_key)
    as1 = sorted(baseline + relation_atoms, key=atom_key)
    baseline_keys, as1_keys = {atom_key(atom) for atom in baseline}, {atom_key(atom) for atom in as1}
    if not baseline_keys < as1_keys:
        raise SystemExit("BLOCKED_NOT_BROADER_THAN_VA2R_ENDPOINTS")
    return baseline, as1


def semantic_contract_artifacts() -> dict[str, Any]:
    return {
        "as1_answer_semantics_charter.json": {
            "answer_object_type": ANSWER_TYPE,
            "gt_blind": True,
            "mechanism_version_id": MECHANISM,
            "question_type": QUESTION_TYPE,
            "reconstruction_answer_statement": "one typed ordered explanation binds every eligible sealed QS1 provenance relation for one partition-scoped focal request",
            "reality_uniqueness_claimed": False,
            "selected_family": SELECTED_FAMILY,
            "status": "FROZEN_PROSPECTIVE",
            "work_order": WORK,
        },
        "as1_answer_membership_predicate_spec.json": {
            "canonical_relation_order": ["timestamp_nanos", "event_uuid", "graph_sha256"],
            "eligible_input": "sealed QS1 provenance_records only",
            "expected_relation_counts": EXPECTED_RELATIONS,
            "fail_closed_on": ["schema mismatch", "event membership mismatch", "entity mismatch", "scope mismatch", "lineage mismatch", "count mismatch"],
            "forbidden_inputs": ["GT", "VD3 GT overlay", "IS1 fate", "MB3 scores", "evaluator", "expanded graph query"],
            "membership": "event in declaration and support; source/focal in declaration and support; exact row identity and scope",
            "status": "FROZEN_GT_BLIND",
            "work_order": WORK,
        },
        "as1_final_projection_abi.json": {
            "answer_object_type": ANSWER_TYPE,
            "digest_only_allowed": False,
            "endpoint_only_allowed": False,
            "projection_stage": "AS1_DESIGN_MATERIALIZATION",
            "required_fields": ["mechanism_version_id", "question_type", "partition", "slot_id", "answer_object_type", "participants", "ordered_relations", "scope_and_lineage", "canonical_answer_sha256"],
            "semantic_payload_required": True,
            "status": "FROZEN_PROSPECTIVE",
            "work_order": WORK,
        },
        "as1_cardinality_authority.json": {
            "at_most_one_rewrite_justified": "na",
            "at_most_one_rewritten": False,
            "cardinality": "AT_MOST_ONE",
            "ground_truth_independent": True,
            "meaning": "zero or one primary bundled reconstruction explanation per frozen slot; multiple events or real paths are not denied",
            "scope": "AS1_PARTITION_SCOPED_PRIMARY_EXPLANATION_ONLY",
            "status": "UNCHANGED",
            "work_order": WORK,
        },
    }


def generate(repo: Path, out: Path, phase0_root: Path) -> None:
    validate_phase0(phase0_root)
    table = load_json(repo / QS1_REL / "qs1_per_partition_slot_surface_table.json")
    census = load_json(repo / QS1_REL / "qs1_aggregate_surface_census.json")
    va2r = load_json(repo / VA2R_REL / "activation_run_a.json")
    if table.get("gt_read") is not False or table.get("question_type") != QUESTION_TYPE:
        raise SystemExit("BLOCKED_AS1_QS1_TOP_LEVEL_FENCE")
    rows_by_partition = {row["partition"]: row for row in table["rows"]}
    if set(rows_by_partition) != set(PARTITIONS):
        raise SystemExit("BLOCKED_AS1_PARTITION_SET")
    answers = [build_answer(rows_by_partition[partition]) for partition in PARTITIONS]
    baseline_atoms, as1_atoms = build_atoms(answers, va2r)
    unique_nodes = sorted({participant["canonical_entity_uuid"] for answer in answers for participant in answer["participants"]})
    unique_events = sorted({relation["event_uuid"] for answer in answers for relation in answer["ordered_relations"]})
    if unique_nodes != census["declaration_node_uuids"] or unique_events != census["declaration_event_uuids"]:
        raise SystemExit("BLOCKED_AS1_QS1_CENSUS_MISMATCH")

    artifacts = {}
    artifacts.update(family_artifacts())
    artifacts.update(semantic_contract_artifacts())
    per_partition_rows = [{
        "answer_cardinality": answer["answer_cardinality"],
        "answer_object_type": answer["answer_object_type"],
        "canonical_answer_sha256": answer["canonical_answer_sha256"],
        "n_answer_nodes": len(answer["participants"]),
        "n_answer_relations": len(answer["ordered_relations"]),
        "partition": answer["partition"],
        "relation_event_uuids": [relation["event_uuid"] for relation in answer["ordered_relations"]],
        "slot_id": answer["slot_id"],
        "status": "MATERIALIZED",
    } for answer in answers]
    artifacts["as1_final_projection_outputs.json"] = {"outputs": {answer["partition"]: answer for answer in answers}, "projection_count": 4, "status": "MATERIALIZED", "work_order": WORK}
    artifacts["as1_per_partition_answer_space_table.json"] = {"gt_read": False, "mechanism_version_id": MECHANISM, "n_partitions": 4, "rows": per_partition_rows, "selected_family": SELECTED_FAMILY, "status": "MATERIALIZED", "work_order": WORK}
    artifacts["as1_aggregate_answer_space_census.json"] = {
        "answer_events": len(unique_events),
        "answer_node_uuids": unique_nodes,
        "answer_nodes": len(unique_nodes),
        "answer_relation_instances": sum(len(answer["ordered_relations"]) for answer in answers),
        "answer_role_names": ["ENTRY", "IMPACT", "PROVENANCE_RELATION", "PROVENANCE_SOURCE", "RECONSTRUCTION_TARGET"],
        "event_uuids": unique_events,
        "gt_read": False,
        "mechanism_version_id": MECHANISM,
        "n_answer_objects": len(answers),
        "status": "PASS",
        "typed_answer_atoms": len(as1_atoms),
        "work_order": WORK,
    }
    artifacts["as1_vs_va2r_answer_space_delta.json"] = {
        "as1_answer_events": len(unique_events),
        "as1_answer_nodes": len(unique_nodes),
        "as1_typed_answer_atoms": as1_atoms,
        "as1_typed_answer_atom_count": len(as1_atoms),
        "baseline_endpoint_atoms": baseline_atoms,
        "baseline_endpoint_atom_count": len(baseline_atoms),
        "broader_than_va2r_source_plus_focal_by_sealed_metric": True,
        "metric": "PARTITION_SCOPED_TYPED_ANSWER_ATOM_PROPER_SUPERSET",
        "new_relation_atom_count": len(as1_atoms) - len(baseline_atoms),
        "status": "STRICTLY_BROADER",
        "va2r_answer_nodes_ref": 6,
        "work_order": WORK,
    }
    artifacts["gt_characterization_status.json"] = {"gt_characterization_executed": False, "gt_characterization_omitted": True, "gt_read": False, "reason": "AS1 success is established by GT-blind structural semantics only", "status": "OMITTED_BY_DESIGN", "work_order": WORK}

    out.mkdir(parents=True, exist_ok=True)
    for name, value in artifacts.items():
        write_json(out / name, value)
    write_jsonl(out / "as1_answer_objects.jsonl", answers)
    (out / "as1_mechanism_version_id.txt").write_text(MECHANISM + "\n", encoding="utf-8", newline="\n")
    missing = set(CORE_ARTIFACTS) - {path.name for path in out.iterdir() if path.is_file()}
    if missing:
        raise SystemExit(f"BLOCKED_AS1_MISSING_CORE:{sorted(missing)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--phase0-root", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    phase0_root = (args.phase0_root or (repo / RESULT_REL)).resolve()
    generate(repo, args.out.resolve(), phase0_root)


if __name__ == "__main__":
    main()
