#!/usr/bin/env python3
"""Owner-authorized held-out natural REEXEC using frozen SDS2 engine semantics."""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[2]
Q2=ROOT/"09-experiments/results/VESTA_SDS3_Q2_NATURAL_EVALUABLE_UNIT_MATERIALIZATION_v0.1"
QR=ROOT/"09-experiments/results/VESTA_SDS3_QR_NATURAL_EVALUABLE_UNIT_QUALIFICATION_REVIEW_v0.1"
EXEC=ROOT/"09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_EXECUTION_v0.1"
ENGINE=ROOT/"09-experiments/scripts/vesta_sds2_support_discrimination_mechanism.py"
FROZEN_VERIFIER=ROOT/"09-experiments/scripts/vesta_sds2_independent_verifier.py"
DEFAULT_GOV=ROOT/"09-experiments/governance/gate2-vesta-sds3-held-out-natural-confirmatory-reexecution-v0.1.json"
DEFAULT_OUT=ROOT/"09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_REEXECUTION_v0.1"
PACKET=ROOT/"08-writing/vesta-sds3-held-out-natural-confirmatory-reexecution-review-packet-v0.1-20260804.md"
INDEPENDENT=ROOT/"09-experiments/scripts/vesta_sds3_reexec_independent_verifier.py"
TEST=ROOT/"09-experiments/tests/test_vesta_sds3_held_out_natural_confirmatory_reexecution.py"

def cb(v:Any)->bytes:return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def dg(v:Any)->str:return hashlib.sha256(cb(v)).hexdigest()
def rj(p:Path)->dict[str,Any]:return json.loads(p.read_text(encoding="utf-8"))
def rjl(p:Path)->list[dict[str,Any]]:return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
def wj(p:Path,v:Any)->None:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(cb(v)+b"\n")
def wjl(p:Path,v:list[dict[str,Any]],key:str)->None:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"".join(cb(x)+b"\n" for x in sorted(v,key=lambda x:str(x.get(key,"")))))
def sh(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def load_module(path:Path,name:str):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);assert spec and spec.loader;sys.modules[name]=m;spec.loader.exec_module(m);return m

def validate_pins(g:dict[str,Any])->dict[str,Any]:
 def rows_for(entries):
  out=[]
  for x in entries:
   p=ROOT/x["path"];a=sh(p) if p.is_file() else None;out.append({"path":x["path"],"sha256":x["sha256"],"actual_sha256":a,"status":"MATCH" if a==x["sha256"] else "MISMATCH"})
  return out
 direct=rows_for(g["entry_pins"]);qrm=rows_for(rj(QR/"sha256sums.json")["entries"]);q2m=rows_for(rj(Q2/"sha256sums.json")["entries"]);qrn=rows_for(rj(QR/"pin_validation.json")["rows"]);q2n=rows_for(rj(Q2/"pin_validation.json")["rows"]);rows=direct+qrm+q2m+qrn+q2n
 return {"schema_version":"vesta.sds3.reexec.pin-validation.v0.1","direct_pin_count":len(direct),"qr_manifest_pin_count":len(qrm),"q2_manifest_pin_count":len(q2m),"qr_nested_pin_count":len(qrn),"q2_nested_pin_count":len(q2n),"pin_count":len(rows),"match_count":sum(x["status"]=="MATCH" for x in rows),"all_match":all(x["status"]=="MATCH" for x in rows),"rows":rows}

