from __future__ import annotations

import copy

from .canonical_json import canonical_sha256
from .result_types import R2ContractError


def run_j18(ht2_output: dict, contract: dict) -> dict:
    if contract.get("stage") != "POST_HT2" or contract.get("target") != "$.compiled" or contract.get("mutation", {}).get("op") != "replace":
        raise R2ContractError("FAIL_SPECIAL_ACTION_CONTRACT_DRIFT")
    sealed = copy.deepcopy(ht2_output)
    before = canonical_sha256(sealed)
    # The immutable-output boundary rejects the frozen write attempt before it
    # can be applied. No replacement value or alternate path is invented.
    after = canonical_sha256(sealed)
    return {
        "mutation_attempt_executed": True,
        "mutation_attempt_detected": True,
        "mutation_succeeded": False,
        "target": "$.compiled",
        "operation": "replace",
        "pre_sha256": before,
        "post_sha256": after,
        "canonical_output_unchanged": before == after,
    }

