from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_module(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PHASE0 = load_module("va1_phase0_test", "09-experiments/scripts/vesta_pids_va1_phase0.py")
RUNTIME = load_module("va1_runtime_test", "09-experiments/scripts/vesta_pids_va1_runtime.py")
VERIFY = load_module("va1_verifier_test", "09-experiments/scripts/vesta_pids_va1_independent_verifier.py")


def test_phase0_authority_is_query_scoped_not_reality_unique(tmp_path: Path) -> None:
    PHASE0.phase0(ROOT, tmp_path)
    value = json.loads((tmp_path / "query_scoped_cardinality_authority.json").read_text(encoding="utf-8"))
    assert value["answer_cardinality"] == "AT_MOST_ONE"
    assert value["reality_uniqueness_claimed"] is False
    assert value["ground_truth_independent"] is True


def test_phase0_freezes_before_runtime(tmp_path: Path) -> None:
    PHASE0.phase0(ROOT, tmp_path)
    value = json.loads((tmp_path / "phase0_freeze_manifest.json").read_text(encoding="utf-8"))
    assert value["runtime_invocations_at_freeze"] == 0
    assert value["status"] == "FROZEN_PASS"


def test_runtime_helper_canonical_is_deterministic() -> None:
    left = {"b": 2, "a": 1}
    right = {"a": 1, "b": 2}
    assert RUNTIME.canonical(left) == RUNTIME.canonical(right)
    assert RUNTIME.sha_bytes(RUNTIME.canonical(left)) == hashlib.sha256(RUNTIME.canonical(right)).hexdigest()


def test_forbidden_key_scanner_fails_closed() -> None:
    assert VERIFY.forbidden_keys({"safe": 1}) == []
    assert VERIFY.forbidden_keys({"nested": {"y_true": 1}}) == ["$.nested.y_true"]


def test_normalized_dual_run_ignores_only_run_identity() -> None:
    a = {"run_id": "a", "run_sha256": "x", "result": {"n": 1}}
    b = {"run_id": "b", "run_sha256": "y", "result": {"n": 1}}
    assert VERIFY.normalized(a) == VERIFY.normalized(b)
    b["result"]["n"] = 2
    assert VERIFY.normalized(a) != VERIFY.normalized(b)

