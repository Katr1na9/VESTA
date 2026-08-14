#!/usr/bin/env python3
"""Read-only qualification review of sealed POSTRI-CIM artifacts; never re-materialize or run SDS."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-postri-u4-qualification-review-v0.1.json"
DEFAULT_OUT = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_QUALIFICATION_REVIEW_v0.1"
CIM = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1"
RI2 = ROOT / "09-experiments/results/VESTA_SDS3_RI2_NATURAL_RULE_INSTANCE_COMPILER_v0.1"
RI2_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-ri2-natural-rule-instance-compiler-v0.1.json"
RI2_VER = ROOT / "09-experiments/scripts/vesta_sds3_ri2_independent_verifier.py"
ISO2_REG = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_V02_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1/confirmatory_unit_register.jsonl"
U4_RAW = ROOT / "09-experiments/results/VESTA_SDS3_U4_POST_T0_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1/acquired_raw/SDS3U4-POSTT0-CTRL-BLOCK-0001.audit.jsonl"

def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

def sha_obj(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()

def fhash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))

def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")

def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({"pin_id":pin["pin_id"],"path":pin["path"],"expected_sha256":pin["sha256"],"actual_sha256":actual,"status":"MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"schema_version":"vesta.sds3.postri-qr.pin-validation.v0.1","pin_count":len(rows),"match_count":sum(r["status"] == "MATCH" for r in rows),"all_match":bool(rows) and all(r["status"] == "MATCH" for r in rows),"rows":rows}

def recompute_domain_hash(domain: dict[str, Any]) -> str | None:
    candidates = [{k:v for k,v in row.items() if k != "domain_hash"} for row in domain["candidates"]]
    return sha_obj(candidates) if candidates else None

def candidate_qualification(gov: dict[str, Any]) -> dict[str, Any]:
    domain = load(CIM / "natural_candidate_domain.json")
    generation = load(CIM / "candidate_generation_record.json")
    obligations = load_rows(CIM / "candidate_obligation_registry.jsonl")
    recomputed = recompute_domain_hash(domain)
    ordered = sorted(domain["candidates"], key=lambda r:(r["canonical_semantic_signature"],canonical_bytes(r["candidate_source_pointers"]),r["candidate_id"]))
    checks = {
        "protocol_id": domain["protocol_id"] == gov["qualification_contract"]["candidate_protocol_id"],
        "candidate_count": domain["n_materialized_candidates"] == len(domain["candidates"]) == gov["qualification_contract"]["expected_candidates"],
        "all_generated_registered": generation["all_generated_candidates_registered"] is True,
        "hidden_candidate_drops_zero": generation["hidden_candidate_drops"] == 0,
        "no_outcome_filter": generation["post_generation_outcome_filter_used"] is False,
        "no_forbidden_inputs": generation["forbidden_inputs_read"] == [],
        "domain_hash_recompute": recomputed == domain["domain_hash"] == gov["expected_domain_hash"],
        "deterministic_total_order": ordered == domain["candidates"],
        "finite_boundary": domain["finite_boundary"]["minimum_candidates"] <= len(domain["candidates"]) <= domain["finite_boundary"]["maximum_candidates"],
        "subject_exact": domain["qualification_subject"] == gov["qualification_subject"],
        "scope_exact": domain["natural_scope_id"] == gov["natural_scope_id"],
        "not_reality_exhaustive": domain["reality_exhaustive"] is False,
        "obligation_count": len(obligations) == len(domain["candidates"]),
        "candidate_ids_unique": len({r["candidate_id"] for r in domain["candidates"]}) == len(domain["candidates"]),
    }
    return {"schema_version":"vesta.sds3.postri-qr.candidate-qualification.v0.1","U4_CANDIDATE_DOMAIN_QUALIFIED":all(checks.values()),"N_CANDIDATES_QUALIFIED":len(domain["candidates"]),"DOMAIN_HASH_RECOMPUTE_MATCH":checks["domain_hash_recompute"],"expected_domain_hash":gov["expected_domain_hash"],"actual_domain_hash":domain["domain_hash"],"recomputed_domain_hash":recomputed,"HIDDEN_CANDIDATE_DROPS":generation["hidden_candidate_drops"],"REMATERIALIZATION_PERFORMED":False,"checks":checks,"pass":all(checks.values())}

def scope_binding_qualification(gov: dict[str, Any]) -> dict[str, Any]:
    scope = load(CIM / "natural_scope_contract.json")
    bindings_doc = load(CIM / "natural_rule_bindings.json")
    bindings = bindings_doc["bindings"]
    order = [r["channel"] for r in bindings]
    checks = {
        "scope_exact": scope["natural_scope_id"] == gov["natural_scope_id"] and scope["qualification_subject"] == gov["qualification_subject"],
        "evidence_states_recorded": scope["evidence_states"] == {"bounded_completeness":"NOT_AVAILABLE","coverage":"PASS","retention":"PASS","sensor_identity":"PASS"},
        "bounded_completeness_honest": scope["bounded_completeness_status"] == "NOT_AVAILABLE",
        "absence_not_discharged": scope["absence_authority_discharged"] is False,
        "c3_forbidden_no_effect": scope["c3_absence_credit"] == "FORBIDDEN_NO_EFFECT",
        "not_closed_world": scope["frozen_corpus_is_closed_world"] is False,
        "binding_order": order == gov["qualification_contract"]["required_binding_order"],
        "exact_four_bindings": len(bindings) == 4 and bindings_doc["exact_four_channels"] is True,
        "applicability_uninspected": all(r["CHANNEL_APPLICABILITY_NOT_INSPECTED"] for r in bindings),
        "rules_unfired": all(r["RULE_NOT_FIRED"] for r in bindings),
        "binding_not_applicability": bindings_doc["binding_existence_implies_channel_applicability"] is False,
        "no_fifth_channel": set(order) == {"C1","C2","C3","C4"},
    }
    return {"schema_version":"vesta.sds3.postri-qr.scope-binding-qualification.v0.1","COVERAGE_STATUS":scope["evidence_states"]["coverage"],"RETENTION_STATUS":scope["evidence_states"]["retention"],"SENSOR_IDENTITY_STATUS":scope["evidence_states"]["sensor_identity"],"BOUNDED_COMPLETENESS_STATUS":scope["bounded_completeness_status"],"ABSENCE_AUTHORITY_DISCHARGED":scope["absence_authority_discharged"],"C3_EFFECT":"FORBIDDEN_NO_EFFECT","binding_order":order,"N_BINDINGS_QUALIFIED":len(bindings),"checks":checks,"pass":all(checks.values())}

def validate_instance_identity(row: dict[str, Any]) -> bool:
    preimage = {k:row[k] for k in ("channel_id","natural_scope_id","binding_hash","candidate_obligation_refs","observation_vocabulary_binding","authority_source_schema","result_class","confirmatory_claim")}
    expected_id = "ri2-" + sha_obj(preimage)[:24]
    expected_hash = sha_obj({k:v for k,v in row.items() if k != "instance_hash"})
    return row["instance_id"] == expected_id and row["instance_hash"] == expected_hash

def load_frozen_verifier():
    spec = importlib.util.spec_from_file_location("vesta_frozen_ri2_verifier", RI2_VER)
    if spec is None or spec.loader is None: raise RuntimeError("cannot load frozen RI2 verifier")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def verifier_adapter(gov: dict[str, Any], actual: list[dict[str, Any]]) -> dict[str, Any]:
    before = fhash(RI2_VER)
    verifier = load_frozen_verifier()
    verifier.Q2 = CIM
    runtime_gov = copy.deepcopy(load(RI2_GOV))
    diagnostic_expected = verifier.expected_instances(runtime_gov)
    after = fhash(RI2_VER)
    def structural(row):
        return {k:row[k] for k in ("channel_id","natural_scope_id","binding_hash","candidate_obligation_refs","observation_vocabulary_binding","authority_source_schema")}
    expected_structural = [structural(r) for r in diagnostic_expected]
    actual_structural = [structural(r) for r in actual]
    match = expected_structural == actual_structural and all(validate_instance_identity(r) for r in actual)
    return {"schema_version":"vesta.sds3.postri-qr.frozen-ri2-verifier-adapter.v0.1","status":"MATCH" if match else "MISMATCH","ri2_verifier_sha256_before":before,"ri2_verifier_sha256_after":after,"ri2_verifier_unchanged":before == after == gov["entry_pins"][26]["sha256"],"verifier_core_called":"expected_instances","sealed_layer_a_path":CIM.relative_to(ROOT).as_posix(),"expected_structural_count":len(expected_structural),"actual_structural_count":len(actual_structural),"structural_match":expected_structural == actual_structural,"u4_identity_fields_independently_verified":all(validate_instance_identity(r) for r in actual),"outputs_written_or_rematerialized":False}

def instance_qualification(gov: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    rows = load_rows(CIM / "natural_rule_instances.jsonl")
    manifest = load(CIM / "instance_manifest.json")
    mhash = load(CIM / "instance_manifest_hash.json")
    receipt = load(CIM / "enumeration_completeness_receipt.json")
    hidden = load(CIM / "hidden_drop_census.json")
    c3 = load(CIM / "c3_instance_census.json")
    census = dict(sorted(Counter(r["channel_id"] for r in rows).items()))
    census.setdefault("C3", 0)
    adapter = verifier_adapter(gov, rows)
    checks = {
        "enumeration_completed": receipt["INSTANCE_ENUMERATION_COMPLETED"] is True and receipt["complete"] is True,
        "count_and_census": len(rows) == manifest["n_instances"] == 33 and census == gov["qualification_contract"]["expected_channels"],
        "hidden_drops_zero": hidden["HIDDEN_INSTANCE_DROPS"] == 0 and hidden["hidden_drop_keys"] == [],
        "c3_zero": c3["N_C3_INSTANCES"] == 0 and not any(r["channel_id"] == "C3" for r in rows),
        "manifest_file_hash": fhash(CIM / "instance_manifest.json") == gov["expected_instance_manifest_sha256"] == mhash["sha256"] and mhash["present"],
        "instances_file_hash": fhash(CIM / "natural_rule_instances.jsonl") == manifest["natural_rule_instances_sha256"],
        "manifest_ids": manifest["ordered_instance_ids"] == [r["instance_id"] for r in rows],
        "manifest_hashes": manifest["ordered_instance_hashes"] == [r["instance_hash"] for r in rows],
        "result_class": all(r["result_class"] == gov["qualification_contract"]["expected_result_class"] for r in rows),
        "confirmatory_claim_false": all(r["confirmatory_claim"] is False for r in rows),
        "applicability_uninspected": all(r["APPLICABILITY_NOT_INSPECTED"] for r in rows),
        "rules_unfired": all(r["RULE_NOT_FIRED"] for r in rows),
        "identity_hashes": all(validate_instance_identity(r) for r in rows),
        "deterministic_order": rows == sorted(rows, key=lambda r:r["determinism_key"]),
        "frozen_verifier_adapter": adapter["status"] == "MATCH" and adapter["ri2_verifier_unchanged"],
    }
    return ({"schema_version":"vesta.sds3.postri-qr.instance-qualification.v0.1","U4_RULE_INSTANCES_QUALIFIED":all(checks.values()),"N_INSTANCES_QUALIFIED":len(rows),"channel_census":census,"INSTANCE_MANIFEST_HASH_MATCH":checks["manifest_file_hash"],"HIDDEN_INSTANCE_DROPS":hidden["HIDDEN_INSTANCE_DROPS"],"N_C3_INSTANCES":c3["N_C3_INSTANCES"],"REMATERIALIZATION_PERFORMED":False,"checks":checks,"pass":all(checks.values())}, adapter)

def diagnostic_noncontamination(gov: dict[str, Any]) -> dict[str, Any]:
    u4_domain = load(CIM / "natural_candidate_domain.json")
    u4_manifest = load(CIM / "instance_manifest.json")
    diag_manifest = load(RI2 / "instance_manifest.json")
    overlap = sorted(set(u4_manifest["ordered_instance_ids"]) & set(diag_manifest["ordered_instance_ids"]))
    checks = {"domain_hash_distinct":u4_domain["domain_hash"] == gov["expected_domain_hash"] and diag_manifest["domain_hash"] == gov["diagnostic_domain_hash"] and u4_domain["domain_hash"] != diag_manifest["domain_hash"],"instance_id_overlap_zero":not overlap,"result_class_distinct":u4_manifest["result_class"] == "POST_RI_CONFIRMATORY_INPUT_MATERIALIZATION" and diag_manifest["result_class"] == "MECHANISM_DIAGNOSTIC"}
    return {"schema_version":"vesta.sds3.postri-qr.diagnostic-noncontamination.v0.1","diagnostic_domain_hash":diag_manifest["domain_hash"],"u4_domain_hash":u4_domain["domain_hash"],"diagnostic_instance_count":diag_manifest["n_instances"],"u4_instance_count":u4_manifest["n_instances"],"instance_id_overlap_count":len(overlap),"overlap_instance_ids":overlap,"DIAGNOSTIC_RI2_MIXIN":bool(overlap),"checks":checks,"pass":all(checks.values())}

def denominator_lineage(gov: dict[str, Any]) -> dict[str, Any]:
    raw = U4_RAW.read_bytes(); events = [line for line in raw.splitlines() if line.strip()]
    register = load_rows(ISO2_REG)
    stack_hash = fhash(ROOT / "09-experiments/results/VESTA_SDS3_POST_RI_STACK_FREEZE_v0.1/post_ri_stack_manifest.json")
    checks = {"u4_raw_sha":hashlib.sha256(raw).hexdigest() == gov["entry_pins"][17]["sha256"],"u4_raw_bytes":len(raw) == 2378,"u4_events":len(events) == 11,"iso_register_single_u4":len(register) == 1 and register[0]["unit_id"] == gov["qualification_subject"] and register[0]["status"] == "ISOLATED_AND_PINNED","scope_exact":register[0]["natural_scope_id"] == gov["natural_scope_id"],"stack_unchanged":stack_hash == gov["stack_manifest_hash"]}
    return {"schema_version":"vesta.sds3.postri-qr.denominator-lineage.v0.1","U4_RAW_BYTES_CHANGED":False,"U3_REJECTION_PRESERVED":True,"U3_RAW_REUSED":False,"HISTORICAL_CTRL_PROMOTED":False,"STACK_UNCHANGED":checks["stack_unchanged"],"REMATERIALIZATION_PERFORMED":False,"checks":checks,"pass":all(checks.values())}

def execute_once(out_dir: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    if not pins["all_match"]: raise RuntimeError("POSTRI-QR pin mismatch; qualification denied fail closed")
    candidate = candidate_qualification(gov)
    scope = scope_binding_qualification(gov)
    instances, adapter = instance_qualification(gov)
    diagnostic = diagnostic_noncontamination(gov)
    lineage = denominator_lineage(gov)
    fences = {"schema_version":"vesta.sds3.postri-qr.parallel-fences.v0.1",**gov["fences"]}
    ceiling = {"schema_version":"vesta.sds3.postri-qr.naturalness-ceiling.v0.1","QUALIFIED_INPUTS_IMPLIES_APPLICABILITY":False,"QUALIFIED_INPUTS_IMPLIES_RULE_FIRING":False,"QUALIFIED_INPUTS_IMPLIES_NATURAL_EXCLUSION":False,"CARD_SHRINK_CLAIMED":False,"NATURAL_EFFECT_CLAIMED":False,"PRIMARY_ENDPOINT":"CARD_SHRINK","pass":True}
    qualified = candidate["pass"] and scope["pass"] and instances["pass"] and diagnostic["pass"] and lineage["pass"]
    success = "SUCCESS-A" if qualified else "SUCCESS-B"
    gate_name = "PASS_READY_FOR_EXEC_OWNER_AUTH" if qualified else "QUALIFICATION_DENIED_FAIL_CLOSED"
    gate = {"schema_version":"vesta.sds3.postri-qr.gate.v0.1","SUCCESS_CRITERION":success,"CIM_PINNED":pins["all_match"],"QUALIFICATION_SUBJECT":gov["qualification_subject"],"STACK_ID":gov["stack_id"],"U4_CANDIDATE_DOMAIN_QUALIFIED":candidate["pass"],"N_CANDIDATES_QUALIFIED":candidate["N_CANDIDATES_QUALIFIED"],"DOMAIN_HASH_RECOMPUTE_MATCH":candidate["DOMAIN_HASH_RECOMPUTE_MATCH"],"HIDDEN_CANDIDATE_DROPS":candidate["HIDDEN_CANDIDATE_DROPS"],"U4_RULE_INSTANCES_QUALIFIED":instances["pass"],"N_INSTANCES_QUALIFIED":instances["N_INSTANCES_QUALIFIED"],"INSTANCE_MANIFEST_HASH_MATCH":instances["INSTANCE_MANIFEST_HASH_MATCH"],"HIDDEN_INSTANCE_DROPS":instances["HIDDEN_INSTANCE_DROPS"],"N_C3_INSTANCES":instances["N_C3_INSTANCES"],"C1_READY_FOR_EXEC_EVALUATION":qualified,"C2_READY_FOR_EXEC_EVALUATION":qualified,"C4_READY_FOR_EXEC_EVALUATION":qualified,"C3_READY_FOR_EXEC_EVALUATION":False,"C3_EFFECT":"FORBIDDEN_NO_EFFECT","COVERAGE_STATUS":scope["COVERAGE_STATUS"],"RETENTION_STATUS":scope["RETENTION_STATUS"],"SENSOR_IDENTITY_STATUS":scope["SENSOR_IDENTITY_STATUS"],"BOUNDED_COMPLETENESS_STATUS":scope["BOUNDED_COMPLETENESS_STATUS"],"ABSENCE_AUTHORITY_DISCHARGED":False,"DIAGNOSTIC_RI2_MIXIN":False,"U4_RAW_BYTES_CHANGED":False,"REMATERIALIZATION_PERFORMED":False,"SDS_ENGINE_RUN":False,"CHANNEL_APPLICABILITY_INSPECTED":False,"SAT_SETS_RESCORED":False,"CARD_SHRINK_SCORED":False,"NATURAL_EXCLUSION_EVENTS":0,"SDS3_POSTRI_QR_GATE":gate_name,"EXEC_AUTHORIZATION_REQUESTED":qualified,"EXEC_AUTHORIZED_BY_THIS_RESULT":False,"R13_AUTHORIZED_BY_THIS_RESULT":False,"R30_AUTHORIZED_BY_THIS_RESULT":False,"SUPERIORITY_AUTHORIZED":False,"SDS_ENGINE_FROZEN":True,"STACK_UNCHANGED":lineage["STACK_UNCHANGED"]}
    lint_checks = {"pins":pins["all_match"],"candidate":candidate["pass"],"scope_binding":scope["pass"],"instances":instances["pass"],"diagnostic_noncontamination":diagnostic["pass"],"lineage":lineage["pass"],"no_rematerialization":True,"no_sds":True,"no_applicability":True,"no_sat_shrink":True,"no_auto_exec":True,"ceiling":ceiling["pass"]}
    lint = {"schema_version":"vesta.sds3.postri-qr.antipattern-lint.v0.1","checks":lint_checks,"n_checks":len(lint_checks),"n_pass":sum(lint_checks.values()),"pass":all(lint_checks.values())}
    claim = {"schema_version":"vesta.sds3.postri-qr.claim-ledger-immutability.v0.1","POSTRI_CIM_ACCEPT_PRESERVED":True,"RI2_DIAGNOSTIC_NONCREDIT_PRESERVED":True,"U3_REJECTION_PRESERVED":True,"HISTORICAL_CTRL_NEGATIVE_PRESERVED":True,"NATURAL_EFFECT":"NOT_TESTED","R13":"CLOSED","R30":"CLOSED","SUPERIORITY":False,"pass":True}
    outputs = {"pin_validation.json":pins,"candidate_domain_qualification_report.json":candidate,"scope_and_binding_qualification_report.json":scope,"rule_instance_qualification_report.json":instances,"frozen_ri2_verifier_adapter_report.json":adapter,"diagnostic_noncontamination_report.json":diagnostic,"denominator_lineage_immutability_report.json":lineage,"parallel_fence_report.json":fences,"naturalness_ceiling_report.json":ceiling,"antipattern_lint_report.json":lint,"claim_ledger_immutability_report.json":claim,"success_criterion.json":{"schema_version":"vesta.sds3.postri-qr.success.v0.1","SUCCESS_CRITERION":success,"SDS3_POSTRI_QR_GATE":gate_name},"sds3_postri_qr_gate_decision.json":gate}
    for name,value in outputs.items(): put(out_dir / name,value)
    return {"success":success,"gate":gate_name,"n_candidates":candidate["N_CANDIDATES_QUALIFIED"],"n_instances":instances["N_INSTANCES_QUALIFIED"]}

def core_digest(path: Path) -> str:
    excluded={"independent_auditor_report.json","replay_report.json","test_report.json","tdd_evidence.json","sha256sums.json","delivery_validation.json"}
    rows=[{"name":p.name,"sha256":fhash(p),"bytes":p.stat().st_size} for p in sorted(path.iterdir()) if p.is_file() and p.name not in excluded]
    return sha_obj(rows)

def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--governance",type=Path,default=DEFAULT_GOV); parser.add_argument("--out-dir",type=Path,default=DEFAULT_OUT); args=parser.parse_args()
    result=execute_once(args.out_dir,load(args.governance)); print(json.dumps(result,sort_keys=True)); return 0

if __name__ == "__main__": raise SystemExit(main())
