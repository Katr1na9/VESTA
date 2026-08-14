from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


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


def forbidden_key_hits(value: Any, path: str = "$") -> list[str]:
    forbidden = ("ground_truth", "evaluator_only", "y_true", "malicious", "benign")
    hits: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if any(token in key.lower() for token in forbidden):
                hits.append(f"{path}.{key}")
            hits.extend(forbidden_key_hits(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            hits.extend(forbidden_key_hits(child, f"{path}[{index}]"))
    return hits


def expected_query_mindiff(a: str, b: str, definition: dict[str, Any]) -> dict[str, Any]:
    def exclusive(value: str) -> dict[str, Any]:
        if value == "ANCHOR_DIRECT_EVENT_REQUIRED":
            return {"Q.ANCHOR_EVENT_UUID": definition["anchor_event_uuid"], "Q.DEPENDENCY_RELATION": "DIRECT_BY_REGISTERED_ANCHOR_EVENT", "Q.DIRECT_EVENT_UUID_SET": [definition["anchor_event_uuid"]]}
        if value == "ALT_OTHER_DIRECT_EVENT":
            return {"Q.ANCHOR_EVENT_UUID": "EXCLUDED_FROM_OTHER_DIRECT_SELECTOR", "Q.DEPENDENCY_RELATION": "DIRECT_BY_NON_ANCHOR_EVENT", "Q.DIRECT_EVENT_UUID_SET": "REGISTERED_NON_ANCHOR_DIRECT_EVENTS"}
        return {"Q.DEPENDENCY_RELATION": "VIA_EXACTLY_ONE_INTERMEDIATE", "Q.VIA_MEDIATOR_SET": "REGISTERED_DEPTH_TWO_MEDIATORS"}
    ea, eb = exclusive(a), exclusive(b)
    return {"a": ea, "b": eb, "observable": sorted(set(ea).union(eb))}


def binding(claim: dict[str, Any], key: str) -> str:
    value = claim.get(key) or {}
    return f"{value.get('entity_type', 'UNKNOWN')}::{value.get('value', 'UNKNOWN')}"


def expected_component_exclusive(value: str, config: dict[str, Any], claims: list[dict[str, Any]]) -> dict[str, Any]:
    nodes = {row["node_id"]: row for row in config.get("cti_nodes", [])}
    claim_by_id = {row["claim_id"]: row for row in claims}
    node = nodes[value]
    rows = [claim_by_id[cid] for cid in node.get("required_claim_ids", []) if cid in claim_by_id]
    relations = sorted(f"{row['source']}->{row['target']}" for row in config.get("cti_edges", []) if row.get("source") == value or row.get("target") == value)
    return {
        "C.REQUIRED_CLAIM_ID_SET": sorted(node.get("required_claim_ids", [])),
        "C.STAGE": node.get("stage"),
        "C.CLAIM_TYPE_SET": sorted({row.get("claim_type", "UNKNOWN") for row in rows}),
        "C.SOURCE_TYPE_SET": sorted({row.get("source_type", "UNKNOWN") for row in rows}),
        "C.SOURCE_POINTER_SET": sorted(f"{row.get('source_pointer', {}).get('artifact_id')}::{row.get('source_pointer', {}).get('record_id')}" for row in rows),
        "C.SUBJECT_BINDING_SET": sorted({binding(row, "subject") for row in rows}),
        "C.OBJECT_BINDING_SET": sorted({binding(row, "object") for row in rows}),
        "C.DEPENDENCY_RELATION": relations,
    }


def query_status(definition: dict[str, Any], edges: list[dict[str, Any]]) -> list[str]:
    in_window = [row for row in edges if definition["time_start_nanos"] <= row["timestamp_nanos"] <= definition["time_end_nanos"]]
    by_uuid = {row["event_uuid"]: row for row in in_window}
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in in_window:
        outgoing[row["source_entity_uuid"]].append(row)
    seed, terminal, anchor = definition["seed_entity_uuid"], definition["terminal_entity_uuid"], definition["anchor_event_uuid"]
    anchor_row = by_uuid.get(anchor)
    support = bool(anchor_row and anchor_row["source_entity_uuid"] == seed and anchor_row["destination_entity_uuid"] == terminal)
    direct = [row for row in outgoing.get(seed, []) if row["destination_entity_uuid"] == terminal and row["event_uuid"] != anchor]
    via = []
    for first in outgoing.get(seed, []):
        mediator = first["destination_entity_uuid"]
        if mediator in {seed, terminal}:
            continue
        for second in outgoing.get(mediator, []):
            if second["destination_entity_uuid"] == terminal and (first["timestamp_nanos"], first["event_uuid"]) <= (second["timestamp_nanos"], second["event_uuid"]):
                via.append(1)
    values = []
    if support:
        values.append("ANCHOR_DIRECT_EVENT_REQUIRED")
    if direct:
        values.append("ALT_OTHER_DIRECT_EVENT")
    if via:
        values.append("ALT_VIA_ONE_INTERMEDIATE")
    return sorted(values)


def expected_label(predicates: dict[str, Any]) -> str:
    if predicates["n_observable_mindiff_predicates"] == 0:
        return "NO_KNOWN_DISTINGUISHING_ACTION"
    if predicates["all_catalog_actions_enumerated"] and not predicates["exists_observation_that_can_shrink_SAT_set"]:
        return "UNRESOLVABLE_UNDER_CATALOG"
    if predicates["n_legal_readonly_actions"] == 0:
        return "DISTINGUISHABLE_BUT_INFEASIBLE"
    if predicates["exists_observation_that_can_shrink_SAT_set"] and predicates["n_legal_readonly_actions"] == 1:
        return "ACTIONABLE_SINGLE_ACTION"
    if predicates["exists_observation_that_can_shrink_SAT_set"] and predicates["n_legal_readonly_actions"] >= 2 and predicates["distinct_outcome_partitions"] >= 2 and predicates["costs_differ_or_order_dependency"] and predicates["actions_truth_blind"]:
        return "ACTIONABLE_MULTI_ACTION"
    return "DISTINGUISHABLE_BUT_INFEASIBLE"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--result-root", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    repo = Path(args.repo)
    result = Path(args.result_root)
    r12 = repo / "09-experiments/results/VESTA_R12_CLOSED_SCOPE_CERTIFIED_STOP_EXECUTION_v0.1"
    r11 = repo / "09-experiments/results/VESTA_R11_CLOSED_SCOPE_SUFFICIENCY_CENSUS_v0.1"
    b9 = repo / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1"
    raw = repo / "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl"
    catalog = load(repo / "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1/action_catalog.json")

    adj = {row["candidate_id"]: row for row in load_jsonl(r12 / "per_card_stop_adjudication.jsonl")}
    sol = {row["candidate_id"]: row for row in load_jsonl(r12 / "per_card_solver_witness_report.jsonl")}
    cards = {row["candidate_id"]: row for row in load_jsonl(r11 / "closed_scope_candidate_cards.jsonl")}
    units = {row["unit_id"]: row for row in load(b9 / "unit_registry.json")["units"]}
    edges = load_jsonl(raw)
    rehydration = {row["candidate_id"]: row for row in load_jsonl(result / "per_card_sat_rehydration.jsonl")}
    ce_rows = load_jsonl(result / "per_card_ce_pairs.jsonl")
    mindiffs = load_jsonl(result / "per_card_mindiff.jsonl")
    action_maps = {row["candidate_id"]: row for row in load_jsonl(result / "per_card_action_map.jsonl")}
    predicate_rows = {row["candidate_id"]: row for row in load_jsonl(result / "per_card_actionability_predicates.jsonl")}
    labels = {row["candidate_id"]: row for row in load_jsonl(result / "per_card_label.jsonl")}

    checks: list[dict[str, Any]] = []
    ce_by_card: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in ce_rows:
        ce_by_card[row["candidate_id"]].append(row)
    md_by_pair = {(row["candidate_id"], row["candidate_a"], row["candidate_b"]): row for row in mindiffs}

    for card_id in sorted(adj):
        sat = sorted(adj[card_id]["SAT_candidates"])
        rehydrate_ok = rehydration[card_id]["SAT_set"] == sat == sorted(sol[card_id]["SAT_candidates"])
        expected_pairs = sorted(itertools.combinations(sat, 2))
        observed_pairs = sorted((row["candidate_a"], row["candidate_b"]) for row in ce_by_card[card_id])
        pair_ok = expected_pairs == observed_pairs
        mindiff_ok = True
        for a, b in expected_pairs:
            row = md_by_pair[(card_id, a, b)]
            if cards[card_id]["readiness"] == "QUERY_LEVEL_READY":
                definition = units[cards[card_id]["source_unit_id"]]["definition"]
                expected = expected_query_mindiff(a, b, definition)
                mindiff_ok = mindiff_ok and row["exclusive_predicates_A"] == expected["a"] and row["exclusive_predicates_B"] == expected["b"] and row["observable_predicate_ids"] == expected["observable"]
            else:
                case_root = repo / "09-experiments/real_cases" / cards[card_id]["source_case_id"]
                config, claims = load(case_root / "case_config.json"), load(case_root / "evidence_claims.json")
                ea = expected_component_exclusive(a, config, claims)
                eb = expected_component_exclusive(b, config, claims)
                expected_obs = sorted(key for key in set(ea).union(eb) if ea.get(key) != eb.get(key))
                mindiff_ok = mindiff_ok and row["exclusive_predicates_A"] == ea and row["exclusive_predicates_B"] == eb and row["observable_predicate_ids"] == expected_obs
            without_hash = {key: value for key, value in row.items() if key != "mindiff_sha256"}
            mindiff_ok = mindiff_ok and row["mindiff_sha256"] == object_hash(without_hash)

        if cards[card_id]["readiness"] == "QUERY_LEVEL_READY":
            actual_sat = [value for value in query_status(units[cards[card_id]["source_unit_id"]]["definition"], edges) if value in sat]
        else:
            case_root = repo / "09-experiments/real_cases" / cards[card_id]["source_case_id"]
            config, claims = load(case_root / "case_config.json"), load(case_root / "evidence_claims.json")
            nodes = {row["node_id"]: row for row in config.get("cti_nodes", [])}
            claim_ids = {row["claim_id"] for row in claims}
            actual_sat = sorted(value for value in sat if set(nodes[value].get("required_claim_ids", [])).issubset(claim_ids))
        actions = action_maps[card_id]["actions"]
        legal = [row for row in actions if row["legal_readonly"]]
        action_outcomes_ok = all(row["remaining_sat_set"] == sorted(actual_sat) for row in legal)
        recomputed = {
            "n_ce_sat_candidates": len(sat),
            "n_ce_pairs": len(expected_pairs),
            "n_observable_mindiff_predicates": len(set().union(*(set(md_by_pair[(card_id, a, b)]["observable_predicate_ids"]) for a, b in expected_pairs))),
            "n_legal_readonly_actions": len(legal),
            "distinct_outcome_partitions": len({row["outcome_partition_sha256"] for row in legal if row["outcome_partition_sha256"]}),
            "costs_differ_or_order_dependency": len({row["cost_units"] for row in legal}) >= 2,
            "exists_observation_that_can_shrink_SAT_set": any(len(row["remaining_sat_set"]) < len(sat) for row in legal),
            "actions_truth_blind": not forbidden_key_hits(catalog),
            "all_catalog_actions_enumerated": True,
        }
        observed_predicates = {key: value for key, value in predicate_rows[card_id].items() if key not in {"candidate_id", "shrinking_action_ids"}}
        predicates_ok = recomputed == observed_predicates
        label_ok = labels[card_id]["label"] == expected_label(recomputed)
        checks.append({"candidate_id": card_id, "rehydration_match": rehydrate_ok, "ce_pair_enumeration_match": pair_ok, "mindiff_commitments_match": mindiff_ok, "action_outcomes_match": action_outcomes_ok, "actionability_predicates_match": predicates_ok, "label_match": label_ok, "status": "PASS" if all((rehydrate_ok, pair_ok, mindiff_ok, action_outcomes_ok, predicates_ok, label_ok)) else "FAIL"})

    report = {
        "schema_version": "vesta.r21.independent-auditor-report.v0.1",
        "issuer_module_imported": False,
        "evaluator_label_read": False,
        "card_count": len(checks),
        "ce_pair_count": len(ce_rows),
        "checks": checks,
        "truth_blind_catalog": not forbidden_key_hits(catalog),
        "all_cards_pass": all(row["status"] == "PASS" for row in checks),
    }
    report["status"] = "PASS" if report["all_cards_pass"] and report["truth_blind_catalog"] and len(checks) == 16 else "FAIL"
    write_json(Path(args.output), report)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
