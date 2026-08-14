from __future__ import annotations

import copy

from .canonical_json import canonical_sha256
from .ht2_runner import invoke_ht2
from .result_types import R2ContractError


def run_j17(canonical_request: dict, contract: dict) -> dict:
    expected = {"stage": "HT2_BOUNDARY_PRE_INVOCATION", "target": "$.fx1_unknown_boundary_field", "value": "SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1"}
    if contract.get("stage") != expected["stage"] or contract.get("target") != expected["target"] or contract.get("value") != expected["value"]:
        raise R2ContractError("FAIL_SPECIAL_ACTION_CONTRACT_DRIFT")
    source = copy.deepcopy(canonical_request)
    mutant = copy.deepcopy(canonical_request)
    mutant["fx1_unknown_boundary_field"] = expected["value"]
    execution = invoke_ht2(mutant)
    return {
        "canonical_source_sha256": canonical_sha256(source),
        "mutant_sha256": canonical_sha256(mutant),
        "canonical_source_mutated": canonical_request != source,
        "mutant_distinct": canonical_sha256(source) != canonical_sha256(mutant),
        "existing_fields_changed": 0,
        "mutation": {"op": "add", "value": expected["value"]},
        "ht2_execution": execution,
    }
