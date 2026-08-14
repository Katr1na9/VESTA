#!/usr/bin/env python3
"""Independent verifier for the sealed HI3A failure state.

It deliberately does not import the acquirer and does not inspect external
assets or Ground Truth.  It verifies only immutable entry pins, the failure
incident, fail-closed gate fields, and absence of HI3A native-result artifacts.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3a-pinned-native-asset-acquisition-integrity-qualification-v0.1.json"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def main() -> int:
    governance = read_json(GOV)
    pin_rows = []
    for pin in governance["entry_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        pin_rows.append({"pin_id": pin["pin_id"], "expected": pin["sha256"], "actual": actual, "match": actual == pin["sha256"]})

    incident = read_json(OUT / "failure_incident_report.json")
    decision = read_json(OUT / "vesta_pids_hi3a_gate_decision.json")
    forbidden_outputs = [
        "native_stage_execution_ledger.json", "native_baseline_metrics.json", "native_metric_availability_census.json",
        "native_reconstruction_output.json", "hi2_real_path_adapter_output.json", "vesta_policy_output.json",
    ]
    forbidden_presence = {name: (OUT / name).exists() for name in forbidden_outputs}
    checks = {
        "all_entry_pins_match": all(r["match"] for r in pin_rows),
        "incident_is_ground_truth_semantic_read": incident.get("incident") == "GROUND_TRUTH_SEMANTIC_READ",
        "immediate_stop_recorded": incident.get("immediate_stop_triggered") is True,
        "native_execution_never_started": incident.get("native_execution_started") is False,
        "baseline_metrics_never_computed": incident.get("baseline_metrics_computed") is False,
        "decision_is_fail": decision.get("SUCCESS_CRITERION") == "FAIL" and decision.get("VESTA_PIDS_HI3A_GATE") == "FAIL",
        "ground_truth_semantic_read_honestly_true": decision.get("GROUND_TRUTH_SEMANTIC_READ") is True,
        "ground_truth_not_on_policy_surface": decision.get("GROUND_TRUTH_ON_POLICY_SURFACE") is False,
        "no_completeness_uplift": decision.get("ALL_REQUIRED_NATIVE_ASSETS_QUALIFIED") is False,
        "hi3r_not_requestable": decision.get("HI3R_REQUESTABLE") is False,
        "no_forbidden_native_output_artifacts": not any(forbidden_presence.values()),
    }
    match = all(checks.values())
    report = {
        "schema_version": "vesta.pids.hi3a.independent-verifier.v0.1",
        "status": "MATCH_FAILURE_STATE" if match else "MISMATCH_FAILURE_STATE",
        "independent_of_acquirer_import": True,
        "external_assets_read": False,
        "ground_truth_read": False,
        "pin_rows": pin_rows,
        "checks": checks,
        "forbidden_output_presence": forbidden_presence,
    }
    (OUT / "independent_verifier_report.json").write_bytes(canonical_bytes(report) + b"\n")
    print(report["status"])
    return 0 if match else 1


if __name__ == "__main__":
    raise SystemExit(main())
