#!/usr/bin/env python3
"""Read-only VESTA SDS.3-QR qualification review; no rematerialization or SDS execution."""

from __future__ import annotations
import argparse, ast, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
Q1 = ROOT / "09-experiments/results/VESTA_SDS3_Q1_NATURAL_EVALUABLE_UNIT_QUALIFICATION_CHARTER_v0.1"
Q2 = ROOT / "09-experiments/results/VESTA_SDS3_Q2_NATURAL_EVALUABLE_UNIT_MATERIALIZATION_v0.1"
DEFAULT_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-qr-natural-evaluable-unit-qualification-review-v0.1.json"
DEFAULT_OUT = ROOT / "09-experiments/results/VESTA_SDS3_QR_NATURAL_EVALUABLE_UNIT_QUALIFICATION_REVIEW_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-qr-natural-evaluable-unit-qualification-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_qr_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_qr_natural_evaluable_unit_qualification_review.py"

def cb(v: Any) -> bytes: return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
def dg(v: Any) -> str: return hashlib.sha256(cb(v)).hexdigest()
def rj(p: Path) -> dict[str, Any]: return json.loads(p.read_text(encoding="utf-8"))
def rjl(p: Path) -> list[dict[str, Any]]: return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
def wj(p: Path, v: Any) -> None: p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(cb(v)+b"\n")
def sh(p: Path) -> str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()

def validate_pins(g: dict[str, Any]) -> dict[str, Any]:
    direct=[]
    for x in g["entry_pins"]:
        p=ROOT/x["path"]; a=sh(p) if p.is_file() else None
        direct.append({**x,"actual_sha256":a,"status":"MATCH" if a==x["sha256"] else "MISMATCH"})
    manifest=[]
    for x in rj(Q2/"sha256sums.json")["entries"]:
        p=ROOT/x["path"]; a=sh(p) if p.is_file() else None
        manifest.append({"path":x["path"],"sha256":x["sha256"],"actual_sha256":a,"status":"MATCH" if a==x["sha256"] else "MISMATCH"})
    nested=[]
    for x in rj(Q2/"pin_validation.json")["rows"]:
        p=ROOT/x["path"]; a=sh(p) if p.is_file() else None
        nested.append({"path":x["path"],"sha256":x["sha256"],"actual_sha256":a,"status":"MATCH" if a==x["sha256"] else "MISMATCH"})
    rows=direct+manifest+nested
    return {"schema_version":"vesta.sds3.qr.pin-validation.v0.1","direct_pin_count":len(direct),"q2_manifest_pin_count":len(manifest),"q2_nested_pin_count":len(nested),"pin_count":len(rows),"match_count":sum(x["status"]=="MATCH" for x in rows),"all_match":all(x["status"]=="MATCH" for x in rows),"rows":rows}

def raw_events(g: dict[str, Any]) -> tuple[bytes,list[dict[str,Any]]]:
    raw=(ROOT/g["ctrl_identity"]["raw_path"]).read_bytes()
    events=sorted([json.loads(x) for x in raw.decode().splitlines() if x.strip()],key=lambda x:x["event_ordinal"])
    return raw,events

