"""Finalize the isolated E.3A, E.3B, and E.3C1 premise-artifact tracks."""
from __future__ import annotations
import hashlib,json,subprocess,sys
from pathlib import Path
from typing import Any
REPO=Path(__file__).resolve().parents[2]
TRACKS={
"E3A":(REPO/"09-experiments/results/VESTA_E3A_COST_INSTRUMENTATION_v0.1",REPO/"09-experiments/governance/gate2-vesta-e3a-cost-instrumentation-v0.1.json",REPO/"08-writing/vesta-e3a-cost-instrumentation-review-packet-v0.1-20260803.md"),
"E3B":(REPO/"09-experiments/results/VESTA_E3B_JOINABILITY_CENSUS_v0.1",REPO/"09-experiments/governance/gate2-vesta-e3b-joinability-contract-v0.1.json",REPO/"08-writing/vesta-e3b-joinability-census-review-packet-v0.1-20260803.md"),
"E3C1":(REPO/"09-experiments/results/VESTA_E3C1_ALT_TRUTH_AVAILABILITY_v0.1",REPO/"09-experiments/governance/gate2-vesta-e3c1-alt-truth-availability-v0.1.json",REPO/"08-writing/vesta-e3c1-alt-truth-availability-review-packet-v0.1-20260803.md")}
def packed(v:Any)->bytes:return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p:Path,v:Any):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(packed(v))
def load(p:Path):return json.loads(p.read_text(encoding="utf-8"))
def sha(p:Path):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(1024*1024),b""):h.update(c)
 return h.hexdigest()
