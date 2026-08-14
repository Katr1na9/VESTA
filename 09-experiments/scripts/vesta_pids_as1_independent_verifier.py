from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


WORK = "vesta-pids-as1-prospective-tracehypothesis-answer-and-projection-semantics-design-freeze-v0.1"
MECHANISM = "VESTA_AS1_ANSWER_SEMANTICS_v0.1"
QUESTION_TYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
ANSWER_TYPE = "TypedMultiNodeReconstructionExplanation"
SELECTED = "FAMILY_TYPED_MULTI_NODE_RECONSTRUCTION_EXPLANATION"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
EXPECTED = {"graph_6": 2, "graph_11": 3, "graph_12": 4, "graph_13": 3}
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_AS1_PROSPECTIVE_TRACEHYPOTHESIS_ANSWER_AND_PROJECTION_SEMANTICS_DESIGN_FREEZE_v0.1")
QS1_REL = Path("09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1")
VA2R_REL = Path("09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1")


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def write(path: Path, value: Any) -> None:
    path.write_bytes(canonical(value) + b"\n")


def verifier(repo: Path, out: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, observed: Any, expected: Any) -> None:
        status = "MATCH" if observed == expected else "MISMATCH"
        checks.append({"check_id": check_id, "expected": expected, "observed": observed, "status": status})

    generator_imported = "vesta_pids_as1" in sys.modules
    check("AS1-IV-01-generator-not-imported", generator_imported, False)
    phase0 = load(out / "phase0_freeze_manifest.json")
    check("AS1-IV-02-phase0-status", phase0.get("phase0_status"), "FROZEN_PASS")
    check("AS1-IV-03-freeze-before-materialization", phase0.get("answer_materialization_started_at_freeze"), False)
    for row in phase0["core_phase0_artifacts"]:
        check(f"AS1-IV-P0-{row['path']}", sha_file(out / row["path"]), row["sha256"])
    pins = load(out / "entry_pin_validation.json")
    check("AS1-IV-04-direct-pins", [pins["n_direct_match"], pins["n_direct_mismatch"]], [7, 0])
    check("AS1-IV-05-transitive-pins", [pins["transitive"]["accepted_rows_match"], pins["transitive"]["accepted_rows_mismatch"]], [84, 0])
    for row in pins["direct_rows"]:
        check(f"AS1-IV-PIN-{row['pin_id']}", sha_file(repo / row["path"]), row["expected_sha256"])

    families = load(out / "candidate_family_specs.json")
    family_ids = [family["family_id"] for family in families["families"]]
    check("AS1-IV-06-family-count", families["n_candidate_families"], 3)
    check("AS1-IV-07-family-identities", family_ids, [
        "FAMILY_VA2R_SOURCE_PLUS_FOCAL_ROUTE_ENDPOINTS",
        "FAMILY_ROUTE_INTERNAL_PROVENANCE_PARTICIPANTS",
        SELECTED,
    ])
    selection = load(out / "selected_family_decision.json")
    check("AS1-IV-08-selected-family", selection["selected_family"], SELECTED)
    check("AS1-IV-09-selection-gt-fate-score-fence", [selection["gt_read"], selection["fate_table_used"], selection["mb3_scores_used"]], [False, False, False])

    table = load(repo / QS1_REL / "qs1_per_partition_slot_surface_table.json")
    census = load(repo / QS1_REL / "qs1_aggregate_surface_census.json")
    answers = load_jsonl(out / "as1_answer_objects.jsonl")
    answers_by_partition = {answer["partition"]: answer for answer in answers}
    rows_by_partition = {row["partition"]: row for row in table["rows"]}
    check("AS1-IV-10-partitions", list(answers_by_partition), list(PARTITIONS))
    check("AS1-IV-11-answer-count", len(answers), 4)

    reconstructed_relation_atoms: list[dict[str, Any]] = []
    reconstructed_nodes: set[str] = set()
    reconstructed_events: set[str] = set()
    answer_hashes_ok = True
    relation_payloads_ok = True
    participants_ok = True
    ordering_ok = True
    counts: dict[str, int] = {}
    for partition in PARTITIONS:
        source_row = rows_by_partition[partition]
        answer = answers_by_partition[partition]
        records = sorted(source_row["provenance_records"], key=lambda record: (record["timestamp_nanos"], record["event_uuid"], record["graph_sha256"]))
        counts[partition] = len(answer["ordered_relations"])
        ordering_ok &= [relation["event_uuid"] for relation in answer["ordered_relations"]] == [record["event_uuid"] for record in records]
        expected_participants = sorted([
            {"canonical_entity_uuid": records[0]["source_canonical_entity_uuid"], "index_id": str(records[0]["source_index_id"]), "roles": ["ENTRY", "PROVENANCE_SOURCE"]},
            {"canonical_entity_uuid": source_row["focal_canonical_entity_uuid"], "index_id": str(source_row["focal_index_id"]), "roles": ["IMPACT", "RECONSTRUCTION_TARGET"]},
        ], key=lambda participant: (participant["canonical_entity_uuid"], participant["index_id"]))
        participants_ok &= answer["participants"] == expected_participants
        reconstructed_nodes.update(participant["canonical_entity_uuid"] for participant in expected_participants)
        if answer["answer_object_type"] != ANSWER_TYPE or answer["mechanism_version_id"] != MECHANISM:
            relation_payloads_ok = False
        for index, (record, relation) in enumerate(zip(records, answer["ordered_relations"], strict=True)):
            expected_relation = {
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
            }
            relation_payloads_ok &= relation == expected_relation
            reconstructed_events.add(record["event_uuid"])
            reconstructed_relation_atoms.append({
                "atom_type": "PROVENANCE_RELATION", "direction": "FORWARD", "event_type": record["event_type"],
                "event_uuid": record["event_uuid"], "object_canonical_entity_uuid": record["focal_canonical_entity_uuid"],
                "partition": partition, "semantic_role": "PROVENANCE_RELATION",
                "subject_canonical_entity_uuid": record["source_canonical_entity_uuid"],
            })
        unhashed = dict(answer)
        observed_hash = unhashed.pop("canonical_answer_sha256")
        answer_hashes_ok &= hashlib.sha256(canonical(unhashed)).hexdigest() == observed_hash

    check("AS1-IV-12-relation-counts", counts, EXPECTED)
    check("AS1-IV-13-canonical-order", ordering_ok, True)
    check("AS1-IV-14-participants", participants_ok, True)
    check("AS1-IV-15-relation-payloads", relation_payloads_ok, True)
    check("AS1-IV-16-answer-hashes", answer_hashes_ok, True)
    check("AS1-IV-17-node-census", sorted(reconstructed_nodes), census["declaration_node_uuids"])
    check("AS1-IV-18-event-census", sorted(reconstructed_events), census["declaration_event_uuids"])

    projections = load(out / "as1_final_projection_outputs.json")
    check("AS1-IV-19-full-projection-count", projections["projection_count"], 4)
    projection_complete = all(projections["outputs"][partition] == answers_by_partition[partition] for partition in PARTITIONS)
    check("AS1-IV-20-full-projection-payload", projection_complete, True)

    va2r = load(repo / VA2R_REL / "activation_run_a.json")
    baseline_atoms = []
    for partition in PARTITIONS:
        row = va2r["projected_outputs"][partition]
        baseline_atoms.extend([
            {"atom_type": "ENTITY_ROLE", "canonical_entity_uuid": row["source_canonical_entity_uuid"], "partition": partition, "semantic_role": "PROVENANCE_SOURCE"},
            {"atom_type": "ENTITY_ROLE", "canonical_entity_uuid": row["focal_canonical_entity_uuid"], "partition": partition, "semantic_role": "RECONSTRUCTION_TARGET"},
        ])
    key = lambda atom: canonical(atom).decode("utf-8")
    baseline_atoms = sorted(baseline_atoms, key=key)
    as1_atoms = sorted(baseline_atoms + reconstructed_relation_atoms, key=key)
    delta = load(out / "as1_vs_va2r_answer_space_delta.json")
    check("AS1-IV-21-baseline-atoms", delta["baseline_endpoint_atoms"], baseline_atoms)
    check("AS1-IV-22-as1-atoms", delta["as1_typed_answer_atoms"], as1_atoms)
    check("AS1-IV-23-proper-superset", set(map(key, baseline_atoms)) < set(map(key, as1_atoms)), True)
    check("AS1-IV-24-new-relation-atoms", len(as1_atoms) - len(baseline_atoms), 12)

    aggregate = load(out / "as1_aggregate_answer_space_census.json")
    check("AS1-IV-25-aggregate", [aggregate["answer_nodes"], aggregate["answer_events"], aggregate["answer_relation_instances"], aggregate["typed_answer_atoms"]], [6, 12, 12, 20])
    cardinality = load(out / "as1_cardinality_authority.json")
    check("AS1-IV-26-cardinality", [cardinality["cardinality"], cardinality["at_most_one_rewritten"]], ["AT_MOST_ONE", False])
    gt_status = load(out / "gt_characterization_status.json")
    check("AS1-IV-27-gt-omitted", [gt_status["gt_characterization_executed"], gt_status["gt_read"]], [False, False])
    dual = load(out / "dual_generation_report.json")
    check("AS1-IV-28-dual-generation", [dual["n_match"], dual["n_mismatch"], dual["status"]], [15, 0, "MATCH"])
    design_plan = load(out / "design_space_plan.json")
    check("AS1-IV-29-design-before-result", [design_plan["frozen_before_answer_materialization"], design_plan["selection_result_observed"]], [True, False])

    n_mismatch = sum(row["status"] != "MATCH" for row in checks)
    report = {
        "checks": checks,
        "generator_module_imported": generator_imported,
        "gt_read": False,
        "n_checks": len(checks),
        "n_match": len(checks) - n_mismatch,
        "n_mismatch": n_mismatch,
        "reconstructed_from_sealed_inputs": True,
        "status": "MATCH" if n_mismatch == 0 else "MISMATCH",
        "verifier": "independent AS1 verifier",
        "work_order": WORK,
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or (repo / RESULT_REL)).resolve()
    report = verifier(repo, out)
    write(out / "independent_verifier_report.json", report)
    print(json.dumps({"status": report["status"], "n_checks": report["n_checks"], "n_mismatch": report["n_mismatch"]}, sort_keys=True))
    if report["status"] != "MATCH":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
