from __future__ import annotations

from .error_codes import ContractError


def account_fields(actual: set[str], required: set[str], optional: set[str] | None = None) -> dict:
    optional = optional or set()
    missing = sorted(required - actual)
    unknown = sorted(actual - required - optional)
    if missing:
        raise ContractError("SILENT_DEFAULT_FORBIDDEN", detail=",".join(missing))
    if unknown:
        raise ContractError("SILENT_FIELD_DROP_FORBIDDEN", detail=",".join(unknown))
    total = len(required)
    return {
        "required_fields": total,
        "accounted_fields": total,
        "accounted_pct": 100,
        "missing_fields": [],
        "unknown_fields": [],
        "silent_field_drops": 0,
        "silent_defaults": 0,
    }

