from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PRIORITY = [
    "UNRESOLVABLE_UNDER_FROZEN_CORPUS",
    "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY",
    "DISTINGUISHABLE_BUT_INFEASIBLE",
    "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING",
    "DISTINGUISHING_ACTION_FEASIBLE_WITH_COST",
]


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def object_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def independent_label(p1: bool, p2: bool, p3: bool, p4: bool, p5: bool, p6: bool, access_blocked: bool = False) -> str:
    if not p2 and p6:
        return "UNRESOLVABLE_UNDER_FROZEN_CORPUS"
    if p1 and p2 and p3 and not p4 and p6:
        return "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY"
    if access_blocked and p1 and p2:
        return "DISTINGUISHABLE_BUT_INFEASIBLE"
    if p2 and (not p3 or p4):
        return "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING"
    if p2 and p5:
        return "DISTINGUISHING_ACTION_FEASIBLE_WITH_COST"
    return "DISTINGUISHABLE_BUT_INFEASIBLE"


def query_refs(definition: dict[str, Any], candidate: str, edges: list[dict[str, Any]]) -> list[Any]:
    rows = [row for row in edges if definition["time_start_nanos"] <= row["timestamp_nanos"] <= definition["time_end_nanos"]]
    seed, terminal, anchor = definition["seed_entity_uuid"], definition["terminal_entity_uuid"], definition["anchor_event_uuid"]
    if candidate == "ANCHOR_DIRECT_EVENT_REQUIRED":
        return [row for row in rows if row["event_uuid"] == anchor and row["source_entity_uuid"] == seed and row["destination_entity_uuid"] == terminal]
    if candidate == "ALT_OTHER_DIRECT_EVENT":
        return [row for row in rows if row["event_uuid"] != anchor and row["source_entity_uuid"] == seed and row["destination_entity_uuid"] == terminal]
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        outgoing[row["source_entity_uuid"]].append(row)
    witnesses = []
    for first in outgoing.get(seed, []):
        mediator = first["destination_entity_uuid"]
        if mediator in {seed, terminal}:
            continue
        for second in outgoing.get(mediator, []):
            if second["destination_entity_uuid"] == terminal and (first["timestamp_nanos"], first["event_uuid"]) <= (second["timestamp_nanos"], second["event_uuid"]):
                witnesses.append((mediator, first["event_uuid"], second["event_uuid"]))
    return witnesses


