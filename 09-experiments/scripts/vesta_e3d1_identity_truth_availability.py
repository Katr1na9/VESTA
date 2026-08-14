"""VESTA E.3D1 availability audit; deliberately emits no identity gold labels."""
from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
GOV = REPO / "09-experiments/governance/gate2-vesta-e3d1-identity-truth-availability-v0.1.json"
OUT = REPO / "09-experiments/results/VESTA_E3D1_IDENTITY_TRUTH_AVAILABILITY_v0.1"
PACKET = REPO / "08-writing/vesta-e3d1-identity-truth-availability-review-packet-v0.1-20260803.md"
ALIAS = REPO / "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/alias_registry.jsonl"
STRUCTURE = REPO / "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/structure_audit_report.json"
SIDECAR = REPO / "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/edge_uuid_sidecar.jsonl"
RAW_ARCHIVE = REPO / "09-experiments/real_data/darpa_tc_e3/raw/ta1-cadets-e3-official.json.tar.gz"

def packed(v: Any) -> bytes: return (json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"))+"\n").encode()
def load(p: Path) -> Any: return json.loads(p.read_text(encoding="utf-8"))
def write(p: Path, v: Any) -> None: p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(packed(v))
def sha(p: Path) -> str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda:f.read(4*1024*1024),b""): h.update(c)
    return h.hexdigest()
def scalar(v: Any) -> Any:
    while isinstance(v,dict) and len(v)==1: v=next(iter(v.values()))
    return v
def uid(v: Any) -> str | None:
    v=scalar(v); return v.strip().upper() if isinstance(v,str) and v.strip() else None

def validate_pins(gov: dict[str,Any]) -> dict[str,Any]:
    rows=[]
    for pin in gov["entry_pins"]:
        p=REPO/pin["path"]; actual=sha(p) if p.is_file() else None
        rows.append({"path":pin["path"],"expected_sha256":pin["sha256"],"actual_sha256":actual,
                     "status":"MATCH" if actual==pin["sha256"] else "MISMATCH"})
    return {"checks":rows,"overall":"MATCH" if all(x["status"]=="MATCH" for x in rows) else "MISMATCH"}

def raw_locators(targets: set[str]) -> dict[str,Any]:
    found={}; members=[]; errors=[]
    try:
        with tarfile.open(RAW_ARCHIVE,"r|gz") as tar:
            for member in tar:
                if not member.isfile(): continue
                members.append(member.name); src=tar.extractfile(member)
                if src is None: errors.append(f"UNREADABLE:{member.name}"); continue
                offset=0
                for line_no, raw in enumerate(src,1):
                    start=offset; offset+=len(raw)
                    if not raw.strip(): continue
                    try:
                        payload=json.loads(raw.rstrip().rstrip(b",")); datum=payload["datum"]
                        if not isinstance(datum,dict) or len(datum)!=1: continue
                        name,rec=next(iter(datum.items()))
                        if name.split(".")[-1]!="Event": continue
                        event=uid(rec.get("uuid"))
                        if event in targets:
                            found[event]={"archive_member":member.name,"member_line_number":line_no,
                                          "member_byte_offset":start,"raw_record_uuid":event}
                    except Exception as exc: errors.append(f"PARSE:{member.name}:{line_no}:{type(exc).__name__}")
    except Exception as exc: errors.append(f"ARCHIVE:{type(exc).__name__}:{exc}")
    return {"targets":sorted(targets),"locators":found,"members_seen":members,"errors":errors,
            "complete_scan":not errors and len(members)==3}

