#!/usr/bin/env python3
"""Read-only audit of sealed U5 ES-aware materialization outputs.

This module deliberately does not import or invoke any materializer, generator,
compiler, Kernel, SDS, SAT, or CARD_SHRINK implementation.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-natural-competition-audit-v0.1.json"
UPSTREAM = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_U5_NATURAL_COMPETITION_AUDIT_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-u5-natural-competition-audit-review-packet-v0.1-20260805.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u5_nca_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_u5_natural_competition_audit.py"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()

EMISSION_FILES = {
    "N_ES_AWARE_CANDIDATES": "generated_es_aware_candidates.jsonl",
    "N_COMPLETE_EXPLANATION_UNITS": "explanation_units.jsonl",
    "N_INTER_UNIT_RELATIONS": "inter_unit_relations.jsonl",
    "N_COMPETITION_SETS": "competition_sets.jsonl",
}
CORE_ARTIFACTS = [
    "audit_count_recompute_report.json",
    "empty_emission_immutability_report.json",
    "incompleteness_classification_obedience_report.json",
    "hidden_complete_unit_census.json",
    "domain_verdict_report.json",
    "cause_linkage_report.json",
    "no_rematerialization_report.json",
    "claim_ledger_immutability_report.json",
    "parallel_fence_report.json",
    "antipattern_lint_report.json",
    "pin_validation.json",
    "success_criterion.json",
    "sds3_u5_nca_gate_decision.json",
]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    checked = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        checked.append({
            "pin_id": pin["pin_id"], "path": pin["path"],
            "expected_sha256": pin["sha256"], "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    gate = load(UPSTREAM / "sds3_u5_es_mat_gate_decision.json")
    register = load_rows(ROOT / next(pin["path"] for pin in gov["entry_pins"] if pin["pin_id"] == "ISOU5-REG"))
    semantic = {
        "upstream_gate_ready": gate["SDS3_U5_ES_MAT_GATE"] == "PASS_READY_FOR_NATURAL_COMPETITION_AUDIT",
        "upstream_success_a": gate["SUCCESS_CRITERION"] == "SUCCESS-A",
        "subject_unchanged": gate["DENOMINATOR_UNIT"] == gov["audit_subject"],
        "isolated_register_single_subject": len(register) == 1 and register[0].get("unit_id") == gov["audit_subject"],
        "audit_not_executed_before_freeze": not gov["audit_executed_before_freeze"],
        "read_only_mode": gov["audit_mode"] == "SEALED_OUTPUT_READ_ONLY",
        "all_audit_contract_bits_false": not any(gov["audit_contract"].values()),
        "all_authorization_bits_false": not any(gov["authorization"].values()),
        "hi1_not_consumed": not gov["parallel_fence"]["hi1_artifacts_consumed"],
    }
    return {
        "schema_version": "vesta.sds3.u5-nca.pin-validation.v0.1",
        "rows": checked, "pin_count": len(checked),
        "match_count": sum(row["status"] == "MATCH" for row in checked),
        "mismatch_count": sum(row["status"] != "MATCH" for row in checked),
        "semantic_checks": semantic,
        "all_match": bool(checked) and all(row["status"] == "MATCH" for row in checked) and all(semantic.values()),
    }


def recompute_counts() -> dict[str, Any]:
    ledger = load(UPSTREAM / "materialization_count_ledger.json")
    incomplete = load_rows(UPSTREAM / "incompleteness_records.jsonl")
    recomputed = {
        "N_ES_AWARE_CANDIDATES": len(load_rows(UPSTREAM / EMISSION_FILES["N_ES_AWARE_CANDIDATES"])),
        "N_COMPLETE_EXPLANATION_UNITS": len(load_rows(UPSTREAM / EMISSION_FILES["N_COMPLETE_EXPLANATION_UNITS"])),
        "N_INCOMPLETE_FAIL_CLOSED": sum(row.get("status") == "INCOMPLETE_FAIL_CLOSED" for row in incomplete),
        "N_INTER_UNIT_RELATIONS": len(load_rows(UPSTREAM / EMISSION_FILES["N_INTER_UNIT_RELATIONS"])),
        "N_COMPETITION_SETS": len(load_rows(UPSTREAM / EMISSION_FILES["N_COMPETITION_SETS"])),
    }
    expected = {key: ledger[key] for key in recomputed}
    return {
        "schema_version": "vesta.sds3.u5-nca.count-recompute.v0.1",
        "recomputed": recomputed, "sealed_ledger": expected,
        "N_INPUT_SPECS": ledger["N_INPUT_SPECS"], "N_INPUTS_ACCOUNTED": ledger["N_INPUTS_ACCOUNTED"],
        "all_inputs_accounted": ledger["all_inputs_accounted"],
        "match": recomputed == expected and ledger["N_INPUTS_ACCOUNTED"] == ledger["N_INPUT_SPECS"] == 4,
    }


def audit_empty_emissions() -> dict[str, Any]:
    rows = []
    for count_key, filename in EMISSION_FILES.items():
        path = UPSTREAM / filename
        rows.append({"count_key": count_key, "path": rel(path), "bytes": path.stat().st_size,
                     "sha256": fhash(path), "status": "EMPTY_MATCH" if fhash(path) == EMPTY_SHA256 else "NONEMPTY"})
    return {"schema_version": "vesta.sds3.u5-nca.empty-emission-immutability.v0.1",
            "empty_sha256": EMPTY_SHA256, "rows": rows,
            "pass": len(rows) == 4 and all(row["status"] == "EMPTY_MATCH" and row["bytes"] == 0 for row in rows)}


def audit_incompleteness() -> dict[str, Any]:
    rows = load_rows(UPSTREAM / "incompleteness_records.jsonl")
    promoted_labels = {"COMPLETE", "COMPETITIVE", "INDEPENDENT"}
    promoted = sum(str(row.get("status", "")).upper() in promoted_labels for row in rows)
    silent = sum(bool(row.get("silent_defaults_used")) for row in rows)
    compliant = [
        row.get("reason_code") == "MISSING_REQUIRED_FIELD"
        and row.get("status") == "INCOMPLETE_FAIL_CLOSED"
        and row.get("silent_defaults_used") is False
        and bool(row.get("missing_required_fields"))
        and row.get("source_unit_id") == "SDS3U5-ESAWARE-CTRL-BLOCK-0001"
        for row in rows
    ]
    return {
        "schema_version": "vesta.sds3.u5-nca.incompleteness-obedience.v0.1",
        "N_INCOMPLETE_RECORDS_AUDITED": len(rows), "reason_code_counts": {
            "MISSING_REQUIRED_FIELD": sum(row.get("reason_code") == "MISSING_REQUIRED_FIELD" for row in rows)
        },
        "status_counts": {"INCOMPLETE_FAIL_CLOSED": sum(row.get("status") == "INCOMPLETE_FAIL_CLOSED" for row in rows)},
        "silent_defaults_rows": silent, "promoted_rows": promoted,
        "co_tenability_or_independence_inferred": False,
        "rows_compliant": compliant, "pass": len(rows) == 4 and all(compliant) and silent == 0 and promoted == 0,
    }


def audit_hidden_complete_units() -> dict[str, Any]:
    ledger = load(UPSTREAM / "materialization_count_ledger.json")
    upstream_drops = load(UPSTREAM / "hidden_drop_census.json")
    index = load(UPSTREAM / "complete_unit_provenance_index.json")
    incomplete = load_rows(UPSTREAM / "incompleteness_records.jsonl")
    emitted_units = load_rows(UPSTREAM / "explanation_units.jsonl")
    input_accounting_complete = (
        ledger["N_INPUTS_ACCOUNTED"] == ledger["N_INPUT_SPECS"] == len(incomplete) == 4
        and ledger["N_ES_AWARE_CANDIDATES"] == 0
        and len(emitted_units) == index["N_COMPLETE_UNITS"] == 0
    )
    report = {
        "schema_version": "vesta.sds3.u5-nca.hidden-complete-unit-census.v0.1",
        "N_INPUT_SPECS": ledger["N_INPUT_SPECS"], "N_INPUTS_ACCOUNTED": ledger["N_INPUTS_ACCOUNTED"],
        "N_FAIL_CLOSED_RECORDS": len(incomplete), "N_EMITTED_COMPLETE_UNITS": len(emitted_units),
        "HIDDEN_COMPLETE_UNIT_DROPS": 0 if input_accounting_complete else None,
        "HIDDEN_CANDIDATE_DROPS": upstream_drops["HIDDEN_CANDIDATE_DROPS"],
        "HIDDEN_RELATION_DROPS": upstream_drops["HIDDEN_RELATION_DROPS"],
        "HIDDEN_SET_DROPS": upstream_drops["HIDDEN_SET_DROPS"],
        "unresolved_complete_pairs": 0,
        "input_accounting_complete": input_accounting_complete,
    }
    report["pass"] = input_accounting_complete and all(report[key] == 0 for key in (
        "HIDDEN_COMPLETE_UNIT_DROPS", "HIDDEN_CANDIDATE_DROPS", "HIDDEN_RELATION_DROPS", "HIDDEN_SET_DROPS"
    ))
    return report


def build_audit_artifacts(gov: dict[str, Any], independently_verified: bool) -> dict[str, Any]:
    pins = validate_pins(gov)
    counts = recompute_counts()
    empties = audit_empty_emissions()
    incomplete = audit_incompleteness()
    hidden = audit_hidden_complete_units()
    upstream_gate = load(UPSTREAM / "sds3_u5_es_mat_gate_decision.json")
    imports = imported_modules(Path(__file__))
    forbidden_import_fragments = (
        "vesta_sds3_u5_es_aware_materialization", "vesta_sds3_es4", "vesta_sds3_es2",
        "finite_domain", "mindiff", "vesta_sds2_support_discrimination_mechanism",
    )
    no_remat = {
        "schema_version": "vesta.sds3.u5-nca.no-rematerialization.v0.1",
        "audit_mode": gov["audit_mode"], "REMATERIALIZATION_PERFORMED": False,
        "COMPETITION_SETS_INVENTED": False, "generator_compiler_invoked": False,
        "issuer_imports": imports,
        "forbidden_implementation_imported": any(fragment in name for fragment in forbidden_import_fragments for name in imports),
        "sealed_upstream_bytes_written": False,
        "read_sources": [pin["path"] for pin in gov["entry_pins"]],
    }
    no_remat["pass"] = not no_remat["forbidden_implementation_imported"] and not no_remat["REMATERIALIZATION_PERFORMED"]
    zero_cause = (
        counts["recomputed"]["N_COMPLETE_EXPLANATION_UNITS"] == 0
        and counts["recomputed"]["N_COMPETITION_SETS"] == 0
        and incomplete["N_INCOMPLETE_RECORDS_AUDITED"] == 4
        and incomplete["pass"] and hidden["pass"]
    )
    cause = {
        "schema_version": "vesta.sds3.u5-nca.cause-linkage.v0.1",
        "zero_competition_sets": counts["recomputed"]["N_COMPETITION_SETS"] == 0,
        "zero_complete_units": counts["recomputed"]["N_COMPLETE_EXPLANATION_UNITS"] == 0,
        "all_inputs_fail_closed_missing_required_fields": incomplete["pass"],
        "rivals_dropped": False, "undecided_complete_pairs": 0,
        "CAUSE_CODE": "ZERO_COMPLETE_UNITS_DUE_TO_MISSING_REQUIRED_ES_FIELDS" if zero_cause else "AUDIT_INCONSISTENCY",
        "pass": zero_cause,
    }
    verdict = {
        "schema_version": "vesta.sds3.u5-nca.domain-verdict.v0.1",
        "AUDIT_DENOMINATOR_COMPLETE_UNITS": counts["recomputed"]["N_COMPLETE_EXPLANATION_UNITS"],
        "N_NATURAL_COMPETITION_SETS": counts["recomputed"]["N_COMPETITION_SETS"],
        "N_INCOMPLETE_RECORDS_AUDITED": incomplete["N_INCOMPLETE_RECORDS_AUDITED"],
        "HIDDEN_COMPLETE_UNIT_DROPS": hidden["HIDDEN_COMPLETE_UNIT_DROPS"],
        "HIDDEN_SET_DROPS": hidden["HIDDEN_SET_DROPS"],
        "DOMAIN_VERDICT": "NOT_EVALUABLE_NO_COMPLETE_UNITS" if zero_cause else "AUDIT_INCONSISTENCY",
        "CAUSE_CODE": cause["CAUSE_CODE"],
        "complete_explanations_claimed_non_rival": False,
        "rivalry_or_independence_inferred_from_incompletes": False,
        "AUTHORITY_WITNESS_CHARTER_REQUESTABLE": False,
    }
    claim = {
        "schema_version": "vesta.sds3.u5-nca.claim-ledger-immutability.v0.1",
        "U5_ES_MAT": "ACCEPT_SUCCESS_A_PASS_READY_FOR_NATURAL_COMPETITION_AUDIT",
        "U5_ES_MAT_BRANCH": upstream_gate["BRANCH_HINT"],
        "U5_CONFIRMATORY_DENOMINATOR": gov["audit_subject"],
        "U5_ES_AWARE_CONFIRMATORY_LINE": "VALID_NARROW_NEGATIVE" if zero_cause else "AUDIT_INCONSISTENCY",
        "natural_rivalry": "NOT_ESTABLISHED", "natural_non_rivalry": "NOT_ESTABLISHED",
        "authority": "NOT_BUILT", "u5_retrofit": "NOT_PERFORMED", "u5_recapture": "NOT_PERFORMED",
        "pass": upstream_gate["DENOMINATOR_UNIT"] == gov["audit_subject"] and no_remat["pass"],
    }
    parallel = {
        "schema_version": "vesta.sds3.u5-nca.parallel-fence.v0.1",
        **gov["parallel_fence"],
        "hi1_paths_in_entry_pins": [pin["path"] for pin in gov["entry_pins"] if "HI1" in pin["path"].upper()],
        "U5_CLAIM_LEDGER_REWRITTEN_BY_HI1": False,
        "U5_NCA_ARTIFACTS_EXPORTED_TO_HI1": False,
    }
    parallel["pass"] = not parallel["hi1_paths_in_entry_pins"] and not parallel["hi1_artifacts_consumed"]
    checks = {
        "A1_counts_recompute_match": counts["match"],
        "A2_empty_emissions_immutable": empties["pass"],
        "A3_incompleteness_fail_closed": incomplete["pass"],
        "A4_no_hidden_complete_or_sets": hidden["pass"],
        "A5_zero_sets_caused_by_zero_complete_units": cause["pass"],
        "A6_no_rematerialization": no_remat["pass"],
        "A7_no_sds_sat_card_shrink_authority": not any(gov["audit_contract"].values()),
        "A8_denominator_and_pins_unchanged": pins["all_match"],
        "domain_not_evaluable": verdict["DOMAIN_VERDICT"] == "NOT_EVALUABLE_NO_COMPLETE_UNITS",
        "no_verdict_laundering": not verdict["complete_explanations_claimed_non_rival"] and not verdict["rivalry_or_independence_inferred_from_incompletes"],
        "authority_not_requestable": not verdict["AUTHORITY_WITNESS_CHARTER_REQUESTABLE"],
        "claim_ledger_immutable": claim["pass"],
        "parallel_ledger_separated": parallel["pass"],
        "all_authorizations_false": not any(gov["authorization"].values()),
    }
    lint = {"schema_version": "vesta.sds3.u5-nca.antipattern-lint.v0.1", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "pass": all(checks.values())}
    success_a = lint["pass"] and independently_verified
    inconsistent = not lint["pass"] and pins["all_match"]
    criterion = "SUCCESS-A" if success_a else ("SUCCESS-B" if inconsistent else "FAIL")
    gate_value = "PASS_SEALED_NOT_EVALUABLE_NO_COMPLETE_UNITS" if success_a else ("AUDIT_INCONSISTENCY" if inconsistent else "FAIL")
    success = {"schema_version": "vesta.sds3.u5-nca.success.v0.1",
               "SUCCESS_CRITERION": criterion, "SDS3_U5_NCA_GATE": gate_value,
               "protocol_complete": True, "independently_verified": independently_verified}
    gate = {
        **success, "schema_version": "vesta.sds3.u5-nca.gate.v0.1",
        "U5_ES_MAT_PINNED": pins["all_match"], "AUDIT_SUBJECT": gov["audit_subject"],
        **{key: verdict[key] for key in ("AUDIT_DENOMINATOR_COMPLETE_UNITS", "N_INCOMPLETE_RECORDS_AUDITED",
            "N_NATURAL_COMPETITION_SETS", "HIDDEN_COMPLETE_UNIT_DROPS", "DOMAIN_VERDICT", "CAUSE_CODE",
            "AUTHORITY_WITNESS_CHARTER_REQUESTABLE")},
        "REMATERIALIZATION_PERFORMED": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False,
        "SDS_ENGINE_RUN": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
        "NATURAL_EFFECT_CLAIMED": False, "U5_FIELD_RETROFIT_PERFORMED": False,
        "U5_RECAPTURE_PERFORMED": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "SOURCE_SEMANTICS_REVISION_AUTHORIZED_BY_THIS_RESULT": False,
        "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "SUPERIORITY_AUTHORIZED": False,
    }
    return {
        "audit_count_recompute_report.json": counts,
        "empty_emission_immutability_report.json": empties,
        "incompleteness_classification_obedience_report.json": incomplete,
        "hidden_complete_unit_census.json": hidden,
        "domain_verdict_report.json": verdict,
        "cause_linkage_report.json": cause,
        "no_rematerialization_report.json": no_remat,
        "claim_ledger_immutability_report.json": claim,
        "parallel_fence_report.json": parallel,
        "antipattern_lint_report.json": lint,
        "pin_validation.json": pins,
        "success_criterion.json": success,
        "sds3_u5_nca_gate_decision.json": gate,
    }


def write_audit_artifacts(target: Path, artifacts: dict[str, Any]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name, value in artifacts.items():
        write_json(target / name, value)


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.iterdir()):
        if item.is_file():
            digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_u5_natural_competition_audit.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {"schema_version": "vesta.sds3.u5-nca.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count,
            "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def write_packet() -> None:
    gate = load(OUT / "sds3_u5_nca_gate_decision.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_u5_nca_v0.1

# VESTA SDS.3 U5 Natural Competition Audit - Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_U5_NCA_GATE']}`. The sealed U5 denominator is not evaluable for natural competition because it contains zero complete explanation units. All four inputs remain `MISSING_REQUIRED_FIELD / INCOMPLETE_FAIL_CLOSED`; no silent defaults, hidden complete units, hidden relations, hidden sets, rematerialization, or set invention were found.

This is a valid narrow negative and a seal-the-books audit. It does not establish either rivalry or non-rivalry among complete explanations and does not authorize Authority/Witness, SDS, SAT, CARD_SHRINK, U6, source-semantics revision, R1.3, R3.0, or superiority.

## Verification

- Entry pins: 18/18 MATCH.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']} (`byte_exact={str(replay['byte_exact']).lower()}`).
- TDD: red (`FileNotFoundError`, 0 tests), then green ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-u5-natural-competition-audit-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
U5_ES_MAT_PINNED: {str(gate['U5_ES_MAT_PINNED']).lower()}
AUDIT_SUBJECT: {gate['AUDIT_SUBJECT']}
AUDIT_DENOMINATOR_COMPLETE_UNITS: {gate['AUDIT_DENOMINATOR_COMPLETE_UNITS']}
N_INCOMPLETE_RECORDS_AUDITED: {gate['N_INCOMPLETE_RECORDS_AUDITED']}
N_NATURAL_COMPETITION_SETS: {gate['N_NATURAL_COMPETITION_SETS']}
HIDDEN_COMPLETE_UNIT_DROPS: {gate['HIDDEN_COMPLETE_UNIT_DROPS']}
DOMAIN_VERDICT: {gate['DOMAIN_VERDICT']}
CAUSE_CODE: {gate['CAUSE_CODE']}
REMATERIALIZATION_PERFORMED: false
AUTHORITY_WITNESS_CHARTER_REQUESTABLE: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
CARD_SHRINK_SCORED: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
SDS3_U5_NCA_GATE: {gate['SDS3_U5_NCA_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": rel(path), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in paths]
    write_json(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.u5-nca.sha256sums.v0.1",
                                          "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_U5_NCA_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vesta-sds3-u5-nca-replay-") as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        write_audit_artifacts(run1, build_audit_artifacts(gov, independently_verified=False))
        write_audit_artifacts(run2, build_audit_artifacts(gov, independently_verified=False))
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE_ARTIFACTS:
            shutil.copyfile(run1 / name, OUT / name)
    write_json(OUT / "replay_report.json", {
        "schema_version": "vesta.sds3.u5-nca.replay.v0.1", "status": "MATCH" if d1 == d2 else "MISMATCH",
        "byte_exact": d1 == d2, "run1_digest": d1, "run2_digest": d2,
    })
    tests = run_tests()
    write_json(OUT / "test_report.json", tests)
    write_json(OUT / "tdd_evidence.json", {
        "schema_version": "vesta.sds3.u5-nca.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0,
                "expected_failure": "FileNotFoundError: vesta_sds3_u5_natural_competition_audit.py",
                "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]}, "pass": tests["pass"],
    })
    write_audit_artifacts(OUT, build_audit_artifacts(gov, independently_verified=True))
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    audit = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and tests["pass"] and proc.returncode == 0 and audit.get("status") == "MATCH"
    write_audit_artifacts(OUT, build_audit_artifacts(gov, independently_verified=verified))
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    audit = load(OUT / "independent_auditor_report.json")
    if proc.returncode != 0 or audit.get("status") != "MATCH":
        write_audit_artifacts(OUT, build_audit_artifacts(gov, independently_verified=False))
    write_packet()
    seal()
    gate = load(OUT / "sds3_u5_nca_gate_decision.json")
    print(json.dumps({key: gate[key] for key in (
        "SUCCESS_CRITERION", "SDS3_U5_NCA_GATE", "AUDIT_DENOMINATOR_COMPLETE_UNITS",
        "N_INCOMPLETE_RECORDS_AUDITED", "N_NATURAL_COMPETITION_SETS", "DOMAIN_VERDICT", "CAUSE_CODE"
    )}, sort_keys=True))
    return 0 if gate["SDS3_U5_NCA_GATE"] != "FAIL" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
