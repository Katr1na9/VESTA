from __future__ import annotations

import json
from pathlib import Path

from .constants import BLOCKED_EXPECTATION_AMBIGUOUS
from .result_types import R1ContractError


def assert_c1_mandatory(c1_applied: bool) -> None:
    if not c1_applied:
        raise R1ContractError("C1_ALIGNMENT_BYPASS")


def classify_fixture_readiness(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    executable = path.name == "fixture.json" and all(key in payload for key in ("detector_artifacts", "evidence_graph", "input_provenance"))
    return {"path": path.as_posix(), "executable": executable, "status": "READY" if executable else BLOCKED_EXPECTATION_AMBIGUOUS, "materialization_attempted": False}


def invoke_frozen_c1(source_batch: dict, *, preflight_passed: bool) -> dict:
    if not preflight_passed:
        raise R1ContractError("PREFLIGHT_NOT_PASS")
    from vesta_pids_hi4f_c1 import align_requested_operations
    from vesta_pids_hi4f_c1.constants import ALIGNMENT_REGISTRY, FULL_PROFILE, HT2_OPERATION_CONTRACT

    return align_requested_operations(source_batch, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)