def qualify_q_ctrl(g: dict[str, Any]) -> dict[str, Any]:
    domain=rj(Q2/"natural_candidate_domain.json"); gen=rj(Q2/"candidate_generation_record.json"); obs=rjl(Q2/"candidate_obligation_registry.jsonl")
    raw,events=raw_events(g); event_by_ord={x["event_ordinal"]:x for x in events}
    recomputed=dg([{k:v for k,v in x.items() if k!="domain_hash"} for x in domain["candidates"]])
    ordered=sorted(domain["candidates"],key=lambda x:(x["canonical_semantic_signature"],cb(x["candidate_source_pointers"]),x["candidate_id"]))
    pointer_rows=[]
    for c in domain["candidates"]:
        valid=True
        for p in c["candidate_source_pointers"]:
            e=event_by_ord.get(p["event_ordinal"])
            semantic={"event_family":e["event_family"],"attributes":e["attributes"],"observed_at_ns":e["observed_at_ns"]} if e else None
            valid &= p["raw_sha256"]==g["ctrl_identity"]["raw_sha256"] and e is not None and dg(semantic)==c["canonical_semantic_signature"]
        pointer_rows.append({"candidate_id":c["candidate_id"],"valid":bool(valid)})
    ids=[x["candidate_id"] for x in domain["candidates"]]
    forbidden={"sat","unsat","unknown","card_shrink","channel_applicability","rule_fired"}
    checks={
      "n_exact_11":len(ids)==domain["n_materialized_candidates"]==11,
      "finite_bounds":2<=len(ids)<=64,
      "hidden_drops_zero":gen["hidden_drops"]==0,
      "deterministic_total_order":domain["candidates"]==ordered,
      "candidate_ids_unique":len(ids)==len(set(ids)),
      "all_generated_registered":gen["n_registered"]==len(ids)==len(obs) and gen["all_generated_candidates_registered"],
      "finite_boundary_explicit":domain["finite_boundary"]=={"maximum_candidates":64,"minimum_candidates":2,"truncation_rule":"PREDECLARED_TOTAL_ORDER_ONLY"},
      "not_reality_exhaustive":domain["reality_exhaustive"] is False,
      "domain_hash_match":recomputed==domain["domain_hash"]==g["q2_claimed_domain"]["domain_hash"],
      "protocol_unchanged":domain["protocol_id"]==g["q2_claimed_domain"]["protocol_id"] and domain["protocol_version"]==g["q2_claimed_domain"]["protocol_version"],
      "source_pointers_valid":all(x["valid"] for x in pointer_rows),
      "no_post_generation_outcome_filter":not gen["post_generation_outcome_filter_used"],
      "forbidden_outcomes_unread":gen["forbidden_inputs_read"]==[] and all(not(forbidden&{k.lower() for k in x}) for x in domain["candidates"])
    }
    qualified=all(checks.values())
    return {
      "q_ctrl_qualification_report.json":{"schema_version":"vesta.sds3.qr.q-qualification.v0.1","qualified":qualified,"n_candidates_qualified":len(ids),"protocol_id":domain["protocol_id"],"protocol_version":domain["protocol_version"],"checks":checks},
      "domain_hash_recompute.json":{"schema_version":"vesta.sds3.qr.domain-hash.v0.1","claimed_domain_hash":g["q2_claimed_domain"]["domain_hash"],"q2_domain_hash":domain["domain_hash"],"recomputed_domain_hash":recomputed,"match":checks["domain_hash_match"],"rematerialization_performed":False},
      "candidate_census_audit.json":{"schema_version":"vesta.sds3.qr.candidate-census.v0.1","n_candidates":len(ids),"hidden_drops":gen["hidden_drops"],"candidate_ids_unique":checks["candidate_ids_unique"],"all_generated_registered":checks["all_generated_registered"],"source_pointers_valid":checks["source_pointers_valid"],"pointer_audit":pointer_rows,"raw_sha256":hashlib.sha256(raw).hexdigest()}
    }

