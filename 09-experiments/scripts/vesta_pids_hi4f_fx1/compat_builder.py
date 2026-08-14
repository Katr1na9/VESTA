"""Schema-compatibility entry point for the FX1 delivery builder.

The historical HI4F-T gate predates the uppercase decision-block convention.
This adapter exposes read-only aliases and does not alter the frozen source.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import vesta_pids_hi4f_fx1_build_delivery as implementation

_load = implementation.load


def compatible_load(path: Path):
    value = _load(path)
    if path.name == "vesta_pids_hi4f_t_gate_decision.json" and "success_criterion" in value:
        value = dict(value)
        value["SUCCESS_CRITERION"] = value["success_criterion"]
        value["VESTA_PIDS_HI4F_T_GATE"] = value["vesta_pids_hi4f_t_gate"]
    return value


implementation.load = compatible_load


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["build", "finalize", "seal"])
    parser.add_argument("--passed", type=int, default=58)
    args = parser.parse_args()
    if args.command == "build":
        implementation.build_base()
    elif args.command == "finalize":
        implementation.finalize_green(args.passed)
    else:
        implementation.seal()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
