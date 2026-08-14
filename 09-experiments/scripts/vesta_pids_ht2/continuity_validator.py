from __future__ import annotations

from typing import Any

from .constants import TRACE_STEP_REQUIRED_FIELDS, TRACE_STEP_ROLES
from .diagnostic_codes import diagnostic, sort_diagnostics
from .evidence_index import identity_exists, resolve_identity, validate_evidence_index


def _timestamp_value(value: Any) -> Any:
    if isinstance(value, dict):
        for key in ("timestamp", "start_timestamp", "start"):
            if key in value:
                return value[key]
    return value


def validate_trace_continuity(
    hypothesis: dict[str, Any],
    evidence_index: dict[str, Any],
) -> dict[str, Any]:
    index = validate_evidence_index(evidence_index)
    object_id = str(hypothesis.get("hypothesis_id", "<missing-hypothesis-id>"))
    steps = hypothesis.get("ordered_trace_steps")
    diagnostics: list[dict[str, Any]] = []
    aliases: list[dict[str, Any]] = []
    if not isinstance(steps, list) or not steps:
        diagnostics.append(diagnostic("MISSING_TRACE_STEP", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.ordered_trace_steps", source="trace_hypothesis_completeness_charter.json"))
        return {"continuity_status": "CONTINUITY_NOT_EVALUABLE_INCOMPLETE", "diagnostics": diagnostics, "alias_resolutions_applied": aliases}

    indexes = [step.get("step_index") if isinstance(step, dict) else None for step in steps]
    if indexes != list(range(len(steps))) or len(set(indexes)) != len(indexes):
        diagnostics.append(diagnostic("BROKEN_TRACE_CONTINUITY", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.ordered_trace_steps[*].step_index", source="trace_continuity_rules.json"))

    witness_ids = {
        witness.get("witness_id")
        for witness in hypothesis.get("support_witnesses", [])
        if isinstance(witness, dict) and witness.get("witness_id")
    }
    previous_object: Any = None
    previous_timestamp: Any = None
    for position, step in enumerate(steps):
        path = f"$.ordered_trace_steps[{position}]"
        if not isinstance(step, dict) or any(step.get(field) in (None, "") for field in TRACE_STEP_REQUIRED_FIELDS):
            diagnostics.append(diagnostic("BROKEN_TRACE_CONTINUITY", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path=path, source="trace_step_schema.json"))
            continue
        if step.get("step_role") not in TRACE_STEP_ROLES:
            diagnostics.append(diagnostic("BROKEN_TRACE_CONTINUITY", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path=f"{path}.step_role", source="trace_step_schema.json"))
        for field in ("subject_id", "event_or_edge_id", "object_id"):
            identity = step.get(field)
            resolved, changed = resolve_identity(identity, index)
            if changed:
                aliases.append({"field_path": f"{path}.{field}", "source_identity": identity, "resolved_identity": resolved})
            if not identity_exists(identity, index):
                diagnostics.append(diagnostic("EVIDENCE_REFERENCE_NOT_IN_FROZEN_GRAPH", severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path=f"{path}.{field}", source="evidence_graph_reference_policy.json"))
        current_subject, _ = resolve_identity(step.get("subject_id"), index)
        current_object, _ = resolve_identity(step.get("object_id"), index)
        if position and previous_object != current_subject:
            diagnostics.append(diagnostic("BROKEN_TRACE_CONTINUITY", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path=f"{path}.subject_id", source="trace_continuity_rules.json"))
        previous_object = current_object
        timestamp = _timestamp_value(step.get("timestamp_or_interval"))
        if previous_timestamp is not None:
            try:
                if timestamp < previous_timestamp:
                    diagnostics.append(diagnostic("TIME_SCOPE_CONTRADICTION", severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path=f"{path}.timestamp_or_interval", source="trace_continuity_rules.json"))
            except TypeError:
                diagnostics.append(diagnostic("TIME_SCOPE_CONTRADICTION", severity="ERROR", object_type="TraceHypothesis", object_id=object_id, field_path=f"{path}.timestamp_or_interval", source="trace_continuity_rules.json"))
        previous_timestamp = timestamp
        for witness_ref in step.get("support_witness_refs", []):
            if witness_ref not in witness_ids:
                diagnostics.append(diagnostic("MISSING_SUPPORT_WITNESS", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path=f"{path}.support_witness_refs", source="support_witness_rules.json"))

    first_subject, _ = resolve_identity(steps[0].get("subject_id"), index)
    last_object, _ = resolve_identity(steps[-1].get("object_id"), index)
    entry_identities = {claim.get("identity") for claim in hypothesis.get("entry_claims", []) if isinstance(claim, dict)}
    impact_identities = {claim.get("identity") for claim in hypothesis.get("impact_claims", []) if isinstance(claim, dict)}
    focal_id = (hypothesis.get("focal_claim") or {}).get("focal_object_id")
    if entry_identities and first_subject not in {resolve_identity(value, index)[0] for value in entry_identities}:
        diagnostics.append(diagnostic("BROKEN_TRACE_CONTINUITY", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.entry_claims", source="trace_continuity_rules.json"))
    if impact_identities and last_object not in {resolve_identity(value, index)[0] for value in impact_identities}:
        diagnostics.append(diagnostic("BROKEN_TRACE_CONTINUITY", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.impact_claims", source="trace_continuity_rules.json"))
    if focal_id is not None and last_object != resolve_identity(focal_id, index)[0]:
        diagnostics.append(diagnostic("BROKEN_TRACE_CONTINUITY", severity="FAIL_CLOSED", object_type="TraceHypothesis", object_id=object_id, field_path="$.focal_claim", source="trace_continuity_rules.json"))

    diagnostics = sort_diagnostics(diagnostics)
    if any(item["severity"] == "ERROR" for item in diagnostics) or any(item["diagnostic_code"] == "BROKEN_TRACE_CONTINUITY" for item in diagnostics):
        status = "CONTINUITY_FAIL"
    elif diagnostics:
        status = "CONTINUITY_NOT_EVALUABLE_INCOMPLETE"
    else:
        status = "CONTINUITY_PASS"
    return {"continuity_status": status, "diagnostics": diagnostics, "alias_resolutions_applied": aliases}
