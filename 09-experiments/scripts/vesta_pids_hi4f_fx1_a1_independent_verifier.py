from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


AUTHORITY_CLASS = "OWNER_POST_HOC_CLARIFICATION_FOR_FUTURE_EXECUTION_ONLY"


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
    root, result, output = Path(args.root), Path(args.result_dir), Path(args.output)
    entry = load(result / "entry_pin_validation.json")
    fx1 = load(root / "09-experiments/results/VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1/vesta_pids_hi4f_fx1_gate_decision.json")
    j16 = load(result / "j16_owner_action_stage_authority_v1.json")
    j17 = load(result / "j17_owner_injection_stage_authority_v1.json")
    mutant = load(result / "fixture_boundary_test_mutant_contract_v1.json")
    ordering = load(result / "future_r2_special_fixture_action_ordering_v1.json")
    preservation = load(result / "j16_j17_expected_semantics_preservation_report.json")
    leakage = load(result / "authority_outcome_leakage_census.json")
    downstream = load(result / "downstream_authorization_fence.json")
    tests = load(result / "test_report.json")
    regression = load(result / "authorized_regression_report.json")
    checks = {
        "entry_pins": entry["status"] == "MATCH" and all(row["status"] == "MATCH" for row in entry["package_manifests"] + entry["direct_pins"]),
        "fx1_historical_success_b": fx1["SUCCESS_CRITERION"] == "SUCCESS-B" and fx1["VESTA_PIDS_HI4F_FX1_GATE"] == "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS",
        "j16_historical_hash": sha(root / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1/J16_ht2_batch_rejection/fixture_contract.json") == "ab5e0070d630ad236925658e00c63fbac1d170c6406c67acf777bd1e5766e8d8",
        "j17_historical_hash": sha(root / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1/J17_unknown_boundary_field/fixture_contract.json") == "22d8f9840f436d2d4e4ba2c88a143639dbde8287cfcc27b2edf76f23e6d99eec",
        "authority_class": j16["authority_class"] == j17["authority_class"] == AUTHORITY_CLASS,
        "no_retroactive_claim": not j16["retroactive_historical_intent_claimed"] and not j17["retroactive_historical_intent_claimed"],
        "j16_exact": j16["source_object_class"] == "C1_CANONICAL_DERIVED_HT2_REQUEST" and j16["test_object_class"] == "DERIVED_HT2_REQUEST_TEST_MUTANT" and j16["mutation_stage"] == "HT2_BOUNDARY_PRE_INVOCATION" and j16["target_field_path"] == "$.requested_operations" and j16["invalid_operation_appended"] == "COMPILE_ATTACK_PATHS" and not j16["canonical_source_mutated_in_place"],
        "j17_exact": j17["source_object_class"] == "C1_CANONICAL_DERIVED_HT2_REQUEST" and j17["test_object_class"] == "DERIVED_HT2_REQUEST_TEST_MUTANT" and j17["injection_stage"] == "HT2_BOUNDARY_PRE_INVOCATION" and j17["target_field_path"] == "$.fx1_unknown_boundary_field" and j17["injected_value"] == "SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1" and not j17["canonical_source_mutated_in_place"],
        "mutant_distinct": mutant["mutant_must_receive_new_identity"] and mutant["source_must_remain_immutable"],
        "ordering": ordering["steps"][4] == "seal canonical derived HT2 request" and ordering["steps"][5].startswith("create DISTINCT test mutant"),
        "expectations_unchanged": not preservation["J16_HISTORICAL_EXPECTED_SEMANTICS_CHANGED"] and not preservation["J17_HISTORICAL_EXPECTED_SEMANTICS_CHANGED"],
        "no_outcome_leakage": leakage["N_FUTURE_RUNTIME_OUTCOME_FIELDS"] == leakage["N_GROUND_TRUTH_FIELDS"] == leakage["N_NATURAL_RESULT_FIELDS"] == 0,
        "tests": tests["status"] == "PASS" and tests["green"]["failed"] == 0,
        "regression": regression["status"] == "PASS" and regression["total_passed"] == 128,
        "no_auto_auth": not downstream["HI4F_FX1_R_AUTHORIZED_BY_THIS_RESULT"] and not downstream["HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT"],
    }
    report = {"status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks, "issuer_module_imported": False, "track_f_runtime_imported": False, "c1_runtime_imported": False, "ht2_runtime_imported": False, "orthrus_runtime_imported": False, "runtime_invocations": 0, "fixture_materialization": False, "natural_data_read": False, "cadets_e3_read": False, "ground_truth_read": False, "u5_read": False}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(canonical(report))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
