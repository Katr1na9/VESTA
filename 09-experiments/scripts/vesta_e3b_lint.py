"""Independent lint for E.3B."""
import argparse,json
from pathlib import Path
REPO=Path(__file__).resolve().parents[2]; OUT=REPO/"09-experiments/results/VESTA_E3B_JOINABILITY_CENSUS_v0.1"; GOV=REPO/"09-experiments/governance/gate2-vesta-e3b-joinability-contract-v0.1.json"
def load(p): return json.loads(p.read_text(encoding="utf-8"))
def main():
    argparse.ArgumentParser().add_argument("--check",action="store_true")
    findings=[]
    for p in [GOV,OUT/"joinable_unit_registry.json",OUT/"joinability_census.json",OUT/"replay_report.json",OUT/"pin_validation.json"]:
        if not p.is_file(): findings.append("MISSING:"+str(p))
    if not findings:
        g=load(GOV); c=load(OUT/"joinability_census.json"); r=load(OUT/"joinable_unit_registry.json")
        if g["results_observed_before_freeze"] is not False: findings.append("NOT_FREEZE_FIRST")
        if g["comparative_runs_authorized"] or c["comparative_runs_executed"]: findings.append("COMPARATIVE_RUN")
        if g["ORTHRUS_semantics_rewritten"]: findings.append("ORTHRUS_REWRITE")
        if any(x["comparative_result"] is not None for x in r["units"]): findings.append("RESULT_IN_CENSUS")
        if load(OUT/"pin_validation.json")["overall"]!="MATCH": findings.append("PIN")
        if load(OUT/"replay_report.json")["status"]!="MATCH": findings.append("REPLAY")
    report={"issuer_imported":False,"findings":findings,"status":"PASS" if not findings else "FAIL"}; (OUT/"lint_report.json").write_text(json.dumps(report,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8"); print(report["status"]); raise SystemExit(0 if not findings else 1)
if __name__=="__main__": main()
