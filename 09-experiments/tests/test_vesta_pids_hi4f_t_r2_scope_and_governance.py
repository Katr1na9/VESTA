import json
from pathlib import Path

import pytest

from vesta_pids_hi4f_t_r2.constants import REQUIRED_TDD_IDS, REQUIRED_LINT_IDS


ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("tdd_id", [f"T{i:03d}" for i in range(1, 116)])
def test_all_mandatory_tdd_obligations_registered(tdd_id):
    assert tdd_id in REQUIRED_TDD_IDS


def test_governance_frozen_before_runtime():
    path = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-v0.1.json"
    governance = json.loads(path.read_text(encoding="utf-8"))
    assert governance["results_observed_before_governance_freeze"] is False
    assert governance["runtime_authority"]["f8"] == "FORBIDDEN"
    assert governance["forbidden"]["ground_truth"] is True


@pytest.mark.parametrize("lint_id", sorted(REQUIRED_LINT_IDS))
def test_required_lint_ids_registered(lint_id):
    assert lint_id.startswith("HI4F-T-R2-")

