from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path

CANONICAL = ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"]
SOURCE_SHA = "fa2b6919cdc04b9b2b77426d653a6f84163b746c58559f4ba66b8877077a8c69"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def extract(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "REQUESTED_OPERATIONS" for target in node.targets):
            call = node.value
            if isinstance(call, ast.Call) and call.args and isinstance(call.args[0], ast.Set):
                values = {item.value for item in call.args[0].elts if isinstance(item, ast.Constant)}
                return [op for op in CANONICAL if op in values]
    return []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-a", required=True)
    parser.add_argument("--run-b", required=True)
    parser.add_argument("--ht2-constants", required=True)
    parser.add_argument("--historical-gate", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    a, b = Path(args.run_a), Path(args.run_b)
    ma, mb = load(a / "run_manifest.json"), load(b / "run_manifest.json")
    equality = {}
    outcomes = {}
    for row in ma["rows"]:
        relative = row["outcome_path"]
        equality[relative] = sha(a / relative) == sha(b / relative)
        outcomes[row["fixture_id"]] = load(a / relative)
    k02 = outcomes["K02_direct_legacy_mapping"]["detail"]
    k03 = outcomes["K03_full_integration_profile"]["detail"]
    ownership = {row["canonical_identifier"]: row["ownership_class"] for row in k03["operation_lineage"]}
    gate = load(Path(args.historical_gate))
    checks = {
        "run_a_16_of_16": ma["status"] == "PASS" and ma["passed"] == 16,
        "run_b_16_of_16": mb["status"] == "PASS" and mb["passed"] == 16,
        "dual_replay_byte_exact": all(equality.values()),
        "source_sha_exact": ma["source_f6_sha256_before"] == ma["source_f6_sha256_after"] == mb["source_f6_sha256_before"] == mb["source_f6_sha256_after"] == SOURCE_SHA,
        "historical_gate_preserved": gate["success_criterion"] == "SUCCESS-B" and gate["vesta_pids_hi4f_t_gate"] == "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH",
        "historical_blocker_reproduced": outcomes["K01_historical_blocker"]["observed"] == "HISTORICAL_MISMATCH_REPRODUCED",
        "ht2_vocabulary_exact": extract(Path(args.ht2_constants)) == CANONICAL,
        "mapping_exact": k02["canonical_mapped_operations"] == CANONICAL[:2],
        "profile_exact": k03["derived_requested_operations"] == CANONICAL,
        "ownership_exact": ownership == {"COMPILE_SLOTS": "PRODUCER_DECLARED_OPERATION", "COMPILE_HYPOTHESES": "PRODUCER_DECLARED_OPERATION", "CLASSIFY_PAIRS": "INTEGRATION_PROFILE_OPERATION", "BUILD_COMPETITION_SETS": "INTEGRATION_PROFILE_OPERATION"},
        "payload_invariant": k03["payload_invariance_report"]["changed_field_count"] == 0,
        "lineage_complete": all(row.get("ownership_class") and row.get("canonical_identifier") for row in k03["operation_lineage"]) and bool(k03["alignment_contract_sha256"]),
        "ht2_runtime_not_invoked": ma["ht2_runtime_invocations_for_integration"] == mb["ht2_runtime_invocations_for_integration"] == 0,
        "f7_not_sealed": ma["f7_integrated_output_sealed"] is False and mb["f7_integrated_output_sealed"] is False,
    }
    report = {"status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks, "replay_equality": equality, "issuer_module_imported": False, "track_f_core_imported": False, "track_f_runtime_invoked": False, "ht2_runtime_imported": False, "ht2_runtime_invoked": False, "natural_data_read": False, "ground_truth_read": False, "cadets_e3_read": False, "u5_read": False}
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
