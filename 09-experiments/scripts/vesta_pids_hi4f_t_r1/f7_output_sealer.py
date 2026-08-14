from __future__ import annotations

import copy

from .canonical_json import canonical_sha256
from .result_types import R1ContractError


def seal_f7(payload: dict, *, validations: dict) -> dict:
    if not validations or not all(validations.values()):
        raise R1ContractError("F7_SEAL_ORDER")
    forbidden = {"ground_truth", "f8", "natural_labels", "superiority"}
    if forbidden & set(payload):
        raise R1ContractError("FORBIDDEN_F7_FIELD")
    return {"sealed": True, "payload": copy.deepcopy(payload), "canonical_f7_output_sha256": canonical_sha256(payload)}

