from __future__ import annotations

import json
from pathlib import Path

from vesta_pids_ne2r1_a0 import (
    BLOCK_GATE,
    REQUIRED_COMPONENTS,
    a0_snapshot,
    build_base,
    owner_attestation,
    stack_census,
    validate_pins,
)
from vesta_pids_ne2r1_independent_verifier import verify


REPO = Path(__file__).resolve().parents[2]


def test_required_component_domain_is_exact() -> None:
    assert REQUIRED_COMPONENTS == [
        "OS", "PYTHON", "JAVA", "POSTGRESQL", "CUDA", "PYTORCH",
        "TORCH_GEOMETRIC", "GENSIM", "SEED_POLICY", "CADETS_E3_ASSETS", "A6_CHECKPOINT",
    ]


def test_owner_attempt_is_not_success_evidence() -> None:
    row = owner_attestation()
    assert row["frozen_before_a0_reprobe"] is True
    assert row["attestation_is_not_evidence_of_firmware_success"] is True
    assert row["owner_attempt_timestamp"] == "NOT_PROVIDED_IN_WORK_ORDER"


def test_a0_firmware_failure_has_stop_priority() -> None:
    row = a0_snapshot()
    assert row["cpu"]["VirtualizationFirmwareEnabled"] is False
    assert row["computer_system"]["HypervisorPresent"] is False
    assert row["current_admin_token_available"] is False
    assert row["decision"] == BLOCK_GATE
    assert row["first_triggered_stop_rule"] == "VirtualizationFirmwareEnabled == false"


def test_unprivileged_feature_state_remains_not_probeable() -> None:
    row = a0_snapshot()
    assert row["wsl_optional_component"]["status"] == "NOT_PROBEABLE"
    assert row["virtual_machine_platform"]["status"] == "NOT_PROBEABLE"
    assert row["windows"]["owner_attempt_precedes_boot"] == "NOT_PROBEABLE_NO_OWNER_ATTEMPT_TIMESTAMP"


def test_census_uses_only_three_state_vocabulary() -> None:
    census = stack_census()
    statuses = [row["status"] for row in census["rows"]]
    assert len(statuses) == 11
    assert set(statuses) <= {"PASS", "UNSATISFIED", "NOT_PROBEABLE"}
    assert statuses.count("UNSATISFIED") == 1
    assert statuses.count("NOT_PROBEABLE") == 10


def test_host_assets_are_not_target_satisfaction() -> None:
    census = stack_census()
    assert census["n_pass"] == 0
    assert census["phase_b_started"] is False
    assert all(row["target_reachable"] is False for row in census["rows"])


def test_entry_pins_and_ne2_plan_match() -> None:
    report = validate_pins(REPO)
    assert report["all_match"] is True
    assert report["n_mismatch"] == 0


def test_build_is_deterministic_and_independently_verifiable(tmp_path: Path) -> None:
    a = tmp_path / "a"
    b = tmp_path / "b"
    build_base(REPO, a)
    build_base(REPO, b)
    names = sorted(path.name for path in a.iterdir() if path.is_file())
    assert names == sorted(path.name for path in b.iterdir() if path.is_file())
    for name in names:
        assert (a / name).read_bytes() == (b / name).read_bytes()
    result = verify(a)
    assert result["status"] == "MATCH"
    summary = json.loads((a / "provisioning_execution_summary.json").read_text(encoding="utf-8"))
    assert summary["host_changes_applied"] is False
    assert summary["network_install_performed"] is False
    assert summary["phase_b_started"] is False

