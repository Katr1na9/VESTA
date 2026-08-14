from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-va1-mu1-natural-full-downstream-architecture-activation-qualification-v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
VISIBILITY_ID = "MU1_GT_BLIND_NATURAL_RECONSTRUCTION_v0.1"
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_pois(path: Path) -> set[str]:
    pois: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"node_id", "score_hex", "y_hat"}:
                raise SystemExit("MU1_PROJECTION_SCHEMA_VIOLATION")
            if row["y_hat"] == 1:
                pois.add(str(row["node_id"]))
    return pois


def load_binding(path: Path) -> dict[int, str]:
    if sha_file(path) != BINDING_SHA:
        raise SystemExit("MU1R_BINDING_SHA_MISMATCH")
    result: dict[int, str] = {}
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"index_id", "canonical_entity_uuid"}:
                raise SystemExit("MU1R_BINDING_SCHEMA_VIOLATION")
            result[int(row["index_id"])] = str(row["canonical_entity_uuid"])
    return result


def discover(repo: Path, manifest: dict[str, Any], pois: set[str]) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int]]:
    import torch

    orthrus = repo / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    incoming: dict[str, dict[str, list[dict[str, Any]]]] = {p: defaultdict(list) for p in PARTITIONS}
    graph_counts = {p: 0 for p in PARTITIONS}
    for row in manifest["rows"]:
        partition = row["partition"]
        if partition not in incoming:
            continue
        path = orthrus / row["path"]
        if sha_file(path) != row["sha256"]:
            raise SystemExit("MU1_GRAPH_SHA_MISMATCH")
        graph = torch.load(path, map_location="cpu")
        graph_counts[partition] += 1
        for src, dst, _key, data in graph.edges(keys=True, data=True):
            src_id, dst_id = str(src), str(dst)
            if dst_id not in pois:
                continue
            incoming[partition][dst_id].append({
                "src": src_id, "dst": dst_id, "event_uuid": str(data["event_uuid"]).lower(),
                "event_type": str(data["label"]), "timestamp_nanos": int(data["time"]),
                "graph_sha256": row["sha256"], "time_window": int(row["time_window"]),
            })
    selected: dict[str, list[dict[str, Any]]] = {}
    for partition in PARTITIONS:
        eligible = []
        for poi, rows in incoming[partition].items():
            unique = {(r["timestamp_nanos"], r["event_uuid"], int(r["src"]), int(r["dst"])): r for r in rows}
            ordered = [unique[key] for key in sorted(unique)]
            if len(ordered) >= 2:
                eligible.append((int(poi), ordered[:8]))
        selected[partition] = min(eligible, key=lambda item: item[0])[1] if eligible else []
    return selected, graph_counts


