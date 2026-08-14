from __future__ import annotations

import copy

from vesta_pids_ht2 import compile_contract_batch
from vesta_pids_ht2.result_types import HT2ContractError

from .canonical_json import canonical_sha256


def invoke_exact_ht2(batch: dict, *, ht1_semantics_manifest: dict) -> dict:
    before = canonical_sha256(batch)
    try:
        output = compile_contract_batch(batch, ht1_semantics_manifest=ht1_semantics_manifest)
        return {"accepted": True, "output": output, "error_code": None, "field_path": None, "input_sha256_before": before, "input_sha256_after": canonical_sha256(batch), "repair_attempted": False}
    except HT2ContractError as exc:
        return {"accepted": False, "output": None, "error_code": exc.diagnostic_code, "field_path": exc.field_path, "message": str(exc), "input_sha256_before": before, "input_sha256_after": canonical_sha256(batch), "repair_attempted": False}
