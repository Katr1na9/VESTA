from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Iterable, Mapping


WORK_ORDER = "vesta-pids-vd3-mb3-qs1-zero-hit-answer-space-vs-declaration-surface-diagnosis-v0.1"
RESULT_NAME = "VESTA_PIDS_VD3_MB3_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSIS_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
QTYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
MECHANISM = "VESTA_QS1_QUESTION_SURFACE_v0.1"
STACK_ID = "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"

MB3 = "09-experiments/results/VESTA_PIDS_MB3_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA2R_v0.1"
VA2R = "09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1"
QS1 = "09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
IS1 = "09-experiments/results/VESTA_PIDS_IS1_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_MECHANISM_AUDIT_v0.1"
VD2 = "09-experiments/results/VESTA_PIDS_VD2_MB2_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTION_DIAGNOSIS_v0.1"

PINS: dict[str, tuple[str, str]] = {
    "MB3_GATE": (f"{MB3}/vesta_pids_mb3_gate_decision.json", "99e9615ccebf2ae058bf4c12a39cf53f467a6e19eef3cba83db18e33421548ca"),
    "MB3_REVIEW": ("08-writing/vesta-pids-mb3-matched-input-qs1-ht2e-full-vesta-architecture-downstream-comparison-after-va2r-review-packet-v0.1-20260814.md", "db95814500885199739843dfd55cdc509960fbc77977b9dcfc22c47cfb77a4db"),
    "MB3_ARM_V": (f"{MB3}/arm_v_output.json", "d520a841eb650719b9bf4ad2300df4429dcdfddf1e0c40fc3972bc228e907c2e"),
    "VA2R_GATE": (f"{VA2R}/vesta_pids_va2r_gate_decision.json", "3ade5156bb6e173372a82baed054bee564443a07610f964382143a75604a683c"),
    "VA2R_ACTIVATION": (f"{VA2R}/activation_run_a.json", "b4288b790612830ba0c0ae544f8c061bb23175a8053caadb17c3c9455bcd1bf2"),
    "QS1_GATE": (f"{QS1}/vesta_pids_qs1_gate_decision.json", "56dfef510131798670188f0fdd7e7c336e8f4680430b5f12f9df6d26518d16e7"),
    "QS1_CENSUS": (f"{QS1}/qs1_aggregate_surface_census.json", "3fa690b34ca5847cdb604bfc6db0dd223826780f71d0b92f775d743abc231241"),
    "QS1_TABLE": (f"{QS1}/qs1_per_partition_slot_surface_table.json", "b5ae94017fc48089b0bbae9fe292737843d231fb59efeaa311193c2ca6409617"),
    "MU1R_BINDING": (f"{MU1R}/index_id_to_entity_uuid_binding_table.jsonl", BINDING_SHA),
    "IS1_GATE": (f"{IS1}/vesta_pids_is1_gate_decision.json", "a118af73f44524d9294b7f1a58385d00783859281ba7976307c23c4e6ed26b4c"),
    "VD2_GATE": (f"{VD2}/vesta_pids_vd2_gate_decision.json", "df1954ee2419ce97ff43bb7a91043ad8701058cf07a7fab899fa5d098378a192"),
    "DESIGN_SPEC": ("docs/superpowers/specs/2026-08-14-vesta-pids-vd3-answer-space-vs-declaration-surface-diagnosis-design.md", "d528d4529632c878a8e1c66af3019b1e1c7b4241cf2963d1584c34e7a6e95249"),
}

ARTIFACTS = (
    "declaration_node_census.json",
    "hypothesis_answer_object_table.jsonl",
    "pairwise_effect_on_answer_nodes_report.json",
    "competition_set_answer_space_report.json",
    "resolution_winner_answer_report.json",
    "final_projection_node_event_census.json",
    "declaration_vs_answer_vs_projection_delta.json",
    "vd3_bottleneck_classification.json",
    "vd3_vs_is1_vd2_bottleneck_shift_report.json",
)


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def jsonl(rows: Iterable[Mapping[str, Any]]) -> bytes:
    return b"".join(canonical(dict(row)) for row in rows)


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def _manifest_rows(repo: Path, manifest_path: Path, prefix: str) -> list[dict[str, Any]]:
    rows = []
    for source in load(manifest_path).get("rows", []):
        path = repo / source["path"]
        if path.is_file():
            actual = sha(path)
        elif path.is_dir() and str(source["pin_id"]).split(":")[-1] == "ORTHRUS_HEAD":
            actual = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], check=True,
                                    capture_output=True, text=True).stdout.strip()
        else:
            actual = None
        rows.append({
            "pin_id": f"{prefix}:{source['pin_id']}", "path": source["path"],
            "expected_sha256": source["expected_sha256"], "actual_sha256": actual,
            "status": "MATCH" if actual == source["expected_sha256"] else "MISMATCH",
        })
    return rows


