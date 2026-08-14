from __future__ import annotations

from .canonical_json import canonical_sha256
from .result_types import IntegrationError


def seal_f7(track_f_output: dict, ht2_result: dict, no_backflow: dict) -> dict:
    if not ht2_result.get("accepted") or no_backflow.get("status") != "PASS":
        raise IntegrationError("F7_SEAL_ORDER")
    value = {"track_f_core_output_sha256": track_f_output["canonical_output_sha256"], "ht2_output": ht2_result["output"], "no_backflow": no_backflow, "f8_executed": False, "natural_data": False}
    value["f7_sha256"] = canonical_sha256(value)
    return value
