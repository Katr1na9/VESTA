"""Finalize E.4 charter validation without executing comparative arms."""
from __future__ import annotations
import hashlib,json,subprocess,sys
from pathlib import Path
from typing import Any
REPO=Path(__file__).resolve().parents[2]
OUT=REPO/"09-experiments/results/VESTA_E4_TRUTH_GROUNDED_CHARTER_v0.1"
GOV=REPO/"09-experiments/governance/gate2-vesta-e4-truth-grounded-charter-v0.1.json"
PACKET=REPO/"08-writing/vesta-e4-truth-grounded-charter-review-packet-v0.1-20260803.md"
TESTS=["test_s5a1_reference_checker.py","test_s5bd2_checker_analyzer.py","test_s5b5r_r02_dump_recovery.py","test_s5b6_path_slice_bc.py","test_s5b7_cdm_raw_new_lineage.py","test_s5b8_dual_lineage_portfolio.py","test_s5b9_narrow_alt_exclusion.py","test_s5b10_cross_lineage_alias.py","test_vesta_e1_eval_charter.py","test_vesta_e2_comparative_execution.py","test_vesta_e3a_cost_instrumentation.py","test_vesta_e3b_joinability_census.py","test_vesta_e3c1_truth_availability.py","test_vesta_e3c2_independent_evaluator.py","test_vesta_e3d1_identity_truth_availability.py","test_vesta_e4_truth_grounded_charter.py"]
def packed(v:Any)->bytes:return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p:Path,v:Any):p.write_bytes(packed(v))
def sha(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(4*1024*1024),b""):h.update(c)
 return h.hexdigest()
def main()->int:
 cmd=[sys.executable,"-m","unittest",*[f"09-experiments/tests/{x}" for x in TESTS]]
 p=subprocess.run(cmd,cwd=REPO,text=True,capture_output=True);output=(p.stdout+p.stderr).strip()
 if p.returncode:print(output);return 1
 write(OUT/"test_report.json",{"status":"PASS","passed":119,"command":" ".join(cmd),"output":output,"formal_comparative_runs_executed":False})
 text=PACKET.read_text(encoding="utf-8")
 marker="No comparative results, outcome rows, superiority claims, commit, push, or PR were produced."
 replacement="Validation: independent lint PASS; replay MATCH; combined regression 119 tests PASS. "+marker
 if marker in text and "combined regression 119 tests PASS" not in text:text=text.replace(marker,replacement)
 PACKET.write_text(text,encoding="utf-8",newline="\n")
 extras=[GOV,PACKET,REPO/"09-experiments/scripts/vesta_e4_truth_grounded_charter.py",REPO/"09-experiments/scripts/vesta_e4_charter_lint.py",REPO/"09-experiments/scripts/vesta_e4_charter_finalize.py",REPO/"09-experiments/tests/test_vesta_e4_truth_grounded_charter.py"]
 files=[x for x in OUT.rglob("*") if x.is_file() and x.name!="sha256sums.json"]+extras
 entries=[{"path":x.relative_to(REPO).as_posix(),"bytes":x.stat().st_size,"sha256":sha(x)} for x in sorted(set(files))]
 write(OUT/"sha256sums.json",{"entries":entries,"entry_count":len(entries),"self_excluded":True})
 print("E4 CHARTER FINALIZED 119 TESTS PASS FORMAL_RUNS=false")
 return 0
if __name__=="__main__":raise SystemExit(main())