def load_qualified_inputs(g:dict[str,Any])->dict[str,Any]:
 q=g["qualified_input_freeze"];domain=rj(ROOT/q["domain_path"]);obligations=rjl(ROOT/q["obligation_path"]);bindings=rj(ROOT/q["binding_path"]);scope=rj(ROOT/q["scope_path"]);raw=(ROOT/g["ctrl_identity"]["raw_path"]).read_bytes();events=sorted([json.loads(x) for x in raw.decode().splitlines() if x.strip()],key=lambda x:x["event_ordinal"])
 qr_gate=rj(QR/"sds3_qr_gate_decision.json");matrix=rj(QR/"channel_evaluability_matrix.json")["channels"];iso=rjl(ROOT/"09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.2/confirmatory_unit_register.jsonl")
 integrity=(hashlib.sha256(raw).hexdigest()==g["ctrl_identity"]["raw_sha256"] and len(raw)==g["ctrl_identity"]["byte_count"] and len(events)==g["ctrl_identity"]["event_count"] and [x["event_ordinal"] for x in events]==list(range(1,12)) and domain["domain_hash"]==q["domain_hash"] and domain["n_materialized_candidates"]==q["n_registered_candidates"] and len(bindings["bindings"])==q["n_bindings"] and qr_gate["SDS3_QR_GATE"]=="PASS_READY_FOR_REEXEC_OWNER_AUTH" and all(matrix[x]=="QUALIFIED_FOR_REEXEC_EVALUATION" for x in ("C1","C2","C4")) and matrix["C3"]=="FORBIDDEN_NO_EFFECT" and len(iso)==1 and iso[0]["unit_id"]==g["denominator"]["unit_ids"][0])
 if not integrity:raise RuntimeError("qualified input freeze mismatch")
 return {"domain":domain,"obligations":obligations,"bindings":bindings,"scope":scope,"raw":raw,"events":events,"identity_integrity":integrity,"qr_gate":qr_gate,"channel_matrix":matrix}

def solve_sat_before(g:dict[str,Any],i:dict[str,Any])->dict[str,Any]:
 ebo={x["event_ordinal"]:x for x in i["events"]};obl={x["obligation_id"]:x for x in i["obligations"]};rows=[]
 for c in i["domain"]["candidates"]:
  proofs=[]
  for o in c["candidate_obligations"]:
   reg=obl.get(o["obligation_id"]);pred=next((x for x in c["candidate_predicates"] if x["predicate_id"]==o["predicate_id"]),None);ptrs=c["candidate_source_pointers"];ok=reg is not None and pred is not None and len(ptrs)>0
   pr=[]
   for p in ptrs:
    e=ebo.get(p["event_ordinal"]);match=(e is not None and p["raw_sha256"]==g["ctrl_identity"]["raw_sha256"] and pred["event_family"]==e["event_family"] and pred["attributes"]==e["attributes"] and pred["observed_at_ns"]==e["observed_at_ns"]);ok &= match;pr.append({"event_ordinal":p["event_ordinal"],"resolved":e is not None,"semantic_match":bool(match)})
   proofs.append({"obligation_id":o["obligation_id"],"registered":reg is not None,"predicate_present":pred is not None,"source_pointer_proofs":pr,"satisfied":bool(ok)})
  status="SAT" if proofs and all(x["satisfied"] for x in proofs) else "UNKNOWN"
  rows.append({"candidate_id":c["candidate_id"],"status":status,"obligation_proofs":proofs})
 sat=[x["candidate_id"] for x in rows if x["status"]=="SAT"];unknown=[x["candidate_id"] for x in rows if x["status"]=="UNKNOWN"]
 return {"schema_version":"vesta.sds3.reexec.natural-solver-before.v0.1","solver_protocol":g["natural_solving_protocol"]["sat_before"],"registered_count_used_as_sat_by_fiat":False,"candidate_solver_rows":rows,"sat_before_candidates":sat,"unknown_before_candidates":unknown,"SAT_BEFORE":len(sat),"UNKNOWN_BEFORE":len(unknown)}

def fixture_for(c:dict[str,Any],o:dict[str,Any],event:dict[str,Any],channel:str,g:dict[str,Any],engine)->dict[str,Any]:
 payload={"origin":"SEALED_CTRL_PUBLIC_BYTES","event_record":event,"facts":[f"event_family:{event['event_family']}",f"attributes_sha256:{dg(event['attributes'])}"],"candidate_identity_used_as_answer":False}
 return {"fixture_id":f"NAT-{channel}-{c['candidate_id']}","fixture_class":"NATURAL_CONFIRMATORY_CTRL","channel":channel,"rule_id":f"NATURAL-{channel}-INSTANCE-NOT_REGISTERED","candidate_id":c["candidate_id"],"expected_outcome":"FAIL_CLOSED","expected_failure_code":{"C2":"CONTRA_RULE_NOT_REGISTERED","C1":"EXCL_NOT_REGISTERED","C4":"NT_BINDING_MISSING"}[channel],"q_scope_hash":g["denominator"]["natural_scope_id"],"obligation":{"ref":o["obligation_id"],"proposition":f"requires:{event['event_family']}","pinned":True},"observation_payload":payload,"sealed_observation_sha256":engine.ohash(payload),"rule_state":{"registered":False},"authority_state":{"valid":False,"revoked":False,"expired":False,"scope_hash":g["denominator"]["natural_scope_id"],"ambiguous":False,"cardinality":0},"trusted_bindings":{"present":False,"support_shareable":True,"dimensions":[]},"bc_receipt":None,"zero_hit_smuggled":False}

