from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"
FIX=ROOT/"09-experiments/fixtures/VESTA_PIDS_HT1_SEMANTICS_v0.1"
PASS_GATE="PASS_ATTACK_TRACE_COMPETITION_SEMANTICS_FROZEN_READY_FOR_HT2_REQUEST"

def read(path:Path)->Any: return json.loads(path.read_text(encoding="utf-8"))
def digest(path:Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()
def stable(value:Any)->str: return hashlib.sha256((json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()).hexdigest()

def independent_relation(a:dict[str,Any],b:dict[str,Any],slot:dict[str,Any])->str:
    if a.get("status")=="INVALID" or b.get("status")=="INVALID" or a.get("completeness_status")=="INVALID" or b.get("completeness_status")=="INVALID": return "INVALID_RELATION_INPUT"
    if a.get("status")=="OUT_OF_SCOPE" or b.get("status")=="OUT_OF_SCOPE": return "OUT_OF_SCOPE_RELATION"
    if a.get("canonical_slot_key")!=b.get("canonical_slot_key"): return "INDEPENDENT_DIFFERENT_SLOT"
    if a.get("completeness_status")=="COMPLETE" and b.get("completeness_status")=="COMPLETE" and a.get("canonical_answer_signature")==b.get("canonical_answer_signature"): return "DUPLICATE_EQUIVALENT"
    if a.get("completeness_status")!="COMPLETE" or b.get("completeness_status")!="COMPLETE": return "UNRESOLVED_INCOMPLETE"
    if slot.get("answer_cardinality")=="UNKNOWN": return "UNRESOLVED_INCOMPLETE"
    if slot.get("answer_cardinality") in {"EXACTLY_ONE","AT_MOST_ONE"}:
        authority=slot.get("cardinality_basis") or {}
        if authority.get("authority_type") in {"FROZEN_SYSTEM_INVARIANT","FROZEN_EVENT_SEMANTICS","FROZEN_PROTOCOL_OR_SCHEMA_SEMANTICS","FROZEN_SCENARIO_CHARTER","FROZEN_BENCHMARK_QUESTION_DEFINITION"} and authority.get("result_blind") is True and authority.get("ground_truth_independent") is True: return "COMPETING_EXCLUSIVE"
        return "UNRESOLVED_INCOMPLETE"
    if slot.get("answer_cardinality")=="MULTI_ALLOWED": return "COMPATIBLE_COEXISTENT"
    return "UNRESOLVED_INCOMPLETE"

def independent_formation(hs:list[dict[str,Any]],slot:dict[str,Any])->str:
    if any(h.get("status")=="INVALID" or h.get("completeness_status")=="INVALID" for h in hs): return "NOT_FORMED_INVALID_INPUT"
    authority=slot.get("cardinality_basis") or {}
    auth_valid=authority.get("authority_type") in {"FROZEN_SYSTEM_INVARIANT","FROZEN_EVENT_SEMANTICS","FROZEN_PROTOCOL_OR_SCHEMA_SEMANTICS","FROZEN_SCENARIO_CHARTER","FROZEN_BENCHMARK_QUESTION_DEFINITION"} and authority.get("result_blind") is True and authority.get("ground_truth_independent") is True
    if slot.get("answer_cardinality")=="UNKNOWN" or (slot.get("answer_cardinality") in {"EXACTLY_ONE","AT_MOST_ONE"} and not auth_valid): return "NOT_FORMED_UNKNOWN_CARDINALITY"
    if slot.get("answer_cardinality")=="MULTI_ALLOWED": return "NOT_FORMED_MULTI_ALLOWED"
    if any(h.get("completeness_status")!="COMPLETE" for h in hs): return "NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES"
    if any(h.get("canonical_slot_key")!=slot.get("slot_key") for h in hs): return "NOT_FORMED_INVALID_INPUT"
    unique={h["canonical_answer_signature"]:h for h in hs}
    if len(unique)<2:return "NOT_FORMED_DUPLICATES_ONLY"
    members=list(unique.values()); rels=[independent_relation(members[i],members[j],slot) for i in range(len(members)) for j in range(i+1,len(members))]
    return "FORMED" if rels and all(r=="COMPETING_EXCLUSIVE" for r in rels) else "NOT_FORMED_INVALID_INPUT"

def verify()->dict[str,Any]:
    checks=[]
    def ck(ident:str,ok:bool,detail:str)->None: checks.append({"check_id":ident,"status":"PASS" if ok else "FAIL","detail":detail})
    pins=read(OUT/"entry_pin_validation.json")
    for row in pins["direct_pins"]:
        path=ROOT/row["path"]; ck("PIN-"+row["pin_id"],path.is_file() and digest(path)==row["expected_sha256"],row["path"])
    for name,row in pins["manifest_validation"].items(): ck("MANIFEST-"+name,row["match"] and not row["missing"] and not row["mismatch"],str(row["observed_entries"]))
    obj=read(OUT/"ht1_object_separation_rules.json"); ck("OBJECT-SEPARATION",len(obj["inequalities"])==9 and "SelectedSubgraph!=TraceHypothesis" in obj["inequalities"],"nine inequalities")
    q=read(OUT/"investigation_question_type_registry.json"); ck("QUESTION-REGISTRY",q["count"]==7 and all(x["default_cardinality"]=="NONE" for x in q["entries"]),"seven no-default types")
    slot=read(OUT/"investigation_slot_canonicalization_rules.json"); ck("SLOT-KEY",slot["deterministic"] is True and not set(slot["included_fields"])&{"model_score","ground_truth","evaluation_metric"},"GT/metric-free")
    auth=read(OUT/"slot_authority_source_policy.json"); ck("CARDINALITY-AUTHORITY",auth["ground_truth_allowed"] is False and auth["missing_or_ambiguous_result"]=="UNKNOWN","fail closed")
    hs=read(OUT/"trace_hypothesis_schema.json"); ck("HYPOTHESIS-SCHEMA",hs["ground_truth_fields_allowed"] is False and len(hs["required_fields"])>=20,"required fields")
    comp=read(OUT/"trace_hypothesis_completeness_charter.json"); ck("COMPLETENESS",comp["complete_requires_all_fields"] and comp["silent_defaults"] is False,"no defaults")
    vocab=read(OUT/"pairwise_hypothesis_relation_vocabulary.json"); prec=read(OUT/"pairwise_relation_precedence.json"); ck("RELATIONS",vocab["primary_relation_count"]==8 and vocab["exactly_one_primary_relation"] and len(prec["rules"])==10,"8 relations R0-R9")
    proto=read(OUT/"natural_competition_set_formation_protocol.json"); fail=read(OUT/"competition_set_fail_closed_policy.json"); ck("COMPETITION-PROTOCOL",len(proto["requirements"])==9 and all(value is False for value in fail.values()),"complete exclusive only")
    fixture_manifest=read(OUT/"synthetic_fixture_manifest.json"); ck("FIXTURE-MANIFEST",fixture_manifest["fixture_count"]==10 and fixture_manifest["file_count"]==20 and fixture_manifest["natural_data"] is False,"10 synthetic")
    fixture_pass=0
    for directory in sorted(p for p in FIX.iterdir() if p.is_dir()):
        fixture=read(directory/"fixture.json"); expected=read(directory/"expected.json"); a,b=fixture["hypotheses"]; relation=independent_relation(a,b,fixture["slot"]); formation=independent_formation(fixture["hypotheses"],fixture["slot"]); ok=relation==expected["expected_relation"] and formation==expected["expected_formation_status"] and fixture["natural_data"] is False and fixture["effect_evidence"] is False
        ck("FIXTURE-"+fixture["fixture_id"],ok,f"{relation}/{formation}"); fixture_pass+=int(ok)
    ck("FIXTURES-ALL",fixture_pass==10,str(fixture_pass))
    gt=read(OUT/"ground_truth_exclusion_report.json"); natural=read(OUT/"natural_data_absence_report.json"); impl=read(OUT/"implementation_absence_report.json"); nonclaim=read(OUT/"natural_effect_nonclaim_report.json")
    ck("GT-EXCLUSION",gt["ground_truth_content_read"] is False and gt["evaluator_output_on_semantic_surface"] is False,"no GT/evaluator")
    ck("NATURAL-ABSENCE",natural["N_CADETS_E3_RECORDS_READ_FOR_HT1"]==0 and natural["N_CADETS_E3_HYPOTHESES_GENERATED"]==0,"zero natural")
    ck("NO-IMPLEMENTATION",all(impl[k] is False for k in ["TRACK_N_NATIVE_EXECUTED","TRACK_F_IMPLEMENTED","VESTA_POLICY_IMPLEMENTED","HA1_ACTION_CATALOG_IMPLEMENTED","HM1_MECHANISM_IMPLEMENTED","FULL_NATIVE_PIPELINE_EXECUTED"]),"all absent")
    ck("NO-NATURAL-CLAIM",nonclaim["NATURAL_COMPETITION_CLAIMED"] is False and nonclaim["N_NATURAL_EFFECT_CLAIMS"]==0,"no claim")
    request=read(OUT/"downstream_requestability_policy.json"); fence=read(OUT/"downstream_authorization_fence.json"); ck("REQUESTABILITY",request["HT2_REQUESTABLE"] and request["HI4F_REQUESTABLE"] and not request["HA1_REQUESTABLE"] and not request["HM1_REQUESTABLE"] and not request["HB_REQUESTABLE"],"honest")
    ck("NO-AUTO-AUTH",all(value is False for value in fence.values()),"all false")
    replay=read(OUT/"replay_report.json"); freplay=read(OUT/"fixture_replay_report.json"); lint=read(OUT/"antipattern_lint_report.json"); decision=read(OUT/"vesta_pids_ht1_gate_decision.json")
    ck("REPLAY",replay["status"]=="MATCH" and replay["run1_digest"]==replay["run2_digest"],"charter")
    ck("FIXTURE-REPLAY",freplay["status"]=="MATCH" and freplay["run1_digest"]==freplay["run2_digest"],"fixtures")
    ck("LINT",lint["status"]=="PASS" and lint["failed"]==0 and len(lint["checks"])==16,"16")
    ck("GATE",decision["SUCCESS_CRITERION"]=="SUCCESS-A" and decision["VESTA_PIDS_HT1_GATE"]==PASS_GATE and decision["N_SYNTHETIC_FIXTURES_PASSED"]==10,"success A")
    failed=[x for x in checks if x["status"]!="PASS"]
    return {"schema_version":"vesta.pids.ht1.independent-verifier.v0.1","status":"MATCH" if not failed else "MISMATCH","issuer_module_imported":False,"native_runtime_module_imported":False,"ground_truth_content_read":False,"natural_dataset_record_read":False,"checks_total":len(checks),"checks_passed":len(checks)-len(failed),"checks_failed":len(failed),"checks":checks}

def main()->int:
    report=verify(); (OUT/"independent_verifier_report.json").write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8",newline="\n"); print(json.dumps({"status":report["status"],"checks":report["checks_total"],"failed":report["checks_failed"]},sort_keys=True)); return 0 if report["status"]=="MATCH" else 1

if __name__=="__main__": raise SystemExit(main())
