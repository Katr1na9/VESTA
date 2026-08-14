"""Independent verifier for VESTA R1.2 closed-scope STOP candidates.

The verifier imports neither the R1.2 executor nor any issuer helper. It
rebuilds query domains, closure commitments, and witness commitments directly
from the frozen R1.1/B.9/real-case bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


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


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) for row in rows))


def query_domain(unit: dict[str, Any], edges: list[dict[str, Any]]) -> dict[str, Any]:
    definition = unit["definition"]
    in_window = [
        edge for edge in edges
        if definition["time_start_nanos"] <= edge["timestamp_nanos"] <= definition["time_end_nanos"]
    ]
    by_uuid = {edge["event_uuid"]: edge for edge in in_window}
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in in_window:
        outgoing[edge["source_entity_uuid"]].append(edge)
    for values in outgoing.values():
        values.sort(key=lambda edge: (edge["timestamp_nanos"], edge["event_uuid"]))
    seed, terminal, anchor = definition["seed_entity_uuid"], definition["terminal_entity_uuid"], definition["anchor_event_uuid"]
    target = by_uuid.get(anchor)
    support = bool(target and target["source_entity_uuid"] == seed and target["destination_entity_uuid"] == terminal)
    direct = sorted(
        ({"event_uuid": edge["event_uuid"], "event_type": edge["event_type"], "timestamp_nanos": edge["timestamp_nanos"]}
         for edge in outgoing.get(seed, []) if edge["destination_entity_uuid"] == terminal and edge["event_uuid"] != anchor),
        key=lambda row: (row["timestamp_nanos"], row["event_uuid"]),
    )
    via_map: dict[tuple[str, str, str], dict[str, Any]] = {}
    for first in outgoing.get(seed, []):
        mediator = first["destination_entity_uuid"]
        if mediator in {seed, terminal}:
            continue
        for second in outgoing.get(mediator, []):
            if second["destination_entity_uuid"] == terminal and (first["timestamp_nanos"], first["event_uuid"]) <= (second["timestamp_nanos"], second["event_uuid"]):
                row = {
                    "mediator_entity_uuid": mediator, "first_event_uuid": first["event_uuid"],
                    "second_event_uuid": second["event_uuid"], "first_event_type": first["event_type"],
                    "second_event_type": second["event_type"],
                }
                via_map[(mediator, first["event_uuid"], second["event_uuid"])] = row
    via = [via_map[key] for key in sorted(via_map)]
    sat = ([definition["target_q1"]] if support else []) + (["ALT_OTHER_DIRECT_EVENT"] if direct else []) + (["ALT_VIA_ONE_INTERMEDIATE"] if via else [])
    q = sorted(set([definition["target_q1"], *definition["alternative_family"]]))
    return {
        "Q": q, "base_SAT": bool(sat), "support_SAT": support,
        "SAT_candidates": sat, "UNSAT_candidates": sorted(set(q).difference(sat)), "UNKNOWN_candidates": [],
        "all_registered_alternatives_UNSAT": support and not direct and not via,
        "exactly_one_certified_candidate": len(sat) == 1,
        "no_UNKNOWN_no_timeout_no_scope_violation": True,
        "direct_witness_sha256": object_hash(direct), "via_witness_sha256": object_hash(via),
    }


def component_domain(config: dict[str, Any], claims: list[dict[str, Any]]) -> dict[str, Any]:
    claim_ids = {row["claim_id"] for row in claims}
    critical = sorted((row for row in config.get("cti_nodes", []) if row.get("critical") is True), key=lambda row: row["node_id"])
    sat, unsat, unknown = [], [], []
    for node in critical:
        required = set(node.get("required_claim_ids") or [])
        if not required:
            unknown.append(node["node_id"])
        elif required.issubset(claim_ids):
            sat.append(node["node_id"])
        else:
            unsat.append(node["node_id"])
    if sat:
        unsat.append("NO_REGISTERED_MEDIATOR")
    elif unknown:
        unknown.append("NO_REGISTERED_MEDIATOR")
    else:
        sat.append("NO_REGISTERED_MEDIATOR")
    q = ["NO_REGISTERED_MEDIATOR", *sorted({row["node_id"] for row in critical})]
    return {
        "Q": q, "base_SAT": bool(sat), "support_SAT": bool(sat),
        "SAT_candidates": sorted(sat), "UNSAT_candidates": sorted(set(unsat)), "UNKNOWN_candidates": sorted(set(unknown)),
        "all_registered_alternatives_UNSAT": len(sat) == 1 and not unknown,
        "exactly_one_certified_candidate": len(sat) == 1 and not unknown,
        "no_UNKNOWN_no_timeout_no_scope_violation": not unknown,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    r11 = repo / "09-experiments/results/VESTA_R11_CLOSED_SCOPE_SUFFICIENCY_CENSUS_v0.1"
    b9 = repo / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1"
    cards = load_jsonl(r11 / "closed_scope_candidate_cards.jsonl")
    units = {row["unit_id"]: row for row in load(b9 / "unit_registry.json")["units"]}
    raw_path = repo / "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl"
    edges = load_jsonl(raw_path)
    rows = []
    for card in cards:
        failures: list[str] = []
        card_without_hash = {key: value for key, value in card.items() if key != "candidate_sha256"}
        if object_hash(card_without_hash) != card["candidate_sha256"]:
            failures.append("CARD_COMMITMENT_MISMATCH")
        if card["readiness"] == "QUERY_LEVEL_READY":
            unit = units[card["source_unit_id"]]
            definition = unit["definition"]
            closure_keys = ("partition_id", "corpus_sha256", "direction", "event_families", "max_depth", "time_start_nanos", "time_end_nanos")
            closure = {key: definition.get(key) for key in closure_keys}
            solver = query_domain(unit, edges)
            witness_path = b9 / "exclusion_witnesses" / f"{unit['unit_id']}.json"
            witness = load(witness_path)
            witness_match = (
                witness["ALT_OTHER_DIRECT_EVENT"]["witness_set_sha256"] == solver["direct_witness_sha256"]
                and witness["ALT_VIA_ONE_INTERMEDIATE"]["witness_set_sha256"] == solver["via_witness_sha256"]
            )
            bc = witness_match and file_hash(raw_path) == definition["corpus_sha256"] and definition["max_depth"] == 2
            source_hashes = {"raw": file_hash(raw_path), "witness": file_hash(witness_path), "definition": object_hash(definition)}
        else:
            case_root = repo / "09-experiments/real_cases" / card["source_case_id"]
            config_path, claims_path = case_root / "case_config.json", case_root / "evidence_claims.json"
            config, claims = load(config_path), load(claims_path)
            pointers = sorted({
                f"{claim.get('source_pointer', {}).get('artifact_id')}::{claim.get('source_pointer', {}).get('record_id')}"
                for claim in claims if claim.get("source_pointer", {}).get("artifact_id") and claim.get("source_pointer", {}).get("record_id")
            })
            closure = {
                "case_config_sha256": file_hash(config_path), "evidence_claims_sha256": file_hash(claims_path),
                "pointer_partition_sha256": object_hash(pointers), "pointer_count": len(pointers),
            }
            solver = component_domain(config, claims)
            critical = [row for row in config.get("cti_nodes", []) if row.get("critical") is True]
            bc = bool(pointers) and all(bool(row.get("required_claim_ids")) for row in critical)
            witness_match = closure == card["closure_surface"]
            source_hashes = {"case_config": file_hash(config_path), "evidence_claims": file_hash(claims_path), "pointer_partition": object_hash(pointers)}
        scope_match = solver["Q"] == card["Q"] and closure == card["closure_surface"] and object_hash(closure) == card["closure_surface_sha256"]
        if not scope_match:
            failures.append("SCOPE_COMMITMENT_MISMATCH")
        candidate_domain = solver["Q"] == card["Q"] and len(solver["Q"]) == len(set(solver["Q"]))
        preconditions = {
            "base_SAT": solver["base_SAT"], "support_SAT": solver["support_SAT"],
            "all_registered_alternatives_UNSAT": solver["all_registered_alternatives_UNSAT"],
            "candidate_domain_exhaustive_or_solver_complete": candidate_domain,
            "bc_obligation_discharged": bc,
            "exactly_one_certified_candidate": solver["exactly_one_certified_candidate"],
            "no_UNKNOWN_no_timeout_no_scope_violation": solver["no_UNKNOWN_no_timeout_no_scope_violation"] and scope_match,
        }
        accept = not failures and all(preconditions.values())
        rows.append({
            "candidate_id": card["candidate_id"], "readiness": card["readiness"],
            "verifier_judgment": "ACCEPT" if accept else "REJECT", "preconditions": preconditions,
            "recomputed_Q_sha256": object_hash(solver["Q"]), "recomputed_closure_sha256": object_hash(closure),
            "source_hashes": source_hashes, "witness_commitments_match": witness_match,
            "SAT_candidates": solver["SAT_candidates"], "UNSAT_candidates": solver["UNSAT_candidates"],
            "UNKNOWN_candidates": solver["UNKNOWN_candidates"], "failures": failures,
            "issuer_module_imported": False, "executor_module_imported": False,
            "full_trace_stop_claimed": False,
        })
    write_jsonl(Path(args.output), rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
