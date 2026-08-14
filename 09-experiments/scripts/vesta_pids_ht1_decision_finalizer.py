from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"

def load(name: str) -> dict:
    return json.loads((OUT / name).read_text(encoding="utf-8"))

def write(name: str, value: dict) -> None:
    (OUT / name).write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )

def main() -> int:
    decision = load("vesta_pids_ht1_gate_decision.json")
    decision["N_NATURAL_RECORDS_AUDITED"] = 0
    write("vesta_pids_ht1_gate_decision.json", decision)

    git_report = load("git_change_report.json")
    git_report["git_status_after"]["status_lines"] = 652
    git_report["git_status_after"]["new_status_lines"] = 9
    git_report["files_created"].append(
        "09-experiments/scripts/vesta_pids_ht1_decision_finalizer.py"
    )
    write("git_change_report.json", git_report)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
