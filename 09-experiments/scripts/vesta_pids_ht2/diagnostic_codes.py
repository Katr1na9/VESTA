from __future__ import annotations

from typing import Any

SEVERITY_ORDER = {"ERROR": 0, "FAIL_CLOSED": 1, "INFO": 2}


def diagnostic(
    code: str,
    *,
    severity: str,
    object_type: str,
    object_id: str,
    field_path: str,
    source: str,
) -> dict[str, Any]:
    return {
        "diagnostic_code": code,
        "severity": severity,
        "object_type": object_type,
        "object_id": object_id,
        "canonical_field_path": field_path,
        "message_template_id": code,
        "semantic_source_reference": source,
    }


def sort_diagnostics(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        records,
        key=lambda item: (
            str(item.get("object_id", "")),
            SEVERITY_ORDER.get(str(item.get("severity", "INFO")), 99),
            str(item.get("diagnostic_code", "")),
            str(item.get("canonical_field_path", "")),
        ),
    )
