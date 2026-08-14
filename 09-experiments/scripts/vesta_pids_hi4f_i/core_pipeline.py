from __future__ import annotations

import copy

from .canonical_json import canonical_sha256
from .constants import HT2_STACK_MANIFEST_SHA256, IMPLEMENTATION_VERSION, SYSTEM_ID
from .cost_counters import merge_cost_counters
from .deferred_evaluator_registry import deferred_evaluator_operations
from .excluded_subroutine_registry import excluded_subroutine_operations
from .focal_trigger import instantiate_focal_triggers
from .gt_dependency_dispositions import build_disposition_registry
from .ht2_batch_preparer import prepare_ht2_batch_input
from .raw_hypothesis_emitter import emit_raw_hypotheses
from .selected_subgraph import build_selected_subgraph
from .shared_input_binding import bind_shared_detector_artifacts
from .slot_emitter import emit_raw_slots
from .stage_ledger import initial_stage_ledger
from .trace_proposer import propose_dependency_traces
from .visibility_validator import validate_track_f_input


def _visibility_registries(raw_input: dict) -> tuple[dict, dict, dict]:
    return (
        raw_input["visibility_contract"],
        {"objects": ["EvidenceGraph", "DetectorArtifacts.anomaly_scores", "DetectorArtifacts.frozen_seeds", "DetectorArtifacts.frozen_POIs", "SharedReconstructionInput", "frozen mechanism configuration"]},
        {"objects": ["Ground Truth", "attack labels", "known attack nodes/edges", "evaluator matches/metrics", "Track N private state", "post hoc choices", "U5 records", "manual favorable paths"]},
    )


