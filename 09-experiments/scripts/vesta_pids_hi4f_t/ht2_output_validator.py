from __future__ import annotations


def validate_ht2_result(result: dict) -> dict:
    if not result["accepted"]:
        return {"status": "NOT_EXECUTED_BATCH_REJECTED", "error_code": result["error_code"], "field_path": result["field_path"]}
    return {"status": "PASS", "output_manifest_hash": result["output"]["output_manifest_hash"]}