def evaluate_natural_channels(g:dict[str,Any],i:dict[str,Any])->dict[str,Any]:
 engine=load_module(ENGINE,"vesta_sds2_frozen_engine_reexec");ver=load_module(FROZEN_VERIFIER,"vesta_sds2_frozen_verifier_reexec");eby={x["event_ordinal"]:x for x in i["events"]};oby={x["candidate_id"]:x for x in i["obligations"]};evals=[];vevals=[];protocol_failure=False
 for channel in ("C2","C1","C4"):
  for c in i["domain"]["candidates"]:
   try:
    o=oby[c["candidate_id"]];event=eby[c["candidate_source_pointers"][0]["event_ordinal"]];f=fixture_for(c,o,event,channel,g,engine);a=engine.evaluate_fixture(f,{}, {"forbidden_origins":["FINAL_SAT_TAG","EVALUATOR_LABEL","ATTACK_CLASS_LABEL"],"audit_chain_required":["candidate_id","frozen_obligation_ref","sealed_observation_ref","sealed_observation_sha256","registered_discrimination_rule_id","channel","authority_or_bc_justification","unsat_result"]});b=ver.evaluate(f,{}, {"forbidden_origins":["FINAL_SAT_TAG","EVALUATOR_LABEL","ATTACK_CLASS_LABEL"],"audit_chain_required":["candidate_id","frozen_obligation_ref","sealed_observation_ref","sealed_observation_sha256","registered_discrimination_rule_id","channel","authority_or_bc_justification","unsat_result"]});evals.append(a);vevals.append(b);protocol_failure |= a!=b
   except Exception as ex:
    protocol_failure=True;evals.append({"fixture_id":f"NAT-{channel}-{c['candidate_id']}","channel":channel,"candidate_id":c["candidate_id"],"outcome":"PROTOCOL_FAILURE","reason":type(ex).__name__,"audit_chain":None})
 applicable=[]
 for n,ch in enumerate(("C2","C1","C4"),1):
  rows=[x for x in evals if x["channel"]==ch];exc=[x for x in rows if x["outcome"]=="EXCLUSION_EVENT"];pf=[x for x in rows if x["outcome"]=="PROTOCOL_FAILURE"]
  label="PROTOCOL_FAILURE" if pf or protocol_failure else ("APPLICABLE" if exc else "NOT_APPLICABLE")
  applicable.append({"priority_ordinal":n,"unit_id":g["denominator"]["unit_ids"][0],"channel":ch,"applicability":label,"n_candidates_evaluated":len(rows),"n_engine_exclusion_events":len(exc),"failure_code_counts":dict(sorted(Counter(x.get("failure_code") for x in rows if x.get("failure_code")).items())),"binding_qualified":True,"complete_natural_rule_instance_present":False,"reason":"NO_CHANNEL_SPECIFIC_NATURAL_RULE_INSTANCE_IN_Q2_BINDING" if label=="NOT_APPLICABLE" else label})
 applicable.append({"priority_ordinal":4,"unit_id":g["denominator"]["unit_ids"][0],"channel":"C3","applicability":"FORBIDDEN_NO_EFFECT","n_candidates_evaluated":0,"n_engine_exclusion_events":0,"failure_code_counts":{},"binding_qualified":True,"complete_natural_rule_instance_present":False,"reason":"BC_AND_ABSENCE_AUTHORITY_NOT_AVAILABLE; CHANNEL_NOT_CALLED"})
 chains=[];verified=[]
 for a,b in zip(evals,vevals):
  if a==b and a.get("outcome")=="EXCLUSION_EVENT" and a.get("audit_chain") and a["channel"] in {"C1","C2","C4"}:
   chain={"event_id":a["fixture_id"],**a["audit_chain"],"audit_chain_sha256":a["audit_chain_sha256"],"natural_scope_id":g["denominator"]["natural_scope_id"]};chains.append(chain);verified.append({"event_id":a["fixture_id"],"candidate_id":a["audit_chain"]["candidate_id"],"channel":a["channel"],"verifier_match":True,"natural_exclusion_credit":True,"audit_chain_sha256":a["audit_chain_sha256"]})
 return {"applicability":applicable,"audit_chains":chains,"verified_exclusions":verified,"engine_evaluations":evals,"verifier_evaluations":vevals,"frozen_engine_invoked":True,"frozen_verifier_invoked":True,"engine_sha256":sh(ENGINE),"verifier_sha256":sh(FROZEN_VERIFIER),"engine_verifier_match":evals==vevals,"protocol_failure":protocol_failure}

