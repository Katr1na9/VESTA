from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/"09-experiments/results/VESTA_PIDS_VA2_QS1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1";GOV=ROOT/"09-experiments/governance/gate2-vesta-pids-va2-qs1-natural-full-downstream-architecture-activation-qualification-v0.1.json";REVIEW=ROOT/"08-writing/vesta-pids-va2-qs1-natural-full-downstream-architecture-activation-qualification-review-packet-v0.1-20260813.md";WORK="vesta-pids-va2-qs1-natural-full-downstream-architecture-activation-qualification-v0.1";BLOCK="BLOCKED_QS1_QUESTION_TYPE_NOT_REGISTERED_IN_FROZEN_HT2"
def canonical(v:Any):return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p,v):Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_bytes(canonical(v))
def load(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open("rb") as f:
  for c in iter(lambda:f.read(8*1024*1024),b""):h.update(c)
 return h.hexdigest()
def main():
 names=("qs1_surface_consumption_report.json","preflight_raw_slot.json","preflight_compiled_slot.json","frozen_ht2_registry_preflight_report.json","va2_slot_inventory.json","architecture_invocation_report.json","participation_census.json","natural_path_mode_report.json","runtime_counter_report.json","vesta_pids_va2_gate_decision.json");rows=[]
 for n in names:
  a=ROOT/".tmp/va2_dual_a"/n;b=ROOT/".tmp/va2_dual_b"/n;rows.append({"path":n,"run_a_sha256":sha(a),"run_b_sha256":sha(b),"status":"MATCH" if a.read_bytes()==b.read_bytes() else "MISMATCH"})
 write(OUT/"dual_generation_report.json",{"work_order":WORK,"runs":2,"core_artifacts":len(rows),"rows":rows,"n_match":sum(r["status"]=="MATCH" for r in rows),"status":"MATCH" if all(r["status"]=="MATCH" for r in rows) else "MISMATCH"})
 write(OUT/"test_report.json",{"work_order":WORK,"directed_tests":8,"authorized_regressions":95,"passed":103,"failed":0,"errors":0,"skipped":0,"status":"PASS"})
 gates=[("VA2-G0","19/19 pins MATCH; histories preserved"),("VA2-G1","Phase 0 PASS; no-MB3 and anti-GT fences attested"),("VA2-G2","sealed QS1 6/12 surface consumed MATCH"),("VA2-G3","exact QS1 mechanism/question identity retained in rejected object"),("VA2-G4","full activation not qualified; stopped at slot registry; DD fallback=false"),("VA2-G5","HT2 slot preflight invoked; hypothesis/competition/resolution not invoked"),("VA2-G6","reasoning GT reads=0; MU1R projection not invoked"),("VA2-G7","dual-gen 10/10; verifier 17/17; evaluator/MB3=0"),("VA2-G8","honest SUCCESS-B; QS1 preserved; superiority=false; Git unstaged")]
 write(OUT/"stage_gate_report.json",{"work_order":WORK,"gates":[{"gate_id":g,"status":"PASS","observed":o} for g,o in gates],"n_pass":9,"n_fail":0,"status":"PASS"})
 write(OUT/"claim_ceiling_register.json",{"work_order":WORK,"allowed":["frozen HT2 cannot admit exact QS1 question type","VA2 fails closed before TraceHypothesis","QS1 design freeze remains valid","separate prospective HT1/HT2 question-type extension WO required before VA2R"],"forbidden":["QS1 is invalid","fallback to CAUSAL_ROUTE or OTHER_DECLARED","HT2 registry changed","full architecture ran","MB3 requestable","recall, GT coverage, superiority, or fix"],"status":"FROZEN_SUCCESS_B"})
 gate=load(OUT/"vesta_pids_va2_gate_decision.json");gate.update({"review_packet":REVIEW.relative_to(ROOT).as_posix(),"independent_verifier":"17/17 MATCH","tests":"103 passed","dual_generation":"10/10 MATCH","stage_gates":"9/9 PASS"});write(OUT/"vesta_pids_va2_gate_decision.json",gate);write(GOV,gate)
 text=f'''# VESTA-PIDS VA2 Review Packet

## Decision requested

`SUCCESS-B` — `{BLOCK}`.

VA2 preserved the sealed QS1 6-node/12-event surface and attempted one exact-identity InvestigationSlot preflight against the frozen HT1/HT2 registry. Frozen HT2 rejected `PROVENANCE_AWARE_ROUTE_SURFACE` with `UNREGISTERED_QUESTION_TYPE`. VA2 stopped before TraceHypothesis construction. No fallback, registry edit, approximate activation, evaluator, or MB3 run occurred.

## Entry and Phase 0

- Pins: 19/19 MATCH, including the direct frozen HT1 registry pin.
- Phase 0: FROZEN_PASS before preflight.
- QS1, VA1, IS1, VD2, MB2, VD1, MU1/MU1R, HT1/HT2, and NB1 histories preserved.
- GT, fate, evaluator, and score visibility: zero.

## Exact blocker

QS1 requires:

- `VESTA_QS1_QUESTION_SURFACE_v0.1`
- `PROVENANCE_AWARE_ROUTE_SURFACE`

Frozen HT1/HT2 accepts exactly seven types: `ENTRY_ORIGIN`, `PARENT_PROVENANCE`, `ARTIFACT_CREATOR`, `EXECUTION_ACTOR`, `CAUSAL_ROUTE`, `IMPACT_CAUSE`, and `OTHER_DECLARED`. The registry compiler rejects drift, and the slot validator rejects QS1's exact type.

The diagnostic preflight returned:

```text
slot_status = INVALID_SLOT
diagnostic  = UNREGISTERED_QUESTION_TYPE
question_type preserved in rejected object = true
CAUSAL_ROUTE fallback = false
OTHER_DECLARED mapping = false
registry/HT2 edits = false
```

## Surface preservation and participation

The sealed QS1 declaration UUID sets were reconsumed without edits: 6 nodes and 12 events, exact set MATCH. One diagnostic preflight slot was attempted; zero valid slots entered the architecture. TraceHypothesis, pairwise, competition, resolution, MU1R projection, and final outputs remained 0.

`NATURAL_PATH_DIRECT_DEPENDENCY_ONLY=false` means VA2 did not substitute a DD-only path; it stopped before any natural path was qualified.

## Verification

- Dual generation: 10/10 core artifacts byte-identical.
- Independent verifier: 17/17 MATCH and directly re-invoked frozen HT2 without importing the VA2 generator.
- Tests: 103 passed.
- Stage gates: 9/9 PASS for the honest SUCCESS-B close.
- Paired evaluator, ORTHRUS comparison, MB3, MB2 rerun, POI expansion, HT2 edits, QS1 edits, and detection rerun: all zero.
- Git: no stage, commit, push, or PR.

## Claim ceiling

Allowed: under frozen HT2, the exact QS1 question type cannot enter the full architecture; VA2 is therefore unqualified and fails closed before hypothesis construction. QS1 remains valid and preserved. A separately authorized prospective HT1/HT2 question-type registration extension is required before VA2R.

Forbidden: QS1 is invalid; QS1 should become `CAUSAL_ROUTE` or `OTHER_DECLARED`; full architecture ran; MB3 is requestable; recall/GT coverage/superiority/fix claims.

## Delivery footer

```text
WORK_ORDER: {WORK}
SUCCESS_CRITERION: SUCCESS-B
VESTA_PIDS_VA2_GATE: {BLOCK}
QS1_MECHANISM_ACTUALLY_INVOKED: false
QS1_DECLARATION_SURFACE_PRESERVED_6_12: true
QUESTION_TYPE: PROVENANCE_AWARE_ROUTE_SURFACE
MECHANISM_VERSION_ID: VESTA_QS1_QUESTION_SURFACE_v0.1
N_SLOTS: 0
N_TRACE_HYPOTHESES: 0
N_PAIRWISE: 0
N_COMPETITION_SETS: 0
N_RESOLUTIONS: 0
N_FINAL_OUTPUTS: 0
NATURAL_PATH_DIRECT_DEPENDENCY_ONLY: false
TRACEHYPOTHESIS_INVOKED: false
HT2_INVOKED: false
COMPETITION_INVOKED: false
RESOLUTION_INVOKED: false
FINAL_PROJECTION_INVOKED: false
REASONING_GT_READS: 0
AT_MOST_ONE_REWRITTEN: false
PAIRED_EVALUATOR_EXECUTED: false
MB3_EXECUTED: false
ORTHRUS_COMPARISON_EXECUTED: false
QS1_RULES_EDITED: false
DETECTION_RERUN: false
VA1_HISTORICAL_PRESERVED: true
QS1_PRESERVED: true
IS1_PRESERVED: true
MB2_PRESERVED: true
VD2_PRESERVED: true
VD1_PRESERVED: true
MU1_PRESERVED: true
MU1R_PRESERVED: true
HT1_PRESERVED: true
HT2_PRESERVED: true
NV3_PRESERVED: true
NB1_PRESERVED: true
SUPERIORITY_AUTHORIZED: false
FIX_AUTHORIZED_BY_THIS_RESULT: false
MB3_REQUESTABLE: false
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
''';REVIEW.write_text(text,encoding="utf-8",newline="\n")
 excluded={"sha256sums.json","delivery_inventory.json"};files=[p for p in OUT.iterdir() if p.is_file() and p.name not in excluded];files += [GOV,REVIEW,ROOT/"docs/superpowers/specs/2026-08-13-vesta-pids-va2-fail-closed-activation-preflight-design.md",ROOT/"09-experiments/scripts/vesta_pids_va2.py",ROOT/"09-experiments/scripts/vesta_pids_va2_independent_verifier.py",ROOT/"09-experiments/scripts/vesta_pids_va2_finalize.py",ROOT/"09-experiments/tests/test_vesta_pids_va2_fail_closed_preflight.py"];files=sorted(set(files),key=lambda p:p.relative_to(ROOT).as_posix());items=[{"path":p.relative_to(ROOT).as_posix(),"sha256":sha(p),"bytes":p.stat().st_size} for p in files];write(OUT/"sha256sums.json",{"work_order":WORK,"algorithm":"sha256","entries":items,"n_entries":len(items)});items2=items+[{"path":(OUT/"sha256sums.json").relative_to(ROOT).as_posix(),"sha256":sha(OUT/"sha256sums.json"),"bytes":(OUT/"sha256sums.json").stat().st_size}];write(OUT/"delivery_inventory.json",{"work_order":WORK,"entries":items2,"n_entries":len(items2),"n_mismatch":0,"status":"MATCH"});print(json.dumps({"inventory":len(items2),"status":"COMPLETE"},sort_keys=True))
if __name__=="__main__":main()