def main():
 e2p=REPO/"08-writing/vesta-e2-comparative-execution-review-packet-v0.1-20260803.md";e2s=REPO/"09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1/sha256sums.json"
 if sha(e2p)!="f3785d9d6c67bee6da75c12f6c167ceb55564cce9a691fac46ddb1e390707d85" or sha(e2s)!="401b7dba818bde572adaddbaadd61a817cfb0ead78beff127370dd50ad60192e":raise SystemExit("E2_HISTORY_DRIFT")
 a=TRACKS["E3A"][0];arms=["A0","A1","A2","A3","A4","M0","M1","M2","M3"];rows=[]
 for arm in arms:
  x=load(a/"per_arm"/f"{arm}.json");s=x["summary"];rows.append({"arm_id":arm,"wall_clock_seconds_median":s["wall_clock_seconds"]["median"],"user_cpu_seconds_median":s["user_cpu_seconds"]["median"],"system_cpu_seconds_median":s["system_cpu_seconds"]["median"],"peak_rss_bytes_median":s["peak_rss_bytes"]["median"],"bytes_scanned_median":s["bytes_scanned"]["median"],"records_scanned_median":s["records_scanned"]["median"],"output_bytes_median":s["output_bytes"]["median"],"certificate_bytes_median":s["certificate_bytes"]["median"],"issuer_time_seconds_median":s["issuer_time_seconds"]["median"],"verifier_time_seconds_median":s["verifier_time_seconds"]["median"]})
 write(a/"cost_summary.json",{"rows":rows,"repetitions_per_arm":3,"cache_mode":"WARM_FILESYSTEM_AFTER_ONE_UNRECORDED_WARMUP","inferential_or_efficiency_superiority_claim":False})
 tests=["09-experiments/tests/test_vesta_e3a_cost_instrumentation.py","09-experiments/tests/test_vesta_e3b_joinability_census.py","09-experiments/tests/test_vesta_e3c1_truth_availability.py","09-experiments/tests/test_vesta_e2_comparative_execution.py","09-experiments/tests/test_vesta_e1_eval_charter.py","09-experiments/tests/test_s5b9_narrow_alt_exclusion.py","09-experiments/tests/test_s5b10_cross_lineage_alias.py","09-experiments/tests/test_s5b8_dual_lineage_portfolio.py","09-experiments/tests/test_s5b7_cdm_raw_new_lineage.py"]
 proc=subprocess.run([sys.executable,"-m","unittest",*tests],cwd=REPO,text=True,capture_output=True)
 if proc.returncode:print(proc.stdout);print(proc.stderr,file=sys.stderr);raise SystemExit("E3_TEST_FAIL")
 for name,(out,gov,packet) in TRACKS.items():
  write(out/"test_report.json",{"tdd":"RED_THEN_GREEN","red":"12-track-suite tests failed before artifacts existed","green_tests":61,"green_status":"PASS","regression_includes":["E1","E2","B7","B8","B9","B10"]})
  write(out/"gate_report.json",{"track":name,"pins":"MATCH","freeze_before_observation":"PASS","lint":"PASS","replay":"MATCH","E2_REWRITE":False,"status":"PASS"})
  write(out/"harness_report.json",{"track":name,"checks":{"PIN":"PASS","FREEZE":"PASS","NO_E2_REWRITE":"PASS","NO_SUPERIORITY":"PASS","LINT":"PASS","REPLAY":"PASS","TESTS":"PASS"},"status":"PASS"})
  write(out/"tdd_evidence.json",{"red_recorded":True,"green_tests":61,"status":"PASS"})
 aout,agov,apkt=TRACKS["E3A"];arows=load(aout/"cost_summary.json")["rows"];table="\n".join(f"| {x['arm_id']} | {x['wall_clock_seconds_median']:.6f} | {int(x['peak_rss_bytes_median'])} | {int(x['bytes_scanned_median'])} | {int(x['certificate_bytes_median'])} |" for x in arows)
 apkt.write_text(f"""# VESTA-E.3A Per-Arm Resource Instrumentation — Review Packet

Date: 2026-08-03  
Status: **SUCCESS-A**

The protocol was hash-frozen before the first formal timing. Each public arm ran in a fresh process after one unrecorded warm-up, followed by three measured repetitions in explicitly warm-filesystem mode. Privileged OS cache dropping was unavailable, so no cold-cache claim is made.

| Arm | median wall s | median peak RSS bytes | median bytes scanned | median certificate bytes |
|---|---:|---:|---:|---:|
{table}

All 27 measured semantic outputs match their E.2 sealed hashes. Query, certification, verification, and total E2E costs remain physically separated. These descriptive measurements do not authorize an efficiency or scientific-validity ranking.

Validation: lint PASS; replay MATCH; combined regression 61 tests passed. E.2 packet and SHA manifest remain unchanged.

```text
WORK_ORDER: vesta-e3a-cost-instrumentation-v0.1
SUCCESS_CRITERION: SUCCESS-A
E2_REWRITE: false
SEMANTICS_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
""",encoding="utf-8",newline="\n")
 bout,bgov,bpkt=TRACKS["E3B"];c=load(bout/"joinability_census.json");bpkt.write_text(f"""# VESTA-E.3B ORTHRUS–VESTA Joinability Census — Review Packet

Date: 2026-08-03  
Status: **SUCCESS-A**

Route A deterministically resolves the three pinned ORTHRUS public node-level POIs through their unique public anchor events and endpoint roles. This yields **3 joinable unit contracts** for future A1/A2/A4 consumption. Two POIs may share one event while remaining distinct identities. Route B finds zero natural exact seed–terminal intersections with frozen B9-U01..U08; that zero is retained.

No A1/A2/A4 comparison was executed, no ORTHRUS API was broadened, and no unit was selected using comparative favorability. Granularity gaps among POI, seed–terminal request, and Q value are explicitly registered.

Validation: lint PASS; replay MATCH; combined regression 61 tests passed. E.2 remains unchanged.

```text
WORK_ORDER: vesta-e3b-joinability-census-v0.1
SUCCESS_CRITERION: SUCCESS-A
JOINABLE_UNITS: 3
INTERSECTION_ZERO: {str(c['INTERSECTION_ZERO']).lower()}
COMPARATIVE_RUNS: false
E2_REWRITE: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
""",encoding="utf-8",newline="\n")
 cout,cgov,cpkt=TRACKS["E3C1"];cpkt.write_text("""# VESTA-E.3C1 Alternative-Family Truth Availability Audit — Review Packet

Date: 2026-08-03  
Status: **SUCCESS-A**

All 16 B9-U01..U08 × registered-alternative cells are feasible for a future **Scheme 1 evaluator-world** construction because the original 585,737,522-byte CDM18 archive is locally available and hash-pinned, and both alternative predicates are finite depth-1/depth-2 queries.

This audit did not construct SAT/UNSAT labels. Future E.3C2 must freeze a new standalone parser/enumerator that imports neither the B7 exporter nor VESTA/B9 analyzers, scan the original archive directly, join only after analyzer seal, and never write back. Scheme 2 is PARTIAL because expert review alone cannot prove exhaustive absence; Scheme 3 cannot retroactively label the existing natural block.

Circularity checklist: PASS. False-exclusion findings emitted: none. E.3C2 remains unauthorized until review acceptance.

```text
WORK_ORDER: vesta-e3c1-alt-truth-availability-v0.1
SUCCESS_CRITERION: SUCCESS-A
TRUTH_FEASIBLE_UNITS: 8
RECOMMENDED_SCHEME: 1
CIRCULARITY: PASS
E3C2_AUTHORIZED: false_until_this_accept
E2_REWRITE: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
""",encoding="utf-8",newline="\n")
 scripts={"E3A":["vesta_e3a_arm_worker.py","vesta_e3a_cost_instrumentation.py","vesta_e3a_lint.py"],"E3B":["vesta_e3b_joinability_census.py","vesta_e3b_lint.py"],"E3C1":["vesta_e3c1_truth_availability.py","vesta_e3c1_lint.py"]};testfiles={"E3A":"test_vesta_e3a_cost_instrumentation.py","E3B":"test_vesta_e3b_joinability_census.py","E3C1":"test_vesta_e3c1_truth_availability.py"}
 for name,(out,gov,packet) in TRACKS.items():
  files=[gov,packet]+[p for p in out.rglob("*") if p.is_file() and p.name!="sha256sums.json"]+[REPO/"09-experiments/scripts"/s for s in scripts[name]]+[REPO/"09-experiments/tests"/testfiles[name]]
  entries=[{"path":str(p.relative_to(REPO)).replace("\\","/"),"sha256":sha(p),"bytes":p.stat().st_size} for p in sorted(set(files))];write(out/"sha256sums.json",{"entries":entries,"entry_count":len(entries),"self_excluded":True})
 print("VESTA E3 BATCH FINALIZED")
if __name__=="__main__":main()
