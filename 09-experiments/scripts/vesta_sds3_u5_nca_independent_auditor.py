#!/usr/bin/env python3
"""Independent, read-only auditor for U5-NCA; never imports the issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-natural-competition-audit-v0.1.json"
UPSTREAM = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def put(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def audit(out: Path) -> dict[str, Any]:
    gov = load(GOV)
    pin_matches = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        pin_matches.append(path.is_file() and fhash(path) == pin["sha256"])

    candidates = rows(UPSTREAM / "generated_es_aware_candidates.jsonl")
    units = rows(UPSTREAM / "explanation_units.jsonl")
    relations = rows(UPSTREAM / "inter_unit_relations.jsonl")
    sets = rows(UPSTREAM / "competition_sets.jsonl")
    incomplete = rows(UPSTREAM / "incompleteness_records.jsonl")
    ledger = load(UPSTREAM / "materialization_count_ledger.json")
    upstream_drops = load(UPSTREAM / "hidden_drop_census.json")
    upstream_gate = load(UPSTREAM / "sds3_u5_es_mat_gate_decision.json")

    count_report = load(out / "audit_count_recompute_report.json")
    empty_report = load(out / "empty_emission_immutability_report.json")
    incomplete_report = load(out / "incompleteness_classification_obedience_report.json")
    hidden_report = load(out / "hidden_complete_unit_census.json")
    verdict = load(out / "domain_verdict_report.json")
    cause = load(out / "cause_linkage_report.json")
    no_remat = load(out / "no_rematerialization_report.json")
    claim = load(out / "claim_ledger_immutability_report.json")
    parallel = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json")
    pins = load(out / "pin_validation.json")
    success = load(out / "success_criterion.json")
    gate = load(out / "sds3_u5_nca_gate_decision.json")
    replay = load(out / "replay_report.json")
    tests = load(out / "test_report.json")
    tdd = load(out / "tdd_evidence.json")

    issuer = ROOT / "09-experiments/scripts/vesta_sds3_u5_natural_competition_audit.py"
    own_imports = imported_modules(Path(__file__))
    issuer_imports = imported_modules(issuer)
    forbidden = ("vesta_sds3_u5_es_aware_materialization", "vesta_sds3_es4", "vesta_sds3_es2",
                 "finite_domain", "mindiff", "vesta_sds2_support_discrimination_mechanism")
    actual = {
        "N_ES_AWARE_CANDIDATES": len(candidates),
        "N_COMPLETE_EXPLANATION_UNITS": len(units),
        "N_INCOMPLETE_FAIL_CLOSED": sum(row.get("status") == "INCOMPLETE_FAIL_CLOSED" for row in incomplete),
        "N_INTER_UNIT_RELATIONS": len(relations),
        "N_COMPETITION_SETS": len(sets),
    }
    compliant_rows = all(
        row.get("reason_code") == "MISSING_REQUIRED_FIELD"
        and row.get("status") == "INCOMPLETE_FAIL_CLOSED"
        and row.get("silent_defaults_used") is False
        and bool(row.get("missing_required_fields"))
        and row.get("source_unit_id") == gov["audit_subject"]
        for row in incomplete
    )
    empty_paths = [UPSTREAM / name for name in (
        "generated_es_aware_candidates.jsonl", "explanation_units.jsonl",
        "inter_unit_relations.jsonl", "competition_sets.jsonl",
    )]
    forbidden_downstream_names = {
        "authority_witness.json", "sds_engine_output.json", "sat_sets.json", "card_shrink.json",
        "u6_capture.json", "source_semantics_revision.json", "invented_competition_sets.jsonl",
    }
    present_names = {path.name for path in out.rglob("*") if path.is_file()}
    checks = {
        "auditor_does_not_import_issuer_or_engines": not any(
            fragment in name for fragment in ("vesta_sds3_u5_natural_competition_audit",) + forbidden for name in own_imports
        ),
        "issuer_does_not_import_upstream_implementations_or_engines": not any(fragment in name for fragment in forbidden for name in issuer_imports),
        "entry_pins_18_of_18": len(pin_matches) == 18 and all(pin_matches),
        "issuer_pin_report_18_of_18": pins["pin_count"] == pins["match_count"] == 18 and pins["all_match"],
        "upstream_gate_ready": upstream_gate["SDS3_U5_ES_MAT_GATE"] == "PASS_READY_FOR_NATURAL_COMPETITION_AUDIT",
        "denominator_identity_unchanged": upstream_gate["DENOMINATOR_UNIT"] == gov["audit_subject"] == gate["AUDIT_SUBJECT"],
        "raw_counts_exact_0_0_4_0_0": actual == {
            "N_ES_AWARE_CANDIDATES": 0, "N_COMPLETE_EXPLANATION_UNITS": 0,
            "N_INCOMPLETE_FAIL_CLOSED": 4, "N_INTER_UNIT_RELATIONS": 0, "N_COMPETITION_SETS": 0,
        },
        "counts_match_sealed_ledger": all(actual[key] == ledger[key] for key in actual),
        "issuer_count_report_matches": count_report["recomputed"] == actual and count_report["match"],
        "all_inputs_accounted": ledger["N_INPUT_SPECS"] == ledger["N_INPUTS_ACCOUNTED"] == len(incomplete) == 4,
        "empty_emission_bytes_and_hashes": all(path.stat().st_size == 0 and fhash(path) == EMPTY_SHA256 for path in empty_paths),
        "issuer_empty_report_matches": empty_report["pass"] and len(empty_report["rows"]) == 4,
        "all_incompleteness_rows_fail_closed": len(incomplete) == 4 and compliant_rows,
        "issuer_incompleteness_report_matches": incomplete_report["pass"] and incomplete_report["N_INCOMPLETE_RECORDS_AUDITED"] == 4,
        "no_silent_defaults": all(row["silent_defaults_used"] is False for row in incomplete),
        "no_promotions": incomplete_report["promoted_rows"] == 0,
        "no_hidden_upstream_drops": upstream_drops["pass"] and all(upstream_drops[key] == 0 for key in (
            "HIDDEN_CANDIDATE_DROPS", "HIDDEN_RELATION_DROPS", "HIDDEN_SET_DROPS"
        )),
        "no_hidden_complete_units": hidden_report["pass"] and hidden_report["HIDDEN_COMPLETE_UNIT_DROPS"] == 0,
        "zero_sets_linked_to_zero_complete_units": cause["pass"] and cause["rivals_dropped"] is False,
        "domain_not_evaluable": verdict["DOMAIN_VERDICT"] == "NOT_EVALUABLE_NO_COMPLETE_UNITS",
        "cause_code_exact": verdict["CAUSE_CODE"] == cause["CAUSE_CODE"] == "ZERO_COMPLETE_UNITS_DUE_TO_MISSING_REQUIRED_ES_FIELDS",
        "no_rivalry_laundering": verdict["complete_explanations_claimed_non_rival"] is False and verdict["rivalry_or_independence_inferred_from_incompletes"] is False,
        "no_rematerialization": no_remat["pass"] and no_remat["REMATERIALIZATION_PERFORMED"] is False,
        "no_competition_sets_invented": no_remat["COMPETITION_SETS_INVENTED"] is False,
        "claim_ledger_preserved": claim["pass"] and claim["U5_ES_AWARE_CONFIRMATORY_LINE"] == "VALID_NARROW_NEGATIVE",
        "parallel_hi1_not_consumed": parallel["pass"] and parallel["hi1_artifacts_consumed"] is False,
        "antipattern_lint_pass": lint["pass"],
        "success_and_gate_expected": success["SUCCESS_CRITERION"] == gate["SUCCESS_CRITERION"] == "SUCCESS-A"
        and gate["SDS3_U5_NCA_GATE"] == "PASS_SEALED_NOT_EVALUABLE_NO_COMPLETE_UNITS",
        "authority_not_requestable": gate["AUTHORITY_WITNESS_CHARTER_REQUESTABLE"] is False,
        "all_forbidden_authorizations_false": all(gate[key] is False for key in (
            "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT", "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT",
            "SOURCE_SEMANTICS_REVISION_AUTHORIZED_BY_THIS_RESULT", "R13_AUTHORIZED_BY_THIS_RESULT",
            "R30_AUTHORIZED_BY_THIS_RESULT", "SUPERIORITY_AUTHORIZED",
        )),
        "no_sds_sat_card_shrink": gate["SDS_ENGINE_RUN"] is False and gate["SAT_SETS_RESCORED"] is False and gate["CARD_SHRINK_SCORED"] is False,
        "replay_match": replay["status"] == "MATCH" and replay["byte_exact"],
        "tdd_red_green": tdd["pass"] and tdd["red"]["tests"] == 0 and tests["pass"],
        "no_forbidden_downstream_artifacts": not forbidden_downstream_names & present_names,
    }
    return {
        "schema_version": "vesta.sds3.u5-nca.independent-auditor.v0.1",
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
        "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
        "issuer_module_imported": False, "upstream_materializer_imported": False,
        "recomputed_counts": actual,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.result_root.resolve())
    put(args.result_root / "independent_auditor_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
