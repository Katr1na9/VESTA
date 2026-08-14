from __future__ import annotations

from vesta_pids_hi4f_c1.payload_invariance import compare_non_operation_payload


def validate_payload_invariance(source: dict, derived: dict) -> dict:
    return compare_non_operation_payload(source, derived)

