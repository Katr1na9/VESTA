def freeze_bundle(rows: list[dict]) -> dict:
    materialized = [row for row in rows if row.get("materialization_status") == "MATERIALIZED_EXECUTABLE"]
    if len(materialized) != 19:
        return {"status": "NOT_CREATED_FAIL_CLOSED", "fixture_bundle_frozen": False, "r2_requestable": False}
    return {"status": "FROZEN", "fixture_bundle_frozen": True, "r2_requestable": True, "rows": materialized}
