from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-vd3-mb3-qs1-zero-hit-answer-space-vs-declaration-surface-diagnosis-v0.1"
RESULT_NAME = "VESTA_PIDS_VD3_MB3_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSIS_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
MB3 = "09-experiments/results/VESTA_PIDS_MB3_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA2R_v0.1"
VA2R = "09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1"
QS1 = "09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
SNAPSHOT_SHA = "b219817d54069331d42285498da66cfa71f6ffe483ae37dcaa0df53a0d510d8a"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def binding(path: Path) -> dict[int, str]:
    if sha(path) != BINDING_SHA:
        raise SystemExit("BINDING_PIN_MISMATCH")
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        rows[int(row["index_id"])] = str(row["canonical_entity_uuid"]).lower()
    return rows


def check(checks: list[tuple[str, bool]], name: str, value: bool) -> None:
    checks.append((name, bool(value)))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    activation = load(repo / VA2R / "activation_run_a.json")
    arm_v = load(repo / MB3 / "arm_v_output.json")
    census = load(repo / QS1 / "qs1_aggregate_surface_census.json")
    mapping = binding(repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl")
    seal = load(out / "gt_blind_funnel_classification_seal_manifest.json")
    delta = load(out / "declaration_vs_answer_vs_projection_delta.json")
    classification = load(out / "vd3_bottleneck_classification.json")
    overlay = load(out / "gt_overlay_why_zero_hit_report.json")
    overlay_rows = load_jsonl(out / "gt_overlay_declaration_answer_projection_table.jsonl")
    snapshot_path = repo / MB3 / "evaluator_ground_truth_snapshot.json"
    snapshot = load(snapshot_path)
    checks: list[tuple[str, bool]] = []

    check(checks, "ENTRY_PINS_MATCH", load(out / "entry_pin_validation.json")["n_mismatch"] == 0)
    check(checks, "PHASE0_PASS", load(out / "phase0_freeze_manifest.json")["status"] == "FROZEN_PASS")
    check(checks, "SEAL_DUAL_GENERATION", seal["dual_generation"] == "MATCH")
    check(checks, "SEAL_GT_READ_FALSE", seal["gt_read"] is False)
    artifact_matches = all(sha(out / row["path"]) == row["sha256"] for row in seal["rows"])
    check(checks, "SEALED_ARTIFACT_HASHES", artifact_matches)
    check(checks, "ENTRY_A_SOURCE_HASH", sha(repo / seal["entry_a_source_path"]) == seal["entry_a_source_sha256"])
    check(checks, "PRE_OVERLAY_SEAL_MATCH", load(out / "overlay_input_seal_verification.json")["status"] == "MATCH")
    check(checks, "POST_OVERLAY_SEAL_MATCH", load(out / "post_overlay_seal_preservation.json")["status"] == "MATCH")

    d = {str(value).lower() for value in census["declaration_node_uuids"]}
    h: set[str] = set()
    w: set[str] = set()
    c: set[str] = set()
    shapes: set[str] = set()
    hypothesis_count = 0
    pairwise_count = 0
    competition_count = 0
    all_competition_equal = True
    answer_by_id: dict[str, set[str]] = {}
    for partition in PARTITIONS:
        part = activation["partitions"][partition]
        hypothesis_count += len(part["hypotheses"])
        pairwise_count += len(part["relations"])
        competition_count += len(part["competition_sets"])
        for hypothesis in part["hypotheses"]:
            semantic = hypothesis["canonical_answer_signature"]["question_specific_semantic_answer"]
            route_ids = [str(value) for value in semantic["route_node_ids"]]
            uuids = {mapping[int(value)] for value in route_ids}
            lineage = {str(value) for value in hypothesis["identity_lineage"]["node_ids"]}
            check(checks, f"LINEAGE_{hypothesis['hypothesis_id']}", lineage == set(route_ids))
            focal = str(hypothesis["focal_claim"]["focal_object_id"])
            entries = {str(row["identity"]) for row in hypothesis["entry_claims"]}
            shape = "FOCAL_ONLY" if len(route_ids) == 1 and route_ids[0] == focal else (
                "SOURCE_PLUS_FOCAL" if len(route_ids) == 2 and focal in route_ids and bool(entries & set(route_ids)) else "BROADER")
            shapes.add(shape)
            answer_by_id[hypothesis["hypothesis_id"]] = uuids
            h.update(uuids)
        for competition in part["competition_sets"]:
            member_sets = [answer_by_id[value] for value in competition["member_hypothesis_ids"]]
            equivalent = all(value == member_sets[0] for value in member_sets[1:])
            all_competition_equal &= equivalent
            c.update(set().union(*member_sets))
        winner = part["resolved_hypothesis_id"]
        check(checks, f"WINNER_{partition}", part["resolved_hypothesis"]["hypothesis_id"] == winner)
        w.update(answer_by_id[winner])
    p: set[str] = set()
    final_events: set[str] = set()
    for partition in PARTITIONS:
        projected = activation["projected_outputs"][partition]
        arm = arm_v["partitions"][partition]
        nodes = set(arm["selected_subgraph"]["nodes"])
        events = {row["event_uuid"] for row in arm["selected_subgraph"]["edges"]}
        check(checks, f"PROJECTION_{partition}", nodes == {projected["source_canonical_entity_uuid"], projected["focal_canonical_entity_uuid"]}
              and events == {projected["canonical_event_uuid"]})
        p.update(nodes)
        final_events.update(events)

    check(checks, "D_COUNT_6", len(d) == 6)
    check(checks, "H_COUNT", len(h) == delta["cardinalities"]["H"])
    check(checks, "C_COUNT", len(c) == delta["cardinalities"]["C"])
    check(checks, "W_COUNT", len(w) == delta["cardinalities"]["W"])
    check(checks, "P_COUNT", len(p) == delta["cardinalities"]["P"])
    check(checks, "HYPOTHESIS_COUNT_12", hypothesis_count == 12)
    check(checks, "PAIRWISE_COUNT_13", pairwise_count == 13)
    check(checks, "COMPETITION_COUNT_4", competition_count == 4)
    check(checks, "STAGE_D", d == set(delta["stage_sets"]["D_declaration_nodes"]))
    check(checks, "STAGE_H", h == set(delta["stage_sets"]["H_hypothesis_answer_nodes"]))
    check(checks, "STAGE_C", c == set(delta["stage_sets"]["C_competition_member_nodes"]))
    check(checks, "STAGE_W", w == set(delta["stage_sets"]["W_winner_answer_nodes"]))
    check(checks, "STAGE_P", p == set(delta["stage_sets"]["P_final_projection_nodes"]))
    expected_primary = (
        "PROJECTION_ABI_DROPS_ANSWER_NODES_PRESENT_IN_HYPOTHESES" if p < w else
        "ANSWER_SPACE_WIDENED_BUT_RESOLUTION_COLLAPSED_TO_NARROW_WINNER" if w < h and d <= h else
        "EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED" if h <= d and shapes <= {"FOCAL_ONLY", "SOURCE_PLUS_FOCAL"}
        and "BROADER" not in shapes and w <= h and p <= h else
        "COMPETITION_ONLY_PERMUTES_EQUIVALENT_NARROW_ROUTES" if all_competition_equal else "MIXED_OR_INCONCLUSIVE"
    )
    expected_stage = {"PROJECTION_ABI_DROPS_ANSWER_NODES_PRESENT_IN_HYPOTHESES": "FINAL_PROJECTION",
                      "ANSWER_SPACE_WIDENED_BUT_RESOLUTION_COLLAPSED_TO_NARROW_WINNER": "RESOLUTION",
                      "EVIDENCE_WIDENED_BUT_ANSWER_SPACE_NOT_WIDENED": "HYPOTHESIS_CONSTRUCTION"}.get(expected_primary)
    check(checks, "CLASSIFICATION_REPLAY", classification["bottleneck_classification"] == expected_primary)
    check(checks, "FIRST_STAGE_REPLAY", classification["first_stage_where_declaration_nodes_cease_to_be_emittable_answers"] == expected_stage)
    check(checks, "Q1_Q5_ANSWERED", delta["q1_q5_answered"] is True)
    check(checks, "NARROW_SHAPES_ONLY", shapes <= {"FOCAL_ONLY", "SOURCE_PLUS_FOCAL"} and "BROADER" not in shapes)
    check(checks, "COMPETITION_NODE_EQUIVALENT", all_competition_equal)

    truth = {str(value).lower() for value in snapshot["gt_node_uuids"]}
    check(checks, "SNAPSHOT_PIN", sha(snapshot_path) == SNAPSHOT_SHA)
    check(checks, "GT_COUNT_72", len(truth) == 72)
    check(checks, "OVERLAY_ZERO_INTERSECTION", not (p & truth) and overlay["n_final_projection_gt_hits"] == 0)
    expected_overlay = {row["canonical_entity_uuid"]: row for row in overlay_rows}
    check(checks, "OVERLAY_ROW_COUNT", len(expected_overlay) == len(d) == 6)
    overlay_membership = all(
        expected_overlay[node]["in_hypothesis_answers"] == (node in h)
        and expected_overlay[node]["in_winners"] == (node in w)
        and expected_overlay[node]["in_final_projection"] == (node in p)
        and expected_overlay[node]["in_diagnostic_gt_node_set"] == (node in truth)
        for node in d
    )
    check(checks, "OVERLAY_MEMBERSHIP_REPLAY", overlay_membership)
    check(checks, "OVERLAY_DID_NOT_REVISE_CLASSIFICATION", overlay["classification_revised_by_overlay"] is False)
    check(checks, "NO_RULE_REWRITE", overlay["answer_or_projection_rules_rewritten"] is False)
    check(checks, "NO_SURFACE_EXPANSION", overlay["surface_expanded"] is False)
    check(checks, "NO_SUPERIORITY", overlay["superiority_authorized"] is False)

    rows = [{"check_id": name, "status": "MATCH" if value else "MISMATCH"} for name, value in checks]
    report = {
        "work_order": WORK_ORDER, "verifier": "INDEPENDENT_NO_ENTRY_A_OR_ENTRY_B_IMPORT",
        "entry_a_imported": False, "entry_b_imported": False, "evaluator_invoked": False,
        "replayed_stage_cardinalities": {"D": len(d), "H": len(h), "R": len(h), "C": len(c), "W": len(w), "P": len(p)},
        "replayed_classification": expected_primary, "replayed_first_stage": expected_stage,
        "n_checks": len(rows), "n_match": sum(row["status"] == "MATCH" for row in rows),
        "n_mismatch": sum(row["status"] != "MATCH" for row in rows), "checks": rows,
    }
    report["status"] = "MATCH" if report["n_mismatch"] == 0 else "MISMATCH"
    (out / "independent_verifier_report.json").write_bytes(canonical(report))
    print(json.dumps({"work_order": WORK_ORDER, "n_checks": report["n_checks"],
                      "status": report["status"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
