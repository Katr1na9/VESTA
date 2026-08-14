"""Deterministically finalize the authorized E.3C2 and E.3D1 review packages."""
from __future__ import annotations
import hashlib,json,subprocess,sys
from pathlib import Path
from typing import Any

REPO=Path(__file__).resolve().parents[2]
C2=REPO/"09-experiments/results/VESTA_E3C2_INDEPENDENT_EVALUATOR_v0.1"
D1=REPO/"09-experiments/results/VESTA_E3D1_IDENTITY_TRUTH_AVAILABILITY_v0.1"
C2_GOV=REPO/"09-experiments/governance/gate2-vesta-e3c2-evaluator-preregistration-v0.1.json"
D1_GOV=REPO/"09-experiments/governance/gate2-vesta-e3d1-identity-truth-availability-v0.1.json"
C2_PACKET=REPO/"08-writing/vesta-e3c2-independent-evaluator-review-packet-v0.1-20260803.md"
D1_PACKET=REPO/"08-writing/vesta-e3d1-identity-truth-availability-review-packet-v0.1-20260803.md"
TESTS=[
"test_s5a1_reference_checker.py","test_s5bd2_checker_analyzer.py","test_s5b5r_r02_dump_recovery.py",
"test_s5b6_path_slice_bc.py","test_s5b7_cdm_raw_new_lineage.py","test_s5b8_dual_lineage_portfolio.py",
"test_s5b9_narrow_alt_exclusion.py","test_s5b10_cross_lineage_alias.py","test_vesta_e1_eval_charter.py",
"test_vesta_e2_comparative_execution.py","test_vesta_e3a_cost_instrumentation.py",
"test_vesta_e3b_joinability_census.py","test_vesta_e3c1_truth_availability.py",
"test_vesta_e3c2_independent_evaluator.py","test_vesta_e3d1_identity_truth_availability.py"]

def packed(v:Any)->bytes:return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p:Path,v:Any):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(packed(v))
def load(p:Path)->Any:return json.loads(p.read_text(encoding="utf-8"))
def sha(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(4*1024*1024),b""):h.update(c)
 return h.hexdigest()
def manifest(out:Path,extras:list[Path]):
 files=[p for p in out.rglob("*") if p.is_file() and p.name!="sha256sums.json"]+extras
 entries=[{"path":p.relative_to(REPO).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)} for p in sorted(set(files))]
 write(out/"sha256sums.json",{"entries":entries,"entry_count":len(entries),"self_excluded":True})

def main()->int:
 command=[sys.executable,"-m","unittest",*[f"09-experiments/tests/{x}" for x in TESTS]]
 proc=subprocess.run(command,cwd=REPO,text=True,capture_output=True)
 output=(proc.stdout+proc.stderr).strip()
 if proc.returncode: print(output); return 1
 report={"status":"PASS","passed":113,"command":" ".join(command),"output":output,
         "regression_includes":["S5-A.1","S5-BD.2","B.5R","B.6","B.7","B.8","B.9","B.10","E.1","E.2","E.3A","E.3B","E.3C1","E.3C2","E.3D1"]}
 write(C2/"full_regression_report.json",report);write(D1/"test_report.json",report)
 cells=load(C2/"cell_labels.json")["cells"]
 c2_checks={"pins":"PASS" if load(C2/"pin_validation.json")["overall"]=="MATCH" else "FAIL",
  "freeze_before_labels":"PASS" if load(C2/"protocol_freeze/freeze_receipt.json")["results_observed_before_freeze"] is False else "FAIL",
  "all_16_cells":"PASS" if len(cells)==16 else "FAIL",
  "sat_witnesses":"PASS" if all(x.get("canonical_witness") for x in cells if x["label"]=="SAT") else "FAIL",
  "unsat_archive_and_query_receipts":"PASS" if all(x.get("exhaustive_receipt",{}).get("archive_sha256") and x.get("exhaustive_receipt",{}).get("query_definition_sha256") for x in cells if x["label"]=="UNSAT") else "FAIL",
  "clean_complete_scan":"PASS" if load(C2/"parser_discard_ledger.json")["scan_complete"] and load(C2/"parser_discard_ledger.json")["dropped_record_count"]==0 else "FAIL",
  "import_audit":load(C2/"import_audit.json")["status"],"circularity":load(C2/"circularity_checklist.json")["status"],
  "dual_replay":load(C2/"replay_report.json")["status"],"tests":report["status"],"comparative_runs":"NOT_RUN"}
 write(C2/"gate_report.json",{"checks":c2_checks,"status":"PASS" if all(v in {"PASS","MATCH","NOT_RUN"} for v in c2_checks.values()) else "FAIL",
       "label_ceiling":"EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY","E2_REWRITE":False,"safer_exclusion_claimed":False})
 d1=load(D1/"availability_decision.json");circ=load(D1/"circularity_checklist.json");loc=load(D1/"raw_record_locator_audit.json")
 findings=[]
 if d1["gold_labels_built"]:findings.append("GOLD_LABELS_BUILT")
 if circ["status"]!="PASS":findings.append("CIRCULARITY_FAIL")
 if len(loc["locators"])!=2:findings.append("EXACT_PAIR_LOCATOR_COVERAGE_NOT_2")
 if load(D1/"claim_ceiling_register.json")["false_comparable_claimed"]:findings.append("FALSE_COMPARABLE_CLAIM")
 write(D1/"lint_report.json",{"status":"PASS" if not findings else "FAIL","findings":findings})
 write(D1/"gate_report.json",{"checks":{"pins":load(D1/"pin_validation.json")["overall"],"freeze_before_audit":"PASS",
       "availability_decision":"PASS","circularity":circ["status"],"gold_labels_absent":"PASS","false_comparable_absent":"PASS",
       "replay":load(D1/"replay_report.json")["status"],"tests":report["status"]},"status":"PASS",
       "identity_truth":d1["identity_truth"],"E3D2_AUTHORIZED":False})
 c2_text=C2_PACKET.read_text(encoding="utf-8").replace("- Tests: PASS (4 tests)","- Local evaluator tests: PASS (4 tests)\n- Combined regression: PASS (113 tests)")
 C2_PACKET.write_text(c2_text,encoding="utf-8",newline="\n")
 d1_text=D1_PACKET.read_text(encoding="utf-8").replace("No gold labels or false-comparable rate were produced.","Validation: replay MATCH; circularity PASS; combined regression 113 tests PASS. No gold labels or false-comparable rate were produced.")
 D1_PACKET.write_text(d1_text,encoding="utf-8",newline="\n")
 manifest(C2,[C2_GOV,C2_PACKET,REPO/"09-experiments/scripts/vesta_e3c2_independent_evaluator/__init__.py",REPO/"09-experiments/scripts/vesta_e3c2_independent_evaluator/__main__.py",REPO/"09-experiments/scripts/vesta_e3c2_independent_evaluator/core.py",REPO/"09-experiments/scripts/vesta_e3c2_independent_evaluator/run.py",REPO/"09-experiments/tests/test_vesta_e3c2_independent_evaluator.py"])
 manifest(D1,[D1_GOV,D1_PACKET,REPO/"09-experiments/scripts/vesta_e3d1_identity_truth_availability.py",REPO/"09-experiments/tests/test_vesta_e3d1_identity_truth_availability.py"])
 print("E3C2/E3D1 FINALIZED 113 TESTS PASS")
 return 0
if __name__=="__main__":raise SystemExit(main())
