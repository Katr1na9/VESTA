from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t.no_backflow_verifier import compare_protected_artifacts


def test_no_backflow_detects_mutation() -> None:
    before = {"raw_hypotheses": [{"id": "h"}], "selected_subgraph": {"id": "s"}, "cost_counters": {"x": 1}}
    assert compare_protected_artifacts(before, copy.deepcopy(before))["status"] == "PASS"
    after = copy.deepcopy(before)
    after["cost_counters"]["x"] = 2
    assert compare_protected_artifacts(before, after)["status"] == "FAIL_HT2_BACKFLOW"
