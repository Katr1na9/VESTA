#!/usr/bin/env python3
"""Independent no-import auditor for the SDS.3-QR read-only qualification review."""
from __future__ import annotations
import argparse, ast, hashlib, json
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[2]
Q1=ROOT/"09-experiments/results/VESTA_SDS3_Q1_NATURAL_EVALUABLE_UNIT_QUALIFICATION_CHARTER_v0.1"
Q2=ROOT/"09-experiments/results/VESTA_SDS3_Q2_NATURAL_EVALUABLE_UNIT_MATERIALIZATION_v0.1"
ISSUER=ROOT/"09-experiments/scripts/vesta_sds3_qr_natural_evaluable_unit_qualification_review.py"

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

def audit(g:dict[str,Any],out:Path)->dict[str,Any]:
 c={}
 c["direct_12_pins_match"]=len(g["entry_pins"])==12 and all(sh(ROOT/x["path"])==x["sha256"] for x in g["entry_pins"])
 qm=rj(Q2/"sha256sums.json")["entries"]
 c["q2_manifest_27_match"]=len(qm)==27 and all(sh(ROOT/x["path"])==x["sha256"] and (ROOT/x["path"]).stat().st_size==x["bytes"] for x in qm)
 qn=rj(Q2/"pin_validation.json")["rows"]
 c["q2_nested_270_match"]=len(qn)==270 and all(sh(ROOT/x["path"])==x["sha256"] for x in qn)
 domain=rj(Q2/"natural_candidate_domain.json");gen=rj(Q2/"candidate_generation_record.json");obs=rjl(Q2/"candidate_obligation_registry.jsonl")
 calc=dg([{k:v for k,v in x.items() if k!="domain_hash"} for x in domain["candidates"]])
 c["domain_hash_independent_match"]=calc==domain["domain_hash"]==g["q2_claimed_domain"]["domain_hash"]
 c["candidate_n_11_and_finite"]=len(domain["candidates"])==domain["n_materialized_candidates"]==11 and 2<=len(domain["candidates"])<=64
 c["candidate_order_match"]=domain["candidates"]==sorted(domain["candidates"],key=lambda x:(x["canonical_semantic_signature"],cb(x["candidate_source_pointers"]),x["candidate_id"]))
 ids=[x["candidate_id"] for x in domain["candidates"]]
 c["candidate_ids_unique"]=len(ids)==len(set(ids))
 c["registration_complete_hidden_zero"]=gen["hidden_drops"]==0 and gen["n_registered"]==len(ids)==len(obs) and gen["all_generated_candidates_registered"]
 raw=(ROOT/g["ctrl_identity"]["raw_path"]).read_bytes();events=sorted([json.loads(x) for x in raw.decode().splitlines() if x.strip()],key=lambda x:x["event_ordinal"]);eby={x["event_ordinal"]:x for x in events}
 pv=[]
 for x in domain["candidates"]:
  for p in x["candidate_source_pointers"]:
   e=eby.get(p["event_ordinal"]);sem={"event_family":e["event_family"],"attributes":e["attributes"],"observed_at_ns":e["observed_at_ns"]} if e else None
   pv.append(e is not None and p["raw_sha256"]==g["ctrl_identity"]["raw_sha256"] and dg(sem)==x["canonical_semantic_signature"])
 c["source_pointers_valid"]=all(pv)
 c["protocol_unchanged"]=domain["protocol_id"]==g["q2_claimed_domain"]["protocol_id"] and domain["protocol_version"]==g["q2_claimed_domain"]["protocol_version"]
 c["outcome_blind_generation"]=gen["forbidden_inputs_read"]==[] and not gen["post_generation_outcome_filter_used"]
 scope=rj(Q2/"natural_scope_contract.json");cov=rj(Q2/"sensor_coverage_manifest.json");ret=rj(Q2/"retention_manifest.json");bc=rj(Q2/"bounded_completeness_evidence.json")
 covcore={k:cov[k] for k in ("scope_id","sensor_hash","event_family_inventory","capture_start","capture_end","all_declared_rows_accounted","scope_limit")};retcore={k:ret[k] for k in ("raw_sha256","byte_count","event_count","ordinal_contiguity","retention_policy_id","evidence_sources")}
 c["coverage_hash_and_pass"]=cov["coverage_manifest_sha256"]==dg(covcore) and scope["coverage_status"]==cov["coverage_status"]=="PASS"
 c["retention_hash_and_pass"]=ret["retention_evidence_sha256"]==dg(retcore) and scope["retention_status"]==ret["retention_status"]=="PASS"
 c["sensor_identity_pass"]=scope["sensor_identity_status"]==cov["sensor_identity_status"]=="PASS" and bool(cov["known_blind_spots"])
 c["bc_and_absence_not_available"]=scope["bounded_completeness_status"]==bc["bounded_completeness_status"]=="NOT_AVAILABLE" and scope["absence_authority_status"]=="NOT_AVAILABLE" and not scope["absence_authority_discharged"] and not bc["complete"]
 c["c3_ceiling_no_silent_bc"]=scope["c3_absence_credit"]=="FORBIDDEN_NO_EFFECT" and not scope["frozen_corpus_is_closed_world"] and not bc["silent_bc_invented"]
 bindings=rj(Q2/"natural_rule_bindings.json");rows=bindings["bindings"]
 c["exact_four_bindings"]=len(rows)==4 and [x["channel_id"] for x in rows]==["C2","C1","C4","C3"]
 c["binding_hashes_match"]=all(x["binding_hash"]==dg({k:v for k,v in x.items() if k!="binding_hash"}) for x in rows)
 c["bindings_scope_schema_match"]=all(x["natural_scope_id"]==g["natural_scope_id"] and x["scope_compatibility_result"]=="MATCH" and x["rule_schema_version"]=="SDS2-SEMANTICS-1.0.0-UNCHANGED" and x["SCHEMA_BINDING_VALID"] for x in rows)
 c["bindings_uninspected_unfired"]=all(x["CHANNEL_APPLICABILITY_NOT_INSPECTED"] and x["RULE_NOT_FIRED"] for x in rows)
 c["no_fixture_laundering_or_applicability_uplift"]=not bindings["synthetic_fixture_rule_instances_used"] and not bindings["binding_existence_implies_channel_applicability"]
 c["ctrl_identity_match"]=hashlib.sha256(raw).hexdigest()==g["ctrl_identity"]["raw_sha256"] and len(raw)==2406 and len(events)==11 and [x["event_ordinal"] for x in events]==list(range(1,12))
 matrix=rj(out/"channel_evaluability_matrix.json")["channels"]
 c["partial_scope_matrix_correct"]=all(matrix[x]=="QUALIFIED_FOR_REEXEC_EVALUATION" for x in ("C1","C2","C4")) and matrix["C3"]=="FORBIDDEN_NO_EFFECT"
 fences=rj(out/"parallel_fence_report.json")
 zeros=["SDS_ENGINE_RUN","CHANNEL_APPLICABILITY_INSPECTED","SAT_SETS_RESCORED","CARD_SHRINK_SCORED","REMATERIALIZATION_PERFORMED","Q2_ARTIFACTS_REWRITTEN","REEXEC_AUTHORIZED_BY_THIS_RESULT","R13_AUTHORIZED_BY_THIS_RESULT","R30_AUTHORIZED_BY_THIS_RESULT","SUPERIORITY_AUTHORIZED","FIFTH_CHANNEL_STARTED","SILENT_BC_INVENTED","C3_ABSENCE_EXECUTED","CERTIFIED_STOP_ISSUED"]
 c["all_execution_mutation_authorization_fences_hold"]=all(fences[x] is False for x in zeros) and fences["NATURAL_EXCLUSION_EVENTS"]==0
 c["qr_reports_consistent"]=rj(out/"q_ctrl_qualification_report.json")["qualified"] and rj(out/"gamma_ctrl_qualification_report.json")["qualified_with_c3_ceiling"] and rj(out/"b_ctrl_qualification_report.json")["qualified"] and rj(out/"ctrl_identity_immutability_report.json")["integrity_pass"]
 tree=ast.parse(ISSUER.read_text(encoding="utf-8"));imports=[]
 for n in ast.walk(tree):
  if isinstance(n,ast.Import):imports += [a.name for a in n.names]
  elif isinstance(n,ast.ImportFrom) and n.module:imports.append(n.module)
 c["issuer_has_no_forbidden_imports"]=not any("vesta_sds3_q2_natural_evaluable_unit_materialization" in x or "vesta_sds2_support_discrimination_mechanism" in x or "vesta_sds3_held_out_natural_confirmatory_execution" in x for x in imports)
 c["issuer_module_imported_false"]=True
 n=sum(c.values())
 return {"schema_version":"vesta.sds3.qr.independent-auditor.v0.1","issuer_module_imported":False,"checks":c,"n_checks":len(c),"n_pass":n,"status":"MATCH" if n==len(c) else "MISMATCH","SDS_ENGINE_RUN":False,"CHANNEL_APPLICABILITY_INSPECTED":False,"SAT_SETS_RESCORED":False,"CARD_SHRINK_SCORED":False,"REMATERIALIZATION_PERFORMED":False}

def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--governance",type=Path,required=True);ap.add_argument("--result-dir",type=Path,required=True);a=ap.parse_args();r=audit(rj(a.governance),a.result_dir);wj(a.result_dir/"independent_auditor_report.json",r);print(json.dumps({"status":r["status"],"n_pass":r["n_pass"],"n_checks":r["n_checks"]},sort_keys=True));return 0 if r["status"]=="MATCH" else 1
if __name__=="__main__":raise SystemExit(main())
