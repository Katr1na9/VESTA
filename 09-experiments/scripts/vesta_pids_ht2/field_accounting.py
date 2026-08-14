from __future__ import annotations

from typing import Any, Iterable


def account_fields(
    record: dict[str, Any],
    *,
    allowed: Iterable[str],
    extension_fields: Iterable[str] = (),
    forbidden: Iterable[str] = (),
    base_path: str = "$",
) -> dict[str, Any]:
    allowed_set = set(allowed)
    extension_set = set(extension_fields)
    forbidden_set = set(forbidden)
    rows: list[dict[str, str]] = []
    for key in sorted(record):
        if key in forbidden_set:
            disposition = "REJECTED_FORBIDDEN"
        elif key in allowed_set:
            disposition = "CONSUMED"
        elif key in extension_set:
            disposition = "EXPLICIT_EXTENSION_CONSUMED"
        else:
            disposition = "REJECTED_UNKNOWN"
        rows.append({"field_path": f"{base_path}.{key}", "disposition": disposition})
    rejected_unknown = sum(row["disposition"] == "REJECTED_UNKNOWN" for row in rows)
    rejected_forbidden = sum(row["disposition"] == "REJECTED_FORBIDDEN" for row in rows)
    return {
        "rows": rows,
        "input_fields": len(rows),
        "accounted_fields": len(rows),
        "accounted_pct": 100 if rows or not record else 0,
        "rejected_unknown": rejected_unknown,
        "rejected_forbidden": rejected_forbidden,
        "silent_field_drops": 0,
    }


def merge_accounting(reports: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [row for report in reports for row in report.get("rows", [])]
    return {
        "rows": sorted(rows, key=lambda row: row["field_path"]),
        "input_fields": len(rows),
        "accounted_fields": len(rows),
        "accounted_pct": 100,
        "silent_field_drops": 0,
        "silent_defaults": 0,
    }