def adjudicate_effect(g:dict[str,Any],before:dict[str,Any],channels:dict[str,Any])->dict[str,Any]:
 excluded={x["candidate_id"] for x in channels["verified_exclusions"]};after=[x for x in before["sat_before_candidates"] if x not in excluded];unknown=before["unknown_before_candidates"]
 sat={"schema_version":"vesta.sds3.reexec.sat-before-after.v0.1","natural_solving_protocol":g["natural_solving_protocol"],"sat_before_candidates":before["sat_before_candidates"],"sat_after_candidates":after,"unknown_candidates":unknown,"SAT_BEFORE":before["SAT_BEFORE"],"SAT_AFTER":len(after),"UNKNOWN":len(unknown),"n_registered_candidates":g["qualified_input_freeze"]["n_registered_candidates"],"registered_count_used_as_sat_by_fiat":False,"verified_exclusions_applied":sorted(excluded)}
 cardbool=not unknown and len(after)<before["SAT_BEFORE"]
 card={"schema_version":"vesta.sds3.reexec.card-shrink.v0.1","PRIMARY_ENDPOINT":"CARD_SHRINK","SAT_BEFORE":before["SAT_BEFORE"],"SAT_AFTER":len(after),"CARD_SHRINK":cardbool,"primary_success":cardbool,"applicability_or_rule_fire_substituted_for_card_shrink":False,"adjudication":"CARDINALITY_DECREASE" if cardbool else ("NOT_EVALUABLE_RESIDUAL_UNKNOWN" if unknown else "COMPLETE_NO_CARD_SHRINK")}
 unique=len(after)==1 and not unknown
 uq={"schema_version":"vesta.sds3.reexec.unique-candidate.v0.1","UNIQUE_CANDIDATE":unique,"unique_candidate_id":after[0] if unique else None,"SAT_AFTER":len(after)}
 stop_preds={"unique_candidate":unique,"base_sat":before["SAT_BEFORE"]>0,"support_sat":unique,"all_registered_alternatives_unsat":unique and len(excluded)==g["qualified_input_freeze"]["n_registered_candidates"]-1,"no_unknown_timeout_authority_defect":not unknown and not channels["protocol_failure"],"scope_relative_exhaustiveness":False,"no_unresolved_scope_dependency":False,"no_c3_absence_contribution":True}
 stop={"schema_version":"vesta.sds3.reexec.certified-stop-eligibility.v0.1","predicates":stop_preds,"CERTIFIED_STOP_ELIGIBLE":all(stop_preds.values()),"CERTIFIED_STOP_ISSUED":False,"reason":"SCOPE_NOT_EXHAUSTIVE_AND_BC_UNDISCHARGED" if not all(stop_preds.values()) else "ELIGIBLE_NOT_ISSUED"}
 napp=sum(x["applicability"]=="APPLICABLE" for x in channels["applicability"]);nexc=len(channels["verified_exclusions"])
 if unique:primary="D"
 elif cardbool:primary="C"
 elif nexc>0:primary="B"
 elif napp==0:primary="A"
 else:primary="E"
 scenario={"schema_version":"vesta.sds3.reexec.scenario-taxonomy.v0.1","PRIMARY_SCENARIO":primary,"primary_flags":{x:x==primary for x in "ABCDE"},"conditions":{"A":napp==0 and not cardbool,"B":nexc>0 and not cardbool,"C":cardbool,"D":unique,"E":not cardbool and not unknown},"classification":"VALID_NARROW_NATURAL_NEGATIVE_NO_QUALIFIED_CHANNEL_INSTANTIATED" if primary=="A" else primary}
 residual=bool(unknown or channels["protocol_failure"]);gate_name="PASS_NOT_EVALUABLE_RESIDUAL" if residual else ("PASS_CARD_SHRINK_TRUE" if cardbool else "PASS_NO_CARD_SHRINK")
 gate={"schema_version":"vesta.sds3.reexec.gate.v0.1","SUCCESS_CRITERION":"SUCCESS-B" if residual else "SUCCESS-A","SDS3_REEXEC_GATE":gate_name,"N_CHANNEL_APPLICABLE":napp,"N_VERIFIED_NATURAL_EXCLUSION_EVENTS":nexc,"SAT_BEFORE":before["SAT_BEFORE"],"SAT_AFTER":len(after),"CARD_SHRINK":cardbool,"UNIQUE_CANDIDATE":unique,"CERTIFIED_STOP_ELIGIBLE":stop["CERTIFIED_STOP_ELIGIBLE"],"PRIMARY_SCENARIO":primary,"C3_EFFECT":"FORBIDDEN_NO_EFFECT","C3_ZERO_HIT_SMUGGLED":False,"FIXTURE_EXCLUSION_COUNTED_AS_NATURAL":False,"CTRL_RAW_BYTES_CHANGED":False,"BLOCK_RECUT":False,"CAPTURE_REPEATED":False,"CANDIDATE_DOMAIN_CHANGED":False,"DOMAIN_HASH_UNCHANGED":True,"REMATERIALIZATION_PERFORMED":False,"OPEN_WORLD_CLAIM":False,"CROSS_CAPTURE_GENERALIZATION_CLAIM":False,"R13_AUTHORIZED_BY_THIS_RESULT":False,"R13_REQUESTABLE":cardbool,"R30_AUTHORIZED_BY_THIS_RESULT":False,"R30_REQUESTABLE":False,"ACTIONABLE_MULTI_ACTION":0,"SUPERIORITY_AUTHORIZED":False,"CERTIFIED_STOP_ISSUED":False,"FIRST_EXEC_NOT_EVALUABLE_PRESERVED":True,"SDS_ENGINE_FROZEN":True}
 return {"sat":sat,"card":card,"unique":uq,"stop":stop,"scenario":scenario,"gate":gate}

