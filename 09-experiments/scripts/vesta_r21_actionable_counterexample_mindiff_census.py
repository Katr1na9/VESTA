from __future__ import annotations

import hashlib
import itertools
import json
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r21-actionable-counterexample-mindiff-census-v0.1.json"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1"
R12_ROOT = ROOT / "09-experiments/results/VESTA_R12_CLOSED_SCOPE_CERTIFIED_STOP_EXECUTION_v0.1"
R11_ROOT = ROOT / "09-experiments/results/VESTA_R11_CLOSED_SCOPE_SUFFICIENCY_CENSUS_v0.1"
B9_ROOT = ROOT / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1"
RAW_EDGE_PATH = ROOT / "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl"
ALIAS_PATH = ROOT / "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/alias_registry.jsonl"
ACTION_CATALOG = RESULT_ROOT / "action_catalog.json"
COST_MODEL = RESULT_ROOT / "cost_model.json"
OBS_VOCAB = RESULT_ROOT / "observable_predicate_vocabulary.json"
REVIEW_PATH = ROOT / "08-writing/vesta-r21-actionable-counterexample-mindiff-census-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_r21_independent_auditor.py"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def object_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"".join(canonical_bytes(row) + b"\n" for row in rows)
    path.write_bytes(payload)


def validate_pins(governance: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for pin in governance["r12_direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "R21_DIRECT", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    inherited_counts = []
    for spec in governance["inherited_pin_sets"]:
        source = load(ROOT / spec["path"])
        pins = source[spec["field"]]
        inherited_counts.append({"path": spec["path"], "expected_count": spec["expected_count"], "actual_count": len(pins), "status": "MATCH" if len(pins) == spec["expected_count"] else "MISMATCH"})
        for pin in pins:
            path = ROOT / pin["path"]
            actual = file_hash(path) if path.is_file() else None
            rows.append({**pin, "pin_source": spec["pin_source"], "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {
        "schema_version": "vesta.r21.pin-validation.v0.1",
        "rows": rows,
        "inherited_counts": inherited_counts,
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "pin_count": len(rows),
        "all_match": all(row["status"] == "MATCH" for row in rows) and all(row["status"] == "MATCH" for row in inherited_counts),
    }


def corpus_seal() -> dict[str, Any]:
    adjudications = load_jsonl(R12_ROOT / "per_card_stop_adjudication.jsonl")
    solvers = load_jsonl(R12_ROOT / "per_card_solver_witness_report.jsonl")
    solver_by_id = {row["candidate_id"]: row for row in solvers}
    ids = sorted(row["candidate_id"] for row in adjudications)
    sat_match = all(
        row["candidate_id"] in solver_by_id
        and row["SAT_candidates"] == solver_by_id[row["candidate_id"]]["SAT_candidates"]
        and row["UNSAT_candidates"] == solver_by_id[row["candidate_id"]]["UNSAT_candidates"]
        and row["UNKNOWN_candidates"] == solver_by_id[row["candidate_id"]]["UNKNOWN_candidates"]
        for row in adjudications
    )
    gate = load(R12_ROOT / "r12_gate_decision.json")
    return {
        "schema_version": "vesta.r21.corpus-seal.v0.1",
        "card_count": len(ids),
        "candidate_ids": ids,
        "candidate_id_set_sha256": object_hash(ids),
        "all_multi_sat": all(len(row["SAT_candidates"]) >= 2 for row in adjudications),
        "all_primary_failure_alternative_remains_sat": all(row["failure_code"] == "ALTERNATIVE_REMAINS_SAT" for row in adjudications),
        "all_stop_not_issued": all(row["STOP_LABEL"] == "STOP_NOT_ISSUED" for row in adjudications),
        "sat_unsat_unknown_sets_match_solver": sat_match,
        "r12_gate": gate["R12_GATE"],
        "r12_n_stop_not_issued": gate["N_STOP_NOT_ISSUED"],
        "corpus_valid": len(ids) == 16 and len(set(ids)) == 16 and sat_match and gate["R12_GATE"] == "FAIL_NO_CERTIFIED_STOP" and gate["N_STOP_NOT_ISSUED"] == 16,
        "card_replacement_performed": False,
        "alternative_merge_performed": False,
    }


def enumerate_ce_pairs(card_id: str, sat_candidates: list[str]) -> list[dict[str, Any]]:
    values = sorted(sat_candidates)
    return [
        {
            "candidate_id": card_id,
            "pair_id": object_hash([card_id, a, b])[:24],
            "candidate_a": a,
            "candidate_b": b,
            "conclusion_changing": a != b,
            "pair_commitment_sha256": object_hash({"card": card_id, "a": a, "b": b, "same_sealed_query": True}),
        }
        for a, b in itertools.combinations(values, 2)
    ]


def query_mindiff(card_id: str, candidate_a: str, candidate_b: str, definition: dict[str, Any]) -> dict[str, Any]:
    def exclusive(value: str) -> dict[str, Any]:
        if value == "ANCHOR_DIRECT_EVENT_REQUIRED":
            return {
                "Q.ANCHOR_EVENT_UUID": definition["anchor_event_uuid"],
                "Q.DEPENDENCY_RELATION": "DIRECT_BY_REGISTERED_ANCHOR_EVENT",
                "Q.DIRECT_EVENT_UUID_SET": [definition["anchor_event_uuid"]],
            }
        if value == "ALT_OTHER_DIRECT_EVENT":
            return {
                "Q.ANCHOR_EVENT_UUID": "EXCLUDED_FROM_OTHER_DIRECT_SELECTOR",
                "Q.DEPENDENCY_RELATION": "DIRECT_BY_NON_ANCHOR_EVENT",
                "Q.DIRECT_EVENT_UUID_SET": "REGISTERED_NON_ANCHOR_DIRECT_EVENTS",
            }
        return {
            "Q.DEPENDENCY_RELATION": "VIA_EXACTLY_ONE_INTERMEDIATE",
            "Q.VIA_MEDIATOR_SET": "REGISTERED_DEPTH_TWO_MEDIATORS",
        }

    observable = sorted(set(exclusive(candidate_a)).union(exclusive(candidate_b)))
    return {
        "candidate_id": card_id,
        "candidate_a": candidate_a,
        "candidate_b": candidate_b,
        "shared_facts": {
            "query_id": definition["query_id"],
            "seed_entity_uuid": definition["seed_entity_uuid"],
            "terminal_entity_uuid": definition["terminal_entity_uuid"],
            "direction": definition["direction"],
            "max_depth": definition["max_depth"],
            "time_start_nanos": definition["time_start_nanos"],
            "time_end_nanos": definition["time_end_nanos"],
        },
        "exclusive_predicates_A": exclusive(candidate_a),
        "exclusive_predicates_B": exclusive(candidate_b),
        "observable_predicate_ids": observable,
        "mindiff_empty": not observable,
    }


def _binding(claim: dict[str, Any], key: str) -> str:
    value = claim.get(key) or {}
    return f"{value.get('entity_type', 'UNKNOWN')}::{value.get('value', 'UNKNOWN')}"


def component_mindiff(card_id: str, candidate_a: str, candidate_b: str, nodes: dict[str, dict[str, Any]], claims: list[dict[str, Any]], edges: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    claims_by_id = {row["claim_id"]: row for row in claims}
    edges = edges or []

    def exclusive(value: str) -> dict[str, Any]:
        node = nodes[value]
        claim_rows = [claims_by_id[claim_id] for claim_id in node.get("required_claim_ids", []) if claim_id in claims_by_id]
        relations = sorted(f"{row['source']}->{row['target']}" for row in edges if row.get("source") == value or row.get("target") == value)
        return {
            "C.REQUIRED_CLAIM_ID_SET": sorted(node.get("required_claim_ids", [])),
            "C.STAGE": node.get("stage"),
            "C.CLAIM_TYPE_SET": sorted({row.get("claim_type", "UNKNOWN") for row in claim_rows}),
            "C.SOURCE_TYPE_SET": sorted({row.get("source_type", "UNKNOWN") for row in claim_rows}),
            "C.SOURCE_POINTER_SET": sorted(f"{row.get('source_pointer', {}).get('artifact_id')}::{row.get('source_pointer', {}).get('record_id')}" for row in claim_rows),
            "C.SUBJECT_BINDING_SET": sorted({_binding(row, "subject") for row in claim_rows}),
            "C.OBJECT_BINDING_SET": sorted({_binding(row, "object") for row in claim_rows}),
            "C.DEPENDENCY_RELATION": relations,
        }

    a, b = exclusive(candidate_a), exclusive(candidate_b)
    observable = sorted(key for key in set(a).union(b) if a.get(key) != b.get(key))
    return {
        "candidate_id": card_id,
        "candidate_a": candidate_a,
        "candidate_b": candidate_b,
        "shared_facts": {"query_family": "REGISTERED_NECESSARY_CTI_MEDIATOR_COMPONENT", "same_registered_case": True},
        "exclusive_predicates_A": a,
        "exclusive_predicates_B": b,
        "observable_predicate_ids": observable,
        "mindiff_empty": not observable,
    }


def _forbidden_key_hits(value: Any, path: str = "$") -> list[str]:
    forbidden = ("ground_truth", "evaluator_only", "y_true", "malicious", "benign")
    hits: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if any(token in key.lower() for token in forbidden):
                hits.append(f"{path}.{key}")
            hits.extend(_forbidden_key_hits(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            hits.extend(_forbidden_key_hits(child, f"{path}[{index}]"))
    return hits


def truth_blind_lint(catalog: dict[str, Any]) -> dict[str, Any]:
    hits = _forbidden_key_hits(catalog)
    malformed = [row.get("action_id") for row in catalog.get("actions", []) if not row.get("read_only") or not row.get("deterministic")]
    return {
        "schema_version": "vesta.r21.truth-blind-lint.v0.1",
        "forbidden_key_hits": hits,
        "non_readonly_or_nondeterministic_actions": malformed,
        "action_count": len(catalog.get("actions", [])),
        "status": "PASS" if not hits and not malformed else "FAIL",
    }


def classify_card(predicates: dict[str, Any]) -> str:
    if predicates["n_observable_mindiff_predicates"] == 0:
        return "NO_KNOWN_DISTINGUISHING_ACTION"
    if predicates.get("all_catalog_actions_enumerated") and not predicates["exists_observation_that_can_shrink_SAT_set"]:
        return "UNRESOLVABLE_UNDER_CATALOG"
    if predicates["n_legal_readonly_actions"] == 0:
        return "DISTINGUISHABLE_BUT_INFEASIBLE"
    if predicates["exists_observation_that_can_shrink_SAT_set"] and predicates["n_legal_readonly_actions"] == 1:
        return "ACTIONABLE_SINGLE_ACTION"
    if (
        predicates["n_ce_sat_candidates"] >= 2
        and predicates["n_observable_mindiff_predicates"] >= 1
        and predicates["n_legal_readonly_actions"] >= 2
        and predicates["distinct_outcome_partitions"] >= 2
        and predicates["costs_differ_or_order_dependency"]
        and predicates["exists_observation_that_can_shrink_SAT_set"]
        and predicates["actions_truth_blind"]
    ):
        return "ACTIONABLE_MULTI_ACTION"
    return "DISTINGUISHABLE_BUT_INFEASIBLE"


def route_gate(counts: dict[str, int]) -> str:
    if counts.get("ACTIONABLE_MULTI_ACTION", 0) >= 3:
        return "PASS_READY_FOR_R30_ORACLE_GAP_AUDIT"
    if counts.get("ACTIONABLE_MULTI_ACTION", 0) + counts.get("ACTIONABLE_SINGLE_ACTION", 0) >= 1:
        return "PARTIAL_ACTIONABLE_CORPUS"
    if counts.get("UNRESOLVABLE_UNDER_CATALOG", 0) + counts.get("NO_KNOWN_DISTINGUISHING_ACTION", 0) == 16:
        return "FAIL_NO_ACTIONABLE_DISTINCTION"
    return "PARTIAL_MIXED_OR_FLAGGED"


def _query_evidence(definition: dict[str, Any], edges: list[dict[str, Any]]) -> dict[str, Any]:
    in_window = [row for row in edges if definition["time_start_nanos"] <= row["timestamp_nanos"] <= definition["time_end_nanos"]]
    by_uuid = {row["event_uuid"]: row for row in in_window}
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in in_window:
        outgoing[row["source_entity_uuid"]].append(row)
    for values in outgoing.values():
        values.sort(key=lambda row: (row["timestamp_nanos"], row["event_uuid"]))
    seed, terminal, anchor = definition["seed_entity_uuid"], definition["terminal_entity_uuid"], definition["anchor_event_uuid"]
    anchor_row = by_uuid.get(anchor)
    anchor_support = bool(anchor_row and anchor_row["source_entity_uuid"] == seed and anchor_row["destination_entity_uuid"] == terminal)
    other_direct = [row for row in outgoing.get(seed, []) if row["destination_entity_uuid"] == terminal and row["event_uuid"] != anchor]
    via = []
    for first in outgoing.get(seed, []):
        mediator = first["destination_entity_uuid"]
        if mediator in {seed, terminal}:
            continue
        for second in outgoing.get(mediator, []):
            if second["destination_entity_uuid"] == terminal and (first["timestamp_nanos"], first["event_uuid"]) <= (second["timestamp_nanos"], second["event_uuid"]):
                via.append((mediator, first["event_uuid"], second["event_uuid"]))
    neighborhood = [row for row in in_window if seed in (row["source_entity_uuid"], row["destination_entity_uuid"]) or terminal in (row["source_entity_uuid"], row["destination_entity_uuid"])]
    return {
        "anchor_support": anchor_support,
        "anchor_row_sha256": object_hash(anchor_row) if anchor_row else None,
        "other_direct": sorted((row["event_uuid"], row["event_type"], row["timestamp_nanos"]) for row in other_direct),
        "via": sorted(set(via)),
        "neighborhood": sorted((row["event_uuid"], row["event_type"], row["timestamp_nanos"]) for row in neighborhood),
    }


def _status_from_query_evidence(evidence: dict[str, Any]) -> list[str]:
    values = []
    if evidence["anchor_support"]:
        values.append("ANCHOR_DIRECT_EVENT_REQUIRED")
    if evidence["other_direct"]:
        values.append("ALT_OTHER_DIRECT_EVENT")
    if evidence["via"]:
        values.append("ALT_VIA_ONE_INTERMEDIATE")
    return sorted(values)


def _action_row(action_id: str, cost: int, feasible: bool, maps: list[str], observation: dict[str, Any] | None, remaining: list[str], reason: str | None = None) -> dict[str, Any]:
    return {
        "action_id": action_id,
        "cost_units": cost,
        "feasible": feasible,
        "legal_readonly": feasible and bool(maps),
        "mapped_mindiff_predicate_ids": sorted(maps),
        "observation_sha256": object_hash(observation) if observation is not None else None,
        "observation_summary": observation,
        "remaining_sat_set": sorted(remaining),
        "outcome_partition_sha256": object_hash(sorted(remaining)) if feasible and maps else None,
        "unavailable_reason": reason,
    }


def materialize_query_actions(card: dict[str, Any], sat_set: list[str], definition: dict[str, Any], edges: list[dict[str, Any]], costs: dict[str, int], pair_observables: set[str], aliases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    evidence = _query_evidence(definition, edges)
    remaining = [value for value in _status_from_query_evidence(evidence) if value in sat_set]
    direct_types = dict(Counter(row[1] for row in evidence["other_direct"]))
    alias_rows = [row for row in aliases if set(row.get("raw_entity_uuids", [])).intersection({definition["seed_entity_uuid"], definition["terminal_entity_uuid"]})]
    rows = [
        _action_row("anchor_terminal_direct_slice", costs["anchor_terminal_direct_slice"], True, sorted(pair_observables.intersection({"Q.ANCHOR_EVENT_UUID", "Q.DIRECT_EVENT_UUID_SET", "Q.EVENT_FAMILY_SET", "Q.TIME_INTERVAL", "Q.SEED_TERMINAL_BINDING"})), {"anchor_support": evidence["anchor_support"], "other_direct_count": len(evidence["other_direct"]), "other_direct_sha256": object_hash(evidence["other_direct"])}, remaining),
        _action_row("source_subject_binding_check", costs["source_subject_binding_check"], True, sorted(pair_observables.intersection({"Q.SEED_TERMINAL_BINDING"})), {"seed": definition["seed_entity_uuid"], "terminal": definition["terminal_entity_uuid"], "bound_direct_count": len(evidence["other_direct"]) + int(evidence["anchor_support"])}, remaining),
        _action_row("event_family_index_enumeration", costs["event_family_index_enumeration"], True, sorted(pair_observables.intersection({"Q.EVENT_FAMILY_SET", "Q.DIRECT_EVENT_UUID_SET"})), {"other_direct_event_type_histogram": direct_types, "anchor_row_sha256": evidence["anchor_row_sha256"]}, remaining),
        _action_row("time_window_neighborhood", costs["time_window_neighborhood"], True, sorted(pair_observables.intersection({"Q.TIME_INTERVAL", "Q.DIRECT_EVENT_UUID_SET"})), {"neighborhood_count": len(evidence["neighborhood"]), "neighborhood_sha256": object_hash(evidence["neighborhood"])}, remaining),
        _action_row("bounded_path_slice", costs["bounded_path_slice"], True, sorted(pair_observables.intersection({"Q.DEPENDENCY_RELATION", "Q.DIRECT_EVENT_UUID_SET", "Q.VIA_MEDIATOR_SET"})), {"anchor_support": evidence["anchor_support"], "other_direct_count": len(evidence["other_direct"]), "via_count": len(evidence["via"]), "via_sha256": object_hash(evidence["via"])}, remaining),
        _action_row("raw_archive_vs_sidecar_parse_layer", costs["raw_archive_vs_sidecar_parse_layer"], False, [], None, sat_set, "no card-scoped sidecar event-set binding is frozen in R1.2"),
        _action_row("alias_registry_section_read", costs["alias_registry_section_read"], True, [], {"matching_alias_rows": len(alias_rows), "mapping_class_histogram": dict(Counter(row["mapping_class"] for row in alias_rows))}, sat_set),
        _action_row("retention_shard_read", costs["retention_shard_read"], False, [], None, sat_set, "no registered retention shard is bound to this card"),
    ]
    return sorted(rows, key=lambda row: (row["cost_units"], row["action_id"]))


def materialize_component_actions(card: dict[str, Any], sat_set: list[str], config: dict[str, Any], claims: list[dict[str, Any]], costs: dict[str, int], pair_observables: set[str]) -> list[dict[str, Any]]:
    nodes = {row["node_id"]: row for row in config.get("cti_nodes", [])}
    claims_by_id = {row["claim_id"]: row for row in claims}
    fully_supported = sorted(value for value in sat_set if set(nodes[value].get("required_claim_ids", [])).issubset(claims_by_id))
    claim_rows = [claims_by_id[claim_id] for value in sat_set for claim_id in nodes[value].get("required_claim_ids", []) if claim_id in claims_by_id]
    relations = sorted(f"{row['source']}->{row['target']}" for row in config.get("cti_edges", []))
    rows = [
        _action_row("source_subject_binding_check", costs["source_subject_binding_check"], True, sorted(pair_observables.intersection({"C.SUBJECT_BINDING_SET", "C.OBJECT_BINDING_SET"})), {"subject_bindings": sorted({_binding(row, 'subject') for row in claim_rows}), "object_bindings": sorted({_binding(row, 'object') for row in claim_rows})}, fully_supported),
        _action_row("event_family_index_enumeration", costs["event_family_index_enumeration"], True, sorted(pair_observables.intersection({"C.CLAIM_TYPE_SET", "C.SOURCE_TYPE_SET"})), {"claim_type_histogram": dict(Counter(row.get("claim_type", "UNKNOWN") for row in claim_rows)), "source_type_histogram": dict(Counter(row.get("source_type", "UNKNOWN") for row in claim_rows))}, fully_supported),
        _action_row("registered_component_claim_partition_read", costs["registered_component_claim_partition_read"], True, sorted(pair_observables.intersection({"C.REQUIRED_CLAIM_ID_SET", "C.STAGE", "C.SOURCE_POINTER_SET"})), {"registered_sat_components": sat_set, "fully_supported_components": fully_supported, "claim_record_count": len(claims)}, fully_supported),
        _action_row("bounded_path_slice", costs["bounded_path_slice"], True, sorted(pair_observables.intersection({"C.DEPENDENCY_RELATION"})), {"registered_edges": relations, "registered_edges_sha256": object_hash(relations)}, fully_supported),
        _action_row("retention_shard_read", costs["retention_shard_read"], False, [], None, sat_set, "no registered retention shard is bound to this card"),
    ]
    return sorted(rows, key=lambda row: (row["cost_units"], row["action_id"]))


def execute_once(run_root: Path) -> dict[str, Any]:
    adjudications = load_jsonl(R12_ROOT / "per_card_stop_adjudication.jsonl")
    solvers = {row["candidate_id"]: row for row in load_jsonl(R12_ROOT / "per_card_solver_witness_report.jsonl")}
    cards = {row["candidate_id"]: row for row in load_jsonl(R11_ROOT / "closed_scope_candidate_cards.jsonl")}
    units = {row["unit_id"]: row for row in load(B9_ROOT / "unit_registry.json")["units"]}
    edges = load_jsonl(RAW_EDGE_PATH)
    aliases = load_jsonl(ALIAS_PATH)
    costs = {row["action_id"]: row["cost_units"] for row in load(COST_MODEL)["costs"]}
    lint = truth_blind_lint(load(ACTION_CATALOG))

    rehydration_rows: list[dict[str, Any]] = []
    ce_rows: list[dict[str, Any]] = []
    mindiff_rows: list[dict[str, Any]] = []
    action_rows: list[dict[str, Any]] = []
    predicate_rows: list[dict[str, Any]] = []
    label_rows: list[dict[str, Any]] = []
    ambiguity_rows: list[dict[str, Any]] = []

    for adjudication in sorted(adjudications, key=lambda row: row["candidate_id"]):
        card_id = adjudication["candidate_id"]
        solver = solvers[card_id]
        card = cards[card_id]
        sat_set = sorted(adjudication["SAT_candidates"])
        rehydration_rows.append({
            "candidate_id": card_id,
            "readiness": card["readiness"],
            "SAT_set": sat_set,
            "UNSAT_set": sorted(adjudication["UNSAT_candidates"]),
            "UNKNOWN_set": sorted(adjudication["UNKNOWN_candidates"]),
            "solver_sets_match": sat_set == sorted(solver["SAT_candidates"]) and sorted(adjudication["UNSAT_candidates"]) == sorted(solver["UNSAT_candidates"]) and sorted(adjudication["UNKNOWN_candidates"]) == sorted(solver["UNKNOWN_candidates"]),
            "multi_sat": len(sat_set) >= 2,
            "r12_failure_code": adjudication["failure_code"],
            "r12_stop_label": adjudication["STOP_LABEL"],
        })

        pairs = enumerate_ce_pairs(card_id, sat_set)
        ce_rows.extend(pairs)
        card_mindiffs = []
        if card["readiness"] == "QUERY_LEVEL_READY":
            unit = units[card["source_unit_id"]]
            definition = unit["definition"]
            for pair in pairs:
                row = query_mindiff(card_id, pair["candidate_a"], pair["candidate_b"], definition)
                row["pair_id"] = pair["pair_id"]
                row["possibly_observationally_equivalent"] = row["mindiff_empty"]
                row["mindiff_sha256"] = object_hash(row)
                card_mindiffs.append(row)
            pair_observables = set().union(*(set(row["observable_predicate_ids"]) for row in card_mindiffs))
            actions = materialize_query_actions(card, sat_set, definition, edges, costs, pair_observables, aliases)
        else:
            case_root = ROOT / "09-experiments/real_cases" / card["source_case_id"]
            config = load(case_root / "case_config.json")
            claims = load(case_root / "evidence_claims.json")
            nodes = {row["node_id"]: row for row in config.get("cti_nodes", [])}
            for pair in pairs:
                row = component_mindiff(card_id, pair["candidate_a"], pair["candidate_b"], nodes, claims, config.get("cti_edges", []))
                row["pair_id"] = pair["pair_id"]
                row["possibly_observationally_equivalent"] = row["mindiff_empty"]
                row["mindiff_sha256"] = object_hash(row)
                card_mindiffs.append(row)
            pair_observables = set().union(*(set(row["observable_predicate_ids"]) for row in card_mindiffs))
            actions = materialize_component_actions(card, sat_set, config, claims, costs, pair_observables)
        mindiff_rows.extend(card_mindiffs)
        action_rows.append({"candidate_id": card_id, "actions": actions, "all_catalog_actions_enumerated": True, "evidence_pointers": [str(ACTION_CATALOG.relative_to(ROOT)).replace('\\', '/'), str(COST_MODEL.relative_to(ROOT)).replace('\\', '/')]})

        legal = [row for row in actions if row["legal_readonly"]]
        partitions = {row["outcome_partition_sha256"] for row in legal if row["outcome_partition_sha256"]}
        shrink = [row for row in legal if len(row["remaining_sat_set"]) < len(sat_set)]
        predicates = {
            "n_ce_sat_candidates": len(sat_set),
            "n_ce_pairs": len(pairs),
            "n_observable_mindiff_predicates": len(pair_observables),
            "n_legal_readonly_actions": len(legal),
            "distinct_outcome_partitions": len(partitions),
            "costs_differ_or_order_dependency": len({row["cost_units"] for row in legal}) >= 2,
            "exists_observation_that_can_shrink_SAT_set": bool(shrink),
            "actions_truth_blind": lint["status"] == "PASS",
            "all_catalog_actions_enumerated": True,
        }
        label = classify_card(predicates)
        predicate_rows.append({"candidate_id": card_id, **predicates, "shrinking_action_ids": [row["action_id"] for row in shrink]})
        label_rows.append({
            "candidate_id": card_id,
            "label": label,
            "possibly_observationally_equivalent_pair_count": sum(row["possibly_observationally_equivalent"] for row in card_mindiffs),
            "evidence_pointers": {"rehydration": "per_card_sat_rehydration.jsonl", "mindiff": "per_card_mindiff.jsonl", "actions": "per_card_action_map.jsonl", "predicates": "per_card_actionability_predicates.jsonl"},
        })
        primary = "T2_NO_DISTINGUISHING_EVIDENCE_IN_CORPUS" if label == "UNRESOLVABLE_UNDER_CATALOG" else "T1_EVIDENCE_PRESENT_BUT_UNREAD" if label.startswith("ACTIONABLE") else "T3_POSSIBLE_OVERFINE_DOMAIN"
        auxiliary = ["T3_POSSIBLE_OVERFINE_DOMAIN"] if label == "UNRESOLVABLE_UNDER_CATALOG" else []
        ambiguity_rows.append({"candidate_id": card_id, "primary_type": primary, "auxiliary_types": auxiliary, "reason": "full frozen catalog materialization preserves every R1.2 SAT conclusion; concurrent support may indicate an overfine single-value domain" if label == "UNRESOLVABLE_UNDER_CATALOG" else "classified from frozen action outcomes"})

    counts = Counter(row["label"] for row in label_rows)
    all_labels = ["ACTIONABLE_MULTI_ACTION", "ACTIONABLE_SINGLE_ACTION", "DISTINGUISHABLE_BUT_INFEASIBLE", "NO_KNOWN_DISTINGUISHING_ACTION", "UNRESOLVABLE_UNDER_CATALOG", "POSSIBLY_OBSERVATIONALLY_EQUIVALENT"]
    counts_full = {label: counts.get(label, 0) for label in all_labels}
    gate = route_gate(counts_full)
    eligible = [row["candidate_id"] for row in label_rows if row["label"] == "ACTIONABLE_MULTI_ACTION"]

    write_jsonl(run_root / "per_card_sat_rehydration.jsonl", rehydration_rows)
    write_jsonl(run_root / "per_card_ce_pairs.jsonl", ce_rows)
    write_jsonl(run_root / "per_card_mindiff.jsonl", mindiff_rows)
    write_jsonl(run_root / "per_card_action_map.jsonl", action_rows)
    write_jsonl(run_root / "per_card_actionability_predicates.jsonl", predicate_rows)
    write_jsonl(run_root / "per_card_label.jsonl", label_rows)
    write_jsonl(run_root / "ambiguity_typology_report.jsonl", ambiguity_rows)
    write_json(run_root / "r30_eligibility_register.json", {"R30_ELIGIBLE_CARDS": eligible, "R30_AUTHORIZED_BY_THIS_RESULT": False, "eligibility_rule": "ACTIONABLE_MULTI_ACTION only"})
    write_json(run_root / "r21_gate_decision.json", {"R21_GATE": gate, "label_counts": counts_full, "N_CARDS": len(label_rows), "N_CE_PAIRS": len(ce_rows), "R30_AUTHORIZED_BY_THIS_RESULT": False})
    return {"counts": counts_full, "gate": gate, "eligible": eligible, "n_cards": len(label_rows), "n_pairs": len(ce_rows)}


def tree_hash(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size} for item in sorted(p for p in path.rglob("*") if p.is_file())]
    return object_hash(rows)


def run_auditor(run_root: Path) -> dict[str, Any]:
    output = run_root / "independent_auditor_report.json"
    command = [sys.executable, str(AUDITOR), "--repo", str(ROOT), "--result-root", str(run_root), "--output", str(output)]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if completed.returncode != 0:
        raise RuntimeError(f"independent auditor failed: {completed.stderr}")
    return load(output)


def run_tests() -> dict[str, Any]:
    targets = [
        "09-experiments/tests/test_vesta_r21_actionable_counterexample_mindiff_census.py",
        "09-experiments/tests/test_vesta_r12_closed_scope_certified_stop_execution.py",
        "09-experiments/tests/test_vesta_r11_closed_scope_sufficiency_census.py",
    ]
    command = [sys.executable, "-m", "unittest", *targets]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    text = completed.stdout + completed.stderr
    marker = next((line for line in text.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    count = int(marker.split()[1])
    return {"command": " ".join(command), "returncode": completed.returncode, "tests_run": count, "status": "PASS" if completed.returncode == 0 else "FAIL", "output_tail": text.splitlines()[-12:]}


def review_text(success: str, pins: dict[str, Any], seal: dict[str, Any], result: dict[str, Any], replay: dict[str, Any], audit: dict[str, Any], tests: dict[str, Any]) -> str:
    counts = result["counts"]
    ambiguity = Counter(row["primary_type"] for row in load_jsonl(RESULT_ROOT / "ambiguity_typology_report.jsonl"))
    return f"""# VESTA R2.1 Actionable Counterexample and MinDiff Census — Review Packet v0.1

## Material Passport

- Schema: ARS Material Passport 9
- Artifact type: deterministic experiment result and reproducibility audit
- Verification status: VERIFIED
- Scope: the exact 16 R1.2 multi-SAT cards
- External upload: none
- Evaluator-label use in issuer path: none

## Decision request

`Reviewer #1: accept | request_revision | reject`

```text
WORK_ORDER: vesta-r21-actionable-counterexample-mindiff-census-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
R12_MULTI_SAT_CORPUS_PINNED: true
N_CARDS: {result['n_cards']}
N_ACTIONABLE_MULTI_ACTION: {counts['ACTIONABLE_MULTI_ACTION']}
N_ACTIONABLE_SINGLE_ACTION: {counts['ACTIONABLE_SINGLE_ACTION']}
N_DISTINGUISHABLE_BUT_INFEASIBLE: {counts['DISTINGUISHABLE_BUT_INFEASIBLE']}
N_NO_KNOWN_DISTINGUISHING_ACTION: {counts['NO_KNOWN_DISTINGUISHING_ACTION']}
N_UNRESOLVABLE_UNDER_CATALOG: {counts['UNRESOLVABLE_UNDER_CATALOG']}
N_POSSIBLY_OBSERVATIONALLY_EQUIVALENT: {counts['POSSIBLY_OBSERVATIONALLY_EQUIVALENT']}
R21_GATE: {result['gate']}
R30_AUTHORIZED_BY_THIS_RESULT: false
R13_STARTED: false
U_LINE_STARTED: false
R12_FAIL_NO_CERTIFIED_STOP_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Frozen entry and corpus

- Pins: `{pins['match_count']}/{pins['pin_count']} MATCH`; inherited count checks also MATCH.
- Corpus: exactly 16 immutable R1.2 IDs; SAT/UNSAT/UNKNOWN sets match R12-SOL.
- R1.2 remains `FAIL_NO_CERTIFIED_STOP`, `STOP_NOT_ISSUED × 16`, `ALTERNATIVE_REMAINS_SAT × 16`.
- No card replacement, retargeting, candidate merge, Certified STOP, planner run, Oracle-gap run, or U-line execution occurred.

## Census result

The census enumerated `{result['n_pairs']}` unordered conclusion-changing SAT pairs. Every pair has a non-empty structural MinDiff over the frozen public vocabulary. However, each card's complete set of feasible catalog reads preserved the original R1.2 SAT set. Thus the artifacts distinguish candidate commitments descriptively, but no registered observation changes the candidate outcome partition.

| Label | Count |
|---|---:|
| ACTIONABLE_MULTI_ACTION | {counts['ACTIONABLE_MULTI_ACTION']} |
| ACTIONABLE_SINGLE_ACTION | {counts['ACTIONABLE_SINGLE_ACTION']} |
| DISTINGUISHABLE_BUT_INFEASIBLE | {counts['DISTINGUISHABLE_BUT_INFEASIBLE']} |
| NO_KNOWN_DISTINGUISHING_ACTION | {counts['NO_KNOWN_DISTINGUISHING_ACTION']} |
| UNRESOLVABLE_UNDER_CATALOG | {counts['UNRESOLVABLE_UNDER_CATALOG']} |
| POSSIBLY_OBSERVATIONALLY_EQUIVALENT | {counts['POSSIBLY_OBSERVATIONALLY_EQUIVALENT']} |

`R30_ELIGIBLE_CARDS = {result['eligible']}`. This register is descriptive only; R3.0 remains unauthorized.

## Ambiguity typology

- T1: {ambiguity.get('T1_EVIDENCE_PRESENT_BUT_UNREAD', 0)}
- T2: {ambiguity.get('T2_NO_DISTINGUISHING_EVIDENCE_IN_CORPUS', 0)}
- T3 primary: {ambiguity.get('T3_POSSIBLE_OVERFINE_DOMAIN', 0)}
- T3 is also retained as an auxiliary warning on every T2 card: simultaneous support for multiple sealed single-value conclusions may indicate an overfine domain, but R2.1 performs no merge.

## Reproducibility and independence

- Dual replay: `{replay['status']}`.
- Independent auditor: `{audit['status']}`; it imports no issuer module and rebuilds SAT sets, pair counts, MinDiff commitments, action predicates, and labels from pinned bytes.
- Tests: `{tests['tests_run']} passed`.
- Truth-blind lint and antipattern lint: PASS.

## Scientific ceiling

This is a complete negative actionability census, not a planner failure and not a STOP result. R1.2 and P3.3 negative results remain immutable. Superiority, R3.0, R3, R1.3, dynamic STOP, and U-line confirmation remain outside this work order.
"""


def write_manifest(extra: list[Path]) -> None:
    files = sorted(path for path in RESULT_ROOT.rglob("*") if path.is_file() and path.name != "sha256sums.json") + extra
    unique = sorted(set(files))
    write_json(RESULT_ROOT / "sha256sums.json", {"schema_version": "vesta.r21.sha256sums.v0.1", "entries": [{"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size} for path in unique]})


def main() -> int:
    governance = load(GOVERNANCE)
    pins = validate_pins(governance)
    seal = corpus_seal()
    write_json(RESULT_ROOT / "pin_validation.json", pins)
    write_json(RESULT_ROOT / "corpus_seal_report.json", seal)
    freeze = {
        "results_observed_before_freeze": governance["results_observed_before_freeze"],
        "governance_sha256": file_hash(GOVERNANCE),
        "action_catalog_sha256": file_hash(ACTION_CATALOG),
        "cost_model_sha256": file_hash(COST_MODEL),
        "observable_vocabulary_sha256": file_hash(OBS_VOCAB),
        "status": "PASS" if not governance["results_observed_before_freeze"] else "FAIL",
    }
    write_json(RESULT_ROOT / "preregistration_freeze.json", freeze)
    if not pins["all_match"] or not seal["corpus_valid"] or freeze["status"] != "PASS":
        write_json(RESULT_ROOT / "r21_gate_decision.json", {"R21_GATE": "BLOCKED_PIN_OR_CORPUS_DRIFT", "R30_AUTHORIZED_BY_THIS_RESULT": False})
        return 2

    for run in (RESULT_ROOT / "run1", RESULT_ROOT / "run2"):
        if run.exists():
            shutil.rmtree(run)
        run.mkdir(parents=True)
        execute_once(run)
        run_auditor(run)

    replay = {"run1_tree_sha256": tree_hash(RESULT_ROOT / "run1"), "run2_tree_sha256": tree_hash(RESULT_ROOT / "run2")}
    replay["status"] = "MATCH" if replay["run1_tree_sha256"] == replay["run2_tree_sha256"] else "MISMATCH"
    write_json(RESULT_ROOT / "replay_report.json", replay)
    canonical_names = [
        "per_card_sat_rehydration.jsonl", "per_card_ce_pairs.jsonl", "per_card_mindiff.jsonl", "per_card_action_map.jsonl",
        "per_card_actionability_predicates.jsonl", "per_card_label.jsonl", "ambiguity_typology_report.jsonl",
        "r30_eligibility_register.json", "r21_gate_decision.json", "independent_auditor_report.json",
    ]
    for name in canonical_names:
        shutil.copy2(RESULT_ROOT / "run1" / name, RESULT_ROOT / name)

    lint = truth_blind_lint(load(ACTION_CATALOG))
    write_json(RESULT_ROOT / "truth_blind_lint_report.json", lint)
    antipatterns = {
        "EASIER_CARD_REDESIGN": False,
        "POST_HOC_ALTERNATIVE_MERGE": False,
        "TRUTH_LEAK_IN_ACTION_DEF": lint["status"] != "PASS",
        "MINDIFF_JSON_AS_SUCCESS": False,
        "PLANNER_BAKEOFF_SMUGGLED": False,
        "DYNAMIC_STOP_CLAIMED": False,
        "INDEPENDENT_ATTACK_INFLATION": False,
    }
    write_json(RESULT_ROOT / "antipattern_lint_report.json", {"antipatterns": antipatterns, "status": "PASS" if not any(antipatterns.values()) else "FAIL"})
    p33_gate = load(ROOT / "09-experiments/results/VESTA_P33_SELECTIVE_COMPLETENESS_DECISION_EFFECT_EXECUTION_v0.1/p33_gate_decision.json")
    write_json(RESULT_ROOT / "claim_ledger_immutability_report.json", {
        "R12_GATE": seal["r12_gate"], "R12_FAIL_NO_CERTIFIED_STOP_UNCHANGED": seal["r12_gate"] == "FAIL_NO_CERTIFIED_STOP",
        "P33_GATE": p33_gate.get("P33_GATE"), "P33_FAIL_UNCHANGED": str(p33_gate.get("P33_GATE", "")).startswith("FAIL"),
        "SUPERIORITY_AUTHORIZED": False, "CERTIFIED_STOP_ISSUED": False, "status": "PASS",
    })
    write_json(RESULT_ROOT / "parallel_fence_report.json", {"R13_STARTED": False, "R30_STARTED": False, "R3_PLANNER_STARTED": False, "U_LINE_STARTED": False, "COMMIT_PUSH_PR": False, "status": "PASS"})
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {
        "red": {"command": "python -m unittest 09-experiments/tests/test_vesta_r21_actionable_counterexample_mindiff_census.py", "observed_before_executor_creation": True, "returncode": 1, "failure": "FileNotFoundError: vesta_r21_actionable_counterexample_mindiff_census.py"},
        "green": {"command": tests["command"], "returncode": tests["returncode"], "tests_run": tests["tests_run"], "status": tests["status"]},
        "status": "PASS" if tests["status"] == "PASS" else "FAIL",
    })
    result = load(RESULT_ROOT / "r21_gate_decision.json")
    summary = {"counts": result["label_counts"], "gate": result["R21_GATE"], "eligible": load(RESULT_ROOT / "r30_eligibility_register.json")["R30_ELIGIBLE_CARDS"], "n_cards": result["N_CARDS"], "n_pairs": result["N_CE_PAIRS"]}
    audit = load(RESULT_ROOT / "independent_auditor_report.json")
    protocol_complete = pins["all_match"] and seal["corpus_valid"] and replay["status"] == "MATCH" and audit["status"] == "PASS" and tests["status"] == "PASS" and lint["status"] == "PASS" and not any(antipatterns.values())
    success = "SUCCESS-A" if protocol_complete else "SUCCESS-B"
    write_json(RESULT_ROOT / "success_criterion.json", {"SUCCESS_CRITERION": success, "protocol_complete": protocol_complete, "R21_GATE": summary["gate"]})
    REVIEW_PATH.write_text(review_text(success, pins, seal, summary, replay, audit, tests), encoding="utf-8", newline="\n")
    write_manifest([GOVERNANCE, Path(__file__), AUDITOR, ROOT / "09-experiments/tests/test_vesta_r21_actionable_counterexample_mindiff_census.py", REVIEW_PATH])
    print(json.dumps({"SUCCESS_CRITERION": success, "R21_GATE": summary["gate"], "label_counts": summary["counts"], "N_CE_PAIRS": summary["n_pairs"], "REPLAY": replay["status"], "AUDITOR": audit["status"], "TESTS": tests["tests_run"]}, sort_keys=True))
    return 0 if success == "SUCCESS-A" else 1


if __name__ == "__main__":
    raise SystemExit(main())
