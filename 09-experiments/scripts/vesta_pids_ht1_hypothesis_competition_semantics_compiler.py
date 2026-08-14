from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

WORK_ORDER = "vesta-pids-ht1-attack-trace-hypothesis-natural-competition-semantics-charter-v0.1"
PASS_GATE = "PASS_ATTACK_TRACE_COMPETITION_SEMANTICS_FROZEN_READY_FOR_HT2_REQUEST"
TRACK_F = "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"
VISIBILITY = "SHARED_GT_BLIND_RECONSTRUCTION_v0.1"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1")
FIXTURE_REL = Path("09-experiments/fixtures/VESTA_PIDS_HT1_SEMANTICS_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-ht1-attack-trace-hypothesis-natural-competition-semantics-charter-v0.1.json")
PACKET_REL = Path("08-writing/vesta-pids-ht1-attack-trace-hypothesis-natural-competition-semantics-charter-review-packet-v0.1-20260806.md")

QUESTION_TYPES = ["ENTRY_ORIGIN", "PARENT_PROVENANCE", "ARTIFACT_CREATOR", "EXECUTION_ACTOR", "CAUSAL_ROUTE", "IMPACT_CAUSE", "OTHER_DECLARED"]
CARDINALITIES = ["EXACTLY_ONE", "AT_MOST_ONE", "MULTI_ALLOWED", "UNKNOWN"]
PRIMARY_RELATIONS = ["DUPLICATE_EQUIVALENT", "COMPETING_EXCLUSIVE", "COMPATIBLE_COEXISTENT", "PARTIAL_OVERLAP_NONCOMPETING", "INDEPENDENT_DIFFERENT_SLOT", "UNRESOLVED_INCOMPLETE", "OUT_OF_SCOPE_RELATION", "INVALID_RELATION_INPUT"]
RELATION_PRECEDENCE = ["R0_INVALID_INPUT", "R1_OUT_OF_SCOPE", "R2_DIFFERENT_SLOT", "R3_DUPLICATE_ANSWER", "R4_INCOMPLETE", "R5_CARDINALITY_UNKNOWN", "R6_EXCLUSIVE_SLOT", "R7_MULTI_ANSWER_SLOT", "R8_PARTIAL_EVIDENCE_OVERLAP", "R9_FAIL_CLOSED"]
ALLOWED_AUTHORITIES = {"FROZEN_SYSTEM_INVARIANT", "FROZEN_EVENT_SEMANTICS", "FROZEN_PROTOCOL_OR_SCHEMA_SEMANTICS", "FROZEN_SCENARIO_CHARTER", "FROZEN_BENCHMARK_QUESTION_DEFINITION"}
FORBIDDEN_AUTHORITIES = {"GROUND_TRUTH_LABEL", "ATTACK_ANNOTATION", "EVALUATOR_MATCH", "OBSERVED_METRIC", "OBSERVED_RUN_FREQUENCY", "MODEL_CONFIDENCE", "REVIEWER_INTUITION", "POST_HOC_NARRATIVE", "RECONSTRUCTION_OUTCOME", "U5_INCOMPLETE_RECORD"}

def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")

def stable_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()

FROZEN_RELATION_PRECEDENCE_HASH = stable_hash(RELATION_PRECEDENCE)

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))

def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))

def entry_pin_gate(all_match: bool) -> str:
    return "PASS" if all_match else "FAIL_ENTRY_PIN_MISMATCH"

def hi4_gate_valid(gate: str) -> bool:
    return gate == "PASS_BASELINE_TRACKS_BIFURCATED_READY_FOR_SEPARATE_REQUESTS"

def validate_question_type(question_type: str, extension: dict[str, Any] | None) -> bool:
    if question_type not in QUESTION_TYPES:
        return False
    if question_type == "OTHER_DECLARED":
        return bool(extension and extension.get("extension_id") and extension.get("schema_hash") and extension.get("required_fields"))
    return True

SLOT_KEY_FIELDS = ["question_type", "scope_id", "evidence_graph_id", "focal_object", "time_scope", "boundary_scope", "answer_role", "visibility_contract_id"]
SLOT_KEY_FORBIDDEN = {"hypothesis_outcome", "model_score", "ground_truth", "evaluation_metric", "reviewer_preference", "generator_system_ranking"}