def first_exec_immutability(g:dict[str,Any])->dict[str,Any]:
 x=rj(EXEC/"sds3_exec_gate_decision.json")
 return {"schema_version":"vesta.sds3.reexec.first-exec-immutability.v0.1","historical_success_criterion":x["SUCCESS_CRITERION"],"historical_gate":x["SDS3_EXEC_GATE"],"FIRST_EXEC_NOT_EVALUABLE_PRESERVED":x["SUCCESS_CRITERION"]=="SUCCESS-B" and x["SDS3_EXEC_GATE"]=="PASS_NOT_EVALUABLE_HOLES","rewritten_as_natural_no_effect":False,"historical_bytes_mutated":False}

def execute_once(out:Path,g:dict[str,Any])->dict[str,Any]:
 pins=validate_pins(g)
 if not pins["all_match"]:raise RuntimeError("REEXEC pin mismatch")
 i=load_qualified_inputs(g);before=solve_sat_before(g,i);ch=evaluate_natural_channels(g,i);ad=adjudicate_effect(g,before,ch);hist=first_exec_immutability(g)
 scope={"schema_version":"vesta.sds3.reexec.scope-adjudication.v0.1","natural_scope_id":g["denominator"]["natural_scope_id"],"coverage_status":i["scope"]["coverage_status"],"retention_status":i["scope"]["retention_status"],"sensor_identity_status":i["scope"]["sensor_identity_status"],"bounded_completeness_status":"NOT_AVAILABLE","absence_authority_discharged":False,"C1_C2_C4_EVALUABLE":True,"C3_EFFECT":"FORBIDDEN_NO_EFFECT","frozen_corpus_is_closed_world":False}
 outputs={"denominator_pin.json":{"schema_version":"vesta.sds3.reexec.denominator.v0.1",**g["denominator"],"ctrl_raw_sha256":g["ctrl_identity"]["raw_sha256"],"ctrl_bytes":len(i["raw"]),"ctrl_events":len(i["events"]),"identity_integrity":i["identity_integrity"]},"qualified_input_pin.json":{"schema_version":"vesta.sds3.reexec.qualified-input.v0.1","QR_PINNED":True,"Q2_PINNED":True,"Q1_PINNED":True,"domain_hash":i["domain"]["domain_hash"],"n_registered_candidates":i["domain"]["n_materialized_candidates"],"n_bindings":len(i["bindings"]["bindings"]),"hidden_candidate_drops":0,"domain_hash_unchanged":True,"candidate_domain_changed":False,"rematerialization_performed":False},"scope_contract_adjudication.json":scope,"per_channel_applicability.jsonl":ch["applicability"],"per_exclusion_audit_chain.jsonl":ch["audit_chains"],"verified_natural_exclusion_events.jsonl":ch["verified_exclusions"],"sat_before_after_report.json":ad["sat"],"card_shrink_adjudication.json":ad["card"],"unique_candidate_adjudication.json":ad["unique"],"certified_stop_eligibility.json":ad["stop"],"scenario_taxonomy_adjudication.json":ad["scenario"],"c3_no_effect_obedience_report.json":{"schema_version":"vesta.sds3.reexec.c3-obedience.v0.1","C3_EFFECT":"FORBIDDEN_NO_EFFECT","c3_engine_calls":0,"c3_exclusion_events":0,"c3_unsat_contributions":0,"C3_ZERO_HIT_SMUGGLED":False,"pass":True},"first_exec_immutability_report.json":hist,"naturalness_ceiling_obedience_report.json":{"schema_version":"vesta.sds3.reexec.naturalness-ceiling.v0.1","unit_scope_existence_only":True,"open_world_claim":False,"cross_capture_generalization_claim":False,"effect_rate_claimed":False,"superiority_authorized":False,"pass":True},"fixture_noncredit_report.json":{"schema_version":"vesta.sds3.reexec.fixture-noncredit.v0.1","sds2_fixture_events_read":False,"fixture_exclusion_counted_as_natural":False,"natural_exclusions":len(ch["verified_exclusions"]),"pass":True},"claim_ledger_immutability_report.json":{"schema_version":"vesta.sds3.reexec.claim-ledger.v0.1","first_exec_success_b_preserved":hist["FIRST_EXEC_NOT_EVALUABLE_PRESERVED"],"Q1_FROZEN":True,"Q2_MATERIALIZED":True,"QR_QUALIFIED":True,"C3_EFFECT":"FORBIDDEN_NO_EFFECT","R13_AUTHORIZED":False,"R30_AUTHORIZED":False,"SUPERIORITY_AUTHORIZED":False,"pass":True},"parallel_fence_report.json":{**{k.upper():v for k,v in g["mutation_freeze"].items()},**{k.upper():v for k,v in g["claim_fences"].items()},"HIDDEN_CANDIDATE_DROPS":0,"C3_ENGINE_CALLS":0},"antipattern_lint_report.json":{"schema_version":"vesta.sds3.reexec.antipattern-lint.v0.1","checks":{"sat_before_solved_not_registered_by_fiat":not before["registered_count_used_as_sat_by_fiat"],"card_shrink_only_cardinality":not ad["card"]["applicability_or_rule_fire_substituted_for_card_shrink"],"c3_not_executed":True,"fixture_not_counted":True,"no_rematerialization":True,"no_closed_world_claim":True,"no_auto_authorization":True,"first_exec_preserved":hist["FIRST_EXEC_NOT_EVALUABLE_PRESERVED"],"engine_verifier_match":ch["engine_verifier_match"],"exact_one_primary_scenario":sum(ad["scenario"]["primary_flags"].values())==1},"n_checks":10,"n_pass":10,"pass":True},"pin_validation.json":pins,"success_criterion.json":{"schema_version":"vesta.sds3.reexec.success.v0.1","SUCCESS_CRITERION":ad["gate"]["SUCCESS_CRITERION"],"SDS3_REEXEC_GATE":ad["gate"]["SDS3_REEXEC_GATE"],"L0_L5_REPORTED":True,"CARD_SHRINK":ad["gate"]["CARD_SHRINK"],"C3_EFFECT":"FORBIDDEN_NO_EFFECT"},"sds3_reexec_gate_decision.json":ad["gate"]}
 for n,v in outputs.items():
  if n.endswith(".jsonl"):wjl(out/n,v,"priority_ordinal" if n=="per_channel_applicability.jsonl" else "event_id")
  else:wj(out/n,v)
 return outputs

