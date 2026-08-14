from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


CLOSEOUT = load_module("ns2_closeout", ROOT / "09-experiments/scripts/vesta_pids_ns2_closeout.py")
APPLY = load_module("ns2_apply", ROOT / "09-experiments/scripts/vesta_pids_ns2_apply_platform_stabilization.py")


def eligible_evidence() -> dict:
    return {
        "pins": {"status": "MATCH", "n_mismatch": 0},
        "outcome": {"status": "PASS_OUTCOME_BLIND_FREEZE"},
        "selected": {"status": "FROZEN"},
        "application": {"status": "PASS", "only_frozen_measures_applied": True, "branch_a_memory_swap_increase_applied": False},
        "reaffirm": {"platform_reaffirmed": True},
        "contract_result": {"contract_reaffirmed": True},
        "smoke": {"status": "PASS"},
        "smoke_contract": {"contract_reaffirmed": True},
        "rollback": {"invoked": False},
        "config_text": CLOSEOUT.EXPECTED_CONFIG,
    }


def test_requestability_requires_all_frozen_gates() -> None:
    verdict = CLOSEOUT.evaluate(eligible_evidence())
    assert verdict["requestable"] is True
    assert verdict["success_criterion"] == "SUCCESS-A"


def test_failed_reaffirmation_blocks_requestability() -> None:
    value = eligible_evidence()
    value["reaffirm"]["platform_reaffirmed"] = False
    verdict = CLOSEOUT.evaluate(value)
    assert verdict["requestable"] is False
    assert verdict["success_criterion"] == "SUCCESS-B"


def test_rollback_blocks_requestability() -> None:
    value = eligible_evidence()
    value["rollback"]["invoked"] = True
    assert CLOSEOUT.evaluate(value)["requestable"] is False


def test_branch_a_capacity_is_excluded() -> None:
    value = eligible_evidence()
    value["application"]["branch_a_memory_swap_increase_applied"] = True
    assert CLOSEOUT.evaluate(value)["requestable"] is False


def test_v03_exact_config_adds_only_non_capacity_keys() -> None:
    assert CLOSEOUT.EXPECTED_CONFIG == "[wsl2]\nmemory=24GB\nswap=8GB\nvmIdleTimeout=2147483647\nguiApplications=false\n"


def test_v03_preserves_parent_numeric_bounds() -> None:
    parent = json.loads((ROOT / "09-experiments/results/VESTA_PIDS_NR1_WSL_LIVE_MEMORY_CEILING_SEMANTICS_AND_RESOURCE_REAFFIRMATION_CONTRACT_v0.1/resource_reaffirmation_contract_v0.2.json").read_text(encoding="utf-8"))
    child = json.loads((RESULT / "resource_reaffirmation_contract_v0.3.json").read_text(encoding="utf-8"))
    for key in ["requested_memory_bytes", "requested_swap_bytes", "equivalent_memtotal_lower_bytes_inclusive", "equivalent_memtotal_upper_bytes_inclusive", "required_delta_lower_bytes_inclusive", "required_delta_upper_bytes_inclusive"]:
        assert child[key] == parent[key]
    assert child["memory_or_swap_capacity_changed_from_parent"] is False


def test_contract_probe_requires_exact_config_and_bounds() -> None:
    contract = json.loads((RESULT / "resource_reaffirmation_contract_v0.3.json").read_text(encoding="utf-8"))
    after = {
        "wsl": {"meminfo": {"values_kib": {"MemTotal": 24608400, "SwapTotal": 8388608}}},
        "wslconfig": {"content_base64": __import__("base64").b64encode(APPLY.EXPECTED_AFTER).decode("ascii")},
    }
    report = APPLY.contract_result(after, contract)
    assert report["contract_reaffirmed"] is True
    assert report["memory_or_swap_capacity_increased"] is False


def test_wsl_mixed_stream_decoder() -> None:
    text = "WSL 版本: 2.7.11.0\r\n"
    assert APPLY.decode_stream(text.encode("utf-16le")) == text
    assert APPLY.decode_stream(b"active\n") == "active\n"


def test_outcome_blind_freeze_precedes_apply() -> None:
    outcome = json.loads((RESULT / "outcome_blind_attestation.json").read_text(encoding="utf-8"))
    assert outcome["current_wslconfig_observed_before_freeze"] is False
    assert outcome["platform_apply_outcome_observed_before_freeze"] is False


def test_smoke_is_narrow_and_zero_official_runtime() -> None:
    smoke = json.loads((RESULT / "stability_smoke_report.json").read_text(encoding="utf-8"))
    assert smoke["status"] == "PASS"
    assert len(smoke["restart_cycles"]) == 2
    assert smoke["idle_hold"]["duration_seconds"] == 75
    assert smoke["official_track_n_survivability_invocations"] == 0
    assert smoke["track_o_invocations"] == 0


def test_idle_hold_retains_same_boot() -> None:
    smoke = json.loads((RESULT / "stability_smoke_report.json").read_text(encoding="utf-8"))
    assert smoke["idle_hold"]["boot_id_before"] == smoke["idle_hold"]["boot_id_after"]
    assert smoke["idle_hold"]["same_boot_after_hold"] is True


def test_runtime_scripts_do_not_invoke_official_orthrus() -> None:
    sources = "\n".join((ROOT / path).read_text(encoding="utf-8") for path in [
        "09-experiments/scripts/vesta_pids_ns2_apply_platform_stabilization.py",
        "09-experiments/scripts/vesta_pids_ns2_stability_smoke.py",
    ])
    assert "src/orthrus.py" not in sources
    assert "PYTHONHASHSEED=0 python" not in sources
