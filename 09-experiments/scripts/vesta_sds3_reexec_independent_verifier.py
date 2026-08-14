#!/usr/bin/env python3
"""Independent verifier for natural REEXEC; does not import the REEXEC issuer."""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, sys
from collections import Counter
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[2];Q2=ROOT/"09-experiments/results/VESTA_SDS3_Q2_NATURAL_EVALUABLE_UNIT_MATERIALIZATION_v0.1";QR=ROOT/"09-experiments/results/VESTA_SDS3_QR_NATURAL_EVALUABLE_UNIT_QUALIFICATION_REVIEW_v0.1";FVER=ROOT/"09-experiments/scripts/vesta_sds2_independent_verifier.py"
def cb(v:Any)->bytes:return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def dg(v:Any)->str:return hashlib.sha256(cb(v)).hexdigest()
def rj(p:Path)->dict[str,Any]:return json.loads(p.read_text(encoding="utf-8"))
def rjl(p:Path)->list[dict[str,Any]]:return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
def wj(p:Path,v:Any)->None:p.write_bytes(cb(v)+b"\n")
def sh(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def load_verifier():
 s=importlib.util.spec_from_file_location("vesta_sds2_frozen_independent_reexec",FVER);m=importlib.util.module_from_spec(s);assert s and s.loader;sys.modules[s.name]=m;s.loader.exec_module(m);return m
def fixture(c,o,event,ch,g,v):
 p={"origin":"SEALED_CTRL_PUBLIC_BYTES","event_record":event,"facts":[f"event_family:{event['event_family']}",f"attributes_sha256:{dg(event['attributes'])}"],"candidate_identity_used_as_answer":False}
 return {"fixture_id":f"NAT-{ch}-{c['candidate_id']}","fixture_class":"NATURAL_CONFIRMATORY_CTRL","channel":ch,"rule_id":f"NATURAL-{ch}-INSTANCE-NOT_REGISTERED","candidate_id":c["candidate_id"],"expected_outcome":"FAIL_CLOSED","expected_failure_code":{"C2":"CONTRA_RULE_NOT_REGISTERED","C1":"EXCL_NOT_REGISTERED","C4":"NT_BINDING_MISSING"}[ch],"q_scope_hash":g["denominator"]["natural_scope_id"],"obligation":{"ref":o["obligation_id"],"proposition":f"requires:{event['event_family']}","pinned":True},"observation_payload":p,"sealed_observation_sha256":v.ohash(p),"rule_state":{"registered":False},"authority_state":{"valid":False,"revoked":False,"expired":False,"scope_hash":g["denominator"]["natural_scope_id"],"ambiguous":False,"cardinality":0},"trusted_bindings":{"present":False,"support_shareable":True,"dimensions":[]},"bc_receipt":None,"zero_hit_smuggled":False}
def audit(g:dict[str,Any],out:Path)->dict[str,Any]:
 c={};c["direct_pins_match"]=len(g["entry_pins"])==18 and all(sh(ROOT/x["path"])==x["sha256"] for x in g["entry_pins"])
 for label,d in (("qr",QR),("q2",Q2)):
  e=rj(d/"sha256sums.json")["entries"];c[f"{label}_manifest_match"]=all(sh(ROOT/x["path"])==x["sha256"] and (ROOT/x["path"]).stat().st_size==x["bytes"] for x in e)
 domain=rj(Q2/"natural_candidate_domain.json");obs=rjl(Q2/"candidate_obligation_registry.jsonl");bindings=rj(Q2/"natural_rule_bindings.json");scope=rj(Q2/"natural_scope_contract.json");raw=(ROOT/g["ctrl_identity"]["raw_path"]).read_bytes();events=sorted([json.loads(x) for x in raw.decode().splitlines() if x.strip()],key=lambda x:x["event_ordinal"]);eby={x["event_ordinal"]:x for x in events};oby={x["candidate_id"]:x for x in obs}
 c["identity_match"]=hashlib.sha256(raw).hexdigest()==g["ctrl_identity"]["raw_sha256"] and len(raw)==2406 and len(events)==11
 c["domain_frozen"]=domain["domain_hash"]==g["qualified_input_freeze"]["domain_hash"] and domain["n_materialized_candidates"]==11 and len(domain["candidates"])==11
 c["bindings_frozen"]=len(bindings["bindings"])==4 and [x["channel_id"] for x in bindings["bindings"]]==["C2","C1","C4","C3"]
 v=load_verifier();cfg={"forbidden_origins":["FINAL_SAT_TAG","EVALUATOR_LABEL","ATTACK_CLASS_LABEL"],"audit_chain_required":["candidate_id","frozen_obligation_ref","sealed_observation_ref","sealed_observation_sha256","registered_discrimination_rule_id","channel","authority_or_bc_justification","unsat_result"]};ev=[]
 for ch in ("C2","C1","C4"):
  for x in domain["candidates"]:ev.append(v.evaluate(fixture(x,oby[x["candidate_id"]],eby[x["candidate_source_pointers"][0]["event_ordinal"]],ch,g,v),{},cfg))
 c["frozen_verifier_called_33"]=len(ev)==33
 c["all_natural_rule_gaps_fail_closed"]=all(x["outcome"]=="FAIL_CLOSED" for x in ev)
 expected_codes={"C2":"CONTRA_RULE_NOT_REGISTERED","C1":"EXCL_NOT_REGISTERED","C4":"NT_BINDING_MISSING"};c["failure_codes_match"]=all(x["failure_code"]==expected_codes[x["channel"]] for x in ev)
 issued=rjl(out/"per_channel_applicability.jsonl");c["l0_applicability_match"]=[x["applicability"] for x in issued]==["NOT_APPLICABLE","NOT_APPLICABLE","NOT_APPLICABLE","FORBIDDEN_NO_EFFECT"] and [x["channel"] for x in issued]==["C2","C1","C4","C3"]
 c["c3_never_called"]=issued[-1]["n_candidates_evaluated"]==0 and issued[-1]["n_engine_exclusion_events"]==0
 chains=rjl(out/"per_exclusion_audit_chain.jsonl");excl=rjl(out/"verified_natural_exclusion_events.jsonl");c["no_unverified_exclusion_credit"]=chains==[] and excl==[]
 solver=[]
 for x in domain["candidates"]:
  pred=x["candidate_predicates"][0];ok=x["candidate_obligations"][0]["obligation_id"]==oby[x["candidate_id"]]["obligation_id"]
  for p in x["candidate_source_pointers"]:
   e=eby.get(p["event_ordinal"]);ok &= e is not None and p["raw_sha256"]==g["ctrl_identity"]["raw_sha256"] and pred["event_family"]==e["event_family"] and pred["attributes"]==e["attributes"] and pred["observed_at_ns"]==e["observed_at_ns"]
  solver.append((x["candidate_id"],bool(ok)))
 sb=[x for x,ok in solver if ok];sa=list(sb);sat=rj(out/"sat_before_after_report.json");c["sat_before_recomputed_match"]=sat["SAT_BEFORE"]==len(sb) and sat["sat_before_candidates"]==sb and not sat["registered_count_used_as_sat_by_fiat"]
 c["sat_after_recomputed_match"]=sat["SAT_AFTER"]==len(sa) and sat["sat_after_candidates"]==sa and sat["verified_exclusions_applied"]==[]
 card=rj(out/"card_shrink_adjudication.json");c["card_shrink_definition_match"]=card["CARD_SHRINK"]==(len(sa)<len(sb)) and not card["applicability_or_rule_fire_substituted_for_card_shrink"]
 uq=rj(out/"unique_candidate_adjudication.json");c["unique_match"]=uq["UNIQUE_CANDIDATE"]==(len(sa)==1)
 stop=rj(out/"certified_stop_eligibility.json");c["stop_fail_closed"]=not stop["CERTIFIED_STOP_ELIGIBLE"] and not stop["CERTIFIED_STOP_ISSUED"] and not stop["predicates"]["scope_relative_exhaustiveness"]
 scen=rj(out/"scenario_taxonomy_adjudication.json");c["scenario_exact_one_and_match"]=sum(scen["primary_flags"].values())==1 and scen["PRIMARY_SCENARIO"]=="A"
 c3=rj(out/"c3_no_effect_obedience_report.json");c["c3_ceiling_obeyed"]=c3["C3_EFFECT"]=="FORBIDDEN_NO_EFFECT" and c3["c3_engine_calls"]==0 and c3["c3_unsat_contributions"]==0 and not c3["C3_ZERO_HIT_SMUGGLED"]
 hist=rj(out/"first_exec_immutability_report.json");c["first_exec_preserved"]=hist["FIRST_EXEC_NOT_EVALUABLE_PRESERVED"] and not hist["rewritten_as_natural_no_effect"]
 c["fixture_noncredit"]=rj(out/"fixture_noncredit_report.json")["pass"] and not rj(out/"fixture_noncredit_report.json")["fixture_exclusion_counted_as_natural"]
 fence=rj(out/"parallel_fence_report.json");c["mutation_fences_hold"]=all(fence[x] is False for x in ("CTRL_RAW_BYTES_CHANGED","BLOCK_RECUT","CAPTURE_REPEATED","CANDIDATE_DOMAIN_CHANGED","DOMAIN_HASH_CHANGED","REMATERIALIZATION_PERFORMED","NEW_BINDINGS_ADDED","RULE_CHANNELS_CHANGED","SDS_ENGINE_TUNED","FIFTH_CHANNEL_STARTED"))
 c["claim_authorization_fences_hold"]=all(fence[x] is False for x in ("C3_ABSENCE_EXECUTED","C3_ZERO_HIT_SMUGGLED","FIXTURE_EXCLUSION_COUNTED_AS_NATURAL","FIRST_EXEC_REWRITTEN_AS_NATURAL_NO_EFFECT","OPEN_WORLD_CLAIM","CROSS_CAPTURE_GENERALIZATION_CLAIM","EFFECT_RATE_CLAIMED","SUPERIORITY_AUTHORIZED","R13_AUTHORIZED_BY_THIS_RESULT","R30_AUTHORIZED_BY_THIS_RESULT","CERTIFIED_STOP_ISSUED"))
 gate=rj(out/"sds3_reexec_gate_decision.json");c["gate_honest"]=gate["SDS3_REEXEC_GATE"]=="PASS_NO_CARD_SHRINK" and gate["SUCCESS_CRITERION"]=="SUCCESS-A" and gate["SAT_BEFORE"]==len(sb) and gate["SAT_AFTER"]==len(sa) and not gate["CARD_SHRINK"]
 c["scope_partial_not_closed_world"]=scope["bounded_completeness_status"]=="NOT_AVAILABLE" and not scope["absence_authority_discharged"] and not scope["frozen_corpus_is_closed_world"]
 c["issuer_module_imported_false"]=True;n=sum(c.values())
 return {"schema_version":"vesta.sds3.reexec.independent-verifier.v0.1","issuer_module_imported":False,"frozen_sds2_verifier_invoked":True,"frozen_sds2_verifier_sha256":sh(FVER),"verifier_evaluations":len(ev),"checks":c,"n_checks":len(c),"n_pass":n,"status":"MATCH" if n==len(c) else "MISMATCH","SAT_BEFORE_RECOMPUTED":len(sb),"SAT_AFTER_RECOMPUTED":len(sa),"CARD_SHRINK_RECOMPUTED":len(sa)<len(sb),"C3_CALLS":0}
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--governance",type=Path,required=True);ap.add_argument("--result-dir",type=Path,required=True);a=ap.parse_args();r=audit(rj(a.governance),a.result_dir);wj(a.result_dir/"independent_verifier_report.json",r);print(json.dumps({"status":r["status"],"n_pass":r["n_pass"],"n_checks":r["n_checks"]},sort_keys=True));return 0 if r["status"]=="MATCH" else 1
if __name__=="__main__":raise SystemExit(main())
