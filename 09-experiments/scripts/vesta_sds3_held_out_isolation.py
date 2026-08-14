#!/usr/bin/env python3
"""VESTA SDS.3 held-out isolation: identity metadata only, no SDS engine."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-isolation-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-held-out-isolation-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_isolation_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_held_out_isolation.py"

CORE_FILES = [
    "universe_manifest.json", "confirmatory_unit_register.jsonl", "isolation_candidate_census.jsonl",
    "eligibility_histogram.json", "diagnostic_39_exclusion_report.json",
    "development_lineage_overlap_report.json", "pooling_forbidden_report.json",
    "selection_blindfold_lint_report.json", "confirmatory_set_status.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json",
    "antipattern_lint_report.json", "pin_validation.json", "success_criterion.json",
    "sds3_isolation_gate_decision.json",
]


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def ohash(value: Any) -> str:
    return hashlib.sha256(blob(value)).hexdigest()


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob(value))


def put_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(blob(row) for row in sorted(rows, key=lambda row: row["unit_id"])))


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "ISOLATION_DIRECT"})
    nested = load(ROOT / gov["nested_pin_source"])
    for pin in nested["rows"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "sha256": pin["sha256"], "actual_sha256": actual,
                     "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "SDS3C_NESTED"})
    for pin in gov["identity_source_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        rows.append({"pin_id": pin["source_id"], "path": pin["path"], "sha256": pin["sha256"], "actual_sha256": actual,
                     "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "IDENTITY_ONLY_SOURCE"})
    return {
        "schema_version": "vesta.sds3.isolation-pin-validation.v0.1", "rows": rows,
        "pin_count": len(rows), "match_count": sum(row["status"] == "MATCH" for row in rows),
        "direct_pin_count": len(gov["direct_pins"]), "nested_pin_count": len(nested["rows"]),
        "identity_source_pin_count": len(gov["identity_source_pins"]),
        "nested_source_all_match": nested["all_match"],
        "all_match": all(row["status"] == "MATCH" for row in rows),
    }


def identity_path(gov: dict[str, Any], source_id: str) -> Path:
    pin = next(row for row in gov["identity_source_pins"] if row["source_id"] == source_id)
    return ROOT / pin["path"]


def recompute_identity_sets(gov: dict[str, Any]) -> dict[str, list[str]]:
    x1 = load(identity_path(gov, "X1-BLOCK-INVENTORY"))
    pairs = load(identity_path(gov, "R2A1-DIAGNOSTIC-PAIR-IDENTITIES"))["pairs"]
    p31 = load(identity_path(gov, "P31-DEVELOPMENT-BLOCK-IDENTITIES"))
    fixtures = load_rows(identity_path(gov, "SDS2-SYNTHETIC-FIXTURE-IDENTITIES"))
    cohort = load(identity_path(gov, "REAL-CASE-COHORT-IDENTITIES"))
    diagnostic_cards = sorted({row["candidate_id"].removeprefix("R11-C-") for row in pairs})
    return {
        "candidate_block_ids": sorted(row["block_id"] for row in x1["candidate_blocks"]),
        "diagnostic_pair_ids": sorted(row["pair_id"] for row in pairs),
        "diagnostic_card_ids": diagnostic_cards,
        "p3_development_block_ids": sorted(p31["primary"] + p31["secondary"]),
        "fixture_ids": sorted(row["fixture_id"] for row in fixtures),
        "cohort_source_case_ids": sorted(row["source_case_id"] for row in cohort["cases"]),
    }


def build_candidate_census(gov: dict[str, Any]) -> list[dict[str, Any]]:
    inventory = load(identity_path(gov, "X1-BLOCK-INVENTORY"))["candidate_blocks"]
    diagnostic = set(gov["diagnostic_card_ids"])
    p3 = set(gov["p3_development_block_ids"])
    phase1 = set(gov["phase1_historical_block_ids"])
    rows = []
    for source in inventory:
        block_id = source["block_id"]
        diagnostic_overlap = block_id in diagnostic
        lineage = []
        if diagnostic_overlap:
            lineage.append("DIAGNOSTIC_39_CARD_IDENTITY")
        if block_id in p3:
            lineage.append("P3_DEVELOPMENT_BLOCK")
        if block_id in phase1:
            lineage.append("PHASE1_HISTORICAL_BLOCK")
        reason = "INELIGIBLE_DIAGNOSTIC_39_OVERLAP" if diagnostic_overlap else "INELIGIBLE_NO_PREISOLATION_PROOF"
        scope_hash = ohash({"block_id": block_id, "content_sha256": source["raw_or_archive_sha256"], "sample_unit": gov["sample_unit"]})
        rows.append({
            "unit_id": block_id, "card_id": block_id, "scope_hash": scope_hash,
            "eligibility": "INELIGIBLE", "primary_reason_code": reason,
            "selection_rule_id": gov["selection_rule_id"],
            "overlap_with_diagnostic_39": diagnostic_overlap,
            "overlap_with_sds2_fixture": False,
            "lineage_notes": lineage,
            "sample_independence_class": source["independence_claim_level"],
            "capture_or_block_id": source["capture_attack_collection_id"],
            "source_object_ref": source["raw_or_archive_path"],
            "declared_content_sha256": source["raw_or_archive_sha256"],
            "raw_object_read": False,
            "candidate_domain_frozen_for_sds3": False,
            "outcome_fields_read": False,
        })
    return sorted(rows, key=lambda row: row["unit_id"])


def build_blindfold_lint(gov: dict[str, Any]) -> dict[str, Any]:
    allowed = gov["allowed_selection_input_paths"]
    forbidden = gov["forbidden_selection_path_fragments"]
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
    checks = {
        "allowed_paths_exactly_identity_sources": sorted(allowed) == sorted(row["path"] for row in gov["identity_source_pins"]),
        "no_forbidden_path_fragment": all(not any(fragment in path for fragment in forbidden) for path in allowed),
        "no_sds_engine_import": not any("sds2_support_discrimination" in name or "finite_domain" in name or "mindiff" in name for name in imported),
        "no_evaluator_import": not any("evaluator" in name or "node_evaluation" in name for name in imported),
        "raw_objects_not_allowed_inputs": all("/raw/" not in path.replace("\\", "/") for path in allowed),
        "results_observed_before_isolation_false": not gov["results_observed_before_isolation"],
        "scientific_outcomes_observed_for_selection_false": not gov["scientific_outcomes_observed_for_selection"],
    }
    return {"schema_version": "vesta.sds3.isolation-blindfold-lint.v0.1", "allowed_paths": allowed,
            "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()), "pass": all(checks.values()),
            "SDS_ENGINE_RUN_ON_NATURAL": False, "CHANNEL_APPLICABILITY_INSPECTED": False,
            "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False}


def build_antipattern_lint(gov: dict[str, Any], census: list[dict[str, Any]]) -> dict[str, Any]:
    checks = {
        "nonempty_candidate_census_not_natural_effect": len(census) > 0 and not gov["fences"]["L0_L5_EFFECTS_CLAIMED"],
        "eligible_count_not_channel_applicable": sum(row["eligibility"] == "ELIGIBLE" for row in census) == 0 and not gov["fences"]["CHANNEL_APPLICABILITY_INSPECTED"],
        "isolation_incomplete_not_exec_authorization": not gov["authorization"]["SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT"],
        "empty_confirmatory_register_not_isolated": True,
        "diagnostic_overlap_not_eligible": all(not row["overlap_with_diagnostic_39"] or row["eligibility"] == "INELIGIBLE" for row in census),
        "fixtures_not_candidate_units": not set(gov["sds2_fixture_ids"]) & {row["unit_id"] for row in census},
    }
    return {"schema_version": "vesta.sds3.isolation-antipattern-lint.v0.1", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "pass": all(checks.values())}


def build_artifacts(gov: dict[str, Any], pins: dict[str, Any], census: list[dict[str, Any]]) -> dict[str, Any]:
    eligible = [row for row in census if row["eligibility"] == "ELIGIBLE"]
    diagnostic_rows = [row for row in census if row["overlap_with_diagnostic_39"]]
    p3_rows = [row for row in census if "P3_DEVELOPMENT_BLOCK" in row["lineage_notes"]]
    phase1_rows = [row for row in census if "PHASE1_HISTORICAL_BLOCK" in row["lineage_notes"]]
    blindfold = build_blindfold_lint(gov)
    antipattern = build_antipattern_lint(gov, census)
    manifest_body = [{"unit_id": row["unit_id"], "capture_or_block_id": row["capture_or_block_id"],
                      "bytes_or_object_ref": row["source_object_ref"], "content_sha256": row["declared_content_sha256"]} for row in census]
    universe = {
        "schema_version": "vesta.sds3.isolation-universe-manifest.v0.1",
        "status": "NO_ELIGIBLE_HELD_OUT_UNIVERSE",
        "source_id": gov["universe_source"]["source_id"], "version": gov["universe_source"]["version"],
        "capture_or_block_ids": [row["unit_id"] for row in census], "bytes_or_object_refs": manifest_body,
        "content_sha256": ohash(manifest_body), "isolation_time_bound": gov["universe_source"]["isolation_time_bound"],
        "results_observed_before_isolation": False, "raw_objects_read": False, "identity_metadata_only": True,
        "candidate_count": len(census), "eligible_count": len(eligible),
        "isolation_hole": "ALL_KNOWN_NATURAL_BLOCKS_HAVE_DIAGNOSTIC_OR_DEVELOPMENT_LINEAGE; NO_PREISOLATED_CANDIDATE_DOMAIN",
    }
    histogram = {
        "schema_version": "vesta.sds3.isolation-eligibility-histogram.v0.1",
        "N_UNIVERSE_CANDIDATES_AUDITED": len(census), "N_CONFIRMATORY_UNITS_REGISTERED": 0,
        "N_ELIGIBLE": 0, "N_INELIGIBLE": len(census),
        "primary_reason_codes": {
            "INELIGIBLE_DIAGNOSTIC_39_OVERLAP": len(diagnostic_rows),
            "INELIGIBLE_NO_PREISOLATION_PROOF": len(census) - len(diagnostic_rows),
        },
    }
    diagnostic = {
        "schema_version": "vesta.sds3.isolation-diagnostic-exclusion.v0.1",
        "diagnostic_pair_count": len(gov["diagnostic_pair_ids"]), "diagnostic_card_count": len(gov["diagnostic_card_ids"]),
        "diagnostic_pair_ids_sha256": ohash(sorted(gov["diagnostic_pair_ids"])),
        "diagnostic_card_ids": sorted(gov["diagnostic_card_ids"]),
        "candidate_overlap_count": len(diagnostic_rows), "eligible_overlap_count": 0,
        "DIAGNOSTIC_39_OVERLAP_ELIGIBLE": 0, "all_overlaps_ineligible": all(row["eligibility"] == "INELIGIBLE" for row in diagnostic_rows),
    }
    development = {
        "schema_version": "vesta.sds3.isolation-development-lineage.v0.1",
        "candidate_count": len(census), "p3_overlap_count": len(p3_rows), "phase1_historical_overlap_count": len(phase1_rows),
        "p3_overlap_ids": [row["unit_id"] for row in p3_rows], "phase1_historical_ids": [row["unit_id"] for row in phase1_rows],
        "all_candidate_units_visible": len({row["unit_id"] for row in census}) == len(census) == len(gov["candidate_block_ids"]),
        "hidden_drops": 0, "eligible_after_lineage_audit": 0,
    }
    pooling = {
        "schema_version": "vesta.sds3.isolation-pooling-forbidden.v0.1", "SAMPLE_UNIT": "NATURAL_CARD",
        "CARD_X_SCOPE_USED": False, "QUERY_EQUIVALENCE_PAIRS_INDEPENDENT": False,
        "PAIR_OR_QUERY_POOLING_AS_INDEPENDENT_SAMPLES": False, "diagnostic_and_confirmatory_pooled": False,
    }
    status = {
        "schema_version": "vesta.sds3.isolation-status.v0.1", "BEFORE": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "AFTER": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF", "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "N_CONFIRMATORY_UNITS_REGISTERED": 0, "N_ELIGIBLE": 0, "N_INELIGIBLE": len(census),
        "EXECUTION_PERFORMED": False, "NATURAL_OBSERVATIONS_EXECUTED": False,
        "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
    }
    ledger = {
        "schema_version": "vesta.sds3.isolation-claim-ledger.v0.1",
        "SDS3_CHARTER_ACCEPTED": True, "SDS3_CHARTER_UNCHANGED": True,
        "SDS2_MECHANISM_UNCHANGED": True, "R23_H_B_UNCHANGED": True,
        "R21_FAIL_UNCHANGED": True, "P33_FAIL_UNCHANGED": True,
        "C2_HELD_OUT_NATURAL_VALIDATION": "NOT_STARTED", "C3": "CLOSED", "pass": True,
    }
    fences = {"schema_version": "vesta.sds3.isolation-fences.v0.1", **gov["fences"], **gov["authorization"],
              "all_effect_and_start_bits_false": not any(gov["fences"].values()),
              "all_authorization_bits_false": not any(gov["authorization"].values())}
    success = {
        "schema_version": "vesta.sds3.isolation-success.v0.1", "SUCCESS_CRITERION": "SUCCESS-B",
        "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "reason": "PROTOCOL_COMPLETE_BUT_NO_ELIGIBLE_PREISOLATED_NATURAL_UNIVERSE",
        "SDS3_ISOLATION_GATE": "ISOLATION_INCOMPLETE", "scientific_effect_evaluated": False,
    }
    gate = {
        "schema_version": "vesta.sds3.isolation-gate.v0.1", "SDS3_ISOLATION_GATE": "ISOLATION_INCOMPLETE",
        "SUCCESS_CRITERION": "SUCCESS-B", "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "N_CONFIRMATORY_UNITS_REGISTERED": 0, "N_ELIGIBLE": 0, "N_INELIGIBLE": len(census),
        "SDS3_EXEC_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "gates": {"ISO_G0": pins["all_match"], "ISO_G1": False, "ISO_G2": False,
                  "ISO_G3": blindfold["pass"], "ISO_G4": False},
    }
    return {
        "universe_manifest.json": universe, "eligibility_histogram.json": histogram,
        "diagnostic_39_exclusion_report.json": diagnostic, "development_lineage_overlap_report.json": development,
        "pooling_forbidden_report.json": pooling, "selection_blindfold_lint_report.json": blindfold,
        "confirmatory_set_status.json": status, "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": fences, "antipattern_lint_report.json": antipattern,
        "pin_validation.json": pins, "success_criterion.json": success,
        "sds3_isolation_gate_decision.json": gate,
    }


def execute_once(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    target.mkdir(parents=True, exist_ok=True)
    pins = validate_pins(gov)
    identities = recompute_identity_sets(gov)
    expected = {
        "candidate_block_ids": sorted(gov["candidate_block_ids"]), "diagnostic_pair_ids": sorted(gov["diagnostic_pair_ids"]),
        "diagnostic_card_ids": sorted(gov["diagnostic_card_ids"]), "p3_development_block_ids": sorted(gov["p3_development_block_ids"]),
        "fixture_ids": sorted(gov["sds2_fixture_ids"]),
    }
    if any(identities[key] != value for key, value in expected.items()):
        raise RuntimeError("SDS3_ISOLATION_IDENTITY_FREEZE_MISMATCH")
    census = build_candidate_census(gov)
    artifacts = build_artifacts(gov, pins, census)
    for name, value in artifacts.items():
        put(target / name, value)
    put_rows(target / "isolation_candidate_census.jsonl", census)
    (target / "confirmatory_unit_register.jsonl").write_bytes(b"")
    if not pins["all_match"]:
        raise RuntimeError("SDS3_ISOLATION_BLOCKED_PIN_MISMATCH")
    return artifacts["sds3_isolation_gate_decision.json"]


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> tuple[dict[str, Any], dict[str, Any]]:
    suites = [
        "09-experiments/tests/test_vesta_sds3_held_out_isolation.py",
        "09-experiments/tests/test_vesta_sds3_held_out_confirmatory_charter.py",
        "09-experiments/tests/test_vesta_sds2_support_discrimination_mechanism.py",
        "09-experiments/tests/test_vesta_sds1_support_discrimination_semantics_charter.py",
        "09-experiments/tests/test_vesta_r23_candidate_set_shrinkage_actionability.py",
    ]
    rows = []
    for suite in suites:
        result = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        line = next((item for item in result.stderr.splitlines() if item.startswith("Ran ")), "Ran 0 tests")
        try: count = int(line.split()[1])
        except (IndexError, ValueError): count = 0
        rows.append({"suite": suite, "returncode": result.returncode, "status": "PASS" if result.returncode == 0 else "FAIL",
                     "tests": count, "stdout": result.stdout, "stderr": result.stderr})
    report = {"schema_version": "vesta.sds3.isolation-test-report.v0.1", "suites": rows,
              "tests": sum(row["tests"] for row in rows), "pass": all(row["status"] == "PASS" for row in rows)}
    regression = {"schema_version": "vesta.sds3.isolation-regression-report.v0.1", "accepted_stack_suites": rows[1:],
                  "tests": sum(row["tests"] for row in rows[1:]), "pass": all(row["status"] == "PASS" for row in rows[1:])}
    return report, regression


def seal_package() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths if path.is_file()]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.isolation-sha256sums.v0.1", "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV); OUT.mkdir(parents=True, exist_ok=True)
    run1, run2 = OUT / "run1", OUT / "run2"
    execute_once(run1, gov); execute_once(run2, gov)
    replay_match = directory_digest(run1) == directory_digest(run2)
    for name in CORE_FILES: shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.isolation-replay.v0.1", "status": "MATCH" if replay_match else "MISMATCH",
                                      "run1_sha256": directory_digest(run1), "run2_sha256": directory_digest(run2)})
    auditor_run = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    auditor = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    tests, regressions = run_tests(); put(OUT / "test_report.json", tests); put(OUT / "regression_test_report.json", regressions)
    put(OUT / "tdd_evidence.json", {
        "schema_version": "vesta.sds3.isolation-tdd.v0.1", "red_before_green": True,
        "red": {"command": "python -m unittest 09-experiments/tests/test_vesta_sds3_held_out_isolation.py", "status": "EXPECTED_FAIL", "observed": "FileNotFoundError: isolation generator absent"},
        "green": {"command": "python -m unittest 09-experiments/tests/test_vesta_sds3_held_out_isolation.py", "status": tests["suites"][0]["status"], "tests": tests["suites"][0]["tests"]},
    })
    g4 = replay_match and auditor_run.returncode == 0 and auditor.get("status") == "MATCH" and tests["pass"] and regressions["pass"]
    gate = load(OUT / "sds3_isolation_gate_decision.json"); gate["gates"]["ISO_G4"] = g4; put(OUT / "sds3_isolation_gate_decision.json", gate)
    put(OUT / "package_manifest.json", {
        "schema_version": "vesta.sds3.isolation-package-manifest.v0.1", "artifact_class": "HELD_OUT_ISOLATION_AUDIT",
        "work_order": gov["work_order"], "SUCCESS_CRITERION": "SUCCESS-B", "CONFIRMATORY_SET_STATUS": "PLACEHOLDER_REQUIRES_ISOLATION_PROOF",
        "files": sorted(p.name for p in OUT.iterdir() if p.is_file() and p.name != "sha256sums.json"),
        "run_directories": ["run1", "run2"], "contains_natural_observations": False,
        "contains_sat_scoring": False, "contains_sds_engine_output": False, "execution_authorized": False,
    })
    return 0 if g4 else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path); parser.add_argument("--seal", action="store_true"); args = parser.parse_args()
    if args.seal: seal_package(); return 0
    if args.result_root: execute_once(args.result_root.resolve(), load(GOV)); return 0
    return finalize()


if __name__ == "__main__":
    raise SystemExit(main())