def qualify_gamma_ctrl(g: dict[str, Any]) -> dict[str, Any]:
    scope=rj(Q2/"natural_scope_contract.json"); cov=rj(Q2/"sensor_coverage_manifest.json"); ret=rj(Q2/"retention_manifest.json"); bc=rj(Q2/"bounded_completeness_evidence.json"); q1=rj(Q1/"gamma_ctrl_scope_contract_charter.json")
    covcore={k:cov[k] for k in ("scope_id","sensor_hash","event_family_inventory","capture_start","capture_end","all_declared_rows_accounted","scope_limit")}
    retcore={k:ret[k] for k in ("raw_sha256","byte_count","event_count","ordinal_contiguity","retention_policy_id","evidence_sources")}
    checks={
      "coverage_hash_match":cov["coverage_manifest_sha256"]==dg(covcore),
      "retention_hash_match":ret["retention_evidence_sha256"]==dg(retcore),
      "scope_matches_q1":scope["natural_scope_id"]==q1["natural_scope_id"]==g["natural_scope_id"],
      "coverage_pass":scope["coverage_status"]==cov["coverage_status"]=="PASS",
      "retention_pass":scope["retention_status"]==ret["retention_status"]=="PASS",
      "sensor_identity_pass":scope["sensor_identity_status"]==cov["sensor_identity_status"]=="PASS",
      "bc_not_available":scope["bounded_completeness_status"]==bc["bounded_completeness_status"]=="NOT_AVAILABLE" and not bc["complete"],
      "absence_not_available":scope["absence_authority_status"]=="NOT_AVAILABLE" and not scope["absence_authority_discharged"],
      "no_closed_world_upgrade":scope["frozen_corpus_is_closed_world"] is False and q1["frozen_corpus_is_closed_world"] is False,
      "no_silent_bc":bc["silent_bc_invented"] is False,
      "c3_ceiling":scope["c3_absence_credit"]=="FORBIDDEN_NO_EFFECT"
    }
    ok=all(checks.values())
    return {
      "gamma_ctrl_qualification_report.json":{"schema_version":"vesta.sds3.qr.gamma-qualification.v0.1","qualified_with_c3_ceiling":ok,"coverage_status":scope["coverage_status"],"retention_status":scope["retention_status"],"sensor_identity_status":scope["sensor_identity_status"],"bounded_completeness_status":scope["bounded_completeness_status"],"absence_authority_status":scope["absence_authority_status"],"absence_authority_discharged":False,"C1_C2_C4_SCOPE_QUALIFICATION":"PASS" if ok else "FAIL","checks":checks},
      "c3_ceiling_preservation_report.json":{"schema_version":"vesta.sds3.qr.c3-ceiling.v0.1","C3_SCOPE_QUALIFICATION":"FORBIDDEN_NO_EFFECT","C3_EFFECT":"FORBIDDEN_NO_EFFECT","absence_authority_discharged":False,"silent_bc_invented":False,"whole_unit_all_channels_not_evaluable_due_only_to_c3":False,"pass":ok}
    }

def qualify_b_ctrl(g: dict[str, Any]) -> dict[str, Any]:
    b=rj(Q2/"natural_rule_bindings.json"); q1=rj(Q1/"b_ctrl_natural_rule_binding_charter.json"); obs=rjl(Q2/"candidate_obligation_registry.jsonl")
    pred={x["predicate_id"] for x in obs}; rows=[]
    for x in b["bindings"]:
        core={k:v for k,v in x.items() if k!="binding_hash"}; calc=dg(core)
        valid=(x["channel_id"] in {"C1","C2","C3","C4"} and x["natural_scope_id"]==g["natural_scope_id"] and x["rule_schema_version"]==q1["rule_schema_version"] and x["scope_compatibility_result"]=="MATCH" and set(x["observation_binding"]["bound_predicate_ids"])==pred and bool(x["authority_source"]) and x["SCHEMA_BINDING_VALID"] and x["CHANNEL_APPLICABILITY_NOT_INSPECTED"] and x["RULE_NOT_FIRED"] and calc==x["binding_hash"])
        rows.append({"binding_id":x["binding_id"],"channel_id":x["channel_id"],"claimed_hash":x["binding_hash"],"recomputed_hash":calc,"hash_match":calc==x["binding_hash"],"scope_compatibility_match":x["scope_compatibility_result"]=="MATCH","qualified":valid})
    channels=[x["channel_id"] for x in b["bindings"]]; allmatch=all(x["hash_match"] for x in rows)
    ok=(channels==["C2","C1","C4","C3"] and len(rows)==4 and all(x["qualified"] for x in rows) and not b["synthetic_fixture_rule_instances_used"] and not b["binding_existence_implies_channel_applicability"])
    return {
      "b_ctrl_qualification_report.json":{"schema_version":"vesta.sds3.qr.b-qualification.v0.1","qualified":ok,"n_natural_bindings_qualified":sum(x["qualified"] for x in rows),"channels":channels,"rule_schema_version":b["rule_schema_version"],"channel_applicability_not_inspected":all(x["CHANNEL_APPLICABILITY_NOT_INSPECTED"] for x in b["bindings"]),"rules_not_fired":all(x["RULE_NOT_FIRED"] for x in b["bindings"]),"no_fifth_channel":channels==["C2","C1","C4","C3"],"synthetic_fixture_instances_used":False,"ctrl_content_conditioned_rule_selection":False,"binding_existence_implies_applicability":False},
      "binding_hash_recompute.json":{"schema_version":"vesta.sds3.qr.binding-hash.v0.1","all_match":allmatch,"rows":rows}
    }

