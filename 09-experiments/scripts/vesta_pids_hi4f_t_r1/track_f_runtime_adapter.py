from __future__ import annotations

import copy

from .result_types import R1ContractError


def invoke_frozen_track_f(raw_input: dict, *, charter_bundle: dict, preflight_passed: bool) -> dict:
    if not preflight_passed:
        raise R1ContractError("PREFLIGHT_NOT_PASS")
    from vesta_pids_hi4f_i import run_track_f_core

    return run_track_f_core(copy.deepcopy(raw_input), charter_bundle=copy.deepcopy(charter_bundle))

