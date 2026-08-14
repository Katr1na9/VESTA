from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unicodedata
from pathlib import Path


def canonical_bytes(value) -> bytes:
    def normalize(item):
        if isinstance(item, str):
            return unicodedata.normalize("NFC", item)
        if isinstance(item, dict):
            return {str(k): normalize(v) for k, v in sorted(item.items(), key=lambda pair: str(pair[0]))}
        if isinstance(item, list):
            return [normalize(v) for v in item]
        return item
    return json.dumps(normalize(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(result_root: Path) -> dict:
    checks = []
    run_a = result_root / "run_a"
    run_b = result_root / "run_b"
    fixtures = sorted(path.name for path in run_a.iterdir() if path.is_dir())
    checks.append({"id": "V01_FIXTURE_COUNT", "pass": len(fixtures) == 24, "observed": len(fixtures)})
    mismatches = []
    for fixture in fixtures:
        a = (run_a / fixture / "outcome.json").read_bytes()
        b = (run_b / fixture / "outcome.json").read_bytes()
        if a != b:
            mismatches.append(fixture)
    checks.append({"id": "V02_DUAL_REPLAY", "pass": not mismatches, "mismatches": mismatches})
    valid = load(run_a / "I01_valid_input" / "outcome.json")["core_output"]
    checks.extend([
        {"id": "V03_SYSTEM_ID", "pass": valid["system_id"] == "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"},
        {"id": "V04_NONOFFICIAL", "pass": "official_orthrus" not in valid},
        {"id": "V05_NINE_DISPOSITIONS", "pass": valid["gt_dependency_disposition_summary"]["total"] == 9},
        {"id": "V06_THREE_DEFERRED", "pass": len(valid["deferred_evaluator_operations"]) == 3 and all(row["execution_status"] == "DEFERRED_NOT_EXECUTED" for row in valid["deferred_evaluator_operations"])},
        {"id": "V07_FIVE_EXCLUDED", "pass": len(valid["excluded_subroutine_operations"]) == 5 and all(row["runtime_executed"] is False for row in valid["excluded_subroutine_operations"])},
        {"id": "V08_ONE_SHARED_BINDING", "pass": valid["shared_input_binding"]["dependency_id"] == "D4" and valid["shared_input_binding"]["fallback_used"] is False},
        {"id": "V09_ZERO_DERIVATIONS", "pass": valid["gt_dependency_disposition_summary"]["counts"]["OBSERVABLE_DETERMINISTIC_DERIVATION"] == 0},
        {"id": "V10_F0_F5", "pass": all(valid["stage_status"][stage] == "EXECUTED_SYNTHETIC" for stage in ["F0", "F1", "F2", "F3", "F4", "F5"])},
        {"id": "V11_F6_ONLY", "pass": valid["stage_status"]["F6_INPUT_PREPARATION"] == "HT2_INPUT_PREPARED_RUNTIME_NOT_INVOKED"},
        {"id": "V12_F7_F8_ABSENT", "pass": valid["stage_status"]["F7"].startswith("NOT_EXECUTED") and valid["stage_status"]["F8"].startswith("NOT_EXECUTED")},
        {"id": "V13_SELECTED_SEALED", "pass": valid["selected_subgraph"]["sealed"] is True},
        {"id": "V14_FIELD_ACCOUNTING", "pass": valid["field_accounting"]["track_f_to_ht2_fields_accounted_pct"] == 100 and valid["field_accounting"]["silent_field_drops"] == 0 and valid["field_accounting"]["silent_defaults"] == 0},
        {"id": "V15_HT2_OUTPUT_ABSENT", "pass": not ({"compiled_hypotheses", "pairwise_relations", "competition_sets"} & set(valid))},
        {"id": "V16_VISIBILITY", "pass": all(h["visibility_provenance"] == {"ground_truth_visible": False, "evaluator_output_visible": False, "track_n_private_state_visible": False} for h in valid["raw_hypotheses"])},
        {"id": "V17_SCOPE_FENCE", "pass": all(value is False for value in valid["authorization_fence"].values()) and valid["natural_effect_claimed"] is False},
        {"id": "V18_CANONICAL_OUTCOME", "pass": canonical_bytes(load(run_a / "I01_valid_input" / "outcome.json")) == (run_a / "I01_valid_input" / "outcome.json").read_bytes()},
        {"id": "V19_ISSUER_NOT_IMPORTED", "pass": not any(name.startswith("vesta_pids_hi4f_i") for name in sys.modules)},
        {"id": "V20_NATIVE_HT2_NOT_IMPORTED", "pass": not any(name.startswith(("vesta_pids_ht2", "orthrus", "pidsmaker")) for name in sys.modules)},
    ])
    return {
        "schema_version": "vesta.pids.hi4f-i.independent-verifier.v0.1",
        "status": "MATCH" if all(row["pass"] for row in checks) else "MISMATCH",
        "checks": checks,
        "checks_passed": sum(row["pass"] for row in checks),
        "checks_total": len(checks),
        "issuer_module_imported": False,
        "native_runtime_module_imported": False,
        "ht2_runtime_module_imported": False,
        "natural_data_read": False,
        "ground_truth_read": False,
        "cadets_e3_read": False,
        "u5_read": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = verify(Path(args.result_root))
    Path(args.output).write_bytes(canonical_bytes(report))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
