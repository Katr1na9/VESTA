from __future__ import annotations

from copy import deepcopy
from typing import Any

from .answer_signature import canonicalize_answer_signature
from .canonical_json import sha256_value
from .constants import HYPOTHESIS_REQUIRED_FIELDS
from .continuity_validator import validate_trace_continuity
from .diagnostic_codes import diagnostic, sort_diagnostics
from .field_accounting import account_fields
from .question_registry import compile_question_registry, validate_question

HYPOTHESIS_ALLOWED_FIELDS = frozenset(
    set(HYPOTHESIS_REQUIRED_FIELDS)
    | {
        "question_extension",
        "canonical_slot_key",
        "canonical_answer_signature",
        "canonical_hypothesis_hash",
        "completeness_status",
        "trace_continuity_valid",
        "track_n_private_state_imported",
        "status",
        "scope_status",
    }
)


def _surface_violations(value: Any, path: str = "$") -> list[tuple[str, str]]:
    violations: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}"
            lowered = key.lower()
            if lowered in {"ground_truth", "ground_truth_visible", "ground_truth_independent"}:
                if key == "ground_truth_independent":
                    pass
                elif item is True or (key == "ground_truth" and item not in (False, None)):
                    violations.append(("GROUND_TRUTH_ON_HYPOTHESIS_SURFACE", child))
            elif "ground_truth" in lowered or lowered in {"attack_label", "malicious", "benign", "y_true"}:
                violations.append(("GROUND_TRUTH_ON_HYPOTHESIS_SURFACE", child))
            if lowered in {"evaluator_output", "evaluator_output_visible"}:
                if item is True or (lowered == "evaluator_output" and item not in (False, None)):
                    violations.append(("EVALUATOR_OUTPUT_ON_HYPOTHESIS_SURFACE", child))
            elif "evaluator" in lowered and lowered not in {"evaluator_output_visible"}:
                violations.append(("EVALUATOR_OUTPUT_ON_HYPOTHESIS_SURFACE", child))
            if lowered in {"track_n_private_state", "track_n_private_state_imported"} and item is True:
                violations.append(("TRACK_N_PRIVATE_STATE_IMPORTED", child))
            violations.extend(_surface_violations(item, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            violations.extend(_surface_violations(item, f"{path}[{index}]"))
    return violations


def _lineage_valid(lineage: Any) -> tuple[bool, str | None]:
    if not isinstance(lineage, dict):
        return False, "MISSING_IDENTITY_LINEAGE"
    required = ("node_ids", "edge_ids", "event_ids", "source_identity_mapping", "recomputable")
    if any(field not in lineage or lineage[field] in (None, "") for field in required):
        return False, "MISSING_IDENTITY_LINEAGE"
    if lineage.get("recomputable") is not True:
        return False, "IDENTITY_LINEAGE_CONTRADICTION"
    return True, None


def compile_trace_hypothesis(
    raw_hypothesis: dict,
    *,
    compiled_slot: dict,
    evidence_index: dict,
    question_registry: dict,
    visibility_contract: dict,
) -> dict:
    object_id = str(raw_hypothesis.get("hypothesis_id", "<missing-hypothesis-id>"))
    accounting = account_fields(raw_hypothesis, allowed=HYPOTHESIS_ALLOWED_FIELDS, base_path=f"$.raw_hypotheses[{object_id}]")
    diagnostics: list[dict[str, Any]] = []
    for row in accounting["rows"]:
        if row["disposition"] == "REJECTED_UNKNOWN":
            diagnostics.append(diagnostic("UNKNOWN_INPUT_FIELD", severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path=row["field_path"], source="trace_hypothesis_schema.json"))
    for code, path in _surface_violations(raw_hypothesis):
        diagnostics.append(diagnostic(code, severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path=path, source="hypothesis_fail_closed_policy.json"))

    runtime_registry = compile_question_registry(question_registry)
    question_valid, question_reason = validate_question(raw_hypothesis.get("question_type"), raw_hypothesis.get("question_extension"), runtime_registry)
    if not question_valid:
        diagnostics.append(diagnostic(question_reason or "UNREGISTERED_QUESTION_TYPE", severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path="$.question_type", source="investigation_question_type_registry.json"))

    missing = [field for field in HYPOTHESIS_REQUIRED_FIELDS if raw_hypothesis.get(field) in (None, "", []) and field != "assumptions"]
    for field in missing:
        if field == "entry_claims":
            code = "MISSING_ENTRY_CLAIM"
        elif field == "impact_claims":
            code = "MISSING_IMPACT_CLAIM"
        elif field == "focal_claim":
            code = "MISSING_FOCAL_CLAIM"
        elif field == "ordered_trace_steps":
            code = "MISSING_TRACE_STEP"
        elif field == "support_witnesses":
            code = "MISSING_SUPPORT_WITNESS"
        elif field == "identity_lineage":
            code = "MISSING_IDENTITY_LINEAGE"
        elif field == "visibility_provenance":
            code = "MISSING_VISIBILITY_PROVENANCE"
        else:
            code = "MISSING_REQUIRED_ANSWER_FIELD"
        diagnostics.append(diagnostic(code, severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path=f"$.{field}", source="trace_hypothesis_completeness_charter.json"))

    if compiled_slot.get("slot_status") == "INVALID_SLOT":
        diagnostics.append(diagnostic("POST_HOC_SLOT_REDEFINITION", severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path="$.investigation_slot_id", source="trace_hypothesis_validation_state_machine.json"))
    elif compiled_slot.get("slot_status") != "VALID_SLOT":
        diagnostics.append(diagnostic("MISSING_INVESTIGATION_SLOT", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.investigation_slot_id", source="trace_hypothesis_validation_state_machine.json"))
    if raw_hypothesis.get("investigation_slot_id") != compiled_slot.get("investigation_slot_id") or raw_hypothesis.get("question_type") != compiled_slot.get("question_type"):
        diagnostics.append(diagnostic("POST_HOC_SLOT_REDEFINITION", severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path="$.investigation_slot_id", source="trace_hypothesis_validation_state_machine.json"))
    if raw_hypothesis.get("evidence_graph_id") != compiled_slot.get("evidence_graph_id"):
        diagnostics.append(diagnostic("EVIDENCE_REFERENCE_NOT_IN_FROZEN_GRAPH", severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path="$.evidence_graph_id", source="evidence_graph_reference_policy.json"))
    if compiled_slot.get("effective_competition_cardinality") == "UNKNOWN":
        diagnostics.append(diagnostic("UNKNOWN_SLOT_CARDINALITY", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.investigation_slot_id", source="slot_cardinality_semantics.json"))

    visibility = raw_hypothesis.get("visibility_provenance") or {}
    visibility_id = visibility.get("visibility_contract_id")
    accepted_visibility = visibility_contract.get("visibility_contract_id") == visibility_id or visibility_contract.get("id") == visibility_id or visibility_id in visibility_contract
    if not visibility_id or not accepted_visibility or visibility_id != compiled_slot.get("visibility_contract_id"):
        diagnostics.append(diagnostic("MISSING_VISIBILITY_PROVENANCE", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.visibility_provenance.visibility_contract_id", source="ht1_object_separation_rules.json"))

    lineage_valid, lineage_reason = _lineage_valid(raw_hypothesis.get("identity_lineage"))
    if not lineage_valid:
        diagnostics.append(diagnostic(lineage_reason or "MISSING_IDENTITY_LINEAGE", severity="ERROR" if lineage_reason == "IDENTITY_LINEAGE_CONTRADICTION" else "FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.identity_lineage", source="hypothesis_identity_and_lineage_rules.json"))

    continuity = validate_trace_continuity(raw_hypothesis, evidence_index) if raw_hypothesis.get("ordered_trace_steps") else {"continuity_status": "CONTINUITY_NOT_EVALUABLE_INCOMPLETE", "diagnostics": [], "alias_resolutions_applied": []}
    diagnostics.extend(continuity["diagnostics"])
    signature = canonicalize_answer_signature(raw_hypothesis, compiled_slot, evidence_index)
    if not signature.get("valid"):
        for field in signature.get("missing_fields", ["answer_signature"]):
            diagnostics.append(diagnostic("MISSING_REQUIRED_ANSWER_FIELD", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path=f"$.answer_signature.{field}", source="hypothesis_answer_signature_rules.json"))

    diagnostics = sort_diagnostics(diagnostics)
    has_error = any(item["severity"] == "ERROR" for item in diagnostics)
    has_fail_closed = any(item["severity"] == "FAIL_CLOSED" for item in diagnostics)
    if raw_hypothesis.get("scope_status") == "OUT_OF_SCOPE" and not has_error and not has_fail_closed:
        status = "OUT_OF_SCOPE"
    elif has_error:
        status = "INVALID"
    elif has_fail_closed or continuity["continuity_status"] != "CONTINUITY_PASS" or not signature.get("valid"):
        status = "INCOMPLETE_FAIL_CLOSED"
    else:
        status = "COMPLETE"

    compiled = {field: deepcopy(raw_hypothesis.get(field)) for field in HYPOTHESIS_ALLOWED_FIELDS if field in raw_hypothesis and field not in {"canonical_answer_signature", "canonical_hypothesis_hash", "canonical_slot_key", "completeness_status", "status", "trace_continuity_valid"}}
    compiled.update(
        {
            "canonical_slot_key": compiled_slot.get("slot_key"),
            "canonical_answer_signature": signature.get("canonical_answer_signature"),
            "canonical_answer_signature_sha256": signature.get("canonical_answer_signature_sha256"),
            "answer_signature_fields_used": signature.get("answer_signature_fields_used", []),
            "alias_resolutions_applied": signature.get("alias_resolutions_applied", []) + continuity.get("alias_resolutions_applied", []),
            "trace_continuity_status": continuity["continuity_status"],
            "completeness_status": status,
            "status": status,
            "input_record_sha256": sha256_value(raw_hypothesis),
            "field_accounting": accounting,
            "diagnostics": diagnostics,
        }
    )
    hypothesis_identity = {
        "slot": compiled.get("canonical_slot_key"),
        "answer": compiled.get("canonical_answer_signature_sha256"),
        "question_type": compiled.get("question_type"),
        "lineage": compiled.get("identity_lineage"),
    }
    compiled["canonical_hypothesis_hash"] = sha256_value(hypothesis_identity)
    compiled["compiled_hypothesis_sha256"] = sha256_value({key: value for key, value in compiled.items() if key != "compiled_hypothesis_sha256"})
    return compiled