def slot_key_fields_allowed(fields: Iterable[str]) -> bool:
    return not bool(set(fields) & SLOT_KEY_FORBIDDEN)

def compute_slot_key(slot: dict[str, Any]) -> str:
    return stable_hash({key: slot.get(key) for key in SLOT_KEY_FIELDS})

def synthetic_authority(authority_type: str = "FROZEN_SYSTEM_INVARIANT") -> dict[str, Any]:
    return {"authority_type": authority_type, "authority_reference": f"synthetic://{authority_type.lower()}", "authority_hash": stable_hash(authority_type), "scope_of_authority": "SYNTHETIC_FIXTURE_ONLY", "cardinality_statement": "one scoped answer", "result_blind": True, "ground_truth_independent": authority_type not in FORBIDDEN_AUTHORITIES}

def validate_cardinality_authority(cardinality: str, authority: dict[str, Any] | None) -> dict[str, Any]:
    if cardinality not in CARDINALITIES:
        return {"valid": False, "reason": "UNKNOWN_CARDINALITY_CLASS"}
    if cardinality == "UNKNOWN":
        return {"valid": authority is None, "reason": "FAIL_CLOSED_UNKNOWN"}
    if cardinality == "MULTI_ALLOWED" and authority is None:
        return {"valid": True, "reason": "MULTI_ALLOWED_NO_EXCLUSIVITY_AUTHORITY_REQUIRED"}
    if authority is None:
        return {"valid": False, "reason": "MISSING_CARDINALITY_AUTHORITY"}
    required = all(authority.get(key) not in (None, "") for key in ["authority_reference", "authority_hash", "scope_of_authority", "cardinality_statement"])
    valid = authority.get("authority_type") in ALLOWED_AUTHORITIES and required and authority.get("result_blind") is True and authority.get("ground_truth_independent") is True
    return {"valid": valid, "reason": "VALID" if valid else "FORBIDDEN_OR_INCOMPLETE_AUTHORITY"}

def synthetic_slot(slot_id: str, question_type: str, cardinality: str, authority: bool, seed: str | None = None) -> dict[str, Any]:
    slot = {"investigation_slot_id": slot_id, "question_type": question_type, "scope_id": f"scope-{slot_id}", "evidence_graph_id": "synthetic-evidence-graph-v0.1", "focal_object": {"focal_object_type": "EVENT", "focal_object_id": f"focal-{slot_id}", "focal_event_id": f"event-{slot_id}"}, "time_scope": {"start_timestamp": 1, "end_timestamp": 10, "timezone_or_clock_basis": "SYNTHETIC_MONOTONIC"}, "boundary_scope": {"host_boundary": "host-A", "process_boundary": "declared", "dataset_partition": "SYNTHETIC_ONLY", "provenance_window_id": f"window-{slot_id}"}, "answer_role": "PRIMARY_EXPLANATION", "required_answer_signature_fields": ["answer_actor_id", "answer_event_id", "focal_object_id"], "answer_cardinality": cardinality, "cardinality_basis": synthetic_authority() if authority else None, "visibility_contract_id": VISIBILITY, "canonicalization_version": "ht1.slot.v0.1", "detector_seed_ref": seed}
    slot["slot_key"] = compute_slot_key(slot)
    return slot

def hypothesis_hash(h: dict[str, Any]) -> str:
    return stable_hash({"slot": h.get("canonical_slot_key"), "answer": h.get("canonical_answer_signature"), "question_type": h.get("question_type"), "lineage": h.get("identity_lineage")})

