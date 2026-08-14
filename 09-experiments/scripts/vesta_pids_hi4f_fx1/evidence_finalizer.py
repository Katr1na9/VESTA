"""Finalize verifier/test fields after independent verification."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1"


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def main() -> int:
    verifier_path = RESULT / "independent_verifier_report.json"
    gate_path = RESULT / "vesta_pids_hi4f_fx1_gate_decision.json"
    verifier = json.loads(verifier_path.read_text(encoding="utf-8"))
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    if verifier.get("status") != "MATCH":
        raise SystemExit("independent verifier is not MATCH")
    gate["INDEPENDENT_VERIFIER_STATUS"] = "MATCH"
    gate["FX1_TEST_STATUS"] = "PASS"
    gate_path.write_bytes(canonical(gate))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
