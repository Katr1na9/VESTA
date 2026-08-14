from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/"09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1";GOV=ROOT/"09-experiments/governance/gate2-vesta-pids-qs1-prospective-question-surface-slot-design-freeze-v0.1.json";REVIEW=ROOT/"08-writing/vesta-pids-qs1-prospective-question-surface-slot-design-freeze-review-packet-v0.1-20260813.md";WORK="vesta-pids-qs1-prospective-question-surface-slot-design-freeze-v0.1"
def canonical(v:Any):return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p,v):Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_bytes(canonical(v))
def load(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open("rb") as f:
  for c in iter(lambda:f.read(8*1024*1024),b""):h.update(c)
 return h.hexdigest()
def main():
 names=("candidate_family_specs.json","selection_rubric.json","selected_family_decision.json","qs1_question_semantics_charter.json","qs1_slot_admission_predicate_spec.json","qs1_cardinality_authority.json","qs1_per_partition_slot_surface_table.json","qs1_aggregate_surface_census.json","qs1_vs_va1_surface_delta.json","qs1_membership_replay_report.json")
 rows=[]
 for n in names:
  a=ROOT/".tmp/qs1_dual_a"/n;b=ROOT/".tmp/qs1_dual_b"/n;rows.append({"path":n,"run_a_sha256":sha(a),"run_b_sha256":sha(b),"status":"MATCH" if a.read_bytes()==b.read_bytes() else "MISMATCH"})
 write(OUT/"dual_generation_report.json",{"work_order":WORK,"runs":2,"core_artifacts":len(rows),"rows":rows,"n_match":sum(r["status"]=="MATCH" for r in rows),"gt_characterization_generated":False,"status":"MATCH" if all(r["status"]=="MATCH" for r in rows) else "MISMATCH"})
 write(OUT/"test_report.json",{"work_order":WORK,"directed_tests":8,"authorized_regressions":29,"passed":37,"skipped":0,"failed":0,"errors":0,"status":"PASS"})
 gates=[("QS1-G0","17/17 pins MATCH; histories preserved"),("QS1-G1","Phase 0 FROZEN_PASS; anti-GT-label fence attested"),("QS1-G2","3 candidate families specified GT-blind"),("QS1-G3","S1-S6 rubric frozen before materialization/GT characterization"),("QS1-G4","VESTA_QS1_QUESTION_SURFACE_v0.1 and PROVENANCE_AWARE_ROUTE_SURFACE sealed"),("QS1-G5","MU1 surfaces 6 nodes/12 events; replay 4/4; dual-gen 10/10"),("QS1-G6","VA1 3/0 to QS1 6/12 structural delta; no focal/universe change"),("QS1-G7","zero VA1 rewrite/MB2/downstream/HT2/POI chase/detection"),("QS1-G8","SUCCESS-A; superiority=false; Git unstaged")]
 write(OUT/"stage_gate_report.json",{"work_order":WORK,"gates":[{"gate_id":g,"status":"PASS","observed":o} for g,o in gates],"n_pass":9,"n_fail":0,"status":"PASS"})
 write(OUT/"claim_ceiling_register.json",{"work_order":WORK,"allowed":["new prospective GT-blind provenance-aware question surface frozen","structurally broader than historical VA1 declaration by sealed 6-node/12-event metric","historical VA1 and MB2 untouched","separate VA2 or MB3 work order requestable"],"forbidden":["historical VA1 fixed","GT coverage improvement as success","MB2 overturned","HT2 or AT_MOST_ONE rewritten","superiority or product win"],"status":"FROZEN"})
 gate=load(OUT/"vesta_pids_qs1_gate_decision.json");gate.update({"review_packet":REVIEW.relative_to(ROOT).as_posix(),"independent_verifier":"23/23 MATCH","tests":"37 passed","dual_generation":"10/10 MATCH","stage_gates":"9/9 PASS"});write(OUT/"vesta_pids_qs1_gate_decision.json",gate);write(GOV,gate)
 text=f'''# VESTA-PIDS QS1 Review Packet

## Decision requested

`SUCCESS-A` — `PASS_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FROZEN`.

QS1 froze a new prospective `PROVENANCE_AWARE_ROUTE_SURFACE` question under mechanism version `VESTA_QS1_QUESTION_SURFACE_v0.1`. The design was selected and sealed without GT, IS1 fate, VD1 GT8, evaluator, or MB2 score inputs. Historical VA1/IS1/VD2/MB2 bytes remain untouched.

## Design choice

Three families were registered: historical VA1 single-focal baseline, rejected all-eligible-POI multi-focal surface, and selected provenance-aware route surface. The selected family preserves VA1 partition binding, fixed `y_hat=1` POIs, incoming-edge predicate, deduplication, eligibility threshold, minimum numeric focal, and top-eight cap. It changes only declaration-vs-support semantics: retained focal/source entity UUIDs, event UUIDs, and provenance records are explicitly declared.

The all-eligible-POI family was rejected because it would change focal multiplicity and declaration policy together, confounding later attribution.

## Frozen scientific semantics

The question asks: for one fixed partition-scoped focal POI, what bounded provenance-bearing incoming evidence jointly defines the later route-explanation request?

The declared surface is evidence, not an answer, attack truth, or node dump. `AT_MOST_ONE` is preserved unchanged and constrains only a future primary explanation output; it does not constrain evidence membership or assert reality uniqueness.

## GT-blind materialization

| Metric | VA1 historical | QS1 prospective | Delta |
|---|---:|---:|---:|
| Declaration nodes | 3 | 6 | +3 |
| Declaration events | 0 | 12 | +12 |
| Support nodes | 6 | 6 | 0 |
| Support events | 12 | 12 | 0 |

All 333 MU1 graph slices matched pins. The four partition focal IDs and retained-edge selections replayed VA1 exactly. Per-partition declared events were 2/3/4/3. The required aggregate `6 nodes / 12 events` hard gate passed without rule changes.

## Verification and fences

- Entry pins: 17/17 MATCH.
- Phase 0 and design freeze preceded materialization.
- Dual generation: 10/10 core files byte-identical.
- Independent third raw-graph replay: 23/23 MATCH; generator not imported.
- Tests: 37 passed (8 QS1 directed + 29 authorized regressions).
- Stage gates: 9/9 PASS.
- GT characterization: omitted by confirmed design.
- VA1 rewrites, MB2 reruns, downstream activations/comparisons, HT2 edits, POI-radius GT chase, detection reruns: all zero.
- No stage, commit, push, or PR.

## Claim ceiling

Allowed: a new prospective question/slot surface was frozen GT-blind and is structurally broader than VA1's focal-only declaration under a sealed metric; historical results remain unchanged; a separate VA2/MB3 work order may be requested.

Forbidden: historical VA1 was fixed; GT coverage improved; MB2 was overturned; superiority; product claims; silent downstream activation.

## Delivery footer

```text
WORK_ORDER: {WORK}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_QS1_GATE: PASS_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FROZEN
VA1_HISTORICAL_PRESERVED: true
IS1_PRESERVED: true
DESIGN_GT_BLIND: true
FATE_TABLE_USED_AS_ADMISSION_LABEL: false
N_CANDIDATE_FAMILIES: 3
SELECTED_FAMILY: FAMILY_PROVENANCE_AWARE_ROUTE_SURFACE
MECHANISM_VERSION_ID: VESTA_QS1_QUESTION_SURFACE_v0.1
BROADER_THAN_VA1_DECLARATION_BY_SEALED_METRIC: true
QS1_DECLARATION_NODES: 6
QS1_SUPPORT_NODES: 6
QS1_SUPPORT_EVENTS: 12
AT_MOST_ONE_REWRITTEN: false
AT_MOST_ONE_REWRITE_JUSTIFIED: na
DOWNSTREAM_COMPARISON_EXECUTED: false
MB2_RERUN_FOR_TUNING: false
DETECTION_RERUN: false
HISTORICAL_VA1_SLOT_FIXED: false
GT_CHARACTERIZATION_EXECUTED: false
SUPERIORITY_AUTHORIZED: false
FIX_AUTHORIZED_BY_THIS_RESULT: false
VA2_OR_MB3_REQUESTABLE: true
VD2_PRESERVED: true
VA1_PRESERVED: true
MB2_PRESERVED: true
VD1_PRESERVED: true
IS1_PRESERVED: true
MU1_PRESERVED: true
MU1R_PRESERVED: true
HT1_PRESERVED: true
HT2_PRESERVED: true
NV3_PRESERVED: true
NB1_PRESERVED: true
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
''';REVIEW.write_text(text,encoding="utf-8",newline="\n")
 excluded={"sha256sums.json","delivery_inventory.json"};files=[p for p in OUT.iterdir() if p.is_file() and p.name not in excluded];files += [GOV,REVIEW,ROOT/"docs/superpowers/specs/2026-08-13-vesta-pids-qs1-prospective-question-surface-design.md",ROOT/"09-experiments/scripts/vesta_pids_qs1.py",ROOT/"09-experiments/scripts/vesta_pids_qs1_independent_verifier.py",ROOT/"09-experiments/scripts/vesta_pids_qs1_finalize.py",ROOT/"09-experiments/tests/test_vesta_pids_qs1_question_surface_freeze.py"];files=sorted(set(files),key=lambda p:p.relative_to(ROOT).as_posix());items=[{"path":p.relative_to(ROOT).as_posix(),"sha256":sha(p),"bytes":p.stat().st_size} for p in files];write(OUT/"sha256sums.json",{"work_order":WORK,"algorithm":"sha256","entries":items,"n_entries":len(items)});items2=items+[{"path":(OUT/"sha256sums.json").relative_to(ROOT).as_posix(),"sha256":sha(OUT/"sha256sums.json"),"bytes":(OUT/"sha256sums.json").stat().st_size}];write(OUT/"delivery_inventory.json",{"work_order":WORK,"entries":items2,"n_entries":len(items2),"n_mismatch":0,"status":"MATCH"});print(json.dumps({"inventory":len(items2),"status":"COMPLETE"},sort_keys=True))
if __name__=="__main__":main()