def synthetic_hypothesis(hypothesis_id: str, slot: dict[str, Any], answer: str, *, subgraph: str = "synthetic-subgraph-shared") -> dict[str, Any]:
    signature = stable_hash({"question_type": slot["question_type"], "answer_actor_id": answer, "answer_event_id": f"event-{answer}", "focal_object_id": slot["focal_object"]["focal_object_id"]})
    h = {"hypothesis_id": hypothesis_id, "investigation_slot_id": slot["investigation_slot_id"], "canonical_slot_key": slot["slot_key"], "question_type": slot["question_type"], "generator_system_id": "SYNTHETIC-HT1-DIAGNOSTIC", "generator_version": "v0.1", "evidence_graph_id": slot["evidence_graph_id"], "selected_subgraph_ref": subgraph, "focal_claim": {"focal_object_type": "EVENT", "focal_object_id": slot["focal_object"]["focal_object_id"], "focal_event_id": slot["focal_object"]["focal_event_id"], "claim_role": "EXPLAINS"}, "answer_signature": {"answer_actor_id": answer, "answer_event_id": f"event-{answer}", "focal_object_id": slot["focal_object"]["focal_object_id"]}, "trace_scope": {"start_timestamp": 1, "end_timestamp": 10, "host_boundary": "host-A", "process_boundary": "declared", "provenance_boundary": "synthetic"}, "entry_claims": [{"role": "ENTRY", "identity": answer}], "ordered_trace_steps": [{"step_index": 0, "step_role": "ENTRY", "subject_id": answer, "event_or_edge_id": f"entry-{answer}", "object_id": "middle", "timestamp_or_interval": 1, "edge_or_event_type": "SYNTHETIC_ENTRY", "support_witness_refs": [f"witness-{answer}"], "lineage_status": "RESOLVED"}, {"step_index": 1, "step_role": "IMPACT", "subject_id": "middle", "event_or_edge_id": f"event-{answer}", "object_id": slot["focal_object"]["focal_object_id"], "timestamp_or_interval": 2, "edge_or_event_type": "SYNTHETIC_IMPACT", "support_witness_refs": [f"witness-{answer}"], "lineage_status": "RESOLVED"}], "impact_claims": [{"role": "IMPACT", "identity": slot["focal_object"]["focal_object_id"]}], "support_witnesses": [{"witness_id": f"witness-{answer}", "evidence_graph_id": slot["evidence_graph_id"], "ground_truth": False}], "assumptions": [], "visibility_provenance": {"reconstruction_input_manifest_hash": stable_hash("synthetic-input"), "visibility_contract_id": VISIBILITY, "ground_truth_visible": False, "evaluator_output_visible": False}, "identity_lineage": {"node_ids": [answer, "middle"], "edge_ids": [f"entry-{answer}"], "event_ids": [f"event-{answer}"], "source_identity_mapping": "synthetic-direct", "recomputable": True}, "completeness_checklist": {"all_required_fields": True, "continuity": True, "lineage": True, "visibility": True}, "completeness_status": "COMPLETE", "canonical_answer_signature": signature, "trace_continuity_valid": True, "track_n_private_state_imported": False, "status": "COMPLETE"}
    h["canonical_hypothesis_hash"] = hypothesis_hash(h)
    return h

REQUIRED_HYPOTHESIS_FIELDS = ["hypothesis_id", "investigation_slot_id", "question_type", "generator_system_id", "generator_version", "evidence_graph_id", "selected_subgraph_ref", "focal_claim", "answer_signature", "trace_scope", "entry_claims", "ordered_trace_steps", "impact_claims", "support_witnesses", "assumptions", "visibility_provenance", "identity_lineage", "completeness_checklist", "canonical_answer_signature"]

def validate_hypothesis(h: dict[str, Any], slot: dict[str, Any] | None) -> dict[str, Any]:
    visibility = h.get("visibility_provenance") or {}
    if visibility.get("ground_truth_visible") is True:
        return {"status": "INVALID", "reason_codes": ["GROUND_TRUTH_ON_HYPOTHESIS_SURFACE"]}
    if visibility.get("evaluator_output_visible") is True:
        return {"status": "INVALID", "reason_codes": ["EVALUATOR_OUTPUT_ON_HYPOTHESIS_SURFACE"]}
    if h.get("track_n_private_state_imported") is True:
        return {"status": "INVALID", "reason_codes": ["TRACK_N_PRIVATE_STATE_IMPORTED"]}
    if slot is None or not validate_question_type(h.get("question_type", ""), h.get("question_extension")):
        return {"status": "INVALID", "reason_codes": ["UNREGISTERED_QUESTION_TYPE"]}
    missing = [field for field in REQUIRED_HYPOTHESIS_FIELDS if field not in h or h[field] is None or h[field] == ""]
    reasons = []
    if missing:
        reasons.append("MISSING_REQUIRED_ANSWER_FIELD")
    if h.get("trace_continuity_valid") is not True:
        reasons.append("BROKEN_TRACE_CONTINUITY")
    lineage = h.get("identity_lineage")
    if not lineage or lineage.get("recomputable") is not True:
        reasons.append("MISSING_IDENTITY_LINEAGE")
    if not h.get("support_witnesses"):
        reasons.append("MISSING_SUPPORT_WITNESS")
    return {"status": "INCOMPLETE_FAIL_CLOSED", "reason_codes": sorted(set(reasons)), "missing_fields": missing} if reasons else {"status": "COMPLETE", "reason_codes": []}

