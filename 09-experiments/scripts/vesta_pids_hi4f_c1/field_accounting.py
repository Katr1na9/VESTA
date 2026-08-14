from __future__ import annotations


def accounting(non_operation_fields: int, duplicates_removed: int) -> dict:
    return {"non_operation_fields_accounted": non_operation_fields, "n_non_operation_fields_changed": 0, "n_duplicate_operations_removed": duplicates_removed, "silent_field_drops": 0, "silent_defaults": 0, "silent_type_coercions": 0}
