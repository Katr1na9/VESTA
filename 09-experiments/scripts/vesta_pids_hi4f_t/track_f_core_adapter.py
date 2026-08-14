from __future__ import annotations

import copy

from vesta_pids_hi4f_i import run_track_f_core


def invoke_exact_track_f(raw_input: dict, *, charter_bundle: dict) -> dict:
    return run_track_f_core(copy.deepcopy(raw_input), charter_bundle=copy.deepcopy(charter_bundle))
