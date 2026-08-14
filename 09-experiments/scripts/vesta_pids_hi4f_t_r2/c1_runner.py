from __future__ import annotations

import copy

from vesta_pids_hi4f_c1 import align_requested_operations
from vesta_pids_hi4f_c1.constants import ALIGNMENT_REGISTRY, FULL_PROFILE, HT2_OPERATION_CONTRACT

from .result_types import R2ContractError


def run_c1(original_f6_batch: dict) -> dict:
    before = copy.deepcopy(original_f6_batch)
    try:
        result = align_requested_operations(original_f6_batch, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
    except Exception as exc:
        raise R2ContractError("BLOCKED_C1_RUNTIME_ON_FROZEN_FIXTURE", detail=repr(exc)) from exc
    if original_f6_batch != before:
        raise R2ContractError("FAIL_C1_SOURCE_MUTATION")
    if result["payload_invariance_report"].get("status") != "PASS":
        raise R2ContractError("FAIL_C1_CONTRACT_DRIFT")
    return result