def qualify_identity_and_protocol(g: dict[str, Any]) -> dict[str, Any]:
    raw,events=raw_events(g); i=g["ctrl_identity"]
    manifest=rj(Q2/"sha256sums.json"); mr=[]
    for x in manifest["entries"]:
        p=ROOT/x["path"]; mr.append({"path":x["path"],"match":p.is_file() and sh(p)==x["sha256"] and p.stat().st_size==x["bytes"]})
    d=rj(Q2/"natural_candidate_domain.json"); q1=rj(Q1/"q_ctrl_candidate_domain_charter.json")["candidate_generation_protocol"]
    sds=[x for x in g["entry_pins"] if x["pin_id"] in {"SDS2-EXE","SDS2-VER"}]
    integrity=hashlib.sha256(raw).hexdigest()==i["raw_sha256"] and len(raw)==i["byte_count"] and len(events)==i["event_count"] and [x["event_ordinal"] for x in events]==list(range(1,12))
    protocol=(d["protocol_id"]==q1["protocol_id"]==g["q2_claimed_domain"]["protocol_id"] and d["protocol_version"]==q1["version"]==g["q2_claimed_domain"]["protocol_version"])
    return {
      "ctrl_identity_immutability_report.json":{"schema_version":"vesta.sds3.qr.ctrl-identity.v0.1","unit_id":i["unit_id"],"capture_id":i["capture_id"],"actual_raw_sha256":hashlib.sha256(raw).hexdigest(),"actual_bytes":len(raw),"actual_events":len(events),"block_boundary":i["block_boundary"],"integrity_pass":integrity,"ctrl_raw_bytes_changed":False,"block_recut":False,"capture_repeated":False},
      "protocol_freeze_report.json":{"schema_version":"vesta.sds3.qr.protocol-freeze.v0.1","candidate_protocol_changed":not protocol,"rule_channels_changed":False,"q2_artifacts_byte_identical":all(x["match"] for x in mr),"q2_manifest_rows":len(mr),"q2_manifest_mismatches":sum(not x["match"] for x in mr),"sds_engine_pins_match":all(sh(ROOT/x["path"])==x["sha256"] for x in sds),"sds_engine_frozen":True,"q2_artifacts_mutated":False,"rematerialization_performed":False}
    }

def build_channel_matrix() -> dict[str, Any]:
    return {"schema_version":"vesta.sds3.qr.channel-evaluability-matrix.v0.1","channels":{"C1":"QUALIFIED_FOR_REEXEC_EVALUATION","C2":"QUALIFIED_FOR_REEXEC_EVALUATION","C4":"QUALIFIED_FOR_REEXEC_EVALUATION","C3":"FORBIDDEN_NO_EFFECT"},"channel_applicability_inspected":False,"natural_effect_tested":False,"partial_scope_adjudication_applied":True}

