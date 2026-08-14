from __future__ import annotations

import argparse
import json
from pathlib import Path

from vesta_pids_hi4f_fx1_a1.authority_validator import validate_j16_authority, validate_j17_authority
from vesta_pids_hi4f_fx1_a1.downstream_composition_validator import validate_composition
from vesta_pids_hi4f_fx1_a1.mutant_contract_validator import validate_mutant_contract


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", required=True)
    args = parser.parse_args()
    result = Path(args.result_dir)
    load = lambda name: json.loads((result / name).read_text(encoding="utf-8"))
    checks = {
        "j16": validate_j16_authority(load("j16_owner_action_stage_authority_v1.json"))["status"] == "PASS",
        "j17": validate_j17_authority(load("j17_owner_injection_stage_authority_v1.json"))["status"] == "PASS",
        "mutant": not validate_mutant_contract(load("fixture_boundary_test_mutant_contract_v1.json")),
        "composition": not validate_composition(load("future_fx1_r_authority_composition_contract.json")),
    }
    print(json.dumps({"status": "PASS" if all(checks.values()) else "FAIL", "checks": checks}, sort_keys=True, separators=(",", ":")))
    return 0 if all(checks.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
