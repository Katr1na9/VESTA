from __future__ import annotations

import copy

from .ht2_output_validator import validate_ht2_result
from .ht2_runtime_adapter import invoke_exact_ht2
from .integration_contract import assert_exact_f6_batch
from .no_backflow_verifier import compare_protected_artifacts
from .pre_ht2_sealer import seal_track_f
from .stage_ledger import blocked_stage_ledger
from .track_f_core_adapter import invoke_exact_track_f


def run_integration(raw_input: dict, *, charter_bundle: dict, ht1_semantics_manifest: dict) -> dict:
    track_f = invoke_exact_track_f(raw_input, charter_bundle=charter_bundle)
    pre = seal_track_f(track_f)
    exact_batch = copy.deepcopy(track_f["ht2_batch_input"])
    exact = assert_exact_f6_batch(exact_batch, track_f["ht2_batch_input"])
    ht2 = invoke_exact_ht2(exact_batch, ht1_semantics_manifest=ht1_semantics_manifest)
    no_backflow = compare_protected_artifacts(pre["protected"], {field: track_f[field] for field in pre["protected"]})
    return {"track_f_output": track_f, "pre_ht2_seal": pre, "f6_exactness": exact, "ht2_invocation": ht2, "ht2_validation": validate_ht2_result(ht2), "no_backflow": no_backflow, "stage_ledger": blocked_stage_ledger() if not ht2["accepted"] else {}, "f7_output": None}