def component_refs(repo: Path, card: dict[str, Any], candidate: str) -> tuple[list[Any], bool]:
    case_root = repo / "09-experiments/real_cases" / card["source_case_id"]
    config, claims = load(case_root / "case_config.json"), load(case_root / "evidence_claims.json")
    nodes = {row["node_id"]: row for row in config.get("cti_nodes", [])}
    claim_by_id = {row["claim_id"]: row for row in claims}
    node = nodes.get(candidate)
    if not node:
        return [], False
    required = node.get("required_claim_ids", [])
    claim_rows = [claim_by_id[cid] for cid in required if cid in claim_by_id]
    relations = [row for row in config.get("cti_edges", []) if row.get("source") == candidate or row.get("target") == candidate]
    bundle = (
        [{"kind": "cti_node", "value": node}]
        + [{"kind": "claim", "value": row} for row in claim_rows]
        + [{"kind": "cti_edge", "value": row} for row in relations]
    )
    return bundle, bool(required) and len(claim_rows) == len(required)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--result-root", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    repo, result = Path(args.repo), Path(args.result_root)
    r21 = repo / "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1"
    r11 = repo / "09-experiments/results/VESTA_R11_CLOSED_SCOPE_SUFFICIENCY_CENSUS_v0.1"
    b9 = repo / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1"
    edges = load_jsonl(repo / "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl")
    units = {row["unit_id"]: row for row in load(b9 / "unit_registry.json")["units"]}
    cards = {row["candidate_id"]: row for row in load_jsonl(r11 / "closed_scope_candidate_cards.jsonl")}
    mindiffs = {(row["candidate_id"], row["pair_id"]): row for row in load_jsonl(r21 / "per_card_mindiff.jsonl")}
    ce_pairs = {(row["candidate_id"], row["pair_id"]): row for row in load_jsonl(r21 / "per_card_ce_pairs.jsonl")}
    action_maps = {row["candidate_id"]: row for row in load_jsonl(r21 / "per_card_action_map.jsonl")}
    predicates = {row["candidate_id"]: row for row in load_jsonl(r21 / "per_card_actionability_predicates.jsonl")}
    vocab = {row["predicate_id"] for row in load(r21 / "observable_predicate_vocabulary.json")["predicates"]}
    observed = {(row["candidate_id"], row["pair_id"]): row for row in load_jsonl(result / "per_pair_audit.jsonl")}
    checks = []
    for key in sorted(mindiffs):
        md, row = mindiffs[key], observed[key]
        card, action_map = cards[key[0]], action_maps[key[0]]
        exclusive = set(md["exclusive_predicates_A"]).union(md["exclusive_predicates_B"])
        p1 = exclusive.issubset(vocab)
        if card["readiness"] == "QUERY_LEVEL_READY":
            definition = units[card["source_unit_id"]]["definition"]
            refs_a, refs_b = query_refs(definition, md["candidate_a"], edges), query_refs(definition, md["candidate_b"], edges)
            valid_a, valid_b = bool(refs_a), bool(refs_b)
            p4 = False
        else:
            refs_a, valid_a = component_refs(repo, card, md["candidate_a"])
            refs_b, valid_b = component_refs(repo, card, md["candidate_b"])
            legal = [action for action in action_map["actions"] if action["legal_readonly"]]
            same_partition = len({action["outcome_partition_sha256"] for action in legal}) == 1
            candidate_keyed = any("candidate_projection" in json.dumps(action.get("observation_summary", {}), sort_keys=True) for action in legal)
            p4 = valid_a and valid_b and same_partition and not candidate_keyed
        p2 = valid_a and valid_b
        mapped = set().union(*(set(action["mapped_mindiff_predicate_ids"]) for action in action_map["actions"] if action["feasible"]))
        p3 = exclusive.issubset(mapped)
        p5 = False
        p6 = not predicates[key[0]]["exists_observation_that_can_shrink_SAT_set"] and all(md["candidate_a"] in action["remaining_sat_set"] and md["candidate_b"] in action["remaining_sat_set"] for action in action_map["actions"] if action["legal_readonly"])
        expected_label = independent_label(p1, p2, p3, p4, p5, p6)
        fields_match = all([
            row["P1_in_frozen_observable_vocabulary"] == p1,
            row["P2_backreferenced_bytes_exist_in_corpus"] == p2,
            row["P3_existing_action_reads_those_bytes"] == p3,
            row["P4_normalization_collapses_distinction"] == p4,
            row["P5_truth_blind_reproducible_new_action_definable"] == p5,
            row["P6_full_registered_corpus_still_tied"] == p6,
            row["label"] == expected_label,
            row["candidate_projection_A"]["backreference_sha256"] == object_hash(refs_a),
            row["candidate_projection_B"]["backreference_sha256"] == object_hash(refs_b),
            key in ce_pairs and ce_pairs[key]["conclusion_changing"],
        ])
        checks.append({"candidate_id": key[0], "pair_id": key[1], "P1": p1, "P2": p2, "P3": p3, "P4": p4, "P5": p5, "P6": p6, "expected_label": expected_label, "status": "PASS" if fields_match else "FAIL"})
    histogram = Counter(row["expected_label"] for row in checks)
    observed_hist = load(result / "label_histogram.json")["pair_label_histogram"]
    histogram_match = all(observed_hist.get(label, 0) == histogram.get(label, 0) for label in PRIORITY)
    layer = load(result / "mindiff_layer_registry.json")
    layer_match = layer["n_struct"] == 47 and layer["n_observable"] == sum(row["P1"] and row["P2"] for row in checks) and layer["n_actionable"] == 0
    hints = load(result / "route_hint_register.json")
    hints_match = (
        hints["HINT_R2E"] == ("PASS_READY_FOR_R2E_EQUIVALENCE_CHARTER" if histogram.get("OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY", 0) >= 24 else "NOT_INDICATED")
        and hints["HINT_R2A"] == ("PASS_READY_FOR_R2A_CATALOG_V2_CHARTER" if histogram.get("DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING", 0) + histogram.get("DISTINGUISHING_ACTION_FEASIBLE_WITH_COST", 0) >= 24 else "NOT_INDICATED")
        and hints["HINT_NEW_CAPTURE"] == ("PASS_READY_FOR_CORPUS_EXTENSION_CHARTER" if histogram.get("UNRESOLVABLE_UNDER_FROZEN_CORPUS", 0) >= 24 else "NOT_INDICATED")
        and not any(hints[key] for key in ("R2E_AUTHORIZED_BY_THIS_RESULT", "R2A_AUTHORIZED_BY_THIS_RESULT", "R23_AUTHORIZED_BY_THIS_RESULT", "R30_AUTHORIZED_BY_THIS_RESULT"))
    )
    report = {
        "schema_version": "vesta.r22.independent-auditor-report.v0.1",
        "issuer_module_imported": False,
        "evaluator_label_read": False,
        "pair_count": len(checks),
        "checks": checks,
        "histogram_match": histogram_match,
        "layer_registry_match": layer_match,
        "route_hints_match": hints_match,
        "all_pairs_pass": all(row["status"] == "PASS" for row in checks),
    }
    report["status"] = "PASS" if report["all_pairs_pass"] and histogram_match and layer_match and hints_match and len(checks) == 47 else "FAIL"
    write_json(Path(args.output), report)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
