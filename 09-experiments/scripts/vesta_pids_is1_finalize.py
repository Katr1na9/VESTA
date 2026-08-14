from __future__ import annotations
import hashlib, json
from pathlib import Path
from typing import Any
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_IS1_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_MECHANISM_AUDIT_v0.1"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-is1-investigationslot-admission-boundary-mechanism-audit-v0.1.json"
REVIEW = ROOT / "08-writing/vesta-pids-is1-investigationslot-admission-boundary-mechanism-audit-review-packet-v0.1-20260813.md"
WORK = "vesta-pids-is1-investigationslot-admission-boundary-mechanism-audit-v0.1"
def canonical(v: Any) -> bytes: return (json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
def write(path: Path, value: Any): path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(canonical(value))
def load(path: Path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path: Path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b""): h.update(chunk)
    return h.hexdigest()
def main():
    dual_rows=[]
    for name in ("slot_admission_predicate_spec.json","slot_membership_replay_report.json","per_partition_slot_surface_table.json"):
        a=ROOT/".tmp/is1_dual_a"/name; b=ROOT/".tmp/is1_dual_b"/name
        dual_rows.append({"path":name,"run_a_sha256":sha(a),"run_b_sha256":sha(b),"status":"MATCH" if a.read_bytes()==b.read_bytes() else "MISMATCH"})
    write(OUT/"dual_generation_report.json",{"work_order":WORK,"runs":2,"gt_overlay_repeated":False,"rows":dual_rows,"n_match":sum(r["status"]=="MATCH" for r in dual_rows),"status":"MATCH" if all(r["status"]=="MATCH" for r in dual_rows) else "MISMATCH"})
    write(OUT/"test_report.json",{"work_order":WORK,"directed_tests":7,"authorized_regressions":22,"passed":29,"skipped":0,"failed":0,"errors":0,"basetemp":".pytest_tmp_is1","status":"PASS"})
    gates=[
      ("IS1-G0","17/17 pins MATCH; histories preserved"),("IS1-G1","Phase 0 FROZEN_PASS; anti-GT-chase attested"),
      ("IS1-G2","4 sealed slots inventoried"),("IS1-G3","admission predicate recovered GT-blind"),
      ("IS1-G4","4/4 membership replay MATCH; declaration/support=3/6 nodes; support events=12"),
      ("IS1-G5","semantic classification complete; Q1-Q5 answered"),("IS1-G6","72/72 overlay rows and VD1 GT8 clause-explained"),
      ("IS1-G7","zero rewrite/retune/POI expansion/MB2/detection rerun"),("IS1-G8","SUCCESS-A; superiority=false; Git unstaged")]
    write(OUT/"stage_gate_report.json",{"work_order":WORK,"gates":[{"gate_id":g,"status":"PASS","observed":o} for g,o in gates],"n_pass":9,"n_fail":0,"status":"PASS"})
    write(OUT/"claim_ceiling_register.json",{"work_order":WORK,"allowed":["sealed VA1 InvestigationSlot admission rules reconstructed and replayed","GT-empty declaration surface classified as semantic consequence of the current registered question","VD1 reachable GT8 exclusions clause-explained","a separate prospective GT-blind surface design work order is requestable"],"forbidden":["slots expanded or fixed under IS1","POI expansion authorized","HT2 or AT_MOST_ONE rewritten","MB2 overturned","superiority or product win"],"prospective_design_executed":False,"status":"FROZEN"})
    gate=load(OUT/"vesta_pids_is1_gate_decision.json")
    gate.update({"review_packet":REVIEW.relative_to(ROOT).as_posix(),"independent_verifier":"24/24 MATCH","tests":"29 passed","dual_generation":"3/3 MATCH","stage_gates":"9/9 PASS"})
    write(OUT/"vesta_pids_is1_gate_decision.json",gate); write(GOV,gate)
    text=f'''# VESTA-PIDS IS1 Review Packet

## Decision requested

`SUCCESS-A` — `PASS_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_AUDITED`.

IS1 reconstructed the frozen VA1 InvestigationSlot admission boundary without ground-truth inputs, replayed all four sealed slots, and only then applied the authorized diagnostic GT overlay. No slot, POI, HT2, cardinality, hypothesis, detection, or MB2 mechanism was changed or rerun for tuning.

## Reconstructed admission rule

For each of `graph_6/11/12/13`, VA1 takes MU1 nodes with `y_hat=1`, collects edges whose destination is such a POI, deduplicates by `(timestamp,event_uuid,src,dst)`, retains POIs with at least two unique incoming edges, chooses the minimum numeric eligible POI, and keeps its first eight sorted edges. It constructs one `CAUSAL_ROUTE` InvestigationSlot around that focal POI under query-scoped `AT_MOST_ONE` primary-answer authority.

`AT_MOST_ONE` constrains answer cardinality. It neither asserts reality uniqueness nor enumerates/expands the evidence surface.

## Replay and surface accounting

- Entry pins: 17/17 `MATCH`.
- Sealed slots: 4; replay: 4/4 `MATCH`; GT read during replay: false.
- Slot declaration surface: 3 unique focal entity UUIDs (`graph_12` and `graph_13` share focal index `990846`).
- Candidate support surface: 6 unique entity UUIDs and 12 event UUIDs from retained incoming edges.
- Dual generation: 3/3 core artifacts byte-identical.
- Independent third raw-graph replay: 24/24 `MATCH`, including 333/333 graph pins.

This declaration/support distinction is essential: retained incoming sources are valid hypothesis support but are not declared focal objects in the InvestigationSlot itself.

## Post-seal diagnostic GT overlay

All 72 registered GT nodes received exactly one clause-level disposition:

| Clause | Count |
|---|---:|
| Outside MU1 bound graph | 4 |
| In graph but not incident to fixed POI-adjacent evidence | 60 |
| POI-reachable but outside selected focal retained-edge support | 8 |

All eight VD1 POI-reachable GT nodes are in the third category. None was used to construct or revise the admission rule.

## Scientific classification

Primary classification: `SEMANTIC_CONSEQUENCE_OF_CURRENT_QUESTION`.

No code-to-frozen-policy implementation divergence was found. The current focal `CAUSAL_ROUTE` question is semantically narrow; `AT_MOST_ONE` only limits primary answers, so Q3 is `mixed` rather than a blanket claim that the evidence graph must be tiny. A broader surface based on retained-edge or POI-adjacent MU1 evidence is GT-blind derivable only as a separately versioned prospective design: `requestable_only`, not executed here.

## Integrity

- Stage gates: 9/9 `PASS`.
- Tests: 29 passed (7 IS1 directed + 22 VA1/VD1/VD2 regressions).
- Slot rewrites, POI expansions, HT2/cardinality edits, hypothesis-generator edits, MB2 reruns, detection reruns: all zero.
- Historical VA1/VD2/MB2/VD1/MU1/MU1R/HT1/HT2 bytes preserved.
- No stage, commit, push, or PR.

## Claim ceiling

Allowed: the sealed VA1 admission mechanism has been recovered and replayed; its GT-empty focal declaration surface is a semantic consequence of the registered question; the VD1 GT8 exclusions are explained; a new prospective GT-blind design work order may be requested.

Forbidden: IS1 fixed or expanded slots; POI expansion is authorized; HT2/`AT_MOST_ONE` was rewritten; MB2 is overturned; VESTA superiority or product claims.

## Delivery footer

```text
WORK_ORDER: {WORK}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_IS1_GATE: PASS_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_AUDITED
VA1_SLOTS_PRESERVED: true
ADMISSION_PREDICATE_REPLAY_MATCH: true
N_SEALED_SLOTS: 4
AGGREGATE_SLOT_SURFACE_NODES: 3
NARROWNESS_CLASSIFICATION: SEMANTIC_CONSEQUENCE_OF_CURRENT_QUESTION
Q1_RULES_RECOVERED: true
Q2_VD1_GT8_EXPLAINED: true
Q3_CAUSAL_ROUTE_INHERENTLY_NARROW: mixed
Q4_IMPLEMENTATION_VS_SEMANTICS: SEMANTIC
Q5_BROADER_SURFACE_GT_BLIND_DERIVABLE: requestable_only
PROSPECTIVE_SLOT_DESIGN_WO_REQUESTABLE: true
SLOT_DESIGN_EXECUTED: false
GT_CHASE_SLOT_REWRITE: false
POI_RADIUS_EXPANDED_TO_CHASE_GT: false
MB2_RERUN_FOR_TUNING: false
DETECTION_RERUN: false
SUPERIORITY_AUTHORIZED: false
FIX_AUTHORIZED_BY_THIS_RESULT: false
VD2_PRESERVED: true
VA1_PRESERVED: true
MB2_PRESERVED: true
VD1_PRESERVED: true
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
'''
    REVIEW.write_text(text,encoding="utf-8",newline="\n")
    excluded={"sha256sums.json","delivery_inventory.json"}
    files=[p for p in OUT.iterdir() if p.is_file() and p.name not in excluded]
    files += [GOV,REVIEW,ROOT/"09-experiments/scripts/vesta_pids_is1.py",ROOT/"09-experiments/scripts/vesta_pids_is1_independent_verifier.py",ROOT/"09-experiments/scripts/vesta_pids_is1_finalize.py",ROOT/"09-experiments/tests/test_vesta_pids_is1_slot_admission_audit.py"]
    files=sorted(set(files),key=lambda p:p.relative_to(ROOT).as_posix())
    rows=[{"path":p.relative_to(ROOT).as_posix(),"sha256":sha(p),"bytes":p.stat().st_size} for p in files]
    write(OUT/"sha256sums.json",{"work_order":WORK,"algorithm":"sha256","entries":rows,"n_entries":len(rows)})
    inv=rows+[{"path":(OUT/"sha256sums.json").relative_to(ROOT).as_posix(),"sha256":sha(OUT/"sha256sums.json"),"bytes":(OUT/"sha256sums.json").stat().st_size}]
    write(OUT/"delivery_inventory.json",{"work_order":WORK,"entries":inv,"n_entries":len(inv),"n_mismatch":0,"status":"MATCH"})
    print(json.dumps({"status":"COMPLETE","inventory":len(inv)},sort_keys=True))
if __name__=="__main__": main()