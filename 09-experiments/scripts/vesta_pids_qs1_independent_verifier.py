from __future__ import annotations
import argparse,hashlib,json,subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any
PARTITIONS=("graph_6","graph_11","graph_12","graph_13")
VA1="09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1";MB1R="09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1";MU1R="09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1";ORTHRUS="09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
VERSION="VESTA_QS1_QUESTION_SURFACE_v0.1";QTYPE="PROVENANCE_AWARE_ROUTE_SURFACE";FAMILY="FAMILY_PROVENANCE_AWARE_ROUTE_SURFACE"
def canonical(v:Any):return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(p:Path):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(8*1024*1024),b""):h.update(c)
 return h.hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def jsonl(p):return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x]
def main():
 import torch
 ap=argparse.ArgumentParser();ap.add_argument("--repo",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args();repo=a.repo.resolve();out=a.out.resolve();checks=[]
 def check(cid,ok,obs=None):checks.append({"check_id":cid,"status":"MATCH" if ok else "MISMATCH","observed":obs})
 entry=load(out/"entry_pin_validation.json");check("ENTRY_17",entry["n_pins"]==17 and entry["n_mismatch"]==0,[entry["n_pins"],entry["n_mismatch"]]);check("ENTRY_REHASH",all(sha(repo/r["path"])==r["expected_sha256"]==r["actual_sha256"] for r in entry["rows"]),17)
 phase0=load(out/"phase0_freeze_manifest.json");check("PHASE0_FROZEN",phase0["status"]=="FROZEN_PASS",phase0["status"]);check("PHASE0_HASHES",all(sha(out/r["path"])==r["sha256"] for r in phase0["documents"]),len(phase0["documents"]))
 blind=load(out/"outcome_blind_attestation.json");check("GT_BLIND",not blind["gt_read"] and not blind["fate_read"] and not blind["evaluator_read"] and blind["gt_characterization_omitted"],blind)
 freeze=load(out/"design_freeze_manifest.json");check("VERSION_QTYPE",freeze["mechanism_version_id"]==VERSION and freeze["question_type"]==QTYPE,[freeze["mechanism_version_id"],freeze["question_type"]]);check("DESIGN_HASHES",all(sha(out/r["path"])==r["sha256"] for r in freeze["documents"]),len(freeze["documents"]))
 fam=load(out/"candidate_family_specs.json");check("FAMILIES_3",fam["n_candidate_families"]==3 and fam["gt_features"]==[],fam["n_candidate_families"]);decision=load(out/"selected_family_decision.json");check("FAMILY_SELECTED_GT_BLIND",decision["selected_family"]==FAMILY and not decision["gt_read"] and not decision["fate_table_used"] and not decision["scores_used"],decision["selected_family"])
 authority=load(out/"qs1_cardinality_authority.json");check("AT_MOST_ONE_UNCHANGED",authority["answer_cardinality"]=="AT_MOST_ONE" and authority["rewritten"] is False and not authority["reality_uniqueness_claimed"],authority["answer_cardinality"])
 pois={str(r["node_id"]) for r in jsonl(repo/MB1R/"shared_mu1_detector_projection.jsonl") if r["y_hat"]==1};check("POIS_17",len(pois)==17,len(pois));manifest=load(repo/MB1R/"shared_mu1_graph_manifest.json");incoming={p:defaultdict(list) for p in PARTITIONS};pins=0
 for row in manifest["rows"]:
  path=repo/ORTHRUS/row["path"];pins+=sha(path)==row["sha256"];g=torch.load(path,map_location="cpu");p=row["partition"]
  for src,dst,_key,data in g.edges(keys=True,data=True):
   if str(dst) in pois:incoming[p][str(dst)].append({"src":str(src),"dst":str(dst),"event_uuid":str(data["event_uuid"]).lower(),"event_type":str(data["label"]),"timestamp_nanos":int(data["time"]),"graph_sha256":row["sha256"],"time_window":int(row["time_window"])})
 check("GRAPH_PINS_333",pins==len(manifest["rows"])==333,pins);selected={}
 for p in PARTITIONS:
  eligible=[]
  for poi,rs in incoming[p].items():
   unique={(r["timestamp_nanos"],r["event_uuid"],int(r["src"]),int(r["dst"])):r for r in rs};ordered=[unique[k] for k in sorted(unique)]
   if len(ordered)>=2:eligible.append((int(poi),ordered[:8]))
  selected[p]=min(eligible,key=lambda x:x[0])[1]
 va1=load(repo/VA1/"activation_run_a.json");check("RAW_EDGES_4",all(selected[p]==va1["partitions"][p]["raw_edge_candidates"] for p in PARTITIONS),{p:len(selected[p]) for p in PARTITIONS});check("FOCALS",{p:selected[p][0]["dst"] for p in PARTITIONS}=={"graph_6":"1209717","graph_11":"1978297","graph_12":"990846","graph_13":"990846"},{p:selected[p][0]["dst"] for p in PARTITIONS})
 binding={str(r["index_id"]):r["canonical_entity_uuid"] for r in jsonl(repo/MU1R/"index_id_to_entity_uuid_binding_table.jsonl")};nodes=set();events=set()
 for p in PARTITIONS:
  nodes.update(binding[v] for e in selected[p] for v in (e["src"],e["dst"]));events.update(e["event_uuid"] for e in selected[p])
 check("SURFACE_6_12",len(nodes)==6 and len(events)==12,[len(nodes),len(events)]);table=load(out/"qs1_per_partition_slot_surface_table.json");check("TABLE_4",table["n_partitions"]==4 and table["graph_pins_match"]==333 and not table["gt_read"],table["n_partitions"]);check("TABLE_SURFACE_MATCH",{x for r in table["rows"] for x in r["declaration_node_uuids"]}==nodes and {x for r in table["rows"] for x in r["declaration_event_uuids"]}==events,[len(nodes),len(events)])
 replay=load(out/"qs1_membership_replay_report.json");check("REPLAY_MATCH",replay["status"]=="MATCH" and replay["n_raw_edge_selection_match"]==4 and replay["aggregate_6_12_match"] and not replay["gt_read"],replay["status"]);delta=load(out/"qs1_vs_va1_surface_delta.json");check("DELTA_3_12",delta["delta_nodes"]==3 and delta["delta_events"]==12 and delta["broader_than_va1_declaration_by_sealed_metric"] and not delta["focal_selection_changed"] and not delta["retained_edge_universe_changed"],[delta["delta_nodes"],delta["delta_events"]])
 counters=load(out/"runtime_counter_report.json");zero=("n_va1_slot_rewrites","n_mb2_reruns","n_downstream_hypothesis_activations","n_matched_input_comparisons","n_ht2_edits","n_poi_radius_gt_chase");check("ZERO_FORBIDDEN_RUNTIME",all(counters[k]==0 for k in zero) and not counters["detection_rerun"],counters);gt=load(out/"gt_characterization_status.json");check("GT_CHARACTERIZATION_OMITTED",not gt["gt_characterization_executed"] and gt["gt_characterization_omitted"],gt["status"])
 gate=load(out/"vesta_pids_qs1_gate_decision.json");check("GATE_SUCCESS_A",gate["success_criterion"]=="SUCCESS-A" and gate["vesta_pids_qs1_gate"]=="PASS_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FROZEN",gate["vesta_pids_qs1_gate"]);staged=subprocess.run(["git","diff","--cached","--quiet"],cwd=repo).returncode!=0;check("GIT_NOT_STAGED",not staged,staged)
 mismatch=sum(r["status"]!="MATCH" for r in checks);report={"schema_version":"vesta-pids-qs1-independent-verifier-v0.1","generator_module_imported":False,"third_raw_graph_replay":True,"gt_read":False,"checks":checks,"n_checks":len(checks),"n_match":len(checks)-mismatch,"n_mismatch":mismatch,"status":"MATCH" if mismatch==0 else "MISMATCH"};(out/"independent_verifier_report.json").write_bytes(canonical(report));print(json.dumps({"checks":len(checks),"mismatch":mismatch,"status":report["status"]},sort_keys=True));return 0 if mismatch==0 else 2
if __name__=="__main__":raise SystemExit(main())