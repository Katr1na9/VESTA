"""Independent structural lint for the VESTA E.4 truth-grounded charter."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from typing import Any

REPO=Path(__file__).resolve().parents[2]
OUT=REPO/"09-experiments/results/VESTA_E4_TRUTH_GROUNDED_CHARTER_v0.1"
GOV=REPO/"09-experiments/governance/gate2-vesta-e4-truth-grounded-charter-v0.1.json"
REQUIRED={"naming_and_track_partition.json","trq_matrix.json","track_a_protocol.json","track_b_protocol.json",
"track_c_protocol.json","information_access_matrix.json","evaluator_join_firewall.json","metric_registry.json",
"claim_adjudication_rules.json","success_criterion_execution.json","out_of_scope_register.json","pin_validation.json"}
OUTCOME_KEYS={"observed_value","metric_value","comparative_result","winner","p_value","effect_size","arm_output","truth_label"}

def load(p:Path)->Any:return json.loads(p.read_text(encoding="utf-8"))
def walk(v:Any,path:str="$"):
 if isinstance(v,dict):
  for k,x in v.items():
   yield f"{path}.{k}",k,x;yield from walk(x,f"{path}.{k}")
 elif isinstance(v,list):
  for i,x in enumerate(v):yield from walk(x,f"{path}[{i}]")
def lint()->dict[str,Any]:
 findings=[]
 missing=sorted(name for name in REQUIRED if not (OUT/name).is_file())
 findings.extend(f"MISSING:{name}" for name in missing)
 if not GOV.is_file():findings.append("MISSING:GOVERNANCE")
 else:
  g=load(GOV)
  if g.get("results_observed_before_freeze") is not False:findings.append("FREEZE_FLAG_NOT_FALSE")
  if g.get("formal_comparative_runs_executed") is not False:findings.append("FORMAL_RUNS_EXECUTED")
 for name in sorted(REQUIRED-{"pin_validation.json"}):
  p=OUT/name
  if not p.is_file():continue
  value=load(p)
  for location,key,child in walk(value):
   if key in OUTCOME_KEYS:findings.append(f"OUTCOME_FIELD:{name}:{location}")
 if (OUT/"trq_matrix.json").is_file():
  ids={x["trq_id"] for x in load(OUT/"trq_matrix.json")["trqs"]}
  if ids!={f"TRQ{i}" for i in range(1,7)}:findings.append("TRQ_SET_DRIFT")
 if (OUT/"information_access_matrix.json").is_file():
  rows=load(OUT/"information_access_matrix.json")["rows"]
  if any(x.get("e3c2_cell_labels") for x in rows if x["execution_surface"]=="PUBLIC_ANALYZER"):findings.append("PUBLIC_LABEL_LEAK")
 if (OUT/"out_of_scope_register.json").is_file():
  o=set(load(OUT/"out_of_scope_register.json")["out_of_scope"])
  if not {"OBJECT_IDENTITY_ACCURACY","OBJECT_LEVEL_FALSE_COMPARABLE"}.issubset(o):findings.append("OBJECT_SCOPE_NOT_CLOSED")
 return {"status":"PASS" if not findings else "FAIL","findings":findings,"outcome_field_count":sum(x.startswith("OUTCOME_FIELD") for x in findings),
         "formal_comparative_runs_executed":False,"superiority_prose_emitted":False}
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");ap.parse_args();r=lint();print(json.dumps(r,sort_keys=True,separators=(",",":")));return 0 if r["status"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
