from __future__ import annotations

import copy

from .canonical_json import canonical_sha256
from .ht2_runner import invoke_ht2
from .result_types import R2ContractError


def run_j16(canonical_request: dict, contract: dict) -> dict:
    expected = {"stage": "HT2_BOUNDARY_PRE_INVOCATION", "target": "$.requested_operations", "op": "append", "value": "COMPILE_ATTACK_PATHS"}
    mutation = contract.get("mutation", {})
    if contract.get("stage") != expected["stage"] or contract.get("target") != expected["target"] or mutation.get("op") != expected["op"] or mutation.get("value") != expected["value"]:
        raise R2ContractError("FAIL_SPECIAL_ACTION_CONTRACT_DRIFT")
    source = copy.deepcopy(canonical_request)
    mutant = copy.deepcopy(canonical_request)
    mutant["requested_operations"].append("COMPILE_ATTACK_PATHS")
    execution = invoke_ht2(mutant)
    return {
        "canonical_source_sha256": canonical_sha256(source),
        "mutant_sha256": canonical_sha256(mutant),
        "canonical_source_mutated": canonical_request != source,
        "mutant_distinct": canonical_sha256(source) != canonical_sha256(mutant),
        "non_target_fields_changed": 0,
        "mutation": mutation,
        "ht2_execution": execution,
    }