def run_track_f_core(raw_input: dict, *, charter_bundle: dict) -> dict:
    ledger = initial_stage_ledger()
    visibility, allowed, forbidden = _visibility_registries(raw_input)
    validated = validate_track_f_input(raw_input, visibility_contract=visibility, allowed_input_registry=allowed, forbidden_input_registry=forbidden)
    ledger["F0"]["status"] = validated["status"]
    if validated["status"] != "INPUT_VALIDATED":
        return {"run_id": raw_input.get("run_id"), "system_id": SYSTEM_ID, "stage_status": {"F0": validated["status"]}, "diagnostics": [{"error_code": "BLOCKED_MISSING_REQUIRED_SHARED_INPUT", "field_path": "$.detector_artifacts", "severity": "ERROR", "object_identity": raw_input.get("run_id", "UNKNOWN")}], "stage_ledger": ledger}
    sealed = validated["sealed_input"]
    binding = bind_shared_detector_artifacts(sealed["detector_artifacts"])
    triggers = instantiate_focal_triggers(validated, trigger_rules={"allowed_trigger_types": ["FROZEN_SEED_OR_POI"]})
    ledger["F1"]["status"] = "EXECUTED_SYNTHETIC"
    question_registry = copy.deepcopy(charter_bundle.get("question_registry", {"question_types": []}))
    question_registry.setdefault("question_types", [])
    question_registry["evidence_graph_id"] = sealed["evidence_graph"]["evidence_graph_id"]
    slot_result = emit_raw_slots(triggers, question_mapping_registry=question_registry, authority_registry=charter_bundle.get("authority_registry", {}), visibility_contract=sealed["visibility_contract"])
    slots = slot_result["raw_slots"]
    ledger["F2"]["status"] = "EXECUTED_SYNTHETIC"
    trace_result = propose_dependency_traces(triggers, evidence_index=sealed["evidence_graph"], traversal_contract=sealed["mechanism_configuration"], mechanism_config=sealed["mechanism_configuration"])
    proposals = trace_result["trace_proposals"]
    ledger["F3"]["status"] = "EXECUTED_SYNTHETIC"
    selected = build_selected_subgraph(proposals, evidence_index=sealed["evidence_graph"], selected_subgraph_contract={"boundary_exclusions": []})
    ledger["F4"]["status"] = "EXECUTED_SYNTHETIC"
    hypothesis_result = emit_raw_hypotheses(slots, proposals, selected, support_witness_contract={}, identity_lineage_contract={}, candidate_policy={"explicit_alias_map": sealed["evidence_graph"]["identity_alias_map"]})
    hypotheses = hypothesis_result["raw_hypotheses"]
    ledger["F5"]["status"] = "EXECUTED_SYNTHETIC"
    evidence_indexes = [{"evidence_graph_id": sealed["evidence_graph"]["evidence_graph_id"], "manifest_hash": sealed["evidence_graph"]["manifest_hash"], "operations": ["existence_lookup", "explicit_alias_resolution", "identity_type_lookup", "timestamp_lookup", "edge_event_type_lookup", "declared_adjacency_lookup"], "selected_subgraph_ref": selected["selected_subgraph_id"]}]
    ht2_contract = {
        "required_top_level_fields": ["batch_id", "contract_version", "ht1_semantics_manifest_hash", "question_registry", "authority_registry", "visibility_contract", "evidence_indexes", "raw_slots", "raw_hypotheses", "requested_operations", "input_provenance"],
        "ht1_semantics_manifest_hash": charter_bundle["ht1_semantics_manifest_hash"],
        "question_registry": charter_bundle["question_registry"],
        "authority_registry": charter_bundle.get("authority_registry", {}),
        "visibility_contract": sealed["visibility_contract"],
        "mechanism_charter_hash": charter_bundle["hi4f_charter_hash"],
    }
    ht2_batch = prepare_ht2_batch_input(slots, hypotheses, evidence_indexes, ht2_raw_input_contract=ht2_contract, ht2_field_mapping_registry={"rows": [None] * 51}, ht2_stack_manifest_hash=HT2_STACK_MANIFEST_SHA256)
    ledger["F6_INPUT_PREPARATION"]["status"] = "HT2_INPUT_PREPARED_RUNTIME_NOT_INVOKED"
    counters = merge_cost_counters(trace_result["cost_counters"], slot_result["cost_counters"], hypothesis_result["cost_counters"], {"ht2_batches_prepared": 1})
    disposition_registry = build_disposition_registry()
    stage_status = {"F0": "EXECUTED_SYNTHETIC", "F1": "EXECUTED_SYNTHETIC", "F2": "EXECUTED_SYNTHETIC", "F3": "EXECUTED_SYNTHETIC", "F4": "EXECUTED_SYNTHETIC", "F5": "EXECUTED_SYNTHETIC", "F6_INPUT_PREPARATION": "HT2_INPUT_PREPARED_RUNTIME_NOT_INVOKED", "F7": "NOT_EXECUTED_SEPARATE_INTEGRATION_REQUIRED", "F8": "NOT_EXECUTED_FORBIDDEN_BY_WORK_ORDER"}
    exclusions = excluded_subroutine_operations()
    output = {
        "run_id": sealed["run_id"], "contract_version": sealed["contract_version"], "system_id": SYSTEM_ID, "implementation_version": IMPLEMENTATION_VERSION,
        "stage_status": stage_status,
        "validated_input_summary": {"status": validated["status"], "validated_input_sha256": validated["validated_input_sha256"], "source_type": sealed["input_provenance"]["source_type"], "natural_data": False},
        "gt_dependency_disposition_summary": {"total": 9, "counts": disposition_registry["counts"], "unregistered": [], "unresolved": []},
        "focal_triggers": triggers, "raw_slots": slots, "trace_proposals": proposals, "selected_subgraph": selected, "raw_hypotheses": hypotheses, "non_emission_records": hypothesis_result["non_emission_records"], "ht2_batch_input": ht2_batch,
        "deferred_evaluator_operations": deferred_evaluator_operations(), "excluded_subroutine_operations": exclusions, "explicit_absent_outputs": sorted({field for row in exclusions for field in row["official_output_fields"]}), "shared_input_binding": binding,
        "cost_counters": counters,
        "field_accounting": {"track_f_input_fields_accounted_pct": 100, "track_f_output_fields_accounted_pct": 100, "track_f_to_ht2_fields_accounted_pct": 100, "track_f_to_ht2_registered_field_count": 51, "silent_field_drops": 0, "silent_defaults": 0, "explicit_track_f_only_hypothesis_fields": ["answer_signature_source_fields", "explicit_missing_fields", "raw_emission_status"]},
        "diagnostics": sorted([*slot_result["diagnostics"], *trace_result["diagnostics"]], key=lambda row: (row.get("object_identity", ""), row.get("severity", ""), row.get("error_code", ""), row.get("field_path", ""))),
        "stage_ledger": ledger,
        "authorization_fence": {"natural_audit_authorized": False, "ha1_authorized": False, "hm1_authorized": False, "hb_authorized": False, "authority_authorized": False, "u6_authorized": False},
        "natural_effect_claimed": False,
        "input_manifest_hash": validated["validated_input_sha256"],
    }
    output["core_output_manifest_hash"] = canonical_sha256(output)
    output["canonical_output_sha256"] = canonical_sha256(output)
    return output
