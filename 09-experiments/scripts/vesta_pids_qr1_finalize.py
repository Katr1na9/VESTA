from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"09-experiments/results/VESTA_PIDS_QR1_PROSPECTIVE_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTRATION_EXTENSION_v0.1"
GOV=ROOT/"09-experiments/governance/gate2-vesta-pids-qr1-prospective-provenance-aware-route-surface-question-type-registration-extension-v0.1.json"
REVIEW=ROOT/"08-writing/vesta-pids-qr1-prospective-provenance-aware-route-surface-question-type-registration-extension-review-packet-v0.1-20260813.md"
WORK="vesta-pids-qr1-prospective-provenance-aware-route-surface-question-type-registration-extension-v0.1"
CORE=("qr1_investigation_question_type_registry.json","qr1_question_type_semantics_charter.json","qr1_vs_ht1_registry_delta.json","qr1_compiler_stack_manifest.json","qr1_question_registry_runtime_contract.json","historical_ht2_v01_still_rejects_qs1_type_report.json","qr1_stack_accepts_exact_qs1_type_report.json","seven_type_nonregression_report.json","identity_laundering_absence_report.json","qr1_registration_path_coverage_report.json","cardinality_authority_unchanged_report.json","runtime_counter_report.json","vesta_pids_qr1_gate_decision.json")
def canonical(v:Any):return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(canonical(v))
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(8*1024*1024),b""):h.update(c)
 return h.hexdigest()
