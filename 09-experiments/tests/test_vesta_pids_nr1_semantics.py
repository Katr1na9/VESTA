from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_nr1_semantics.py"
SPEC = importlib.util.spec_from_file_location("nr1_semantics", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def row(index: int, memtotal: int, boot: str) -> dict:
    return {"probe_index": index, "boot_id": boot, "memtotal_bytes": memtotal, "swaptotal_bytes": MODULE.TARGET_SWAP_BYTES, "config_sha256_before": "a", "config_sha256_after": "a", "forbidden_orthrus_process_observed": False, "delta_requested_minus_memtotal_bytes": MODULE.TARGET_MEMORY_BYTES - memtotal}


def prepare(tmp_path: Path, values: list[int], duplicate_boot: bool = False) -> None:
    (tmp_path / "probe_protocol_freeze.json").write_text(json.dumps({"status": "FROZEN_OUTCOME_BLIND"}))
    rows = [row(i + 1, value, "same" if duplicate_boot else f"boot-{i}") for i, value in enumerate(values)]
    (tmp_path / "memtotal_vs_requested_probe_table.json").write_text(json.dumps({"rows": rows}))


def test_stable_exact_freezes_contract(tmp_path: Path) -> None:
    prepare(tmp_path, [25199000000] * 5)
    assert MODULE.finalize(tmp_path) == 0
    report = json.loads((tmp_path / "delta_stability_report.json").read_text())
    assert report["delta_stability_class"] == "STABLE"


def test_bounded_stable_freezes_contract(tmp_path: Path) -> None:
    prepare(tmp_path, [25199000000, 25199004096, 25199008192, 25199000000, 25199004096])
    assert MODULE.finalize(tmp_path) == 0
    report = json.loads((tmp_path / "delta_stability_report.json").read_text())
    assert report["delta_stability_class"] == "BOUNDED_STABLE"


def test_contract_uses_predeclared_margin(tmp_path: Path) -> None:
    values = [25199000000, 25199004096, 25199008192, 25199000000, 25199004096]
    prepare(tmp_path, values)
    MODULE.finalize(tmp_path)
    contract = json.loads((tmp_path / "resource_reaffirmation_contract_v0.2.json").read_text())
    deltas = [MODULE.TARGET_MEMORY_BYTES - value for value in values]
    assert contract["required_delta_lower_bytes_inclusive"] == min(deltas) - MODULE.CONTRACT_MARGIN_BYTES
    assert contract["required_delta_upper_bytes_inclusive"] == max(deltas) + MODULE.CONTRACT_MARGIN_BYTES


def test_unstable_does_not_freeze_contract(tmp_path: Path) -> None:
    prepare(tmp_path, [25199000000, 25199000000 - MODULE.BOUNDED_STABLE_RANGE_BYTES - 1, 25199000000, 25199000000, 25199000000])
    assert MODULE.finalize(tmp_path) == 2
    contract = json.loads((tmp_path / "resource_reaffirmation_contract_v0.2.json").read_text())
    assert contract["frozen"] is False


def test_duplicate_boot_is_inconclusive(tmp_path: Path) -> None:
    prepare(tmp_path, [25199000000] * 5, duplicate_boot=True)
    assert MODULE.finalize(tmp_path) == 2
    report = json.loads((tmp_path / "delta_stability_report.json").read_text())
    assert report["delta_stability_class"] == "INCONCLUSIVE"


def test_parse_meminfo_uses_binary_kib() -> None:
    parsed = MODULE.parse_meminfo("MemTotal: 2 kB\nSwapTotal: 3 kB\n")
    assert parsed == {"MemTotal": 2048, "SwapTotal": 3072}
