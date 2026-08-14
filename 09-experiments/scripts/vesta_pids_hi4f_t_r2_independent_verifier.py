from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


EXPECTED_STACKS = {
    "track_f": "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c",
    "c1": "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9",
    "ht2": "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
}
EXPECTED_REQUESTED_OPERATIONS = [
    "COMPILE_SLOTS",
    "COMPILE_HYPOTHESES",
    "CLASSIFY_PAIRS",
    "BUILD_COMPETITION_SETS",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(root: Path, result: Path) -> dict:
    checks: list[dict] = []

    def check(check_id: str, condition: bool, actual=None, expected=None) -> None:
        checks.append(
            {
                "check_id": check_id,
                "status": "MATCH" if condition else "MISMATCH",
                "actual": actual,
                "expected": expected,
            }
        )

    entry = load(result / "entry_pin_validation.json")
    check("ENTRY-STATUS", entry.get("status") == "MATCH", entry.get("status"), "MATCH")
    for row in entry.get("direct_pins", []):
        path = root / row["path"]
        actual = sha256_file(path) if path.is_file() else None
        check(f"ENTRY-PIN:{row['id']}", actual == row["expected"], actual, row["expected"])
    for row in entry.get("inventories", []):
        check(
            f"ENTRY-INVENTORY:{row['id']}",
            row.get("missing") == 0 and row.get("mismatch") == 0,
            {"missing": row.get("missing"), "mismatch": row.get("mismatch"), "entries": row.get("entries")},
            {"missing": 0, "mismatch": 0},
        )

    pre = load(result / "fixture_bundle_pre_run_manifest.json")
    post = load(result / "fixture_bundle_post_run_manifest.json")
    check("FIXTURE-BUNDLE-PRE-STATUS", pre.get("status") == "MATCH", pre.get("status"), "MATCH")
    check("FIXTURE-BUNDLE-PRE-POST", pre.get("rows") == post.get("rows"), post.get("status"), "MATCH")
    for row in pre.get("rows", []):
        path = root / row["path"]
        actual = sha256_file(path) if path.is_file() else None
        check(f"FIXTURE:{row['path']}", actual == row["sha256"], actual, row["sha256"])

    for stack, expected_hash in EXPECTED_STACKS.items():
        before = load(result / f"{stack}_stack_pre_run_validation.json")
        after = load(result / f"{stack}_stack_post_run_validation.json")
        check(f"STACK:{stack}:PRE", before.get("sha256") == expected_hash and before.get("status") == "MATCH", before, expected_hash)
        check(f"STACK:{stack}:POST", after == before, after, before)

    a1 = load(result / "fx1_a1_preservation_report.json")
    check(
        "A1-AUTHORITY-CLASS",
        a1.get("authority_class") == "OWNER_POST_HOC_CLARIFICATION_FOR_FUTURE_EXECUTION_ONLY" and a1.get("retroactive_historical_intent_claimed") is False,
        a1,
        "future-execution-only; no retroactive intent",
    )

    gate = load(result / "vesta_pids_hi4f_t_r2_gate_decision.json")
    blocker = gate.get("PRIMARY_BLOCKER") or {}
    check("GATE", gate.get("SUCCESS_CRITERION") == "SUCCESS-B" and gate.get("VESTA_PIDS_HI4F_T_R2_GATE") == "BLOCKED_NEW_HT2_CONTRACT_REJECTION", {"success": gate.get("SUCCESS_CRITERION"), "gate": gate.get("VESTA_PIDS_HI4F_T_R2_GATE")}, {"success": "SUCCESS-B", "gate": "BLOCKED_NEW_HT2_CONTRACT_REJECTION"})
    check("PRIMARY-BLOCKER", blocker.get("fixture_id") == "J01_complete_single" and blocker.get("error_code") == "INVALID_EVIDENCE_INDEX" and blocker.get("field_path") == "$.evidence_index.node_ids" and blocker.get("repair_attempted") is False, blocker, "J01 INVALID_EVIDENCE_INDEX; no repair")

    seal = load(result / "fixtures/J01_complete_single/original_f6_seal.json")
    check("F6-IMMUTABLE", seal.get("sealed") is True and len({seal.get("sha256"), seal.get("before_c1"), seal.get("after_c1"), seal.get("after_ht2")}) == 1, seal, "one immutable seal")
    c1 = load(result / "fixtures/J01_complete_single/c1_execution.json")
    check("C1-ALIGNMENT", c1.get("alignment_status") == "ALIGNMENT_APPLIED", c1.get("alignment_status"), "ALIGNMENT_APPLIED")
    check("C1-PAYLOAD-INVARIANCE", c1.get("payload_invariance_report", {}).get("status") == "PASS" and c1.get("field_accounting", {}).get("n_non_operation_fields_changed") == 0, c1.get("payload_invariance_report", {}).get("status"), "PASS")
    check("C1-REQUESTED-OPERATIONS", c1.get("derived_requested_operations") == EXPECTED_REQUESTED_OPERATIONS, c1.get("derived_requested_operations"), EXPECTED_REQUESTED_OPERATIONS)
    check("C1-SOURCE-DERIVED-DISTINCT", c1.get("source_f6_batch_sha256") != c1.get("derived_batch_sha256"), {"source": c1.get("source_f6_batch_sha256"), "derived": c1.get("derived_batch_sha256")}, "distinct")

    request_seal = load(result / "fixtures/J01_complete_single/derived_ht2_request_seal.json")
    ht2 = load(result / "fixtures/J01_complete_single/ht2_execution.json")
    check("HT2-INPUT-SEAL", request_seal.get("sealed") is True and request_seal.get("sha256") == ht2.get("input_sha256") == blocker.get("derived_canonical_ht2_request_sha256"), {"seal": request_seal.get("sha256"), "input": ht2.get("input_sha256")}, blocker.get("derived_canonical_ht2_request_sha256"))
    check("HT2-REJECTION", ht2.get("invocation_status") == "REJECTED" and ht2.get("output") is None and ht2.get("repair_attempted") is False and ht2.get("error_code") == "INVALID_EVIDENCE_INDEX", ht2, "unmodified canonical request rejected; no output; no repair")

    lineage = load(result / "raw_to_compiled_lineage_report.json")
    check("LINEAGE", lineage.get("status") == "COMPLETE" and lineage.get("raw_to_compiled_lineage_complete") is True and lineage.get("fuzzy_identity_resolution") is False and lineage.get("chain", {}).get("compiled_objects", {}).get("compiled_object_hashes") == [], lineage, "exact complete lineage to rejection; no compiled objects")
    backflow = load(result / "no_backflow_report.json")
    check("NO-BACKFLOW", backflow.get("status") == "PASS" and not any(value is True for key, value in backflow.items() if key.endswith("mutated_after_ht2") or key.endswith("backflow_detected")), backflow, "PASS")

    run_a = load(result / "run_a_execution_manifest.json")
    run_b = load(result / "run_b_execution_absence.json")
    replay = load(result / "integration_replay_report.json")
    check("ACTUAL-COUNTS", run_a.get("variants_executed") == 1 and run_a.get("track_f_invocations") == 1 and run_a.get("c1_invocations") == 1 and run_a.get("ht2_invocations") == 1, run_a, "one J01 pipeline invocation")
    check("RUN-B-ABSENT", run_b.get("variants_executed") == 0 and run_b.get("status") == "NOT_EXECUTED_FAIL_CLOSED_AFTER_RUN_A_PRIMARY_BLOCKER", run_b, "fail-closed absence")
    check("REPLAY-NOT-COMPLETE", replay.get("status") == "NOT_COMPLETE" and replay.get("run_b_executed") is False, replay, "NOT_COMPLETE")

    expected = load(result / "fixture_expected_vs_actual_report.json")[0]
    check("EXPECTED-REGISTRY-NOT-REWRITTEN", expected.get("expected") == "COMPLETE_SINGLE_NO_SET" and expected.get("status") == "MISMATCH" and expected.get("actual", {}).get("error_code") == "INVALID_EVIDENCE_INDEX", expected, "frozen expectation retained; mismatch sealed")
    check("FIXTURE-IMMUTABILITY", load(result / "fixture_bundle_immutability_report.json").get("status") == "PASS", load(result / "fixture_bundle_immutability_report.json"), "PASS")

    for name, field in (
        ("natural_data_absence_report.json", "N_NATURAL_RECORDS_READ"),
        ("cadets_e3_absence_report.json", "N_CADETS_E3_RECORDS_READ"),
        ("ground_truth_absence_report.json", "N_GROUND_TRUTH_DATA_RECORDS_READ"),
        ("u5_absence_report.json", "N_U5_RECORDS_READ"),
    ):
        report = load(result / name)
        check(f"ZERO:{field}", report.get(field) == 0 and report.get("status") == "PASS", report, 0)
    f8 = load(result / "f8_absence_report.json")
    check("F8-ABSENT", f8.get("F8_EVALUATOR_EXECUTED") is False and f8.get("N_F8_EVALUATOR_INVOCATIONS") == 0, f8, "not executed")

    f7 = load(result / "f7_integrated_output_absence.json")
    integrated = load(result / "integrated_stack_absence.json")
    downstream = load(result / "downstream_requestability_policy.json")
    fence = load(result / "downstream_authorization_fence.json")
    check("F7-SUCCESS-ABSENT", f7.get("status") == "NOT_CREATED_DUE_TO_BLOCKER" and f7.get("id") == "NOT_CREATED", f7, "explicit absence")
    check("INTEGRATED-STACK-ABSENT", integrated.get("integrated_stack_frozen") is False, integrated, False)
    check("DOWNSTREAM-NOT-REQUESTABLE", not any(downstream.values()), downstream, "all false")
    check("DOWNSTREAM-NOT-AUTHORIZED", not any(fence.values()), fence, "all false")

    for name in (
        "historical_hi4f_t_preservation_report.json",
        "historical_hi4f_t_r1_preservation_report.json",
        "historical_fx1_preservation_report.json",
        "fx1_r1_preservation_report.json",
    ):
        report = load(result / name)
        check(f"HISTORY:{name}", report.get("status") == "PRESERVED", report, "PRESERVED")

    mismatches = [row for row in checks if row["status"] != "MATCH"]
    return {
        "WORK_ORDER": "vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-v0.1",
        "verifier_implementation": "STDLIB_ONLY_SEALED_ARTIFACT_VERIFIER",
        "prohibited_runtime_imports": [],
        "INDEPENDENT_VERIFIER_STATUS": "MATCH" if not mismatches else "MISMATCH",
        "checks_total": len(checks),
        "checks_match": len(checks) - len(mismatches),
        "checks_mismatch": len(mismatches),
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    result = Path(args.result_dir).resolve()
    report = verify(root, result)
    rendered = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8", newline="\n")
    else:
        print(rendered, end="")
    return 0 if report["INDEPENDENT_VERIFIER_STATUS"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