def compile_partition(partition: str, edges: list[dict[str, Any]], authority: dict[str, Any], question_registry: dict[str, Any], ht2: Any) -> dict[str, Any]:
    if not edges:
        return {"partition": partition, "status": "NO_ELIGIBLE_MULTI_ALTERNATIVE_FOCAL_POI", "slots": [], "hypotheses": [], "relations": [], "competition_sets": []}
    poi = edges[0]["dst"]
    graph_id = "MU1:" + sha_bytes(canonical({"partition": partition, "edges": edges}))
    slot_id = f"VA1-{partition}-CAUSAL-ROUTE-{poi}"
    timestamps = [row["timestamp_nanos"] for row in edges]
    raw_slot = {
        "investigation_slot_id": slot_id,
        "question_type": "CAUSAL_ROUTE",
        "scope_id": f"NB1-CADETS-E3:{partition}:POI:{poi}",
        "evidence_graph_id": graph_id,
        "focal_object": {"focal_object_type": "ENTITY", "focal_object_id": poi},
        "time_scope": {"start_timestamp": min(timestamps), "end_timestamp": max(timestamps), "timezone_or_clock_basis": "CDM_NANOSECONDS"},
        "boundary_scope": {"host_boundary": "CADETS_E3_CAPTURE", "process_boundary": "MU1_DECLARED_GRAPH", "dataset_partition": partition, "provenance_window_id": "MU1_333_WINDOW_MANIFEST"},
        "answer_role": "PRIMARY_EXPLANATION",
        "required_answer_signature_fields": ["question_specific_semantic_answer"],
        "answer_cardinality": "AT_MOST_ONE",
        "cardinality_basis": {
            "authority_type": authority["authority_type"], "authority_reference": "va1://phase0/query_scoped_cardinality_authority",
            "authority_hash": authority["authority_hash"], "scope_of_authority": authority["scope_of_authority"],
            "cardinality_statement": authority["cardinality_statement"], "result_blind": True, "ground_truth_independent": True,
        },
        "visibility_contract_id": VISIBILITY_ID,
        "canonicalization_version": "ht1.slot.v0.1",
        "detector_seed_ref": f"MU1:y_hat=1:{poi}",
    }
    visibility = {"visibility_contract_id": VISIBILITY_ID, "ground_truth_visible": False, "evaluator_output_visible": False}
    slot = ht2.compile_investigation_slot(raw_slot, question_registry=question_registry, visibility_contract=visibility, authority_registry={})
    if slot["slot_status"] != "VALID_SLOT" or not slot["cardinality_authority_valid"]:
        fallback = dict(raw_slot); fallback["answer_cardinality"] = "UNKNOWN"; fallback["cardinality_basis"] = None
        slot = ht2.compile_investigation_slot(fallback, question_registry=question_registry, visibility_contract=visibility, authority_registry={})

    node_ids = sorted({value for row in edges for value in (row["src"], row["dst"])}, key=int)
    event_ids = sorted({row["event_uuid"] for row in edges})
    evidence_index = {
        "evidence_graph_id": graph_id, "node_ids": node_ids, "edge_ids": [], "event_ids": event_ids,
        "identity_alias_map": {}, "timestamp_records": {row["event_uuid"]: row["timestamp_nanos"] for row in edges},
        "edge_event_types": {row["event_uuid"]: row["event_type"] for row in edges},
        "host_process_file_identity_records": {}, "visibility_contract_id": VISIBILITY_ID,
        "manifest_hash": sha_bytes(canonical(edges)), "synthetic_or_contract_only": True,
    }
    hypotheses = []
    for index, edge in enumerate(edges):
        witness = f"MU1-WITNESS-{edge['event_uuid']}"
        raw = {
            "hypothesis_id": f"{slot_id}-H{index + 1:02d}", "investigation_slot_id": slot_id,
            "question_type": "CAUSAL_ROUTE", "generator_system_id": "VESTA-VA1-MU1-NATURAL-ADAPTER",
            "generator_version": "v0.1", "evidence_graph_id": graph_id,
            "selected_subgraph_ref": f"mu1://{partition}/{edge['graph_sha256']}/{edge['event_uuid']}",
            "focal_claim": {"focal_object_type": "ENTITY", "focal_object_id": poi, "claim_role": "EXPLAINS"},
            "answer_signature": {"question_specific_semantic_answer": {"route_node_ids": [edge["src"], poi], "event_uuid": edge["event_uuid"], "direction": "FORWARD"}},
            "trace_scope": {"start_timestamp": edge["timestamp_nanos"], "end_timestamp": edge["timestamp_nanos"], "host_boundary": "CADETS_E3_CAPTURE", "process_boundary": "MU1_DECLARED_GRAPH", "provenance_boundary": partition},
            "entry_claims": [{"role": "ENTRY", "identity": edge["src"]}],
            "ordered_trace_steps": [{"step_index": 0, "step_role": "COMMUNICATION", "subject_id": edge["src"], "event_or_edge_id": edge["event_uuid"], "object_id": poi, "timestamp_or_interval": edge["timestamp_nanos"], "edge_or_event_type": edge["event_type"], "support_witness_refs": [witness], "lineage_status": "RESOLVED"}],
            "impact_claims": [{"role": "IMPACT", "identity": poi}],
            "support_witnesses": [{"witness_id": witness, "evidence_graph_id": graph_id, "ground_truth": False, "source_graph_sha256": edge["graph_sha256"]}],
            "assumptions": [],
            "visibility_provenance": {"reconstruction_input_manifest_hash": evidence_index["manifest_hash"], "visibility_contract_id": VISIBILITY_ID, "ground_truth_visible": False, "evaluator_output_visible": False},
            "identity_lineage": {"node_ids": [edge["src"], poi], "edge_ids": [], "event_ids": [edge["event_uuid"]], "source_identity_mapping": "MU1_INDEX_ID_DIRECT", "recomputable": True},
            "completeness_checklist": {"all_required_fields": True, "continuity": True, "lineage": True, "visibility": True},
            "track_n_private_state_imported": False,
        }
        hypotheses.append(ht2.compile_trace_hypothesis(raw, compiled_slot=slot, evidence_index=evidence_index, question_registry=question_registry, visibility_contract=visibility))
    registry = {slot_id: slot, slot["slot_key"]: slot}
    relations = [ht2.classify_hypothesis_pair(hypotheses[i], hypotheses[j], compiled_slot_registry=registry)
                 for i in range(len(hypotheses)) for j in range(i + 1, len(hypotheses))]
    competition = ht2.build_natural_competition_sets(hypotheses, relations, compiled_slot_registry=registry)
    formed = competition["formed_sets"]
    resolved = None
    if formed:
        member_ids = set(formed[0]["member_hypothesis_ids"])
        members = [h for h in hypotheses if h["hypothesis_id"] in member_ids]
        resolved = min(members, key=lambda h: (h["ordered_trace_steps"][0]["timestamp_or_interval"], h["canonical_hypothesis_hash"]))
    return {"partition": partition, "status": "FORMED_AND_RESOLVED" if resolved else "FAIL_CLOSED_NO_FORMED_COMPETITION",
            "raw_edge_candidates": edges, "slots": [slot], "hypotheses": hypotheses, "relations": relations,
            "competition_sets": competition["competition_sets"], "resolved_hypothesis_id": resolved["hypothesis_id"] if resolved else None,
            "resolved_hypothesis": resolved}


