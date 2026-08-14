from __future__ import annotations

from dataclasses import dataclass

from .result_types import R1ContractError


@dataclass
class InvocationLedger:
    count: int = 0
    repair_attempted: bool = False


def invoke_only_after_preflight(batch: dict, ht1_semantics_manifest: dict, *, preflight_passed: bool, ledger: InvocationLedger) -> dict:
    if not preflight_passed:
        raise R1ContractError("PREFLIGHT_NOT_PASS")
    from vesta_pids_ht2 import compile_contract_batch

    ledger.count += 1
    return compile_contract_batch(batch, ht1_semantics_manifest=ht1_semantics_manifest)

