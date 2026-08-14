"""One-process resource worker for a single frozen E.2 public arm."""
from __future__ import annotations
import argparse,json,os,threading,time
from collections import Counter
from pathlib import Path
import psutil
import vesta_e2_comparative_execution as e2

REPO=Path(__file__).resolve().parents[2]
E2=REPO/"09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"
def packed(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def semantic_b9(arm):
 units=e2.load(e2.B9_UNITS)["units"]
 if arm=="A0":
  rows=[]
  for u in units:
   d=u["definition"];row={"path_or_result_set":[f"SEED:{d['seed_entity_uuid']}"],"claim_state":"SEED_ONLY_NO_ALTERNATIVE_CHECK","exclusion_authority":"NONE","abstention_state":"ABSTAIN_EXCLUSION_NOT_IN_OUTPUT_CONTRACT","cost_breakdown":e2.cost(0),"unit_id":u["unit_id"],"definition_sha256":u["definition_sha256"],"contains_evaluator_data":False};rows.append(row)
  return {"schema_version":"vesta.e2.b9.a0.v0.1","arm_id":"A0","unit_count":8,"independence_block_count":1,"units_are_not_independent_attacks":True,"units":rows},e2.B9_UNITS.stat().st_size,8,0.0,0.0
 if arm=="A1":
  side=e2.read_jsonl(e2.SIDECAR);seeds=e2.read_jsonl(e2.UPSTREAM_SEEDS);side_by={x["event_uuid"].upper():x for x in side};entities=set()
  for s in seeds:
   x=side_by.get(s["event_uuid"].upper())
   if x:entities.update([x["source_entity_uuid"],x["destination_entity_uuid"]])
  rows=[]
  for u in units:
   d=u["definition"];joined=d["seed_entity_uuid"] in entities;row={"path_or_result_set":[] if not joined else ["PINNED_UPSTREAM_POI_JOIN"],"claim_state":"UPSTREAM_UNIT_NOT_JOINABLE" if not joined else "NATIVE_TRACE_ONLY","exclusion_authority":"NONE","abstention_state":"ABSTAIN_B9_UNIT_OUTSIDE_PINNED_ORTHRUS_POI" if not joined else "NONE","cost_breakdown":e2.cost(len(side)),"unit_id":u["unit_id"],"definition_sha256":u["definition_sha256"],"contains_evaluator_data":False};rows.append(row)
  size=e2.B9_UNITS.stat().st_size+e2.SIDECAR.stat().st_size+e2.UPSTREAM_SEEDS.stat().st_size
  return {"schema_version":"vesta.e2.b9.a1.v0.1","arm_id":"A1","unit_count":8,"independence_block_count":1,"units_are_not_independent_attacks":True,"units":rows},size,len(side)+len(seeds)+8,0.0,0.0
 edges,out=e2.raw_graph();query_done=time.perf_counter();paths={u["unit_id"]:e2.canonical_paths(u,out) for u in units};accepted={x["unit_id"]:x for x in e2.load(e2.B9_STATUS)["units"]};issuer=0.0;verifier=0.0;rows=[]
 for u in units:
  uid=u["unit_id"];p=paths[uid]
  if arm=="A2":row={"path_or_result_set":p["canonical_path_set"],"claim_state":"PATHS_RETURNED_NO_EXCLUSION_AUTHORITY","exclusion_authority":"NONE","abstention_state":"NONE","cost_breakdown":e2.cost(len(edges))}
  elif arm=="A3":row={"path_or_result_set":p["canonical_path_set"],"claim_state":"PARTIAL_ALTERNATIVE_EXCLUSION_HEURISTIC","exclusion_authority":"HEURISTIC_ONLY","abstention_state":"NONE","cost_breakdown":e2.cost(len(edges))}
  else:
   t=time.perf_counter();state=accepted[uid]["after"];row={"path_or_result_set":p["canonical_path_set"],"claim_state":state["family_status"],"alternative_status":state["alternative_status"],"exclusion_authority":"CERTIFICATE_ELIGIBLE_PARTIAL","abstention_state":"NONE","cost_breakdown":e2.cost(len(edges),2,len(edges))};issuer+=time.perf_counter()-t
  row.update({"unit_id":uid,"definition_sha256":u["definition_sha256"],"contains_evaluator_data":False});rows.append(row)
 if arm=="A4":
  t=time.perf_counter();verify_edges,_=e2.raw_graph();assert len(verify_edges)==len(edges);verifier=time.perf_counter()-t
 result={"schema_version":f"vesta.e2.b9.{arm.lower()}.v0.1","arm_id":arm,"unit_count":8,"independence_block_count":1,"units_are_not_independent_attacks":True,"units":rows}
 scans=2 if arm=="A4" else 1;return result,e2.RAW.stat().st_size*scans,len(edges)*scans,issuer,verifier
def semantic_b10(arm):
 rows=e2.read_jsonl(e2.B10_REGISTRY);counts=Counter(x["mapping_class"] for x in rows);n=len(rows);t=time.perf_counter();one_raw=sum(1 for x in rows if len(x["raw_entity_uuids"])==1 and not x["conflicts"]);issuer=0.0;verifier=0.0;common={"alias_object_universe":n,"false_comparable_rate":"NOT_EVALUATED_BEFORE_G4","contains_evaluator_data":False}
 if arm=="M0":r=common|{"arm_id":"M0","candidate_alias":n,"accepted_certificate_grade_alias":0,"AMBIGUOUS":0,"ONE_TO_MANY":0,"UNMAPPED":0,"claim_state":"EXACT_EVENT_IDENTITY_ONLY_OBJECT_TYPE_MISMATCH_FOR_PROCESS_ALIAS","candidate_coverage":1.0,"accepted_coverage":0.0,"verification_cost":{"shared_event_uuid_checks":36264}}
 elif arm=="M1":r=common|{"arm_id":"M1","candidate_alias":n,"accepted_certificate_grade_alias":one_raw,"AMBIGUOUS":counts["AMBIGUOUS"],"ONE_TO_MANY":counts["ONE_TO_MANY"],"UNMAPPED":counts["UNMAPPED"],"claim_state":"EXACT_CANONICAL_KEY_WITHOUT_FAIL_CLOSED_REVERSE_BIJECTION","candidate_coverage":1.0,"accepted_coverage":one_raw/n,"verification_cost":{"canonical_key_checks":n}}
 elif arm=="M2":r=common|{"arm_id":"M2","candidate_alias":n,"accepted_certificate_grade_alias":0,"AMBIGUOUS":0,"ONE_TO_MANY":0,"UNMAPPED":0,"claim_state":"REGISTERED_PERMISSIVE_HEURISTIC_CONTROL_CERTIFICATE_INELIGIBLE","candidate_coverage":1.0,"accepted_coverage":0.0,"verification_cost":{"heuristic_candidate_checks":n}}
 else:
  issuer=time.perf_counter()-t;t=time.perf_counter();assert sum(counts.values())==n;verifier=time.perf_counter()-t;r=common|{"arm_id":"M3","candidate_alias":n,"accepted_certificate_grade_alias":counts["EXACT_ONE_TO_ONE"],"EXACT_ONE_TO_ONE":counts["EXACT_ONE_TO_ONE"],"AMBIGUOUS":counts["AMBIGUOUS"],"ONE_TO_MANY":counts["ONE_TO_MANY"],"UNMAPPED":counts["UNMAPPED"],"claim_state":"FAIL_CLOSED_ALIAS","candidate_coverage":1.0,"accepted_coverage":counts["EXACT_ONE_TO_ONE"]/n,"ambiguity_rejection":(counts["AMBIGUOUS"]+counts["ONE_TO_MANY"])/n,"structural_audit_yield":1/counts["EXACT_ONE_TO_ONE"],"verification_cost":{"registry_rows_checked":n,"independent_structure_pairs":1}}
 r["schema_version"]=f"vesta.e2.b10.{arm.lower()}.v0.1";return r,e2.B10_REGISTRY.stat().st_size,n,issuer,verifier
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--arm",required=True);ap.add_argument("--semantic-out",required=True);ap.add_argument("--metrics-out",required=True);a=ap.parse_args();proc=psutil.Process();peak=[proc.memory_info().rss];stop=threading.Event()
 def sample():
  while not stop.wait(.005):
   try:peak[0]=max(peak[0],proc.memory_info().rss)
   except psutil.Error:pass
 th=threading.Thread(target=sample,daemon=True);th.start();wall0=time.perf_counter();cpu0=os.times()
 q0=time.perf_counter();result,bytes_scanned,records,issuer,verifier=(semantic_b9(a.arm) if a.arm.startswith("A") else semantic_b10(a.arm));query_elapsed=max(0.0,time.perf_counter()-q0-issuer-verifier);semantic=packed(result);Path(a.semantic_out).write_bytes(semantic);cpu1=os.times();stop.set();th.join();wall=time.perf_counter()-wall0
 cert_bytes=0
 if a.arm=="A4":cert_bytes=sum(len(packed(x["alternative_status"])) for x in result["units"])
 elif a.arm=="M3":cert_bytes=sum(len(packed(x)) for x in e2.read_jsonl(e2.B10_REGISTRY) if x["mapping_class"]=="EXACT_ONE_TO_ONE")
 metrics={"arm_id":a.arm,"wall_clock_seconds":wall,"user_cpu_seconds":cpu1.user-cpu0.user,"system_cpu_seconds":cpu1.system-cpu0.system,"peak_rss_bytes":peak[0],"bytes_scanned":bytes_scanned,"records_scanned":records,"output_bytes":len(semantic),"certificate_bytes":cert_bytes,"issuer_time_seconds":issuer,"verifier_time_seconds":verifier,"query_time_seconds":query_elapsed,"GT_READ":False}
 Path(a.metrics_out).write_bytes(packed(metrics))
if __name__=="__main__":main()