def run(repo: Path, out: Path, run_id: str) -> dict[str, Any]:
    phase0 = load(out / "phase0_freeze_manifest.json")
    if phase0.get("status") != "FROZEN_PASS":
        raise SystemExit("PHASE0_NOT_FROZEN_PASS")
    sys.path.insert(0, str(repo / "09-experiments/scripts"))
    import vesta_pids_ht2 as ht2

    mb1r = repo / "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
    projection = mb1r / "shared_mu1_detector_projection.jsonl"
    manifest = load(mb1r / "shared_mu1_graph_manifest.json")
    mu1 = load(repo / "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_semantic_view.json")
    if manifest["native_manifest_sha256"] != mu1["EvidenceGraph"]["manifest_record_sha256"]:
        raise SystemExit("MU1_GRAPH_MANIFEST_IDENTITY_MISMATCH")
    pois = load_pois(projection)
    selected, graph_counts = discover(repo, manifest, pois)
    authority = load(out / "query_scoped_cardinality_authority.json")
    question_registry = load(repo / "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/investigation_question_type_registry.json")
    partitions = {p: compile_partition(p, selected[p], authority, question_registry, ht2) for p in PARTITIONS}

    complete = [h for part in partitions.values() for h in part["hypotheses"] if h["completeness_status"] == "COMPLETE"]
    relations = [r for part in partitions.values() for r in part["relations"]]
    formed = [c for part in partitions.values() for c in part["competition_sets"] if c["formation_status"] == "FORMED"]
    resolved = [part["resolved_hypothesis"] for part in partitions.values() if part["resolved_hypothesis"]]
    binding = load_binding(repo / "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl")
    projected = {}
    for part in resolved:
        partition = part["trace_scope"]["provenance_boundary"]
        step = part["ordered_trace_steps"][0]
        projected[partition] = {"member_graph_partition": partition, "canonical_entity_uuid": binding[int(step["object_id"])],
                                "canonical_event_uuid": step["event_or_edge_id"], "source_entity_uuid": binding[int(step["subject_id"])],
                                "resolved_hypothesis_id": part["hypothesis_id"], "projection_stage": "POST_HT2_RESOLUTION"}
    result = {
        "work_order": WORK_ORDER, "run_id": run_id, "mu1_surface_id": "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_v0.1",
        "mu1r_surface_id": "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_PLUS_IDENTITY_v0.1",
        "n_pois": len(pois), "graph_counts": graph_counts, "partitions": partitions, "projected_outputs": projected,
        "participation": {"evidencegraph_bound": True, "investigation_slots_invoked": any(part["slots"] for part in partitions.values()),
                          "hypothesis_objects_created": bool(complete), "n_hypothesis_objects": len(complete),
                          "pairwise_classification_invoked": bool(relations), "n_pairwise": len(relations),
                          "ht2_invoked": True, "natural_competition_logic_invoked": True,
                          "n_formed_competition_sets": len(formed), "uncertainty_resolution_invoked": bool(resolved),
                          "n_resolved": len(resolved), "natural_path_direct_dependency_only": False},
        "fences": {"gt_reasoning_consumption": 0, "vd1_fate_used_as_feature_or_label": False, "mb1r_scores_used_for_tuning": False,
                   "poi_radius_expanded_to_chase_gt": False, "orthrus_vs_full_vesta_comparison_executed": False,
                   "mu1r_loaded_after_mechanism_reasoning": True},
    }
    result["run_sha256"] = sha_bytes(canonical(result))
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    value = run(args.repo.resolve(), args.out.resolve(), args.run_id)
    target = args.out.resolve() / f"activation_{args.run_id}.json"
    target.write_bytes(canonical(value))
    print(json.dumps({"run": args.run_id, **value["participation"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
