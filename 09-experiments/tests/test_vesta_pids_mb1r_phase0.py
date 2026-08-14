from __future__ import annotations

import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "vesta_pids_mb1r_phase0.py"
SPEC = importlib.util.spec_from_file_location("mb1r_phase0", SCRIPT)
assert SPEC and SPEC.loader
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


def test_binding_pin_and_surfaces_are_frozen() -> None:
    assert M.BINDING_SHA == "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
    assert M.MU1_SURFACE.endswith("v0.1")
    assert M.EXTENDED_SURFACE.endswith("PLUS_IDENTITY_v0.1")


def test_phase0_does_not_load_runtime_assets() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    assert "torch" not in source
    assert "results.pth" not in source
    assert "arm_n_orthrus_reconstruction_output_seal.json" in source
    assert "RUNTIME_OUTPUT_EXISTS_BEFORE_PHASE0" in source


def test_identity_binding_is_projection_only() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    assert "POST_MECHANISM_OUTPUT_IDENTITY_PROJECTION_AND_NB1_JOIN_ONLY" in source
    assert '"binding_may_control_poi": False' in source
    assert '"binding_may_control_traversal": False' in source
    assert '"binding_may_control_score": False' in source


def test_all_runtime_counters_are_zero_at_freeze() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    assert '"runtime_invocations_at_freeze": {"arm_n": 0, "arm_v": 0, "evaluator": 0}' in source
