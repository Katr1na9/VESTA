"""Freeze and execute reproducible per-arm resource instrumentation."""
from __future__ import annotations
import argparse,hashlib,json,platform,statistics,subprocess,sys,time
from pathlib import Path
from typing import Any
REPO=Path(__file__).resolve().parents[2];OUT=REPO/"09-experiments/results/VESTA_E3A_COST_INSTRUMENTATION_v0.1";GOV=REPO/"09-experiments/governance/gate2-vesta-e3a-cost-instrumentation-v0.1.json";WORKER=REPO/"09-experiments/scripts/vesta_e3a_arm_worker.py";E2=REPO/"09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"
ARMS=["A0","A1","A2","A3","A4","M0","M1","M2","M3"]
PINS=[("E2_PACKET","08-writing/vesta-e2-comparative-execution-review-packet-v0.1-20260803.md","f3785d9d6c67bee6da75c12f6c167ceb55564cce9a691fac46ddb1e390707d85"),("E2_SUM","09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1/sha256sums.json","401b7dba818bde572adaddbaadd61a817cfb0ead78beff127370dd50ad60192e"),("E1","09-experiments/governance/gate2-vesta-e1-comparative-evaluation-charter-v0.1.json","a741828f259322c0f9294dfba8722b7d12b5fa1d78f18040eda5c7d0ddef9b25")]
def packed(v:Any)->bytes:return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p:Path,v:Any):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(packed(v))
def load(p:Path):return json.loads(p.read_text(encoding="utf-8"))
def sha(p:Path):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(1024*1024),b""):h.update(c)
 return h.hexdigest()
def pin_validation():
 rows=[]
 for i,r,e in PINS:
  a=sha(REPO/r);rows.append({"pin_id":i,"path":r,"expected_sha256":e,"actual_sha256":a,"status":"MATCH" if a==e else "MISMATCH"})
 return {"checks":rows,"overall":"MATCH" if all(x["status"]=="MATCH" for x in rows) else "MISMATCH"}
def freeze():
 if GOV.exists():raise SystemExit("E3A_FREEZE_ALREADY_EXISTS")
 pv=pin_validation()
 if pv["overall"]!="MATCH":raise SystemExit("E3A_PIN_MISMATCH")
 protocol={"schema_version":"vesta.e3a.cost-instrumentation.v0.1","results_observed_before_freeze":False,"public_arms":ARMS,"warmup_runs":1,"measured_repetitions":3,"process_mode":"FRESH_PROCESS_PER_REPETITION","cache_mode":"WARM_FILESYSTEM_AFTER_ONE_UNRECORDED_WARMUP","cold_cache_mode":"NOT_CLAIMED_NO_PRIVILEGED_OS_CACHE_DROP","summary_statistics":["median","p25","p75","min","max"],"timeout_seconds":120,"clock":"monotonic_perf_counter","cpu_source":"os.times process user/system","peak_rss_source":"psutil 5ms self-sampling","machine_fingerprint":{"platform":platform.platform(),"python":sys.version.split()[0],"processor":platform.processor()},"cost_partition":["query","certification_overhead","verification_overhead","total_e2e"],"GT_MOUNTED_TO_ANALYZERS":False,"E2_REWRITE":False,"SUPERIORITY_AUTHORIZED":False,"lower_cost_implies_scientific_validity":False}
 write(GOV,protocol);write(OUT/"pin_validation.json",pv);write(OUT/"freeze_receipt.json",{"status":"PASS","protocol_frozen_before_first_formal_timing":True,"protocol_sha256":sha(GOV)})
 print("E3A FREEZE PASS")
def summary(vals):
 s=sorted(vals);q=statistics.quantiles(s,n=4,method="inclusive");return {"n":len(s),"median":statistics.median(s),"p25":q[0],"p75":q[2],"min":s[0],"max":s[-1]}
def run_one(arm,label):
 d=OUT/"runs"/arm;d.mkdir(parents=True,exist_ok=True);sem=d/f"{label}.semantic.json";met=d/f"{label}.metrics.json";t=time.perf_counter();p=subprocess.run([sys.executable,str(WORKER),"--arm",arm,"--semantic-out",str(sem),"--metrics-out",str(met)],cwd=REPO,capture_output=True,text=True,timeout=120);external=time.perf_counter()-t
 if p.returncode!=0:raise RuntimeError(p.stdout+p.stderr)
 m=load(met);m["wall_clock_seconds"]=external;write(met,m);return sem,m
def execute():
 if not GOV.is_file() or not (OUT/"freeze_receipt.json").is_file():raise SystemExit("E3A_NOT_FROZEN")
 protocol=load(GOV);replay_rows=[]
 for arm in ARMS:
  run_one(arm,"warmup")
  metrics=[]
  expected=E2/("b9_arm_results" if arm.startswith("A") else "b10_arm_results")/f"{arm}.json";expected_hash=sha(expected)
  for i in range(protocol["measured_repetitions"]):
   sem,m=run_one(arm,f"rep{i+1}");actual=sha(sem);replay_rows.append({"arm_id":arm,"repetition":i+1,"expected_sha256":expected_hash,"actual_sha256":actual,"status":"MATCH" if actual==expected_hash else "MISMATCH"});metrics.append(m)
  keys=["wall_clock_seconds","user_cpu_seconds","system_cpu_seconds","peak_rss_bytes","bytes_scanned","records_scanned","output_bytes","certificate_bytes","issuer_time_seconds","verifier_time_seconds"]
  sm={k:summary([float(x[k]) for x in metrics]) for k in keys};qt=summary([x["query_time_seconds"] for x in metrics]);ct=sm["issuer_time_seconds"];vt=sm["verifier_time_seconds"];tt=sm["wall_clock_seconds"]
  write(OUT/"per_arm"/f"{arm}.json",{"arm_id":arm,"repetitions":len(metrics),"summary":sm,"cost_partition":{"query":qt,"certification_overhead":ct,"verification_overhead":vt,"total_e2e":tt},"raw_measurement_paths":[f"runs/{arm}/rep{i+1}.metrics.json" for i in range(len(metrics))],"semantics_match_all":all(x["status"]=="MATCH" for x in replay_rows if x["arm_id"]==arm),"GT_READ":False})
 unchanged=all(x["status"]=="MATCH" for x in replay_rows);write(OUT/"semantic_replay.json",{"SEMANTICS_UNCHANGED":unchanged,"arms":replay_rows,"E2_sealed_outputs_modified":False});write(OUT/"replay_report.json",{"status":"MATCH" if unchanged else "MISMATCH","semantic_repetitions":len(replay_rows),"measurement_values_expected_to_vary":True});write(OUT/"claim_ceiling.json",{"E2_REWRITE":False,"SUPERIORITY_AUTHORIZED":False,"safety_adjudication":False,"lower_cost_implies_scientific_validity":False});write(OUT/"success_criterion.json",{"selected":"SUCCESS-A" if unchanged else "SUCCESS-B","SEMANTICS_UNCHANGED":unchanged,"public_arms_measured":len(ARMS),"A5":"OPTIONAL_NOT_RUN_GT_FIREWALL_PRESERVED"})
 print("E3A EXECUTION", "MATCH" if unchanged else "MISMATCH")
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--stage",choices=["freeze","execute"],required=True);(freeze if ap.parse_args().stage=="freeze" else execute)()
if __name__=="__main__":main()
