from __future__ import annotations

from pathlib import Path

from .constants import BLOCKED_EXPECTATION_AMBIGUOUS
from .fixture_loader import fixture_inventory
from .stage_ledger import blocked_stage_ledger


def preflight_registered_fixtures(root: Path) -> dict:
    rows = fixture_inventory(root)
    executable = sum(1 for row in rows if row["executable"])
    ambiguous = len(rows) - executable
    gate = BLOCKED_EXPECTATION_AMBIGUOUS if ambiguous else "PREFLIGHT_PASS"
    return {
        "status": "BLOCKED" if ambiguous else "READY",
        "success_criterion": "SUCCESS-B" if ambiguous else "NOT_DECIDED",
        "gate": gate,
        "registered": len(rows),
        "executable": executable,
        "ambiguous": ambiguous,
        "fixture_rows": rows,
        "execution_started": False,
        "favorable_subset_selected": False,
        "replacement_fixtures_created": False,
        "materialization_attempted": False,
        "ht2_runtime_invocations": 0,
        "f7_sealed": False,
        "f8_executed": False,
        "stage_ledger": blocked_stage_ledger(),
        "natural_input_readiness_requestable": False,
        "natural_input_readiness_authorized": False,
    }

