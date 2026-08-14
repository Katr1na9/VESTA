from __future__ import annotations

from .j16_mutant_runner import run_j16
from .j17_mutant_runner import run_j17
from .j18_post_ht2_mutation_runner import run_j18
from .result_types import R2ContractError


def run_special_action(fixture_id: str, source: dict, contract: dict) -> dict:
    if fixture_id == "J16_ht2_batch_rejection":
        return run_j16(source, contract)
    if fixture_id == "J17_unknown_boundary_field":
        return run_j17(source, contract)
    if fixture_id == "J18_post_ht2_mutation_rejected":
        return run_j18(source, contract)
    raise R2ContractError("BLOCKED_SPECIAL_ACTION_CONTRACT_RUNTIME_INCOMPATIBILITY", detail=fixture_id)