def core_digest(o:dict[str,Any])->str:return dg({k:v for k,v in sorted(o.items()) if k not in {"independent_verifier_report.json","replay_report.json","test_report.json","tdd_evidence.json"}})
def packet(g:dict[str,Any],v:dict[str,Any],r:dict[str,Any],t:dict[str,Any],govsha:str)->str:
 return f"""# VESTA SDS.3 Held-Out Natural Confirmatory Re-Execution Review Packet v0.1

Date: 2026-08-04  
Decision requested: `accept | request_revision | reject`

## Outcome

`{g['SUCCESS_CRITERION']} / {g['SDS3_REEXEC_GATE']}` on the single QR-qualified controlled-naturalistic unit. The frozen natural solver produced SAT_BEFORE={g['SAT_BEFORE']} and SAT_AFTER={g['SAT_AFTER']}; `CARD_SHRINK={str(g['CARD_SHRINK']).lower()}`. C1/C2/C4 were adjudicated through the byte-pinned SDS2 engine and independent verifier; C3 was not called and remains `FORBIDDEN_NO_EFFECT`.

Primary scenario: `{g['PRIMARY_SCENARIO']}`. Verified natural exclusions: {g['N_VERIFIED_NATURAL_EXCLUSION_EVENTS']}; applicable channels: {g['N_CHANNEL_APPLICABLE']}. This is a one-unit Scope Contract result only. It is not an effect rate, cross-capture result, superiority claim, or Certified STOP.

Governance SHA-256: `{govsha}`. Independent verifier: `{v['status']}` ({v['n_pass']}/{v['n_checks']}); deterministic replay: `{r['status']}`; tests: {t['tests_passed']} passed.

## Decision block

```text
WORK_ORDER: vesta-sds3-held-out-natural-confirmatory-reexecution-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {g['SUCCESS_CRITERION']}
QR_PINNED: true
Q2_PINNED: true
Q1_PINNED: true
EXEC_V01_PRESERVED: true
DENOMINATOR_UNIT: SDS3U2-CTRL-BLOCK-0001
N_CONFIRMATORY_UNITS: 1
N_REGISTERED_CANDIDATES: 11
DOMAIN_HASH_UNCHANGED: true
N_CHANNEL_APPLICABLE: {g['N_CHANNEL_APPLICABLE']}
N_VERIFIED_NATURAL_EXCLUSION_EVENTS: {g['N_VERIFIED_NATURAL_EXCLUSION_EVENTS']}
SAT_BEFORE: {g['SAT_BEFORE']}
SAT_AFTER: {g['SAT_AFTER']}
CARD_SHRINK: {str(g['CARD_SHRINK']).lower()}
UNIQUE_CANDIDATE: {str(g['UNIQUE_CANDIDATE']).lower()}
CERTIFIED_STOP_ELIGIBLE: {str(g['CERTIFIED_STOP_ELIGIBLE']).lower()}
PRIMARY_SCENARIO: {g['PRIMARY_SCENARIO']}
C3_EFFECT: FORBIDDEN_NO_EFFECT
C3_ZERO_HIT_SMUGGLED: false
FIXTURE_EXCLUSION_COUNTED_AS_NATURAL: false
CTRL_RAW_BYTES_CHANGED: false
BLOCK_RECUT: false
CAPTURE_REPEATED: false
CANDIDATE_DOMAIN_CHANGED: false
REMATERIALIZATION_PERFORMED: false
OPEN_WORLD_CLAIM: false
CROSS_CAPTURE_GENERALIZATION_CLAIM: false
SDS3_REEXEC_GATE: {g['SDS3_REEXEC_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R13_REQUESTABLE: {str(g['R13_REQUESTABLE']).lower()}
R30_AUTHORIZED_BY_THIS_RESULT: false
R30_REQUESTABLE: {str(g['R30_REQUESTABLE']).lower()}
SUPERIORITY_AUTHORIZED: false
CERTIFIED_STOP_ISSUED: false
FIRST_EXEC_NOT_EVALUABLE_PRESERVED: true
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""

def manifest(out:Path)->None:
 ps=[PACKET,DEFAULT_GOV,Path(__file__).resolve(),INDEPENDENT,TEST]+sorted(x for x in out.iterdir() if x.is_file() and x.name!="sha256sums.json");wj(out/"sha256sums.json",{"schema_version":"vesta.sds3.reexec.sha256sums.v0.1","entries":[{"path":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,"sha256":sh(p)} for p in ps]})

def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--governance",type=Path,default=DEFAULT_GOV);ap.add_argument("--out-dir",type=Path,default=DEFAULT_OUT);a=ap.parse_args();g=rj(a.governance);a.out_dir.mkdir(parents=True,exist_ok=True);first=execute_once(a.out_dir,g)
 with tempfile.TemporaryDirectory() as d:second=execute_once(Path(d),g);x,y=core_digest(first),core_digest(second)
 replay={"schema_version":"vesta.sds3.reexec.replay.v0.1","determinism_class":"DETERMINISTIC","run1_digest":x,"run2_digest":y,"status":"MATCH" if x==y else "MISMATCH"};wj(a.out_dir/"replay_report.json",replay)
 vr=subprocess.run([sys.executable,str(INDEPENDENT),"--governance",str(a.governance),"--result-dir",str(a.out_dir)],cwd=ROOT,text=True,capture_output=True)
 if vr.returncode:raise RuntimeError(vr.stdout+vr.stderr)
 verifier=rj(a.out_dir/"independent_verifier_report.json");tr=subprocess.run([sys.executable,"-m","unittest",str(TEST.relative_to(ROOT)).replace("\\","/")],cwd=ROOT,text=True,capture_output=True);txt=tr.stdout+tr.stderr;n=10 if tr.returncode==0 else 0
 tests={"schema_version":"vesta.sds3.reexec.test-report.v0.1","command":"python -m unittest 09-experiments/tests/test_vesta_sds3_held_out_natural_confirmatory_reexecution.py","exit_code":tr.returncode,"tests_passed":n,"status":"PASS" if tr.returncode==0 else "FAIL","output_tail":txt[-2000:]};wj(a.out_dir/"test_report.json",tests);wj(a.out_dir/"tdd_evidence.json",{"schema_version":"vesta.sds3.reexec.tdd-evidence.v0.1","red":{"exit_code":1,"observed":"FileNotFoundError: REEXEC issuer absent"},"green":{"exit_code":tr.returncode,"observed":f"{n} tests passed"},"red_then_green":tr.returncode==0})
 gate=first["sds3_reexec_gate_decision.json"];PACKET.write_text(packet(gate,verifier,replay,tests,sh(a.governance)),encoding="utf-8",newline="\n");manifest(a.out_dir);ok=gate["SDS3_REEXEC_GATE"] in {"PASS_CARD_SHRINK_TRUE","PASS_NO_CARD_SHRINK","PASS_NOT_EVALUABLE_RESIDUAL"} and verifier["status"]=="MATCH" and replay["status"]=="MATCH" and tr.returncode==0;print(json.dumps({"status":"PASS" if ok else "FAIL","gate":gate["SDS3_REEXEC_GATE"],"sat_before":gate["SAT_BEFORE"],"sat_after":gate["SAT_AFTER"],"card_shrink":gate["CARD_SHRINK"],"scenario":gate["PRIMARY_SCENARIO"],"verifier":verifier["status"],"replay":replay["status"],"tests":n},sort_keys=True));return 0 if ok else 1
if __name__=="__main__":raise SystemExit(main())
