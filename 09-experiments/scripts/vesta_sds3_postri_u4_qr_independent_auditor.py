#!/usr/bin/env python3
"""Independent auditor for POSTRI-QR; imports no QR reviewer, CIM executable, or SDS code."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[2]
GOV=ROOT/"09-experiments/governance/gate2-vesta-sds3-postri-u4-qualification-review-v0.1.json"
CIM=ROOT/"09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1"
RI2=ROOT/"09-experiments/results/VESTA_SDS3_RI2_NATURAL_RULE_INSTANCE_COMPILER_v0.1"
REVIEWER=ROOT/"09-experiments/scripts/vesta_sds3_postri_u4_qualification_review.py"

def cbytes(v:Any)->bytes:return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",", ":")).encode("utf-8")
def sobj(v:Any)->str:return hashlib.sha256(cbytes(v)).hexdigest()
def fhash(p:Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as s:
        for b in iter(lambda:s.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def load(p:Path)->Any:return json.loads(p.read_text(encoding="utf-8"))
def rows(p:Path)->list[dict[str,Any]]:return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
def put(p:Path,v:Any)->None:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(cbytes(v)+b"\n")
def imports(p:Path)->list[str]:
    names=[]
    for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
        if isinstance(n,ast.Import):names.extend(a.name for a in n.names)
        elif isinstance(n,ast.ImportFrom) and n.module:names.append(n.module)
    return names
def domain_hash(d:dict[str,Any])->str|None:
    values=[{k:v for k,v in x.items() if k!="domain_hash"} for x in d["candidates"]]
    return sobj(values) if values else None
def valid_instance(r:dict[str,Any])->bool:
    pre={k:r[k] for k in ("channel_id","natural_scope_id","binding_hash","candidate_obligation_refs","observation_vocabulary_binding","authority_source_schema","result_class","confirmatory_claim")}
    return r["instance_id"]=="ri2-"+sobj(pre)[:24] and r["instance_hash"]==sobj({k:v for k,v in r.items() if k!="instance_hash"})

def audit(out:Path)->dict[str,Any]:
    gov=load(GOV); domain=load(CIM/"natural_candidate_domain.json"); generation=load(CIM/"candidate_generation_record.json")
    scope=load(CIM/"natural_scope_contract.json"); bindings=load(CIM/"natural_rule_bindings.json")
    instances=rows(CIM/"natural_rule_instances.jsonl"); manifest=load(CIM/"instance_manifest.json")
    mhash=load(CIM/"instance_manifest_hash.json"); hidden=load(CIM/"hidden_drop_census.json"); c3=load(CIM/"c3_instance_census.json")
    diag=load(RI2/"instance_manifest.json"); gate=load(out/"sds3_postri_qr_gate_decision.json")
    candidate=load(out/"candidate_domain_qualification_report.json"); ir=load(out/"rule_instance_qualification_report.json")
    sb=load(out/"scope_and_binding_qualification_report.json"); noncontam=load(out/"diagnostic_noncontamination_report.json")
    lineage=load(out/"denominator_lineage_immutability_report.json"); fences=load(out/"parallel_fence_report.json")
    ceiling=load(out/"naturalness_ceiling_report.json"); adapter=load(out/"frozen_ri2_verifier_adapter_report.json")
    pin_matches=[fhash(ROOT/p["path"])==p["sha256"] for p in gov["entry_pins"]]
    census=dict(sorted(Counter(x["channel_id"] for x in instances).items()));census.setdefault("C3",0)
    order=sorted(domain["candidates"],key=lambda x:(x["canonical_semantic_signature"],cbytes(x["candidate_source_pointers"]),x["candidate_id"]))
    overlap=set(manifest["ordered_instance_ids"])&set(diag["ordered_instance_ids"])
    auditor_imports=imports(Path(__file__).resolve())
    reviewer_imports=imports(REVIEWER)
    forbidden=("postri_u4_qualification_review","postri_u4_candidate_and_rule_instance_materialization","vesta_sds2")
    checks={
      "entry_pins_32_match":len(pin_matches)==32 and all(pin_matches),
      "domain_hash_independent":domain_hash(domain)==domain["domain_hash"]==gov["expected_domain_hash"],
      "candidate_count_11":len(domain["candidates"])==domain["n_materialized_candidates"]==11,
      "candidate_order":domain["candidates"]==order,
      "candidate_protocol":domain["protocol_id"]=="VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1",
      "candidate_outcome_blind":generation["all_generated_candidates_registered"] and generation["hidden_candidate_drops"]==0 and not generation["post_generation_outcome_filter_used"] and generation["forbidden_inputs_read"]==[],
      "scope_states":scope["evidence_states"]=={"bounded_completeness":"NOT_AVAILABLE","coverage":"PASS","retention":"PASS","sensor_identity":"PASS"},
      "absence_not_discharged":not scope["absence_authority_discharged"] and scope["c3_absence_credit"]=="FORBIDDEN_NO_EFFECT",
      "bindings_fixed":len(bindings["bindings"])==4 and [x["channel"] for x in bindings["bindings"]]==["C2","C1","C4","C3"],
      "bindings_uninspected":all(x["CHANNEL_APPLICABILITY_NOT_INSPECTED"] and x["RULE_NOT_FIRED"] for x in bindings["bindings"]),
      "instance_count_census":len(instances)==33 and census=={"C1":11,"C2":11,"C3":0,"C4":11},
      "instance_ids_hashes":all(valid_instance(x) for x in instances),
      "instance_order":instances==sorted(instances,key=lambda x:x["determinism_key"]),
      "instance_class":all(x["result_class"]=="POST_RI_CONFIRMATORY_INPUT_MATERIALIZATION" and not x["confirmatory_claim"] for x in instances),
      "instances_uninspected":all(x["APPLICABILITY_NOT_INSPECTED"] and x["RULE_NOT_FIRED"] for x in instances),
      "manifest_file_hash":fhash(CIM/"instance_manifest.json")==gov["expected_instance_manifest_sha256"]==mhash["sha256"],
      "manifest_content":manifest["ordered_instance_ids"]==[x["instance_id"] for x in instances] and manifest["ordered_instance_hashes"]==[x["instance_hash"] for x in instances],
      "hidden_drops_zero":hidden["HIDDEN_INSTANCE_DROPS"]==0,
      "c3_zero":c3["N_C3_INSTANCES"]==0,
      "diagnostic_domains_distinct":diag["domain_hash"]==gov["diagnostic_domain_hash"] and diag["domain_hash"]!=domain["domain_hash"],
      "diagnostic_overlap_zero":not overlap and not noncontam["DIAGNOSTIC_RI2_MIXIN"],
      "candidate_report_truthful":candidate["pass"] and candidate["DOMAIN_HASH_RECOMPUTE_MATCH"],
      "scope_report_truthful":sb["pass"] and not sb["ABSENCE_AUTHORITY_DISCHARGED"],
      "instance_report_truthful":ir["pass"] and ir["N_INSTANCES_QUALIFIED"]==33,
      "frozen_verifier_adapter":adapter["status"]=="MATCH" and adapter["ri2_verifier_unchanged"] and not adapter["outputs_written_or_rematerialized"],
      "lineage_pass":lineage["pass"] and not lineage["U3_RAW_REUSED"] and not lineage["HISTORICAL_CTRL_PROMOTED"],
      "all_fences_false_zero":all(v is False or v==0 for k,v in fences.items() if k!="schema_version"),
      "ceiling_closed":ceiling["pass"] and not ceiling["CARD_SHRINK_CLAIMED"],
      "gate_owner_request_only":gate["SDS3_POSTRI_QR_GATE"]=="PASS_READY_FOR_EXEC_OWNER_AUTH" and gate["EXEC_AUTHORIZATION_REQUESTED"] and not gate["EXEC_AUTHORIZED_BY_THIS_RESULT"],
      "no_rematerialization":not gate["REMATERIALIZATION_PERFORMED"],
      "no_sds_effect":not gate["SDS_ENGINE_RUN"] and not gate["CHANNEL_APPLICABILITY_INSPECTED"] and not gate["SAT_SETS_RESCORED"] and not gate["CARD_SHRINK_SCORED"] and gate["NATURAL_EXCLUSION_EVENTS"]==0,
      "auditor_import_independent":not any(x in n for n in auditor_imports for x in forbidden),
      "reviewer_no_cim_or_sds_import":not any(x in n for n in reviewer_imports for x in ("postri_u4_candidate_and_rule_instance_materialization","vesta_sds2")),
    }
    failures=[k for k,v in checks.items() if not v]
    return {"schema_version":"vesta.sds3.postri-qr.independent-auditor.v0.1","status":"MATCH" if not failures else "MISMATCH","n_checks":len(checks),"n_pass":sum(checks.values()),"checks":checks,"failures":failures,"reviewer_module_imported":False,"cim_executable_module_imported":False,"sds_module_imported":False}

def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--result-root",type=Path,required=True);p.add_argument("--output",type=Path);a=p.parse_args();r=audit(a.result_root)
    if a.output:put(a.output,r)
    print(json.dumps(r,sort_keys=True));return 0 if r["status"]=="MATCH" else 1
if __name__=="__main__":raise SystemExit(main())
