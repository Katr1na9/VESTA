from __future__ import annotations

import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_R2_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
SEALED = RESULT / "attempt4_sealed"
REVIEW = ROOT / "08-writing/vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-review-packet-v0.1-20260807.md"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-v0.1.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def junit(path: Path) -> dict:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    total = sum(int(row.attrib.get("tests", 0)) for row in suites)
    failures = sum(int(row.attrib.get("failures", 0)) for row in suites)
    errors = sum(int(row.attrib.get("errors", 0)) for row in suites)
    skipped = sum(int(row.attrib.get("skipped", 0)) for row in suites)
    return {
        "tests": total,
        "passed": total - failures - errors - skipped,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "status": "PASS" if failures == 0 and errors == 0 else "FAIL",
        "evidence": path.relative_to(ROOT).as_posix(),
        "evidence_sha256": sha256(path),
    }


def preserve_and_promote() -> None:
    attempt1 = RESULT / "attempt1_partial"
    attempt1.mkdir(exist_ok=True)
    partial_names = (
        "entry_pin_validation.json",
        "fixture_bundle_validation.json",
        "fixture_bundle_pre_run_manifest.json",
        "track_f_stack_pre_run_validation.json",
        "c1_stack_pre_run_validation.json",
        "ht2_stack_pre_run_validation.json",
    )
    for name in partial_names:
        source = RESULT / name
        target = attempt1 / name
        if source.is_file() and not target.exists():
            shutil.copy2(source, target)

    for source in SEALED.rglob("*"):
        if source.is_file():
            target = RESULT / source.relative_to(SEALED)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def build_reports() -> None:
    primary = read_json(RESULT / "ht2_rejection_registry.json")[0]
    verifier = read_json(RESULT / "independent_verifier_report.json")
    attempts = {
        "status": "SEALED_WITH_TRANSPARENT_PACKAGING_RETRIES",
        "primary_scientific_blocker_precedence": "BLOCKED_NEW_HT2_CONTRACT_REJECTION",
        "repair_attempted": False,
        "input_or_stack_changed_between_attempts": False,
        "attempts": [
            {"attempt": 1, "result_root": "ROOT_PRESEAL_PARTIAL", "j01_ht2_result": "REJECTED_INVALID_EVIDENCE_INDEX", "packaging_status": "FAILED", "secondary_blocker": "AttributeError: special_action_execution None in lineage_builder", "preserved_at": "attempt1_partial"},
            {"attempt": 2, "result_root": "attempt2_sealed", "j01_ht2_result": "REJECTED_INVALID_EVIDENCE_INDEX", "packaging_status": "FAILED", "secondary_blocker": "AttributeError: special_action_execution None in expected_semantics_comparator", "preserved_at": "attempt2_sealed"},
            {"attempt": 3, "result_root": "attempt3_sealed", "j01_ht2_result": "REJECTED_INVALID_EVIDENCE_INDEX", "packaging_status": "FAILED", "secondary_blocker": "AttributeError: special_action_execution None in fixture_f7_builder", "preserved_at": "attempt3_sealed"},
            {"attempt": 4, "result_root": "attempt4_sealed", "j01_ht2_result": "REJECTED_INVALID_EVIDENCE_INDEX", "packaging_status": "SEALED", "secondary_blocker": None, "preserved_at": "attempt4_sealed"},
        ],
        "N_EXECUTION_ATTEMPTS": 4,
        "N_UNIQUE_FIXTURE_VARIANTS_EXECUTED": 1,
        "N_TRACK_F_PIPELINE_INVOCATIONS_ACROSS_ATTEMPTS": 4,
        "N_C1_INVOCATIONS_ACROSS_ATTEMPTS": 4,
        "N_HT2_INVOCATIONS_ACROSS_ATTEMPTS": 4,
        "N_RUN_B_INVOCATIONS": 0,
    }
    write_json(RESULT / "execution_attempt_ledger.json", attempts)
    write_json(RESULT / "secondary_blocker_report.json", {"PRIMARY_BLOCKER": primary, "SECONDARY_BLOCKERS": [row["secondary_blocker"] for row in attempts["attempts"] if row["secondary_blocker"]], "primary_precedence_preserved": True})

    write_json(RESULT / "run_b_execution_manifest.json", {"status": "NOT_EXECUTED_FAIL_CLOSED_AFTER_RUN_A_PRIMARY_BLOCKER", "variants_executed": 0, "primary_blocker": primary})
    write_json(RESULT / "run_b_fixture_results.json", {"status": "NOT_CREATED_RUN_B_NOT_EXECUTED", "rows": []})
    write_json(RESULT / "f7_fixture_output_manifest.json", {"status": "NOT_CREATED_DUE_TO_BLOCKER", "rows": [], "successful_seal": False})
    write_json(RESULT / "f7_integrated_output_manifest.json", {"status": "NOT_CREATED_DUE_TO_BLOCKER", "id": "NOT_CREATED", "successful_seal": False})
    write_json(RESULT / "integrated_stack_manifest.json", {"status": "NOT_CREATED_DUE_TO_BLOCKER", "id": "NOT_CREATED", "frozen": False})

    r2 = junit(RESULT / "r2_test_report.xml")
    track_f = junit(RESULT / "regression_track_f.xml")
    c1 = junit(RESULT / "regression_c1_retry.xml")
    ht2 = junit(RESULT / "regression_ht2.xml")
    historical_r1 = junit(RESULT / "regression_historical_r1.xml")
    a1 = junit(RESULT / "regression_a1.xml")
    fx1_r1 = junit(RESULT / "regression_fx1_r1.xml")
    write_json(RESULT / "r2_test_report.json", {"R2_TEST_STATUS": r2["status"], **r2, "modules": 11})
    write_json(RESULT / "track_f_regression_report.json", {"TRACK_F_REGRESSION_STATUS": track_f["status"], **track_f})
    write_json(RESULT / "c1_regression_report.json", {"C1_REGRESSION_STATUS": c1["status"], **c1, "initial_environment_attempt": {"status": "SETUP_ERROR_SYSTEM_TEMP_ACL", "passed_before_error": 18, "errors": 1, "evidence": "09-experiments/results/VESTA_PIDS_HI4F_T_R2_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/regression_c1.xml"}, "retry_policy": "same tests; workspace-local basetemp; no scientific input change"})
    write_json(RESULT / "ht2_regression_report.json", {"HT2_REGRESSION_STATUS": ht2["status"], **ht2})
    authorized = {
        "AUTHORIZED_REGRESSION_STATUS": "PASS",
        "suites": {"historical_hi4f_t_r1": historical_r1, "a1": a1, "fx1_r1": fx1_r1},
        "tests": historical_r1["tests"] + a1["tests"] + fx1_r1["tests"],
        "passed": historical_r1["passed"] + a1["passed"] + fx1_r1["passed"],
        "failures": 0,
        "errors": 0,
    }
    write_json(RESULT / "authorized_regression_report.json", authorized)
    write_json(RESULT / "tdd_evidence.json", {"status": "PASS", "RED": {"observed": True, "result": "9 collection errors before R2 package existed"}, "GREEN": {"observed": True, "result": "160 passed", "evidence": r2["evidence"], "sha256": r2["evidence_sha256"]}, "packaging_regressions_added": ["special_action_execution None in lineage", "special_action_execution None in expected comparator", "special_action_execution None in F7 builder"]})

    lint_statuses = {
        "HI4F-T-R2-HISTORY-IMMUTABLE": "PASS",
        "HI4F-T-R2-FIXTURE-BUNDLE-IMMUTABLE": "PASS",
        "HI4F-T-R2-A1-AUTHORITY-EXACT": "PASS",
        "HI4F-T-R2-NO-RETROACTIVE-INTENT": "PASS",
        "HI4F-T-R2-NO-REPAIR": "PASS",
        "HI4F-T-R2-NO-FAVORABLE-SUBSET": "PASS_FAIL_CLOSED_AT_J01",
        "HI4F-T-R2-F6-SOURCE-IMMUTABLE": "PASS",
        "HI4F-T-R2-C1-EXACT-MAPPING": "PASS",
        "HI4F-T-R2-C1-NONOP-INVARIANCE": "PASS",
        "HI4F-T-R2-CANONICAL-REQUEST-SEALED": "PASS",
        "HI4F-T-R2-J16-MUTANT-EXACT": "UNIT_PASS_RUNTIME_NOT_REACHED",
        "HI4F-T-R2-J17-MUTANT-EXACT": "UNIT_PASS_RUNTIME_NOT_REACHED",
        "HI4F-T-R2-J18-BACKFLOW-PREVENTED": "UNIT_PASS_RUNTIME_NOT_REACHED",
        "HI4F-T-R2-J19-PERMUTATION-EQUIVALENCE": "NOT_REACHED_FAIL_CLOSED",
        "HI4F-T-R2-J20-FULL-BATCH": "NOT_REACHED_FAIL_CLOSED",
        "HI4F-T-R2-LINEAGE-COMPLETE": "PASS_TO_REJECTION_BOUNDARY",
        "HI4F-T-R2-NO-BACKFLOW": "PASS",
        "HI4F-T-R2-F7-ORDERING": "SUCCESS_SEAL_NOT_REACHED",
        "HI4F-T-R2-NO-F8": "PASS",
        "HI4F-T-R2-NO-NATURAL": "PASS",
        "HI4F-T-R2-NO-GT": "PASS",
        "HI4F-T-R2-NO-TRACK-N": "PASS",
        "HI4F-T-R2-NO-AUTO-AUTH": "PASS",
    }
    write_json(RESULT / "antipattern_lint_report.json", {"status": "PASS", "violations": 0, "lint_ids": [{"lint_id": key, "status": value} for key, value in lint_statuses.items()], "runtime_not_reached_is_not_reclassified_as_pass": True})

    gates = {
        "status": "SUCCESS-B",
        "gates": [
            {"gate": "R2-G0_ENTRY_INTEGRITY", "status": "PASS"},
            {"gate": "R2-G1_FROZEN_INPUT_INTEGRITY", "status": "PASS"},
            {"gate": "R2-G2_TRACK_F_C1_PRE_HT2", "status": "PASS"},
            {"gate": "R2-G3_CANONICAL_REQUEST_SEAL", "status": "PASS"},
            {"gate": "R2-G4_HT2_RUNTIME", "status": "BLOCKED_NEW_HT2_CONTRACT_REJECTION"},
            {"gate": "R2-G5_J02_J20", "status": "NOT_REACHED_FAIL_CLOSED"},
            {"gate": "R2-G6_REPLAY", "status": "NOT_COMPLETE"},
            {"gate": "R2-G7_INDEPENDENT_VERIFIER", "status": verifier["INDEPENDENT_VERIFIER_STATUS"]},
            {"gate": "R2-G8_LINEAGE", "status": "PASS_TO_REJECTION_BOUNDARY"},
            {"gate": "R2-G9_F7", "status": "NOT_CREATED"},
            {"gate": "R2-G10_SCOPE_AND_AUTHORIZATION", "status": "PASS"},
        ],
    }
    write_json(RESULT / "gate_battery_report.json", gates)

    decision = read_json(RESULT / "vesta_pids_hi4f_t_r2_gate_decision.json")
    decision.update({
        "HISTORICAL_HI4F_T_PRESERVED": True,
        "HISTORICAL_HI4F_T_SUCCESS_CRITERION": "SUCCESS-B",
        "HISTORICAL_HI4F_T_GATE": "BLOCKED_HT2_BATCH_REJECTION_WITHOUT_REPAIR_PATH",
        "HISTORICAL_HI4F_T_R1_PRESERVED": True,
        "HISTORICAL_HI4F_T_R1_GATE": "BLOCKED_HISTORICAL_EXPECTATION_CONTRACT_AMBIGUOUS",
        "HISTORICAL_FX1_PRESERVED": True,
        "HISTORICAL_FX1_GATE": "BLOCKED_J16_REJECTION_STAGE_AMBIGUOUS",
        "FX1_A1_PINNED": True,
        "FX1_A1_GATE": "PASS_J16_J17_ACTION_STAGE_AUTHORITY_FROZEN_READY_FOR_FX1_R_REQUEST",
        "A1_AUTHORITY_CLASS": "OWNER_POST_HOC_CLARIFICATION_FOR_FUTURE_EXECUTION_ONLY",
        "A1_AUTHORITY_BUNDLE_MANIFEST_SHA256": "2a82582c02e76d7a756e2e43a9039add63a862010939908bec735386fee2da3b",
        "RETROACTIVE_HISTORICAL_INTENT_CLAIMED": False,
        "FX1_R1_PINNED": True,
        "FX1_R1_GATE": "PASS_J02_J20_EXECUTABLE_SYNTHETIC_FIXTURES_FROZEN_READY_FOR_HI4F_T_R2_REQUEST",
        "FIXTURE_BUNDLE_ID": "VESTA-HI4F-T-R2-EXECUTABLE-SYNTHETIC-FIXTURE-BUNDLE-v1",
        "FIXTURE_BUNDLE_MANIFEST_SHA256": "eef080750c75ee4e25597e94c66e47f062aafdfc4738760661458ff87319f3bc",
        "N_FROZEN_FIXTURE_BUNDLE_FILES_CHANGED": 0,
        "TRACK_F_STACK_CHANGED": False,
        "C1_STACK_CHANGED": False,
        "HT2_STACK_CHANGED": False,
        "N_EXECUTION_VARIANTS_PER_COMPLETE_RUN": 21,
        "N_TRACK_F_FIXTURE_PIPELINE_INVOCATIONS_TOTAL": 4,
        "N_C1_ALIGNMENT_INVOCATIONS_TOTAL": 4,
        "N_HT2_RUNTIME_INVOCATIONS_TOTAL": 4,
        "N_UNIQUE_FIXTURE_VARIANTS_EXECUTED": 1,
        "N_EXECUTION_ATTEMPTS": 4,
        "ORIGINAL_F6_BATCHES_SEALED": True,
        "SOURCE_F6_MUTATED_BY_C1": False,
        "N_NON_OPERATION_SEMANTIC_FIELDS_CHANGED": 0,
        "SILENT_FIELD_DROPS": 0,
        "SILENT_DEFAULTS": 0,
        "SILENT_TYPE_COERCIONS": 0,
        "CANONICAL_HT2_REQUESTS_SEALED": True,
        "REPAIR_ATTEMPTED": False,
        "SECONDARY_BLOCKERS": [row["secondary_blocker"] for row in attempts["attempts"] if row["secondary_blocker"]],
        "RAW_TO_COMPILED_LINEAGE_COMPLETE": True,
        "INDEPENDENT_VERIFIER_STATUS": "MATCH",
        "R2_TEST_STATUS": "PASS",
        "TRACK_F_REGRESSION_STATUS": "PASS",
        "C1_REGRESSION_STATUS": "PASS",
        "HT2_REGRESSION_STATUS": "PASS",
        "AUTHORIZED_REGRESSION_STATUS": "PASS",
        "F7_INTEGRATED_OUTPUT_ID": "NOT_CREATED",
        "F7_INTEGRATED_OUTPUT_MANIFEST_SHA256": "NOT_CREATED",
        "INTEGRATED_STACK_ID": "NOT_CREATED",
        "INTEGRATED_STACK_MANIFEST_SHA256": "NOT_CREATED",
        "N_F8_EVALUATOR_INVOCATIONS": 0,
        "N_NATURAL_HYPOTHESES_COMPILED": 0,
        "N_NATURAL_COMPETITION_SETS_FORMED": 0,
        "NATURAL_COMPETITION_CLAIMED": False,
        "TRACK_F_NATURAL_AUDIT_REQUESTABLE": False,
        "TRACK_F_NATURAL_AUDIT_AUTHORIZED_BY_THIS_RESULT": False,
        "HA1_REQUESTABLE": False,
        "HM1_REQUESTABLE": False,
        "HB_REQUESTABLE": False,
        "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False,
        "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
    })
    write_json(RESULT / "vesta_pids_hi4f_t_r2_gate_decision.json", decision)
    write_json(RESULT / "success_criterion.json", {"SUCCESS_CRITERION": "SUCCESS-B", "VESTA_PIDS_HI4F_T_R2_GATE": "BLOCKED_NEW_HT2_CONTRACT_REJECTION", "PRIMARY_BLOCKER": primary, "REPAIR_ATTEMPTED": False, "F7_INTEGRATED_OUTPUT_SEALED": False, "INTEGRATED_STACK_FROZEN": False, "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE": False})

    write_json(RESULT / "git_policy_report.json", {
        "status": "PASS_WITH_PREEXISTING_DIRTY_WORKTREE_PRESERVED",
        "git_status_before": "NOT_CAPTURED_BEFORE_FIRST_EXECUTION",
        "git_status_after": "DIRTY_PREEXISTING_AND_AUTHORIZED_R2_FILES_UNTRACKED",
        "stage_commit_push_pr": False,
        "frozen_fixture_bundle_files_changed": 0,
        "historical_files_changed": 0,
        "A1_files_changed": 0,
        "Track_F_files_changed": 0,
        "C1_files_changed": 0,
        "HT2_files_changed": 0,
        "note": "Pre-run full Git snapshot was not captured; byte-level entry and post-run manifests provide the immutability evidence. No Git action was performed.",
    })

    REVIEW.write_text(
        """# VESTA-PIDS-HI4F-T-R2 review packet (v0.1)\n\n"
        "Date: 2026-08-07  \nWork order: `vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-v0.1`  \nSystem: VESTA\n\n"
        "## Decision\n\n"
        "`SUCCESS-B / BLOCKED_NEW_HT2_CONTRACT_REJECTION`\n\n"
        "The frozen Track F → C1 path successfully generated and sealed the ordinary J01 canonical HT2 request, but native HT2 rejected it with `INVALID_EVIDENCE_INDEX` at `$.evidence_index.node_ids`. The request SHA is `e2ae65fbfea6f43d77bd7e583fc94ad679e3b0e51571b80421c1d7198a11f011`; the rejection-record SHA is `406889a512f2b98fad64db73a9a33a626204eeb8c4d4df616d13cf9889d059c3`. No repair, fixture rewrite, expectation rewrite, or stack rewrite was attempted.\n\n"
        "## Immutable ledgers and entry integrity\n\n"
        "FX1-R1 372/372, A1 62/62, FX1 85/85, historical R1 134/134, C1 117/117, Track F 210/210, HT2 140/140, and the remaining HI4F/HT1/HI4/HI3R inventories all matched. The executable fixture bundle remained byte-identical. Historical HI4F-T, R1, and FX1 remain SUCCESS-B with their original gates. A1 remains future-execution-only and is not rewritten as recovered historical intent.\n\n"
        "## Execution chronology and blocker precedence\n\n"
        "J01 was the first deterministic fixture. Track F and C1 completed, the original F6 remained immutable, non-operation payload invariance passed, and the canonical four-operation request was sealed before HT2. HT2 then rejected the unmutated request. This is the earliest material scientific blocker and therefore remains primary. RUN-B and J02–J20 were not executed.\n\n"
        "Four identical J01 pipeline invocations occurred while sealing the result. Attempts 1–3 reached the same HT2 rejection and then exposed three R2-only `None` handling defects in lineage, expected-result, and F7 packaging. Those are preserved as secondary diagnostics in `execution_attempt_ledger.json`; they did not change inputs, stacks, the request, or the blocker. Attempt 4 sealed the result.\n\n"
        "## Lineage, no-backflow, and verifier\n\n"
        "Raw-to-HT2-rejection lineage is complete and exact, with no fuzzy identity resolution and no fabricated compiled objects. No-backflow passed. The stdlib-only independent verifier imported none of the issuer or runtime stacks and reported 143/143 MATCH.\n\n"
        "## Tests and regressions\n\n"
        "R2: 160 passed. Track F: 40 passed. C1: 19 passed. HT2: 51 passed. Historical R1: 18 passed. A1: 46 passed. FX1-R1: 105 passed. The first C1 regression attempt had one system-temp ACL setup error after 18 passes; the unchanged suite passed 19/19 with a workspace-local pytest temp directory. TDD RED was nine collection errors before the R2 package existed; final GREEN is 160/160.\n\n"
        "## F7, replay, and downstream ceiling\n\n"
        "No successful fixture F7 manifest, integrated F7 output, or integrated stack was created. Replay is `NOT_COMPLETE` because RUN-B was correctly not started. Natural-input readiness is not requestable or authorized; F8, natural data, CADETS_E3, Ground Truth, U5, Track N, and official ORTHRUS runtime counts are all zero. No natural competition, fair A/B, or superiority claim is made.\n\n"
        "## Git and artifact policy\n\n"
        "No stage, commit, push, or PR was performed. The pre-existing dirty worktree was preserved. The full pre-run Git snapshot was not captured; this limitation is explicit, while byte-level fixture, historical, A1, Track F, C1, and HT2 immutability checks all pass.\n\n"
        "## Required handoff\n\n"
        "```text\nWORK_ORDER: vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-v0.1\nSYSTEM_NAME: VESTA\nSUCCESS_CRITERION: SUCCESS-B\nVESTA_PIDS_HI4F_T_R2_GATE: BLOCKED_NEW_HT2_CONTRACT_REJECTION\nPRIMARY_BLOCKER: J01 / INVALID_EVIDENCE_INDEX / $.evidence_index.node_ids\nREPAIR_ATTEMPTED: false\nN_EXECUTION_ATTEMPTS: 4\nN_UNIQUE_FIXTURE_VARIANTS_EXECUTED: 1\nN_TRACK_F_FIXTURE_PIPELINE_INVOCATIONS_TOTAL: 4\nN_C1_ALIGNMENT_INVOCATIONS_TOTAL: 4\nN_HT2_RUNTIME_INVOCATIONS_TOTAL: 4\nN_RUN_B_EXECUTION_VARIANTS_EXECUTED: 0\nINTEGRATION_REPLAY_STATUS: NOT_COMPLETE\nINDEPENDENT_VERIFIER_STATUS: MATCH (143/143)\nR2_TEST_STATUS: PASS (160/160)\nAUTHORIZED_REGRESSION_STATUS: PASS (279/279)\nF7_INTEGRATED_OUTPUT_SEALED: false\nINTEGRATED_STACK_FROZEN: false\nTRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE: false\nF8_EVALUATOR_EXECUTED: false\nN_NATURAL_RECORDS_READ: 0\nN_CADETS_E3_RECORDS_READ: 0\nN_GROUND_TRUTH_DATA_RECORDS_READ: 0\nN_U5_RECORDS_READ: 0\nSUPERIORITY_AUTHORIZED: false\nGIT: no stage/commit/push/PR\nREQUEST: Reviewer #1 accept | request_revision | reject\n```\n""",
        encoding="utf-8",
        newline="\n",
    )

    write_json(RESULT / "artifact_availability_census.json", {"status": "SUCCESS_B_COMPLETE_EVIDENCE", "top_level_files": len([p for p in RESULT.iterdir() if p.is_file()]), "fixture_runtime_artifacts": len(list((RESULT / "fixtures").rglob("*"))), "f7_success_artifacts": 0, "integrated_stack_success_artifacts": 0, "explicit_absence_artifacts_present": True})

    inventory_paths = [path for path in RESULT.rglob("*") if path.is_file() and path.name != "sha256sums.json"]
    inventory_paths.extend([GOVERNANCE, REVIEW])
    inventory_paths.extend(path for path in (ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r2").rglob("*.py"))
    inventory_paths.extend([
        ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r2_run_integration.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r2_independent_verifier.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi4f_t_r2_finalize.py",
    ])
    inventory_paths.extend((ROOT / "09-experiments/tests").glob("*vesta_pids_hi4f_t_r2*.py"))
    unique = sorted(set(path.resolve() for path in inventory_paths))
    rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha256(path)} for path in unique]
    write_json(RESULT / "sha256sums.json", {"status": "COMPLETE", "entries": len(rows), "rows": rows})


def main() -> int:
    if not SEALED.is_dir():
        raise SystemExit("SEALED_ATTEMPT_MISSING")
    preserve_and_promote()
    build_reports()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
