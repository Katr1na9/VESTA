from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t.integration_contract import assert_exact_f6_batch
from vesta_pids_hi4f_t.result_types import IntegrationError


def test_exact_f6_batch_rejects_any_repair() -> None:
    batch = {"requested_operations": ["COMPILE_INVESTIGATION_SLOTS", "COMPILE_TRACE_HYPOTHESES"]}
    sealed = copy.deepcopy(batch)
    assert_exact_f6_batch(batch, sealed)
    changed = copy.deepcopy(batch)
    changed["requested_operations"] = ["COMPILE_SLOTS"]
    with pytest.raises(IntegrationError, match="F6_BATCH_MUTATION_OR_REPAIR"):
        assert_exact_f6_batch(changed, sealed)