def pin_validation(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo / relative
        actual = sha(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected,
                     "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    rows.extend(_manifest_rows(repo, repo / MB3 / "entry_pin_validation.json", "MB3_ENTRY"))
    rows.extend(_manifest_rows(repo, repo / VA2R / "entry_pin_validation.json", "VA2R_ENTRY"))
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"work_order": WORK_ORDER, "n_pins": len(rows), "n_mismatch": mismatch,
            "rows": rows, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def phase0(repo: Path, out: Path) -> None:
    forbidden = set(ARTIFACTS) | {
        "gt_blind_funnel_classification_seal_manifest.json",
        "gt_overlay_declaration_answer_projection_table.jsonl",
        "gt_overlay_why_zero_hit_report.json",
    }
    if any((out / name).exists() for name in forbidden):
        raise SystemExit("DIAGNOSTIC_OUTPUT_EXISTS_BEFORE_PHASE0")
    out.mkdir(parents=True, exist_ok=True)
    pins = pin_validation(repo)
    write(out / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("BLOCKED_ENTRY_PIN_MISMATCH")
    write(out / "mb3_va2r_qs1_preservation.json", {
        "work_order": WORK_ORDER, "mb3_preserved": True, "va2r_preserved": True,
        "qs1_preserved": True, "historical_bytes_modified": False, "status": "FROZEN_PASS",
    })
    write(out / "answer_audit_plan.json", {
        "work_order": WORK_ORDER, "frozen_before_funnel": True,
        "answer_node_definition": "canonical_answer_signature.question_specific_semantic_answer.route_node_ids",
        "identity_lineage_use": "CROSS_CHECK_ONLY", "stage_sets": ["D", "H", "R", "C", "W", "P"],
        "owner_questions": {
            "Q1": "which declaration nodes become hypothesis answers",
            "Q2": "what the twelve hypothesis answer semantics are",
            "Q3": "whether competition changes node coverage or only route/event choice",
            "Q4": "whether final projection is constrained to source/focal answer objects",
            "Q5": "whether evidence/declaration widened without widening emit-able answer space",
        },
        "classification_precedence": [
            "PROJECTION_ABI_DROPS_ANSWER_NODES_PRESENT_IN_HYPOTHESES",
            "ANSWER_SPACE_WIDENED_BUT_RESOLUTION_COLLAPSED_TO_NARROW_WINNER",
            "EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED",
            "COMPETITION_ONLY_PERMUTES_EQUIVALENT_NARROW_ROUTES",
            "MIXED_OR_INCONCLUSIVE",
        ],
        "rule3": {"h_subset_or_equal_d": True, "allowed_shapes": ["FOCAL_ONLY", "SOURCE_PLUS_FOCAL"],
                  "broader_allowed": False, "winner_projection_outside_h_allowed": False,
                  "first_stage": "HYPOTHESIS_CONSTRUCTION"},
        "status": "FROZEN_PASS",
    })
    write(out / "anti_gt_chase_fence.json", {
        "work_order": WORK_ORDER, "entry_a_gt_read": False, "mb3_scores_as_construction_labels": False,
        "gt_fates_as_construction_labels": False, "surface_expansions": 0, "poi_expansions": 0,
        "status": "FROZEN_PASS",
    })
    write(out / "no_retune_attestation.json", {
        "work_order": WORK_ORDER, "ht2e_or_cardinality_edits": 0, "mb3_reruns": 0,
        "answer_rule_rewrites": 0, "detection_rerun": False, "evaluator_invocations": 0,
        "superiority_authorized": False, "fix_authorized_by_this_result": False,
        "status": "FROZEN_PASS",
    })
    write(out / "outcome_blind_attestation.json", {
        "work_order": WORK_ORDER, "phase0_before_funnel": True, "phase0_before_classification": True,
        "phase0_before_overlay": True, "entry_a_gt_read": False, "status": "FROZEN_PASS",
    })
    names = ("entry_pin_validation.json", "mb3_va2r_qs1_preservation.json", "answer_audit_plan.json",
             "anti_gt_chase_fence.json", "no_retune_attestation.json", "outcome_blind_attestation.json")
    write(out / "phase0_freeze_manifest.json", {
        "work_order": WORK_ORDER, "files": {name: sha(out / name) for name in names},
        "funnel_observed": False, "classification_observed": False, "overlay_open": False,
        "status": "FROZEN_PASS",
    })


def _binding(repo: Path) -> dict[int, str]:
    path = repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl"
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


def _intersection(sets: list[set[str]]) -> list[str]:
    return sorted(set.intersection(*sets)) if sets else []


def _classification(d: set[str], h: set[str], w: set[str], p: set[str], shapes: set[str],
                    all_competition_node_equivalent: bool) -> dict[str, Any]:
    secondary = []
    if all_competition_node_equivalent:
        secondary.append("COMPETITION_ONLY_PERMUTES_EQUIVALENT_NARROW_ROUTES")
    if p < w:
        primary, first = "PROJECTION_ABI_DROPS_ANSWER_NODES_PRESENT_IN_HYPOTHESES", "FINAL_PROJECTION"
        decisive = {"p_strict_subset_w": True}
    elif w < h and d <= h:
        primary, first = "ANSWER_SPACE_WIDENED_BUT_RESOLUTION_COLLAPSED_TO_NARROW_WINNER", "RESOLUTION"
        decisive = {"w_strict_subset_h": True, "d_subset_or_equal_h": True}
    elif h <= d and shapes <= {"FOCAL_ONLY", "SOURCE_PLUS_FOCAL"} and "BROADER" not in shapes and w <= h and p <= h:
        primary, first = "EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED", "HYPOTHESIS_CONSTRUCTION"
        decisive = {"h_subset_or_equal_d": True, "all_answers_narrow": True,
                    "no_broader_answers": True, "winner_projection_outside_h": False,
                    "h_equals_d_allowed": h == d}
    elif all_competition_node_equivalent:
        primary, first = "COMPETITION_ONLY_PERMUTES_EQUIVALENT_NARROW_ROUTES", None
        decisive = {"all_competition_member_node_sets_equal": True}
    else:
        primary, first = "MIXED_OR_INCONCLUSIVE", None
        decisive = {"unique_registered_rule_supported": False}
    return {"primary": primary, "first_stage": first, "decisive_predicates": decisive,
            "secondary": [value for value in secondary if value != primary]}


def build_artifacts(repo: Path) -> dict[str, bytes]:
    activation = load(repo / VA2R / "activation_run_a.json")
    arm_v = load(repo / MB3 / "arm_v_output.json")
    census = load(repo / QS1 / "qs1_aggregate_surface_census.json")
    table = load(repo / QS1 / "qs1_per_partition_slot_surface_table.json")
    binding = _binding(repo)
    if (activation.get("question_type") != QTYPE or activation.get("mechanism_version_id") != MECHANISM
            or activation.get("activation_stack_id") != STACK_ID or set(activation["partitions"]) != set(PARTITIONS)):
        raise SystemExit("BLOCKED_FUNNEL_NOT_RECOVERABLE")
    rows_by_partition = {row["partition"]: row for row in table["rows"]}
    if set(rows_by_partition) != set(PARTITIONS):
        raise SystemExit("BLOCKED_QS1_PARTITION_SCOPE")
    declaration_nodes = set(census["declaration_node_uuids"])
    declaration_events = set(census["declaration_event_uuids"])
    per_partition = {}
    for partition in PARTITIONS:
        row = rows_by_partition[partition]
        per_partition[partition] = {
            "declaration_node_uuids": sorted(row["declaration_node_uuids"]),
            "declaration_event_uuids": sorted(row["declaration_event_uuids"]),
            "n_nodes": len(row["declaration_node_uuids"]), "n_events": len(row["declaration_event_uuids"]),
        }
    embedded = activation["qs1_surface"]
    if (declaration_nodes != set(embedded["declaration_node_uuids"])
            or declaration_events != set(embedded["declaration_event_uuids"])
            or len(declaration_nodes) != 6 or len(declaration_events) != 12):
        raise SystemExit("BLOCKED_DECLARATION_CENSUS_MISMATCH")
    declaration = {
        "work_order": WORK_ORDER, "source": "SEALED_QS1_AND_VA2R", "gt_read": False,
        "n_unique_declaration_nodes": len(declaration_nodes),
        "n_unique_declaration_events": len(declaration_events),
        "declaration_node_uuids": sorted(declaration_nodes),
        "declaration_event_uuids": sorted(declaration_events),
        "per_partition": per_partition, "aggregate_vs_va2r_embedded": "MATCH", "status": "COMPLETE",
    }

    hypothesis_rows = []
    answer_by_id: dict[str, set[str]] = {}
    events_by_id: dict[str, set[str]] = {}
    index_by_id: dict[str, list[str]] = {}
    shapes: set[str] = set()
    for partition in PARTITIONS:
        declared_partition = set(rows_by_partition[partition]["declaration_node_uuids"])
        for hypothesis in activation["partitions"][partition]["hypotheses"]:
            semantic = hypothesis["canonical_answer_signature"]["question_specific_semantic_answer"]
            route_ids = [str(value) for value in semantic["route_node_ids"]]
            try:
                answer_uuids = [binding[int(value)] for value in route_ids]
            except (KeyError, ValueError) as error:
                raise SystemExit("BLOCKED_ANSWER_NODE_PROJECTION") from error
            lineage_ids = [str(value) for value in hypothesis["identity_lineage"]["node_ids"]]
            if set(lineage_ids) != set(route_ids):
                raise SystemExit("BLOCKED_ANSWER_IDENTITY_LINEAGE_DISAGREEMENT")
            focal = str(hypothesis["focal_claim"]["focal_object_id"])
            entries = {str(row["identity"]) for row in hypothesis["entry_claims"]}
            if len(route_ids) == 1 and route_ids[0] == focal:
                shape = "FOCAL_ONLY"
            elif len(route_ids) == 2 and focal in route_ids and bool(entries & set(route_ids)):
                shape = "SOURCE_PLUS_FOCAL"
            else:
                shape = "BROADER"
            event_ids = [str(semantic["event_uuid"]).lower()]
            row = {
                "work_order": WORK_ORDER, "hypothesis_id": hypothesis["hypothesis_id"],
                "partition": partition, "completeness": hypothesis["completeness_status"],
                "answer_signature_fields": sorted(semantic), "answer_node_index_ids": route_ids,
                "answer_node_entity_uuids": answer_uuids, "answer_event_uuids": event_ids,
                "answer_event_type": semantic["event_type"], "answer_direction": semantic["direction"],
                "answer_nodes_subset_declaration_surface": set(answer_uuids) <= declared_partition,
                "answer_shape": shape, "identity_lineage_node_index_ids": lineage_ids,
                "answer_vs_identity_lineage": "MATCH", "canonical_answer_signature_sha256": hypothesis["canonical_answer_signature_sha256"],
                "gt_read": False,
            }
            hypothesis_rows.append(row)
            answer_by_id[hypothesis["hypothesis_id"]] = set(answer_uuids)
            events_by_id[hypothesis["hypothesis_id"]] = set(event_ids)
            index_by_id[hypothesis["hypothesis_id"]] = route_ids
            shapes.add(shape)
    hypothesis_rows.sort(key=lambda row: row["hypothesis_id"])
    if len(hypothesis_rows) != 12 or any(row["completeness"] != "COMPLETE" for row in hypothesis_rows):
        raise SystemExit("BLOCKED_HYPOTHESIS_CENSUS")

    pairwise_rows = []
    for partition in PARTITIONS:
        for relation in activation["partitions"][partition]["relations"]:
            ids = relation["ordered_hypothesis_ids"]
            left, right = answer_by_id[ids[0]], answer_by_id[ids[1]]
            pairwise_rows.append({
                "partition": partition, "hypothesis_ids": ids, "primary_relation": relation["primary_relation"],
                "precedence": relation["precedence"], "left_answer_nodes": sorted(left),
                "right_answer_nodes": sorted(right), "answer_node_sets_equal": left == right,
                "answer_event_sets_equal": events_by_id[ids[0]] == events_by_id[ids[1]],
                "effect_on_answer_nodes": "NO_NODE_COVERAGE_CHANGE_ROUTE_EVENT_ORDER_ONLY" if left == right else "MEMBER_NODE_SETS_DIFFER",
            })
    pairwise_rows.sort(key=lambda row: (row["partition"], row["hypothesis_ids"]))
    if len(pairwise_rows) != 13:
        raise SystemExit("BLOCKED_PAIRWISE_CENSUS")
    pairwise = {"work_order": WORK_ORDER, "n_pairwise": len(pairwise_rows), "rows": pairwise_rows,
                "pairwise_objects_emit_new_nodes": False, "gt_read": False, "status": "COMPLETE"}

    competition_rows = []
    all_competition_node_equivalent = True
    for partition in PARTITIONS:
        for competition in activation["partitions"][partition]["competition_sets"]:
            member_ids = competition["member_hypothesis_ids"]
            member_sets = [answer_by_id[value] for value in member_ids]
            member_events = [events_by_id[value] for value in member_ids]
            equivalent = all(value == member_sets[0] for value in member_sets[1:])
            all_competition_node_equivalent &= equivalent
            competition_rows.append({
                "partition": partition, "competition_set_id": competition["competition_set_id"],
                "member_hypothesis_ids": member_ids,
                "member_answer_node_sets": {value: sorted(answer_by_id[value]) for value in member_ids},
                "answer_node_union": sorted(set().union(*member_sets)),
                "answer_node_intersection": _intersection(member_sets),
                "member_answer_node_sets_equal": equivalent,
                "member_event_sets_distinct": len({tuple(sorted(value)) for value in member_events}) > 1,
                "coverage_effect": "NODE_EQUIVALENT_ROUTE_EVENT_CHOICE_ONLY" if equivalent else "NODE_COVERAGE_VARIES",
            })
    competition_rows.sort(key=lambda row: row["partition"])
    if len(competition_rows) != 4:
        raise SystemExit("BLOCKED_COMPETITION_CENSUS")
    competition = {"work_order": WORK_ORDER, "n_competition_sets": len(competition_rows),
                   "all_competition_member_node_sets_equal": all_competition_node_equivalent,
                   "rows": competition_rows, "gt_read": False, "status": "COMPLETE"}

    winner_rows = []
    winner_nodes: set[str] = set()
    for partition in PARTITIONS:
        part = activation["partitions"][partition]
        winner_id = part["resolved_hypothesis_id"]
        if part["resolved_hypothesis"]["hypothesis_id"] != winner_id or winner_id not in answer_by_id:
            raise SystemExit("BLOCKED_RESOLUTION_LINEAGE")
        nodes, events = answer_by_id[winner_id], events_by_id[winner_id]
        winner_nodes.update(nodes)
        winner_rows.append({"partition": partition, "winner_hypothesis_id": winner_id,
                            "answer_node_index_ids": index_by_id[winner_id],
                            "answer_node_entity_uuids": sorted(nodes), "answer_event_uuids": sorted(events),
                            "resolution_source_match": True})
    resolution = {"work_order": WORK_ORDER, "n_resolutions": len(winner_rows), "rows": winner_rows,
                  "unique_winner_answer_nodes": sorted(winner_nodes), "gt_read": False, "status": "COMPLETE"}

    projection_rows = []
    projection_nodes: set[str] = set()
    projection_events: set[str] = set()
    for partition in PARTITIONS:
        projected = activation["projected_outputs"][partition]
        arm = arm_v["partitions"][partition]
        nodes = set(arm["selected_subgraph"]["nodes"])
        events = {row["event_uuid"] for row in arm["selected_subgraph"]["edges"]}
        expected_nodes = {projected["source_canonical_entity_uuid"], projected["focal_canonical_entity_uuid"]}
        expected_events = {projected["canonical_event_uuid"]}
        if nodes != expected_nodes or events != expected_events or arm["resolved_hypothesis_id"] != projected["resolved_hypothesis_id"]:
            raise SystemExit("BLOCKED_FINAL_PROJECTION_LINEAGE")
        projection_nodes.update(nodes)
        projection_events.update(events)
        projection_rows.append({"partition": partition, "resolved_hypothesis_id": projected["resolved_hypothesis_id"],
                                "projection_node_uuids": sorted(nodes), "projection_event_uuids": sorted(events),
                                "va2r_vs_mb3": "MATCH", "projection_shape": "SOURCE_PLUS_FOCAL_ONE_EVENT"})
    projection = {"work_order": WORK_ORDER, "n_final_projections": len(projection_rows), "rows": projection_rows,
                  "n_unique_final_projection_nodes": len(projection_nodes),
                  "n_unique_final_projection_events": len(projection_events),
                  "unique_final_projection_nodes": sorted(projection_nodes),
                  "unique_final_projection_events": sorted(projection_events),
                  "gt_read": False, "status": "COMPLETE"}

    hypothesis_nodes = set().union(*answer_by_id.values())
    competition_nodes = set().union(*(set(row["answer_node_union"]) for row in competition_rows))
    classified = _classification(declaration_nodes, hypothesis_nodes, winner_nodes, projection_nodes,
                                 shapes, all_competition_node_equivalent)
    classification = {
        "work_order": WORK_ORDER, "bottleneck_classification": classified["primary"],
        "first_stage_where_declaration_nodes_cease_to_be_emittable_answers": classified["first_stage"],
        "first_stage_interpretation": "FIRST_SEMANTIC_CONSTRAINT_STAGE",
        "decisive_predicates": classified["decisive_predicates"], "secondary_classifications": classified["secondary"],
        "classification_precedence_applied": True, "gt_read": False,
        "prospective_answer_or_projection_design_wo_requestable": classified["primary"] != "MIXED_OR_INCONCLUSIVE",
        "status": "SEALED_CLASSIFICATION_PENDING_MANIFEST",
    }
    q_answers = {
        "Q1": {"answer": "DECLARATION_NODES_IN_HYPOTHESIS_ANSWERS", "node_uuids": sorted(declaration_nodes & hypothesis_nodes),
               "excluded_declaration_node_uuids": sorted(declaration_nodes - hypothesis_nodes)},
        "Q2": {"answer": "CANONICAL_ROUTE_ENDPOINTS_WITH_SINGLE_EVENT",
               "n_hypotheses": len(hypothesis_rows),
               "answer_shape_counts": {shape: sum(row["answer_shape"] == shape for row in hypothesis_rows) for shape in sorted(shapes)}},
        "Q3": {"answer": "ONLY_ROUTE_EVENT_CHOICE" if all_competition_node_equivalent else "NODE_COVERAGE_VARIES",
               "all_competition_member_node_sets_equal": all_competition_node_equivalent},
        "Q4": {"answer": "SOURCE_FOCAL_CONSTRAINED" if projection_nodes <= winner_nodes else "PROJECTION_INTRODUCES_OTHER_NODES",
               "projection_subset_or_equal_winners": projection_nodes <= winner_nodes},
        "Q5": {"answer": classified["primary"],
               "evidence_widened_but_answer_space_not_widened": classified["primary"] == "EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED"},
    }
    delta = {
        "work_order": WORK_ORDER, "stage_sets": {
            "D_declaration_nodes": sorted(declaration_nodes), "H_hypothesis_answer_nodes": sorted(hypothesis_nodes),
            "R_pairwise_annotated_nodes": sorted(hypothesis_nodes), "C_competition_member_nodes": sorted(competition_nodes),
            "W_winner_answer_nodes": sorted(winner_nodes), "P_final_projection_nodes": sorted(projection_nodes),
        },
        "cardinalities": {"D": len(declaration_nodes), "H": len(hypothesis_nodes), "R": len(hypothesis_nodes),
                          "C": len(competition_nodes), "W": len(winner_nodes), "P": len(projection_nodes)},
        "relations": {"H_subset_or_equal_D": hypothesis_nodes <= declaration_nodes, "H_equals_D": hypothesis_nodes == declaration_nodes,
                      "W_subset_or_equal_H": winner_nodes <= hypothesis_nodes, "P_subset_or_equal_W": projection_nodes <= winner_nodes},
        "lost_nodes": {"D_to_H": sorted(declaration_nodes - hypothesis_nodes),
                       "H_to_W": sorted(hypothesis_nodes - winner_nodes), "W_to_P": sorted(winner_nodes - projection_nodes)},
        "owner_questions": q_answers, "q1_q5_answered": True, "gt_read": False, "status": "COMPLETE",
    }
    contrast = {
        "work_order": WORK_ORDER, "is1_gate_sha256": PINS["IS1_GATE"][1], "vd2_gate_sha256": PINS["VD2_GATE"][1],
        "pre_qs1_dominant_loss": "INVESTIGATION_SLOT_ADMISSION",
        "post_qs1_residual_localization": classified["primary"],
        "qs1_pointless_claim": False, "history_rewritten": False, "gt_read": False, "status": "DESCRIPTIVE_ONLY",
    }
    objects: dict[str, Any] = {
        "declaration_node_census.json": declaration,
        "pairwise_effect_on_answer_nodes_report.json": pairwise,
        "competition_set_answer_space_report.json": competition,
        "resolution_winner_answer_report.json": resolution,
        "final_projection_node_event_census.json": projection,
        "declaration_vs_answer_vs_projection_delta.json": delta,
        "vd3_bottleneck_classification.json": classification,
        "vd3_vs_is1_vd2_bottleneck_shift_report.json": contrast,
    }
    artifacts = {name: canonical(value) for name, value in objects.items()}
    artifacts["hypothesis_answer_object_table.jsonl"] = jsonl(hypothesis_rows)
    return artifacts


def run_gt_blind(repo: Path, out: Path) -> None:
    if load(out / "phase0_freeze_manifest.json").get("status") != "FROZEN_PASS":
        raise SystemExit("PHASE0_NOT_FROZEN_PASS")
    seal_path = out / "gt_blind_funnel_classification_seal_manifest.json"
    if seal_path.exists() or any((out / name).exists() for name in ARTIFACTS):
        raise SystemExit("ENTRY_A_ALREADY_MATERIALIZED")
    first, second = build_artifacts(repo), build_artifacts(repo)
    if set(first) != set(ARTIFACTS) or set(second) != set(ARTIFACTS):
        raise SystemExit("BLOCKED_FUNNEL_ARTIFACT_SET")
    if any(first[name] != second[name] for name in ARTIFACTS):
        raise SystemExit("BLOCKED_ENTRY_A_DUAL_GENERATION_MISMATCH")
    generation_a, generation_b = out / "entry_a_generation_a", out / "entry_a_generation_b"
    generation_a.mkdir(parents=True, exist_ok=False)
    generation_b.mkdir(parents=True, exist_ok=False)
    for name in ARTIFACTS:
        (generation_a / name).write_bytes(first[name])
        (generation_b / name).write_bytes(second[name])
        (out / name).write_bytes(first[name])
    source_path = Path(__file__).resolve()
    rows = []
    for name in ARTIFACTS:
        rows.append({"path": name, "sha256": sha(out / name),
                     "generation_a_sha256": sha(generation_a / name),
                     "generation_b_sha256": sha(generation_b / name), "status": "MATCH"})
    write(seal_path, {
        "work_order": WORK_ORDER, "entry_a_source_path": str(source_path.relative_to(repo)).replace("\\", "/"),
        "entry_a_source_sha256": sha(source_path), "n_artifacts": len(rows), "rows": rows,
        "dual_generation": "MATCH", "gt_read": False, "entry_a_reentry_allowed": False,
        "classification_sealed_before_overlay": True, "status": "SEALED",
    })


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("phase0", "gt-blind"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    {"phase0": phase0, "gt-blind": run_gt_blind}[args.action](repo, out)
    print(json.dumps({"work_order": WORK_ORDER, "action": args.action, "status": "COMPLETE"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