def authority_valid_for_slot(slot: dict[str, Any]) -> bool:
    return validate_cardinality_authority(slot.get("answer_cardinality", "UNKNOWN"), slot.get("cardinality_basis"))["valid"]

def classify_pair(a: dict[str, Any], b: dict[str, Any], slot: dict[str, Any] | None) -> str:
    if a.get("status") == "INVALID" or b.get("status") == "INVALID" or a.get("completeness_status") == "INVALID" or b.get("completeness_status") == "INVALID": return "INVALID_RELATION_INPUT"
    if a.get("status") == "OUT_OF_SCOPE" or b.get("status") == "OUT_OF_SCOPE": return "OUT_OF_SCOPE_RELATION"
    if a.get("canonical_slot_key") != b.get("canonical_slot_key"): return "INDEPENDENT_DIFFERENT_SLOT"
    if a.get("completeness_status") == "COMPLETE" and b.get("completeness_status") == "COMPLETE" and a.get("canonical_answer_signature") == b.get("canonical_answer_signature"): return "DUPLICATE_EQUIVALENT"
    if a.get("completeness_status") != "COMPLETE" or b.get("completeness_status") != "COMPLETE": return "UNRESOLVED_INCOMPLETE"
    if slot is None or slot.get("answer_cardinality") == "UNKNOWN": return "UNRESOLVED_INCOMPLETE"
    if slot.get("answer_cardinality") in {"EXACTLY_ONE", "AT_MOST_ONE"} and authority_valid_for_slot(slot): return "COMPETING_EXCLUSIVE"
    if slot.get("answer_cardinality") == "MULTI_ALLOWED": return "COMPATIBLE_COEXISTENT"
    return "UNRESOLVED_INCOMPLETE"

