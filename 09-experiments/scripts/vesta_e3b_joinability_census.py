"""VESTA-E.3B freeze-first ORTHRUS/VESTA joinability census."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E3B_JOINABILITY_CENSUS_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e3b-joinability-contract-v0.1.json"
PACKET = REPO / "08-writing/vesta-e3b-joinability-census-review-packet-v0.1-20260803.md"
SEEDS = REPO / "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/orthrus_public_upstream.jsonl"
SIDECAR = REPO / "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/edge_uuid_sidecar.jsonl"
B9 = REPO / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json"
PINS = [
    ("E2_PACKET", "08-writing/vesta-e2-comparative-execution-review-packet-v0.1-20260803.md", "f3785d9d6c67bee6da75c12f6c167ceb55564cce9a691fac46ddb1e390707d85"),
    ("E2_SUM", "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1/sha256sums.json", "401b7dba818bde572adaddbaadd61a817cfb0ead78beff127370dd50ad60192e"),
    ("E1_CHARTER", "09-experiments/governance/gate2-vesta-e1-comparative-evaluation-charter-v0.1.json", "a741828f259322c0f9294dfba8722b7d12b5fa1d78f18040eda5c7d0ddef9b25"),
    ("U3_SEEDS", "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/orthrus_public_upstream.jsonl", "574423fb2d20de1a266fd2a08b9cc6d6f785ba2a27ef37ee3a8b7344564d79a3"),
    ("U3_SIDECAR", "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/edge_uuid_sidecar.jsonl", "9afc1785325d22064bb67d1d2080691496e97e04be7564039930ab624fe261b8"),
    ("B9_UNITS", "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json", "da92364971c1ac32ec17cc344658a82baa391155829b9f5832ddc410b5996514"),
]


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(packed(value))


def load(path: Path) -> Any: return json.loads(path.read_text(encoding="utf-8"))


def jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""): h.update(chunk)
    return h.hexdigest()


def pin_validation() -> dict[str, Any]:
    rows=[]
    for pid, rel, expected in PINS:
        path=REPO/rel; actual=sha(path) if path.is_file() else None
        rows.append({"pin_id":pid,"path":rel,"expected_sha256":expected,"actual_sha256":actual,"status":"MATCH" if actual==expected else "MISMATCH"})
    return {"checks":rows,"overall":"MATCH" if all(x["status"]=="MATCH" for x in rows) else "MISMATCH"}


def freeze() -> None:
    if GOV.exists(): raise SystemExit("E3B_FREEZE_ALREADY_EXISTS")
    pins=pin_validation()
    if pins["overall"]!="MATCH": raise SystemExit("E3B_BLOCKED_PIN_MISMATCH")
    contract={
        "schema_version":"vesta.e3b.joinability-contract.v0.1","work_order":"vesta-e3b-joinability-census-v0.1",
        "results_observed_before_freeze":False,"comparative_runs_authorized":False,"E2_REWRITE":False,
        "route_a":{"seed_source":"PINNED_ORTHRUS_PUBLIC_POI","seed_sort_key":["poi_node_index_id ASC","event_uuid ASC","record_id ASC"],"anchor_join":"event_uuid unique sidecar row then poi_node_index_id equals src_index_id or dst_index_id","seed_entity":"matched POI endpoint","terminal":"opposite endpoint of public anchor event","direction":"FORWARD if POI is source; BACKWARD if POI is destination","window":[1523025900000000000,1523031900000000000],"max_depth":2,"event_families":["ALL_LITERAL_EVENT_TYPES_IN_PINNED_EXPORT"],"q_trace":"Which registered explanation class is required for this public POI-to-terminal request in the bounded pinned archive?","target":"ANCHOR_DIRECT_EVENT_REQUIRED","alternative_family":["ALT_OTHER_DIRECT_EVENT","ALT_VIA_ONE_INTERMEDIATE"]},
        "route_b":{"intersection_key":"resolved POI entity and B9 seed_entity_uuid; report terminal agreement separately","selection_independent_of_comparative_favorability":True},
        "identity_rule":"(poi_node_index_id, poi_node_entity_uuid, event_uuid, score, terminal, direction)",
        "multiple_poi_may_share_anchor_event":True,"ORTHRUS_semantics_rewritten":False,"outcomes_or_arm_results_allowed":False,
    }
    write(GOV,contract); write(OUT/"pin_validation.json",pins); write(OUT/"freeze_receipt.json",{"status":"PASS","rules_frozen_before_census":True,"governance_sha256":sha(GOV)})
    print("E3B FREEZE PASS")


def build_registry() -> dict[str, Any]:
    seeds=sorted(jsonl(SEEDS),key=lambda x:(x["poi_node_index_id"],x["event_uuid"],x["record_id"]))
    by_event={}
    for row in jsonl(SIDECAR): by_event.setdefault(row["event_uuid"].upper(),[]).append(row)
    units=[]; rejected=[]
    for seed in seeds:
        matches=by_event.get(seed["event_uuid"].upper(),[])
        if len(matches)!=1:
            rejected.append({"record_id":seed["record_id"],"reason":"ANCHOR_EVENT_JOIN_NOT_UNIQUE"}); continue
        edge=matches[0]; poi=seed["poi_node_index_id"]
        if poi==edge["src_index_id"]:
            source=edge["source_entity_uuid"]; terminal=edge["destination_entity_uuid"]; direction="FORWARD_SOURCE_TO_DESTINATION"; role="SOURCE"
        elif poi==edge["dst_index_id"]:
            source=edge["destination_entity_uuid"]; terminal=edge["source_entity_uuid"]; direction="BACKWARD_DESTINATION_TO_SOURCE"; role="DESTINATION"
        else:
            rejected.append({"record_id":seed["record_id"],"reason":"POI_INDEX_NOT_AN_ENDPOINT"}); continue
        definition={"poi_node_index_id":poi,"poi_node_entity_uuid":seed["poi_node_entity_uuid"],"poi_endpoint_role":role,"anchor_event_uuid":seed["event_uuid"],"score":seed["score"],"seed_entity_uuid":source,"terminal_entity_uuid":terminal,"direction":direction,"window_start_nanos":1523025900000000000,"window_end_nanos":1523031900000000000,"max_depth":2,"event_families":["ALL_LITERAL_EVENT_TYPES_IN_PINNED_EXPORT"],"target":"ANCHOR_DIRECT_EVENT_REQUIRED","alternative_family":["ALT_OTHER_DIRECT_EVENT","ALT_VIA_ONE_INTERMEDIATE"]}
        identity=hashlib.sha256(packed(definition)).hexdigest()
        units.append({"unit_id":"E3B-JOIN-"+identity[:12].upper(),"definition":definition,"definition_sha256":identity,"A1_contract_compatible":True,"A2_contract_compatible":True,"A4_contract_compatible":True,"comparative_result":None})
    return {"schema_version":"vesta.e3b.joinable-unit-registry.v0.1","joinable_units":len(units),"units":units,"rejected":rejected,"comparative_runs_executed":False}


def census() -> None:
    if not GOV.is_file() or not (OUT/"freeze_receipt.json").is_file(): raise SystemExit("E3B_BLOCKED_NOT_FROZEN")
    registry=build_registry(); b9=load(B9)["units"]
    poi_seeds={u["definition"]["seed_entity_uuid"] for u in registry["units"]}
    seed_intersection=[row["unit_id"] for row in b9 if row["definition"]["seed_entity_uuid"] in poi_seeds]
    exact_intersection=[]
    for row in b9:
        d=row["definition"]
        if any(d["seed_entity_uuid"]==u["definition"]["seed_entity_uuid"] and d["terminal_entity_uuid"]==u["definition"]["terminal_entity_uuid"] for u in registry["units"]): exact_intersection.append(row["unit_id"])
    census_obj={"schema_version":"vesta.e3b.joinability-census.v0.1","route_a_joinable_units":registry["joinable_units"],"route_b_natural_b9_intersection":{"seed_only_count":len(seed_intersection),"exact_seed_terminal_count":len(exact_intersection),"unit_ids":exact_intersection},"INTERSECTION_ZERO":len(exact_intersection)==0,"comparative_runs_executed":False,"favorability_observed_or_used":False}
    gaps={"POI_vs_seed_terminal_gap_registered":True,"Q_value_gap_registered":True,"gaps":[{"gap_id":"POI_TO_QUERY","status":"CLOSED_BY_ROUTE_A_CONTRACT_NOT_BY_REWRITING_ORTHRUS"},{"gap_id":"B9_NATURAL_INTERSECTION","status":"ZERO" if not exact_intersection else "NONZERO"},{"gap_id":"A1_OUTPUT_AUTHORITY","status":"TRACE_ONLY_NO_EXCLUSION_AUTHORITY"},{"gap_id":"SHARED_EVENT_MULTIPLE_POI","status":"ALLOWED_IDENTITIES_REMAIN_DISTINCT"}]}
    write(OUT/"joinable_unit_registry.json",registry); write(OUT/"joinability_census.json",census_obj); write(OUT/"granularity_alignment_gap_register.json",gaps)
    replay=build_registry(); write(OUT/"replay_report.json",{"status":"MATCH" if packed(replay)==packed(registry) else "MISMATCH","registry_sha256":hashlib.sha256(packed(registry)).hexdigest()})
    write(OUT/"claim_ceiling.json",{"E2_REWRITE":False,"SUPERIORITY_AUTHORIZED":False,"COMPARATIVE_RUNS":False,"ORTHRUS_API_REWRITTEN":False})
    write(OUT/"success_criterion.json",{"selected":"SUCCESS-A","JOINABLE_UNITS":registry["joinable_units"],"INTERSECTION_ZERO":census_obj["INTERSECTION_ZERO"]})
    print("E3B CENSUS PASS",registry["joinable_units"])


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--stage",choices=["freeze","census"],required=True); stage=ap.parse_args().stage
    (freeze if stage=="freeze" else census)()


if __name__=="__main__": main()
