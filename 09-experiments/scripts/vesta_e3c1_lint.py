"""Independent circularity lint for E.3C1."""
import argparse,json
from pathlib import Path
REPO=Path(__file__).resolve().parents[2];OUT=REPO/"09-experiments/results/VESTA_E3C1_ALT_TRUTH_AVAILABILITY_v0.1";GOV=REPO/"09-experiments/governance/gate2-vesta-e3c1-alt-truth-availability-v0.1.json"
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");ap.parse_args();f=[]
 req=[GOV,OUT/"scheme_availability_audit.json",OUT/"unit_alternative_availability_matrix.json",OUT/"circularity_checklist.json",OUT/"recommended_construction_path.json",OUT/"pin_validation.json",OUT/"replay_report.json"]
 for p in req:
  if not p.is_file():f.append("MISSING:"+str(p))
 if not f:
  g=load(GOV);m=load(OUT/"unit_alternative_availability_matrix.json");c=load(OUT/"circularity_checklist.json");s=load(OUT/"scheme_availability_audit.json")
  if g["full_truth_construction_authorized"] or g["false_exclusion_findings_authorized"]:f.append("OVERAUTH")
  if len(m["cells"])!=16 or any(x["truth_label"] is not None for x in m["cells"]):f.append("TRUTH_BUILT")
  if s["false_exclusion_numbers_emitted"]:f.append("FALSE_EXCLUSION_FINDING")
  if c["status"]!="PASS" or c["vesta_outputs_used_as_truth"] or c["b9_outputs_used_as_truth"]:f.append("CIRCULAR")
  if load(OUT/"pin_validation.json")["overall"]!="MATCH":f.append("PIN")
  if load(OUT/"replay_report.json")["status"]!="MATCH":f.append("REPLAY")
 r={"analyzer_imported":False,"findings":f,"status":"PASS" if not f else "FAIL"};(OUT/"lint_report.json").write_text(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8");print(r["status"]);raise SystemExit(0 if not f else 1)
if __name__=="__main__":main()