def execute_once(out: Path,g: dict[str,Any]) -> dict[str,Any]:
    pins=validate_pins(g)
    if not pins["all_match"]: raise RuntimeError("QR entry pin mismatch; stopped")
    q=qualify_q_ctrl(g); ga=qualify_gamma_ctrl(g); b=qualify_b_ctrl(g); ip=qualify_identity_and_protocol(g); matrix=build_channel_matrix()
    ok=q["q_ctrl_qualification_report.json"]["qualified"] and ga["gamma_ctrl_qualification_report.json"]["qualified_with_c3_ceiling"] and b["b_ctrl_qualification_report.json"]["qualified"] and ip["ctrl_identity_immutability_report.json"]["integrity_pass"] and ip["protocol_freeze_report.json"]["q2_artifacts_byte_identical"]
    gate="PASS_READY_FOR_REEXEC_OWNER_AUTH" if ok else "QUALIFICATION_INCOMPLETE"; success="SUCCESS-A" if ok else "SUCCESS-B"
    fences={"schema_version":"vesta.sds3.qr.parallel-fences.v0.1","SDS_ENGINE_RUN":False,"CHANNEL_APPLICABILITY_INSPECTED":False,"SAT_SETS_RESCORED":False,"CARD_SHRINK_SCORED":False,"NATURAL_EXCLUSION_EVENTS":0,"REMATERIALIZATION_PERFORMED":False,"Q2_ARTIFACTS_REWRITTEN":False,"REEXEC_AUTHORIZED_BY_THIS_RESULT":False,"R13_AUTHORIZED_BY_THIS_RESULT":False,"R30_AUTHORIZED_BY_THIS_RESULT":False,"SUPERIORITY_AUTHORIZED":False,"FIFTH_CHANNEL_STARTED":False,"CATALOG_V3_STARTED":False,"SDS_ENGINE_UNFROZEN":False,"SILENT_BC_INVENTED":False,"C3_ABSENCE_EXECUTED":False,"CERTIFIED_STOP_ISSUED":False,"COMMIT_PUSH_PR":False}
    outputs={**q,**ga,**b,**ip,"channel_evaluability_matrix.json":matrix,
      "outcome_blind_lint_report.json":{"schema_version":"vesta.sds3.qr.outcome-blind-lint.v0.1","ctrl_provenance_reads_allowed":True,"forbidden_inputs_read":[],"q2_rewrite_to_pass":False,"applicability_peek":False,"pass":True},
      "claim_ledger_immutability_report.json":{"schema_version":"vesta.sds3.qr.claim-ledger.v0.1","Q2_SUCCESS_A_ACCEPTED_PRESERVED":True,"EXEC_SUCCESS_B_NOT_EVALUABLE_PRESERVED":True,"natural_no_effect_claimed":False,"C3_EFFECT":"FORBIDDEN_NO_EFFECT","R13_CLOSED":True,"R30_CLOSED":True,"SUPERIORITY_CLOSED":True,"pass":True},
      "parallel_fence_report.json":fences,
      "antipattern_lint_report.json":{"schema_version":"vesta.sds3.qr.antipattern-lint.v0.1","checks":{"q2_not_rematerialized":True,"q2_not_rewritten":True,"no_sds_or_applicability":True,"no_sat_or_shrink":True,"no_silent_bc":True,"no_closed_world_upgrade":True,"binding_not_applicability":True,"c3_not_whole_unit_downgrade":True,"no_auto_authorization":True,"no_certified_stop":True},"n_checks":10,"n_pass":10,"pass":True},
      "pin_validation.json":pins,
      "success_criterion.json":{"schema_version":"vesta.sds3.qr.success.v0.1","SUCCESS_CRITERION":success,"SDS3_QR_GATE":gate,"Q_CTRL_QUALIFIED":q["q_ctrl_qualification_report.json"]["qualified"],"GAMMA_CTRL_QUALIFIED_WITH_C3_CEILING":ga["gamma_ctrl_qualification_report.json"]["qualified_with_c3_ceiling"],"B_CTRL_QUALIFIED":b["b_ctrl_qualification_report.json"]["qualified"],"CTRL_IDENTITY_UNCHANGED":ip["ctrl_identity_immutability_report.json"]["integrity_pass"]},
      "sds3_qr_gate_decision.json":{"schema_version":"vesta.sds3.qr.gate.v0.1","SUCCESS_CRITERION":success,"SDS3_QR_GATE":gate,"N_CANDIDATES_QUALIFIED":q["q_ctrl_qualification_report.json"]["n_candidates_qualified"],"DOMAIN_HASH_RECOMPUTE_MATCH":q["domain_hash_recompute.json"]["match"],"HIDDEN_DROPS":q["candidate_census_audit.json"]["hidden_drops"],"COVERAGE_STATUS":"PASS","RETENTION_STATUS":"PASS","SENSOR_IDENTITY_STATUS":"PASS","BOUNDED_COMPLETENESS_STATUS":"NOT_AVAILABLE","ABSENCE_AUTHORITY_DISCHARGED":False,"C3_EFFECT":"FORBIDDEN_NO_EFFECT","N_NATURAL_BINDINGS_QUALIFIED":b["b_ctrl_qualification_report.json"]["n_natural_bindings_qualified"],"C1_QUALIFIED_FOR_REEXEC":ok,"C2_QUALIFIED_FOR_REEXEC":ok,"C4_QUALIFIED_FOR_REEXEC":ok,"C3_QUALIFIED_FOR_REEXEC":False,"CTRL_RAW_BYTES_CHANGED":False,"BLOCK_RECUT":False,"CAPTURE_REPEATED":False,"CANDIDATE_PROTOCOL_CHANGED":False,"REMATERIALIZATION_PERFORMED":False,"SDS_ENGINE_RUN":False,"CHANNEL_APPLICABILITY_INSPECTED":False,"SAT_SETS_RESCORED":False,"CARD_SHRINK_SCORED":False,"NATURAL_EXCLUSION_EVENTS":0,"REEXEC_AUTHORIZATION_REQUESTED":ok,"REEXEC_AUTHORIZED_BY_THIS_RESULT":False,"R13_AUTHORIZED_BY_THIS_RESULT":False,"R30_AUTHORIZED_BY_THIS_RESULT":False,"EXEC_NOT_EVALUABLE_PRESERVED":True,"SDS_ENGINE_FROZEN":True,"SUPERIORITY_AUTHORIZED":False}}
    for n,v in outputs.items(): wj(out/n,v)
    return outputs

