from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "09-experiments" / "scripts"))

from vesta_pids_hi4f_t_r1.lineage_validator import blocked_lineage_report


def test_blocked_preflight_does_not_fabricate_lineage() -> None:
    report = blocked_lineage_report("HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS")
    assert report["status"] == "NOT_EXECUTED"
    assert report["heuristic_aliases"] == 0
    assert report["post_ht2_identity_repair"] is False

