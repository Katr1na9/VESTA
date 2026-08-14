from __future__ import annotations

from .constants import BUNDLE_ID, FIXTURE_IDS


def freeze_bundle(rows: list[dict], *, favorable_subset: bool = False, runtime_invocations: list[str] | None = None) -> dict:
    if favorable_subset:
        raise ValueError("favorable subset forbidden")
    if runtime_invocations:
        raise ValueError("integration runtime forbidden")
    if len(rows) != 19 or {row.get("fixture_id") for row in rows} != set(FIXTURE_IDS):
        raise ValueError("partial bundle freeze forbidden")
    return {"FIXTURE_BUNDLE_ID": BUNDLE_ID, "FIXTURE_BUNDLE_FROZEN": True, "N_EXECUTABLE_FIXTURES_FOR_R2": 20, "HI4F_T_R2_REQUESTABLE": True, "HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False, "TRACK_F_NATURAL_AUDIT_REQUESTABLE": False}

