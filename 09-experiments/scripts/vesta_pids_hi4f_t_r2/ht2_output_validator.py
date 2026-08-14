from __future__ import annotations

from .canonical_json import canonical_sha256


def validate_ht2_output(execution: dict) -> dict:
    if execution.get("invocation_status") == "REJECTED":
        return {"status": "EXPLICIT_REJECTION", "error_code": execution.get("error_code"), "field_path": execution.get("field_path")}
    output = execution.get("output") or {}
    required = ("compiled_slots", "compiled_hypotheses", "pairwise_relations", "competition_sets", "diagnostics")
    missing = [key for key in required if key not in output]
    return {
        "status": "PASS" if not missing else "FAIL",
        "missing": missing,
        "compiled_slots": len(output.get("compiled_slots", [])),
        "compiled_hypotheses": len(output.get("compiled_hypotheses", [])),
        "pairwise_relations": len(output.get("pairwise_relations", [])),
        "competition_sets": len(output.get("competition_sets", [])),
        "canonical_sha256": canonical_sha256(output),
    }

