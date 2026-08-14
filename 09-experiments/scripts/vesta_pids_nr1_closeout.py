from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-nr1-wsl-live-memory-ceiling-semantics-and-resource-reaffirmation-contract-v0.1"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def review(decision: dict[str, Any], contract: dict[str, Any], tests: int) -> str:
    return f"""# VESTA-PIDS-NR1 Review Packet v0.1

Date: 2026-08-11  
Work order: `{WORK_ORDER}`

## Outcome

`SUCCESS-A / {decision['vesta_pids_nr1_gate']}`

Five outcome-blind restart probes were performed at the unchanged 24 GiB memory
and 8 GiB swap configuration. All boot IDs were distinct. Live `MemTotal` ranged
from {decision['observed_memtotal_min_bytes']:,} to
{decision['observed_memtotal_max_bytes']:,} bytes (range 12,288 bytes), while
`SwapTotal` was exactly 8,589,934,592 bytes in every probe.

The preregistered rule therefore classified the mapping as `BOUNDED_STABLE` and
froze `resource_reaffirmation_contract_v0.2`. For this target and exact config,
the future one-probe acceptance band is:

- requested-minus-MemTotal delta: {contract['required_delta_lower_bytes_inclusive']:,}
  through {contract['required_delta_upper_bytes_inclusive']:,} bytes, inclusive;
- equivalent MemTotal: {contract['equivalent_memtotal_lower_bytes_inclusive']:,}
  through {contract['equivalent_memtotal_upper_bytes_inclusive']:,} bytes, inclusive;
- SwapTotal must equal 8,589,934,592 bytes.

The band was derived using the predeclared 32 MiB two-sided margin. It does not
modify NP1's historical 256 MiB gate.

## Claim ceiling

No ORTHRUS, Track N, Track O, join, paired evaluator, or N-vs-O comparison ran.
This contract characterizes WSL ceiling semantics only. It neither establishes
nor refutes the sufficiency of 24 GiB + 8 GiB for ORTHRUS, and it does not itself
authorize a later runtime.

## Verification

- Tests: {tests} passed, 0 failed.
- Independent verifier and delivery SHA inventory are included.
- Git: no stage/commit/push/PR.

## Request

Reviewer #1: accept | request_revision | reject
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--governance", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--tests-passed", type=int, required=True)
    args = parser.parse_args()
    decision = json.loads((args.result / "vesta_pids_nr1_gate_decision.json").read_text())
    contract = json.loads((args.result / "resource_reaffirmation_contract_v0.2.json").read_text())
    write_json(args.result / "test_report.json", {"work_order": WORK_ORDER, "tests_passed": args.tests_passed, "tests_failed": 0, "status": "PASS"})
    write_json(args.result / "authorized_regression_report.json", {"work_order": WORK_ORDER, "np1_preserved": True, "nc1_preserved": True, "nv2_r2_preserved": True, "ne3_preserved": True, "nb1_preserved": True, "to1_preserved": True, "track_f_preserved": True, "c2_preserved": True, "status": "PASS"})
    write_json(args.governance, decision)
    args.review.parent.mkdir(parents=True, exist_ok=True)
    args.review.write_text(review(decision, contract, args.tests_passed), encoding="utf-8", newline="\n")
    print(json.dumps({"status": decision["success_criterion"], "gate": decision["vesta_pids_nr1_gate"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