def canonical_pair_order(a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    return sorted([a["hypothesis_id"], b["hypothesis_id"]])

def classify_pair_record(a: dict[str, Any], b: dict[str, Any], slot: dict[str, Any] | None) -> dict[str, Any]:
    return {"ordered_hypothesis_ids": canonical_pair_order(a, b), "primary_relations": [classify_pair(a, b, slot)], "precedence_hash": FROZEN_RELATION_PRECEDENCE_HASH}

COMPETITION_ID_FORBIDDEN = {"model_score", "metric", "ground_truth", "ranking", "reviewer_preference", "run_outcome"}

def competition_id_fields_allowed(fields: Iterable[str]) -> bool:
    return not bool(set(fields) & COMPETITION_ID_FORBIDDEN)

def form_competition_set(hypotheses: list[dict[str, Any]], slot: dict[str, Any]) -> dict[str, Any]:
    if any(h.get("status") == "INVALID" or h.get("completeness_status") == "INVALID" for h in hypotheses): status = "NOT_FORMED_INVALID_INPUT"
    elif slot.get("answer_cardinality") == "UNKNOWN" or not authority_valid_for_slot(slot): status = "NOT_FORMED_UNKNOWN_CARDINALITY"
    elif slot.get("answer_cardinality") == "MULTI_ALLOWED": status = "NOT_FORMED_MULTI_ALLOWED"
    elif any(h.get("completeness_status") != "COMPLETE" for h in hypotheses): status = "NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES"
    elif any(h.get("canonical_slot_key") != slot.get("slot_key") for h in hypotheses): status = "NOT_FORMED_INVALID_INPUT"
    else:
        unique = {h["canonical_answer_signature"]: h for h in hypotheses}
        if len(unique) < 2: status = "NOT_FORMED_DUPLICATES_ONLY"
        else:
            members = list(unique.values()); relations = [classify_pair(members[i], members[j], slot) for i in range(len(members)) for j in range(i + 1, len(members))]
            status = "FORMED" if relations and all(r == "COMPETING_EXCLUSIVE" for r in relations) else "NOT_FORMED_INVALID_INPUT"
    unique_members = {h.get("canonical_answer_signature"): h for h in hypotheses if h.get("canonical_answer_signature")}
    signatures = sorted(unique_members)
    set_id = stable_hash({"investigation_slot_id": slot.get("investigation_slot_id"), "answer_signatures": signatures, "cardinality_authority_hash": (slot.get("cardinality_basis") or {}).get("authority_hash"), "visibility_contract_id": slot.get("visibility_contract_id"), "formation_protocol_version": "ht1.competition.v0.1"})
    return {"competition_set_id": set_id, "investigation_slot_id": slot.get("investigation_slot_id"), "question_type": slot.get("question_type"), "slot_cardinality": slot.get("answer_cardinality"), "cardinality_authority_reference": (slot.get("cardinality_basis") or {}).get("authority_reference"), "cardinality_authority_hash": (slot.get("cardinality_basis") or {}).get("authority_hash"), "member_hypothesis_ids": sorted(h["hypothesis_id"] for h in unique_members.values()), "member_answer_signatures": signatures, "member_hypothesis_hashes": sorted(hypothesis_hash(h) for h in unique_members.values()), "deduplication_status": "APPLIED", "pairwise_relation_matrix_hash": stable_hash(status), "visibility_contract_id": slot.get("visibility_contract_id"), "formation_status": status}

def relation_precedence_hash() -> str:
    return stable_hash(RELATION_PRECEDENCE)

def forbidden_activity_gate(activity: dict[str, bool]) -> bool:
    forbidden = {"natural_record_access", "cadets_e3_candidate_generation", "ground_truth_content_read", "evaluator_output_read", "track_n_execution", "track_f_implementation", "vesta_policy_implementation", "ha1_implementation", "hm1_implementation", "superiority_output", "benchmark_output", "u5_reuse", "u5_rewrite", "hi2_real_path", "u6_capture", "authority_witness"}
    return not any(activity.get(key, False) for key in forbidden)

def downstream_authorization_gate(flags: dict[str, bool]) -> bool:
    return not any(flags.values())

def verifier_import_gate(imports: list[str]) -> bool:
    banned = {"vesta_pids_ht1_hypothesis_competition_semantics_compiler", "orthrus", "pidsmaker", "PIDSMaker"}
    return not any(name in banned for name in imports)

def replay_gate(first: str, second: str) -> str:
    return "MATCH" if first == second else "MISMATCH"

def build_synthetic_fixtures() -> dict[str, dict[str, Any]]:
    f: dict[str, dict[str, Any]] = {}
    def add(name: str, slot: dict[str, Any], a: dict[str, Any], b: dict[str, Any], relation: str, formation: str) -> None:
        f[name] = {"slot": slot, "hypotheses": [a, b], "expected": {"relation": relation, "formation": formation}}
    s=synthetic_slot("F1-slot","ARTIFACT_CREATOR","EXACTLY_ONE",True); add("F1_exclusive_artifact_creator",s,synthetic_hypothesis("F1-H1",s,"creator-A"),synthetic_hypothesis("F1-H2",s,"creator-B"),"COMPETING_EXCLUSIVE","FORMED")
    s=synthetic_slot("F2-slot","IMPACT_CAUSE","MULTI_ALLOWED",True); add("F2_multi_allowed_impact_causes",s,synthetic_hypothesis("F2-H1",s,"cause-A"),synthetic_hypothesis("F2-H2",s,"cause-B"),"COMPATIBLE_COEXISTENT","NOT_FORMED_MULTI_ALLOWED")
    s=synthetic_slot("F3-slot","ENTRY_ORIGIN","EXACTLY_ONE",True); a=synthetic_hypothesis("F3-H1",s,"origin-A"); b=synthetic_hypothesis("F3-H2",s,"origin-B"); b["trace_continuity_valid"]=False; b["completeness_status"]="INCOMPLETE_FAIL_CLOSED"; add("F3_incomplete_trace",s,a,b,"UNRESOLVED_INCOMPLETE","NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES")
    s=synthetic_slot("F4-slot","EXECUTION_ACTOR","EXACTLY_ONE",True); a=synthetic_hypothesis("F4-H1",s,"actor-A"); b=synthetic_hypothesis("F4-H2",s,"actor-B"); b["canonical_answer_signature"]=a["canonical_answer_signature"]; add("F4_duplicate_equivalent",s,a,b,"DUPLICATE_EQUIVALENT","NOT_FORMED_DUPLICATES_ONLY")
    sa=synthetic_slot("F5-A","ARTIFACT_CREATOR","EXACTLY_ONE",True); sb=synthetic_slot("F5-B","EXECUTION_ACTOR","EXACTLY_ONE",True); add("F5_different_slots",sa,synthetic_hypothesis("F5-H1",sa,"actor-A"),synthetic_hypothesis("F5-H2",sb,"actor-B"),"INDEPENDENT_DIFFERENT_SLOT","NOT_FORMED_INVALID_INPUT")
    sa=synthetic_slot("F6-A","PARENT_PROVENANCE","MULTI_ALLOWED",True); sb=synthetic_slot("F6-B","CAUSAL_ROUTE","MULTI_ALLOWED",True); add("F6_partial_overlap",sa,synthetic_hypothesis("F6-H1",sa,"shared"),synthetic_hypothesis("F6-H2",sb,"shared"),"INDEPENDENT_DIFFERENT_SLOT","NOT_FORMED_MULTI_ALLOWED")
    s=synthetic_slot("F7-slot","ARTIFACT_CREATOR","UNKNOWN",False); add("F7_unknown_cardinality",s,synthetic_hypothesis("F7-H1",s,"actor-A"),synthetic_hypothesis("F7-H2",s,"actor-B"),"UNRESOLVED_INCOMPLETE","NOT_FORMED_UNKNOWN_CARDINALITY")
    s=synthetic_slot("F8-slot","ARTIFACT_CREATOR","EXACTLY_ONE",False); s["cardinality_basis"]=synthetic_authority("GROUND_TRUTH_LABEL"); a=synthetic_hypothesis("F8-H1",s,"actor-A"); b=synthetic_hypothesis("F8-H2",s,"actor-B"); a["status"]="INVALID"; a["completeness_status"]="INVALID"; add("F8_gt_derived_exclusivity_rejected",s,a,b,"INVALID_RELATION_INPUT","NOT_FORMED_INVALID_INPUT")
    sa=synthetic_slot("F9-A","ARTIFACT_CREATOR","EXACTLY_ONE",True); sb=synthetic_slot("F9-B","EXECUTION_ACTOR","EXACTLY_ONE",True); add("F9_subgraph_hypothesis_separation",sa,synthetic_hypothesis("F9-H1",sa,"actor-A",subgraph="same"),synthetic_hypothesis("F9-H2",sb,"actor-A",subgraph="same"),"INDEPENDENT_DIFFERENT_SLOT","NOT_FORMED_INVALID_INPUT")
    sa=synthetic_slot("F10-A","ENTRY_ORIGIN","UNKNOWN",False,seed="same-seed"); sb=synthetic_slot("F10-B","IMPACT_CAUSE","UNKNOWN",False,seed="same-seed"); add("F10_same_seed_different_question",sa,synthetic_hypothesis("F10-H1",sa,"origin-A"),synthetic_hypothesis("F10-H2",sb,"cause-A"),"INDEPENDENT_DIFFERENT_SLOT","NOT_FORMED_UNKNOWN_CARDINALITY")
    return f

def run_synthetic_fixtures() -> dict[str, Any]:
    results=[]
    for name, fixture in build_synthetic_fixtures().items():
        a,b=fixture["hypotheses"]; relation=classify_pair(a,b,fixture["slot"]); formation=form_competition_set(fixture["hypotheses"],fixture["slot"])["formation_status"]; expected=fixture["expected"]
        results.append({"fixture_id":name.split("_")[0],"fixture_name":name,"classification":"MECHANISM_DIAGNOSTIC","natural_data":False,"effect_evidence":False,"expected_relation":expected["relation"],"observed_relation":relation,"expected_formation_status":expected["formation"],"observed_formation_status":formation,"passed":relation==expected["relation"] and formation==expected["formation"]})
    return {"total":len(results),"passed":sum(r["passed"] for r in results),"failed":sum(not r["passed"] for r in results),"results":results}
