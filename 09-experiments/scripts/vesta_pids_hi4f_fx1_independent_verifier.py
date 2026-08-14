from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--result-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = Path(args.root)
    result = Path(args.result_dir)
    output = Path(args.output)
    entry = load(result / "entry_pin_validation.json")
    authority = load(result / "fixture_materialization_field_authority_registry.json")
    gate = load(result / "vesta_pids_hi4f_fx1_gate_decision.json")
    history = load(result / "historical_fixture_source_manifest.json")
    expected = load(result / "historical_expected_outcome_hash.json")
    j01 = load(result / "j01_immutability_anchor.json")
    status = load(result / "j02_j20_materialization_status.json")
    tests = load(result / "test_report.json")
    regression = load(result / "authorized_regression_report.json")
    downstream = load(result / "downstream_authorization_fence.json")
    hist_root = root / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1"
    current = [{"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in sorted(p for p in hist_root.rglob("*") if p.is_file())]
    old_gov = load(root / "09-experiments/governance/gate2-vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-v0.1.json")
    checks = {
        "entry_pins_match": entry["status"] == "MATCH" and all(row["status"] == "MATCH" for row in entry["package_manifests"] + entry["direct_pins"]),
        "historical_bytes_match": hashlib.sha256(canonical(current)).hexdigest() == history["manifest_sha256"],
        "expected_registry_match": hashlib.sha256(canonical(old_gov["fixture_registry"])).hexdigest() == expected["canonical_registry_sha256"],
        "j01_match": sha(hist_root / "J01_complete_single/fixture.json") == j01["sha256"] == j01["expected_sha256"],
        "two_critical_ambiguities": authority["critical_ambiguity_count"] == 2,
        "j16_ambiguous": any(row["fixture_id"].startswith("J16_") and row["disposition"] == "AMBIGUOUS_MATERIALIZATION_CRITICAL" for row in authority["rows"]),
        "j17_ambiguous": any(row["fixture_id"].startswith("J17_") and row["disposition"] == "AMBIGUOUS_MATERIALIZATION_CRITICAL" for row in authority["rows"]),
        "no_partial_materialization": status["materialized"] == 0 and status["required"] == 19 and status["status"] == "BLOCKED_NO_PARTIAL_FREEZE",
        "no_r2_fixture_dir": not (root / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_R2_EXECUTABLE_SYNTHETIC_FIXTURES_v0.1").exists(),
        "success_b_gate": gate["SUCCESS_CRITERION"] == "SUCCESS-B" and gate["VESTA_PIDS_HI4F_FX1_GATE"] == "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS",
        "r2_not_requestable": not gate["HI4F_T_R2_REQUESTABLE"],
        "r2_not_authorized": not downstream["HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT"],
        "no_runtime": not gate["TRACK_F_INTEGRATION_RUNTIME_EXECUTED"] and not gate["C1_LIVE_ALIGNMENT_EXECUTED"] and not gate["HT2_INTEGRATION_RUNTIME_EXECUTED"],
        "no_forbidden_data": gate["N_NATURAL_RECORDS_READ"] == gate["N_CADETS_E3_RECORDS_READ"] == gate["N_GROUND_TRUTH_DATA_RECORDS_READ"] == gate["N_U5_RECORDS_READ"] == 0,
        "tests_green": tests["status"] == "PASS" and tests["green"]["failed"] == 0,
        "regression_pass": regression["status"] == "PASS" and regression["total_passed"] == 128,
    }
    report = {
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
        "checks": checks,
        "issuer_module_imported": False,
        "track_f_runtime_imported": False,
        "c1_runtime_imported": False,
        "ht2_runtime_imported": False,
        "runtime_invocations": 0,
        "natural_data_read": False,
        "cadets_e3_read": False,
        "ground_truth_read": False,
        "u5_read": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(canonical(report))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
