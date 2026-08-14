from __future__ import annotations
import argparse, hashlib, json
from collections import defaultdict
from pathlib import Path
from typing import Any

WORK_ORDER="vesta-pids-qs1-prospective-question-surface-slot-design-freeze-v0.1"
RESULT_NAME="VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1"
MECHANISM_VERSION_ID="VESTA_QS1_QUESTION_SURFACE_v0.1"
QUESTION_TYPE="PROVENANCE_AWARE_ROUTE_SURFACE"
SELECTED_FAMILY="FAMILY_PROVENANCE_AWARE_ROUTE_SURFACE"
PARTITIONS=("graph_6","graph_11","graph_12","graph_13")
IS1="09-experiments/results/VESTA_PIDS_IS1_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_MECHANISM_AUDIT_v0.1"
VA1="09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
VD2="09-experiments/results/VESTA_PIDS_VD2_MB2_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTION_DIAGNOSIS_v0.1"
MB2="09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
VD1="09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1"
MU1="09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1"
MU1R="09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
MB1R="09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
ORTHRUS="09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PINS={
"QS1_DESIGN_SPEC":("docs/superpowers/specs/2026-08-13-vesta-pids-qs1-prospective-question-surface-design.md","acc4da337f009de478ecbad6a4c416aad7a8cfde734597d590f81e3430340d71"),
"IS1_REVIEW":("08-writing/vesta-pids-is1-investigationslot-admission-boundary-mechanism-audit-review-packet-v0.1-20260813.md","69466e8a8e5243fa40242b2ce47e881b44635bb08752964f9a9cd44073cd7f9d"),
"IS1_GATE":(f"{IS1}/vesta_pids_is1_gate_decision.json","a118af73f44524d9294b7f1a58385d00783859281ba7976307c23c4e6ed26b4c"),
"IS1_SPEC":(f"{IS1}/slot_admission_predicate_spec.json","1284b4529ec4339530ddea2ab2663df6982e4deeee48c0c35f9c1df6f7f8c49f"),
"IS1_NARROWNESS":(f"{IS1}/slot_narrowness_classification.json","12fe5f30e80777b129b258f6dee42b577e090952780cb28bbf085ed1af29aa12"),
"VA1_GATE":(f"{VA1}/vesta_pids_va1_gate_decision.json","8b439796512df4fe0aeb752a6578a43ae7583e76945b20104106a95b5d661b2c"),
"VA1_RUN_A":(f"{VA1}/activation_run_a.json","cfd0466692185edc4a1f62cfcc9073209c46c537bc89bd46d006ee6476a53885"),
"VA1_AUTHORITY":(f"{VA1}/query_scoped_cardinality_authority.json","3e703c0d60e3410ff1a2e5ccffa2671f5d0fd5c2278fc2b06079a69e78119498"),
"VD2_GATE":(f"{VD2}/vesta_pids_vd2_gate_decision.json","df1954ee2419ce97ff43bb7a91043ad8701058cf07a7fab899fa5d098378a192"),
"MB2_GATE":(f"{MB2}/vesta_pids_mb2_gate_decision.json","44f1354a021e574c0a54e884e29925c6d7494766c92dc1b93d0dbb55a731fe21"),
"VD1_GATE":(f"{VD1}/vesta_pids_vd1_gate_decision.json","478b05689eeff1d07aecc4c0fac161b0155bc05936e8e86fdb348a2bf6b4da53"),
"MU1_GATE":(f"{MU1}/vesta_pids_mu1_gate_decision.json","17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
"MU1R_BINDING":(f"{MU1R}/index_id_to_entity_uuid_binding_table.jsonl","81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"),
"HT1_GATE":("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/vesta_pids_ht1_gate_decision.json","cdcdda56e8a39cffef1bc8427d998129418ee3b34cc9518f5d65ea68644aea58"),
"HT2_GATE":("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json","8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011"),
"NB1_GATE":("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json","fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
"SCIENCE":("08-writing/研究考察报告v0.2.md","6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}

def canonical(v:Any)->bytes:return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(8*1024*1024),b""):h.update(c)
 return h.hexdigest()
def load(p:Path)->Any:return json.loads(p.read_text(encoding="utf-8"))
def jsonl(p:Path):return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x]
def write(p:Path,v:Any):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(canonical(v))

def phase0(repo:Path,out:Path):
 forbidden=("candidate_family_specs.json","qs1_per_partition_slot_surface_table.json")
 if any((out/x).exists() for x in forbidden):raise SystemExit("BLOCKED_PHASE0_AFTER_DESIGN_OR_MATERIALIZATION")
 out.mkdir(parents=True,exist_ok=True);rows=[]
 for pid,(rel,expected) in sorted(PINS.items()):
  actual=sha(repo/rel) if (repo/rel).is_file() else None;rows.append({"pin_id":pid,"path":rel,"expected_sha256":expected,"actual_sha256":actual,"status":"MATCH" if actual==expected else "MISMATCH"})
 pins={"work_order":WORK_ORDER,"n_pins":len(rows),"n_mismatch":sum(r["status"]!="MATCH" for r in rows),"rows":rows};pins["status"]="MATCH" if pins["n_mismatch"]==0 else "MISMATCH";write(out/"entry_pin_validation.json",pins)
 if pins["status"]!="MATCH":raise SystemExit("BLOCKED_ENTRY_PIN_MISMATCH")
 docs={
 "is1_va1_preservation.json":{"work_order":WORK_ORDER,"is1_preserved":True,"va1_historical_preserved":True,"vd2_preserved":True,"mb2_preserved":True,"historical_bytes_rewritten":False,"status":"PRESERVED"},
 "design_motivation_register.json":{"work_order":WORK_ORDER,"motivation":"IS1 classified the historical single-focal declaration as semantically narrow","gt_targets":[],"vd1_gt8_used":False,"is1_fate_overlay_used":False,"mb2_scores_used":False,"motivation_is_not_admission_label":True,"status":"FROZEN"},
 "anti_gt_label_fence.json":{"work_order":WORK_ORDER,"fate_table_used_as_admission_label":False,"gt_uuid_chase":False,"score_chase":False,"poi_radius_expansion":False,"gt_characterization_planned":False,"status":"FROZEN"},
 "design_space_plan.json":{"work_order":WORK_ORDER,"candidate_family_ids":["FAMILY_VA1_SINGLE_FOCAL_CAUSAL_ROUTE","FAMILY_MULTI_EVIDENCE_POI_ADJACENT_SURFACE",SELECTED_FAMILY],"baseline_only":"FAMILY_VA1_SINGLE_FOCAL_CAUSAL_ROUTE","selection_criteria":["S1","S2","S3","S4","S5","S6"],"selected_family_expected":SELECTED_FAMILY,"mechanism_version_id":MECHANISM_VERSION_ID,"question_type":QUESTION_TYPE,"frozen_before_materialization":True,"frozen_before_gt_characterization":True,"status":"FROZEN"},
 "outcome_blind_attestation.json":{"work_order":WORK_ORDER,"gt_read":False,"fate_read":False,"evaluator_read":False,"score_used_for_design_selection":False,"selection_before_materialization":True,"gt_characterization_omitted":True,"status":"PASS"}}
 for n,v in docs.items():write(out/n,v)
 write(out/"phase0_freeze_manifest.json",{"work_order":WORK_ORDER,"entry_pin_validation_sha256":sha(out/"entry_pin_validation.json"),"documents":[{"path":n,"sha256":sha(out/n)} for n in sorted(docs)],"status":"FROZEN_PASS"})

def design(repo:Path,out:Path):
 if load(out/"phase0_freeze_manifest.json")["status"]!="FROZEN_PASS":raise SystemExit("PHASE0_NOT_FROZEN")
 families=[
 {"family_id":"FAMILY_VA1_SINGLE_FOCAL_CAUSAL_ROUTE","role":"HISTORICAL_BASELINE_ONLY","question":"What is one primary route explaining one partition-scoped focal POI?","object_of_inquiry":"single focal primary explanation","admission_universe":"sealed VA1 selected focal and retained edges","membership_predicate":"declare focal only; retained edges support only","declaration_vs_support_policy":"FOCAL_DECLARED_EDGES_SUPPORT","cardinality_policy":"AT_MOST_ONE","non_goals":["new mechanism","broader declaration"]},
 {"family_id":"FAMILY_MULTI_EVIDENCE_POI_ADJACENT_SURFACE","role":"PROSPECTIVE_REJECTED","question":"What evidence is adjacent to every fixed eligible POI in one partition?","object_of_inquiry":"multi-focal POI-adjacent evidence","admission_universe":"MU1 fixed POIs and incoming edges","membership_predicate":"all eligible POIs plus bounded incoming evidence","declaration_vs_support_policy":"ALL_ELIGIBLE_POI_EVIDENCE_DECLARED","cardinality_policy":"AT_MOST_ONE_PRIMARY_PER_LATER_REQUEST","non_goals":["GT chase"],"rejection_reason":"changes focal multiplicity and declaration semantics together"},
 {"family_id":SELECTED_FAMILY,"role":"PROSPECTIVE_SELECTED","question":"For one fixed partition-scoped focal POI, what bounded provenance-bearing incoming evidence jointly defines the route-explanation request?","object_of_inquiry":"bounded provenance-aware evidence surface for later route explanation","admission_universe":"MU1 fixed y_hat=1 POIs plus pinned incoming graph edges","membership_predicate":"same VA1 selection; declare focal/source entity UUIDs, retained event UUIDs, and provenance refs","declaration_vs_support_policy":"RETAINED_EDGE_EVIDENCE_DECLARED_AND_SUPPORTED","cardinality_policy":"AT_MOST_ONE_PRIMARY_EXPLANATION_UNCHANGED","non_goals":["attack truth","node dump","GT coverage","downstream answer"]}]
 write(out/"candidate_family_specs.json",{"work_order":WORK_ORDER,"n_candidate_families":3,"families":families,"gt_features":[],"status":"FROZEN_GT_BLIND"})
 rubric={"S1":"explicit investigation meaning","S2":"deterministic MU1-only constructibility","S3":"broader than VA1 declaration by sealed structural metric","S4":"partition and detector-seed provenance preserved","S5":"no HT2 or AT_MOST_ONE rewrite","S6":"dual-generation and independent replay"}
 scores={"FAMILY_MULTI_EVIDENCE_POI_ADJACENT_SURFACE":{"S1":True,"S2":True,"S3":True,"S4":True,"S5":True,"S6":True,"isolation_penalty":"MULTI_FOCAL_AND_DECLARATION_CHANGE_CONFOUNDED"},SELECTED_FAMILY:{k:True for k in rubric}}
 write(out/"selection_rubric.json",{"work_order":WORK_ORDER,"criteria":rubric,"frozen_before_materialization":True,"gt_or_fate_criteria":[],"status":"FROZEN"})
 write(out/"selected_family_decision.json",{"work_order":WORK_ORDER,"selected_family":SELECTED_FAMILY,"decision_basis":"meets S1-S6 with declaration-only semantic change and no focal multiplicity change","rubric_scores":scores,"gt_read":False,"fate_table_used":False,"scores_used":False,"status":"SELECTED_GT_BLIND"})
 charter={"work_order":WORK_ORDER,"mechanism_version_id":MECHANISM_VERSION_ID,"question_type":QUESTION_TYPE,"investigation_question_statement":families[2]["question"],"object_of_inquiry":families[2]["object_of_inquiry"],"single_value_semantics":"one later primary explanation may answer the bounded evidence-surface request; declared evidence is not itself the answer","reality_uniqueness_claimed":False,"gt_blind":True,"status":"FROZEN"};write(out/"qs1_question_semantics_charter.json",charter)
 spec={"work_order":WORK_ORDER,"mechanism_version_id":MECHANISM_VERSION_ID,"question_type":QUESTION_TYPE,"selected_family":SELECTED_FAMILY,"partition_binding":list(PARTITIONS),"poi_seed_selection":"MU1 y_hat=1 only","candidate_edge_predicate":"dst is fixed POI","dedup_key":["timestamp_nanos","event_uuid","int(src)","int(dst)"],"eligibility":"at least 2 unique incoming edges","focal_selection":"minimum numeric eligible POI","retention":"first 8 sorted unique edges","declaration_membership":"focal and source canonical entity UUIDs plus retained event UUIDs and provenance refs","support_membership":"same bounded retained-edge evidence","forbidden_inputs":["GT","IS1 fate table","VD1 GT8","evaluator","MB2 score"],"expected_aggregate_declaration_nodes":6,"expected_aggregate_declaration_events":12,"mismatch_policy":"FAIL_CLOSED_SUCCESS_B","status":"FROZEN_GT_BLIND"};write(out/"qs1_slot_admission_predicate_spec.json",spec)
 old=load(repo/VA1/"query_scoped_cardinality_authority.json")
 authority={"work_order":WORK_ORDER,"mechanism_version_id":MECHANISM_VERSION_ID,"question_type":QUESTION_TYPE,"answer_cardinality":"AT_MOST_ONE","scope_of_authority":"QS1_PARTITION_SCOPED_PRIMARY_EXPLANATION_OUTPUT_ONLY","cardinality_statement":"zero or one later primary explanation may be emitted for a frozen QS1 surface; evidence co-occurrence is not denied","reality_uniqueness_claimed":False,"ground_truth_independent":True,"result_blind":True,"rewritten":False,"source_va1_authority_sha256":sha(repo/VA1/"query_scoped_cardinality_authority.json"),"source_va1_authority_hash":old["authority_hash"],"status":"FROZEN_BEFORE_MATERIALIZATION"};authority["authority_hash"]=hashlib.sha256(canonical({k:v for k,v in authority.items() if k!="authority_hash"})).hexdigest();write(out/"qs1_cardinality_authority.json",authority)
 (out/"qs1_mechanism_version_id.txt").write_text(MECHANISM_VERSION_ID+"\n",encoding="utf-8",newline="\n")
 write(out/"design_freeze_manifest.json",{"work_order":WORK_ORDER,"mechanism_version_id":MECHANISM_VERSION_ID,"question_type":QUESTION_TYPE,"documents":[{"path":n,"sha256":sha(out/n)} for n in ("candidate_family_specs.json","selection_rubric.json","selected_family_decision.json","qs1_question_semantics_charter.json","qs1_slot_admission_predicate_spec.json","qs1_cardinality_authority.json","qs1_mechanism_version_id.txt")],"status":"FROZEN_BEFORE_MATERIALIZATION"})

def materialize(repo:Path,out:Path):
 import torch
 freeze=load(out/"design_freeze_manifest.json")
 if freeze["status"]!="FROZEN_BEFORE_MATERIALIZATION":raise SystemExit("DESIGN_NOT_FROZEN")
 projection=jsonl(repo/MB1R/"shared_mu1_detector_projection.jsonl");pois={str(r["node_id"]) for r in projection if r["y_hat"]==1};manifest=load(repo/MB1R/"shared_mu1_graph_manifest.json")
 incoming={p:defaultdict(list) for p in PARTITIONS};pin_matches=0
 for row in manifest["rows"]:
  path=repo/ORTHRUS/row["path"]
  if sha(path)!=row["sha256"]:raise SystemExit("MU1_GRAPH_PIN_MISMATCH")
  pin_matches+=1;g=torch.load(path,map_location="cpu");p=row["partition"]
  for src,dst,_key,data in g.edges(keys=True,data=True):
   if str(dst) in pois:incoming[p][str(dst)].append({"src":str(src),"dst":str(dst),"event_uuid":str(data["event_uuid"]).lower(),"event_type":str(data["label"]),"timestamp_nanos":int(data["time"]),"graph_sha256":row["sha256"],"time_window":int(row["time_window"])})
 selected={}
 for p in PARTITIONS:
  eligible=[]
  for poi,rs in incoming[p].items():
   unique={(r["timestamp_nanos"],r["event_uuid"],int(r["src"]),int(r["dst"])):r for r in rs};ordered=[unique[k] for k in sorted(unique)]
   if len(ordered)>=2:eligible.append((int(poi),ordered[:8]))
  if not eligible:raise SystemExit("NO_ELIGIBLE_FOCAL")
  selected[p]=min(eligible,key=lambda x:x[0])[1]
 binding={str(r["index_id"]):r["canonical_entity_uuid"] for r in jsonl(repo/MU1R/"index_id_to_entity_uuid_binding_table.jsonl")}
 rows=[];all_nodes=set();all_events=set()
 for p in PARTITIONS:
  edges=selected[p];focal=edges[0]["dst"];nodes=sorted({binding[v] for e in edges for v in (e["src"],e["dst"])});events=sorted({e["event_uuid"] for e in edges});all_nodes.update(nodes);all_events.update(events)
  provenance=[{"event_uuid":e["event_uuid"],"event_type":e["event_type"],"timestamp_nanos":e["timestamp_nanos"],"graph_sha256":e["graph_sha256"],"time_window":e["time_window"],"source_index_id":e["src"],"focal_index_id":e["dst"],"source_canonical_entity_uuid":binding[e["src"]],"focal_canonical_entity_uuid":binding[e["dst"]]} for e in edges]
  slot_id=f"QS1-{p}-PROVENANCE-AWARE-ROUTE-SURFACE-{focal}"
  slot={"mechanism_version_id":MECHANISM_VERSION_ID,"question_type":QUESTION_TYPE,"selected_family":SELECTED_FAMILY,"slot_id":slot_id,"partition":p,"detector_seed_ref":f"MU1:y_hat=1:{focal}","focal_index_id":focal,"focal_canonical_entity_uuid":binding[focal],"declaration_node_uuids":nodes,"declaration_event_uuids":events,"support_node_uuids":nodes,"support_event_uuids":events,"provenance_records":provenance,"answer_cardinality":"AT_MOST_ONE","gt_read":False};slot["slot_sha256"]=hashlib.sha256(canonical(slot)).hexdigest()
  rows.append(slot)
 if len(all_nodes)!=6 or len(all_events)!=12:raise SystemExit(f"BLOCKED_EXPECTED_6_12_GOT_{len(all_nodes)}_{len(all_events)}")
 table={"work_order":WORK_ORDER,"mechanism_version_id":MECHANISM_VERSION_ID,"question_type":QUESTION_TYPE,"rows":rows,"n_partitions":4,"aggregate_declaration_nodes":len(all_nodes),"aggregate_declaration_events":len(all_events),"aggregate_support_nodes":len(all_nodes),"aggregate_support_events":len(all_events),"graph_pins_match":pin_matches,"gt_read":False,"status":"MATERIALIZED_MATCH_EXPECTATION"};write(out/"qs1_per_partition_slot_surface_table.json",table)
 write(out/"qs1_aggregate_surface_census.json",{"work_order":WORK_ORDER,"declaration_node_uuids":sorted(all_nodes),"declaration_event_uuids":sorted(all_events),"support_node_uuids":sorted(all_nodes),"support_event_uuids":sorted(all_events),"declaration_nodes":len(all_nodes),"declaration_events":len(all_events),"support_nodes":len(all_nodes),"support_events":len(all_events),"expected_6_12_match":True,"status":"PASS"})
 write(out/"qs1_vs_va1_surface_delta.json",{"work_order":WORK_ORDER,"metric":"GT_BLIND_DECLARATION_SURFACE_CARDINALITY","va1_declaration_nodes":3,"va1_declaration_events":0,"qs1_declaration_nodes":len(all_nodes),"qs1_declaration_events":len(all_events),"delta_nodes":len(all_nodes)-3,"delta_events":len(all_events),"broader_than_va1_declaration_by_sealed_metric":True,"focal_selection_changed":False,"retained_edge_universe_changed":False,"gt_read":False,"status":"BROADER"})
 va1=load(repo/VA1/"activation_run_a.json");matches=[]
 for row in rows:
  p=row["partition"];raw=va1["partitions"][p]["raw_edge_candidates"];matches.append(raw==selected[p])
 write(out/"qs1_membership_replay_report.json",{"work_order":WORK_ORDER,"n_partitions":4,"n_raw_edge_selection_match":sum(matches),"selected_edges_match_sealed_va1_gt_blind_retained_edges":all(matches),"surface_recomputed_from_pinned_mu1_graphs":True,"aggregate_6_12_match":len(all_nodes)==6 and len(all_events)==12,"gt_read":False,"status":"MATCH" if all(matches) else "MISMATCH"})
 if not all(matches):raise SystemExit("BLOCKED_SURFACE_REPLAY_MISMATCH")

def closeout(repo:Path,out:Path):
 replay=load(out/"qs1_membership_replay_report.json");census=load(out/"qs1_aggregate_surface_census.json");delta=load(out/"qs1_vs_va1_surface_delta.json")
 if replay["status"]!="MATCH" or not census["expected_6_12_match"]:raise SystemExit("BLOCKED_REPLAY_OR_COUNT_MISMATCH")
 write(out/"runtime_counter_report.json",{"work_order":WORK_ORDER,"n_va1_slot_rewrites":0,"n_mb2_reruns":0,"n_downstream_hypothesis_activations":0,"n_matched_input_comparisons":0,"n_ht2_edits":0,"n_poi_radius_gt_chase":0,"detection_rerun":False,"status":"PASS"})
 write(out/"gt_characterization_status.json",{"work_order":WORK_ORDER,"gt_characterization_executed":False,"gt_characterization_omitted":True,"reason":"not required for GT-blind structural design success","status":"OMITTED_BY_DESIGN"})
 gate={"work_order":WORK_ORDER,"success_criterion":"SUCCESS-A","vesta_pids_qs1_gate":"PASS_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FROZEN","va1_historical_preserved":True,"is1_preserved":True,"design_gt_blind":True,"fate_table_used_as_admission_label":False,"n_candidate_families":3,"selected_family":SELECTED_FAMILY,"mechanism_version_id":MECHANISM_VERSION_ID,"question_type":QUESTION_TYPE,"broader_than_va1_declaration_by_sealed_metric":delta["broader_than_va1_declaration_by_sealed_metric"],"qs1_declaration_nodes":census["declaration_nodes"],"qs1_declaration_events":census["declaration_events"],"qs1_support_nodes":census["support_nodes"],"qs1_support_events":census["support_events"],"at_most_one_rewritten":False,"at_most_one_rewrite_justified":"na","downstream_comparison_executed":False,"mb2_rerun_for_tuning":False,"detection_rerun":False,"slot_design_executed":True,"historical_va1_slot_fixed":False,"gt_characterization_executed":False,"superiority_authorized":False,"fix_authorized_by_this_result":False,"va2_or_mb3_requestable":True,"vd2_preserved":True,"va1_preserved":True,"mb2_preserved":True,"vd1_preserved":True,"mu1_preserved":True,"mu1r_preserved":True,"ht1_preserved":True,"ht2_preserved":True,"nv3_preserved":True,"nb1_preserved":True,"ei1_requestable":False,"hi4f_t_r3_requestable":False,"track_f_changed":False,"c2_preserved":True,"hi3r_preserved":True,"git":"no stage/commit/push/PR","request":"Reviewer #1 accept | request_revision | reject"};write(out/"vesta_pids_qs1_gate_decision.json",gate)

def main():
 ap=argparse.ArgumentParser();ap.add_argument("action",choices=("phase0","design","materialize","closeout"));ap.add_argument("--repo",type=Path,default=Path(__file__).resolve().parents[2]);ap.add_argument("--out",type=Path);a=ap.parse_args();repo=a.repo.resolve();out=(a.out or repo/"09-experiments/results"/RESULT_NAME).resolve();{"phase0":phase0,"design":design,"materialize":materialize,"closeout":closeout}[a.action](repo,out);print(json.dumps({"action":a.action,"status":"COMPLETE","work_order":WORK_ORDER},sort_keys=True))
if __name__=="__main__":main()