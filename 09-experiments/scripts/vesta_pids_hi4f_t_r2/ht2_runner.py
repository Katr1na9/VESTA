from __future__ import annotations

import copy
from pathlib import Path

from vesta_pids_ht2 import compile_contract_batch
from vesta_pids_ht2.result_types import HT2ContractError

from .canonical_json import canonical_sha256, load_json
from .result_types import R2ContractError


def _ht1_manifest() -> dict:
    root = Path(__file__).resolve().parents[3]
    return load_json(root / "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json")


def invoke_ht2(request: dict) -> dict:
    before = copy.deepcopy(request)
    try:
        output = compile_contract_batch(request, ht1_semantics_manifest=_ht1_manifest())
        record = {"invocation_status": "OUTPUT", "output": output, "error_code": None, "field_path": None, "diagnostic": None, "repair_attempted": False}
    except HT2ContractError as exc:
        record = {"invocation_status": "REJECTED", "output": None, "error_code": exc.diagnostic_code, "field_path": exc.field_path, "diagnostic": str(exc), "repair_attempted": False}
    except Exception as exc:
        raise R2ContractError("BLOCKED_INTEGRATION_RUNTIME_ENVIRONMENT", detail=repr(exc)) from exc
    if request != before:
        raise R2ContractError("FAIL_HT2_INPUT_MUTATION")
    record["input_sha256"] = canonical_sha256(before)
    record["result_sha256"] = canonical_sha256(record)
    return record

