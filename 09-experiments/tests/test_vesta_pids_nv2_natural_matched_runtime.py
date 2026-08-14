from __future__ import annotations

import json
from pathlib import Path

import pytest

from vesta_pids_nv2_natural_matched_runtime import (
    classify_track_o_natural_preflight,
    freeze_phase0,
    validate_pins,
)


ROOT = Path(__file__).resolve().parents[2]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_validate_pins_rejects_one_byte_drift(tmp_path: Path) -> None:
    pinned = tmp_path / "pinned.json"
    pinned.write_text('{"fixed":true}\n', encoding="utf-8")
    expected = "7f1b12f3f430d94c7858588ae9cc5766b50ca549202df12786a1a371b58e6370"
    assert validate_pins(tmp_path, {"PIN": ("pinned.json", expected)})["status"] == "MATCH"
    pinned.write_text('{"fixed":false}\n', encoding="utf-8")
    report = validate_pins(tmp_path, {"PIN": ("pinned.json", expected)})
    assert report["status"] == "MISMATCH"
    assert report["n_mismatch"] == 1


def test_phase0_freezes_whole_unit_metrics_budgets_and_order_before_runtime(tmp_path: Path) -> None:
    out = tmp_path / "nv2"
    freeze_phase0(ROOT, out)
    protocol = load(out / "execution_protocol_freeze.json")
    order = load(out / "arm_launch_order_and_hardware_contract.json")
    blind = load(out / "outcome_blind_attestation.json")
    assert protocol["unit_id"] == "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
    assert protocol["member_graph_partitions"] == ["graph_6", "graph_11", "graph_12", "graph_13"]
    assert protocol["primary_metrics"] == [
        "paired_output_status",
        "paired_reconstruction_identity_overlap",
        "attack_node_precision_recall",
        "attack_edge_precision_recall",
    ]
    assert protocol["wall_clock_seconds_per_arm"] == 86400
    assert order["launch_order"] == [
        "TRACK_O_NATURAL_EXECUTABILITY_PREFLIGHT",
        "TRACK_N_OFFICIAL_NATURAL_RUNTIME",
        "TRACK_O_NATURAL_RUNTIME",
        "DUAL_OUTPUT_JOIN",
        "COMMON_EVALUATOR",
    ]
    assert blind["comparative_scores_observed_before_freeze"] is False
    assert blind["track_n_runtime_invocations_before_freeze"] == 0
    assert blind["track_o_runtime_invocations_before_freeze"] == 0


@pytest.mark.parametrize(
    ("implemented", "adapter", "entrypoints", "expected"),
    [
        (False, "DRY_BIND_VALIDATED", [], "BLOCKED_TRACK_O_NATURAL_RUNTIME_NOT_EXECUTABLE"),
        (True, "DRY_BIND_VALIDATED", ["natural.py"], "BLOCKED_TRACK_O_NATURAL_RUNTIME_NOT_EXECUTABLE"),
        (True, "NATURAL_RUNTIME_EXECUTABLE", ["natural.py"], "PASS_TRACK_O_NATURAL_RUNTIME_EXECUTABLE"),
    ],
)
def test_track_o_preflight_requires_both_implementation_and_natural_adapter(
    implemented: bool, adapter: str, entrypoints: list[str], expected: str
) -> None:
    report = classify_track_o_natural_preflight(
        op1_track_o_implemented=implemented,
        nb1_adapter_status=adapter,
        executable_entrypoints=[],
    )
    assert report["decision"] == expected
    assert report["synthetic_substitution_used"] is False


def test_track_o_preflight_rejects_declared_ready_without_real_entrypoint() -> None:
    report = classify_track_o_natural_preflight(
        op1_track_o_implemented=True,
        nb1_adapter_status="NATURAL_RUNTIME_EXECUTABLE",
        executable_entrypoints=[],
    )
    assert report["decision"] == "BLOCKED_TRACK_O_NATURAL_RUNTIME_NOT_EXECUTABLE"
    assert report["reason"] == "NO_NATURAL_CADETS_E3_EXECUTABLE_ENTRYPOINT"