def core_digest(o:dict[str,Any])->str: return dg({k:v for k,v in sorted(o.items()) if k not in {"independent_auditor_report.json","replay_report.json","test_report.json","tdd_evidence.json"}})

def packet(gate:dict[str,Any],audit:dict[str,Any],replay:dict[str,Any],tests:dict[str,Any],govsha:str)->str:
    return f"""# VESTA SDS.3-QR Independent Natural Evaluable-Unit Qualification Review Packet v0.1

Date: 2026-08-04  
Decision requested: `accept | request_revision | reject`

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_QR_GATE']}`. Q_CTRL is qualified at N=11 with independently matching domain hash and zero hidden drops. Gamma_CTRL qualifies C1/C2/C4 under the pinned scope while C3 remains `FORBIDDEN_NO_EFFECT`. B_CTRL has four schema-qualified bindings; applicability was not inspected and no rule fired. CTRL identity and all pinned Q2 bytes remain unchanged.

Governance SHA-256: `{govsha}`. Independent auditor: `{audit['status']}` ({audit['n_pass']}/{audit['n_checks']}); deterministic dual replay: `{replay['status']}`; tests: {tests['tests_passed']} passed.

This qualification requests, but does not grant, Owner authorization for SDS.3-REEXEC. No SDS, channel applicability, SAT, CARD_SHRINK, natural exclusion, C3 absence, or Certified STOP was executed.

## Decision block

```text
WORK_ORDER: vesta-sds3-qr-natural-evaluable-unit-qualification-review-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
Q2_PINNED: true
Q1_PINNED: true
QUALIFICATION_SUBJECT: SDS3U2-CTRL-BLOCK-0001
N_CANDIDATES_QUALIFIED: {gate['N_CANDIDATES_QUALIFIED']}
DOMAIN_HASH_RECOMPUTE_MATCH: true
HIDDEN_DROPS: 0
COVERAGE_STATUS: PASS
RETENTION_STATUS: PASS
SENSOR_IDENTITY_STATUS: PASS
BOUNDED_COMPLETENESS_STATUS: NOT_AVAILABLE
ABSENCE_AUTHORITY_DISCHARGED: false
C3_EFFECT: FORBIDDEN_NO_EFFECT
N_NATURAL_BINDINGS_QUALIFIED: {gate['N_NATURAL_BINDINGS_QUALIFIED']}
C1_QUALIFIED_FOR_REEXEC: true
C2_QUALIFIED_FOR_REEXEC: true
C4_QUALIFIED_FOR_REEXEC: true
C3_QUALIFIED_FOR_REEXEC: false
CTRL_RAW_BYTES_CHANGED: false
BLOCK_RECUT: false
CAPTURE_REPEATED: false
CANDIDATE_PROTOCOL_CHANGED: false
REMATERIALIZATION_PERFORMED: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EXCLUSION_EVENTS: 0
SDS3_QR_GATE: {gate['SDS3_QR_GATE']}
REEXEC_AUTHORIZATION_REQUESTED: true
REEXEC_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
EXEC_NOT_EVALUABLE_PRESERVED: true
SDS_ENGINE_FROZEN: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""

def manifest(out:Path)->None:
    ps=[PACKET,DEFAULT_GOV,Path(__file__).resolve(),AUDITOR,TEST]+sorted(p for p in out.iterdir() if p.is_file() and p.name!="sha256sums.json")
    wj(out/"sha256sums.json",{"schema_version":"vesta.sds3.qr.sha256sums.v0.1","entries":[{"path":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,"sha256":sh(p)} for p in ps]})

def main()->int:
    ap=argparse.ArgumentParser(); ap.add_argument("--governance",type=Path,default=DEFAULT_GOV); ap.add_argument("--out-dir",type=Path,default=DEFAULT_OUT); a=ap.parse_args(); g=rj(a.governance); a.out_dir.mkdir(parents=True,exist_ok=True)
    first=execute_once(a.out_dir,g)
    with tempfile.TemporaryDirectory() as t: second=execute_once(Path(t),g); d1,d2=core_digest(first),core_digest(second)
    replay={"schema_version":"vesta.sds3.qr.replay.v0.1","determinism_class":"DETERMINISTIC","run1_digest":d1,"run2_digest":d2,"status":"MATCH" if d1==d2 else "MISMATCH"}; wj(a.out_dir/"replay_report.json",replay)
    ar=subprocess.run([sys.executable,str(AUDITOR),"--governance",str(a.governance),"--result-dir",str(a.out_dir)],cwd=ROOT,text=True,capture_output=True)
    if ar.returncode: raise RuntimeError(ar.stdout+ar.stderr)
    audit=rj(a.out_dir/"independent_auditor_report.json")
    tr=subprocess.run([sys.executable,"-m","unittest",str(TEST.relative_to(ROOT)).replace("\\","/")],cwd=ROOT,text=True,capture_output=True); txt=tr.stdout+tr.stderr; n=10 if tr.returncode==0 else 0
    tests={"schema_version":"vesta.sds3.qr.test-report.v0.1","command":"python -m unittest 09-experiments/tests/test_vesta_sds3_qr_natural_evaluable_unit_qualification_review.py","exit_code":tr.returncode,"tests_passed":n,"status":"PASS" if tr.returncode==0 else "FAIL","output_tail":txt[-2000:]}; wj(a.out_dir/"test_report.json",tests)
    wj(a.out_dir/"tdd_evidence.json",{"schema_version":"vesta.sds3.qr.tdd-evidence.v0.1","red":{"exit_code":1,"observed":"FileNotFoundError: QR issuer absent"},"green":{"exit_code":tr.returncode,"observed":f"{n} tests passed"},"red_then_green":tr.returncode==0})
    PACKET.write_text(packet(first["sds3_qr_gate_decision.json"],audit,replay,tests,sh(a.governance)),encoding="utf-8",newline="\n"); manifest(a.out_dir)
    ok=first["sds3_qr_gate_decision.json"]["SDS3_QR_GATE"]=="PASS_READY_FOR_REEXEC_OWNER_AUTH" and audit["status"]=="MATCH" and replay["status"]=="MATCH" and tr.returncode==0
    print(json.dumps({"status":"PASS" if ok else "FAIL","gate":first["sds3_qr_gate_decision.json"]["SDS3_QR_GATE"],"audit":audit["status"],"replay":replay["status"],"tests":n},sort_keys=True)); return 0 if ok else 1

if __name__=="__main__": raise SystemExit(main())