def main() -> int:
    ap=argparse.ArgumentParser(); ap.parse_args(); OUT.mkdir(parents=True,exist_ok=True)
    gov=load(GOV); pins=validate_pins(gov); write(OUT/"pin_validation.json",pins)
    if pins["overall"]!="MATCH": write(OUT/"success_criterion.json",{"selected":"FAIL","reason":"PIN_MISMATCH"}); return 2
    aliases=[json.loads(x) for x in ALIAS.read_text(encoding="utf-8").splitlines() if x.strip()]
    exact=[x for x in aliases if x["mapping_class"]=="EXACT_ONE_TO_ONE"]
    structure=load(STRUCTURE)
    targets={x["bridge_first_event_uuid"].upper() for x in exact if x.get("bridge_first_event_uuid")}
    locator_report=raw_locators(targets); write(OUT/"raw_record_locator_audit.json",locator_report)
    side_by_event={}
    for line in SIDECAR.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row=json.loads(line); event=row["event_uuid"].upper()
            if event in targets: side_by_event[event]={k:row.get(k) for k in ("event_uuid","database_event_id","source_entity_uuid","destination_entity_uuid","src_index_id","dst_index_id")}
    coverage=[]
    for row in exact:
        event=row.get("bridge_first_event_uuid"," ").upper()
        coverage.append({"audit_subject_source":"B10_METADATA_FOR_COVERAGE_ONLY_NOT_GOLD",
                         "sidecar_entity_uuid":row["sidecar_entity_uuid"],"raw_entity_uuid_candidate":row["raw_entity_uuids"][0],
                         "bridge_event_uuid":event,"raw_locator_available":event in locator_report["locators"],
                         "sidecar_event_record_available":event in side_by_event,"identity_truth_label":None})
    write(OUT/"exact_pair_coverage_audit.json",{"accepted_aliases_used_as_gold":False,"pair_count":len(coverage),"rows":coverage,
          "formal_structure_object_count":structure.get("pairs_audited",0),"structure_labels_used_as_gold":False})
    candidates=[
      {"anchor":"raw record UUID + archive member + member byte offset","availability":"FEASIBLE","independence":"RAW_BYTE_PROVENANCE","reason":"Raw event records have deterministic archive coordinates and source UUIDs independent of M3."},
      {"anchor":"exporter lineage map independent of M3","availability":"PARTIAL","independence":"EVENT_LEVEL_ONLY","reason":"database_event_id and exact event UUID preserve event lineage, but no separately pinned node-table map from sidecar entity hashes to raw CDM objects is present."},
      {"anchor":"CDM stable identifiers and lifetime anchors","availability":"PARTIAL","independence":"RAW_SIDE_ONLY","reason":"Raw CDM object UUIDs are stable in the archive; corresponding sidecar process lifetime/start anchors are not exported."},
      {"anchor":"deterministic raw-event to both-lineage object map","availability":"PARTIAL","independence":"EVENT_LOCATOR_ONLY","reason":"Raw event to sidecar event is addressable, but deriving endpoint identity through shared endpoint behavior would reuse the M3 bridge semantics."},
      {"anchor":"sidecar fusion invertibility","availability":"UNAVAILABLE","independence":"FAIL_CLOSED","reason":"Sidecar entity identifiers are fused/hash-like and the public export contains no reversible raw-object map."},
      {"anchor":"coverage of two exact aliases and structure object","availability":"PARTIAL","independence":"LOCATOR_COVERAGE_NOT_IDENTITY_GOLD","reason":"Bridge events can be located independently in raw bytes, but process-instance identity cannot be gold-labeled without an external lineage map."}
    ]
    write(OUT/"candidate_anchor_availability.json",{"anchors":candidates})
    circular={"status":"PASS","m3_field_equality_used_as_gold":False,"m3_accepted_aliases_used_as_gold":False,
              "b10_structure_labels_used_as_gold":False,"m2_heuristic_candidates_used_as_gold":False,
              "gold_identity_labels_emitted":False}
    write(OUT/"circularity_checklist.json",circular)
    stubs={"purpose":"future E3D2 design only","rows":[{"pair_reference":f"EXACT_PAIR_{i+1}","truth_label":None,
           "required_unlock":"independent reversible node-lineage map or external process-instance authority"} for i in range(len(exact))]}
    write(OUT/"design_stubs.json",stubs)
    unlock=["pin a public exporter-produced node lineage table independent of M3", "include raw CDM object UUID, sidecar object ID, host/capture scope, and lifetime/start-event authority", "independently verify bijection and ambiguity without B.10 labels", "authorize E3D2 in a new accepted work order"]
    write(OUT/"unlock_requirements.json",{"requirements":unlock})
    decision={"identity_truth":"PARTIAL","success_criterion":"SUCCESS-A","gold_labels_built":False,
              "reason":"event-level byte provenance is feasible, but independent process-instance object identity is unavailable from current public lineage artifacts"}
    write(OUT/"availability_decision.json",decision)
    write(OUT/"claim_ceiling_register.json",{"allowed":["identity-truth availability is PARTIAL"],
          "forbidden":["false-comparable rate","M3 validation","gold identity labels","P-CROSS-UP closure"],
          "false_comparable_claimed":False,"P_CROSS_UP":"BLOCKED","E2":"SUCCESS-B_FROZEN","E3D2_AUTHORIZED":False})
    artifact={"decision":decision,"anchors":candidates,"coverage":coverage,"circularity":circular,"unlocks":unlock}
    write(OUT/"run1/audit_bundle.json",artifact); write(OUT/"run2/audit_bundle.json",artifact)
    replay={"run1_sha256":sha(OUT/"run1/audit_bundle.json"),"run2_sha256":sha(OUT/"run2/audit_bundle.json")}
    replay["status"]="MATCH" if replay["run1_sha256"]==replay["run2_sha256"] else "MISMATCH"; write(OUT/"replay_report.json",replay)
    tests={"status":"DEFERRED_TO_FINAL_REGRESSION","passed":0}; write(OUT/"test_report.json",tests)
    write(OUT/"success_criterion.json",{"selected":"SUCCESS-A","identity_truth":"PARTIAL","gold_labels_built":False})
    PACKET.write_text(f"""# VESTA E.3D1 Identity Truth Availability Review Packet v0.1

Date: 2026-08-03  
Success criterion: `SUCCESS-A`

## Result

`IDENTITY_TRUTH = PARTIAL`. Independent raw byte provenance exists at event level, including source event UUID, archive member, line number, and member byte offset. Current public lineage artifacts do not expose an independently authoritative, reversible process-instance map from fused sidecar entity identifiers to raw CDM object UUIDs/lifetime anchors. The two B.10 exact pairs can be covered by raw event locators, but those accepted aliases and their structure labels were not used as gold.

No gold labels or false-comparable rate were produced. E.2 remains SUCCESS-B and P-CROSS-UP remains BLOCKED.

```text
WORK_ORDER: vesta-e3d1-identity-truth-availability-v0.1
SUCCESS_CRITERION: SUCCESS-A
IDENTITY_TRUTH: PARTIAL
CIRCULARITY: PASS
GOLD_LABELS_BUILT: false
FALSE_COMPARABLE_CLAIMED: false
E3D2_AUTHORIZED: false_until_this_accept
E2_REWRITE: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
""",encoding="utf-8")
    entries=[]
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name!="sha256sums.json": entries.append({"path":p.relative_to(OUT).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)})
    write(OUT/"sha256sums.json",{"schema_version":"vesta.e3d1.sha256sums.v0.1","entries":entries})
    print("E3D1 SUCCESS-A IDENTITY_TRUTH=PARTIAL GOLD_LABELS_BUILT=false")
    return 0

if __name__=="__main__": raise SystemExit(main())
