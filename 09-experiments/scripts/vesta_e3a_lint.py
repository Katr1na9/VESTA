"""Independent compliance lint for E.3A cost measurements."""
import argparse,json
from pathlib import Path
REPO=Path(__file__).resolve().parents[2];OUT=REPO/"09-experiments/results/VESTA_E3A_COST_INSTRUMENTATION_v0.1";GOV=REPO/"09-experiments/governance/gate2-vesta-e3a-cost-instrumentation-v0.1.json";ARMS=["A0","A1","A2","A3","A4","M0","M1","M2","M3"]
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");ap.parse_args();f=[];req=[GOV,OUT/"semantic_replay.json",OUT/"pin_validation.json",OUT/"claim_ceiling.json",OUT/"replay_report.json"]+[OUT/"per_arm"/f"{a}.json" for a in ARMS]
 for p in req:
  if not p.is_file():f.append("MISSING:"+str(p))
 if not f:
  g=load(GOV)
  if g["results_observed_before_freeze"] is not False:f.append("NOT_FROZEN")
  if g["GT_MOUNTED_TO_ANALYZERS"] or g["E2_REWRITE"] or g["SUPERIORITY_AUTHORIZED"]:f.append("CEILING")
  required={"wall_clock_seconds","user_cpu_seconds","system_cpu_seconds","peak_rss_bytes","bytes_scanned","records_scanned","output_bytes","certificate_bytes","issuer_time_seconds","verifier_time_seconds"}
  for a in ARMS:
   x=load(OUT/"per_arm"/f"{a}.json")
   if not required<=set(x["summary"]):f.append("METRICS:"+a)
   if set(x["cost_partition"])!={"query","certification_overhead","verification_overhead","total_e2e"}:f.append("PARTITION:"+a)
   if not x["semantics_match_all"] or x["GT_READ"]:f.append("SEMANTICS_OR_GT:"+a)
   if x["summary"]["peak_rss_bytes"]["median"]<=0:f.append("RSS:"+a)
   if a not in {"A4","M3"} and x["summary"]["certificate_bytes"]["median"]!=0:f.append("CERT_NA:"+a)
  if not load(OUT/"semantic_replay.json")["SEMANTICS_UNCHANGED"]:f.append("REPLAY")
  if load(OUT/"pin_validation.json")["overall"]!="MATCH":f.append("PIN")
 r={"worker_imported":False,"findings":f,"status":"PASS" if not f else "FAIL"};(OUT/"lint_report.json").write_text(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8");print(r["status"]);raise SystemExit(0 if not f else 1)
if __name__=="__main__":main()