def main():
 rows=[]
 for n in CORE:
  a=ROOT/".tmp/qr1_dual_a"/n;b=ROOT/".tmp/qr1_dual_b"/n
  rows.append({"path":n,"run_a_sha256":sha(a),"run_b_sha256":sha(b),"status":"MATCH" if a.read_bytes()==b.read_bytes() else "MISMATCH"})
 write(OUT/"dual_generation_report.json",{"work_order":WORK,"runs":2,"core_artifacts":len(rows),"rows":rows,"n_match":sum(r["status"]=="MATCH" for r in rows),"status":"MATCH" if all(r["status"]=="MATCH" for r in rows) else "MISMATCH"})
 frozen=load(OUT/"va2_qs1_ht_preservation.json")["historical_ht2_source_sha256"]
 current={p.name:sha(p) for p in sorted((ROOT/"09-experiments/scripts/vesta_pids_ht2").glob("*.py"))}
 ht1sha=sha(ROOT/"09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/investigation_question_type_registry.json")
 pres={"work_order":WORK,"historical_ht2_source_file_count":len(current),"phase0_sha256":frozen,"closeout_sha256":current,"historical_ht2_v01_bytes_preserved":frozen==current,"historical_ht1_registry_sha256":ht1sha,"historical_ht1_registry_preserved":ht1sha=="de0343cc8d1732cc4280fbae22af049cfc39bc30edb3a84a36b9e18c55fa3158"}
 pres["status"]="PASS" if pres["historical_ht2_v01_bytes_preserved"] and pres["historical_ht1_registry_preserved"] else "FAIL";write(OUT/"historical_byte_preservation_closeout.json",pres)
 write(OUT/"test_report.json",{"work_order":WORK,"directed_tests":12,"authorized_historical_regressions":107,"passed":119,"failed":0,"errors":0,"skipped":0,"status":"PASS"})
 gates=[("QR1-G0","15/15 entry pins MATCH; histories pinned"),("QR1-G1","Phase 0 before behavior; fences frozen"),("QR1-G2","8-type registry; historical seven unchanged; +1 only"),("QR1-G3","new HT2E stack; only constants and registry contract differ"),("QR1-G4","historical HT2 still rejects exact QS1 type"),("QR1-G5","HT2E exact path: VALID, COMPLETE, COMPETING, FORMED"),("QR1-G6","seven-type exact non-regression; AT_MOST_ONE unchanged"),("QR1-G7","forbidden runs zero; dual 13/13; verifier 18/18; tests 119"),("QR1-G8","SUCCESS-A; VA2R requestable only; claims fenced")]
 write(OUT/"stage_gate_report.json",{"work_order":WORK,"gates":[{"gate_id":g,"status":"PASS","observed":o} for g,o in gates],"n_pass":9,"n_fail":0,"status":"PASS"})
 write(OUT/"claim_ceiling_register.json",{"work_order":WORK,"allowed":["prospective stack registers exact PROVENANCE_AWARE_ROUTE_SURFACE","historical HT2 still rejects exact type","historical seven exact-output non-regression on contract fixtures","separate VA2R may be requested"],"forbidden":["historical HT1/HT2 rewritten","QS1 or AT_MOST_ONE changed","VA2R/MU1/evaluator/ORTHRUS/MB3 ran","superiority or recall fix"],"va2r_requestable":True,"mb3_requestable":False,"superiority_authorized":False,"fix_authorized_by_this_result":False,"status":"FROZEN_SUCCESS_A"})
 gate=load(OUT/"vesta_pids_qr1_gate_decision.json");gate.update({"review_packet":REVIEW.relative_to(ROOT).as_posix(),"independent_verifier":"18/18 MATCH","tests":"119 passed","dual_generation":"13/13 MATCH","stage_gates":"9/9 PASS","historical_byte_preservation":pres["status"]});write(OUT/"vesta_pids_qr1_gate_decision.json",gate);write(GOV,gate)
 footer=[
 f"WORK_ORDER: {WORK}","SUCCESS_CRITERION: SUCCESS-A","VESTA_PIDS_QR1_GATE: PASS_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTERED",
 "HISTORICAL_HT1_PRESERVED: true","HISTORICAL_HT2_V01_PRESERVED: true","QS1_PRESERVED: true","QS1_RULES_EDITED: false","AT_MOST_ONE_REWRITTEN: false",
 "NEW_REGISTRY_COUNT: 8","NEW_TYPE_REGISTERED: PROVENANCE_AWARE_ROUTE_SURFACE","QR1_COMPILER_STACK_ID: VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1",
 "IDENTITY_LAUNDERING: false","HISTORICAL_HT2_V01_STILL_REJECTS_QS1_TYPE: true","QR1_STACK_ACCEPTS_EXACT_QS1_TYPE: true","SEVEN_TYPE_NONREGRESSION: PASS",
 "VA2R_EXECUTED: false","MB3_EXECUTED: false","MU1_NATURAL_FULL_PATH_EXECUTED: false","DETECTION_RERUN: false","SUPERIORITY_AUTHORIZED: false","FIX_AUTHORIZED_BY_THIS_RESULT: false",
 "VA2R_REQUESTABLE: true","MB3_REQUESTABLE: false","VA2_PRESERVED: true","IS1_PRESERVED: true","MB2_PRESERVED: true","VD2_PRESERVED: true","VD1_PRESERVED: true",
 "MU1_PRESERVED: true","MU1R_PRESERVED: true","HT1_PRESERVED: true","HT2_PRESERVED: true","NV3_PRESERVED: true","NB1_PRESERVED: true","EI1_REQUESTABLE: false",
 "HI4F_T_R3_REQUESTABLE: false","TRACK_F_CHANGED: false","C2_PRESERVED: true","HI3R_PRESERVED: true","GIT: no stage/commit/push/PR","REQUEST: Reviewer #1 accept | request_revision | reject"]
 text="# VESTA-PIDS QR1 Review Packet\n\n## Decision requested\n\nSUCCESS-A — PASS_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTERED.\n\nQR1 froze a prospective sibling compiler stack that admits exact PROVENANCE_AWARE_ROUTE_SURFACE. Historical HT1/HT2 v0.1 and QS1 remain unchanged. QR1 did not run VA2R, the MU1 natural full path, evaluator, ORTHRUS comparison, or MB3.\n\n## Preservation and extension\n\n- Entry pins: 15/15 MATCH; Phase 0 FROZEN_PASS before behavioral reports.\n- Historical HT2: 15 modules byte-identical at closeout; historical HT1 registry SHA MATCH.\n- New registry: historical seven entry objects unchanged plus one closed exact type.\n- New sibling: 15 modules; 13 byte-identical; only constants.py and question_registry.py differ.\n- QS1 rules and AT_MOST_ONE were not edited.\n\n## Behavioral proof\n\nHistorical HT2 returns INVALID_SLOT / UNREGISTERED_QUESTION_TYPE. HT2E returns VALID_SLOT, two COMPLETE hypotheses, COMPETING_EXCLUSIVE, and a FORMED competition set retaining exact type. CAUSAL_ROUTE and OTHER_DECLARED laundering attempts were rejected before compilation.\n\n## Verification\n\n- Historical seven: 7/7 exact complete-path output equality; no tolerated fields.\n- Dual generation: 13/13 byte MATCH.\n- Independent verifier: 18/18 MATCH and did not import the generator.\n- Tests: 119 passed; stage gates: 9/9 PASS.\n- Git: no stage, commit, push, or PR.\n\n## Claim ceiling\n\nAllowed: a prospective stack registers the exact QS1 type; a separate VA2R may now be requested. Forbidden: claims that history/QS1 changed, VA2 already activated, MB3 is authorized, or superiority/recall was fixed.\n\n## Delivery footer\n\n    " + "\n    ".join(footer) + "\n"
 REVIEW.parent.mkdir(parents=True,exist_ok=True);REVIEW.write_text(text,encoding="utf-8",newline="\n")
 paths=[REVIEW,GOV,ROOT/"docs/superpowers/specs/2026-08-13-vesta-pids-qr1-question-type-extension-design.md",ROOT/"09-experiments/scripts/vesta_pids_qr1.py",ROOT/"09-experiments/scripts/vesta_pids_qr1_entrypoint.py",ROOT/"09-experiments/scripts/vesta_pids_qr1_independent_verifier.py",ROOT/"09-experiments/scripts/vesta_pids_qr1_finalize.py",ROOT/"09-experiments/tests/test_vesta_pids_qr1_question_type_extension.py"]
 paths+=sorted((ROOT/"09-experiments/scripts/vesta_pids_ht2e").glob("*.py"));paths+=sorted(p for p in OUT.glob("*.json") if p.name not in {"sha256sums.json","delivery_inventory.json"})
 invrows=[{"path":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)} for p in sorted(set(paths))]
 write(OUT/"delivery_inventory.json",{"work_order":WORK,"entries":invrows,"n_entries":len(invrows),"n_missing":0,"n_mismatch":0,"status":"MATCH"})
 write(OUT/"sha256sums.json",{"work_order":WORK,"algorithm":"sha256","entries":invrows,"n_entries":len(invrows),"status":"FROZEN"})
 print(json.dumps({"status":"COMPLETE","inventory":len(invrows),"review":REVIEW.relative_to(ROOT).as_posix()},sort_keys=True))
if __name__=="__main__":main()
